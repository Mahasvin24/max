import Charts
import SwiftUI

struct TrendsScreen: View {
    private struct Filters: Equatable {
        var days = 30
        var habitID: Int?
        var goalID: Int?
    }

    @Environment(\.scenePhase) private var scenePhase
    @State private var filters = Filters()
    @State private var loadedFilters: Filters?
    @State private var report: TrendsReport?
    @State private var failure: String?
    @State private var loading = true
    @State private var selectedDay: String?
    @State private var selectedWeek: String?
    @State private var requestID = UUID()

    var body: some View {
        List {
            Picker("Range", selection: $filters.days) {
                ForEach([7, 30, 90], id: \.self) { days in
                    Text("\(days) days").tag(days)
                }
            }
            .pickerStyle(.segmented)

            if let failure {
                Section {
                    Text(failure)
                    Button("Retry") { Task { await load() } }
                }
            }
            if loading { ProgressView("Loading trends") }
            if let report {
                if loadedFilters != filters {
                    Text("Showing the last loaded data").foregroundStyle(.secondary)
                }
                routineSection(report)
                taskSection(report)
            }
        }
        .task(id: filters) { await load() }
        .refreshable { await load() }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { Task { await load() } }
        }
    }

    private func routineSection(_ report: TrendsReport) -> some View {
        Section("Routine outcomes") {
            if report.habits.isEmpty {
                Text("Routine outcomes will appear after you set up a habit.")
            } else {
                Picker("Habit", selection: $filters.habitID) {
                    Text("Default habit").tag(nil as Int?)
                    ForEach(report.habits) { habit in
                        Text(habit.archived == 1 ? "\(habit.name) (archived)" : habit.name).tag(Optional(habit.id))
                    }
                }
                if let habit = report.habit {
                    Text(habit.name).font(.headline)
                    if report.recorded > 0 {
                        let rate = Double(report.completed) / Double(report.recorded)
                        Text(rate.formatted(.percent.precision(.fractionLength(0...1))))
                            .font(.title2.monospacedDigit())
                    } else {
                        Text("No recorded outcomes in this range").font(.headline)
                    }
                    Text("\(report.completed) completed of \(report.recorded) recorded · \(report.unknown) unknown · \(report.untracked) untracked")
                        .font(.caption).foregroundStyle(.secondary)
                    if let baseline = habit.baseline {
                        Text("Agreed baseline \(baseline)%").font(.caption).foregroundStyle(.secondary)
                    }
                    let day = report.routineDays.first { $0.day == selectedDay } ?? report.routineDays.last
                    Chart(report.routineDays) { entry in
                        BarMark(x: .value("Day", entry.day), y: .value("Outcome", 1), width: .ratio(0.84))
                            .foregroundStyle(color(entry.outcome))
                            .opacity(day?.day == entry.day ? 1 : 0.72)
                            .accessibilityLabel(WorkDate.day(entry.day))
                            .accessibilityValue(entry.outcome.label)
                    }
                    .chartXAxis(.hidden)
                    .chartYAxis(.hidden)
                    .chartYScale(domain: 0...1)
                    .chartXSelection(value: $selectedDay)
                    .frame(height: 32)
                    .accessibilityLabel("Daily routine outcomes")
                    if let day {
                        Picker("Inspect day", selection: $selectedDay) {
                            if selectedDay == nil { Text(WorkDate.day(day.day)).tag(nil as String?) }
                            ForEach(report.routineDays) { item in
                                Text(WorkDate.day(item.day)).tag(Optional(item.day))
                            }
                        }
                        Text(day.outcome.label)
                        if let time = day.record?.completedAt {
                            Text("Checked off \(WorkDate.instant(time))").font(.caption).foregroundStyle(.secondary)
                        } else if day.outcome == .cutoffElapsed, let time = day.record?.cutoffAt {
                            Text("Cutoff \(WorkDate.instant(time))").font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    HStack(spacing: 12) {
                        Label("Completed", systemImage: "square.fill").foregroundStyle(.teal)
                        Label("Skipped", systemImage: "square.fill").foregroundStyle(.orange)
                    }
                    .font(.caption)
                    Text("Adherence counts completed days and explicit skips.")
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
        }
    }

    private func taskSection(_ report: TrendsReport) -> some View {
        Section("Task activity") {
            Picker("Goal", selection: $filters.goalID) {
                Text("All goals and standalone tasks").tag(nil as Int?)
                ForEach(report.goals) { goal in
                    Text(goal.title).tag(Optional(goal.id))
                }
            }
            let completions = report.weeks.reduce(0) { $0 + $1.completions }
            let reopenings = report.weeks.reduce(0) { $0 + $1.reopenings }
            Text("\(completions) completions · \(reopenings) reopenings")
                .font(.headline.monospacedDigit())
            if completions + reopenings == 0 {
                Text("No task activity recorded in this range.").foregroundStyle(.secondary)
            } else {
                Chart(report.weeks) { week in
                    BarMark(x: .value("Week", week.week), y: .value("Events", week.completions))
                        .foregroundStyle(by: .value("Action", "Completed"))
                        .position(by: .value("Action", "Completed"))
                    BarMark(x: .value("Week", week.week), y: .value("Events", week.reopenings))
                        .foregroundStyle(by: .value("Action", "Reopened"))
                        .position(by: .value("Action", "Reopened"))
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
                    if week.records.isEmpty { Text("No activity this week.").foregroundStyle(.secondary) }
                    ForEach(week.records) { event in
                        VStack(alignment: .leading, spacing: 3) {
                            Text(event.title)
                            Text("\(WorkDate.day(event.day)) · \(event.action == "complete" ? "Completed" : "Reopened")\(event.milestone == 1 ? " · Milestone" : "")")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
            }
            DisclosureGroup("Current tasks · \(report.currentTasks.count)") {
                ForEach(report.currentTasks) { task in
                    LabeledContent(task.title, value: task.milestone == 1
                                   ? "Milestone · \(task.status.capitalized)" : task.status.capitalized)
                }
            }
        }
    }

    private func color(_ outcome: TrendsReport.Outcome) -> Color {
        switch outcome {
        case .completed: .teal
        case .skipped: .orange
        case .unknown, .cutoffElapsed, .legacySkip: .secondary.opacity(0.55)
        case .archived: .secondary.opacity(0.3)
        case .untracked: .secondary.opacity(0.12)
        }
    }

    private func load() async {
        let requested = filters
        let id = UUID()
        requestID = id
        loading = true
        failure = nil
        do {
            let result = try await APIClient.Trends.report(days: requested.days,
                habitID: requested.habitID, goalID: requested.goalID)
            guard !Task.isCancelled, requested == filters, id == requestID else { return }
            report = result
            loadedFilters = requested
            if !result.routineDays.contains(where: { $0.day == selectedDay }) { selectedDay = nil }
            if !result.weeks.contains(where: { $0.week == selectedWeek }) { selectedWeek = nil }
        } catch {
            guard !Task.isCancelled, requested == filters, id == requestID else { return }
            failure = error.localizedDescription
        }
        loading = false
    }
}
