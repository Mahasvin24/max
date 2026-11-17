import Foundation
import Testing
@testable import MaxChatState

struct ChatTransportTests {
    @Test func serverDefaultsToLocalAndPreservesCustomConnections() {
        #expect(TrialConnection.resolvedServer(nil) == "http://127.0.0.1:8000")
        #expect(TrialConnection.resolvedServer("https://riddlist.pythonanywhere.com/") == "http://127.0.0.1:8000")
        #expect(TrialConnection.resolvedServer("http://127.0.0.1:5000/") == TrialConnection.localServer)
        #expect(TrialConnection.resolvedServer("http://localhost:5000") == TrialConnection.localServer)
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
        #expect(message.form == nil)
    }

    @Test func conversationEventCarriesSavedUserMetadata() throws {
        let event = try APIClient.Chat.decodeStreamEvent(name: "conversation", payload: #"""
        {"conversation_id":42,"message":{"conversation_id":42,"id":101,"role":"user","content":"Same","created_at":"2030-01-07T10:00:00.123456+00:00","source":"telegram"}}
        """#)
        guard case .accepted(let message) = event else {
            Issue.record("Expected the persisted user row")
            return
        }
        #expect(message.id == 101)
        #expect(message.source == "telegram")
        let parsed = try #require(message.timestamp)
        #expect(abs(parsed.timeIntervalSince1970 - 1_894_010_400.123456) < 0.001)
    }

    @Test func eventFormDecodesFromCompletionAndEncodesClearedFields() throws {
        let event = try APIClient.Chat.decodeStreamEvent(name: "done", payload: #"""
        {"conversation_id":42,"id":100,"role":"assistant","content":"Details","created_at":"","form":{"id":5,"kind":"calendar_event","revision":2,"state":"draft","timezone":"UTC","fields":{"title":"Seminar"}}}
        """#)
        guard case .done(let message) = event, let form = message.form else {
            Issue.record("Expected an event form on the saved message")
            return
        }
        #expect(form.id == 5)
        #expect(form.fields.title == "Seminar")
        let data = try JSONEncoder().encode(ChatFormInput(id: form.id, revision: form.revision, fields: form.fields))
        let object = try #require(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let fields = try #require(object["fields"] as? [String: Any])
        #expect(fields["location"] is NSNull)
    }
}
