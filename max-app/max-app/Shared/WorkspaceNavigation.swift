// Provenance: HAND-BUILT. Window-local navigation preserves the current chat draft.
import Foundation
import Observation

nonisolated enum WorkspaceDestination: String, CaseIterable {
    case chat = "Chat", routine = "Routine", goals = "Goals"
    case plans = "Plans", calendar = "Calendar", trends = "Trends", connection = "Connection"
}

@MainActor
@Observable
final class WorkspaceNavigation {
    var destination: WorkspaceDestination = .chat
    var draft = ""
    var focusRequest = 0

    func show(_ destination: WorkspaceDestination) {
        self.destination = destination
        if destination == .chat { focusRequest += 1 }
    }

    func newChat(using model: ChatViewModel) {
        model.startNewChat()
        draft = ""
        show(.chat)
    }

    func selectConversation(_ id: Int, using model: ChatViewModel) async {
        show(.chat)
        guard id != model.conversation.id else { return }
        draft = ""
        await model.fetchConversation(id: id)
    }
}
