// swift-tools-version: 6.2
import PackageDescription

// A dependency-free test target for the same chat state and transport sources used by Xcode.
let package = Package(
    name: "MaxChatState",
    platforms: [.macOS("26.4")],
    targets: [
        .target(
            name: "MaxChatState",
            path: "max-app",
            exclude: [
                "App", "AppIcon.icon", "Assets.xcassets", "ContentView.swift",
                "Features/Trial", "Features/Trends", "Features/Settings", "Features/Work/WorkScreen.swift",
                "Features/Work/WorkTaskEditor.swift", "Features/BreakTimer", "Features/Routine/RoutineScreen.swift",
                "Features/Routine/RoutineStore.swift", "Features/Sidebar", "Features/Chat/ChatScreen.swift",
                "Features/Chat/Components", "Shared/DesignSystem"
            ],
            sources: ["Features/Work/WorkModels.swift", "Features/Work/WorkStore.swift", "Shared/WorkspaceNavigation.swift", "Features/Chat/ChatViewModel.swift", "Shared/APIClient.swift", "Shared/TrialConnection.swift",
                      "Features/Routine/RoutineModels.swift", "Shared/Schemas.swift", "Shared/Errors.swift", "Shared/Constants.swift"],
            swiftSettings: [.defaultIsolation(MainActor.self)]
        ),
        .testTarget(name: "MaxChatStateTests", dependencies: ["MaxChatState"], path: "Tests")
    ],
    swiftLanguageModes: [.v5]
)
