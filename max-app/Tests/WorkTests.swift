import Foundation
import Testing
@testable import MaxChatState

@MainActor
private func task(_ id: Int = 1, status: String = "open", goalID: Int? = 1) -> WorkTask {
    WorkTask(id: id, title: "Read chapter", notes: "", goalId: goalID, dueDate: "2030-01-10", dueAt: nil,
             status: status, completedOn: nil, completedAt: status == "done" ? "2030-01-09T18:00:00Z" : nil,
             createdAt: "2030-01-01T00:00:00Z", updatedAt: "2030-01-09T18:00:00Z")
}

@MainActor
private func goal(_ id: Int = 1, status: String = "active", open: Int = 1, done: Int = 0) -> WorkGoal {
    WorkGoal(id: id, title: "Finish project", description: "Prepare the final draft", targetDate: "2030-01-31", status: status,
             createdAt: "2030-01-01T00:00:00Z", updatedAt: "2030-01-09T18:00:00Z", openTaskCount: open, completedTaskCount: done)
}

nonisolated private enum Failure: Error { case offline }

@MainActor
struct WorkTests {
    @Test func decodesAPIFieldsAndPreservesDatePrecision() throws {
        let data = Data(#"{"items":[{"id":1,"title":"Read","notes":"","goal_id":null,"due_date":"2030-01-10","due_at":null,"status":"done","completed_on":"2030-01-09","completed_at":null,"created_at":"2030-01-01T00:00:00Z","updated_at":"2030-01-11T00:00:00Z"}],"total":1,"limit":50,"offset":0}"#.utf8)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let page = try decoder.decode(WorkPage<WorkTask>.self, from: data)
        #expect(page.items[0].goalId == nil)
        #expect(page.items[0].dueDate == "2030-01-10")
        #expect(page.items[0].dueAt == nil)
        #expect(page.items[0].completedOn == "2030-01-09")
        #expect(!WorkDate.day("2030-01-10").contains(":"))
        #expect(WorkDate.day("2030-01-10").contains("10"))
        #expect(WorkDate.instant("2030-01-10T17:30:00Z").contains("2030"))
        #expect(WorkDate.instant("2030-01-10T17:30:00.123+00:00").contains("2030"))
    }

    @Test func queryEncodesStandaloneScopeSearchAndPagination() {
        let query = WorkTaskQuery(scope: .unassigned, status: "all", search: "A & B")
        let values = Dictionary(uniqueKeysWithValues: query.parameters(offset: 50).map { ($0.name, $0.value ?? "") })
        #expect(values["goal_id"] == "none")
        #expect(values["offset"] == "50")
        #expect(values["query"] == "A & B")
        #expect(values["status"] == "all")
    }

    @Test func taskEditingCanClearGoalAndHardDeadlineWhileKeepingSoftDeadline() throws {
        let input = WorkTaskInput(area: "Math108a", title: "Finish homework", notes: "", goalId: nil,
                                  dueDate: nil, dueAt: nil, softDueDate: "2030-01-09", softDueAt: nil)
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        let values = try #require(JSONSerialization.jsonObject(with: encoder.encode(input)) as? [String: Any])
        #expect(values["area"] as? String == "Math108a")
        #expect(values["soft_due_date"] as? String == "2030-01-09")
        #expect(values["goal_id"] is NSNull)
        #expect(values["due_at"] is NSNull)
        #expect(values["due_date"] is NSNull)
    }

    @Test func failedRefreshRetainsLastSuccessfulData() async {
        var shouldFail = false
        let store = WorkStore(loadGoals: { [goal()] }, loadTasks: { _, _ in
            if shouldFail { throw Failure.offline }
            return WorkPage(items: [task()], total: 1, limit: 50, offset: 0)
        }, sendAction: { _, _ in throw Failure.offline })
        await store.refresh()
        let date = store.lastUpdated
        shouldFail = true
        await store.refresh()
        #expect(store.visibleTasks.count == 1)
        #expect(store.goals.count == 1)
        #expect(store.error != nil)
        #expect(store.lastUpdated == date)
        #expect(!store.isLoading)
    }

    @Test func staleReadCannotOverwriteNewerScope() async {
        var first: CheckedContinuation<WorkPage<WorkTask>, Error>?
        let store = WorkStore(loadGoals: { [goal()] }, loadTasks: { query, _ in
            if query.scope == .all {
                return try await withCheckedThrowingContinuation { first = $0 }
            }
            return WorkPage(items: [task(2, goalID: nil)], total: 1, limit: 50, offset: 0)
        }, sendAction: { _, _ in throw Failure.offline })
        let older = Task { await store.refresh() }
        while first == nil { await Task.yield() }
        store.scope = .unassigned
        await store.refresh()
        first?.resume(returning: WorkPage(items: [task()], total: 1, limit: 50, offset: 0))
        await older.value
        #expect(store.visibleTasks.map(\.id) == [2])
        #expect(store.scope == .unassigned)
        #expect(!store.isLoading)
    }

    @Test func changingScopeDoesNotMislabelPreviouslyLoadedTasks() async {
        let store = WorkStore(loadGoals: { [goal()] }, loadTasks: { _, _ in WorkPage(items: [task()], total: 1, limit: 50, offset: 0) })
        await store.refresh()
        store.scope = .unassigned
        #expect(store.visibleTasks.isEmpty)
        #expect(!store.currentQueryLoaded)
    }

    @Test func mutationFailureLeavesStateUnchangedAndRetryIsExplicit() async {
        var shouldFail = true
        var serverTask = task()
        var calls = 0
        let store = WorkStore(loadGoals: { [goal()] }, loadTasks: { _, _ in WorkPage(items: [serverTask], total: 1, limit: 50, offset: 0) }, sendAction: { id, action in
            calls += 1
            #expect(id == 1 && action == "complete")
            if shouldFail { throw Failure.offline }
            serverTask = task(status: "done")
            return serverTask
        })
        store.taskFilter = "all"
        await store.refresh()
        await store.toggle(store.visibleTasks[0])
        #expect(store.visibleTasks[0].status == "open")
        #expect(store.actionError != nil)
        await store.refresh()
        #expect(store.actionError != nil)
        #expect(calls == 1)
        shouldFail = false
        await store.retry()
        #expect(store.visibleTasks[0].status == "done")
        #expect(store.actionError == nil)
        #expect(calls == 2)
    }

    @Test func staleReadCannotUndoSuccessfulMutation() async {
        var held: CheckedContinuation<WorkPage<WorkTask>, Error>?
        var read = 0
        var serverTask = task()
        let store = WorkStore(loadGoals: { [goal()] }, loadTasks: { _, _ in
            read += 1
            if read == 2 { return try await withCheckedThrowingContinuation { held = $0 } }
            return WorkPage(items: [serverTask], total: 1, limit: 50, offset: 0)
        }, sendAction: { _, _ in serverTask = task(status: "done"); return serverTask })
        store.taskFilter = "all"
        await store.refresh()
        let stale = Task { await store.refresh() }
        while held == nil { await Task.yield() }
        await store.toggle(store.visibleTasks[0])
        held?.resume(returning: WorkPage(items: [task()], total: 1, limit: 50, offset: 0))
        await stale.value
        #expect(store.visibleTasks[0].status == "done")
        #expect(!store.isLoading)
    }

    @Test func paginationLoadsMoreAndPeriodicRefreshKeepsLoadedRange() async {
        var offsets: [Int] = []
        let store = WorkStore(loadGoals: { [goal(),goal(2,status:"archived")] }, loadTasks: { _, offset in
            offsets.append(offset)
            let count = offset == 0 ? 50 : 5
            return WorkPage(items: (0..<count).map { task(offset + $0 + 1) }, total: 55, limit: 50, offset: offset)
        })
        await store.refresh()
        #expect(store.tasks.count == 50 && store.canLoadMore)
        await store.loadMore()
        #expect(store.tasks.count == 55 && !store.canLoadMore)
        await store.refresh()
        #expect(store.tasks.count == 55)
        #expect(offsets == [0,0,50,0,50])
        #expect(store.visibleGoals.count == 1)
        store.goalFilter = "archived"
        #expect(store.visibleGoals.map(\.id) == [2])
    }

    @Test func pendingActionDoesNotChangeStateOrSendDuplicateWrites() async {
        var serverTask = task()
        var pending: CheckedContinuation<WorkTask, Error>?
        var writes = 0
        let store = WorkStore(loadGoals: { [goal()] }, loadTasks: { _, _ in WorkPage(items: [serverTask], total: 1, limit: 50, offset: 0) }, sendAction: { _, _ in
            writes += 1
            return try await withCheckedThrowingContinuation { pending = $0 }
        })
        store.taskFilter = "all"
        await store.refresh()
        let action = Task { await store.toggle(store.visibleTasks[0]) }
        while pending == nil { await Task.yield() }
        #expect(store.visibleTasks[0].status == "open")
        #expect(store.savingTaskID == 1)
        await store.toggle(store.visibleTasks[0])
        #expect(writes == 1)
        serverTask = task(status: "done")
        pending?.resume(returning: serverTask)
        await action.value
        #expect(store.visibleTasks[0].status == "done")
        #expect(store.savingTaskID == nil)
    }

    @Test func completedAndCancelledRowsCanBeReopened() async {
        var sent: [String] = []
        let store = WorkStore(loadGoals: { [] }, loadTasks: { _, _ in WorkPage(items: [], total: 0, limit: 50, offset: 0) }, sendAction: { _, action in
            sent.append(action)
            return task()
        })
        await store.toggle(task(status: "done"))
        await store.toggle(task(status: "cancelled"))
        #expect(sent == ["reopen","reopen"])
    }

    @Test func workspaceNavigationPreservesUnsentDraft() {
        let navigation = WorkspaceNavigation()
        navigation.draft = "An unfinished thought"
        navigation.show(.goals)
        navigation.show(.tasks)
        navigation.show(.calendar)
        navigation.show(.settings)
        navigation.show(.chat)
        #expect(navigation.destination == .chat)
        #expect(navigation.draft == "An unfinished thought")
    }
}

extension WorkTests {
    @Test func softFirstUntilHardDeadlinePasses() throws {
        var item = task()
        item.softDueDate = "2030-01-08"
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(secondsFromGMT: 0)!
        func group(_ day: String) throws -> WorkTask.Group {
            let now = try #require(WorkDate.parseInstant(day + "T12:00:00Z"))
            return item.schedule(now: now, calendar: cal).group
        }
        #expect(try group("2030-01-07") == .tomorrow)
        #expect(try group("2030-01-08") == .today)
        #expect(try group("2030-01-09") == .missed)
        #expect(try group("2030-01-11") == .overdue)
        item.softDueDate = nil
        #expect(try group("2030-01-10") == .today)
    }

    @Test func independentMilestonesIgnoreOrdinaryCompletions() {
        let rows = [10, 20, 35, 20, 15].enumerated().map { i, weight in
            var item = task(i, status: [0, 2].contains(i) ? "done" : "open")
            item.milestoneWeight = weight
            return item
        }
        #expect((rows + [task(9, status: "done")]).progressPercent == 45)
        #expect([task()].progressPercent == nil)
    }
}
