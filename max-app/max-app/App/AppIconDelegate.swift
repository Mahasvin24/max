import AppKit
import UserNotifications

/// Configures app-wide appearance, Dock icon, menu-bar placement, and native
/// notification presentation while Max is in the foreground.
@MainActor
final class AppIconDelegate: NSObject, NSApplicationDelegate, UNUserNotificationCenterDelegate {
    func applicationWillFinishLaunching(_ notification: Notification) {
        migrateMenuBarItemPositionIfNeeded()
        UNUserNotificationCenter.current().delegate = self
        NSApp.appearance = NSAppearance(named: .darkAqua)
        guard let image = NSImage(named: "DockIconDark") else { return }
        NSApp.applicationIconImage = image
    }

    nonisolated func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        didReceive response: UNNotificationResponse
    ) async {
        if response.actionIdentifier == UNNotificationDefaultActionIdentifier || response.actionIdentifier == "routine.night.open",
           let conversationID = response.notification.request.content.userInfo["conversation_id"] as? Int {
            await MainActor.run { RoutineStore.shared.requestedConversationID = conversationID }
        }
        if response.notification.request.content.categoryIdentifier == "routine.windDown" {
            if response.actionIdentifier == "routine.night.snooze",
               let day = response.notification.request.content.userInfo["night_day"] as? String {
                await RoutineStore.shared.snoozeNight(day)
            }
            return // A start cue never marks habits completed or assumes the user is asleep.
        }
        guard response.notification.request.content.categoryIdentifier == "routine",
              let ids = response.notification.request.content.userInfo["occurrence_ids"] as? [Int],
              !ids.isEmpty else { return }
        switch response.actionIdentifier {
        case "routine.done": await RoutineStore.shared.act(ids, "done")
        case "routine.snooze": await RoutineStore.shared.act(ids, "snooze")
        default: break // Dismissing a notification never completes a habit.
        }
    }

    private func migrateMenuBarItemPositionIfNeeded() {
        let defaults = UserDefaults.standard
        guard !defaults.bool(forKey: Constants.MenuBar.migrationDefaultsKey) else { return }

        // MenuBarExtra uses AppKit's first automatic autosave name, Item-0.
        // Give a newly registered Max item a visible initial position to the
        // right of Hidden Bar's divider. This runs once so later user dragging
        // or removal remains authoritative.
        defaults.set(
            Constants.MenuBar.initialPreferredPosition,
            forKey: Constants.MenuBar.preferredPositionDefaultsKey
        )
        defaults.set(true, forKey: Constants.MenuBar.visibilityDefaultsKey)
        defaults.set(true, forKey: Constants.MenuBar.migrationDefaultsKey)
    }

    nonisolated func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification
    ) async -> UNNotificationPresentationOptions {
        [.banner, .sound]
    }
}
