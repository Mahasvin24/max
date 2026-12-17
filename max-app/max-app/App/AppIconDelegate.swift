import AppKit
import UserNotifications

/// Configures app-wide appearance, Dock icon, menu-bar placement, and native
/// notification presentation while Max is in the foreground.
@MainActor
final class AppIconDelegate: NSObject, NSApplicationDelegate, UNUserNotificationCenterDelegate {
    var openMainWindow: (() -> Void)?
    private var notifications: Task<Void, Never>?

    func applicationWillFinishLaunching(_ notification: Notification) {
        migrateMenuBarItemPositionIfNeeded()
        UNUserNotificationCenter.current().delegate = self
        NSApp.appearance = NSAppearance(named: .darkAqua)
        guard let image = NSImage(named: "DockIconDark") else { return }
        NSApp.applicationIconImage = image
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        notifications = Task { await MaxNotifications.pollWhileRunning() }
    }

    func applicationWillTerminate(_ notification: Notification) { notifications?.cancel() }

    nonisolated func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        didReceive response: UNNotificationResponse
    ) async {
        if response.actionIdentifier == UNNotificationDefaultActionIdentifier {
            await MainActor.run {
                if let window = NSApp.windows.first(where: { $0.isVisible && $0.canBecomeMain }) {
                    window.makeKeyAndOrderFront(nil)
                } else {
                    openMainWindow?()
                }
                NSApp.activate()
                NotificationCenter.default.post(name: .maxOpenChat, object: nil)
            }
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
