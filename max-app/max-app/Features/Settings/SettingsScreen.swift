import SwiftUI

struct SettingsScreen: View {
    private enum Section: String, CaseIterable {
        case integrations = "Integrations"
        #if os(macOS)
        case memory = "Memory"
        case history = "History"
        #endif
        case data = "Data"
        #if os(macOS)
        case advanced = "Advanced"
        #endif
    }

    @State private var section: Section = .integrations

    var body: some View {
        VStack(spacing: 0) {
            #if os(macOS)
            VStack(alignment: .leading, spacing: AppSpacing.m) {
                WorkspaceTitle(title: "Settings")
                sectionPicker
                    .controlSize(.large)
                    .font(AppFont.segment)
            }
            .padding(.horizontal, AppSpacing.xl)
            .padding(.bottom, AppSpacing.xl)
            .frame(maxWidth: AppSpacing.readableWidth)
            .frame(maxWidth: .infinity)
            #else
            sectionPicker
                .frame(maxWidth: 320)
                .padding()
                .frame(maxWidth: .infinity)
            #endif

            switch section {
            case .integrations: CalendarScreen(page: .connection)
            #if os(macOS)
            case .advanced: CalendarScreen(page: .connection, advanced: true)
            case .memory, .history, .data:
                DataScreen(category: section.rawValue).id(section.rawValue)
            #else
            case .data: DataScreen()
            #endif
            }
        }
        #if os(macOS)
        .labeledContentStyle(SettingsValueStyle())
        #endif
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

#if os(macOS)
private struct SettingsValueStyle: LabeledContentStyle {
    func makeBody(configuration: Configuration) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: AppSpacing.m) {
            configuration.label
            Spacer(minLength: AppSpacing.s)
            configuration.content
                .font(AppFont.sidebar.weight(.medium))
                .monospacedDigit()
                .foregroundStyle(Color.textPrimary)
        }
    }
}
#endif
