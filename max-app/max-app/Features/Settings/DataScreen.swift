import SwiftUI

struct DataScreen: View {
    nonisolated private struct Overview: Decodable {
        struct Week: Decodable {
            let week: String
            let messages: Int
        }

        struct Memory: Decodable, Identifiable {
            let id: Int
            let kind: String
            let topic: String
            let fact: String
            let expiresAt: String?
        }

        let archiveCount: Int
        let archiveThrough: Int
        let recentCount: Int
        let chatActivity: [Week]
        let memories: [Memory]
        let tasks: Int
        let goals: Int
        let workBlocks: Int
        let plans: Int
        let workPreview: String
        let syncedEvents: Int
    }

    private struct Archive: Decodable {
        let items: [MessageResponse]
        let nextBefore: Int?
    }

    private struct WakeList: Decodable {
        struct Wake: Decodable, Identifiable {
            let id: Int
            let kind: String
            let dueAt: String
            let note: String
            let state: String
            let outcome: String?
        }
        let items: [Wake]
    }

    private struct ClearRequest: Encodable { let throughId: Int }
    private struct ClearWorkRequest: Encodable { let preview: String }
    private struct ClearResult: Decodable { let removed: Int }
    private struct StatusResult: Decodable { let status: String }

    var chatOnly = false
    var category: String? = nil
    @State private var overview: Overview?
    @State private var archived: [MessageResponse] = []
    @State private var nextBefore: Int?
    @State private var wakes: [WakeList.Wake] = []
    @State private var showsArchive = false
    @State private var confirmsClear = false
    @State private var clearThrough = 0
    @State private var workToClear: String?
    @State private var confirmsWorkClear = false
    @State private var issue: String?
    @State private var loadingArchive = false

    var body: some View {
        settingsContent
            .task { await load() }
            .refreshable { await load() }
            .confirmationDialog("Clear archived chat?", isPresented: $confirmsClear) {
                Button("Clear archive", role: .destructive) { Task { await clearArchive() } }
            } message: {
                Text("This removes archived messages and their compacted chat summaries. Recent chat and saved memories are kept.")
            }
            .confirmationDialog("Clear work data?", isPresented: $confirmsWorkClear) {
                Button("Clear work data", role: .destructive) { Task { await clearWorkData() } }
            } message: {
                Text("This permanently clears tasks, goals, plans, Max work blocks, and their activity and wakes. Chat, memories, and Google Calendar are kept.")
            }
    }

    private var settingsContent: some View {
        #if os(macOS)
        WorkspaceCanvas {
            if let issue {
                WorkspaceNotice(message: issue) { Task { await load() } }
            }
            dataSections
        }
        .font(AppFont.sidebar)
        .foregroundStyle(Color.textPrimary)
        #else
        List {
            if let issue {
                Section { Label(issue, systemImage: "exclamationmark.circle") }
            }
            dataSections
        }
        #endif
    }

