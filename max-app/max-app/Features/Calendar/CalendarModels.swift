import Foundation

nonisolated struct TrialItems<Item: Decodable>: Decodable {
    let items: [Item]
}

nonisolated struct TrialPlan: Decodable, Identifiable {
    struct Entry: Decodable {
        let weight: Int?
        let existingTaskId: Int?
        let id: Int?
        let title: String?
        let description: String?
        let notes: String?
        let targetDate: String?
        let dueDate: String?
        let dueAt: String?
        let area: String?
        let effectiveArea: String?
        let softDueDate: String?
        let softDueAt: String?
        let goalId: Int?
        let changes: Change?
    }
    struct Change: Decodable {
        let title: String?
        let description: String?
        let targetDate: String?
        let notes: String?
        let dueAt: String?
        let dueDate: String?
        let area: String?
        let softDueDate: String?
        let softDueAt: String?
        let goalId: Int?

        var fields: [String] = []

        enum CodingKeys: String, CodingKey, CaseIterable {
            case title, description, targetDate, notes, dueAt, dueDate, area, softDueDate, softDueAt, goalId
        }

        init(from decoder: Decoder) throws {
            let container = try decoder.container(keyedBy: CodingKeys.self)
            title = try container.decodeIfPresent(String.self, forKey: .title)
            description = try container.decodeIfPresent(String.self, forKey: .description)
            targetDate = try container.decodeIfPresent(String.self, forKey: .targetDate)
            notes = try container.decodeIfPresent(String.self, forKey: .notes)
            dueAt = try container.decodeIfPresent(String.self, forKey: .dueAt)
            dueDate = try container.decodeIfPresent(String.self, forKey: .dueDate)
            area = try container.decodeIfPresent(String.self, forKey: .area)
            softDueDate = try container.decodeIfPresent(String.self, forKey: .softDueDate)
            softDueAt = try container.decodeIfPresent(String.self, forKey: .softDueAt)
            goalId = try container.decodeIfPresent(Int.self, forKey: .goalId)
            let values: [(CodingKeys, String, String?)] = [
                (.title, "Title", title), (.description, "Description", description),
                (.targetDate, "Target", targetDate.map(WorkDate.day)), (.notes, "Notes", notes),
                (.area, "Area", area),
                (.dueAt, "Hard deadline", dueAt.map(WorkDate.instant)), (.dueDate, "Hard deadline", dueDate.map(WorkDate.day)),
                (.softDueAt, "Soft deadline", softDueAt.map(WorkDate.instant)),
                (.softDueDate, "Soft deadline", softDueDate.map(WorkDate.day)),
                (.goalId, "Goal", goalId.map(String.init))
            ]
            fields = values.compactMap { key, label, value in
                container.contains(key) ? "\(label) · \(value ?? "Clear")" : nil
            }
        }
    }
    struct Block: Decodable {
        let taskId: Int?
        let taskIndex: Int?
        let replacesBlockId: Int?
        let startsAt: String
        let endsAt: String
    }
    struct Draft: Decodable {
        let title: String
        let goal: Entry?
        let tasks: [Entry]?
        let taskChanges: [Entry]?
        let milestones: [Entry]?
        let blocks: [Block]?
    }

    let id: Int
    let version: Int
    let acceptedAt: String?
    let draft: Draft
}

nonisolated struct TrialEvent: Decodable, Identifiable {
    let id: String
    let kind: String
    let title: String
    let startsAt: String
    let endsAt: String
    let allDay: Bool?
    let location: String?
    let attendance: String?

    enum CodingKeys: String, CodingKey {
        case id, kind, title, startsAt, endsAt, allDay, location, attendance
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        if let numeric = try? container.decode(Int.self, forKey: .id) {
            id = String(numeric)
        } else {
            id = try container.decode(String.self, forKey: .id)
        }
        kind = try container.decode(String.self, forKey: .kind)
        title = try container.decode(String.self, forKey: .title)
        startsAt = try container.decode(String.self, forKey: .startsAt)
        endsAt = try container.decode(String.self, forKey: .endsAt)
        allDay = try container.decodeIfPresent(Bool.self, forKey: .allDay)
        location = try container.decodeIfPresent(String.self, forKey: .location)
        attendance = try container.decodeIfPresent(String.self, forKey: .attendance)
    }

    var listID: String { kind + ":" + id }
}

nonisolated struct TrialHealth: Decodable {
    struct CalendarState: Decodable {
        let connected: Bool
        let syncedAt: String?
    }
    struct TelegramState: Decodable {
        let state: String
        let updatedAt: String?
    }
    struct Usage: Decodable {
        let requests: Int
        let inputTokens: Int?
        let outputTokens: Int?
    }
    let calendar: CalendarState
    let telegram: TelegramState?
    let uncertainSends: Int
    let modelUsage: Usage
}

extension APIClient {
    enum Trial {
        struct Version: Encodable { let version: Int }
        struct GoogleLink: Decodable { let authorizationUrl: URL }
        struct Attendance: Codable {
            let observedAt: String
            let source: String
            let status: String
        }

        static func plans() async throws -> [TrialPlan] {
            let page: TrialItems<TrialPlan> = try await APIClient.request(.get, "/plans")
            return page.items
        }

        static func confirm(_ plan: TrialPlan) async throws -> TrialPlan {
            try await APIClient.request(.post, "/plans/\(plan.id)/confirm", body: Version(version: plan.version))
        }

        static func events(start: Date, end: Date) async throws -> [TrialEvent] {
            let result: TrialItems<TrialEvent> = try await APIClient.request(.get, "/calendar", query: [
                URLQueryItem(name: "start", value: MaxDate.stamp(start)),
                URLQueryItem(name: "end", value: MaxDate.stamp(end))
            ])
            return result.items
        }

        static func googleLink() async throws -> URL {
            let link: GoogleLink = try await APIClient.request(.post, "/calendar/connect")
            return link.authorizationUrl
        }

        static func health() async throws -> TrialHealth {
            try await APIClient.request(.get, "/trial/status")
        }

        static func attendance(_ event: String, observedAt: Date, source: String, status: String) async throws {
            let escaped = event.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? event
            let _: Attendance = try await APIClient.request(.put, "/calendar/events/\(escaped)/attendance",
                body: Attendance(observedAt: MaxDate.stamp(observedAt), source: source, status: status))
        }
    }
}
