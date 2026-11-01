import Foundation

struct RoutineGroup: Codable, Identifiable {
    var id: Int
    var name: String
}

struct RoutineHabit: Codable, Identifiable {
    var id: Int
    var groupId: Int
    var name: String
    var weekdays: [Int]
    var medication: Bool
    var dueTime: String? = nil
}

struct RoutineOccurrence: Codable, Identifiable {
    var id: Int
    var habitId: Int
    var groupId: Int
    var day: String
    var name: String
    var groupName: String
    var medication: Int
    var startsAt: String
    var dueAt: String?
    var cutoffAt: String
    var status: String
    var completedAt: String?
    var snoozedUntil: String?

    var detail: String {
        if status == "completed" {
            guard let dueAt else { return "Completed" }
            return (completedAt ?? "") > dueAt ? "Completed late" : "Completed on time"
        }
        if status == "skipped" { return "Skipped" }
        if status == "missed" { return "Missed" }
        if let snoozedUntil, let date = RoutineDate.parse(snoozedUntil), date > .now {
            return "Snoozed until \(RoutineDate.clock(RoutineDate.stamp(date), timezone: TimeZone.current.identifier))"
        }
        guard let dueAt else { return "No completion target set" }
        if let due = RoutineDate.parse(dueAt), due < .now { return "Overdue" }
        return "Upcoming"
    }
}

struct RoutineMemory: Codable, Identifiable {
    var id: Int
    var fact: String
    var expiresAt: String?
    var pauseOrdinary: Int
    var kind: String? = nil
    var validFrom: String? = nil
    var updatedAt: String? = nil
}

struct RoutineSettings: Codable {
    var timezone: String
    var quietEnd: String
    var cutoff: String
}

struct RoutineNightPlan: Decodable {
    var groupId: Int
    var startTime: String
    var bedtimeTarget: String
    var enabled: Bool
}

struct RoutineNightSession: Decodable {
    var day: String
    var groupId: Int
    var startsAt: String
    var bedtimeAt: String
    var snoozedUntil: String?
    var active: Bool
}

struct RoutineSnapshot: Decodable {
    var groups: [RoutineGroup]
    var habits: [RoutineHabit]
    var occurrences: [RoutineOccurrence]
    var memory: [RoutineMemory]
    var settings: RoutineSettings
    var today: String
    var nightPlan: RoutineNightPlan?
    var nightSession: RoutineNightSession?
}

struct RoutineNotice: Codable, Identifiable {
    var id: String
    var groupId: Int
    var title: String
    var message: String
    var occurrenceIds: [Int]
    var kind: String? = nil
    var sessionDay: String? = nil
    var conversationId: Int? = nil
    var messageId: Int? = nil
}

struct RoutineAction: Codable {
    var occurrenceIds: [Int]
    var action: String
    var until: String?
    var nightDay: String? = nil

    func isExpiredSnooze(at now: Date) -> Bool {
        action == "snooze" && (until.flatMap(RoutineDate.parse).map { $0 <= now } ?? true)
    }
}

/// IDs belong to one backend database; never replay a local action on a hosted server.
struct RoutinePersistence {
    let defaults: UserDefaults
    let backendURL: String

    private var backend: String { backendURL.trimmingCharacters(in: CharacterSet(charactersIn: "/")) }
    private var queueKey: String { "routineQueuedActions:\(backend)" }
    private var noticesKey: String { "routineNoticeIDs:\(backend)" }

    func loadQueue() -> [RoutineAction] {
        var data = defaults.data(forKey: queueKey)
        // The original unscoped queue belonged to the local development backend.
        // Keep it there, including when the hosted database reuses the same IDs.
        let host = URL(string: backend)?.host
        if data == nil, host == "127.0.0.1" || host == "localhost" {
            data = defaults.data(forKey: "routineQueuedActions")
            if let data { defaults.set(data, forKey: queueKey) }
        }
        return data.flatMap { try? JSONDecoder().decode([RoutineAction].self, from: $0) } ?? []
    }

    func saveQueue(_ actions: [RoutineAction]) {
        defaults.set(try? JSONEncoder().encode(actions), forKey: queueKey)
    }

    func loadDelivered() -> Set<String> {
        Set(defaults.stringArray(forKey: noticesKey) ?? [])
    }

    func saveDelivered(_ identifiers: Set<String>) {
        defaults.set(Array(identifiers.sorted().suffix(1000)), forKey: noticesKey)
    }
}

struct RoutineID: Decodable { var id: Int }
struct RoutineStatus: Decodable { var status: String }

nonisolated enum RoutineDate {
    static func parse(_ value: String) -> Date? {
        let format = ISO8601DateFormatter()
        format.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return format.date(from: value) ?? ISO8601DateFormatter().date(from: value)
    }
    static func stamp(_ value: Date) -> String { ISO8601DateFormatter().string(from: value) }
    static func clock(_ value: String, timezone: String) -> String {
        guard let date = parse(value) else { return value }
        let format = DateFormatter()
        format.locale = Locale(identifier: "en_US_POSIX")
        format.timeZone = TimeZone(identifier: timezone)
        format.dateFormat = "h:mm a"
        return format.string(from: date)
    }
    static func wallClock(_ value: String) -> String {
        let format = DateFormatter()
        format.locale = Locale(identifier: "en_US_POSIX")
        format.timeZone = TimeZone(secondsFromGMT: 0)
        format.dateFormat = "HH:mm"
        guard let date = format.date(from: value) else { return value }
        format.dateFormat = "h:mm a"
        return format.string(from: date)
    }
}

extension APIClient {
    enum Routines {
        static func snapshot() async throws -> RoutineSnapshot { try await request(.get, "/routines") }
        static func notices() async throws -> [RoutineNotice] { try await request(.get, "/routines/notifications") }
        static func act(_ action: RoutineAction) async throws {
            let _: RoutineStatus = try await request(.post, "/routines/actions", body: action)
        }
        static func delivery(_ id: String, state: String) async throws {
            struct Input: Encodable { var state: String }
            let _: RoutineStatus = try await request(.post, "/routines/notifications/\(id)/delivery", body: Input(state: state))
        }
        static func ack(_ id: String) async throws {
            let _: RoutineStatus = try await request(.post, "/routines/notifications/\(id)/ack")
        }
        static func saveGroup(_ value: RoutineGroup, isNew: Bool) async throws {
            struct Input: Encodable { var name: String }
            let _: RoutineID = try await request(isNew ? .post : .put,
                isNew ? "/routines/groups" : "/routines/groups/\(value.id)", body: Input(name: value.name))
        }
        static func saveHabit(_ value: RoutineHabit, isNew: Bool) async throws {
            let _: RoutineID = try await request(isNew ? .post : .put,
                isNew ? "/routines/habits" : "/routines/habits/\(value.id)", body: value)
        }
        static func archive(_ path: String) async throws {
            let _: RoutineStatus = try await request(.delete, "/routines/\(path)")
        }
        static func saveSettings(_ value: RoutineSettings) async throws {
            let _: RoutineSettings = try await request(.put, "/routines/settings", body: value)
        }
        static func saveMemory(_ value: RoutineMemory) async throws {
            struct Input: Encodable { var fact: String; var expiresAt: String?; var pauseOrdinary: Bool }
            let _: RoutineID = try await request(.put, "/routines/memory/\(value.id)",
                body: Input(fact: value.fact, expiresAt: value.expiresAt, pauseOrdinary: value.pauseOrdinary != 0))
        }
    }
}
