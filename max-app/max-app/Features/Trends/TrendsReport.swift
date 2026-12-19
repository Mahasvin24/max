import Foundation

nonisolated struct TrendsReport: Decodable {
    struct Dashboard: Decodable {
        struct Day: Decodable, Identifiable {
            var id: String { day }
            let day: String
            let created, completed: Int
            let hours: Double
            let future: String
            let deadlines: Int
        }
        struct Progress: Decodable, Identifiable {
            let id: Int
            let title: String
            let percent: Int?
        }
        let daily: [Day]
        let goals: [Progress]
        let previousCompleted, previousOnTime, previousMissed: Int
    }
    let dashboard: Dashboard?

    struct Goal: Decodable, Identifiable {
        let id: Int
        let title: String
    }

    struct Week: Decodable, Identifiable {
        struct Event: Decodable, Identifiable {
            let id: Int
            let title: String
            let area: String?
            let day: String
            let action: String
            let milestone: Int
            let origin: String

            var displayTitle: String { area.map { "\($0) - \(title)" } ?? title }
        }

        var id: String { week }
        let week: String
        let completions: Int
        let reopenings: Int
        let records: [Event]
    }

    struct TaskState: Decodable, Identifiable {
        let id: Int
        let title: String
        let area: String?
        let status: String
        let milestone: Int

        var displayTitle: String { area.map { "\($0) - \(title)" } ?? title }
    }

    struct TaskInsights: Decodable {
        struct Deadline: Decodable {
            let onTime: Int
            let missed: Int
            let unknown: Int

            var total: Int { onTime + missed + unknown }
        }

        struct Area: Decodable, Identifiable {
            var id: String { groupKey ?? area.map { "area:" + $0 } ?? "unassigned" }
            let groupKey: String?
            let area: String?
            let created: Int
            let open: Int
            let completions: Int
            let lastCompletion: String?
            let hardOverdue: Int
            let softOverdue: Int
        }

        struct Week: Decodable, Identifiable {
            var id: String { week }
            let week: String
            let hardDue: Deadline
            let softDue: Deadline
        }

        let areas: [Area]
        let weeks: [Week]
    }

    let start: String
    let end: String
    let timezone: String
    let goals: [Goal]
    let weeks: [Week]
    let currentTasks: [TaskState]
    let taskInsights: TaskInsights?
}

extension APIClient {
    enum Trends {
        static func report(days: Int, goalID: Int?) async throws -> TrendsReport {
            var query = [URLQueryItem(name: "days", value: String(days))]
            if let goalID { query.append(URLQueryItem(name: "goal_id", value: String(goalID))) }
            return try await APIClient.request(.get, "/trends", query: query)
        }
    }
}
