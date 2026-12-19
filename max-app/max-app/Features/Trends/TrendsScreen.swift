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

    private var period: some View {
        Picker("Range", selection: $filters.days) {
            ForEach([7, 30, 90], id: \.self) { days in
                Text("\(days) days").tag(days)
            }
        }
        .pickerStyle(.segmented)
        .labelsHidden()
    }

    @ViewBuilder private var content: some View {
        #if os(macOS)
        HStack {
            WorkspaceTitle(title: "Trends")
            period.fixedSize()
        }
        if let report {
            Text("\(WorkDate.day(report.start)) – \(WorkDate.day(report.end)) · \(report.timezone)")
                .font(AppFont.caption).foregroundStyle(Color.textSecondary)
            if let loadedFilters, loadedFilters != filters { Text("Showing results for the previous filters") }
        }
        #else
        trendSection("Reporting period") {
            period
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
        #endif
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
            #if os(macOS)
            if let data = report.dashboard, let insights = report.taskInsights {
                DashboardView(data: data, insights: insights)
            } else {
                taskSection(report)
                if let insights = report.taskInsights { taskInsights(insights) }
            }
            #else
            taskSection(report)
            if let insights = report.taskInsights { taskInsights(insights) }
            #endif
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
                #if os(macOS)
                .chartForegroundStyleScale(["Completed": Color.workCompleted, "Reopened": Color.orange])
                #else
                .chartForegroundStyleScale(["Completed": Color.teal, "Reopened": Color.orange])
                #endif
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

#if os(macOS)
private struct DashboardView: View {
    let data: TrendsReport.Dashboard
    let insights: TrendsReport.TaskInsights
    private var days: [TrendsReport.Dashboard.Day] { data.daily }

    var body: some View {
        overview
        section("Task activity") {
            Chart(days) { day in
                LineMark(x: .value("Day", day.day), y: .value("Tasks", day.completed))
                    .foregroundStyle(by: .value("Activity", "Completed"))
                LineMark(x: .value("Day", day.day), y: .value("Tasks", day.created))
                    .lineStyle(StrokeStyle(lineWidth: 2, dash: [4, 3]))
                    .foregroundStyle(by: .value("Activity", "Created"))
            }
            .chartForegroundStyleScale(["Completed": Color.workCompleted, "Created": Color.textSecondary])
            .chartXAxis(.hidden).frame(height: 155)
            range
        }
        consistency
        deadlines
        section("Completions by area") {
            let areas = insights.areas.sorted { $0.completions > $1.completions }
            if areas.isEmpty { Text("No activity in this period.") }
            ForEach(areas) { area in
                HStack {
                    Text(area.area ?? "Inbox").frame(width: 140, alignment: .leading)
                    ProgressView(value: Double(area.completions), total: Double(max(1, areas.first?.completions ?? 0)))
                    Text(area.completions.formatted()).monospacedDigit().frame(width: 44)
                }
            }
        }
        section("Goal progress today") {
            if data.goals.isEmpty { Text("No active goals.") }
            ForEach(data.goals) { goal in
                if let percent = goal.percent {
                    LabeledContent(goal.title, value: "\(percent)%")
                    ProgressView(value: Double(percent), total: 100)
                        .tint(Color.workCompleted)
                } else { LabeledContent(goal.title, value: "No weighted milestones") }
            }
        }
        section("Scheduled hours") {
            Chart(days) { day in
                BarMark(x: .value("Day", day.day), y: .value("Hours", day.hours))
                    .foregroundStyle(Color.purple)
            }.chartXAxis(.hidden).frame(height: 115)
            range
            Text("Timed calendar events and work blocks. Overlaps count separately.").font(.caption)
        }
        section("Upcoming hard deadlines") {
            Chart(days) { day in
                BarMark(x: .value("Day", day.future), y: .value("Open tasks due", day.deadlines))
                    .foregroundStyle(Color.orange)
            }.chartXAxis(.hidden).frame(height: 105)
            if let first = days.first, let last = days.last {
                Text("\(WorkDate.day(first.future)) – \(WorkDate.day(last.future))").font(.caption)
            }
        }
        DisclosureGroup("Daily values") {
            ForEach(days) { day in
                Text("\(WorkDate.day(day.day)) · \(day.created) added · \(day.completed) completed · \(day.hours.formatted()) hours")
                Text("\(WorkDate.day(day.future)) · \(day.deadlines) due").foregroundStyle(.secondary)
            }
        }.font(.caption)
    }

    @ViewBuilder private var range: some View {
        if let first = days.first, let last = days.last {
            HStack { Text(WorkDate.day(first.day)); Spacer(); Text(WorkDate.day(last.day)) }
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private func section<Content: View>(_ title: String, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Divider()
            Text(title).font(AppFont.workspaceSection)
            content()
        }.padding(.top, 8).font(AppFont.sidebar)
    }

    private func rate(_ met: Int, _ missed: Int) -> String {
        guard met + missed > 0 else { return "—" }
        return (Double(met) / Double(met + missed)).formatted(.percent.precision(.fractionLength(0)))
    }

    private var overview: some View {
        let total = days.reduce(0) { $0 + $1.completed }
        let met = insights.weeks.reduce(0) { $0 + $1.hardDue.onTime }
        let missed = insights.weeks.reduce(0) { $0 + $1.hardDue.missed }
        return HStack(alignment: .top, spacing: 16) {
            metric("Completed", String(total), "Prior \(data.previousCompleted)")
            metric("On time", rate(met, missed), "Prior " + rate(data.previousOnTime, data.previousMissed))
            metric("Open", String(insights.areas.reduce(0) { $0 + $1.open }), "Current")
            metric("Overdue", String(insights.areas.reduce(0) { $0 + $1.hardOverdue }), "Current")
        }.padding(.vertical, 6)
    }

    private func metric(_ name: String, _ value: String, _ note: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(name).font(AppFont.sidebar)
            Text(value).font(AppFont.workspaceTitle).monospacedDigit()
            Text(note).font(AppFont.caption).foregroundStyle(.secondary)
        }.frame(maxWidth: .infinity, alignment: .leading)
    }

    private var consistency: some View {
        let peak = Double(max(1, days.map(\.completed).max() ?? 0))
        return section("Daily completions") {
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 4), count: min(15, max(days.count, 1)))) {
                ForEach(days) { day in
                    Text(day.completed.formatted()).font(AppFont.caption)
                        .frame(maxWidth: .infinity, minHeight: 26)
                        .background(Color.workCompleted.opacity(0.05 + 0.42 * Double(day.completed) / peak),
                                    in: .rect(cornerRadius: 5))
                        .help(WorkDate.day(day.day))
                        .accessibilityLabel("\(WorkDate.day(day.day)), \(day.completed) completions")
                }
            }
            range
        }
    }

    private var deadlines: some View {
        section("Hard deadline outcomes") {
            Chart(insights.weeks) { week in
                BarMark(x: .value("Week", String(week.week.suffix(5))), y: .value("Tasks", week.hardDue.onTime))
                    .foregroundStyle(by: .value("Outcome", "On time"))
                BarMark(x: .value("Week", String(week.week.suffix(5))), y: .value("Tasks", week.hardDue.missed))
                    .foregroundStyle(by: .value("Outcome", "Missed"))
                BarMark(x: .value("Week", String(week.week.suffix(5))), y: .value("Tasks", week.hardDue.unknown))
                    .foregroundStyle(by: .value("Outcome", "Unknown"))
            }.chartForegroundStyleScale(["On time": Color.workCompleted, "Missed": Color.orange, "Unknown": Color.secondary]).frame(height: 135)
            Text("Weeks start Monday. The on-time rate excludes unknown outcomes.").font(.caption)
            DisclosureGroup("Weekly outcomes") {
                ForEach(insights.weeks) { week in
                    let h = week.hardDue
                    let s = week.softDue
                    Text("\(WorkDate.day(week.week)) · Hard \(h.onTime) met, \(h.missed) missed, \(h.unknown) unknown")
                    Text("Soft targets · \(s.onTime) met, \(s.missed) missed, \(s.unknown) unknown")
                }
            }.font(.caption)
        }
    }
}
#endif
