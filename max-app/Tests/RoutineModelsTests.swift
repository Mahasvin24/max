import Foundation
import Testing
@testable import MaxChatState

@MainActor
struct RoutineModelsTests {
    @Test func checkinLinksToPersistedChatWithoutCompletionTargets() throws {
        let data = Data(#"{"id":"check-in","group_id":0,"title":"Max","message":"How is it going?","occurrence_ids":[],"kind":"checkin","conversation_id":9,"message_id":32}"#.utf8)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let notice = try decoder.decode(RoutineNotice.self, from: data)
        #expect(notice.conversationId == 9)
        #expect(notice.messageId == 32)
        #expect(notice.occurrenceIds.isEmpty)
    }

    @Test func windDownCueDoesNotCarryCompletionTargets() throws {
        let data = Data(#"{"id":"night-cue","group_id":2,"title":"Night · Wind down","message":"Start nightly care; aim for bed before 11:00 PM.","occurrence_ids":[],"kind":"wind_down","session_day":"2030-01-07"}"#.utf8)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let notice = try decoder.decode(RoutineNotice.self, from: data)
        #expect(notice.kind == "wind_down")
        #expect(notice.sessionDay == "2030-01-07")
        #expect(notice.occurrenceIds.isEmpty)
    }

    @Test func windDownSnoozeTargetsSessionWithoutCompletingHabits() throws {
        let action = RoutineAction(occurrenceIds: [], action: "snooze", until: "2030-01-07T22:50:00Z", nightDay: "2030-01-07")
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        let object = try #require(JSONSerialization.jsonObject(with: encoder.encode(action)) as? [String: Any])
        #expect(object["night_day"] as? String == "2030-01-07")
        #expect(object["occurrence_ids"] as? [Int] == [])
        #expect(object["action"] as? String == "snooze")
    }

    @Test func notificationPayloadPreservesActionTargets() throws {
        let data = Data(#"{"id":"notice-1","group_id":4,"title":"Morning","message":"Brush and shower?","occurrence_ids":[12,13]}"#.utf8)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let notice = try decoder.decode(RoutineNotice.self, from: data)
        #expect(notice.groupId == 4)
        #expect(notice.occurrenceIds == [12, 13])
        #expect(notice.message == "Brush and shower?")
    }

    @Test func snoozeRoundTripsWithBackendKeysAndTimezone() throws {
        let until = RoutineDate.stamp(Date(timeIntervalSince1970: 1900000000))
        let action = RoutineAction(occurrenceIds: [12], action: "snooze", until: until)
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        let object = try #require(JSONSerialization.jsonObject(with: encoder.encode(action)) as? [String: Any])
        #expect(object["occurrence_ids"] as? [Int] == [12])
        #expect(object["action"] as? String == "snooze")
        #expect(RoutineDate.parse(try #require(object["until"] as? String)) == Date(timeIntervalSince1970: 1900000000))
    }

    @Test func expiredOfflineSnoozesDoNotBlockCompletionSync() {
        let now = Date(timeIntervalSince1970: 1900000000)
        let expired = RoutineAction(occurrenceIds: [12], action: "snooze", until: RoutineDate.stamp(now.addingTimeInterval(-60)))
        let future = RoutineAction(occurrenceIds: [12], action: "snooze", until: RoutineDate.stamp(now.addingTimeInterval(60)))
        let done = RoutineAction(occurrenceIds: [12], action: "done", until: nil)
        #expect(expired.isExpiredSnooze(at: now))
        #expect(!future.isExpiredSnooze(at: now))
        #expect(!done.isExpiredSnooze(at: now))
    }

    @Test func switchingBackendDoesNotReplayLegacyLocalActions() throws {
        let suite = "RoutinePersistenceTests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let localAction = RoutineAction(occurrenceIds: [12], action: "done", until: nil)
        defaults.set(try JSONEncoder().encode([localAction]), forKey: "routineQueuedActions")
        let cloud = RoutinePersistence(defaults: defaults, backendURL: "https://riddlist.pythonanywhere.com")
        #expect(cloud.loadQueue().isEmpty)
        #expect(defaults.data(forKey: "routineQueuedActions") != nil)
        let local = RoutinePersistence(defaults: defaults, backendURL: "http://127.0.0.1:8000")
        #expect(local.loadQueue().first?.occurrenceIds == [12])
        local.saveQueue([])
        #expect(local.loadQueue().isEmpty) // Do not reimport the original legacy queue.
    }

    @Test func queuesAndNotificationReceiptsStayWithTheirBackend() throws {
        let suite = "RoutinePersistenceTests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let local = RoutinePersistence(defaults: defaults, backendURL: "http://127.0.0.1:8000")
        let cloud = RoutinePersistence(defaults: defaults, backendURL: "https://riddlist.pythonanywhere.com")
        local.saveQueue([RoutineAction(occurrenceIds: [12], action: "done", until: nil)])
        local.saveDelivered(["notice-1"])
        #expect(cloud.loadQueue().isEmpty)
        #expect(cloud.loadDelivered().isEmpty)
        cloud.saveQueue([RoutineAction(occurrenceIds: [99], action: "skip", until: nil)])
        #expect(local.loadQueue().first?.occurrenceIds == [12])
        let reopened = RoutinePersistence(defaults: defaults, backendURL: "https://riddlist.pythonanywhere.com/")
        #expect(reopened.loadQueue().first?.occurrenceIds == [99])
    }

    @Test func backendFractionalAndNonfractionalDatesParse() {
        #expect(RoutineDate.parse("2030-01-07T09:10:00.123456+00:00") != nil)
        #expect(RoutineDate.parse("2030-01-07T09:10:00+00:00") != nil)
        #expect(RoutineDate.parse("bad date") == nil)
        #expect(RoutineDate.clock("2030-01-07T09:10:00+00:00", timezone: "America/Los_Angeles") == "1:10 AM")
        #expect(RoutineDate.wallClock("00:00") == "12:00 AM")
        #expect(RoutineDate.wallClock("12:00") == "12:00 PM")
        #expect(RoutineDate.wallClock("21:30") == "9:30 PM")
    }

    @Test func untimedOccurrenceHasNoFalseLateness() throws {
        let data = Data(#"{"id":1,"habit_id":2,"group_id":3,"day":"2030-01-07","name":"Read","group_name":"Night","medication":0,"starts_at":"2030-01-07T00:00:00+00:00","due_at":null,"cutoff_at":"2030-01-07T23:00:00+00:00","status":"pending"}"#.utf8)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        var occurrence = try decoder.decode(RoutineOccurrence.self, from: data)
        #expect(occurrence.detail == "No completion target set")
        occurrence.status = "completed"
        occurrence.completedAt = "2030-01-07T23:30:00+00:00"
        #expect(occurrence.detail == "Completed")
    }
}
