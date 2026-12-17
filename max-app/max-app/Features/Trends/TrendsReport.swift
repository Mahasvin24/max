import Foundation

nonisolated struct TrendsReport: Decodable {
    struct Habit: Decodable, Identifiable {
        let id: Int
        let name: String
        let baseline: Int?
        let archived: Int
    }

    struct Goal: Decodable, Identifiable {
        let id: Int
        let title: String
    }

    struct Day: Decodable, Identifiable {
        struct Occurrence: Decodable {
            let id: Int
            let name: String
            let completedAt: String?
            let cutoffAt: String
        }

        var id: String { day }
        let day: String
        let outcome: Outcome
        let record: Occurrence?
    }

    enum Outcome: String, CaseIterable, Decodable {
        case completed, skipped, unknown, archived, untracked
        case cutoffElapsed = "cutoff_elapsed"
        case legacySkip = "legacy_skip"

        var label: String {
            switch self {
            case .completed: "Completed"
            case .skipped: "Skipped"
            case .unknown: "No outcome recorded"
            case .archived: "Closed when archived"
            case .untracked: "No occurrence"
            case .cutoffElapsed: "Cutoff passed without a check-off"
            case .legacySkip: "Older skip, reason unknown"
            }
        }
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
            var id: String { area.map { "area:" + $0 } ?? "unassigned" }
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
    let habits: [Habit]
    let goals: [Goal]
    let habit: Habit?
    let routineDays: [Day]
    let completed: Int
    let recorded: Int
    let unknown: Int
    let untracked: Int
    let weeks: [Week]
    let currentTasks: [TaskState]
    let taskInsights: TaskInsights?
}

extension APIClient {
    enum Trends {
        static func report(days: Int, habitID: Int?, goalID: Int?) async throws -> TrendsReport {
            var query = [URLQueryItem(name: "days", value: String(days))]
            if let habitID { query.append(URLQueryItem(name: "habit_id", value: String(habitID))) }
            if let goalID { query.append(URLQueryItem(name: "goal_id", value: String(goalID))) }
            return try await APIClient.request(.get, "/trends", query: query)
        }
    }
}
