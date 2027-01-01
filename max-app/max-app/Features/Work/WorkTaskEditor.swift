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

        func values() -> (day: String?, instant: String?) {
            switch precision {
            case .none: return (nil, nil)
            case .day: return (Self.dayFormatter.string(from: date), nil)
            case .time:
                if let originalInstant, WorkDate.parseInstant(originalInstant) == date {
                    return (nil, originalInstant)
                }
                return (nil, ISO8601DateFormatter().string(from: date))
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
    @State private var due: Deadline
    @State private var recurrence: TaskRecurrence?
    @State private var requestID = UUID()
    @State private var saving = false
    @State private var error: String?

    init(task: WorkTask?, goals: [WorkGoal], defaultGoal: Int?, onSave: @escaping (Int?) async -> Void) {
        self.task = task
        self.goals = goals
        self.onSave = onSave
        _area = State(initialValue: task?.goalId == nil ? (task?.area ?? "") : "")
        _title = State(initialValue: task?.title ?? "")
        _notes = State(initialValue: task?.notes ?? "")
        _goalID = State(initialValue: task == nil ? defaultGoal : task?.goalId)
        _due = State(initialValue: Deadline(day: task?.dueDate, instant: task?.dueAt))
        _recurrence = State(initialValue: task?.recurrence)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text(task == nil ? "New Task" : "Edit Task")
                .font(.title2.weight(.semibold))
                .accessibilityAddTraits(.isHeader)
            Form {
                if goalID == nil {
                    TextField("Area name", text: $area, prompt: Text("Inbox")).focused($areaFocused)
                }
                TextField("Action", text: $title, prompt: Text("Complete homework 10"))
                Picker("Area", selection: $goalID) {
                    Text("Other area").tag(nil as Int?)
                    ForEach(goals) { goal in Text(goal.title).tag(Optional(goal.id)) }
                }
                deadline("Deadline", value: $due)
                Picker("Repeat", selection: $recurrence) {
                    Text("Never").tag(nil as TaskRecurrence?)
                    ForEach(TaskRecurrence.allCases) { interval in
                        Text(interval.label).tag(Optional(interval))
                    }
                }
                if recurrence != nil {
                    Text("Completing this task creates the next occurrence.").foregroundStyle(.secondary)
                }
                TextField("Notes", text: $notes, axis: .vertical).lineLimit(2...4)
                if let task {
                    LabeledContent("Created", value: WorkDate.instant(task.createdAt))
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
                Button("Save Task") {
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

    private var canSave: Bool {
        !saving && !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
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
        let deadline = due.values()
        let input = WorkTaskInput(area: goalID != nil || name.isEmpty ? nil : name, title: title, notes: notes,
                                  goalId: goalID, dueDate: deadline.day, dueAt: deadline.instant,
                                  recurrence: recurrence)
        do {
            try await APIClient.Work.save([input], taskID: task?.id, requestID: requestID)
            await onSave(goalID)
            dismiss()
        } catch {
            self.error = error.localizedDescription
        }
    }
}
