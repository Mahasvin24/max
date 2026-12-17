import Foundation
import Observation

nonisolated struct TimelineScrollMetrics: Equatable {
    var contentHeight: CGFloat = 0
    var offset: CGFloat = 0
}

@MainActor
@Observable
final class ChatViewModel {
    typealias PageLoader = (Int?, Int?) async throws -> [MessageResponse]
    typealias MessageStream = (String, ChatFormInput?) -> AsyncThrowingStream<APIClient.Chat.StreamEvent, Error>

    private(set) var messages: [MessageResponse] = []
    private(set) var lastSubmittedMessageID: Int?
    private(set) var hasOlderMessages = false
    private(set) var isLoadingOlder = false
    private(set) var timelineLoaded = false
    private(set) var connectionIssue: ChatConnectionIssue?
    private(set) var isLoadingConversation = false
    private(set) var isSending = false
    private(set) var isAwaitingResponse = false
    private(set) var lastError: String?
    private(set) var formError: String?
    private(set) var isSubmittingForm = false

    @ObservationIgnored private let loadPage: PageLoader
    @ObservationIgnored private let streamMessage: MessageStream
    private var formEdits: [Int: (revision: Int, fields: ChatFormFields)] = [:]
    private var requestID = UUID()
    private var isRefreshing = false
    private var refreshCursor = 0
    private var nextLocalID = 0

    init(loadPage: @escaping PageLoader = APIClient.Chat.page,
         streamMessage: @escaping MessageStream = APIClient.Chat.streamMessage) {
        self.loadPage = loadPage
        self.streamMessage = streamMessage
    }

    func dismissError() { lastError = nil }

    func fields(for form: ChatForm) -> ChatFormFields {
        guard let edit = formEdits[form.id], edit.revision == form.revision else { return form.fields }
        return edit.fields
    }

    func editForm(_ form: ChatForm, fields: ChatFormFields) {
        formError = nil
        formEdits[form.id] = (form.revision, fields)
    }

    func submitForm(_ form: ChatForm, discard: Bool = false) async {
        guard !isSending, !isSubmittingForm, !isLoadingConversation else { return }
        let id = requestID
        isSubmittingForm = true
        formError = nil
        defer { if id == requestID { isSubmittingForm = false } }
        let input = ChatFormInput(id: form.id, revision: form.revision, fields: fields(for: form))
        do {
            let result = try await APIClient.Chat.updateForm(input: input, discard: discard)
            guard id == requestID else { return }
            formEdits[form.id] = nil
            if let index = messages.firstIndex(where: { $0.form?.id == form.id }) {
                messages[index].form = result
            }
        } catch APIError.requestFailed(let code, _) {
            guard id == requestID else { return }
            if code == 409 {
                await reloadForm(id)
                guard id == requestID else { return }
                formError = "The draft changed. Review the latest version and try again."
            } else if code == 503 {
                formError = "Connect Google Calendar in Settings, then try again."
            } else {
                formError = "Check the form and try again."
            }
        } catch {
            guard id == requestID else { return }
            formError = error.localizedDescription
        }
    }

    private func reloadForm(_ id: UUID) async {
        guard let anchor = messages.first(where: { $0.form?.state == "draft" || $0.form?.state == "submitting" })?.id,
              anchor > 0, let incoming = try? await loadPage(nil, anchor - 1),
              id == requestID, !Task.isCancelled else { return }
        merge(incoming)
    }

    func openTimeline() async {
        guard !timelineLoaded, !isLoadingConversation else { return }
        let id = requestID
        isLoadingConversation = true
        defer { if id == requestID { isLoadingConversation = false } }
        do {
            let page = try await loadPage(nil, nil)
            guard id == requestID, !Task.isCancelled else { return }
            messages = page
            refreshCursor = page.last?.id ?? 0
            hasOlderMessages = page.count == 50
            connectionIssue = nil
            timelineLoaded = true
        } catch {
            guard id == requestID, !Task.isCancelled else { return }
            connectionIssue = ChatConnectionIssue(error)
        }
    }

    func loadOlderMessages() async -> Bool {
        guard hasOlderMessages, !isLoadingOlder, !isSending,
              let first = messages.first(where: { $0.id > 0 })?.id else { return false }
        let id = requestID
        isLoadingOlder = true
        defer { if id == requestID { isLoadingOlder = false } }
        do {
            let incoming = try await loadPage(first, nil)
            guard id == requestID, !Task.isCancelled else { return false }
            hasOlderMessages = incoming.count == 50
            merge(incoming)
            return !incoming.isEmpty
        } catch {
            if id == requestID, !Task.isCancelled { lastError = error.localizedDescription }
            return false
        }
    }

