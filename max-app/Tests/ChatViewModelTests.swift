import Foundation
import Testing
@testable import MaxChatState

@MainActor
struct ChatViewModelTests {
    private func model(_ source: TestStream) -> ChatViewModel {
        ChatViewModel(streamMessage: { _, _ in
            source.callCount += 1
            return source.stream
        })
    }

    @Test func backgroundRefreshLoadsTheSharedTimeline() async {
        let model = ChatViewModel(loadPage: { _, _ in
            [MessageResponse(conversationId: 1, id: 12, role: "assistant", content: "Homework reminder", createdAt: "")]
        })
        await model.refreshTimeline()
        #expect(model.messages.last?.content == "Homework reminder")
    }

    @Test func backgroundRefreshDoesNotReplaceStreamingMessage() async throws {
        let source = TestStream()
        var loadCount = 0
        let model = ChatViewModel(loadPage: { _, _ in loadCount += 1; return [] },
            streamMessage: { _, _ in source.stream })
        let task = Task { await model.sendMessage(text: "Hello") }
        try await eventually { model.isSending }
        await model.refreshTimeline()
        #expect(loadCount == 0)
        #expect(model.messages.first?.content == "Hello")
        source.continuation.yield(.done(response("Hi")))
        source.continuation.finish()
        await task.value
    }

    @Test func startupAccessErrorOffersRecoveryAndRetryClearsIt() async {
        var attempts = 0
        let model = ChatViewModel(
            loadPage: { _, _ in
                attempts += 1
                if attempts == 1 { throw APIError.requestFailed(statusCode: 403, message: nil) }
                return []
            }
        )
        await model.openTimeline()
        #expect(!model.timelineLoaded)
        #expect(model.connectionIssue?.detail.contains("API token") == true)
        #expect(model.lastError == nil)

        await model.openTimeline()
        #expect(model.timelineLoaded)
        #expect(model.connectionIssue == nil)
    }

    @Test func sharedTimelinePagesOlderRowsAndReconcilesRepeatedTextByID() async throws {
        let source = TestStream()
        func row(_ id: Int, _ content: String = "Same", role: String = "user") -> MessageResponse {
            MessageResponse(conversationId: 42, id: id, role: role, content: content, createdAt: "")
        }
        var requests: [(Int?, Int?)] = []
        let model = ChatViewModel(
            loadPage: { before, after in
                requests.append((before, after))
                if before != nil { return [row(1)] }
                if after != nil { return [row(52), row(53), row(54, "Reply", role: "assistant")] }
                return (2...51).map { row($0) }
            }, streamMessage: { _, _ in source.stream })
        await model.openTimeline()
        #expect(model.messages.map(\.id) == Array(2...51))
        #expect(model.hasOlderMessages)
        let loaded = await model.loadOlderMessages()
        #expect(loaded)
        #expect(!model.hasOlderMessages)
        #expect(requests[1].0 == 2)

        let turn = Task { await model.sendMessage(text: "Same") }
        try await eventually { model.isAwaitingResponse }
        source.continuation.yield(.accepted(row(53)))
        source.continuation.yield(.chunk("Reply"))
        source.continuation.yield(.done(row(54, "Reply", role: "assistant")))
        source.continuation.finish()
        await turn.value
        #expect(model.lastSubmittedMessageID == 53)
        #expect(model.messages.suffix(2).map(\.id) == [53, 54])

        await model.refreshTimeline()
        #expect(requests[2].1 == 51)
        #expect(model.messages.map(\.id) == Array(1...54))
    }

    @Test func emptyMessagesDoNotStartRequests() async {
        let source = TestStream()
        let model = model(source)
        await model.sendMessage(text: " \n ")
        #expect(source.callCount == 0)
        #expect(model.messages.isEmpty)
        #expect(!model.isSending)
    }

    @Test func waitingAndStreamingStayBusyUntilCompletion() async throws {
        let source = TestStream()
        let model = model(source)
        let task = Task { await model.sendMessage(text: " Hello ") }
        try await eventually { model.isAwaitingResponse }
        #expect(model.isSending)
        #expect(model.messages.first?.content == "Hello")
        #expect(model.lastSubmittedMessageID == model.messages.first?.id)
        await model.sendMessage(text: "Duplicate while waiting")
        #expect(source.callCount == 1)

        source.continuation.yield(.chunk(""))
        source.continuation.yield(.chunk("First"))
        try await eventually { model.messages.last?.content == "First" }
        #expect(!model.isAwaitingResponse)
        #expect(model.isSending)
        await model.sendMessage(text: "Duplicate while streaming")
        #expect(source.callCount == 1)
        source.continuation.yield(.chunk(" second"))
        source.continuation.yield(.done(response("First second")))
        source.continuation.finish()
        await task.value
        #expect(!model.isSending)
        #expect(!model.isAwaitingResponse)
        #expect(model.messages.count == 2)
        #expect(model.messages.last?.id == 100)
        #expect(model.messages.last?.content == "First second")
    }

