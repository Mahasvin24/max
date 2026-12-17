import Foundation

nonisolated enum MaxDate {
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
