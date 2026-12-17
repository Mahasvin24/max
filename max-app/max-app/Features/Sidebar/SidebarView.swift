// Provenance: HAND-BUILT. Built from: ScrollView, LazyVStack, Button, FocusState.
import SwiftUI

struct SidebarView: View {
    var destination: WorkspaceDestination = .chat
    var onWorkspace: (WorkspaceDestination) -> Void = { _ in }
    var onToggleSidebar: () -> Void

    @FocusState private var focusedDestination: WorkspaceDestination?

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: AppSpacing.m) {
                LogoMark(size: 24)
                Text(Constants.maxString).font(AppFont.sidebarHeader)
                Spacer()
                Button("Hide sidebar", systemImage: "sidebar.left", action: onToggleSidebar)
                    .labelStyle(.iconOnly)
                    .buttonStyle(IconButtonStyle(foreground: .sidebarForeground))
                    .help("Hide sidebar")
            }
            .padding(.horizontal, AppSpacing.xl)
            .frame(height: 72)

            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: AppSpacing.sidebarRowGap) {
                        workspaceRow(.chat, icon: "bubble.left")
                        workspaceRow(.routine, icon: "checklist")
                        workspaceRow(.tasks, icon: "checkmark.square")
                        workspaceRow(.goals, icon: "target")
                        workspaceRow(.plans, icon: "list.bullet.rectangle")
                        workspaceRow(.calendar, icon: "calendar")
                    }
                    .padding(.horizontal, AppSpacing.s)
                    .padding(.bottom, AppSpacing.l)
                }
                .onChange(of: focusedDestination) { _, id in
                    if let id { proxy.scrollTo(id) }
                }
            }
            .onMoveCommand(perform: moveSelection)

            HStack(spacing: AppSpacing.m) {
                Text(String(Constants.userNameString.prefix(1)))
                    .font(AppFont.caption)
                    .frame(width: 30, height: 30)
                    .background(Color.surfaceSelected, in: .circle)
                    .accessibilityHidden(true)
                Text(Constants.userNameString).font(AppFont.caption)
                Spacer()
                Button("Settings", systemImage: "gearshape") { onWorkspace(.settings) }
                    .labelStyle(.iconOnly)
                    .buttonStyle(IconButtonStyle(foreground: destination == .settings ? .textPrimary : .sidebarForeground))
                    .background(destination == .settings ? Color.surfaceSelected : .clear,
                                in: .rect(cornerRadius: AppRadius.control))
                    .accessibilityAddTraits(destination == .settings ? .isSelected : [])
                    .help("Settings")
            }
            .padding(AppSpacing.l)
        }
        .foregroundStyle(Color.textPrimary)
        .background(Color.surfaceSecondary)
    }

    private var destinations: [WorkspaceDestination] { [.chat, .routine, .tasks, .goals, .plans, .calendar] }

    private func workspaceRow(_ value: WorkspaceDestination, icon: String) -> some View {
        Button { onWorkspace(value) } label: { Label(value.rawValue, systemImage: icon) }
            .buttonStyle(RowButtonStyle(isSelected: destination == value, isFocused: focusedDestination == value))
            .focused($focusedDestination, equals: value)
            .accessibilityAddTraits(destination == value ? .isSelected : [])
            .id(value)
    }

    private func moveSelection(_ direction: MoveCommandDirection) {
        guard direction == .up || direction == .down else { return }
        let current = destinations.firstIndex(of: focusedDestination ?? destination) ?? 0
        let index = min(max(current + (direction == .down ? 1 : -1), 0), destinations.count - 1)
        focusedDestination = destinations[index]
        onWorkspace(destinations[index])
    }
}

#Preview {
    SidebarView(onToggleSidebar: {})
        .frame(width: 228, height: 620)
        .preferredColorScheme(.dark)
}
