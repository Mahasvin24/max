import SwiftUI

struct MessageListView: View {
    let messages: [MessageResponse]
    var model: ChatViewModel?
    var lastSubmittedMessageID: Int?
    var isAwaitingResponse = false
    @State private var followsLatest = true
    @State private var topMetrics = TimelineScrollMetrics()
    @State private var beforePrepend: TimelineScrollMetrics?
    @State private var position = ScrollPosition(edge: .bottom)

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                if let model, model.hasOlderMessages {
                    Button {
                        beforePrepend = topMetrics
                        Task {
                            if !(await model.loadOlderMessages()) { beforePrepend = nil }
                        }
                    } label: {
                        Label("Load older messages", systemImage: "arrow.up")
                            .font(AppFont.chatCaption)
                    }
                    .buttonStyle(.link)
                    .disabled(model.isLoadingOlder || model.isSending)
                }
                ForEach(Array(messages.enumerated()), id: \.element.id) { index, message in
                    if let date = message.dayHeading(after: index > 0 ? messages[index - 1] : nil) {
                        HStack(spacing: 12) {
                            Text(date, format: .dateTime.weekday(.abbreviated).month(.abbreviated).day().year())
                                .font(AppFont.chatCaption)
                                .foregroundStyle(Color.textSecondary)
                                .accessibilityAddTraits(.isHeader)
                            Rectangle().fill(Color.borderSubtle).frame(height: 1)
                        }
                        .padding(.top, index == 0 ? 0 : 4)
                    }
                    messageRow(message)
                }
                if isAwaitingResponse {
                    ThinkingIndicator()
                }
            }
            .frame(maxWidth: ChatScreen.contentWidth, alignment: .leading)
            .padding(.horizontal, AppSpacing.xl)
            .padding(.vertical, 20)
            .frame(maxWidth: .infinity, alignment: .top)
        }
        .scrollPosition($position)
        .onChange(of: lastSubmittedMessageID) { _, id in
            if id != nil {
                followsLatest = true
                position.scrollTo(edge: .bottom)
            }
        }
        .onChange(of: messages.last?.id) { _, _ in
            if followsLatest { position.scrollTo(edge: .bottom) }
        }
        .onChange(of: messages.last?.content) { _, _ in
            if followsLatest { position.scrollTo(edge: .bottom) }
        }
        .onScrollGeometryChange(for: Bool.self) { geometry in
            geometry.contentSize.height - geometry.visibleRect.maxY < 80
        } action: { _, nearBottom in followsLatest = nearBottom }
        .onScrollGeometryChange(for: TimelineScrollMetrics.self) { geometry in
            TimelineScrollMetrics(contentHeight: geometry.contentSize.height,
                                  offset: max(0, geometry.contentOffset.y + geometry.contentInsets.top))
        } action: { _, metrics in
            if let previous = beforePrepend, metrics.contentHeight > previous.contentHeight {
                position.scrollTo(y: previous.offset + metrics.contentHeight - previous.contentHeight)
                beforePrepend = nil
            }
            if metrics.offset < 150 { topMetrics = metrics }
        }
    }

    private func messageRow(_ message: MessageResponse) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                if !message.isFromUser {
                    LogoMark(size: 13).accessibilityHidden(true)
                }
                Text(message.speaker)
                    .fontWeight(.semibold)
                    .foregroundStyle(Color.textPrimary)
                if message.source == "telegram" { Text("Telegram") }
                if let timestamp = message.timestamp {
                    Text(timestamp, format: .dateTime.hour().minute())
                }
            }
            .font(AppFont.chatCaption)
            .foregroundStyle(Color.textSecondary)

            if !message.content.isEmpty {
                if message.isFromUser {
                    Text(message.content)
                        .messageTextStyle()
                        .textSelection(.enabled)
                } else {
                    AssistantMessageView(content: message.content)
                }
            }

            if let form = message.form, ChatFormCard.supports(form.kind), let model {
                ChatFormCard(form: form, model: model)
            }
        }
        .padding(.horizontal, message.isFromUser ? 14 : 0)
        .padding(.vertical, message.isFromUser ? 10 : 0)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(message.isFromUser ? Color.bubbleUser : Color.clear, in: .rect(cornerRadius: 12))
    }
}

#Preview {
    MessageListView(messages: [
        MessageResponse(conversationId: 1, id: 1, role: "user",
                        content: "Help me plan a focused morning.", createdAt: ""),
        MessageResponse(conversationId: 1, id: 2, role: "assistant",
                        content: "Start with the outline. Give the first hour to the work that needs the most thought.", createdAt: "")
    ])
    .frame(width: 720, height: 460).background(Color.surface).preferredColorScheme(.dark)
}
