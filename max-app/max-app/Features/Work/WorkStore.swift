// Provenance: HAND-BUILT. Shared observable state; no offline write queue.
import Foundation
import Observation

@MainActor
@Observable
final class WorkStore {
    typealias GoalLoader = () async throws -> [WorkGoal]
    typealias TaskLoader = (WorkTaskQuery, Int) async throws -> WorkPage<WorkTask>
    typealias ActionSender = (Int, String) async throws -> WorkTask

    var fetchAll = false
    var scope: WorkScope = .all
    var taskFilter = "open"
    var goalFilter = "active"
    var search = ""
    private(set) var goals: [WorkGoal] = []
    private(set) var tasks: [WorkTask] = []
    private(set) var total = 0
    private(set) var isLoading = false
    private(set) var hasLoaded = false
    private(set) var savingTaskID: Int?
    private(set) var lastUpdated: Date?
    private(set) var refreshError: String?
    private(set) var actionError: String?
    private var loadedQuery: WorkTaskQuery?
    private var generation = UUID()
    private var desiredTaskCount = 50
    private var failedAction: (task: WorkTask, action: String)?
    @ObservationIgnored private let loadGoals: GoalLoader
    @ObservationIgnored private let loadTasks: TaskLoader
    @ObservationIgnored private let sendAction: ActionSender

    init(loadGoals: @escaping GoalLoader = APIClient.Work.allGoals,
         loadTasks: @escaping TaskLoader = APIClient.Work.tasks,
         sendAction: @escaping ActionSender = APIClient.Work.act) {
        self.loadGoals = loadGoals
        self.loadTasks = loadTasks
        self.sendAction = sendAction
    }

    var query: WorkTaskQuery { WorkTaskQuery(scope: scope, status: taskFilter, search: search) }
    var visibleTasks: [WorkTask] { loadedQuery == query ? tasks : [] }
    var currentQueryLoaded: Bool { loadedQuery == query }
    var visibleGoals: [WorkGoal] { goals.filter { goalFilter == "all" || $0.status == goalFilter } }
    var selectedGoal: WorkGoal? {
        if case .goal(let id) = scope { return goals.first { $0.id == id } }
        return nil
    }
    var error: String? { actionError ?? refreshError }
    var canLoadMore: Bool { currentQueryLoaded && tasks.count < total }

    private func taskPages(_ query: WorkTaskQuery, count: Int) async throws -> (items: [WorkTask], total: Int) {
        var items: [WorkTask] = []
        while true {
            try Task.checkCancellation()
            let page = try await loadTasks(query, items.count)
            items.append(contentsOf: page.items)
            if items.count >= count || items.count >= page.total || page.items.isEmpty {
                return (items, page.total)
            }
        }
    }

    func refresh() async {
        guard savingTaskID == nil else { return }
        let request = UUID()
        generation = request
        let selected = query
        let count = fetchAll ? Int.max : (loadedQuery == selected ? desiredTaskCount : 50)
        isLoading = true
        defer { if generation == request { isLoading = false } }
        do {
            async let incomingGoals = loadGoals()
            async let incomingTasks = taskPages(selected, count: count)
            let (newGoals, page) = try await (incomingGoals, incomingTasks)
            guard generation == request, query == selected, !Task.isCancelled else { return }
            goals = newGoals
            tasks = page.items
            total = page.total
            loadedQuery = selected
            desiredTaskCount = count
            hasLoaded = true
            lastUpdated = .now
            refreshError = nil
        } catch {
            guard generation == request, query == selected else { return }
            if !(error is CancellationError) && !Task.isCancelled { refreshError = "Couldn't refresh goals and tasks. \(error.localizedDescription)" }
        }
    }

    func loadMore() async {
        guard canLoadMore, !isLoading else { return }
        desiredTaskCount += 50
        await refresh()
    }

    func toggle(_ task: WorkTask) async {
        await perform(task, action: task.status == "open" ? "complete" : "reopen")
    }

    func perform(_ task: WorkTask, action: String) async {
        guard savingTaskID == nil else { return }
        // An older read must not overwrite the confirmed mutation or its refresh.
        generation = UUID()
        isLoading = false
        savingTaskID = task.id
        do {
            let updated = try await sendAction(task.id, action)
            let previous = tasks.first { $0.id == task.id }
            if loadedQuery == query, let index = tasks.firstIndex(where: { $0.id == task.id }) {
                if taskFilter == "all" || taskFilter == updated.status {
                    tasks[index] = updated
                } else {
                    tasks.remove(at: index)
                    total = max(0, total - 1)
                }
            }
            if let previous {
                for index in goals.indices {
                    let id = goals[index].id
                    goals[index].openTaskCount += (updated.goalId == id && updated.status == "open" ? 1 : 0) - (previous.goalId == id && previous.status == "open" ? 1 : 0)
                    goals[index].completedTaskCount += (updated.goalId == id && updated.status == "done" ? 1 : 0) - (previous.goalId == id && previous.status == "done" ? 1 : 0)
                }
            }
            actionError = nil
            failedAction = nil
            savingTaskID = nil
            await refresh()
        } catch {
            savingTaskID = nil
            failedAction = (task, action)
            actionError = "Couldn't update “\(task.displayTitle)”. \(error.localizedDescription)"
        }
    }

    func retry() async {
        if let failedAction { await perform(failedAction.task, action: failedAction.action) }
        else { await refresh() }
    }
}
