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
