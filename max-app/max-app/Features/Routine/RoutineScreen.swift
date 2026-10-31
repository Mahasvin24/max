// Provenance: HAND-BUILT. Native SwiftUI controls using Max's existing design tokens.
import SwiftUI

struct RoutineScreen: View {
    // Keep manual management compiled and restorable while we evaluate chat-only setup.
    private static let manualManagementEnabled = false
    var onTalkToMax: () -> Void
    @State private var store = RoutineStore.shared
    @State private var section = "Today"
    @State private var editor: RoutineEditorTarget?

    init(initialSection: String = "Today", onTalkToMax: @escaping () -> Void = {}) {
        _section = State(initialValue: initialSection)
        self.onTalkToMax = onTalkToMax
    }

    var body: some View {
        GeometryReader { geometry in
            ScrollView {
                VStack(alignment: .leading, spacing: AppSpacing.xxl) {
                    HStack {
                        VStack(alignment: .leading, spacing: AppSpacing.s) {
                            Text("Routine").font(AppFont.sidebarHeader)
                            Text(Date.now.formatted(date: .complete, time: .omitted))
                                .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                        }
                        Spacer()
                        Button("Talk to Max", action: onTalkToMax)
                        if Self.manualManagementEnabled {
                            Button { editor = .settings } label: {
                                Image(systemName: "gearshape").font(AppFont.toolbarIcon)
                            }.buttonStyle(.plain).help("Reminder settings").accessibilityLabel("Reminder settings")
                            Menu {
                                Button("Add habit") { editor = .habit(nil) }
                                    .disabled(store.snapshot?.groups.isEmpty ?? true)
                                Button("Add group") { editor = .group(nil) }
                            } label: { Label("Add", systemImage: "plus") }
                        }
                    }
                    Picker("Routine section", selection: $section) {
                        Text("Today").tag("Today")
                        Text("History").tag("History")
                        Text("Context").tag("Context")
                    }.pickerStyle(.segmented).labelsHidden()

                    if let error = store.error {
                        HStack {
                            Text(error).font(AppFont.caption).textSelection(.enabled)
                            Spacer()
                            Button("Retry") { Task { await store.refresh() } }
                        }.foregroundStyle(Color.textSecondary)
                    }
                    if let warning = store.notificationWarning {
                        HStack {
                            Text(warning).font(AppFont.caption)
                            Spacer()
                            Button("Enable notifications") { Task { await store.requestNotifications() } }
                        }.foregroundStyle(Color.textSecondary)
                    }
                    if let state = store.snapshot {
                        if section == "Today" { today(state, availableWidth: geometry.size.width) }
                        else if section == "History" { history(state) }
                        else { context(state) }
                    } else if store.error == nil {
                        ProgressView("Loading routines")
                    }
                }
                .padding(AppSpacing.xxl)
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        }
        .sheet(item: $editor) { target in
            RoutineEditor(target: target, store: store)
        }
        .task { await store.refresh() }
    }

    private func today(_ state: RoutineSnapshot, availableWidth: CGFloat) -> some View {
        let wide = availableWidth >= AppSpacing.routineGroupMinimumWidth * 2 + AppSpacing.xl + AppSpacing.xxl * 2
        let columns = Array(repeating: GridItem(.flexible(), spacing: AppSpacing.xl, alignment: .top), count: wide && state.groups.count > 1 ? 2 : 1)
        return VStack(alignment: .leading, spacing: AppSpacing.xl) {
            if state.groups.isEmpty {
                Text("Build a rhythm for your day.").font(AppFont.message)
                Text("Tell Max what you do in the morning and night to set up your routine.")
                    .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                if Self.manualManagementEnabled {
                    Button("Add your first group") { editor = .group(nil) }
                }
            }
            LazyVGrid(columns: columns, alignment: .leading, spacing: AppSpacing.xl) {
                ForEach(state.groups) { group in
                    VStack(alignment: .leading, spacing: AppSpacing.l) {
                        HStack {
                            VStack(alignment: .leading, spacing: AppSpacing.xs) {
                                Text(group.name).font(AppFont.sidebar.weight(.semibold))
                                if let plan = state.nightPlan, plan.enabled, plan.groupId == group.id {
                                    Text("Wind down at \(plan.startTime) · In bed before \(plan.bedtimeTarget)")
                                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                                        .fixedSize(horizontal: false, vertical: true)
                                }
                            }
                            Spacer()
                            Menu {
                                if Self.manualManagementEnabled {
                                    Button("Add habit") { editor = .habit(RoutineHabit(id: 0, groupId: group.id, name: "", weekdays: Array(0...6), medication: false)) }
                                    Button("Edit group") { editor = .group(group) }
                                }
                                Button("Snooze remaining 20 min") {
                                    let ids = state.occurrences.filter { $0.day == state.today && $0.groupId == group.id && $0.status == "pending" }.map(\.id)
                                    Task {
                                        if state.nightPlan?.groupId == group.id { await store.snoozeNight(state.today) }
                                        if !ids.isEmpty { await store.act(ids, "snooze") }
                                    }
                                }
                                if Self.manualManagementEnabled {
                                    Button("Archive group", role: .destructive) {
                                        Task { _ = await store.perform { try await APIClient.Routines.archive("groups/\(group.id)") } }
                                    }
                                }
                            } label: { Image(systemName: "ellipsis") }
                            .menuStyle(.borderlessButton).fixedSize().help("Group actions")
                        }
                        let habits = state.habits.filter { habit in
                            // A move between groups takes effect tomorrow, like other schedule edits.
                            let occurrence = state.occurrences.first { $0.day == state.today && $0.habitId == habit.id }
                            return (occurrence?.groupId ?? habit.groupId) == group.id
                        }
                        if habits.isEmpty {
                            Text(state.nightPlan?.enabled == true && state.nightPlan?.groupId == group.id
                                 ? "Time to take care of yourself and settle in for sleep. Tell Max which nightly habits to include."
                                 : "No habits yet. Tell Max what belongs in this part of your day.")
                                .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                        }
                        ForEach(habits) { habit in
                            let occurrence = state.occurrences.first { $0.day == state.today && $0.habitId == habit.id }
                            HStack(alignment: .top, spacing: AppSpacing.m) {
                                Button {
                                    if let occurrence { Task { await store.act([occurrence.id], "done") } }
                                } label: {
                                    Image(systemName: occurrence?.status == "completed" ? "checkmark.circle.fill" : "circle")
                                        .font(AppFont.toolbarIcon)
                                }
                                .buttonStyle(.plain)
                                .frame(width: AppSpacing.iconButtonSize, height: AppSpacing.iconButtonSize)
                                .disabled(occurrence == nil || occurrence?.status == "completed")
                                .accessibilityLabel("Complete \(habit.name)")
                                VStack(alignment: .leading, spacing: AppSpacing.xs) {
                                    Text(occurrence?.name ?? habit.name).font(AppFont.message)
                                        .frame(minHeight: AppSpacing.iconButtonSize, alignment: .leading)
                                    let target = occurrence?.dueAt.map { RoutineDate.clock($0, timezone: state.settings.timezone) } ?? habit.dueTime
                                    let nightPaused = state.nightSession?.groupId == group.id
                                        && (state.nightSession?.snoozedUntil.flatMap(RoutineDate.parse).map { $0 > .now } ?? false)
                                    let paused = occurrence?.status == "pending" && !habit.medication
                                        && (state.memory.contains { $0.pauseOrdinary != 0 } || nightPaused)
                                    HStack(spacing: AppSpacing.s) {
                                        if let target {
                                            Text("By \(target)").foregroundStyle(Color.textSecondary)
                                            Text("·").foregroundStyle(Color.textSecondary)
                                        }
                                        Text(paused ? "Reminders paused" : (occurrence?.detail ?? "Not scheduled today"))
                                            .foregroundStyle(statusColor(occurrence, paused: paused))
                                    }.font(AppFont.caption)
                                }
                                Spacer(minLength: 0)
                                Menu {
                                    if let occurrence, occurrence.status == "pending" {
                                        Button("Snooze 20 min") { Task { await store.act([occurrence.id], "snooze") } }
                                        Button("Snooze 1 hour") { Task { await store.act([occurrence.id], "snooze", minutes: 60) } }
                                        Button("Skip today") { Task { await store.act([occurrence.id], "skip") } }
                                    }
                                    if Self.manualManagementEnabled {
                                        Button("Edit habit") { editor = .habit(habit) }
                                        Button("Archive habit", role: .destructive) {
                                            Task { _ = await store.perform { try await APIClient.Routines.archive("habits/\(habit.id)") } }
                                        }
                                    }
                                } label: { Image(systemName: "ellipsis") }
                                .menuStyle(.borderlessButton).fixedSize().help("Actions for \(habit.name)")
                                .frame(height: AppSpacing.iconButtonSize)
                                .disabled(!Self.manualManagementEnabled && occurrence?.status != "pending")
                            }
                        }
                    }
                    .padding(AppSpacing.xl)
                    .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.panelCard))
                }
            }
            Text("Max considers your context before nudging you. Talk to Max when your day changes.")
                .font(AppFont.caption).foregroundStyle(Color.textSecondary)
        }
    }

    private func statusColor(_ occurrence: RoutineOccurrence?, paused: Bool = false) -> Color {
        guard let occurrence else { return .textSecondary }
        switch occurrence.status {
        case "completed": return .routineCompleted
        case "missed": return .routineMissed
        case "skipped": return .textSecondary
        default:
            if paused { return .routineDeferred }
            if let until = occurrence.snoozedUntil.flatMap(RoutineDate.parse), until > .now { return .routineDeferred }
            if let due = occurrence.dueAt.flatMap(RoutineDate.parse), due < .now { return .routineOverdue }
            return .textSecondary
        }
    }

    private func history(_ state: RoutineSnapshot) -> some View {
        VStack(alignment: .leading, spacing: AppSpacing.l) {
            Text("Last seven days").font(AppFont.sidebar.weight(.semibold))
            if state.occurrences.isEmpty {
                Text("Your routine history will appear as you build your rhythm.")
                    .font(AppFont.message).foregroundStyle(Color.textSecondary)
            }
            ForEach(Array(Set(state.occurrences.map(\.day))).sorted(by: >), id: \.self) { day in
                let items = state.occurrences.filter { $0.day == day }
                let completed = items.filter { $0.status == "completed" }.count
                VStack(alignment: .leading, spacing: AppSpacing.m) {
                    HStack {
                        Text(day).font(AppFont.sidebar.weight(.medium))
                        Spacer()
                        Text("\(completed)/\(items.count) completed")
                            .font(AppFont.caption).monospacedDigit()
                    }
                    ForEach(items) { item in
                        HStack(alignment: .firstTextBaseline) {
                            VStack(alignment: .leading, spacing: AppSpacing.xs) {
                                Text(item.name).font(AppFont.message)
                                Text(item.groupName).font(AppFont.caption).foregroundStyle(Color.textSecondary)
                            }
                            Spacer()
                            Text(item.detail).font(AppFont.caption).foregroundStyle(statusColor(item))
                        }
                    }
                }.padding(AppSpacing.xl)
                    .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.panelCard))
            }
        }
    }

    private func context(_ state: RoutineSnapshot) -> some View {
        VStack(alignment: .leading, spacing: AppSpacing.l) {
            Text("What Max remembers").font(AppFont.sidebar.weight(.semibold))
            Text("Tell Max when you're sick, traveling, or changing your day. Temporary context expires automatically.")
                .font(AppFont.message).foregroundStyle(Color.textSecondary)
            if state.memory.isEmpty { Text("No active context.").font(AppFont.caption) }
            ForEach(state.memory) { memory in
                VStack(alignment: .leading, spacing: AppSpacing.m) {
                    Text(memory.kind == "long_term" ? "Long-term memory" : "Short-term context")
                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                    Text(memory.fact).font(AppFont.message)
                    if memory.pauseOrdinary != 0 {
                        Text("Ordinary routine nudges paused; medication reminders remain active.")
                            .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                    }
                    Text(memory.expiresAt.flatMap(RoutineDate.parse).map {
                        "Expires \($0.formatted(date: .abbreviated, time: .omitted)) at \(RoutineDate.clock(RoutineDate.stamp($0), timezone: state.settings.timezone))"
                    } ?? "Until you clear it").font(AppFont.caption).foregroundStyle(Color.textSecondary)
                    if Self.manualManagementEnabled {
                        HStack {
                            Button("Edit") { editor = .memory(memory) }

                        }
                    }
                    Button("Forget") { Task { _ = await store.perform { try await APIClient.Routines.archive("memory/\(memory.id)") } } }
                        .font(AppFont.caption)
                }.frame(maxWidth: .infinity, alignment: .leading)
                    .padding(AppSpacing.xl)
                    .background(Color.surfaceElevated, in: .rect(cornerRadius: AppRadius.panelCard))
            }
        }
    }
}

