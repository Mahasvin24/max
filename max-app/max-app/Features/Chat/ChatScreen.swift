// Provenance: HAND-BUILT. Built from: VStack, FocusState.
import SwiftUI

struct ChatScreen: View {
    static let contentWidth: CGFloat = 640

    let viewModel: ChatViewModel
    @Binding var text: String
    var focusRequest = 0
    var onSettings: () -> Void = {}
    @FocusState private var isComposerFocused: Bool
    @State private var showsData = false

    var body: some View {
        VStack(spacing: 0) {
            if let message = viewModel.lastError {
                ErrorBanner(message: message, onDismiss: viewModel.dismissError)
                    .padding(.horizontal, AppSpacing.xl)
                    .padding(.bottom, AppSpacing.s)
            }

            Group {
                if viewModel.isLoadingConversation || (!viewModel.timelineLoaded && viewModel.connectionIssue == nil) {
                    VStack(spacing: AppSpacing.m) {
                        LogoSpinner(size: 24)
                        Text("Loading conversation…")
                    }
                    .foregroundStyle(Color.textSecondary)
                    .font(AppFont.chatCaption)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .accessibilityElement(children: .combine)
                } else if let issue = viewModel.connectionIssue {
                    VStack(alignment: .leading, spacing: 12) {
                        Image(systemName: "exclamationmark.circle")
                            .font(.title2)
                            .foregroundStyle(Color.textSecondary)
                            .accessibilityHidden(true)
                        Text(issue.title).font(AppFont.workspaceTitle)
                        Text(issue.detail).font(AppFont.message).foregroundStyle(Color.textSecondary)
                        HStack(spacing: 12) {
                            Button("Try again") { Task { await viewModel.openTimeline() } }
                                .buttonStyle(.borderedProminent)
                            Button("Open settings", action: onSettings).buttonStyle(.bordered)
                        }
                        .padding(.top, 4)
                    }
                    .frame(maxWidth: Self.contentWidth, alignment: .leading)
                    .padding(.horizontal, AppSpacing.xl)
                } else if viewModel.messages.isEmpty {
                    EmptyChatView()
                } else {
                    MessageListView(messages: viewModel.messages, model: viewModel,
                                    lastSubmittedMessageID: viewModel.lastSubmittedMessageID,
                                    isAwaitingResponse: viewModel.isAwaitingResponse)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)

            if viewModel.timelineLoaded {
                ComposerView(text: $text, isSending: viewModel.isSending || viewModel.isSubmittingForm,
                             isFocused: $isComposerFocused, onSend: send, onTaskForm: {
                                 Task { await viewModel.sendMessage(text: "Open the task form") }
                             })
                    .frame(maxWidth: Self.contentWidth)
                    .padding(.horizontal, AppSpacing.xl)
                    .padding(.bottom, AppSpacing.xl)
                    .padding(.top, AppSpacing.s)
            }
        }
        .background(Color.surface)
        .onAppear { isComposerFocused = viewModel.timelineLoaded }
        .onChange(of: viewModel.timelineLoaded) { _, loaded in isComposerFocused = loaded }
        .onChange(of: focusRequest) { _, _ in isComposerFocused = true }
        .toolbar {
            Button("Chat data", systemImage: "archivebox") { showsData = true }
                .disabled(!viewModel.timelineLoaded)
        }
        .sheet(isPresented: $showsData) {
            VStack {
                DataScreen(chatOnly: true)
                Button("Done") { showsData = false }.padding()
            }
            .frame(minWidth: 520, minHeight: 540)
        }
    }

    private func send() {
        let outgoing = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !outgoing.isEmpty, viewModel.timelineLoaded, !viewModel.isSending, !viewModel.isSubmittingForm else { return }
        text = ""
        Task { await viewModel.sendMessage(text: outgoing) }
    }
}

struct ErrorBanner: View {
    let message: String
    var onDismiss: () -> Void

    var body: some View {
        HStack(spacing: AppSpacing.s) {
            Image(systemName: "exclamationmark.triangle")
                .accessibilityHidden(true)
            Text(message).font(AppFont.chatCaption).textSelection(.enabled)
            Spacer(minLength: 0)
            Button("Dismiss error", systemImage: "xmark", action: onDismiss)
                .labelStyle(.iconOnly).buttonStyle(.icon)
        }
        .foregroundStyle(Color.textPrimary)
        .padding(AppSpacing.m)
        .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.panelCard))
        .overlay(RoundedRectangle(cornerRadius: AppRadius.panelCard)
            .strokeBorder(Color.borderSubtle, lineWidth: 1))
        .accessibilityElement(children: .contain)
    }
}
