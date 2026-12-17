import SwiftUI

struct ChatFormCard: View {
    let form: ChatForm
    let model: ChatViewModel

    private var zone: TimeZone { TimeZone(identifier: form.timezone) ?? .current }
    private var fields: ChatFormFields { model.fields(for: form) }
    private var editable: Bool { form.state == "draft" && !model.isSending && !model.isSubmittingForm }
    static func supports(_ kind: String) -> Bool {
        ["calendar_event", "task", "goal"].contains(kind)
    }

    private var item: String {
        switch form.kind {
        case "task": "task"
        case "goal": "goal"
        default: "event"
        }
    }

    private var symbol: String {
        switch form.kind {
        case "task": "checkmark.square"
        case "goal": "target"
        default: "calendar"
        }
    }

    private var valid: Bool {
        let name = fields.title
        guard let name, !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return false }
        switch form.kind {
        case "calendar_event":
            guard let start = fields.start.flatMap(MaxDate.parse),
                  let end = fields.end.flatMap(MaxDate.parse) else { return false }
            return start < end
        default:
            return true
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Label(form.state == "created" ? "\(item.capitalized) created" : form.state == "discarded" ? "Draft discarded" : "New \(item)",
                  systemImage: form.state == "created" ? "checkmark.circle" : symbol)
                .font(.headline)
                .accessibilityAddTraits(.isHeader)

            if form.state == "created" {
                Text(fields.title ?? item.capitalized)
                if let start = fields.start.flatMap(MaxDate.parse) {
                    Text(start, format: .dateTime.month().day().hour().minute())
                        .foregroundStyle(.secondary)
                }
            } else if form.state != "discarded" {
                if form.state == "draft" {
                    VStack(alignment: .leading, spacing: 12) {
                        switch form.kind {
                        case "goal": goalFields
                        case "task": taskFields
                        default: eventFields
                        }
                    }
                    .disabled(!editable)
                } else {
                    Text("Google Calendar hasn’t confirmed the event yet. Retry to check and finish creating it.")
                        .foregroundStyle(.secondary)
                }
                if let error = model.formError {
                    Text(error)
                        .font(.callout)
                        .foregroundStyle(.secondary)
                        .accessibilityAddTraits(.updatesFrequently)
                }
                if let start = fields.start.flatMap(MaxDate.parse),
                   let end = fields.end.flatMap(MaxDate.parse), end <= start {
                    Text("Choose an end time after the start.")
                        .font(.callout)
                        .foregroundStyle(.secondary)
                }
                HStack {
                    if form.state == "draft" {
                        Button("Discard draft") { Task { await model.submitForm(form, discard: true) } }
                        .disabled(!editable)
                    }
                    Spacer()
                    Button(form.state == "submitting" ? "Retry creation" : "Create \(item)") {
                        Task { await model.submitForm(form) }
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(model.isSending || model.isSubmittingForm || (form.state == "draft" && !valid))
                }
            }
        }
        .environment(\.timeZone, zone)
        .padding(16)
        .frame(maxWidth: 500, alignment: .leading)
        #if os(macOS)
        .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.row))
        #else
        .background(Color.secondary.opacity(0.08), in: .rect(cornerRadius: 12))
        #endif
        .accessibilityElement(children: .contain)
    }

    private var eventFields: some View {
        Group {
            labeledField("Event title", key: \.title)
            dateField("Starts", action: "Set start date and time", key: \.start)
            dateField("Ends", action: "Set end date and time", key: \.end)
            labeledField("Location (optional)", key: \.location)
            Text(form.timezone.replacingOccurrences(of: "_", with: " "))
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }

    private var taskFields: some View {
        Group {
            labeledField("Area", key: \.area)
            labeledField("Action", key: \.title)
            labeledField("Notes (optional)", key: \.notes)
            optionsPicker("Goal", empty: "No goal", key: \.goalId)
            taskDeadline("Soft deadline", day: \.softDueDate, instant: \.softDueAt)
            taskDeadline("Hard deadline", day: \.dueDate, instant: \.dueAt)
        }
    }

    @ViewBuilder private func taskDeadline(_ label: String, day: WritableKeyPath<ChatFormFields, String?>,
                                           instant: WritableKeyPath<ChatFormFields, String?>) -> some View {
        if fields[keyPath: instant] != nil {
            dateField(label, action: "Set \(label.lowercased())", key: instant)
            Button("Clear \(label.lowercased())") { change(instant, to: nil) }
        } else {
            optionalDate(label, key: day)
            Button("Set exact \(label.lowercased())") {
                var updated = fields
                let date = fields[keyPath: day].flatMap(dayFormatter.date(from:))
                updated[keyPath: instant] = MaxDate.stamp(date ?? .now)
                updated[keyPath: day] = nil
                model.editForm(form, fields: updated)
            }
        }
    }

    private var goalFields: some View {
        Group {
            labeledField("Goal title", key: \.title)
            labeledField("Description (optional)", key: \.description)
            optionalDate("Target date", key: \.targetDate)
        }
    }

    private func optionsPicker(_ title: String, empty: String,
                               key: WritableKeyPath<ChatFormFields, Int?>) -> some View {
        Picker(title, selection: Binding(get: { fields[keyPath: key] },
                                         set: { setField(key, to: $0) })) {
            Text(empty).tag(nil as Int?)
            let options = form.options ?? []
            if let selected = fields[keyPath: key], !options.contains(where: { $0.id == selected }) {
                Text("Previously selected").tag(Optional(selected))
            }
            ForEach(options) { option in
                Text(option.name).tag(Optional(option.id))
            }
        }
    }

    private var dayFormatter: DateFormatter {
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = zone
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter
    }

    @ViewBuilder private func optionalDate(_ label: String, key: WritableKeyPath<ChatFormFields, String?>) -> some View {
        if fields[keyPath: key] != nil {
            DatePicker(label, selection: Binding(
                get: { fields[keyPath: key].flatMap(dayFormatter.date(from:)) ?? .now },
                set: { change(key, to: dayFormatter.string(from: $0)) }), displayedComponents: .date)
            Button("Clear \(label.lowercased())") { change(key, to: nil) }
        } else {
            Button("Set \(label.lowercased())") { change(key, to: dayFormatter.string(from: .now)) }
        }
    }

    private func textField(_ key: WritableKeyPath<ChatFormFields, String?>) -> Binding<String> {
        Binding(get: { fields[keyPath: key] ?? "" }, set: { change(key, to: $0.isEmpty ? nil : $0) })
    }

    private func labeledField(_ title: String, key: WritableKeyPath<ChatFormFields, String?>) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.caption).foregroundStyle(.secondary).accessibilityHidden(true)
            TextField(title, text: textField(key))
                .textFieldStyle(.roundedBorder)
                .accessibilityLabel(title)
        }
    }

    private func dateField(_ title: String, action: String, key: WritableKeyPath<ChatFormFields, String?>) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            if fields[keyPath: key].flatMap(MaxDate.parse) != nil {
                DatePicker(title, selection: Binding(
                    get: { fields[keyPath: key].flatMap(MaxDate.parse) ?? .now },
                    set: { change(key, to: MaxDate.stamp($0)) }
                ))
            } else {
                Button(action) {
                    let reference = fields.start.flatMap(MaxDate.parse) ?? .now
                    change(key, to: MaxDate.stamp(key == \.end ? reference.addingTimeInterval(3600) : reference))
                }
            }
        }
    }

    private func change(_ key: WritableKeyPath<ChatFormFields, String?>, to value: String?) {
        setField(key, to: value)
    }

    private func setField<Value>(_ key: WritableKeyPath<ChatFormFields, Value>, to value: Value) {
        var updated = fields
        updated[keyPath: key] = value
        model.editForm(form, fields: updated)
    }
}
