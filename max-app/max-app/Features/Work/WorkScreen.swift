// Provenance: HAND-BUILT. Built from: SwiftUI rows, buttons, scroll views, Picker.
import SwiftUI

/// Answers: what have I committed to, and what work is still open?
/// Uses Max's existing neutral palette and type rather than introducing a second kit.
struct WorkScreen: View {
    @Bindable var store: WorkStore
    var onTalkToMax: () -> Void
    var automaticallyRefresh = true
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        VStack(alignment: .leading, spacing: AppSpacing.xl) {
            HStack(alignment: .top, spacing: AppSpacing.m) {
                WorkspaceTitle(title: "Goals", detail: "Review goals and follow through on tasks.")
                Button("Talk to Max", action: onTalkToMax)
            }
            HStack(alignment: .top, spacing: AppSpacing.l) {
                goalList
                    .padding(AppSpacing.m)
                    .frame(width: AppSpacing.goalListWidth)
                    .background(Color.surfaceSecondary, in: .rect(cornerRadius: AppRadius.row))
                taskList.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            }
        }
        .padding([.horizontal, .bottom], AppSpacing.xl)
        .foregroundStyle(Color.textPrimary)
        .background(Color.surface)
        .task(id: store.query) {
            guard automaticallyRefresh else { return }
            await store.refresh()
            while !Task.isCancelled {
                do { try await Task.sleep(for: .seconds(15)) } catch { return }
                guard !Task.isCancelled else { return }
                if scenePhase == .active { await store.refresh() }
            }
        }
        .onChange(of: scenePhase) { _, phase in
            if automaticallyRefresh && phase == .active { Task { await store.refresh() } }
        }
    }

    private var goalList: some View {
        VStack(alignment: .leading, spacing: AppSpacing.m) {
            Text("Goal scope")
                .font(AppFont.workspaceSection)
                .accessibilityAddTraits(.isHeader)
            Picker("Goal status", selection: $store.goalFilter) {
                Text("Active goals").tag("active")
                Text("Completed goals").tag("completed")
                Text("Archived goals").tag("archived")
                Text("All goals").tag("all")
            }
            .labelsHidden()
            .font(AppFont.caption)
            ScrollView {
                LazyVStack(alignment: .leading, spacing: AppSpacing.xs) {
                    scopeRow("All tasks", scope: .all, icon: "checklist")
                    scopeRow("Unassigned", scope: .unassigned, icon: "tray")
                    ForEach(store.visibleGoals) { goal in
                        Button { store.scope = .goal(goal.id) } label: {
                            VStack(alignment: .leading, spacing: AppSpacing.xs) {
                                Text(goal.title).font(AppFont.sidebar).lineLimit(2)
                                Text("\(goal.openTaskCount) open · \(goal.completedTaskCount) completed")
                                    .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                                    .monospacedDigit()
                                if goal.status != "active" {
                                    Text(goal.status.capitalized).font(AppFont.caption).foregroundStyle(Color.textSecondary)
                                }
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(.vertical, AppSpacing.xs)
                        }
                        .buttonStyle(RowButtonStyle(isSelected: store.scope == .goal(goal.id)))
                        .accessibilityAddTraits(store.scope == .goal(goal.id) ? .isSelected : [])
                    }
                    if store.hasLoaded && store.visibleGoals.isEmpty {
                        Text(store.goalFilter == "active" ? "No active goals yet. Work out your next goal with Max." : "No goals in this view.")
                            .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                            .padding(AppSpacing.m)
                    }
                }
            }
        }
    }

    private func scopeRow(_ title: String, scope: WorkScope, icon: String) -> some View {
        Button { store.scope = scope } label: {
            Label(title, systemImage: icon)
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        .font(AppFont.sidebar)
        .buttonStyle(RowButtonStyle(isSelected: store.scope == scope))
        .accessibilityAddTraits(store.scope == scope ? .isSelected : [])
    }

    private var taskList: some View {
        VStack(alignment: .leading, spacing: AppSpacing.l) {
            VStack(alignment: .leading, spacing: AppSpacing.s) {
                Text(store.selectedGoal?.title ?? (store.scope == .unassigned ? "Unassigned tasks" : "All tasks"))
                    .font(AppFont.workspaceSection)
                    .accessibilityAddTraits(.isHeader)
                    .textSelection(.enabled)
                if let goal = store.selectedGoal {
                    if !goal.description.isEmpty {
                        Text(goal.description).font(AppFont.sidebar).foregroundStyle(Color.textSecondary).lineLimit(4).help(goal.description).textSelection(.enabled)
                    }
                    ViewThatFits(in: .horizontal) {
                        HStack(spacing: AppSpacing.m) { goalMetadata(goal).fixedSize() }
                        VStack(alignment: .leading, spacing: AppSpacing.xs) { goalMetadata(goal) }
                    }
                    .font(AppFont.caption)
                    .foregroundStyle(Color.textSecondary)
                }
            }
            VStack(alignment: .leading, spacing: AppSpacing.s) {
                HStack(spacing: AppSpacing.s) {
                    TextField("Search tasks", text: $store.search)
                        .textFieldStyle(.roundedBorder)
                        .font(AppFont.sidebar)
                    Button("Refresh goals and tasks", systemImage: "arrow.clockwise") {
                        Task { await store.refresh() }
                    }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.icon)
                    .help("Refresh goals and tasks")
                    .disabled(store.isLoading || store.savingTaskID != nil)
                }
                Picker("Task status", selection: $store.taskFilter) {
                    Text("Open").tag("open")
                    Text("Completed").tag("done")
                    Text("Cancelled").tag("cancelled")
                    Text("All").tag("all")
                }
                .labelsHidden()
                .pickerStyle(.segmented)
            }
            if let error = store.error {
                WorkspaceNotice(message: error) {
                    Task { await store.retry() }
                }
                .disabled(store.isLoading || store.savingTaskID != nil)
                if let at = store.lastUpdated {
                    Text("Last refreshed \(at.formatted(date: .omitted, time: .shortened))")
                        .font(AppFont.caption)
                        .foregroundStyle(Color.textSecondary)
                }
            }
            if !store.currentQueryLoaded && store.isLoading {
                ProgressView("Loading tasks")
                    .font(AppFont.caption).padding(.vertical, AppSpacing.xl)
            } else if store.currentQueryLoaded && store.visibleTasks.isEmpty {
                WorkspaceSection(title: emptyTitle) {
                    Text(store.search.isEmpty ? "Plan your next task with Max in chat." : "Try another search or change the task filter.")
                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                    if !store.search.isEmpty { Button("Clear search") { store.search = "" } }
                }
            }
            ScrollView {
                LazyVStack(alignment: .leading, spacing: AppSpacing.s) {
                    ForEach(store.visibleTasks) { task in
                        WorkTaskRow(task: task, saving: store.savingTaskID == task.id,
                                    actionsDisabled: store.savingTaskID != nil,
                                    goalTitle: store.scope == .all ? store.goals.first { $0.id == task.goalId }?.title : nil) {
                            Task { await store.toggle(task) }
                        }
                    }
                    if store.canLoadMore {
                        Button("Load more tasks") { Task { await store.loadMore() } }
                            .disabled(store.isLoading).padding(.vertical, AppSpacing.m)
                    }
                }
            }
            if store.currentQueryLoaded {
                HStack {
                    Text("\(store.total) \(store.total == 1 ? "task" : "tasks") in this view")
                    Spacer()
                    if store.isLoading { Text("Refreshing…") }
                }.font(AppFont.caption).foregroundStyle(Color.textSecondary).monospacedDigit()
            }
        }
    }

    @ViewBuilder private func goalMetadata(_ goal: WorkGoal) -> some View {
        Text("\(goal.openTaskCount) open · \(goal.completedTaskCount) completed").monospacedDigit()
        if let target = goal.targetDate { Text("Target \(WorkDate.day(target))") }
        if goal.status != "active" { Text(goal.status.capitalized) }
    }

    private var emptyTitle: String {
        if !store.search.isEmpty { return "No matching tasks" }
        switch store.taskFilter {
        case "done": return "No completed tasks yet"
        case "cancelled": return "No cancelled tasks"
        case "all": return "No tasks here yet"
        default: return "No open tasks"
        }
    }
}

