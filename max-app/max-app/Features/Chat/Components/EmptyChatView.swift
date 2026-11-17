import SwiftUI

struct EmptyChatView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            LogoMark(size: 32)
                .accessibilityHidden(true)
            Text("Start a conversation")
                .font(AppFont.workspaceTitle)
                .foregroundStyle(Color.textPrimary)
            Text("Ask Max a question or talk through what’s next.")
                .font(AppFont.message)
                .foregroundStyle(Color.textSecondary)
        }
        .frame(maxWidth: ChatScreen.contentWidth, alignment: .leading)
        .padding(.horizontal, AppSpacing.xl)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

#Preview {
    EmptyChatView()
        .frame(width: 760, height: 460).background(Color.surface).preferredColorScheme(.dark)
}
