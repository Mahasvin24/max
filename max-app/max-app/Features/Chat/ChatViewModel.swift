import Foundation
import Observation

nonisolated struct TimelineScrollMetrics: Equatable {
    var contentHeight: CGFloat = 0
    var offset: CGFloat = 0
}

@MainActor
@Observable
final class ChatViewModel {
    typealias MessageStream = (Conversation, String) -> AsyncThrowingStream<APIClient.Chat.StreamEvent, Error>
    typealias ConversationListLoader = () async throws -> ConversationList
    typealias PageLoader = (Int?, Int?) async throws -> [MessageResponse]
    typealias MessageLoader = (Int) async throws -> [MessageResponse]

    private(set) var conversationList = ConversationList()
    private(set) var conversation: Conversation
    private(set) var messages: [MessageResponse] = []
    private(set) var lastSubmittedMessageID: Int?
    private(set) var hasOlderMessages = false
    private(set) var isLoadingOlder = false
    private(set) var timelineLoaded = false
    private(set) var connectionIssue: ChatConnectionIssue?
    private var isRefreshingTimeline = false
    private var refreshCursor = 0

    enum FetchStatus { case notStarted, fetching, success, failed }
    private(set) var conversationListStatus: FetchStatus = .notStarted
    private(set) var isLoadingConversation = false
    private(set) var isSending = false
    private(set) var isAwaitingResponse = false
    private(set) var lastError: String?
    private(set) var formError: String?
    private(set) var isSubmittingForm = false
    private var formEdits: [Int: FormEdit] = [:]

    private struct FormEdit {
        let revision: Int
        let fields: ChatFormFields
    }

    @ObservationIgnored private let streamMessage: MessageStream
    @ObservationIgnored private let loadConversationList: ConversationListLoader
    @ObservationIgnored private let loadMessages: MessageLoader
    @ObservationIgnored private let loadPage: PageLoader?
    private var conversationRequestID = UUID()
    private var listRequestID = UUID()
    private var nextLocalID = 0

    init(conversation: Conversation = Conversation(),
         loadConversationList: @escaping ConversationListLoader = APIClient.Chat.allConversations,
         loadMessages: @escaping MessageLoader = APIClient.Chat.messages(conversationId:),
         streamMessage: @escaping MessageStream = APIClient.Chat.streamMessage,
         loadPage: PageLoader? = nil) {
        self.conversation = conversation
        self.loadConversationList = loadConversationList
        self.loadMessages = loadMessages
        self.streamMessage = streamMessage
        self.loadPage = loadPage
    }

    func dismissError() { lastError = nil }

    func fields(for form: ChatForm) -> ChatFormFields {
        guard let edit = formEdits[form.id], edit.revision == form.revision else { return form.fields }
        return edit.fields
    }

    func editForm(_ form: ChatForm, fields: ChatFormFields) {
        formError = nil
        formEdits[form.id] = FormEdit(revision: form.revision, fields: fields)
    }

    func submitForm(_ form: ChatForm, discard: Bool = false) async {
        guard !isSending, !isSubmittingForm, !isLoadingConversation else { return }
        let selected = conversation.id
        let requestID = conversationRequestID
        isSubmittingForm = true
        formError = nil
        defer { isSubmittingForm = false }
        let input = ChatFormInput(id: form.id, revision: form.revision, fields: fields(for: form))
        do {
            let result = try await APIClient.Chat.updateForm(conversationID: selected, input: input, discard: discard)
            guard conversationRequestID == requestID else { return }
            formEdits[form.id] = nil
            if let index = messages.firstIndex(where: { $0.form?.id == form.id }) {
                messages[index].form = result
            }
        } catch APIError.requestFailed(let statusCode, _) {
            guard conversationRequestID == requestID else { return }
            switch statusCode {
            case 409:
                await reloadFormHistory(selected, requestID: requestID)
                guard conversationRequestID == requestID else { return }
                formError = "The draft changed. Review the latest version and try again."
            case 422: formError = "Check the required fields and try again."
            case 503: formError = "Connect Google Calendar in Settings, then try again."
            default: formError = discard ? "Couldn’t discard the draft. Try again." : "Couldn’t create this item. Try again."
            }
        } catch {
            guard conversationRequestID == requestID else { return }
            formError = discard ? "Couldn’t discard the draft. Try again." : "Couldn’t confirm creation. Try again."
        }
    }