private struct WorkTaskRow: View {
    let task: WorkTask
    let saving: Bool
    let actionsDisabled: Bool
    let goalTitle: String?
    var onToggle: () -> Void
    @State private var hovering = false

    var body: some View {
        HStack(alignment: .top, spacing: AppSpacing.m) {
            Button(action: onToggle) {
                Image(systemName: task.status == "done" ? "checkmark.circle.fill" : task.status == "cancelled" ? "minus.circle" : "circle")
                    .font(AppFont.toolbarIcon)
                    .foregroundStyle(task.status == "done" ? Color.routineCompleted : Color.textSecondary)
                    .frame(width: AppSpacing.iconButtonSize, height: AppSpacing.iconButtonSize)
            }
            .buttonStyle(.icon)
            .disabled(actionsDisabled)
            .help(task.status == "open" ? "Mark completed" : "Reopen task")
            .accessibilityLabel("\(task.status == "open" ? "Complete" : "Reopen") \(task.title)")
            VStack(alignment: .leading, spacing: AppSpacing.xs) {
                Text(task.title).font(AppFont.sidebar).textSelection(.enabled)
                if let deadline = WorkDate.deadline(task) {
                    Label(deadline, systemImage: "calendar")
                        .font(AppFont.caption)
                        .foregroundStyle(Color.textPrimary)
                }
                if let goalTitle {
                    Text(goalTitle).font(AppFont.caption).foregroundStyle(Color.textSecondary).lineLimit(1)
                }
                if !task.notes.isEmpty {
                    Text(task.notes).font(AppFont.caption).foregroundStyle(Color.textSecondary).lineLimit(3).textSelection(.enabled)
                }
                if task.status == "done" {
                    Text(task.completedOn.map { "Completed \(WorkDate.day($0))" } ?? task.completedAt.map { "Completed \(WorkDate.instant($0))" } ?? "Completed")
                        .font(AppFont.caption).foregroundStyle(Color.textSecondary)
                } else if task.status == "cancelled" {
                    Text("Cancelled").font(AppFont.caption).foregroundStyle(Color.textSecondary)
                }
            }
            Spacer(minLength: 0)
            if saving { Text("Saving…").font(AppFont.caption).foregroundStyle(Color.textSecondary) }
        }
        .padding(AppSpacing.m)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(hovering ? Color.surfaceHover : Color.surfaceSecondary, in: .rect(cornerRadius: AppRadius.control))
        .onHover { hovering = $0 }
    }
}
