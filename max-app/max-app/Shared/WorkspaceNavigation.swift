// Provenance: HAND-BUILT. Window-local navigation preserves the current chat draft.
import Foundation
import Observation

nonisolated enum WorkspaceDestination: String, CaseIterable {
    case chat = "Chat", goals = "Goals", tasks = "Tasks"
    case calendar = "Calendar", trends = "Trends", settings = "Settings"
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
}