    private func reloadFormHistory(_ selected: Int, requestID: UUID) async {
        if let loadPage {
            let anchor = messages.first { $0.form?.state == "draft" || $0.form?.state == "submitting" }?.id
            guard let anchor, anchor > 0,
                  let history = try? await loadPage(nil, anchor - 1),
                  requestID == conversationRequestID, selected == conversation.id,
                  !Task.isCancelled else { return }
            mergeTimeline(history)
        } else if let history = try? await loadMessages(selected),
                  requestID == conversationRequestID, selected == conversation.id {
            messages = history
            lastSubmittedMessageID = history.last(where: \.isFromUser)?.id
        }
    }

    func openTimeline() async {
        guard let loadPage, !timelineLoaded, !isLoadingConversation else { return }
        let requestID = conversationRequestID
        isLoadingConversation = true
        defer {
            if conversationRequestID == requestID { isLoadingConversation = false }
        }
        do {
            let list = try await loadConversationList()
            let history = try await loadPage(nil, nil)
            guard requestID == conversationRequestID, !Task.isCancelled else { return }
            if let shared = list.conversations.first { conversation = shared }
            messages = history
            refreshCursor = history.last?.id ?? 0
            hasOlderMessages = history.count == 50
            connectionIssue = nil
            timelineLoaded = true
        } catch {
            guard requestID == conversationRequestID, !Task.isCancelled else { return }
            connectionIssue = ChatConnectionIssue(error)
        }
    }

    func loadOlderMessages() async -> Bool {
        guard let loadPage, hasOlderMessages, !isLoadingOlder, !isSending,
              let first = messages.first(where: { $0.id > 0 })?.id else { return false }
        let requestID = conversationRequestID
        isLoadingOlder = true
        defer {
            if requestID == conversationRequestID { isLoadingOlder = false }
        }
        do {
            let history = try await loadPage(first, nil)
            guard requestID == conversationRequestID, !Task.isCancelled else { return false }
            hasOlderMessages = history.count == 50
            mergeTimeline(history)
            return !history.isEmpty
        } catch {
            if requestID == conversationRequestID, !Task.isCancelled { lastError = error.localizedDescription }
            return false
        }
    }

    func refreshTimeline() async {
        guard let loadPage, !isSending, !isSubmittingForm, !isLoadingOlder, !isRefreshingTimeline else { return }
        guard timelineLoaded else {
            if connectionIssue == nil { await openTimeline() }
            return
        }
        let requestID = conversationRequestID
        isRefreshingTimeline = true
        defer {
            if requestID == conversationRequestID { isRefreshingTimeline = false }
        }
        // Start after the contiguous server history, not after an optimistic or streamed reply.
        var cursor = refreshCursor
        do {
            while !Task.isCancelled {
                let history = try await loadPage(nil, cursor)
                guard requestID == conversationRequestID, !isSending, !isSubmittingForm,
                      !Task.isCancelled else { return }
                mergeTimeline(history)
                if let last = history.last?.id { cursor = last }
                refreshCursor = cursor
                if history.count < 50 { break }
            }
            if messages.contains(where: { $0.form?.state == "draft" || $0.form?.state == "submitting" }) {
                await reloadFormHistory(conversation.id, requestID: requestID)
            }
        } catch {
            // Refresh will retry while the timeline stays visible.
        }
    }

