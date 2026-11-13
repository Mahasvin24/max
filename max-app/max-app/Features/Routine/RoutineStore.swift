import SwiftUI
import UserNotifications

/// One app-owned store polls the durable backend outbox, even with the Routine tab closed.
@MainActor
@Observable
final class RoutineStore {
    static let shared = RoutineStore()
    var snapshot: RoutineSnapshot?
    var error: String?
    var notificationWarning: String?
    var isSaving = false
    var requestedConversationID: Int?
    private var polling: Task<Void, Never>?
    private var posting = false
    private var refreshing = false
    private var delivered: Set<String>
    private var queued: [RoutineAction]
    private var persistence: RoutinePersistence

    private init() {
        let persistence = RoutinePersistence(defaults: .standard, backendURL: Constants.API.baseURL)
        self.persistence = persistence
        delivered = persistence.loadDelivered()
        queued = persistence.loadQueue()
    }

    func start() {
        guard polling == nil else { return }
        let category = UNNotificationCategory(identifier: "routine", actions: [
            UNNotificationAction(identifier: "routine.done", title: "Done", options: []),
            UNNotificationAction(identifier: "routine.snooze", title: "Snooze 20 min", options: [])
        ], intentIdentifiers: [])
        let windDown = UNNotificationCategory(identifier: "routine.windDown", actions: [
            UNNotificationAction(identifier: "routine.night.open", title: "Open Max", options: .foreground),
            UNNotificationAction(identifier: "routine.night.snooze", title: "Snooze 20 min", options: [])
        ], intentIdentifiers: [])
        // Keep unrelated categories when adding routines.
        Task {
            let center = UNUserNotificationCenter.current()
            var categories = await center.notificationCategories()
            categories.insert(category)
            categories.insert(windDown)
            center.setNotificationCategories(categories)
        }
        polling = Task { [weak self] in
            while !Task.isCancelled {
                guard let self else { return }
                await self.refresh()
                await self.postNotices()
                try? await Task.sleep(for: .seconds(15))
            }
        }
    }

    private func refreshConnection() {
        let server = Constants.API.baseURL
        guard persistence.backendURL != server else { return }
        persistence = RoutinePersistence(defaults: .standard, backendURL: server)
        delivered = persistence.loadDelivered()
        queued = persistence.loadQueue()
        snapshot = nil
        error = nil
    }

    func refresh() async {
        guard !refreshing else { return }
        refreshConnection()
        let server = persistence.backendURL
        refreshing = true
        defer { refreshing = false }
        do {
            // Persist user actions before acknowledging any newly pending reminders.
            while let action = queued.first {
                guard server == Constants.API.baseURL else { return }
                // An offline snooze that has already elapsed must not block later check-offs.
                if action.isExpiredSnooze(at: .now) {
                    queued.removeFirst()
                    persistQueue()
                    continue
                }
                try await APIClient.Routines.act(action)
                queued.removeFirst()
                persistQueue()
            }
            guard server == Constants.API.baseURL else { return }
            let updated = try await APIClient.Routines.snapshot()
            guard server == Constants.API.baseURL else { return }
            snapshot = updated
            error = nil
            await clearFinishedNotifications()
        } catch {
            self.error = error.localizedDescription
        }
    }

    func perform(_ operation: () async throws -> Void) async -> Bool {
        guard !isSaving else { return false }
        isSaving = true
        defer { isSaving = false }
        do {
            try await operation()
            await refresh()
            return true
        } catch {
            self.error = error.localizedDescription
            return false
        }
    }

    func act(_ ids: [Int], _ action: String, minutes: Int = 20) async {
        refreshConnection()
        let until = action == "snooze" ? RoutineDate.stamp(.now.addingTimeInterval(Double(minutes) * 60)) : nil
        queued.append(RoutineAction(occurrenceIds: ids, action: action, until: until))
        persistQueue()
        await refresh()
    }

