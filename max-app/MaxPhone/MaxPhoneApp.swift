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
    @State private var model = ChatViewModel()
    @State private var draft = ""
    @State private var showingConversations = false

    var body: some View {
        NavigationStack {
            ScrollViewReader { scroll in
                ScrollView {
                    LazyVStack(spacing: 16) {
                        ForEach(model.messages) { message in
                            VStack(alignment: .leading, spacing: 8) {
                                if !message.content.isEmpty {
                                    Text(message.content)
                                        .textSelection(.enabled)
                                        .padding(12)
                                        .frame(maxWidth: .infinity, alignment: message.isFromUser ? .trailing : .leading)
                                        .background(message.isFromUser ? Color.secondary.opacity(0.08) : .clear,
                                                    in: RoundedRectangle(cornerRadius: 12))
                                }
                                if let form = message.form, ChatFormCard.supports(form.kind) {
                                    ChatFormCard(form: form, model: model)
                                }
                            }
                            .id(message.id)
                        }
                        if model.isAwaitingResponse { ProgressView() }
                        if let error = model.lastError { Text(error).foregroundStyle(.secondary) }
                        Color.clear.frame(height: 1).id("latest")
                    }
                    .padding()
                }
                .onChange(of: model.messages.last?.content) { _, _ in scroll.scrollTo("latest", anchor: .bottom) }
            }
            .safeAreaInset(edge: .bottom) {
                HStack {
                    TextField("Message Max", text: $draft, axis: .vertical)
                    Button("Send", systemImage: "arrow.up.circle.fill") {
                        let text = draft
                        draft = ""
                        Task { await model.sendMessage(text: text) }
                    }
                    .labelStyle(.iconOnly)
                    .disabled(model.isSending || model.isSubmittingForm || draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
                .padding()
                .background(.bar)
            }
            .navigationTitle(model.conversation.title.isEmpty ? "Max" : model.conversation.title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("Conversations", systemImage: "clock") {
                        showingConversations = true
                        Task { await model.fetchAllConversations() }
                    }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button("New chat", systemImage: "square.and.pencil") {
                        draft = ""
                        model.startNewChat()
                    }
                }
            }
            .sheet(isPresented: $showingConversations) {
                NavigationStack {
                    List(model.conversationList.conversations) { conversation in
                        Button(conversation.title) {
                            showingConversations = false
                            draft = ""
                            Task { await model.fetchConversation(id: conversation.id) }
                        }
                    }
                    .navigationTitle("Conversations")
                    .toolbar { Button("Close") { showingConversations = false } }
                }
            }
        }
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
                            Text(task.title)
                            Text([task.status.capitalized, WorkDate.deadline(task)].compactMap { $0 }.joined(separator: " · "))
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
