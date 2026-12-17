//
//  Errors.swift
//  max-app
//
//  Created by Mahasvin Shanmugapriya Manikandan on 7/13/26.
//

import Foundation

enum APIError: Error, LocalizedError {
    case connectionFailed
    case invalidURL
    case requestFailed(statusCode: Int, message: String?)
    case decodingFailed(underlyingError: Error)
    case encodingFailed(underlyingError: Error)
    case agentResponseFailed(String)

    var errorDescription: String? {
        switch self {
        case .connectionFailed:
            return "Request failed: could not connect to backend."
        case .agentResponseFailed(let message):
            return message
        case .invalidURL:
            return "Request failed: url is invalid."
        case .requestFailed(let statusCode, let message):
            if let message, !message.isEmpty {
                return "Request failed with status code \(statusCode): \(message)"
            }
            return "Request failed with status code \(statusCode)"
        case .encodingFailed(let error):
            return "Request failed: failed to encode result. \(error)"
        case .decodingFailed(let error):
            return "Request failed: failed to decode result. \(error)"
        }
    }
}

nonisolated struct ChatConnectionIssue: Equatable {
    let title: String
    let detail: String

    init(_ error: Error, server: String = TrialConnection.baseURL) {
        switch error {
        case APIError.requestFailed(statusCode: 401, _), APIError.requestFailed(statusCode: 403, _):
            title = "Max couldn’t open the chat"
            detail = "The server denied access. Check the server address and API token in Settings."
        case APIError.requestFailed(statusCode: 409, _):
            title = "Max has a new data store"
            detail = "Save your connection again in Settings to open the new workspace."
        case APIError.requestFailed(statusCode: 404, _), APIError.requestFailed(statusCode: 422, _),
             APIError.decodingFailed:
            title = "Chat history is unavailable"
            detail = "Check the server address in Settings and make sure the Max server is up to date."
        case APIError.connectionFailed where server == TrialConnection.localServer:
            title = "Local Max server is offline"
            detail = "Start the Max backend on port 8000, or connect to your server in Settings."
        default:
            title = "Max couldn’t load the chat"
            detail = "Try again, or check the server address in Settings."
        }
    }
}
