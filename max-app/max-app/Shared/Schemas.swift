//
//  Schemas.swift
//  max-app
//
//  Created by Mahasvin Shanmugapriya Manikandan on 7/13/26.
//

import Foundation

//
// Mirrors backend/schemas.py. Conformances are split on purpose:
// types we only ever receive are Decodable, types we only ever send are Encodable.
// The snake_case <-> camelCase mapping is handled by the key strategies in APIClient.
//

/// backend: `Message` — request body of `POST /messages`.
nonisolated struct Message: Encodable {
    var content: String
    var supportsForms: Bool? = nil
    var formDraft: ChatFormInput? = nil
}

nonisolated struct ChatFormFields: Codable, Equatable {
    var title: String?
    var start: String?
    var end: String?
    var location: String?
    var notes: String?
    var area: String?
    var goalId: Int?
    var dueDate: String?
    var dueAt: String?
    var softDueDate: String?
    var softDueAt: String?
    var description: String?
    var targetDate: String?

    func encode(to encoder: Encoder) throws {
        var values = encoder.container(keyedBy: CodingKeys.self)
        for key in CodingKeys.allCases {
            switch key {
            case .title: try values.encode(title, forKey: key)
            case .start: try values.encode(start, forKey: key)
            case .end: try values.encode(end, forKey: key)
            case .location: try values.encode(location, forKey: key)
            case .notes: try values.encode(notes, forKey: key)
            case .area: try values.encode(area, forKey: key)
            case .goalId: try values.encode(goalId, forKey: key)
            case .dueDate: try values.encode(dueDate, forKey: key)
            case .dueAt: try values.encode(dueAt, forKey: key)
            case .softDueDate: try values.encode(softDueDate, forKey: key)
            case .softDueAt: try values.encode(softDueAt, forKey: key)
            case .description: try values.encode(description, forKey: key)
            case .targetDate: try values.encode(targetDate, forKey: key)
            }
        }
    }

    private enum CodingKeys: String, CodingKey, CaseIterable {
        case title, start, end, location
        case notes, area, goalId, dueDate, dueAt, softDueDate, softDueAt, description, targetDate
    }
}

nonisolated struct ChatForm: Decodable, Equatable, Identifiable {
    struct Option: Decodable, Equatable, Identifiable {
        let id: Int
        let name: String
    }

    let id: Int
    let kind: String
    let revision: Int
    let state: String
    let timezone: String
    let fields: ChatFormFields
    let options: [Option]?
    var areas: [String]? = nil
}

nonisolated struct ChatFormInput: Encodable {
    let id: Int
    let revision: Int
    let fields: ChatFormFields
}

/// backend: `MessageResponse` — one row of the `messages` table.
nonisolated struct MessageResponse: Decodable, Identifiable {
    var conversationId: Int
    var id: Int
    var role: String
    var content: String
    var createdAt: String
    var form: ChatForm? = nil
    var source: String? = nil

    var timestamp: Date? {
        guard !createdAt.isEmpty else { return nil }
        return (try? Date.ISO8601FormatStyle(includingFractionalSeconds: true).parse(createdAt))
            ?? (try? Date.ISO8601FormatStyle().parse(createdAt))
    }

    var speaker: String { isFromUser ? "You" : "Max" }

    func dayHeading(after previous: MessageResponse?) -> Date? {
        guard let timestamp else { return nil }
        if let earlier = previous?.timestamp, Calendar.current.isDate(timestamp, inSameDayAs: earlier) {
            return nil
        }
        return timestamp
    }

    /// Views branch on this instead of comparing the raw `role` string in several places.
    var isFromUser: Bool { role == "user" }
}

/// backend: the `{"status": "ok"}` payloads (`GET /health`, `DELETE /conversations`).
nonisolated struct Status: Decodable {
    var status: String
}
