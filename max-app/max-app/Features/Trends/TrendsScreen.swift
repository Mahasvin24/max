import Charts
import SwiftUI

struct TrendsScreen: View {
    private struct Filters: Equatable {
        var days = 30
        var goalID: Int?
    }

    @Environment(\.scenePhase) private var scenePhase
    @State private var filters = Filters()
    @State private var loadedFilters: Filters?
    @State private var report: TrendsReport?
    @State private var failure: String?
    @State private var loading = true
    @State private var selectedWeek: String?
    @State private var requestID = UUID()

    var body: some View {
        canvas
        .task(id: filters) { await load() }
        .refreshable { await load() }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { Task { await load() } }
        }
    }

    @ViewBuilder private var canvas: some View {
        #if os(macOS)
        WorkspaceCanvas { content }
            .foregroundStyle(Color.textPrimary)
        #else
        List { content }
        #endif
    }

    @ViewBuilder private var content: some View {
        trendSection("Reporting period") {
            Picker("Range", selection: $filters.days) {
                ForEach([7, 30, 90], id: \.self) { days in
                    Text("\(days) days").tag(days)
                }
            }
            .pickerStyle(.segmented)
            if let report, let loadedFilters {
                Text("\(WorkDate.day(report.start)) – \(WorkDate.day(report.end)) · \(report.timezone)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                if loadedFilters != filters {
                    Text("Showing results for the previous filters")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
        }
        if let failure {
            #if os(macOS)
            WorkspaceNotice(message: failure) { Task { await load() } }
            #else
            Section {
                Text(failure)
                Button("Retry") { Task { await load() } }
            }
            #endif
        }
        if loading { ProgressView(report == nil ? "Loading trends" : "Refreshing trends") }
        if let report {
            taskSection(report)
            if let insights = report.taskInsights { taskInsights(insights) }
        }
    }

    @ViewBuilder private func trendSection<Content: View>(
        _ title: String, @ViewBuilder content: () -> Content
    ) -> some View {
        #if os(macOS)
        WorkspaceSection(title: title, content: content)
            .font(AppFont.sidebar)
        #else
        Section(title, content: content)
        #endif
    }

    private func taskSection(_ report: TrendsReport) -> some View {
        trendSection("Task activity") {
            Picker("Goal", selection: $filters.goalID) {
                Text("All goals and standalone tasks").tag(nil as Int?)
                ForEach(report.goals) { goal in
                    Text(goal.title).tag(Optional(goal.id))
                }
            }
            let completions = report.weeks.reduce(0) { $0 + $1.completions }
            let reopenings = report.weeks.reduce(0) { $0 + $1.reopenings }
            LabeledContent("Completions", value: completions.formatted())
                .monospacedDigit()
            LabeledContent("Reopenings", value: reopenings.formatted())
                .monospacedDigit()
            if completions + reopenings == 0 {
                Text("No task activity recorded in this range.").foregroundStyle(.secondary)
            } else {
                Chart(report.weeks) { week in
                    BarMark(x: .value("Week", week.week), y: .value("Events", week.completions))
                        .foregroundStyle(by: .value("Action", "Completed"))
                        .position(by: .value("Action", "Completed"))
                        .accessibilityLabel("Week of \(WorkDate.day(week.week))")
                        .accessibilityValue("\(week.completions) completions")
                    BarMark(x: .value("Week", week.week), y: .value("Events", week.reopenings))
                        .foregroundStyle(by: .value("Action", "Reopened"))
                        .position(by: .value("Action", "Reopened"))
                        .accessibilityLabel("Week of \(WorkDate.day(week.week))")
                        .accessibilityValue("\(week.reopenings) reopenings")
                }
                .chartForegroundStyleScale(["Completed": Color.teal, "Reopened": Color.orange])
                .chartXAxis {
                    AxisMarks(values: .automatic(desiredCount: 4)) { value in
                        AxisTick()
                        AxisValueLabel {
                            if let week = value.as(String.self) { Text(week.suffix(5)) }
                        }
                    }
                }
                .chartXSelection(value: $selectedWeek)
                .frame(height: 155)
                if let week = report.weeks.first(where: { $0.week == selectedWeek }) ??
                    report.weeks.last(where: { !$0.records.isEmpty }) {
                    Picker("Week of", selection: $selectedWeek) {
                        if selectedWeek == nil { Text(WorkDate.day(week.week)).tag(nil as String?) }
                        ForEach(report.weeks) { item in
                            Text(WorkDate.day(item.week)).tag(Optional(item.week))
                        }
                    }
                    LabeledContent("Completions", value: week.completions.formatted())
                        .font(.caption)
                    LabeledContent("Reopenings", value: week.reopenings.formatted())
                        .font(.caption)
                    if week.records.isEmpty { Text("No activity this week.").foregroundStyle(.secondary) }
                    ForEach(week.records) { event in
                        VStack(alignment: .leading, spacing: 3) {
                            Text(event.displayTitle)
                            Text("\(WorkDate.day(event.day)) · \(event.action == "complete" ? "Completed" : "Reopened")\(event.milestone == 1 ? " · Milestone" : "")")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
            }
            DisclosureGroup("Current tasks · \(report.currentTasks.count)") {
                ForEach(report.currentTasks) { task in
                    LabeledContent(task.displayTitle, value: task.milestone == 1
                                   ? "Milestone · \(task.status.capitalized)" : task.status.capitalized)
                }
            }
        }
    }

    @ViewBuilder private func taskInsights(_ insights: TrendsReport.TaskInsights) -> some View {
        trendSection("Tasks by area") {
            if insights.areas.isEmpty { Text("No tasks recorded.").foregroundStyle(.secondary) }
            ForEach(insights.areas) { area in
                VStack(alignment: .leading, spacing: 3) {
                    Text(area.area ?? "No area").font(.headline)
                    Text("\(area.created) added · \(area.completions) completed · \(area.open) open")
                    if area.hardOverdue > 0 || area.softOverdue > 0 {
                        Text("\(area.hardOverdue) past hard deadline · \(area.softOverdue) past soft deadline")
                    }
                    if let last = area.lastCompletion {
                        Text("Last completion \(WorkDate.day(last))")
                            .foregroundStyle(.secondary)
                    } else if area.open > 0 {
                        Text("No completions in this period").foregroundStyle(.secondary)
                    }
                }
            }
        }
        trendSection("Task deadline trends") {
            let rows = insights.weeks.filter { $0.hardDue.total + $0.softDue.total > 0 }
            if rows.isEmpty {
                Text("No recorded deadlines came due in this period.").foregroundStyle(.secondary)
            } else {
                Text("Missed deadlines by due week. Timing is unknown when a completion date lacks the time needed for comparison.")
                    .font(.caption).foregroundStyle(.secondary)
                Chart(insights.weeks) { week in
                    BarMark(x: .value("Week", week.week), y: .value("Missed deadlines", week.hardDue.missed))
                        .foregroundStyle(by: .value("Deadline", "Hard"))
                        .position(by: .value("Deadline", "Hard"))
                        .accessibilityLabel("Hard deadline, week of \(WorkDate.day(week.week))")
                        .accessibilityValue("\(week.hardDue.missed) missed, \(week.hardDue.total) due")
                    BarMark(x: .value("Week", week.week), y: .value("Missed deadlines", week.softDue.missed))
                        .foregroundStyle(by: .value("Deadline", "Soft"))
                        .position(by: .value("Deadline", "Soft"))
                        .accessibilityLabel("Soft deadline, week of \(WorkDate.day(week.week))")
                        .accessibilityValue("\(week.softDue.missed) missed, \(week.softDue.total) due")
                }
                .chartForegroundStyleScale(["Hard": Color.orange, "Soft": Color.teal])
                .chartYAxis { AxisMarks(values: .automatic(desiredCount: 4)) }
                .chartXAxis {
                    AxisMarks(values: .automatic(desiredCount: 4)) { value in
                        AxisTick()
                        AxisValueLabel {
                            if let week = value.as(String.self) { Text(week.suffix(5)) }
                        }
                    }
                }
                .frame(height: 140)
                DisclosureGroup("Weekly outcomes") {
                    ForEach(rows.reversed()) { week in
                        VStack(alignment: .leading, spacing: 3) {
                            Text("Week of \(WorkDate.day(week.week))").font(.headline)
                            deadlineOutcome("Hard", week.hardDue)
                            deadlineOutcome("Soft", week.softDue)
                        }
                    }
                }
            }
        }
    }

    private func deadlineOutcome(_ label: String, _ outcome: TrendsReport.TaskInsights.Deadline) -> some View {
        LabeledContent(label, value: "\(outcome.onTime) on time · \(outcome.missed) missed · \(outcome.unknown) unknown")
            .font(.caption)
    }

    private func load() async {
        let requested = filters
        let id = UUID()
        requestID = id
        loading = true
        failure = nil
        defer { if id == requestID { loading = false } }
        do {
            let result = try await APIClient.Trends.report(days: requested.days,
                goalID: requested.goalID)
            guard !Task.isCancelled, requested == filters, id == requestID else { return }
            report = result
            loadedFilters = requested
            if !result.weeks.contains(where: { $0.week == selectedWeek }) { selectedWeek = nil }
        } catch {
            guard !Task.isCancelled, requested == filters, id == requestID else { return }
            failure = "Couldn’t load trends. Check the Max server and retry."
        }
    }
}
