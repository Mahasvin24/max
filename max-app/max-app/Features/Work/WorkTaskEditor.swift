import SwiftUI

struct WorkTaskEditor: View {
    private enum Precision: String, CaseIterable, Identifiable {
        case none = "None", day = "Date", time = "Date and time"

        var id: Self { self }
    }

    private struct Deadline {
        var precision: Precision
        var date: Date
        let originalInstant: String?

        init(day: String?, instant: String?) {
            originalInstant = instant
            precision = instant != nil ? .time : day != nil ? .day : .none
            date = instant.flatMap(WorkDate.parseInstant)
                ?? day.flatMap(Self.dayFormatter.date(from:))
                ?? .now
        }

        func values(afterWeeks weeks: Int) -> (day: String?, instant: String?) {
            let shifted = Calendar.current.date(byAdding: .weekOfYear, value: weeks, to: date) ?? date
            switch precision {
            case .none: return (nil, nil)
            case .day: return (Self.dayFormatter.string(from: shifted), nil)
            case .time:
                if weeks == 0, let originalInstant, WorkDate.parseInstant(originalInstant) == date {
                    return (nil, originalInstant)
                }
                return (nil, ISO8601DateFormatter().string(from: shifted))
            }
        }

        private static var dayFormatter: DateFormatter {
            let formatter = DateFormatter()
            formatter.locale = Locale(identifier: "en_US_POSIX")
            formatter.dateFormat = "yyyy-MM-dd"
            return formatter
        }
    }

    let task: WorkTask?
    let goals: [WorkGoal]
    let onSave: (Int?) async -> Void
    @Environment(\.dismiss) private var dismiss
    @FocusState private var areaFocused: Bool
    @State private var area: String
    @State private var title: String
    @State private var notes: String
    @State private var goalID: Int?
    @State private var hard: Deadline
    @State private var soft: Deadline
    @State private var count = 1
    @State private var requestID = UUID()
    @State private var saving = false
    @State private var error: String?

    init(task: WorkTask?, goals: [WorkGoal], defaultGoal: Int?, onSave: @escaping (Int?) async -> Void) {
        self.task = task
        self.goals = goals
        self.onSave = onSave
        _area = State(initialValue: task?.area ?? "")
        _title = State(initialValue: task?.title ?? "")
        _notes = State(initialValue: task?.notes ?? "")
        _goalID = State(initialValue: task == nil ? defaultGoal : task?.goalId)
        _hard = State(initialValue: Deadline(day: task?.dueDate, instant: task?.dueAt))
        _soft = State(initialValue: Deadline(day: task?.softDueDate, instant: task?.softDueAt))
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text(task == nil ? "New Task" : "Edit Task")
                .font(.title2.weight(.semibold))
                .accessibilityAddTraits(.isHeader)
            Form {
                TextField("Area", text: $area, prompt: Text("Math108a"))
                    .focused($areaFocused)
                TextField("Action", text: $title, prompt: Text("Complete homework 10"))
                Picker("Goal", selection: $goalID) {
                    Text("No goal").tag(nil as Int?)
                    ForEach(goals) { goal in Text(goal.title).tag(Optional(goal.id)) }
                }
                deadline("Soft deadline", value: $soft)
                deadline("Hard deadline", value: $hard)
                TextField("Notes", text: $notes, axis: .vertical).lineLimit(2...4)
                if let task {
                    LabeledContent("Created", value: WorkDate.instant(task.createdAt))
                } else {
                    Stepper(value: $count, in: 1...20) {
                        Text(count == 1 ? "Repeat: None" : "Repeat weekly: \(count) tasks")
                    }
                    if count > 1 && !hasDeadline {
                        Text("Set a deadline to date the weekly tasks.").foregroundStyle(.secondary)
                    }
                }
            }
            .disabled(saving)
            if let error {
                Label(error, systemImage: "exclamationmark.circle")
                    .foregroundStyle(.secondary)
            }
            HStack {
                Spacer()
                if saving { ProgressView().controlSize(.small).accessibilityLabel("Saving task") }
                Button("Cancel") { dismiss() }
                    .keyboardShortcut(.cancelAction)
                    .disabled(saving)
                Button(task == nil && count > 1 ? "Add \(count) Tasks" : "Save Task") {
                    Task { await save() }
                }
                .keyboardShortcut(.defaultAction)
                .disabled(!canSave)
            }
        }
        .padding(24)
        #if os(macOS)
        .frame(width: 490)
        #endif
        .interactiveDismissDisabled(saving)
        .onAppear { areaFocused = task == nil }
    }

    private var hasDeadline: Bool { hard.precision != .none || soft.precision != .none }
    private var canSave: Bool {
        !saving && !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            && (task != nil || !area.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            && (count == 1 || hasDeadline)
    }

    @ViewBuilder private func deadline(_ label: String, value: Binding<Deadline>) -> some View {
        Picker(label, selection: value.precision) {
            ForEach(Precision.allCases) { option in Text(option.rawValue).tag(option) }
        }
        if value.wrappedValue.precision != .none {
            DatePicker(label + " value", selection: value.date,
                       displayedComponents: value.wrappedValue.precision == .time ? [.date, .hourAndMinute] : .date)
        }
    }

    private func save() async {
        guard canSave else { return }
        saving = true
        error = nil
        defer { saving = false }
        let name = area.trimmingCharacters(in: .whitespacesAndNewlines)
        let inputs = (0..<count).map { offset in
            let hard = hard.values(afterWeeks: offset)
            let soft = soft.values(afterWeeks: offset)
            return WorkTaskInput(area: name.isEmpty ? nil : name, title: title, notes: notes,
                                 goalId: goalID, dueDate: hard.day, dueAt: hard.instant,
                                 softDueDate: soft.day, softDueAt: soft.instant)
        }
        do {
            try await APIClient.Work.save(inputs, taskID: task?.id, requestID: requestID)
            await onSave(goalID)
            dismiss()
        } catch {
            self.error = error.localizedDescription
        }
    }
}