    func refreshTimeline() async {
        guard !isSending, !isSubmittingForm, !isLoadingOlder, !isRefreshing else { return }
        guard timelineLoaded else {
            if connectionIssue == nil { await openTimeline() }
            return
        }
        let id = requestID
        isRefreshing = true
        defer { if id == requestID { isRefreshing = false } }
        do {
            while !Task.isCancelled {
                let incoming = try await loadPage(nil, refreshCursor)
                guard id == requestID, !isSending, !isSubmittingForm, !Task.isCancelled else { return }
                merge(incoming)
                if let last = incoming.last { refreshCursor = last.id }
                if incoming.count < 50 { break }
            }
            let cutoff = Date().addingTimeInterval(-24 * 60 * 60)
            messages.removeAll { row in row.timestamp.map { $0 < cutoff } ?? false }
            await reloadForm(id)
        } catch {
            // Keep the last successful timeline and retry on the next refresh.
        }
    }

    private func merge(_ incoming: [MessageResponse]) {
        guard !incoming.isEmpty else { return }
        var saved = Dictionary(uniqueKeysWithValues: messages.filter { $0.id > 0 }.map { ($0.id, $0) })
        let forms = Dictionary(incoming.compactMap { row in row.form.map { ($0.id, row.id) } }, uniquingKeysWith: max)
        for row in incoming { saved[row.id] = row }
        for (id, var row) in saved {
            if let form = row.form, let newer = forms[form.id], id < newer {
                row.form = nil
                saved[id] = row
            }
        }
        messages = saved.values.sorted { $0.id < $1.id } + messages.filter { $0.id < 0 }
    }

    func resetConnection() {
        requestID = UUID()
        messages = []
        formEdits = [:]
        hasOlderMessages = false
        isLoadingOlder = false
        isRefreshing = false
        timelineLoaded = false
        connectionIssue = nil
        refreshCursor = 0
        lastSubmittedMessageID = nil
        isLoadingConversation = false
        isSending = false
        isAwaitingResponse = false
        isSubmittingForm = false
        lastError = nil
        formError = nil
    }

    func sendMessage(text: String) async {
        let outgoing = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !outgoing.isEmpty, !isSending, !isSubmittingForm, !isLoadingConversation else { return }
        let formInput = messages.reversed().compactMap(\.form).first { $0.state == "draft" }.flatMap { form in
            let draft = fields(for: form)
            return draft == form.fields ? nil : ChatFormInput(id: form.id, revision: form.revision, fields: draft)
        }
        let id = UUID()
        requestID = id
        isLoadingOlder = false
        isRefreshing = false
        isSending = true
        isAwaitingResponse = true
        lastError = nil
        defer {
            if requestID == id {
                isSending = false
                isAwaitingResponse = false
            }
        }
        let local = localMessage(role: "user", content: outgoing)
        messages.append(local)
        lastSubmittedMessageID = local.id
        var assistantIndex: Int?
        do {
            for try await event in streamMessage(outgoing, formInput) {
                guard id == requestID, !Task.isCancelled else { return }
                switch event {
                case .accepted(let saved):
                    if let index = messages.firstIndex(where: { $0.id == local.id }) { messages[index] = saved }
                    lastSubmittedMessageID = saved.id
                case .chunk(let text):
                    guard !text.isEmpty else { continue }
                    isAwaitingResponse = false
                    if let assistantIndex { messages[assistantIndex].content += text }
                    else {
                        assistantIndex = messages.count
                        messages.append(localMessage(role: "assistant", content: text))
                    }
                case .done(let reply):
                    isAwaitingResponse = false
                    if let assistantIndex { messages[assistantIndex] = reply } else { messages.append(reply) }
                    if lastSubmittedMessageID != local.id { merge([reply]) }
                    if let form = reply.form { formEdits[form.id] = nil }
                    if formInput != nil, reply.form == nil { await reloadForm(id) }
                }
            }
        } catch {
            guard id == requestID, !Task.isCancelled else { return }
            if formInput != nil { await reloadForm(id) }
            if id == requestID { lastError = error.localizedDescription }
        }
    }

    private func localMessage(role: String, content: String) -> MessageResponse {
        nextLocalID -= 1
        return MessageResponse(conversationId: 0, id: nextLocalID, role: role, content: content, createdAt: "")
    }
}
