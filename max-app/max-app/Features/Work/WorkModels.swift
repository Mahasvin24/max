// Provenance: HAND-BUILT. Shared Foundation models for the work HTTP API.
import Foundation

nonisolated struct WorkPage<Item: Decodable & Sendable>: Decodable, Sendable {
    let items: [Item]
    let total: Int
    let limit: Int
    let offset: Int
}

nonisolated struct WorkGoal: Codable, Identifiable, Equatable, Sendable {
    let id: Int
    let title: String
    let description: String
    let targetDate: String?
    let status: String
    let createdAt: String
    let updatedAt: String
    var openTaskCount: Int
    var completedTaskCount: Int
}

nonisolated enum TaskRecurrence: String, Codable, CaseIterable, Identifiable, Sendable {
    case daily, weekly, monthly

    var id: Self { self }

    var label: String {
        switch self {
        case .daily: "Every day"
        case .weekly: "Every week"
        case .monthly: "Every month"
        }
    }
}

nonisolated struct WorkTask: Codable, Identifiable, Equatable, Sendable {
    let id: Int
    let title: String
    let notes: String
    let goalId: Int?
    let dueDate: String?
    let dueAt: String?
    let status: String
    let completedOn: String?
    let completedAt: String?
    let createdAt: String
    let updatedAt: String
    var areaId: Int? = nil
    var milestoneWeight: Int? = nil
    var milestoneOrder: Int? = nil
    var isMilestone: Bool? = nil
    var area: String? = nil
    var recurrence: TaskRecurrence? = nil
    var availableOn: String? = nil

    var displayTitle: String { area.map { "\($0) - \(title)" } ?? title }
    var belongsToMilestones: Bool { isMilestone ?? (milestoneWeight != nil) }
}

nonisolated struct WorkTaskInput: Encodable, Sendable {
    let area: String?
    let title: String
    let notes: String
    let goalId: Int?
    let dueDate: String?
    let dueAt: String?
    let recurrence: TaskRecurrence?

    private enum CodingKeys: String, CodingKey {
        case area, title, notes, goalId, dueDate, dueAt, recurrence
    }

    func encode(to encoder: Encoder) throws {
        var values = encoder.container(keyedBy: CodingKeys.self)
        try values.encode(area, forKey: .area)
        try values.encode(title, forKey: .title)
        try values.encode(notes, forKey: .notes)
        try values.encode(goalId, forKey: .goalId)
        try values.encode(dueDate, forKey: .dueDate)
        try values.encode(dueAt, forKey: .dueAt)
        try values.encode(recurrence, forKey: .recurrence)
    }
}

nonisolated enum WorkScope: Hashable, Sendable {
    case all, unassigned, goal(Int)
}

nonisolated struct WorkTaskQuery: Hashable, Sendable {
    var scope: WorkScope = .all
    var status = "open"
    var search = ""

    func parameters(offset: Int = 0) -> [URLQueryItem] {
        var values = [URLQueryItem(name: "status", value: status),
                      URLQueryItem(name: "query", value: search),
                      URLQueryItem(name: "limit", value: "50"),
                      URLQueryItem(name: "offset", value: String(offset))]
        switch scope {
        case .all: break
        case .unassigned: values.append(URLQueryItem(name: "goal_id", value: "none"))
        case .goal(let id): values.append(URLQueryItem(name: "goal_id", value: String(id)))
        }
        return values
    }
}

nonisolated struct WorkAction: Encodable, Sendable {
    let action: String
}

nonisolated enum WorkDate {
    /// Format a calendar date in UTC on both sides so it never moves to yesterday.
    static func day(_ value: String) -> String {
        let input = DateFormatter()
        input.locale = Locale(identifier: "en_US_POSIX")
        input.timeZone = TimeZone(secondsFromGMT: 0)
        input.dateFormat = "yyyy-MM-dd"
        input.isLenient = false
        guard let date = input.date(from: value) else { return value }
        let output = DateFormatter()
        output.locale = .autoupdatingCurrent
        output.timeZone = TimeZone(secondsFromGMT: 0)
        output.dateStyle = .medium
        return output.string(from: date)
    }

    static func instant(_ value: String) -> String {
        guard let date = parseInstant(value) else { return value }
        let output = DateFormatter()
        output.locale = Locale(identifier: "en_US_POSIX")
        output.dateFormat = "MMM d, yyyy, h:mm a"
        return output.string(from: date)
    }

    static func parseInstant(_ value: String) -> Date? {
        let parser = ISO8601DateFormatter()
        parser.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        let precise = parser.date(from: value)
        parser.formatOptions = [.withInternetDateTime]
        return precise ?? parser.date(from: value)
    }

    static func deadline(_ task: WorkTask) -> String? {
        if let value = task.dueDate { return "Due \(day(value))" }
        if let value = task.dueAt { return "Due \(instant(value))" }
        return nil
    }
}