    @Test func completionWithoutChunksReplacesWaiting() async throws {
        let source = TestStream()
        let model = model(source)
        let task = Task { await model.sendMessage(text: "Hello") }
        try await eventually { model.isAwaitingResponse }
        source.continuation.yield(.done(response("Complete response")))
        source.continuation.finish()
        await task.value
        #expect(model.messages.last?.content == "Complete response")
        #expect(!model.isAwaitingResponse)
        #expect(!model.isSending)
    }

    @Test func failurePreservesPartialReplyAndUnlocksComposer() async throws {
        let source = TestStream()
        let model = model(source)
        let task = Task { await model.sendMessage(text: "Hello") }
        try await eventually { model.isAwaitingResponse }
        source.continuation.yield(.chunk("Partial"))
        source.continuation.finish(throwing: TestFailure.disconnected)
        await task.value
        #expect(model.messages.last?.content == "Partial")
        #expect(model.lastError != nil)
        #expect(!model.isSending)
        #expect(!model.isAwaitingResponse)
        model.dismissError()
        #expect(model.lastError == nil)
    }

    @Test func failureBeforeFirstChunkUnlocksComposer() async throws {
        let source = TestStream()
        let model = model(source)
        let task = Task { await model.sendMessage(text: "Hello") }
        try await eventually { model.isAwaitingResponse }
        source.continuation.finish(throwing: TestFailure.disconnected)
        await task.value
        #expect(model.messages.count == 1)
        #expect(model.lastError != nil)
        #expect(!model.isSending)
        #expect(!model.isAwaitingResponse)
    }

    @Test func lateReplyCannotOverwriteReconnectedTimeline() async throws {
        let source = TestStream()
        let model = model(source)
        let task = Task { await model.sendMessage(text: "Old chat") }
        try await eventually { model.isAwaitingResponse }
        model.resetConnection()
        #expect(model.lastSubmittedMessageID == nil)
        source.continuation.yield(.chunk("Late text"))
        source.continuation.yield(.done(response("Late response")))
        source.continuation.finish()
        await task.value
        #expect(model.messages.isEmpty)
        #expect(model.lastError == nil)
        #expect(!model.isSending)
    }

    @Test func oldRequestCleanupCannotUnlockNewRequest() async throws {
        let old = TestStream()
        let current = TestStream()
        var calls = 0
        let model = ChatViewModel(streamMessage: { _, _ in
            calls += 1
            return calls == 1 ? old.stream : current.stream
        })
        let oldTask = Task { await model.sendMessage(text: "Old") }
        try await eventually { model.isAwaitingResponse }
        model.resetConnection()
        let newTask = Task { await model.sendMessage(text: "New") }
        try await eventually { calls == 2 }
        old.continuation.finish(throwing: TestFailure.disconnected)
        await oldTask.value
        #expect(model.isSending)
        #expect(model.isAwaitingResponse)
        #expect(model.lastError == nil)
        #expect(model.messages.map(\.content) == ["New"])
        current.continuation.finish()
        await newTask.value
        #expect(!model.isSending)
    }

    @Test func agentErrorUnlocksComposerAndPreservesPartialReply() async throws {
        let source = TestStream()
        let model = model(source)
        let task = Task { await model.sendMessage(text: "Update my task") }
        try await eventually { model.isAwaitingResponse }
        source.continuation.yield(.chunk("Here is what changed"))
        let explanation = "Max couldn't finish this reply. Any completed task changes were kept."
        source.continuation.finish(throwing: APIError.agentResponseFailed(explanation))
        await task.value
        #expect(!model.isSending)
        #expect(!model.isAwaitingResponse)
        #expect(model.lastError == explanation)
        #expect(model.messages.last?.content == "Here is what changed")
    }

    private func response(_ content: String) -> MessageResponse {
        MessageResponse(conversationId: 42, id: 100, role: "assistant", content: content, createdAt: "")
    }

    private func eventually(_ condition: () -> Bool) async throws {
        let deadline = ContinuousClock.now + .seconds(2)
        while !condition() {
            guard ContinuousClock.now < deadline else { throw TestFailure.timedOut }
            try await Task.sleep(for: .milliseconds(1))
        }
    }
}

@MainActor
private final class TestStream {
    let stream: AsyncThrowingStream<APIClient.Chat.StreamEvent, Error>
    let continuation: AsyncThrowingStream<APIClient.Chat.StreamEvent, Error>.Continuation
    var callCount = 0

    init() {
        (stream, continuation) = AsyncThrowingStream.makeStream()
    }
}

private enum TestFailure: Error { case disconnected, timedOut }