private enum RoutineEditorTarget: Identifiable {
    case group(RoutineGroup?), habit(RoutineHabit?), settings, memory(RoutineMemory)
    var id: String {
        switch self {
        case .group(let g): return "group.\(g?.id ?? 0)"
        case .habit(let h): return "habit.\(h?.id ?? 0)"
        case .settings: return "settings"
        case .memory(let m): return "memory.\(m.id)"
        }
    }
}

private struct RoutineEditor: View {
    let target: RoutineEditorTarget
    var store: RoutineStore
    @Environment(\.dismiss) private var dismiss
    @State private var name = ""
    @State private var dueTime = ""
    @State private var groupId = 0
    @State private var days = Set(0...6)
    @State private var medication = false
    @State private var zone = "America/Los_Angeles"
    @State private var quietEnd = "7:00 AM"
    @State private var cutoff = "11:00 PM"
    @State private var pause = false
    @State private var expires = true
    @State private var expiry = Date.now.addingTimeInterval(3600)

    var body: some View {
        VStack(alignment: .leading, spacing: AppSpacing.xl) {
            Text(title).font(AppFont.sidebarHeader)
            Form {
                switch target {
                case .group:
                    TextField("Group name", text: $name)
                    Text("Groups organize your habits. Each habit can have its own completion target.")
                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                case .habit:
                    TextField("Habit name", text: $name)
                    Picker("Part of day", selection: $groupId) {
                        ForEach(store.snapshot?.groups ?? []) { group in Text(group.name).tag(group.id) }
                    }
                    HStack {
                        ForEach(0..<7) { day in
                            Toggle(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][day], isOn: Binding(
                                get: { days.contains(day) },
                                set: { if $0 { days.insert(day) } else { days.remove(day) } }
                            )).toggleStyle(.button)
                        }
                    }
                    TextField("Complete by (e.g. 9:00 AM; empty for flexible)", text: $dueTime)
                    Toggle("Medication reminder", isOn: $medication)
                    Text("Illness context won't automatically pause medication reminders.")
                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                case .settings:
                    TextField("Timezone (IANA name)", text: $zone)
                    TextField("Quiet hours end (e.g. 7:00 AM)", text: $quietEnd)
                    TextField("Daily cutoff (e.g. 11:00 PM)", text: $cutoff)
                    Text("Max decides when to nudge after each habit's completion target. Nudges are at least 20 minutes apart. Schedule changes apply to future occurrences.")
                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                case .memory:
                    TextField("Remembered context", text: $name, axis: .vertical)
                    Toggle("Pause ordinary routine reminders", isOn: $pause)
                    Toggle("Expires automatically", isOn: $expires)
                    if expires { DatePicker("Expires", selection: $expiry).environment(\.locale, Locale(identifier: "en_US")) }
                }
            }.formStyle(.grouped)
            if let error = store.error { Text(error).font(AppFont.caption).foregroundStyle(Color.textSecondary).textSelection(.enabled) }
            HStack {
                Spacer()
                Button("Cancel") { dismiss() }.keyboardShortcut(.cancelAction)
                Button(store.isSaving ? "Saving…" : "Save") { Task { await save() } }
                    .keyboardShortcut(.defaultAction).disabled(store.isSaving || !valid)
            }
        }
        .padding(AppSpacing.xxl).frame(width: 560)
        .background(Color.surface).foregroundStyle(Color.textPrimary)
        .onAppear(perform: load)
    }

    private var title: String {
        switch target {
        case .group(let value): return value == nil ? "Add group" : "Edit group"
        case .habit(let value): return value == nil || value?.id == 0 ? "Add habit" : "Edit habit"
        case .settings: return "Reminder settings"
        case .memory: return "Edit context"
        }
    }
    private var valid: Bool {
        switch target {
        case .settings: return !zone.isEmpty && !quietEnd.isEmpty && !cutoff.isEmpty
        case .habit: return !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty && !days.isEmpty && groupId != 0
        default: return !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }
    }
    private func load() {
        store.error = nil
        switch target {
        case .group(let g):
            if let g { name = g.name }
        case .habit(let h):
            groupId = h?.groupId ?? store.snapshot?.groups.first?.id ?? 0
            if let h { name = h.name; days = Set(h.weekdays); medication = h.medication; dueTime = h.dueTime ?? "" }
        case .settings:
            if let cfg = store.snapshot?.settings { zone = cfg.timezone; quietEnd = RoutineDate.wallClock(cfg.quietEnd); cutoff = RoutineDate.wallClock(cfg.cutoff) }
        case .memory(let m):
            name = m.fact; pause = m.pauseOrdinary != 0; expires = m.expiresAt != nil
            expiry = m.expiresAt.flatMap(RoutineDate.parse) ?? Date.now.addingTimeInterval(3600)
        }
    }
    private func save() async {
        let success = await store.perform {
            switch target {
            case .group(let g):
                try await APIClient.Routines.saveGroup(.init(id: g?.id ?? 0, name: name.trimmingCharacters(in: .whitespacesAndNewlines)), isNew: g == nil)
            case .habit(let h):
                try await APIClient.Routines.saveHabit(.init(id: h?.id ?? 0, groupId: groupId, name: name.trimmingCharacters(in: .whitespacesAndNewlines), weekdays: days.sorted(), medication: medication, dueTime: dueTime.isEmpty ? nil : dueTime), isNew: h == nil || h?.id == 0)
            case .settings:
                try await APIClient.Routines.saveSettings(.init(timezone: zone, quietEnd: quietEnd, cutoff: cutoff))
            case .memory(let m):
                try await APIClient.Routines.saveMemory(.init(id: m.id, fact: name, expiresAt: expires ? RoutineDate.stamp(expiry) : nil, pauseOrdinary: pause ? 1 : 0))
            }
        }
        if success { dismiss() }
    }
}
