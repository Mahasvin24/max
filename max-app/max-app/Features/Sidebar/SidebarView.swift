// Provenance: HAND-BUILT. Built from: ScrollView, LazyVStack, Button, FocusState.
import SwiftUI

struct SidebarView: View {
    let conversations: [Conversation]
    let selection: Int?
    var status: ChatViewModel.FetchStatus = .success
    var destination: WorkspaceDestination = .chat
    var onRoutine: () -> Void = {}
    var onGoals: () -> Void = {}
    var onTrial: (WorkspaceDestination) -> Void = { _ in }
    var onNewChat: () -> Void
    var onSelect: (Int) -> Void
    var onDelete: (Conversation) -> Void
    var onToggleSidebar: () -> Void
    var onRetry: () -> Void

    @State private var pendingDeletion: Conversation?
    @FocusState private var focusedID: Int?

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
                        Button(action: onNewChat) {
                            Label("New chat", systemImage: "square.and.pencil")
                        }
                        .buttonStyle(RowButtonStyle(isSelected: selection == nil && destination == .chat,
                                                          isFocused: focusedID == Conversation.newId))
                        .focused($focusedID, equals: Conversation.newId)
                        .accessibilityAddTraits(selection == nil && destination == .chat ? .isSelected : [])
                        .id(Conversation.newId)

                        Button(action: onRoutine) { Label("Routine", systemImage: "checklist") }
                            .buttonStyle(RowButtonStyle(isSelected: destination == .routine))
                            .focused($focusedID, equals: -2)
                            .accessibilityAddTraits(destination == .routine ? .isSelected : [])
                            .id(-2)
                        Button(action: onGoals) { Label("Goals", systemImage: "target") }
                            .buttonStyle(RowButtonStyle(isSelected: destination == .goals))
                            .focused($focusedID, equals: -3)
                            .accessibilityAddTraits(destination == .goals ? .isSelected : [])
                            .id(-3)
                        trialRow(.plans, icon: "list.bullet.rectangle", id: -4)
                        trialRow(.calendar, icon: "calendar", id: -5)
                        trialRow(.trends, icon: "chart.bar", id: -6)
                        trialRow(.connection, icon: "gearshape", id: -7)

                        Text("Recents")
                            .font(AppFont.sidebarSectionHeader)
                            .foregroundStyle(Color.sidebarForeground)
                            .padding(.horizontal, AppSpacing.m)
                            .padding(.top, AppSpacing.l)
                            .padding(.bottom, AppSpacing.xs)

                        ForEach(conversations) { conversation in
                            ConversationRow(
                                conversation: conversation,
                                isSelected: destination == .chat && selection == conversation.id,
                                isFocused: focusedID == conversation.id,
                                onSelect: { onSelect(conversation.id) },
                                onDelete: { pendingDeletion = conversation }
                            )
                            .focused($focusedID, equals: conversation.id)
                            .id(conversation.id)
                        }

                        if conversations.isEmpty {
                            if status == .fetching {
                                HStack {
                                    LogoSpinner(size: 16)
                                }
                                .padding(AppSpacing.m)
                                .accessibilityElement(children: .ignore)
                                .accessibilityLabel("Loading conversations")
                            } else if status == .failed {
                                Button("Retry loading chats", action: onRetry)
                                    .font(AppFont.caption)
                                    .buttonStyle(.plain)
                                    .padding(AppSpacing.m)
                            } else {
                                Text("Your chats will appear here.")
                                    .font(AppFont.caption)
                                    .foregroundStyle(Color.sidebarForeground)
                                    .padding(AppSpacing.m)
                            }
                        }
                    }
                    .padding(.horizontal, AppSpacing.s)
                    .padding(.bottom, AppSpacing.l)
                }
                .onChange(of: focusedID) { _, id in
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
            }
            .padding(AppSpacing.l)
        }
        .foregroundStyle(Color.textPrimary)
        .background(Color.surfaceSecondary)
        .confirmationDialog("Delete this conversation?", isPresented: Binding(
            get: { pendingDeletion != nil },
            set: { if !$0 { pendingDeletion = nil } }
        ), presenting: pendingDeletion) { conversation in
            Button("Delete", role: .destructive) { onDelete(conversation) }
            Button("Cancel", role: .cancel) {}
        } message: { _ in
            Text("This action cannot be undone.")
        }
    }

    private func trialRow(_ value: WorkspaceDestination, icon: String, id: Int) -> some View {
        Button { onTrial(value) } label: { Label(value.rawValue, systemImage: icon) }
            .buttonStyle(RowButtonStyle(isSelected: destination == value))
            .focused($focusedID, equals: id)
            .accessibilityAddTraits(destination == value ? .isSelected : [])
            .id(id)
    }

    private func moveSelection(_ direction: MoveCommandDirection) {
        guard direction == .up || direction == .down else { return }
        let ids = [Conversation.newId, -2, -3, -4, -5, -6, -7] + conversations.map(\.id)
        let current = ids.firstIndex(of: focusedID ?? selection ?? Conversation.newId) ?? 0
        let index = min(max(current + (direction == .down ? 1 : -1), 0), ids.count - 1)
        focusedID = ids[index]
        if ids[index] == -2 { onRoutine() }
        else if ids[index] == -3 { onGoals() }
        else if ids[index] == -4 { onTrial(.plans) }
        else if ids[index] == -5 { onTrial(.calendar) }
        else if ids[index] == -6 { onTrial(.trends) }
        else if ids[index] == -7 { onTrial(.connection) }
        else if ids[index] == Conversation.newId { onNewChat() }
        else { onSelect(ids[index]) }
    }
}

#Preview {
    SidebarView(conversations: [Conversation(conversationId: 1, title: "Planning a focused morning")],
                selection: nil, onNewChat: {}, onSelect: { _ in }, onDelete: { _ in },
                onToggleSidebar: {}, onRetry: {})
        .frame(width: 228, height: 620)
        .preferredColorScheme(.dark)
}
