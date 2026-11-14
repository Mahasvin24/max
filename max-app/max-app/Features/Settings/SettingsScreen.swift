import SwiftUI

struct SettingsScreen: View {
    private enum Section: String, CaseIterable {
        case integrations = "Integrations"
        case trends = "Trends"
    }

    @State private var section: Section = .integrations

    var body: some View {
        VStack(spacing: 0) {
            #if os(macOS)
            VStack(alignment: .leading, spacing: AppSpacing.m) {
                WorkspaceTitle(title: "Settings")
                sectionPicker
                    .fixedSize()
            }
            .padding(.horizontal, AppSpacing.xl)
            .padding(.bottom, AppSpacing.l)
            .frame(maxWidth: AppSpacing.readableWidth)
            .frame(maxWidth: .infinity)
            #else
            sectionPicker
                .frame(maxWidth: 320)
                .padding()
                .frame(maxWidth: .infinity)
            #endif

            switch section {
            case .integrations: TrialScreen(page: .connection)
            case .trends: TrendsScreen()
            }
        }
    }

    private var sectionPicker: some View {
        Picker("Settings section", selection: $section) {
            ForEach(Section.allCases, id: \.self) { section in
                Text(section.rawValue).tag(section)
            }
        }
        .labelsHidden()
        .pickerStyle(.segmented)
    }
}
