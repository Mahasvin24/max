import Foundation
import Observation

@MainActor
@Observable
final class ChatViewModel {
    typealias MessageStream = (Conversation, String) -> AsyncThrowingStream<APIClient.Chat.StreamEvent, Error>
    typealias ConversationListLoader = () async throws -> ConversationList
    typealias MessageLoader = (Int) async throws -> [MessageResponse]

    private(set) var conversationList = ConversationList()
    private(set) var conversation: Conversation
    private(set) var messages: [MessageResponse] = []
    private(set) var lastSubmittedMessageID: Int?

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
    private var conversationRequestID = UUID()
    private var listRequestID = UUID()
    private var nextLocalID = 0

    init(conversation: Conversation = Conversation(),
         loadConversationList: @escaping ConversationListLoader = APIClient.Chat.allConversations,
         loadMessages: @escaping MessageLoader = APIClient.Chat.messages(conversationId:),
         streamMessage: @escaping MessageStream = APIClient.Chat.streamMessage) {
        self.conversation = conversation
        self.loadConversationList = loadConversationList
        self.loadMessages = loadMessages
        self.streamMessage = streamMessage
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
        guard let history = try? await loadMessages(selected),
              requestID == conversationRequestID, selected == conversation.id else { return }
        messages = history
        lastSubmittedMessageID = history.last(where: \.isFromUser)?.id
    }

    /// Invalidates pending work before clearing the visible conversation.
    func startNewChat() {
        conversationRequestID = UUID()
        conversation = Conversation()
        messages = []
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

    func deleteConversation(id: Int) async {
        let contextID = conversationRequestID
        do {
            try await APIClient.Chat.deleteConversation(conversationId: id)
        } catch {
            if conversationRequestID == contextID { lastError = error.localizedDescription }
            return
        }
        if conversation.id == id { startNewChat() }
        await fetchAllConversations()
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
