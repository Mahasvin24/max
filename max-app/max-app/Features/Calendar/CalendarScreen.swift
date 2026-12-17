import SwiftUI

struct CalendarScreen: View {
    enum Page: String, CaseIterable {
        case calendar = "Calendar", connection = "Connection"
    }

    var page: Page
    var onTalkToMax: (() -> Void)? = nil
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase
    @State private var plans: [TrialPlan] = []
    @State private var events: [TrialEvent] = []
    @State private var health: TrialHealth?
    #if os(macOS)
    @State private var week = Self.currentWeek
    private static var currentWeek: Date {
        Calendar.current.dateInterval(of: .weekOfYear, for: .now)?.start ?? Calendar.current.startOfDay(for: .now)
    }
    private var currentWeek: Date { Self.currentWeek }
    #else
    @State private var week = Calendar.current.startOfDay(for: .now)
    #endif
    @State private var updatingAttendance: String?
    @State private var attendanceError: (eventID: String, message: String)?
    @State private var reviewing: TrialPlan?
    @State private var confirmationError: String?
    @State private var confirmationIsStale = false
    @State private var confirming = false
    @State private var credentialsError: String?
    @State private var calendarConnectionError: String?
    @State private var connectingCalendar = false
    @State private var loaded = false
    @State private var requestID = UUID()
    @State private var error: String?
    @State private var loading = false
    @State private var server = TrialConnection.baseURL
    @State private var token = ""
    @State private var saved = false
    @State private var showsCalendarTrends = false