    @ViewBuilder private var dataSections: some View {
        if let overview {
            if category == nil || category == "History" {
                dataGroup("Chat") {
                    LabeledContent("Recent messages", value: overview.recentCount.formatted())
                    LabeledContent("Archived messages", value: overview.archiveCount.formatted())
                    Button(showsArchive ? "Hide archive" : "Read archive") {
                        showsArchive.toggle()
                        if showsArchive { Task { await loadArchive() } }
                    }
                    .disabled(overview.archiveCount == 0)
                    Button("Clear archive", role: .destructive) {
                        clearThrough = overview.archiveThrough
                        confirmsClear = true
                    }.disabled(overview.archiveCount == 0)
                    if showsArchive {
                        ForEach(archived) { message in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(message.content).textSelection(.enabled)
                                Text(WorkDate.instant(message.createdAt)).font(.caption).foregroundStyle(.secondary)
                            }
                        }
                        if let nextBefore {
                            Button("Load older messages") { Task { await loadArchive(before: nextBefore) } }
                                .disabled(loadingArchive)
                        }
                    }
                }
                dataGroup("Weekly chat activity") {
                    #if os(macOS)
                    if overview.chatActivity.isEmpty { Text("No chat activity yet").foregroundStyle(Color.textSecondary) }
                    #endif
                    ForEach(overview.chatActivity, id: \.week) { row in
                        LabeledContent(WorkDate.day(row.week), value: row.messages.formatted())
                    }
                }
            }
            if category == nil || category == "Memory" {
                memorySection("Short-term memories", items: overview.memories.filter { $0.kind == "short_term" })
                memorySection("Long-term memories", items: overview.memories.filter { $0.kind == "long_term" })
            }
            if !chatOnly && (category == nil || category == "Data") {
                dataGroup("Work and calendar") {
                    LabeledContent("Tasks", value: overview.tasks.formatted())
                    LabeledContent("Goals", value: overview.goals.formatted())
                    LabeledContent("Max work blocks", value: overview.workBlocks.formatted())
                    LabeledContent("Plans", value: overview.plans.formatted())
                    LabeledContent("Synced Google events", value: overview.syncedEvents.formatted())
                    Button("Clear work data", role: .destructive) {
                        workToClear = overview.workPreview
                        confirmsWorkClear = true
                    }
                    .disabled(overview.tasks + overview.goals + overview.plans == 0)
                }
            }
        } else if issue == nil {
            ProgressView("Loading data")
        }
        if !chatOnly && (category == nil || category == "History") {
            dataGroup("Wake history") {
                if wakes.isEmpty { Text("No wakes recorded").foregroundStyle(.secondary) }
                ForEach(wakes) { wake in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(wake.note)
                        Text("\(WorkDate.instant(wake.dueAt)) · \(wake.state.capitalized)")
                            .font(.caption).foregroundStyle(.secondary)
                        if let outcome = wake.outcome { Text(outcome).font(.caption).foregroundStyle(.secondary) }
                        if wake.state == "pending", ["reminder", "check"].contains(wake.kind) {
                            Button("Cancel wake") { Task { await cancel(wake.id) } }
                        }
                    }
                }
            }
        }
    }

    private func dataGroup<Rows: View>(_ title: String, @ViewBuilder rows: () -> Rows) -> some View {
        #if os(macOS)
        let content = rows()
        return WorkspaceSection(title: title) {
            LazyVStack(alignment: .leading, spacing: AppSpacing.m) {
                Group(subviews: content) { items in
                    ForEach(items) { item in
                        if item.id != items.first?.id { Divider() }
                        item.frame(maxWidth: .infinity, alignment: .leading)
                    }
                }
            }
            .monospacedDigit()
        }
        #else
        Section(title, content: rows)
        #endif
    }

    private func memorySection(_ title: String, items: [Overview.Memory]) -> some View {
        dataGroup(title) {
            if items.isEmpty { Text("No saved memories").foregroundStyle(.secondary) }
            ForEach(items) { item in
                VStack(alignment: .leading, spacing: 4) {
                    Text(item.fact)
                    if let expires = item.expiresAt {
                        Text("Expires \(WorkDate.instant(expires))").font(.caption).foregroundStyle(.secondary)
                    }
                    Button("Forget memory", role: .destructive) { Task { await forget(item.id) } }
                }
            }
        }
    }

    private func load() async {
        do {
            async let info: Overview = APIClient.request(.get, "/data/overview")
            overview = try await info
            if !chatOnly {
                let history: WakeList = try await APIClient.request(.get, "/data/wakes")
                wakes = history.items
            }
            issue = nil
        } catch { issue = error.localizedDescription }
    }

    private func loadArchive(before: Int? = nil) async {
        guard !loadingArchive else { return }
        loadingArchive = true
        defer { loadingArchive = false }
        do {
            let query = before.map { [URLQueryItem(name: "before", value: String($0))] } ?? []
            let archive: Archive = try await APIClient.request(.get, "/data/archive", query: query)
            archived = before == nil ? archive.items : archived + archive.items
            nextBefore = archive.nextBefore
        } catch { issue = error.localizedDescription }
    }

    private func clearArchive() async {
        do {
            let _: ClearResult = try await APIClient.request(.post, "/data/archive/clear", body: ClearRequest(throughId: clearThrough))
            archived = []
            nextBefore = nil
            showsArchive = false
            await load()
        } catch { issue = error.localizedDescription }
    }

    private func forget(_ id: Int) async {
        do {
            let _: StatusResult = try await APIClient.request(.delete, "/data/memory/\(id)")
            await load()
        } catch { issue = error.localizedDescription }
    }

    private func clearWorkData() async {
        guard let preview = workToClear else { return }
        do {
            let _: StatusResult = try await APIClient.request(.post, "/data/work/clear", body: ClearWorkRequest(preview: preview))
            await load()
        } catch { issue = error.localizedDescription }
    }

    private func cancel(_ id: Int) async {
        do {
            let _: StatusResult = try await APIClient.request(.delete, "/data/wakes/\(id)")
            await load()
        } catch { issue = error.localizedDescription }
    }
}
