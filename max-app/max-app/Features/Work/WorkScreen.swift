import SwiftUI

struct WorkScreen: View {
    @Bindable var store: WorkStore
    var onTalkToMax: () -> Void
    var automaticallyRefresh = true
    var showsGoals = true
    @Environment(\.scenePhase) private var scenePhase
    @State private var selected: Int?
    @State private var area = ""
    @State private var status = "open"
    @State private var search = ""

    @State private var editor: EditorRequest?

    private struct EditorRequest: Identifiable {
        let id = UUID()
        let task: WorkTask?
    }

    private var goal: WorkGoal? { store.goals.first { $0.id == selected } }

    var body: some View {
        WorkspaceCanvas {
            HStack {
                if let goal, showsGoals {
                    Button("Goals", systemImage: "chevron.left") { selected = nil }.buttonStyle(.link)
                    Spacer()
                    Text(goal.status.capitalized).foregroundStyle(.secondary)
                } else {
                    WorkspaceTitle(title: showsGoals ? "Goals" : "Tasks")
                    if showsGoals {
                        Picker("Status", selection: $store.goalFilter) {
                            ForEach(["active", "completed", "archived", "all"], id: \.self) { Text($0.capitalized) }
                        }.labelsHidden().fixedSize()
                    }
                }
                if store.isLoading && !store.hasLoaded { ProgressView().controlSize(.small) }
                if !showsGoals || goal != nil {
                    Button("New Task", systemImage: "plus") { editor = EditorRequest(task: nil) }
                }
                Button("Refresh", systemImage: "arrow.clockwise") { Task { await store.refresh() } }
                    .labelStyle(.iconOnly).buttonStyle(.borderless).disabled(store.isLoading)
            }
            if let error = store.error {
                WorkspaceNotice(message: error) { Task { await store.retry() } }
                if let at = store.lastUpdated { Text("Last updated \(at.formatted())").font(.caption) }
            }
            if showsGoals {
                if let goal { detail(goal) } else { overview }
            } else { tasks }
        }
        .sheet(item: $editor) { request in
            WorkTaskEditor(task: request.task, goals: store.goals, defaultGoal: showsGoals ? goal?.id : nil) { _ in
                await store.refresh()
            }
        }
        .task(id: scenePhase) {
            guard automaticallyRefresh, scenePhase == .active else { return }
            store.fetchAll = true
            store.taskFilter = "all"
            store.scope = .all
            while !Task.isCancelled {
                await store.refresh()
                try? await Task.sleep(for: .seconds(15))
            }
        }
    }

    private func milestoneBar(_ percent: Int) -> some View {
        GeometryReader { proxy in
            Capsule().fill(Color.surfaceSelected)
                .overlay(alignment: .leading) {
                    Capsule().fill(Color.workCompleted)
                        .frame(width: proxy.size.width * CGFloat(percent) / 100)
                }
        }
        .frame(height: 5)
        .accessibilityHidden(true)
    }

    private func milestones(_ goal: WorkGoal) -> [WorkTask] {
        store.visibleTasks.filter { $0.goalId == goal.id && $0.belongsToMilestones }
            .sorted { ($0.milestoneOrder ?? Int.max, $0.id) < ($1.milestoneOrder ?? Int.max, $1.id) }
    }