    private func persistQueue() {
        persistence.saveQueue(queued)
    }

    func snoozeNight(_ day: String) async {
        refreshConnection()
        queued.append(RoutineAction(occurrenceIds: [], action: "snooze",
            until: RoutineDate.stamp(.now.addingTimeInterval(20 * 60)), nightDay: day))
        persistQueue()
        await refresh()
    }

    func requestNotifications() async {
        do {
            let allowed = try await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
            notificationWarning = allowed ? nil : "Enable Max notifications in System Settings to receive routine nudges."
        } catch { notificationWarning = error.localizedDescription }
    }

    private func postNotices() async {
        guard !posting, !refreshing, queued.isEmpty, error == nil else { return }
        let server = persistence.backendURL
        guard server == Constants.API.baseURL else { return }
        posting = true
        defer { posting = false }
        do {
            let center = UNUserNotificationCenter.current()
            let settings = await center.notificationSettings()
            let notices = try await APIClient.Routines.notices()
            guard server == Constants.API.baseURL else { return }
            guard settings.authorizationStatus == .authorized || settings.authorizationStatus == .provisional else {
                for notice in notices { try await APIClient.Routines.delivery(notice.id, state: "blocked") }
                notificationWarning = "Enable Max notifications in System Settings to receive routine nudges."
                return
            }
            notificationWarning = nil
            for notice in notices {
                guard server == Constants.API.baseURL else { return }
                if !delivered.contains(notice.id) {
                    let content = UNMutableNotificationContent()
                    content.title = notice.title
                    content.body = notice.message
                    content.sound = .default
                    let windDown = notice.kind == "wind_down"
                    content.categoryIdentifier = notice.kind == "checkin" ? "max.checkin" : (windDown ? "routine.windDown" : "routine")
                    if windDown, let day = notice.sessionDay {
                        content.userInfo = ["night_day": day]
                    } else {
                        content.userInfo = ["occurrence_ids": notice.occurrenceIds]
                    }
                    if let conversationID = notice.conversationId { content.userInfo["conversation_id"] = conversationID }
                    // One native notification per group; newer nudges replace older ones.
                    let identifier = windDown ? "routine.windDown.\(notice.groupId)" : "routine.\(notice.groupId)"
                    do {
                        try await center.add(UNNotificationRequest(identifier: identifier, content: content, trigger: nil))
                    } catch {
                        try? await APIClient.Routines.delivery(notice.id, state: "failed")
                        throw error
                    }
                    delivered.insert(notice.id)
                    persistence.saveDelivered(delivered)
                }
                guard server == Constants.API.baseURL else { return }
                try await APIClient.Routines.ack(notice.id)
            }
        } catch { self.error = error.localizedDescription }
    }

    private func clearFinishedNotifications() async {
        guard let snapshot else { return }
        let center = UNUserNotificationCenter.current()
        let notices = await center.deliveredNotifications()
        let paused = snapshot.memory.contains { $0.pauseOrdinary != 0 }
        let active = Set(snapshot.occurrences.filter {
            $0.status == "pending" && $0.dueAt != nil && !(paused && $0.medication == 0)
                && !(RoutineDate.parse($0.snoozedUntil ?? "").map { $0 > .now } ?? false)
        }.map(\.id))
        let ids = notices.compactMap { notice -> String? in
            if notice.request.content.categoryIdentifier == "routine.windDown" {
                let day = notice.request.content.userInfo["night_day"] as? String
                return snapshot.nightSession?.active == true && snapshot.nightSession?.day == day ? nil : notice.request.identifier
            }
            guard notice.request.content.categoryIdentifier == "routine" else { return nil }
            let targets = notice.request.content.userInfo["occurrence_ids"] as? [Int] ?? []
            return targets.contains(where: active.contains) ? nil : notice.request.identifier
        }
        center.removeDeliveredNotifications(withIdentifiers: ids)
        center.removePendingNotificationRequests(withIdentifiers: ids)
    }
}
