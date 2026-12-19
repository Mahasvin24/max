// Provenance: HAND-BUILT. Built from: HSplitView, toolbar, focusedSceneValue.
import AppKit
import SwiftUI

/// Window-local state and feature wiring.
struct ContentView: View {
    @State private var viewModel = ChatViewModel()
    @State private var navigation = WorkspaceNavigation()
    @State private var workStore = WorkStore()
    @State private var sidebarVisible = true
    @Environment(\.scenePhase) private var scenePhase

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
                case .goals:
                    WorkScreen(store: workStore, onTalkToMax: { navigation.show(.chat) })
                case .tasks:
                    WorkScreen(store: workStore, onTalkToMax: { navigation.show(.chat) }, showsGoals: false).id("tasks")
                case .calendar: CalendarScreen(page: .calendar, onTalkToMax: { navigation.show(.chat) })
                case .trends: TrendsScreen()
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
        .onReceive(NotificationCenter.default.publisher(for: .maxConnectionChanged)) { _ in
            workStore = WorkStore()
            navigation.draft = ""
            viewModel.resetConnection()
            if scenePhase == .active { Task { await viewModel.openTimeline() } }
        }
        .onReceive(NotificationCenter.default.publisher(for: .maxOpenChat)) { _ in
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
        }
        .padding(.horizontal, AppSpacing.xl)
        .frame(height: 48)
        .overlay(alignment: .bottom) {
            if destination == .chat { Rectangle().fill(Color.borderSubtle).frame(height: 1) }
        }
    }
}
