import SwiftUI

struct WorkspaceTitle: View {
    let title: String
    var detail: String? = nil

    var body: some View {
        VStack(alignment: .leading, spacing: AppSpacing.xs) {
            Text(title)
                .font(AppFont.workspaceTitle)
                .accessibilityAddTraits(.isHeader)
            if let detail {
                Text(detail)
                    .font(AppFont.sidebar)
                    .foregroundStyle(Color.textSecondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct WorkspaceSection<Content: View>: View {
    let title: String
    @ViewBuilder var content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: AppSpacing.m) {
            Text(title)
                .font(AppFont.workspaceSection)
                .accessibilityAddTraits(.isHeader)
            content
        }
        .padding(AppSpacing.l)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.row))
        .overlay {
            RoundedRectangle(cornerRadius: AppRadius.row).strokeBorder(Color.borderSubtle)
        }
    }
}

struct WorkspaceNotice: View {
    let message: String
    var action: (() -> Void)? = nil

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: AppSpacing.s) {
            Image(systemName: "exclamationmark.circle")
                .accessibilityHidden(true)
            Text(message)
                .frame(maxWidth: .infinity, alignment: .leading)
            if let action { Button("Retry", action: action) }
        }
        .font(AppFont.sidebar)
        .padding(AppSpacing.m)
        .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.control))
    }
}

struct WorkspaceCanvas<Content: View>: View {
    @ViewBuilder var content: Content

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: AppSpacing.l) {
                content
            }
            .padding(.horizontal, AppSpacing.xl)
            .padding(.bottom, AppSpacing.xl)
            .frame(maxWidth: AppSpacing.readableWidth)
            .frame(maxWidth: .infinity)
        }
        .background(Color.surface)
    }
}
