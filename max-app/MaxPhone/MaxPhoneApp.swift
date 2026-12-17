import SwiftUI
import UserNotifications

@main
struct MaxPhoneApp: App {
    @Environment(\.scenePhase) private var scenePhase
    @State private var attendance = PhoneAttendance()
    @AppStorage("maxServerURL") private var server = TrialConnection.baseURL

    var body: some Scene {
        WindowGroup {
            TabView {
                Tab("Chat", systemImage: "bubble.left") { PhoneChat().id(server) }
                Tab("Routines", systemImage: "checklist") { PhoneRoutines().id(server) }
                Tab("Goals", systemImage: "target") { PhoneWork().id(server) }
                Tab("Calendar", systemImage: "calendar") {
                    NavigationStack { TrialScreen(page: .calendar).navigationTitle("Calendar") }
                }
                Tab("More", systemImage: "ellipsis.circle") {
                    NavigationStack {
                        List {
                            NavigationLink("Plans") { TrialScreen(page: .plans).navigationTitle("Plans") }
                            NavigationLink {
                                SettingsScreen().navigationTitle("Settings")
                            } label: {
                                Label("Settings", systemImage: "gearshape")
                            }
                            Button("Enable attendance") { attendance.requestPermission() }
                            Button("Enable reminder notifications") {
                                Task {
                                    _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
                                    await sync()
                                }
                            }
                        }
                        .navigationTitle("Max")
                    }
                }
            }
            .task(id: server) { await sync() }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { Task { await sync() } }
            }
        }
    }

    private func sync() async {
        await attendance.sync()
        let center = UNUserNotificationCenter.current()
        let settings = await center.notificationSettings()
        guard settings.authorizationStatus == .authorized,
              let notices = try? await APIClient.Routines.notices() else { return }
        for notice in notices {
            let content = UNMutableNotificationContent()
            content.title = notice.title
            content.body = notice.message
            do {
                try await center.add(UNNotificationRequest(identifier: notice.id, content: content, trigger: nil))
                try await APIClient.Routines.ack(notice.id)
            } catch { continue }
        }
    }
}

private struct PhoneChat: View {
    @State private var model = ChatViewModel(loadPage: APIClient.Chat.page)
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("maxServerURL") private var server = TrialConnection.baseURL
    @State private var draft = ""
    @State private var followsLatest = true
    @State private var topMetrics = TimelineScrollMetrics()
    @State private var beforePrepend: TimelineScrollMetrics?
    @State private var position = ScrollPosition(edge: .bottom)

