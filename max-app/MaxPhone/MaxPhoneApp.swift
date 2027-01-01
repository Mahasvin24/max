import SwiftUI
import UserNotifications
import UIKit

@main
struct MaxPhoneApp: App {
    @Environment(\.scenePhase) private var scenePhase
    @State private var attendance = PhoneAttendance()
    @State private var selection = "chat"
    @State private var connectionRevision = 0
    @UIApplicationDelegateAdaptor(PhoneNotificationDelegate.self) private var notificationDelegate
    @AppStorage("maxServerURL") private var server = TrialConnection.baseURL

    var body: some Scene {
        WindowGroup {
            TabView(selection: $selection) {
                Tab("Chat", systemImage: "bubble.left", value: "chat") { PhoneChat().id(server) }
                Tab("Tasks", systemImage: "checkmark.square", value: "tasks") { PhoneWork(showsGoals: false).id(connectionRevision) }
                Tab("Goals", systemImage: "target", value: "goals") { PhoneWork(showsGoals: true).id(connectionRevision) }
                Tab("Calendar", systemImage: "calendar", value: "calendar") {
                    NavigationStack {
                        CalendarScreen(page: .calendar).navigationTitle("Calendar")
                            .toolbar {
                                Button("Enable attendance", systemImage: "location") { attendance.requestPermission() }
                            }
                    }.id(connectionRevision)
                }
            }
            .onReceive(NotificationCenter.default.publisher(for: .maxOpenChat)) { _ in selection = "chat" }
            .onReceive(NotificationCenter.default.publisher(for: .maxConnectionChanged)) { _ in
                connectionRevision += 1
                Task { await sync() }
            }
            .task(id: server) { await sync() }
            .task(id: scenePhase) {
                if scenePhase == .active { await MaxNotifications.pollWhileRunning() }
            }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { Task { await sync() } }
            }
        }
    }

    private func sync() async {
        await attendance.sync()
        await MaxNotifications.deliver()
    }
}

private struct PhoneChat: View {
    @State private var model = ChatViewModel()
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
            .navigationTitle("Chat")
            .toolbar {
                NavigationLink { DataScreen(chatOnly: true).navigationTitle("Chat data") } label: {
                    Label("Chat data", systemImage: "archivebox").labelStyle(.iconOnly)
                }
                NavigationLink { SettingsScreen().navigationTitle("Settings") } label: {
                    Label("Settings", systemImage: "gearshape").labelStyle(.iconOnly)
                }
            }
            .navigationBarTitleDisplayMode(.inline)
        }
        .onChange(of: server) {
            draft = ""
            model.resetConnection()
            Task { await model.openTimeline() }
        }
        .onReceive(NotificationCenter.default.publisher(for: .maxConnectionChanged)) { _ in
            model.resetConnection()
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

private struct PhoneWork: View {
    let showsGoals: Bool
    @State private var goals: [WorkGoal] = []
    @State private var page: WorkPage<WorkTask>?
    @State private var query = WorkTaskQuery(status: "all")
    @State private var tasks: [WorkTask] = []
    @State private var error: String?
    @State private var editor: EditorRequest?
    @State private var showsTrends = false

    private struct EditorRequest: Identifiable {
        let id = UUID()
        let task: WorkTask?
    }


    var body: some View {
        NavigationStack {
            List {
                if let error { Text(error) }
                if showsGoals {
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
                }
                Section("Tasks") {
                    ForEach(tasks) { task in
                        VStack(alignment: .leading) {
                            Text(task.displayTitle)
                            Text([task.status.capitalized, WorkDate.deadline(task), task.recurrence?.label,
                                  task.availableOn.map { "Available \(WorkDate.day($0))" }]
                                .compactMap { $0 }.joined(separator: " · "))
                                .font(.caption).foregroundStyle(.secondary)
                        }
                        .contextMenu {
                            Button("Edit task") { editor = EditorRequest(task: task) }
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
            .navigationTitle(showsGoals ? "Goals" : "Tasks")
            .toolbar {
                Button("Trends", systemImage: "chart.bar") { showsTrends = true }
                Button("New task", systemImage: "plus") { editor = EditorRequest(task: nil) }
            }
            .sheet(isPresented: $showsTrends) {
                NavigationStack {
                    TrendsScreen().navigationTitle("Trends").toolbar {
                        Button("Done") { showsTrends = false }
                    }
                }
            }
            .sheet(item: $editor) { request in
                WorkTaskEditor(task: request.task, goals: goals, defaultGoal: nil) { _ in await load() }
            }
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


@MainActor
final class PhoneNotificationDelegate: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        return true
    }

    nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter,
                                           didReceive response: UNNotificationResponse) async {
        if response.actionIdentifier == UNNotificationDefaultActionIdentifier {
            await MainActor.run { NotificationCenter.default.post(name: .maxOpenChat, object: nil) }
        }
    }
}