    private func mergeTimeline(_ incoming: [MessageResponse]) {
        guard !incoming.isEmpty else { return }
        var saved = Dictionary(uniqueKeysWithValues: messages.filter { $0.id > 0 }.map { ($0.id, $0) })
        let movedForms = Dictionary(incoming.compactMap { message in
            message.form.map { ($0.id, message.id) }
        }, uniquingKeysWith: max)
        for message in incoming { saved[message.id] = message }
        for (id, var message) in saved {
            if let form = message.form, let anchor = movedForms[form.id], id < anchor {
                message.form = nil
                saved[id] = message
            }
        }
        messages = saved.values.sorted { $0.id < $1.id } + messages.filter { $0.id < 0 }
    }

    /// Invalidates pending work before clearing the visible conversation.
    func startNewChat() {
        conversationRequestID = UUID()
        conversation = Conversation()
        messages = []
        hasOlderMessages = false
        isLoadingOlder = false
        isRefreshingTimeline = false
        timelineLoaded = false
        connectionIssue = nil
        refreshCursor = 0
        lastSubmittedMessageID = nil
        isLoadingConversation = false
        isSending = false
        isAwaitingResponse = false
        lastError = nil
        formError = nil
    }

    func fetchAllConversations() async {
        let requestID = UUID()
        let contextID = conversationRequestID
        listRequestID = requestID
        conversationListStatus = .fetching
        do {
            let list = try await loadConversationList()
            guard listRequestID == requestID else { return }
            conversationList = list
            conversationListStatus = .success
            if let updated = list.conversations.first(where: { $0.id == conversation.id }) {
                conversation = updated
            }
        } catch {
            guard listRequestID == requestID else { return }
            conversationListStatus = .failed
            if conversationRequestID == contextID { lastError = error.localizedDescription }
        }
    }

    /// Fetch background messages without replacing optimistic or streamed rows.
    func refreshInBackground() async {
        guard !isSending, !isSubmittingForm, !isLoadingConversation else { return }
        let requestID = conversationRequestID
        let selectedID = conversation.id
        do {
            let list = try await loadConversationList()
            guard requestID == conversationRequestID, !isSending, !isSubmittingForm, !isLoadingConversation else { return }
            conversationList = list
            conversationListStatus = .success
            if let updated = list.conversations.first(where: { $0.id == selectedID }) { conversation = updated }
            guard !conversation.isNew else { return }
            let response = try await loadMessages(selectedID)
            guard requestID == conversationRequestID, !isSending, !isSubmittingForm, !isLoadingConversation else { return }
            messages = response
        } catch {
            // A periodic refresh should not interrupt the composer with an error.
        }
    }

    func fetchConversation(id: Int) async {
        guard let selected = conversationList.conversations.first(where: { $0.id == id }) else {
            lastError = "This conversation is no longer available."
            return
        }
        startNewChat()
        conversation = selected
        isLoadingConversation = true
        let requestID = conversationRequestID
        defer {
            if conversationRequestID == requestID { isLoadingConversation = false }
        }
        do {
            let response = try await loadMessages(id)
            guard conversationRequestID == requestID else { return }
            messages = response
        } catch {
            guard conversationRequestID == requestID else { return }
            lastError = error.localizedDescription
        }
    }