    var body: some View {
        NavigationStack {
            Group {
                if model.isLoadingConversation || (!model.timelineLoaded && model.connectionIssue == nil) {
                    ProgressView("Loading chat")
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else if let issue = model.connectionIssue {
                    ContentUnavailableView {
                        Label(issue.title, systemImage: "exclamationmark.circle")
                    } description: {
                        Text(issue.detail)
                    } actions: {
                        Button("Try again") { Task { await model.openTimeline() } }
                            .buttonStyle(.borderedProminent)
                        NavigationLink("Open settings") { SettingsScreen().navigationTitle("Settings") }
                    }
                } else if model.timelineLoaded && model.messages.isEmpty {
                    ContentUnavailableView("Start a conversation", systemImage: "bubble.left",
                                           description: Text("Ask Max a question or talk through what’s next."))
                } else {
                    transcript
                }
            }
            .safeAreaInset(edge: .bottom) {
                if model.timelineLoaded { composer }
            }
            .navigationTitle("Max")
            .navigationBarTitleDisplayMode(.inline)
        }
        .onChange(of: server) {
            draft = ""
            model.startNewChat()
            Task { await model.openTimeline() }
        }
        .task(id: scenePhase) {
            guard scenePhase == .active else { return }
            while !Task.isCancelled {
                await model.refreshTimeline()
                try? await Task.sleep(for: .seconds(15))
            }
        }
    }

    private var transcript: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                if model.hasOlderMessages {
                    Button {
                        beforePrepend = topMetrics
                        Task {
                            if !(await model.loadOlderMessages()) { beforePrepend = nil }
                        }
                    } label: {
                        Label("Load older messages", systemImage: "arrow.up").font(.footnote)
                    }
                    .disabled(model.isLoadingOlder || model.isSending)
                }
                ForEach(Array(model.messages.enumerated()), id: \.element.id) { index, message in
                    if let date = message.dayHeading(after: index > 0 ? model.messages[index - 1] : nil) {
                        HStack(spacing: 12) {
                            Text(date, format: .dateTime.weekday(.abbreviated).month(.abbreviated).day().year())
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                                .accessibilityAddTraits(.isHeader)
                            Rectangle().fill(.separator).frame(height: 1)
                        }
                    }
                    messageRow(message)
                }
                if model.isAwaitingResponse { ProgressView("Max is responding").font(.footnote) }
                if let error = model.lastError { Text(error).font(.footnote).foregroundStyle(.secondary) }
            }
            .frame(maxWidth: 640, alignment: .leading)
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .top)
        }
        .scrollPosition($position)
        .onScrollGeometryChange(for: Bool.self) { geometry in
            geometry.contentSize.height - geometry.visibleRect.maxY < 80
        } action: { _, nearBottom in followsLatest = nearBottom }
        .onScrollGeometryChange(for: TimelineScrollMetrics.self) { geometry in
            TimelineScrollMetrics(contentHeight: geometry.contentSize.height,
                                  offset: max(0, geometry.contentOffset.y + geometry.contentInsets.top))
        } action: { _, metrics in
            if let previous = beforePrepend, metrics.contentHeight > previous.contentHeight {
                position.scrollTo(y: previous.offset + metrics.contentHeight - previous.contentHeight)
                beforePrepend = nil
            }
            if metrics.offset < 150 { topMetrics = metrics }
        }
        .onChange(of: model.lastSubmittedMessageID) { _, id in
            if id != nil {
                followsLatest = true
                position.scrollTo(edge: .bottom)
            }
        }
        .onChange(of: model.messages.last?.id) { _, _ in
            if followsLatest { position.scrollTo(edge: .bottom) }
        }
        .onChange(of: model.messages.last?.content) { _, _ in
            if followsLatest { position.scrollTo(edge: .bottom) }
        }
    }

    private func messageRow(_ message: MessageResponse) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                Text(message.speaker).fontWeight(.semibold).foregroundStyle(.primary)
                if message.source == "telegram" { Text("Telegram") }
                if let timestamp = message.timestamp { Text(timestamp, format: .dateTime.hour().minute()) }
            }
            .font(.footnote)
            .foregroundStyle(.secondary)
            if !message.content.isEmpty { Text(message.content).textSelection(.enabled) }
            if let form = message.form, ChatFormCard.supports(form.kind) {
                ChatFormCard(form: form, model: model)
            }
        }
        .padding(.horizontal, message.isFromUser ? 12 : 0)
        .padding(.vertical, message.isFromUser ? 10 : 0)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.secondary.opacity(message.isFromUser ? 0.10 : 0), in: .rect(cornerRadius: 12))
    }

    private var composer: some View {
        HStack(alignment: .bottom, spacing: 12) {
            TextField("Message Max", text: $draft, axis: .vertical)
                .lineLimit(1...6)
                .frame(minHeight: 44, alignment: .leading)
            Button("Send message", systemImage: "arrow.up.circle.fill") {
                let text = draft
                draft = ""
                Task { await model.sendMessage(text: text) }
            }
            .labelStyle(.iconOnly)
            .font(.title2)
            .frame(minWidth: 44, minHeight: 44)
            .disabled(model.isSending || model.isSubmittingForm || draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        }
        .frame(maxWidth: 640)
        .padding(.horizontal, 16)
        .padding(.vertical, 4)
        .frame(maxWidth: .infinity)
        .background(.bar)
    }
}

private struct PhoneRoutines: View {
    @State private var snapshot: RoutineSnapshot?
    @State private var error: String?

