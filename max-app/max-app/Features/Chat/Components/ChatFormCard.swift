import SwiftUI

struct ChatFormCard: View {
    let form: ChatForm
    let model: ChatViewModel
    @State private var customArea = false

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
            if form.state == "created" {
                DisclosureGroup {
                    VStack(alignment: .leading, spacing: 6) {
                        ForEach(Array(confirmation.enumerated()), id: \.offset) { _, value in
                            Text(value).textSelection(.enabled)
                        }
                    }.font(.callout).padding(.top, 8)
                } label: {
                    Label(fields.title ?? item.capitalized, systemImage: "checkmark.circle.fill")
                        .font(.headline)
                }
            } else if form.state == "discarded" {
                Text("Draft discarded").foregroundStyle(.secondary)
            } else {
                Label("New \(item)", systemImage: symbol).font(.headline).foregroundStyle(Color.accentColor)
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
        #if os(macOS)
        .frame(maxWidth: 430, alignment: .leading)
        .background(Color.surfaceElevated, in: .rect(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).strokeBorder(Color.borderSubtle))
        #else
        .frame(maxWidth: 500, alignment: .leading)
        .background(Color.secondary.opacity(0.08), in: .rect(cornerRadius: 12))
        #endif
        .accessibilityElement(children: .contain)
    }

    private var confirmation: [String] {
        let area = form.options?.first { $0.id == fields.goalId }?.name ?? fields.area
        return [area, fields.description, fields.notes, fields.location,
                fields.start.map { "Starts · " + WorkDate.instant($0) },
                fields.end.map { "Ends · " + WorkDate.instant($0) },
                fields.targetDate.map { "Target · " + WorkDate.day($0) },
                fields.recurrence?.label,
                fields.dueDate.map { "Due · " + WorkDate.day($0) },
                fields.dueAt.map { "Due · " + WorkDate.instant($0) }].compactMap { $0 }.filter { !$0.isEmpty }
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
            #if os(macOS)
            TextField("Task title", text: textField(\.title))
                .textFieldStyle(.plain).font(.system(size: 16, weight: .semibold))
            TextField("Add notes", text: textField(\.notes), axis: .vertical)
                .textFieldStyle(.plain).lineLimit(1...3)
            Divider()
            areaPicker
            #else
                areaPicker
                labeledField("Action", key: \.title)
                labeledField("Notes (optional)", key: \.notes)
            #endif
            taskDeadline("Deadline", day: \.dueDate, instant: \.dueAt)
            Picker("Repeat", selection: Binding(
                get: { fields.recurrence },
                set: { setField(\.recurrence, to: $0) }
            )) {
                Text("Never").tag(nil as TaskRecurrence?)
                ForEach(TaskRecurrence.allCases) { interval in
                    Text(interval.label).tag(Optional(interval))
                }
            }
        }
    }

    @ViewBuilder private func taskDeadline(_ label: String, day: WritableKeyPath<ChatFormFields, String?>,
                                           instant: WritableKeyPath<ChatFormFields, String?>) -> some View {
        #if os(macOS)
        let timed = fields[keyPath: instant].flatMap(MaxDate.parse)
        let dated = fields[keyPath: day].flatMap(dayFormatter.date(from:))
        let value = timed ?? dated
        HStack {
            Text(label)
            Spacer()
            if let value {
                DatePicker(label, selection: Binding(
                    get: { value },
                    set: { date in
                        if timed != nil { change(instant, to: MaxDate.stamp(date)) }
                        else { change(day, to: dayFormatter.string(from: date)) }
                    }), displayedComponents: timed == nil ? .date : [.date, .hourAndMinute])
                    .labelsHidden().fixedSize()
            }
            Menu {
                Button("Date only") {
                    var updated = fields
                    updated[keyPath: day] = dayFormatter.string(from: value ?? .now)
                    updated[keyPath: instant] = nil
                    model.editForm(form, fields: updated)
                }
                Button("Date and time") {
                    var updated = fields
                    updated[keyPath: day] = nil
                    updated[keyPath: instant] = MaxDate.stamp(value ?? .now)
                    model.editForm(form, fields: updated)
                }
                if value != nil {
                    Button("Clear deadline") {
                        var updated = fields
                        updated[keyPath: day] = nil
                        updated[keyPath: instant] = nil
                        model.editForm(form, fields: updated)
                    }
                }
            } label: {
                if value == nil { Text("Set date") } else { Image(systemName: "ellipsis.circle") }
            }.fixedSize().accessibilityLabel("Change \(label.lowercased())")
        }
        #else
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
        #endif
    }

    private var goalFields: some View {
        Group {
            labeledField("Goal title", key: \.title)
            labeledField("Description (optional)", key: \.description)
            optionalDate("Target date", key: \.targetDate)
        }
    }

    private var areaPicker: some View {
        let choices = form.areas ?? []
        let options = form.options ?? []
        let selection = Binding<String>(
            get: {
                if let goal = fields.goalId { return "goal:\(goal)" }
                if !customArea, let area = fields.area, choices.contains(area) { return "area:" + area }
                return "custom"
            },
            set: { value in
                var updated = fields
                customArea = value == "custom"
                updated.goalId = value.hasPrefix("goal:") ? Int(value.dropFirst(5)) : nil
                updated.area = value.hasPrefix("area:") ? String(value.dropFirst(5)) : nil
                model.editForm(form, fields: updated)
            })
        return VStack(alignment: .leading, spacing: 6) {
            Picker("Area", selection: selection) {
                Text("Other area").tag("custom")
                ForEach(choices, id: \.self) { Text($0).tag("area:" + $0) }
                if let id = fields.goalId, !options.contains(where: { $0.id == id }) {
                    Text("Previously selected").tag("goal:\(id)")
                }
                ForEach(options) { option in
                    Label(option.name, systemImage: "target").tag("goal:\(option.id)")
                }
            }
            if selection.wrappedValue == "custom" {
                TextField("Area name (defaults to Inbox)", text: textField(\.area)).textFieldStyle(.roundedBorder)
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