    var body: some View {
        pageContent
            .task(id: page) { await load() }
            .onChange(of: week) { _, _ in Task { await load() } }
            .refreshable { await load() }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { Task { await load() } }
            }
            .sheet(isPresented: Binding(
                get: { reviewing != nil },
                set: { if !$0 { reviewing = nil } }
            )) {
                if let plan = reviewing { planReview(plan) }
            }
            .sheet(isPresented: $showsCalendarTrends) { calendarTrendsSheet }
    }

    @ViewBuilder private var pageContent: some View {
        #if os(macOS)
        WorkspaceCanvas {
            switch page {
            case .calendar: desktopCalendar; desktopPlans
            case .connection: desktopIntegrations
            }
        }
        .foregroundStyle(Color.textPrimary)
        #else
        List {
            if let error {
                Section {
                    Label(error, systemImage: "exclamationmark.circle")
                    if page != .connection { Button("Retry") { Task { await load() } } }
                }
            }
            if loading { ProgressView() }
            switch page {
            case .calendar: calendarRows; planRows
            case .connection: connectionRows
            }
        }
        #endif
    }

    private var calendarTrendsSheet: some View {
        NavigationStack {
            CalendarTrendsView()
                .navigationTitle("Calendar trends")
                .toolbar {
                    Button("Done") { showsCalendarTrends = false }
                }
        }
        #if os(macOS)
        .frame(minWidth: 460, minHeight: 450)
        #endif
    }

    private func planReview(_ plan: TrialPlan) -> some View {
        NavigationStack {
            #if os(macOS)
            VStack(spacing: 0) {
                WorkspaceCanvas {
                    WorkspaceTitle(title: plan.draft.title, detail: planRevision(plan))
                    if let confirmationError {
                        WorkspaceNotice(message: confirmationError)
                    }
                    if plan.acceptedAt == nil {
                        Text(plan.draft.blocks?.isEmpty == false
                             ? "Confirming applies these changes and schedules the work blocks below."
                             : "Confirming applies the goal and task changes below.")
                            .font(AppFont.sidebar)
                            .foregroundStyle(Color.textSecondary)
                    }
                    reviewSections(plan)
                }
                .padding(.top, AppSpacing.xl)
                Divider()
                HStack {
                    Button("Close") { reviewing = nil }
                        .disabled(confirming)
                    Spacer()
                    if plan.acceptedAt == nil {
                        if confirmationIsStale {
                            Button("Load latest revision") { Task { await reloadReview(plan) } }
                                .buttonStyle(.borderedProminent)
                                .disabled(confirming)
                        } else {
                            Button(confirming ? "Confirming…" : "Confirm plan") { Task { await confirm(plan) } }
                                .buttonStyle(.borderedProminent)
                                .disabled(confirming)
                        }
                    }
                }
                .padding(AppSpacing.l)
            }
            .background(Color.surface)
            .foregroundStyle(Color.textPrimary)
            .interactiveDismissDisabled(confirming)
            .frame(width: 600, height: 540)
            #else
            List {
                if let confirmationError { Text(confirmationError) }
                reviewSections(plan)
            }
            .navigationTitle("\(plan.draft.title) · v\(plan.version)")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Close") { reviewing = nil } }
                if plan.acceptedAt == nil {
                    ToolbarItem(placement: .confirmationAction) {
                        if confirmationIsStale {
                            Button("Load latest revision") { Task { await reloadReview(plan) } }
                                .disabled(confirming)
                        } else {
                            Button("Confirm plan") { Task { await confirm(plan) } }
                                .disabled(confirming)
                        }
                    }
                }
            }
            .interactiveDismissDisabled(confirming)
            #endif
        }
    }

    @ViewBuilder private func reviewSections(_ plan: TrialPlan) -> some View {
        if let goal = plan.draft.goal {
            reviewSection(goal.id == nil ? "New goal" : "Goal changes") { planEntry(goal, label: "Goal") }
        }
        planEntries(plan.draft.milestones ?? [], label: "Milestones")
        planEntries(plan.draft.tasks ?? [], label: "New tasks")
        planEntries(plan.draft.taskChanges ?? [], label: "Task changes")
        if let blocks = plan.draft.blocks, !blocks.isEmpty {
            reviewSection("Work blocks") {
                ForEach(Array(blocks.enumerated()), id: \.offset) { _, block in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(blockTitle(block, plan: plan))
                        Text("\(WorkDate.instant(block.startsAt)) – \(WorkDate.instant(block.endsAt))")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        if let replaced = block.replacesBlockId {
                            Text("Replaces work block \(replaced)")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                    }
                }
            }
        }
    }

    @ViewBuilder private func reviewSection<Content: View>(
        _ title: String, @ViewBuilder content: () -> Content
    ) -> some View {
        #if os(macOS)
        WorkspaceSection(title: title, content: content)
        #else
        Section(title, content: content)
        #endif
    }

    private func blockTitle(_ block: TrialPlan.Block, plan: TrialPlan) -> String {
        if let index = block.taskIndex, let tasks = plan.draft.tasks, tasks.indices.contains(index),
           let title = tasks[index].title { return title }
        if let id = block.taskId { return "Task \(id)" }
        return "Scheduled task"
    }

    private func planRevision(_ plan: TrialPlan) -> String {
        if let acceptedAt = plan.acceptedAt {
            return "Confirmed \(WorkDate.instant(acceptedAt)) · Revision \(plan.version)"
        }
        return "Draft · Revision \(plan.version)"
    }

    private func openReview(_ plan: TrialPlan) {
        confirmationError = nil
        confirmationIsStale = false
        reviewing = plan
    }

    private func confirm(_ plan: TrialPlan) async {
        guard !confirming, reviewing?.id == plan.id, !confirmationIsStale else { return }
        confirming = true
        defer { confirming = false }
        confirmationError = nil
        do {
            let confirmed = try await APIClient.Trial.confirm(plan)
            if let index = plans.firstIndex(where: { $0.id == confirmed.id }) { plans[index] = confirmed }
            if reviewing?.id == plan.id { reviewing = confirmed }
            await load()
        } catch APIError.requestFailed(statusCode: 409, message: _) {
            confirmationError = "This revision can’t be confirmed. Load the latest revision and review the changes before confirming."
            confirmationIsStale = true
        } catch {
            confirmationError = "Couldn’t confirm this plan. Try confirming again."
        }
    }

    private func reloadReview(_ plan: TrialPlan) async {
        guard !confirming else { return }
        confirming = true
        defer { confirming = false }
        do {
            let latest = try await APIClient.Trial.plans()
            plans = latest
            guard reviewing?.id == plan.id else { return }
            if let updated = latest.first(where: { $0.id == plan.id }), updated.version != plan.version || updated.acceptedAt != nil {
                openReview(updated)
            } else {
                confirmationError = "No newer revision is available. Ask Max in chat to revise the plan."
            }
        } catch {
            confirmationError = "Couldn’t load the latest revision. Try again."
        }
    }

    #if os(macOS)
    private var desktopPlans: some View {
        Group {
            HStack(alignment: .top, spacing: AppSpacing.m) {
                Text("Plans").font(AppFont.workspaceSection).accessibilityAddTraits(.isHeader)
                if let onTalkToMax { Button("Talk to Max", action: onTalkToMax) }
            }
            loadStatus("Loading plans")
            if loaded && plans.isEmpty {
                WorkspaceSection(title: "No plans yet") {
                    Text("Ask Max in chat to draft a plan for a goal, deadline, or project.")
                        .foregroundStyle(Color.textSecondary)
                }
            }
            planGroup(plans.filter { $0.acceptedAt == nil }, title: "Drafts")
            planGroup(plans.filter { $0.acceptedAt != nil }, title: "Confirmed")
        }
    }

    @ViewBuilder private func planGroup(_ items: [TrialPlan], title: String) -> some View {
        if !items.isEmpty {
            WorkspaceSection(title: title) {
                ForEach(items) { plan in
                    if plan.id != items.first?.id { Divider() }
                    HStack(spacing: AppSpacing.m) {
                        VStack(alignment: .leading, spacing: AppSpacing.xs) {
                            Text(plan.draft.title).font(AppFont.sidebar)
                            Text(planRevision(plan))
                                .font(AppFont.caption)
                                .foregroundStyle(Color.textSecondary)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        Button(plan.acceptedAt == nil ? "Review draft" : "View plan") { openReview(plan) }
                            .accessibilityLabel("\(plan.acceptedAt == nil ? "Review" : "View") \(plan.draft.title), revision \(plan.version)")
                    }
                }
            }
        }
    }

    private var desktopIntegrations: some View {
        Group {
            WorkspaceSection(title: "Max server") {
                Grid(alignment: .leading, horizontalSpacing: AppSpacing.m, verticalSpacing: AppSpacing.s) {
                    GridRow {
                        Text("Server URL").accessibilityHidden(true)
                        TextField("Server URL", text: $server, prompt: Text("https://max.example.com"))
                            .labelsHidden()
                            .textFieldStyle(.roundedBorder)
                    }
                    GridRow {
                        Text("Access token").accessibilityHidden(true)
                        SecureField("Access token", text: $token, prompt: Text(" "))
                            .labelsHidden()
                            .textFieldStyle(.roundedBorder)
                    }
                }
                if let credentialsError { WorkspaceNotice(message: credentialsError) }
                HStack {
                    Button("Save connection", action: saveConnection)
                        .buttonStyle(.borderedProminent)
                    if saved {
                        Label("Connection saved", systemImage: "checkmark")
                            .foregroundStyle(Color.textSecondary)
                    }
                }
            }
            loadStatus("Checking integration status", hasPreviousData: health != nil)
            WorkspaceSection(title: "Google Calendar") {
                LabeledContent("Status", value: health.map { $0.calendar.connected ? "Connected" : "Disconnected" } ?? "Status unavailable")
                if let synced = health?.calendar.syncedAt {
                    LabeledContent("Last synced", value: WorkDate.instant(synced))
                }
                if let calendarConnectionError { WorkspaceNotice(message: calendarConnectionError) }
                Button(health?.calendar.connected == true ? "Reconnect Google Calendar" : "Connect Google Calendar",
                       action: connectCalendar)
                    .disabled(connectingCalendar)
            }
            WorkspaceSection(title: "Telegram") {
                LabeledContent("Status", value: health.map(telegramStatus) ?? "Status unavailable")
                if let updated = health?.telegram?.updatedAt {
                    LabeledContent("Last heartbeat", value: WorkDate.instant(updated))
                }
                Button("Refresh status") { Task { await load() } }
                    .disabled(loading)
            }
            Button("Enable Max notifications") { Task { await MaxNotifications.requestPermission() } }
            if let health {
                DisclosureGroup("Diagnostics") {
                    VStack(spacing: AppSpacing.s) {
                        LabeledContent("Uncertain sends", value: health.uncertainSends.formatted())
                        LabeledContent("Model input tokens", value: health.modelUsage.inputTokens?.formatted() ?? "—")
                        LabeledContent("Model output tokens", value: health.modelUsage.outputTokens?.formatted() ?? "—")
                    }
                    .padding(.vertical, AppSpacing.s)
                    .monospacedDigit()
                }
                .padding(.horizontal, AppSpacing.l)
            }
        }
        .font(AppFont.sidebar)
    }

    private func telegramStatus(_ health: TrialHealth) -> String {
        (health.telegram?.state ?? "Unconfigured").replacingOccurrences(of: "_", with: " ").capitalized
    }

    private var desktopCalendar: some View {
        Group {
            WorkspaceTitle(title: "Calendar", detail: "Google Calendar events and work blocks from Max.")
            HStack(spacing: AppSpacing.m) {
                Text(weekTitle)
                    .font(AppFont.workspaceSection)
                    .accessibilityAddTraits(.isHeader)
                Spacer()
                Button("This week") { selectWeek(currentWeek) }
                    .disabled(week == currentWeek)
                Button("Trends", systemImage: "chart.bar") { showsCalendarTrends = true }
                Button("Previous week", systemImage: "chevron.left") { moveWeek(-7) }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.icon)
                    .help("Previous week")
                Button("Next week", systemImage: "chevron.right") { moveWeek(7) }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.icon)
                    .help("Next week")
            }
            loadStatus("Loading this week")
            if loaded && events.isEmpty {
                WorkspaceSection(title: "Nothing scheduled this week") {
                    Text("Google Calendar events and confirmed work blocks will appear here.")
                        .foregroundStyle(Color.textSecondary)
                }
            }
            ForEach(agendaDays, id: \.date) { day in
                WorkspaceSection(title: day.date.formatted(.dateTime.weekday(.wide).month(.abbreviated).day())) {
                    ForEach(day.events, id: \.listID) { event in
                        if event.listID != day.events.first?.listID { Divider() }
                        agendaRow(event)
                    }
                }
            }
            if !undatedEvents.isEmpty {
                WorkspaceSection(title: "Date unavailable") {
                    ForEach(undatedEvents, id: \.listID) { event in agendaRow(event) }
                }
            }
        }
    }

    private var weekTitle: String {
        guard let last = Calendar.current.date(byAdding: .day, value: 6, to: week), last > week else {
            return week.formatted(.dateTime.month(.abbreviated).day().year())
        }
        return (week..<last).formatted(.interval.month(.abbreviated).day().year())
    }

    private var agendaDays: [(date: Date, events: [TrialEvent])] {
        let calendar = Calendar.current
        let dated = events.compactMap { event in
            eventBounds(event).map { (event: event, start: $0.start, end: $0.end) }
        }
        let ordered = dated.sorted {
            if ($0.event.allDay == true) != ($1.event.allDay == true) { return $0.event.allDay == true }
            return ($0.start, $0.event.listID) < ($1.start, $1.event.listID)
        }
        return (0..<7).compactMap { offset in
            guard let day = calendar.date(byAdding: .day, value: offset, to: week),
                  let next = calendar.date(byAdding: .day, value: 1, to: day) else { return nil }
            let items = ordered.filter { $0.start < next && $0.end > day }.map(\.event)
            return items.isEmpty ? nil : (day, items)
        }
    }

    private var undatedEvents: [TrialEvent] {
        events.filter { eventBounds($0) == nil }
    }

    private func eventBounds(_ event: TrialEvent) -> (start: Date, end: Date)? {
        func localDay(_ value: String) -> Date? {
            let parts = value.split(separator: "-").compactMap { Int($0) }
            guard parts.count == 3 else { return nil }
            return Calendar.current.date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2]))
        }

        let start = event.allDay == true ? localDay(event.startsAt) : MaxDate.parse(event.startsAt)
        let end = event.allDay == true ? localDay(event.endsAt) : MaxDate.parse(event.endsAt)
        guard let start, let end, start < end else { return nil }
        return (start, end)
    }

    private func agendaRow(_ event: TrialEvent) -> some View {
        HStack(alignment: .top, spacing: AppSpacing.m) {
            Image(systemName: event.kind == "block" ? "checklist" : event.allDay == true ? "sun.max" : "calendar")
                .foregroundStyle(event.kind == "block" ? Color.purple : Color.textSecondary)
                .frame(width: AppSpacing.xl)
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: AppSpacing.xs) {
                Text(event.title).font(AppFont.sidebar)
                Text(agendaTime(event))
                    .font(AppFont.caption)
                    .foregroundStyle(Color.textSecondary)
                if let location = event.location, !location.isEmpty {
                    Text(location)
                        .font(AppFont.caption)
                        .foregroundStyle(Color.textSecondary)
                }
                if let attendanceError, attendanceError.eventID == event.id {
                    Text(attendanceError.message)
                        .font(AppFont.caption)
                        .foregroundStyle(Color.textSecondary)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            if let status = event.attendance { attendanceMenu(event, status: status) }
        }
    }

    private func agendaTime(_ event: TrialEvent) -> String {
        if event.allDay == true { return "All day" }
        let kind = event.kind == "block" ? "Work block" : "Event"
        guard let bounds = eventBounds(event) else { return kind }
        if Calendar.current.isDate(bounds.start, inSameDayAs: bounds.end) {
            let zone = TimeZone.current.identifier
            return "\(kind) · \(MaxDate.clock(event.startsAt, timezone: zone)) – \(MaxDate.clock(event.endsAt, timezone: zone))"
        }
        return "\(kind) · \(WorkDate.instant(event.startsAt)) – \(WorkDate.instant(event.endsAt))"
    }

    @ViewBuilder private func loadStatus(_ label: String, hasPreviousData: Bool = false) -> some View {
        if let error {
            WorkspaceNotice(message: error) { Task { await load() } }
            if hasPreviousData {
                Text("Showing the last loaded status")
                    .font(AppFont.caption)
                    .foregroundStyle(Color.textSecondary)
            }
        }
        if loading || (!loaded && error == nil) {
            ProgressView(loaded ? "Refreshing…" : label)
                .controlSize(.small)
                .font(AppFont.caption)
        }
    }
    #endif

    #if os(iOS)
    private var planRows: some View {
        Section("Plans") {
            if plans.isEmpty && !loading { Text("Plan with Max in chat to see a draft here.") }
            ForEach(plans) { plan in
                Button {
                    openReview(plan)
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
                Button("Trends", systemImage: "chart.bar") { showsCalendarTrends = true }
                if events.isEmpty && !loading { Text("No events or work blocks this week.") }
                ForEach(events, id: \.listID) { event in
                    VStack(alignment: .leading, spacing: 4) {
                        Label(event.title, systemImage: event.kind == "block" ? "checklist" : "calendar")
                            .foregroundStyle(event.kind == "block" ? Color.purple : Color.primary)
                        Text(event.kind == "block" ? "Work block · \(WorkDate.instant(event.startsAt)) – \(WorkDate.instant(event.endsAt))" :
                             event.allDay == true ? "\(WorkDate.day(event.startsAt)) · All day" :
                             "\(WorkDate.instant(event.startsAt)) – \(WorkDate.instant(event.endsAt))")
                            .font(.caption).foregroundStyle(.secondary)
                        if let location = event.location { Text(location).font(.caption) }
                        if let status = event.attendance {
                            attendanceMenu(event, status: status)
                            if let attendanceError, attendanceError.eventID == event.id {
                                Text(attendanceError.message).font(.caption)
                            }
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
                Button("Save connection", action: saveConnection)
                if let credentialsError { Text(credentialsError) }
                if saved { Text("Connection saved.").foregroundStyle(.secondary) }
            }
            Section("Integrations") {
                if let health {
                    LabeledContent("Calendar", value: health.calendar.connected ? "Connected" : "Disconnected")
                    if let synced = health.calendar.syncedAt {
                        LabeledContent("Last synced", value: WorkDate.instant(synced))
                    }
                    LabeledContent("Telegram", value: (health.telegram?.state ?? "Unconfigured").replacingOccurrences(of: "_", with: " ").capitalized)
                    if let updated = health.telegram?.updatedAt {
                        LabeledContent("Last heartbeat", value: WorkDate.instant(updated))
                    }
                    LabeledContent("Uncertain sends", value: health.uncertainSends.formatted())
                    LabeledContent("Model input tokens", value: health.modelUsage.inputTokens?.formatted() ?? "—")
                    LabeledContent("Model output tokens", value: health.modelUsage.outputTokens?.formatted() ?? "—")
                }
                Button("Refresh status") { Task { await load() } }
                Button("Enable Max notifications") { Task { await MaxNotifications.requestPermission() } }
                Button("Connect Google Calendar", action: connectCalendar)
                    .disabled(connectingCalendar)
                if let calendarConnectionError { Text(calendarConnectionError) }
            }
        }
    }

    #endif

    private func attendanceMenu(_ event: TrialEvent, status: String) -> some View {
        Menu(updatingAttendance == event.id ? "Saving…" : "Attendance · \(status.capitalized)") {
            Button("Mark attended") { updateAttendance(event, status: "attended") }
            Button("Mark missed") { updateAttendance(event, status: "missed") }
            Button("Mark unknown") { updateAttendance(event, status: "unknown") }
        }
        .font(.caption)
        .accessibilityLabel("Attendance for \(event.title)")
        .accessibilityValue(status.capitalized)
        .disabled(updatingAttendance != nil)
    }

    private func updateAttendance(_ event: TrialEvent, status: String) {
        guard updatingAttendance == nil else { return }
        updatingAttendance = event.id
        attendanceError = nil
        let selectedWeek = week
        Task {
            defer { updatingAttendance = nil }
            do {
                try await APIClient.Trial.attendance(event.id, observedAt: .now, source: "user", status: status)
                await load()
            } catch {
                if week == selectedWeek {
                    attendanceError = (event.id, "Couldn’t update attendance. Choose the outcome again to retry.")
                }
            }
        }
    }

    @ViewBuilder private func planEntries(_ entries: [TrialPlan.Entry], label: String) -> some View {
        if !entries.isEmpty {
            reviewSection(label) {
                ForEach(Array(entries.enumerated()), id: \.offset) { _, entry in
                    planEntry(entry, label: label == "Milestones" ? "Milestone" : "Task")
                }
            }
        }
    }

    private func planEntry(_ entry: TrialPlan.Entry, label: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            if let title = entry.title {
                Text(entry.area.map { "\($0) - \(title)" } ?? title)
            } else {
                Text(entry.id.map { "\(label) \($0)" } ?? label)
            }
            if let text = entry.description ?? entry.notes, !text.isEmpty { Text(text) }
            if let day = entry.targetDate { Text("Target · \(WorkDate.day(day))") }
            if let day = entry.dueDate { Text("Due · \(WorkDate.day(day))") }
            if let instant = entry.dueAt { Text("Due · \(WorkDate.instant(instant))") }
            if let day = entry.softDueDate { Text("Soft deadline · \(WorkDate.day(day))") }
            if let instant = entry.softDueAt { Text("Soft deadline · \(WorkDate.instant(instant))") }
            if let goal = entry.goalId { Text("Goal · \(goal)") }
            ForEach(entry.changes?.fields ?? [], id: \.self) { Text($0) }
        }
    }

    private func moveWeek(_ days: Int) {
        guard let start = Calendar.current.date(byAdding: .day, value: days, to: week) else { return }
        selectWeek(start)
    }

    private func selectWeek(_ start: Date) {
        guard start != week else { return }
        week = start
        requestID = UUID()
        events = []
        error = nil
        attendanceError = nil
        loaded = false
        loading = true
    }

    private func saveConnection() {
        saved = false
        credentialsError = nil
        do {
            try TrialConnection.save(server: server, token: token)
            server = TrialConnection.baseURL
            token = ""
            saved = true
            health = nil
            calendarConnectionError = nil
            Task {
                await APIClient.reconnect()
                NotificationCenter.default.post(name: .maxConnectionChanged, object: nil)
                await load()
            }
        } catch APIError.invalidURL {
            credentialsError = "Enter an HTTPS server URL or a local HTTP address, without a path."
        } catch {
            credentialsError = "Couldn’t save the connection. Check Keychain access and try again."
        }
    }

    private func connectCalendar() {
        guard !connectingCalendar else { return }
        connectingCalendar = true
        calendarConnectionError = nil
        Task {
            defer { connectingCalendar = false }
            do {
                let link = try await APIClient.Trial.googleLink()
                openURL(link) { accepted in
                    if !accepted { calendarConnectionError = "Couldn’t open the Google sign-in page in your browser." }
                }
            } catch APIError.requestFailed(422, let response)
                where response?.contains("Google Calendar OAuth is not configured") == true {
                calendarConnectionError = "Google Calendar setup needs OAuth credentials and a callback URL on the Max server."
            } catch APIError.requestFailed(401, _), APIError.requestFailed(403, _) {
                calendarConnectionError = "The Max server rejected the request. Check your access token and try again."
            } catch {
                calendarConnectionError = "Couldn’t open Google Calendar setup. Check the Max server and try again."
            }
        }
    }

    private func load() async {
        let id = UUID()
        requestID = id
        loading = true
        error = nil
        defer { if requestID == id { loading = false } }
        do {
            switch page {
            case .calendar:
                let start = week
                let end = Calendar.current.date(byAdding: .day, value: 7, to: start) ?? start
                async let remoteEvents = APIClient.Trial.events(start: start, end: end)
                async let remotePlans = APIClient.Trial.plans()
                let (result, proposals) = try await (remoteEvents, remotePlans)
                guard requestID == id, start == week, !Task.isCancelled else { return }
                events = result
                plans = proposals
            case .connection:
                let result = try await APIClient.Trial.health()
                guard requestID == id, !Task.isCancelled else { return }
                health = result
            }
            loaded = true
        } catch {
            guard requestID == id, !Task.isCancelled else { return }
            switch page {
            case .calendar: self.error = "Couldn’t load this week. Check the Max server and retry."
            case .connection: self.error = "Couldn’t refresh integration status. Check the server URL and access token, then retry."
            }
        }
    }
}

private struct CalendarTrendsView: View {
    private struct Report: Decodable {
        struct Week: Decodable {
            let week: String
            let workMinutes: Int
            let googleMinutes: Int
            let attended: Int
            let missed: Int
            let unknown: Int
        }
        let weeks: [Week]
    }

    @State private var report: Report?
    @State private var issue: String?

    var body: some View {
        List {
            if let issue { Label(issue, systemImage: "exclamationmark.circle") }
            if let report {
                ForEach(report.weeks.reversed(), id: \.week) { week in
                    Section("Week of \(WorkDate.day(week.week))") {
                        LabeledContent("Scheduled Max work blocks", value: duration(week.workMinutes))
                        LabeledContent("Scheduled Google events", value: duration(week.googleMinutes))
                        LabeledContent("Recorded attendance", value: "\(week.attended) attended · \(week.missed) missed")
                        if week.unknown > 0 {
                            LabeledContent("Recorded as unknown", value: week.unknown.formatted())
                        }
                    }
                }
            } else if issue == nil {
                ProgressView("Loading calendar trends")
            }
        }
        .task {
            do { report = try await APIClient.request(.get, "/calendar/trends") }
            catch { issue = error.localizedDescription }
        }
    }

    private func duration(_ minutes: Int) -> String {
        Duration.seconds(minutes * 60).formatted(.units(allowed: [.hours, .minutes], width: .abbreviated))
    }
}