    var body: some View {
        NavigationStack {
            List {
                if let error { Text(error) }
                if let snapshot {
                    ForEach(snapshot.groups) { group in
                        Section(group.name) {
                            ForEach(snapshot.occurrences.filter { $0.day == snapshot.today && $0.groupId == group.id }) { item in
                                VStack(alignment: .leading) {
                                    Text(item.name)
                                    Text(item.detail).font(.caption).foregroundStyle(.secondary)
                                }
                                .swipeActions {
                                    if item.status != "completed" {
                                        Button("Done") { act(item, "done") }.tint(.green)
                                        Button("Skip") { act(item, "skip") }.tint(.gray)
                                        Button("Snooze") { act(item, "snooze") }.tint(.blue)
                                    }
                                }
                            }
                        }
                    }
                    Section("Recent history") {
                        ForEach(snapshot.occurrences.filter { $0.day != snapshot.today }) { item in
                            VStack(alignment: .leading) {
                                Text(item.name)
                                Text("\(WorkDate.day(item.day)) · \(item.detail)").font(.caption).foregroundStyle(.secondary)
                            }
                        }
                    }
                }
            }
            .navigationTitle("Routines")
            .task { await load() }
            .refreshable { await load() }
        }
    }

    private func act(_ item: RoutineOccurrence, _ action: String) {
        Task {
            do {
                try await APIClient.Routines.act(.init(occurrenceIds: [item.id], action: action,
                    until: action == "snooze" ? RoutineDate.stamp(.now.addingTimeInterval(900)) : nil))
                await load()
            } catch { self.error = error.localizedDescription }
        }
    }

    private func load() async {
        do { snapshot = try await APIClient.Routines.snapshot(); error = nil }
        catch { self.error = error.localizedDescription }
    }
}

private struct PhoneWork: View {
    @State private var goals: [WorkGoal] = []
    @State private var page: WorkPage<WorkTask>?
    @State private var query = WorkTaskQuery(status: "all")
    @State private var tasks: [WorkTask] = []
    @State private var error: String?

    var body: some View {
        NavigationStack {
            List {
                if let error { Text(error) }
                Section("Goals") {
                    ForEach(goals) { goal in
                        Button {
                            query.scope = query.scope == .goal(goal.id) ? .all : .goal(goal.id)
                        } label: {
                            HStack {
                                Text(goal.title)
                                Spacer()
                                if query.scope == .goal(goal.id) { Image(systemName: "checkmark") }
                                Text(goal.status.capitalized).foregroundStyle(.secondary)
                            }
                        }
                    }
                }
                Section("Tasks") {
                    ForEach(tasks) { task in
                        VStack(alignment: .leading) {
                            Text(task.displayTitle)
                            Text([task.status.capitalized, WorkDate.deadline(task), WorkDate.softDeadline(task)]
                                .compactMap { $0 }.joined(separator: " · "))
                                .font(.caption).foregroundStyle(.secondary)
                        }
                        .swipeActions {
                            if task.status != "cancelled" {
                                Button(task.status == "done" ? "Reopen" : "Complete") { toggle(task) }.tint(.green)
                            }
                        }
                    }
                    if let page, tasks.count < page.total {
                        Button("Load more") { Task { await load(offset: tasks.count) } }
                    }
                }
            }
            .navigationTitle("Goals and tasks")
            .searchable(text: $query.search)
            .task(id: query) { await load() }
            .refreshable { await load() }
        }
    }

    private func toggle(_ task: WorkTask) {
        Task {
            do {
                _ = try await APIClient.Work.act(taskID: task.id, action: task.status == "done" ? "reopen" : "complete")
                await load()
            } catch { self.error = error.localizedDescription }
        }
    }

    private func load(offset: Int = 0) async {
        do {
            let selection = query
            let result = try await APIClient.Work.tasks(selection, offset: offset)
            guard !Task.isCancelled, selection == query else { return }
            page = result
            tasks = offset == 0 ? result.items : tasks + result.items
            if offset == 0 { goals = try await APIClient.Work.allGoals() }
            error = nil
        } catch {
            if !Task.isCancelled { self.error = error.localizedDescription }
        }
    }
}
