import Foundation
import Testing
@testable import MaxChatState

struct ChatTransportTests {
    @Test func serverDefaultsToLocalAndPreservesCustomConnections() {
        #expect(TrialConnection.resolvedServer(nil) == "http://127.0.0.1:5000")
        #expect(TrialConnection.resolvedServer("https://riddlist.pythonanywhere.com/") == "http://127.0.0.1:5000")
        #expect(TrialConnection.resolvedServer("https://max.example.com") == "https://max.example.com")
    }

    @Test func serverErrorIsThrownInsteadOfRenderedAsAssistantText() throws {
        let message = "Max couldn't finish this reply. Any routine changes already completed were kept. Please try again."
        let data = try JSONSerialization.data(withJSONObject: ["message": message])
        do {
            _ = try APIClient.Chat.decodeStreamEvent(name: "error", payload: String(decoding: data, as: UTF8.self))
            Issue.record("A server error must fail the stream")
        } catch APIError.agentResponseFailed(let explanation) {
            #expect(explanation == message)
        }
    }

    @Test func malformedErrorPayloadDoesNotBecomeAReply() {
        do {
            _ = try APIClient.Chat.decodeStreamEvent(name: "error", payload: "bad json")
            Issue.record("Invalid error metadata must fail the stream")
        } catch APIError.decodingFailed {
            // Expected: no assistant text or false completion.
        } catch { Issue.record("Unexpected error: \(error)") }
    }

    @Test func conversationTextAndCompletionKeepTheirExistingWireFormat() throws {
        let selection = try APIClient.Chat.decodeStreamEvent(name: "conversation", payload: #"{"conversation_id":42}"#)
        guard case .conversation(42) = selection else { Issue.record("Lost conversation metadata"); return }
        let chunk = try APIClient.Chat.decodeStreamEvent(name: nil, payload: "Hello")
        guard case .chunk("Hello") = chunk else { Issue.record("Lost streamed content"); return }
        let done = try APIClient.Chat.decodeStreamEvent(name: "done", payload: #"{"conversation_id":42,"id":100,"role":"assistant","content":"Hello","created_at":""}"#)
        guard case .done(let message) = done else { Issue.record("Lost completion metadata"); return }
        #expect(message.conversationId == 42)
        #expect(message.content == "Hello")
    }
}
