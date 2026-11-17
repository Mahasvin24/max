// Provenance: HAND-BUILT. Built from: Commands, FocusedValues.
import SwiftUI

extension FocusedValues {
    @Entry var toggleMaxSidebar: (() -> Void)?
}

struct MaxCommands: Commands {
    @FocusedValue(\.toggleMaxSidebar) private var toggleSidebar

    var body: some Commands {
        CommandGroup(before: .sidebar) {
            Button("Toggle Sidebar") { toggleSidebar?() }
                .keyboardShortcut("s", modifiers: [.command, .control])
                .disabled(toggleSidebar == nil)
        }
    }
}
