import Foundation
import UserNotifications

extension Notification.Name {
    static let maxOpenChat = Notification.Name("Max.OpenChat")
    static let maxConnectionChanged = Notification.Name("Max.ConnectionChanged")
}

enum MaxNotifications {
    private nonisolated struct Claim: Decodable {
        struct Item: Decodable {
            let id: String
            let text: String
        }
        let item: Item?
    }

    private nonisolated struct Acknowledgment: Decodable { let ok: Bool }

    static func requestPermission() async {
        _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
    }

    static func deliver() async {
        let center = UNUserNotificationCenter.current()
        let permission = await center.notificationSettings().authorizationStatus
        guard permission == .authorized || permission == .provisional else { return }
        while !Task.isCancelled {
            guard let claim: Claim = try? await APIClient.request(.post, "/notifications/claim"),
                  let item = claim.item else { return }
            let content = UNMutableNotificationContent()
            content.title = "Max"
            content.body = item.text
            content.sound = .default
            do {
                try await center.add(UNNotificationRequest(identifier: item.id, content: content, trigger: nil))
                let _: Acknowledgment = try await APIClient.request(.put, "/notifications/\(item.id)/ack")
            } catch {
                // An interrupted submission stays uncertain on the server.
                return
            }
        }
    }

    static func pollWhileRunning() async {
        await requestPermission()
        while !Task.isCancelled {
            await deliver()
            try? await Task.sleep(for: .seconds(15))
        }
    }
}
