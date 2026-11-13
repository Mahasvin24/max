import SwiftUI

struct TrialScreen: View {
    enum Page: String, CaseIterable {
        case plans = "Plans", calendar = "Calendar", connection = "Connection"
    }

    var page: Page
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase
    @State private var plans: [TrialPlan] = []
    @State private var events: [TrialEvent] = []
    @State private var health: TrialHealth?
    @State private var week = Calendar.current.startOfDay(for: .now)
    @State private var reviewing: TrialPlan?
    @State private var error: String?
    @State private var loading = false
    @State private var server = TrialConnection.baseURL
    @State private var token = ""
    @State private var saved = false

    var body: some View {
        List {
            if let error {
                Section {
                    Label(error, systemImage: "exclamationmark.circle")
                    if page != .connection { Button("Retry") { Task { await load() } } }
                }
            }
            if loading { ProgressView() }
            switch page {
            case .plans: planRows
            case .calendar: calendarRows
            case .connection: connectionRows
            }
        }
        .task(id: page) { await load() }
        .refreshable { await load() }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { Task { await load() } }
        }
        .sheet(item: $reviewing) { plan in
            NavigationStack {
                List {
                    if let goal = plan.draft.goal {
                        Section("Goal") { planEntry(goal, label: "Goal") }
                    }
                    planEntries(plan.draft.milestones ?? [], label: "Milestones")
                    planEntries(plan.draft.tasks ?? [], label: "New tasks")
                    planEntries(plan.draft.taskChanges ?? [], label: "Task changes")
                    if let blocks = plan.draft.blocks, !blocks.isEmpty {
                        Section("Work blocks") {
                            ForEach(Array(blocks.enumerated()), id: \.offset) { _, block in
                                VStack(alignment: .leading) {
                                    Text(block.taskIndex.flatMap { index in plan.draft.tasks?.indices.contains(index) == true
                                        ? plan.draft.tasks?[index].title : nil } ?? "Task \(block.taskId ?? 0)")
                                    if let replaced = block.replacesBlockId { Text("Replaces work block \(replaced)") }
                                    Text("\(WorkDate.instant(block.startsAt)) – \(WorkDate.instant(block.endsAt))")
                                        .font(.caption).foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                }
                .navigationTitle("\(plan.draft.title) · v\(plan.version)")
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) { Button("Close") { reviewing = nil } }
                    if plan.acceptedAt == nil {
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Confirm plan") {
                                reviewing = nil
                                Task {
                                    do { _ = try await APIClient.Trial.confirm(plan); await load() }
                                    catch { self.error = error.localizedDescription }
                                }
                            }
                        }
                    }
                }
            }
            #if os(macOS)
            .frame(minWidth: 530, minHeight: 440)
            #endif
        }
    }

    private var planRows: some View {
        Section("Plans") {
            if plans.isEmpty && !loading { Text("Plan with Max in chat to see a draft here.") }
            ForEach(plans) { plan in
                Button {
                    reviewing = plan
                } label: {
                    HStack {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(plan.draft.title)
                            Text(plan.acceptedAt == nil ? "Draft · v\(plan.version)" : "Confirmed · v\(plan.version)")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                        Spacer()
                        Image(systemName: "chevron.right").font(.caption).foregroundStyle(.secondary)
                    }
                    .padding(.vertical, 5)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
            }
        }
    }

    private var calendarRows: some View {
        Group {
            Section {
                HStack {
                    Button("Previous week", systemImage: "chevron.left") { moveWeek(-7) }.labelStyle(.iconOnly)
                    Spacer()
                    if let lastDay = Calendar.current.date(byAdding: .day, value: 6, to: week) {
                        Text(week..<lastDay,
                             format: .interval.month(.abbreviated).day().year())
                    }
                    Spacer()
                    Button("Next week", systemImage: "chevron.right") { moveWeek(7) }.labelStyle(.iconOnly)
                }
                .buttonStyle(.borderless)
            }
            Section("Schedule") {
                if events.isEmpty && !loading { Text("No events or work blocks this week.") }
                ForEach(events, id: \.listID) { event in
                    VStack(alignment: .leading, spacing: 4) {
                        Label(event.title, systemImage: event.kind == "block" ? "checklist" : "calendar")
                        Text(event.allDay == true ? "\(WorkDate.day(event.startsAt)) · All day" :
                             "\(WorkDate.instant(event.startsAt)) – \(WorkDate.instant(event.endsAt))")
                            .font(.caption).foregroundStyle(.secondary)
                        if let location = event.location { Text(location).font(.caption) }
                        if let status = event.attendance {
                            Menu("Attendance · \(status.capitalized)") {
                                ForEach(["attended", "missed", "unknown"], id: \.self) { choice in
                                    Button(choice.capitalized) {
                                        Task {
                                            do {
                                                try await APIClient.Trial.attendance(event.id, observedAt: .now, source: "user", status: choice)
                                                await load()
                                            } catch { self.error = error.localizedDescription }
                                        }
                                    }
                                }
                            }
                            .font(.caption)
                        }
                    }
                }
            }
        }
    }

    private var connectionRows: some View {
        Group {
            Section("Max server") {
                TextField("Server URL", text: $server)
                SecureField("Access token", text: $token)
                Button("Save connection") {
                    do {
                        try TrialConnection.save(server: server, token: token)
                        saved = true
                        token = ""
                        error = nil
                        Task { await load() }
                    } catch { self.error = error.localizedDescription }
                }
                if saved { Text("Connection settings saved.").foregroundStyle(.secondary) }
            }
            Section("Integrations") {
                if let health {
                    LabeledContent("Calendar", value: health.calendar.connected ? "Connected" : "Disconnected")
                    if let synced = health.calendar.syncedAt {
                        LabeledContent("Last synced", value: WorkDate.instant(synced))
                    }
                    LabeledContent("WhatsApp", value: health.whatsapp.state.replacingOccurrences(of: "_", with: " ").capitalized)
                    if let updated = health.whatsapp.updatedAt {
                        LabeledContent("Last heartbeat", value: WorkDate.instant(updated))
                    }
                    LabeledContent("Uncertain sends", value: health.uncertainSends.formatted())
                    LabeledContent("Model input tokens", value: health.modelUsage.inputTokens?.formatted() ?? "—")
                    LabeledContent("Model output tokens", value: health.modelUsage.outputTokens?.formatted() ?? "—")
                }
                Button("Refresh status") { Task { await load() } }
                Button("Connect Google Calendar") {
                    Task {
                        do { openURL(try await APIClient.Trial.googleLink()) }
                        catch { self.error = error.localizedDescription }
                    }
                }
            }
        }
    }

    @ViewBuilder private func planEntries(_ entries: [TrialPlan.Entry], label: String) -> some View {
        if !entries.isEmpty {
            Section(label) {
                ForEach(Array(entries.enumerated()), id: \.offset) { _, entry in
                    planEntry(entry, label: label == "Milestones" ? "Milestone" : "Task")
                }
            }
        }
    }

    private func planEntry(_ entry: TrialPlan.Entry, label: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(entry.title ?? entry.id.map { "\(label) \($0)" } ?? label)
            if let text = entry.description ?? entry.notes, !text.isEmpty { Text(text) }
            if let day = entry.targetDate { Text("Target · \(WorkDate.day(day))") }
            if let day = entry.dueDate { Text("Due · \(WorkDate.day(day))") }
            if let instant = entry.dueAt { Text("Due · \(WorkDate.instant(instant))") }
            if let goal = entry.goalId { Text("Goal · \(goal)") }
            ForEach(entry.changes?.fields ?? [], id: \.self) { Text($0) }
        }
    }

    private func moveWeek(_ days: Int) {
        week = Calendar.current.date(byAdding: .day, value: days, to: week) ?? week
        Task { await load() }
    }

    private func load() async {
        loading = true
        defer { loading = false }
        do {
            switch page {
            case .plans: plans = try await APIClient.Trial.plans()
            case .calendar:
                let start = week
                let end = Calendar.current.date(byAdding: .day, value: 7, to: start) ?? start
                let result = try await APIClient.Trial.events(start: start, end: end)
                if start == week { events = result }
            case .connection: health = try await APIClient.Trial.health()
            }
            error = nil
        } catch { self.error = error.localizedDescription }
    }
}