extension APIClient {
    enum Work {
        private struct TaskBatch: Encodable {
            let tasks: [WorkTaskInput]
            let requestId: UUID
        }

        private struct CreatedTasks: Decodable {
            let items: [WorkTask]
        }

        static func goals(offset: Int = 0) async throws -> WorkPage<WorkGoal> {
            try await APIClient.request(.get, "/work/goals", query: [
                URLQueryItem(name: "status", value: "all"),
                URLQueryItem(name: "limit", value: "100"),
                URLQueryItem(name: "offset", value: String(offset))])
        }

        static func allGoals() async throws -> [WorkGoal] {
            var result: [WorkGoal] = []
            while true {
                try Task.checkCancellation()
                let page = try await goals(offset: result.count)
                result.append(contentsOf: page.items)
                if result.count >= page.total || page.items.isEmpty { return result }
            }
        }

        static func tasks(_ query: WorkTaskQuery, offset: Int = 0) async throws -> WorkPage<WorkTask> {
            try await APIClient.request(.get, "/work/tasks", query: query.parameters(offset: offset))
        }

        static func act(taskID: Int, action: String) async throws -> WorkTask {
            try await APIClient.request(.post, "/work/tasks/\(taskID)/actions", body: WorkAction(action: action))
        }

        static func save(_ inputs: [WorkTaskInput], taskID: Int?, requestID: UUID) async throws {
            if let taskID, let input = inputs.first {
                let _: WorkTask = try await APIClient.request(.patch, "/work/tasks/\(taskID)", body: input)
            } else {
                let batch = TaskBatch(tasks: inputs, requestId: requestID)
                let _: CreatedTasks = try await APIClient.request(.post, "/work/tasks/batch", body: batch)
            }
        }
    }
}

extension WorkTask {
    enum Group: String, CaseIterable {
        case overdue = "Overdue", today = "Today"
        case tomorrow = "Tomorrow", upcoming = "Upcoming", undated = "No deadline"
    }

    func schedule(now: Date, calendar: Calendar = .current) -> (group: Group, date: Date) {
        func cutoff(_ day: String?, _ instant: String?) -> Date? {
            if let instant { return WorkDate.parseInstant(instant) }
            guard let day else { return nil }
            let parts = day.split(separator: "-").compactMap { Int($0) }
            guard parts.count == 3 else { return nil }
            var gregorian = Calendar(identifier: .gregorian)
            gregorian.timeZone = calendar.timeZone
            guard let date = gregorian.date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2]))
            else { return nil }
            return gregorian.date(byAdding: .day, value: 1, to: date)?.addingTimeInterval(-0.001)
        }
        guard let date = cutoff(dueDate, dueAt) else {
            if let availability = cutoff(availableOn, nil), !calendar.isDate(availability, inSameDayAs: now),
               availability > now {
                return (.upcoming, availability)
            }
            return (.undated, .distantFuture)
        }
        if date < now { return (.overdue, date) }
        if calendar.isDate(date, inSameDayAs: now) { return (.today, date) }
        if let tomorrow = calendar.date(byAdding: .day, value: 1, to: now),
           calendar.isDate(date, inSameDayAs: tomorrow) { return (.tomorrow, date) }
        return (.upcoming, date)
    }
}

extension Array where Element == WorkTask {
    var progressPercent: Int? {
        let milestones = filter { $0.milestoneWeight != nil }
        guard milestones.reduce(0, { $0 + ($1.milestoneWeight ?? 0) }) == 100 else { return nil }
        return milestones.filter { $0.status == "done" }.reduce(0) { $0 + ($1.milestoneWeight ?? 0) }
    }
}
