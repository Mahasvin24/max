// Provenance: HAND-BUILT. Built from: HSplitView, toolbar, focusedSceneValue.
import AppKit
import SwiftUI

/// Window-local state and feature wiring. The break timer lives at app scope.
struct ContentView: View {
    @State private var viewModel = ChatViewModel(loadPage: APIClient.Chat.page)
    @State private var navigation = WorkspaceNavigation()
    @State private var workStore = WorkStore()
    @State private var sidebarVisible = true
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("maxServerURL") private var server = TrialConnection.baseURL

    var body: some View {
        HSplitView {
            if sidebarVisible {
                SidebarView(
                    destination: navigation.destination,
                    onWorkspace: { navigation.show($0) },
                    onToggleSidebar: toggleSidebar
                )
                .frame(minWidth: AppSpacing.sidebarMinimum,
                       idealWidth: AppSpacing.sidebarWidth,
                       maxWidth: AppSpacing.sidebarMaximum)
                .background(InitialSplitPosition(position: AppSpacing.sidebarWidth))
            }

            VStack(spacing: 0) {
                WorkspaceHeader(sidebarVisible: sidebarVisible, onToggleSidebar: toggleSidebar, destination: navigation.destination)
                switch navigation.destination {
                case .routine:
                    RoutineScreen(onTalkToMax: { navigation.show(.chat) })
                case .goals:
                    WorkScreen(store: workStore, onTalkToMax: { navigation.show(.chat) })
                case .tasks:
                    WorkScreen(store: workStore, onTalkToMax: { navigation.show(.chat) }, showsGoals: false)
                case .plans:
                    TrialScreen(page: .plans, onTalkToMax: { navigation.show(.chat) })
                        .id(navigation.destination)
                case .calendar: TrialScreen(page: .calendar).id(navigation.destination)
                case .settings: SettingsScreen()
                case .chat:
                    ChatScreen(viewModel: viewModel, text: $navigation.draft, focusRequest: navigation.focusRequest) {
                        navigation.show(.settings)
                    }
                }
            }
            .frame(minWidth: 580, maxWidth: .infinity, maxHeight: .infinity)
            .background(Color.surface)
        }
        .frame(minWidth: AppSpacing.windowMinimumWidth, minHeight: AppSpacing.windowMinimumHeight)
        .background(Color.surface)
        .containerBackground(Color.surface, for: .window)
        .foregroundStyle(Color.textPrimary)
        .toolbarBackgroundVisibility(.hidden, for: .windowToolbar)
        .focusedSceneValue(\.toggleMaxSidebar, toggleSidebar)
        .task(id: scenePhase) {
            guard scenePhase == .active else { return }
            while !Task.isCancelled {
                await viewModel.refreshTimeline()
                try? await Task.sleep(for: .seconds(15))
            }
        }
        .onChange(of: server) {
            workStore = WorkStore()
            navigation.draft = ""
            viewModel.startNewChat()
            if scenePhase == .active { Task { await viewModel.openTimeline() } }
        }
        .onChange(of: RoutineStore.shared.requestedConversationID, initial: true) { _, id in
            guard id != nil else { return }
            RoutineStore.shared.requestedConversationID = nil
            navigation.show(.chat)
            Task { await viewModel.refreshTimeline() }
        }
    }

    private func toggleSidebar() { sidebarVisible.toggle() }
}

/// `HSplitView` does not expose its divider position. Its flexible frame also
/// treats `idealWidth` as a fallback rather than an initial width, so set the
/// native divider once while leaving the sidebar resizable afterward.
private struct InitialSplitPosition: NSViewRepresentable {
    let position: CGFloat

    func makeCoordinator() -> Coordinator {
        Coordinator()
    }

    func makeNSView(context: Context) -> SplitPositionProbe {
        let probe = SplitPositionProbe()
        probe.onMoveToWindow = { [weak coordinator = context.coordinator] probe in
            Task { @MainActor in
                coordinator?.apply(position: position, from: probe)
            }
        }
        return probe
    }

    func updateNSView(_ probe: SplitPositionProbe, context: Context) {
        Task { @MainActor in
            context.coordinator.apply(position: position, from: probe)
        }
    }

    final class Coordinator {
        private var hasAppliedPosition = false

        func apply(position: CGFloat, from probe: NSView) {
            guard !hasAppliedPosition else { return }

            var ancestor = probe.superview
            while let view = ancestor {
                if let splitView = view as? NSSplitView, splitView.subviews.count > 1 {
                    splitView.setPosition(position, ofDividerAt: 0)
                    hasAppliedPosition = true
                    return
                }
                ancestor = view.superview
            }
        }
    }
}

private final class SplitPositionProbe: NSView {
    var onMoveToWindow: ((SplitPositionProbe) -> Void)?

    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow()
        guard window != nil else { return }
        onMoveToWindow?(self)
    }
}

#Preview {
    ContentView().preferredColorScheme(.dark).frame(width: 1024, height: 670)
}

struct WorkspaceHeader: View {
    let sidebarVisible: Bool
    var onToggleSidebar: () -> Void
    var destination: WorkspaceDestination = .chat

    var body: some View {
        HStack(spacing: AppSpacing.l) {
            if !sidebarVisible {
                Button("Show sidebar", systemImage: "sidebar.left", action: onToggleSidebar)
                    .labelStyle(.iconOnly)
                    .buttonStyle(.icon)
                    .help("Show sidebar")
                Text("Max").font(AppFont.sidebar)
            }
            if destination == .chat {
                Text("Chat")
                    .font(.system(size: 17, weight: .semibold))
                    .accessibilityAddTraits(.isHeader)
            }
            Spacer()
            if destination == .routine { workspaceIndicator }
        }
        .padding(.horizontal, AppSpacing.xl)
        .frame(height: destination == .routine ? 60 : 48)
        .overlay(alignment: .bottom) {
            if destination == .chat { Rectangle().fill(Color.borderSubtle).frame(height: 1) }
        }
    }

    private var workspaceIndicator: some View {
        HStack(spacing: AppSpacing.xs) {
            Text(destination.rawValue)
                .foregroundStyle(Color.textPrimary)
                .padding(.horizontal, AppSpacing.m)
                .padding(.vertical, AppSpacing.s)
                .background(Color.surfaceSelected, in: .rect(cornerRadius: AppRadius.control))
                .accessibilityAddTraits(.isSelected)
            Button("Tools") {}.disabled(true).help("Tools — not available yet")
                .padding(.horizontal, AppSpacing.m)
        }
        .font(AppFont.segment)
        .buttonStyle(.plain)
        .foregroundStyle(Color.textSecondary)
        .padding(AppSpacing.xs)
        .background(Color.surfaceSecondary, in: .rect(cornerRadius: AppRadius.row))
    }
}