    func sendMessage(text: String) async {
        let outgoing = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !outgoing.isEmpty, !isSending, !isSubmittingForm, !isLoadingConversation else { return }
        let draft = messages.reversed().compactMap(\.form).first { $0.state == "draft" }
        let formInput = draft.flatMap { form in
            let changed = fields(for: form)
            return changed == form.fields ? nil : ChatFormInput(id: form.id, revision: form.revision, fields: changed)
        }
        let requestID = UUID()
        conversationRequestID = requestID
        isLoadingOlder = false
        isRefreshingTimeline = false
        let pendingConversation = conversation
        isSending = true
        isAwaitingResponse = true
        lastError = nil
        defer {
            if conversationRequestID == requestID {
                isSending = false
                isAwaitingResponse = false
            }
        }

        let userMessage = localMessage(role: "user", content: outgoing)
        messages.append(userMessage)
        lastSubmittedMessageID = userMessage.id
        var assistantIndex: Int?
        var loadedSelectedHistory = false
        do {
            let reply: AsyncThrowingStream<APIClient.Chat.StreamEvent, Error> = if let formInput {
                APIClient.Chat.streamMessage(conversation: pendingConversation, content: outgoing, formDraft: formInput)
            } else {
                streamMessage(pendingConversation, outgoing)
            }
            for try await event in reply {
                // The user can navigate while an old request is still finishing.
                guard conversationRequestID == requestID, !Task.isCancelled else { return }
                switch event {
                case .accepted(let saved):
                    if conversation.id != saved.conversationId {
                        conversation = Conversation(conversationId: saved.conversationId, title: "Max")
                    }
                    if let index = messages.firstIndex(where: { $0.id == userMessage.id }) {
                        messages[index] = saved
                    }
                    lastSubmittedMessageID = saved.id
                    loadedSelectedHistory = true
                case .conversation(let conversationID):
                    guard pendingConversation.isNew else { continue }
                    conversation = Conversation(conversationId: conversationID)
                    do {
                        let history = try await loadMessages(conversationID)
                        guard conversationRequestID == requestID, !Task.isCancelled else { return }
                        // History can already contain the completed reply when the
                        // stream is buffered or the provider finishes before this GET.
                        // Keep prior turns and the submitted user row; the current
                        // assistant reply belongs exclusively to the stream below.
                        if let submittedIndex = history.lastIndex(where: {
                            $0.isFromUser && $0.content == outgoing
                        }) {
                            messages = Array(history.prefix(through: submittedIndex))
                            lastSubmittedMessageID = history[submittedIndex].id
                            assistantIndex = nil
                            loadedSelectedHistory = true
                        }
                    } catch {
                        guard conversationRequestID == requestID, !Task.isCancelled else { return }
                        lastError = error.localizedDescription
                    }
                    await fetchAllConversations()
                case .chunk(let piece):
                    guard !piece.isEmpty else { continue }
                    isAwaitingResponse = false
                    if let index = assistantIndex {
                        messages[index].content += piece
                    } else {
                        assistantIndex = messages.count
                        messages.append(localMessage(role: "assistant", content: piece))
                    }
                case .done(let response):
                    isAwaitingResponse = false
                    if let index = assistantIndex {
                        messages[index] = response
                    } else {
                        messages.append(response)
                    }
                    if let form = response.form {
                        formEdits[form.id] = nil
                        for index in messages.indices where messages[index].id != response.id && messages[index].form?.id == form.id {
                            messages[index].form = nil
                        }
                    }
                    if pendingConversation.isNew {
                        // Older servers may not send the early conversation event.
                        if conversation.isNew {
                            conversation = Conversation(conversationId: response.conversationId)
                        }
                        await fetchAllConversations()
                        if !loadedSelectedHistory {
                            let history = try await loadMessages(response.conversationId)
                            guard conversationRequestID == requestID, !Task.isCancelled else { return }
                            messages = history
                            lastSubmittedMessageID = history.last(where: \.isFromUser)?.id
                        }
                    }
                    if formInput != nil, response.form == nil {
                        await reloadFormHistory(conversation.id, requestID: requestID)
                    }
                }
            }
        } catch {
            guard conversationRequestID == requestID, !Task.isCancelled else { return }
            if formInput != nil {
                await reloadFormHistory(conversation.id, requestID: requestID)
            }
            guard conversationRequestID == requestID else { return }
            lastError = error.localizedDescription
        }
    }

    private func localMessage(role: String, content: String) -> MessageResponse {
        // Unique negative IDs distinguish optimistic rows from server rows.
        nextLocalID -= 1
        return MessageResponse(conversationId: conversation.id, id: nextLocalID,
                               role: role, content: content, createdAt: "")
    }
}
