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
    var area: String? = nil
    var softDueDate: String? = nil
    var softDueAt: String? = nil

    var displayTitle: String { area.map { "\($0) - \(title)" } ?? title }
}

nonisolated struct WorkTaskInput: Encodable, Sendable {
    let area: String?
    let title: String
    let notes: String
    let goalId: Int?
    let dueDate: String?
    let dueAt: String?
    let softDueDate: String?
    let softDueAt: String?

    private enum CodingKeys: String, CodingKey {
        case area, title, notes, goalId, dueDate, dueAt, softDueDate, softDueAt
    }

    func encode(to encoder: Encoder) throws {
        var values = encoder.container(keyedBy: CodingKeys.self)
        try values.encode(area, forKey: .area)
        try values.encode(title, forKey: .title)
        try values.encode(notes, forKey: .notes)
        try values.encode(goalId, forKey: .goalId)
        try values.encode(dueDate, forKey: .dueDate)
        try values.encode(dueAt, forKey: .dueAt)
        try values.encode(softDueDate, forKey: .softDueDate)
        try values.encode(softDueAt, forKey: .softDueAt)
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

    static func softDeadline(_ task: WorkTask) -> String? {
        if let value = task.softDueDate { return "Target \(day(value))" }
        if let value = task.softDueAt { return "Target \(instant(value))" }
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