    @ViewBuilder private var overview: some View {
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 232), spacing: 16)], spacing: 16) {
            ForEach(store.visibleGoals) { goal in
                let steps = milestones(goal)
                Button { selected = goal.id } label: {
                    VStack(alignment: .leading, spacing: 12) {
                        HStack {
                            Image(systemName: "target").font(.title3).foregroundStyle(Color.textPrimary)
                                .frame(width: 34, height: 34).background(Color.surfaceSelected, in: .rect(cornerRadius: 10))
                            Spacer()
                            if let day = goal.targetDate { Text(WorkDate.day(day)).font(AppFont.caption) }
                        }
                        Text(goal.title).font(.system(size: 18, weight: .semibold)).lineLimit(2)
                        Spacer(minLength: 0)
                        if let percent = steps.progressPercent {
                            Text(steps.first { $0.status != "done" }.map { "Next · " + $0.title } ?? "All milestones reached")
                                .lineLimit(1).foregroundStyle(Color.textSecondary)
                            milestoneBar(percent)
                            HStack {
                                Text("\(steps.filter { $0.status == "done" }.count) of \(steps.count) milestones")
                                Spacer()
                                Text("\(percent)%").bold()
                            }.font(AppFont.caption)
                        } else {
                            Text("\(goal.openTaskCount) open tasks").foregroundStyle(.secondary)
                            Text("No weighted milestones").font(AppFont.caption)
                        }
                    }
                    .padding(20).frame(maxWidth: .infinity, minHeight: 205, alignment: .leading)
                    .background(Color.surfaceElevated, in: .rect(cornerRadius: 16))
                    .overlay(RoundedRectangle(cornerRadius: 16).strokeBorder(Color.borderSubtle))
                }.buttonStyle(.plain).help(goal.title)
            }
        }
        if store.visibleGoals.isEmpty && store.hasLoaded { empty("No goals in this view") }
    }

    @ViewBuilder private func detail(_ goal: WorkGoal) -> some View {
        let steps = milestones(goal)
        WorkspaceTitle(title: goal.title, detail: goal.description.isEmpty ? nil : goal.description)
        HStack {
            if let percent = steps.progressPercent { Text("\(percent)% complete").bold() }
            Spacer()
            if let date = goal.targetDate { Text("Target \(WorkDate.day(date))") }
        }
        if let percent = steps.progressPercent { milestoneBar(percent) }
        Text("Milestones").font(AppFont.workspaceSection)
        if steps.isEmpty { Button("Discuss milestones with Max", action: onTalkToMax).buttonStyle(.link) }
        ForEach(steps) { task in taskRow(task) }
        Text("Tasks").font(AppFont.workspaceSection).padding(.top, 10)
        let items = store.visibleTasks.filter { $0.goalId == goal.id && !$0.belongsToMilestones }
        if items.isEmpty { empty("No tasks yet") }
        ForEach(items) { task in taskRow(task) }
    }

    private func areaKey(_ task: WorkTask) -> String {
        if let id = task.areaId { return String(id) }
        return task.goalId.map { "goal:\($0)" } ?? "area:" + (task.area ?? "Inbox").lowercased()
    }

    private var tasks: some View {
        let areas = Dictionary(grouping: store.visibleTasks, by: areaKey)
        return VStack(alignment: .leading, spacing: 14) {
            HStack {
                Picker("Status", selection: $status) {
                    ForEach(["open", "done", "cancelled", "all"], id: \.self) {
                        Text($0 == "done" ? "Completed" : $0.capitalized)
                    }
                }.labelsHidden().pickerStyle(.segmented).fixedSize()
                Spacer()
                Picker("Area", selection: $area) {
                    Text("All areas").tag("")
                    ForEach(areas.keys.sorted { (areas[$0]?.first?.area ?? "") < (areas[$1]?.first?.area ?? "") }, id: \.self) { key in
                        if let task = areas[key]?.first {
                            Text((task.area ?? "Inbox") + (task.goalId == nil ? "" : " · Goal")).tag(key)
                        }
                    }
                }.labelsHidden().frame(maxWidth: 180)
            }
            TextField("Search tasks", text: $search).textFieldStyle(.roundedBorder)
            TimelineView(.periodic(from: .now, by: 60)) { context in
                VStack(alignment: .leading, spacing: 14) { grouped(now: context.date) }
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
        }
    }

    @ViewBuilder private func grouped(now: Date) -> some View {
        let rows = store.visibleTasks.filter {
            $0.milestoneWeight == nil && (area.isEmpty || areaKey($0) == area)
            && (status == "all" || $0.status == status)
            && (search.isEmpty || ($0.displayTitle + " " + $0.notes).localizedCaseInsensitiveContains(search))
        }
        let scheduled = rows.filter { $0.status == "open" }.map { ($0, $0.schedule(now: now)) }
            .sorted { $0.1.date < $1.1.date }
        ForEach(WorkTask.Group.allCases, id: \.self) { group in
            let members = scheduled.filter { $0.1.group == group }.map { $0.0 }
            if !members.isEmpty {
                Text(group.rawValue).font(AppFont.workspaceSection).padding(.top, 12)
                    .foregroundStyle(group == .overdue ? Color.red : Color.textPrimary)
                ForEach(members) { task in taskRow(task) }
            }
        }
        ForEach(["done", "cancelled"], id: \.self) { state in
            let members = rows.filter { $0.status == state }
            if !members.isEmpty {
                Text(state == "done" ? "Completed" : "Cancelled").font(AppFont.workspaceSection)
                ForEach(members) { task in taskRow(task) }
            }
        }
        if rows.isEmpty && store.hasLoaded { empty("No matching tasks") }
    }

    private func taskRow(_ task: WorkTask) -> some View {
        HStack(spacing: 12) {
            Button { Task { await store.toggle(task) } } label: {
                Image(systemName: task.status == "done" ? "checkmark.circle.fill" : task.status == "cancelled" ? "minus.circle" : "circle")
                    .font(.system(size: 18)).foregroundStyle(task.status == "done" ? Color.workCompleted : Color.textSecondary)
            }.buttonStyle(.plain).disabled(store.savingTaskID != nil || task.status == "cancelled")
                .accessibilityLabel((task.status == "open" ? "Complete " : "Reopen ") + task.title)
            VStack(alignment: .leading, spacing: 3) {
                Text(task.title).font(AppFont.sidebar).strikethrough(task.status == "done")
                if !task.notes.isEmpty { Text(task.notes).font(AppFont.caption).foregroundStyle(.secondary).textSelection(.enabled) }
            }
            Spacer()
            VStack(alignment: .trailing, spacing: 3) {
                if let weight = task.milestoneWeight { Text("\(weight)%").bold() }
                if !showsGoals { Text(task.area ?? "Inbox") }
                if let recurrence = task.recurrence { Text(recurrence.label) }
                if let date = task.availableOn { Text("Available \(WorkDate.day(date))") }
                if let due = WorkDate.deadline(task) { Text(due) }
            }.font(AppFont.caption).foregroundStyle(Color.textSecondary)
            Button("Edit Task", systemImage: "pencil") { editor = EditorRequest(task: task) }
                .labelStyle(.iconOnly).buttonStyle(.borderless)
        }.padding(.bottom, 10).overlay(alignment: .bottom) { Divider() }
    }

    private func empty(_ title: String) -> some View {
        ContentUnavailableView {
            Label(title, systemImage: showsGoals ? "target" : "checkmark.circle")
        } actions: { Button("Talk to Max", action: onTalkToMax) }
    }
}
