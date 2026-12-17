//
//  APIClient.swift
//  max-app
//
//  Created by Mahasvin Shanmugapriya Manikandan on 7/13/26.
//

import Foundation

/// Every call the backend exposes, in one place.
///
/// Endpoints are grouped into namespaces that mirror the backend's routers, so
/// there is a 1:1 map between a Python file and a Swift namespace:
///
///   `APIClient.System`  ->  backend/main.py
///   `APIClient.Chat`    ->  backend/routers/chat.py
///
/// Callers (view models) only ever use those namespaces. The transport below is
/// private so URLs and HTTP verbs cannot leak into the rest of the app.
nonisolated struct APIClient {

    // MARK: - Namespace: System (backend/main.py)

    enum System {
        /// `GET /health`
        static func health() async throws -> Status {
            try await APIClient.request(.get, "/health")
        }

        /// Non-throwing convenience for the "is the backend up?" check.
        static func isHealthy() async -> Bool {
            do {
                return try await health().status == "ok"
            } catch {
                print("Health check failed: \(error.localizedDescription)")
                return false
            }
        }
    }

    // MARK: - Namespace: Chat (backend/routers/chat.py)

    enum Chat {
        private static let messagesPath = "/messages"

        static func page(before: Int?, after: Int?) async throws -> [MessageResponse] {
            var query = [URLQueryItem(name: "limit", value: "50")]
            if let before { query.append(URLQueryItem(name: "before_id", value: String(before))) }
            if let after { query.append(URLQueryItem(name: "after_id", value: String(after))) }
            return try await APIClient.request(.get, messagesPath, query: query)
        }

        /// One item out of the server's streamed reply to `POST /messages`:
        /// the selected conversation, another slice of assistant text, or the
        /// final saved message once the full reply is known.
        enum StreamEvent {
            case accepted(MessageResponse)
            case chunk(String)
            case done(MessageResponse)
        }

        private struct StreamFailure: Decodable {
            var message: String
        }

        /// Error events terminate the request; they are never assistant text or a successful reply.
        static func decodeStreamEvent(name: String?, payload: String) throws -> StreamEvent {
            guard name == "accepted" || name == "done" || name == "error" else {
                return .chunk(payload)
            }
            let data = Data(payload.utf8)
            let decoder = JSONDecoder()
            decoder.keyDecodingStrategy = .convertFromSnakeCase
            if name == "error" {
                let failure: StreamFailure
                do { failure = try decoder.decode(StreamFailure.self, from: data) }
                catch { throw APIError.decodingFailed(underlyingError: error) }
                throw APIError.agentResponseFailed(failure.message)
            }
            do {
                if name == "accepted" { return .accepted(try decoder.decode(MessageResponse.self, from: data)) }
                return .done(try decoder.decode(MessageResponse.self, from: data))
            } catch {
                throw APIError.decodingFailed(underlyingError: error)
            }
        }

        static func updateForm(input: ChatFormInput, discard: Bool) async throws -> ChatForm {
            let action = discard ? "discard" : "submit"
            return try await APIClient.request(.post, "/chat/forms/\(action)", body: input)
        }

        static func streamMessage(content: String, formDraft: ChatFormInput? = nil) -> AsyncThrowingStream<StreamEvent, Error> {
            AsyncThrowingStream { continuation in
                let task = Task {
                    do {
                        guard let url = URL(string: "\(Constants.API.baseURL)\(messagesPath)") else {
                            throw APIError.invalidURL
                        }
                        var req = URLRequest(url: url)
                        try await APIClient.authorize(&req)
                        req.httpMethod = APIClient.Method.post.rawValue
                        req.setValue("application/json", forHTTPHeaderField: "Content-Type")

                        let encoder = JSONEncoder()
                        encoder.keyEncodingStrategy = .convertToSnakeCase
                        do {
                            req.httpBody = try encoder.encode(Message(content: content,
                                                                     supportsForms: true, formDraft: formDraft))
                        } catch {
                            throw APIError.encodingFailed(underlyingError: error)
                        }

                        let bytes: URLSession.AsyncBytes
                        let response: URLResponse
                        do {
                            (bytes, response) = try await URLSession.shared.bytes(for: req)
                        } catch {
                            throw APIError.connectionFailed
                        }

                        guard let httpResponse = response as? HTTPURLResponse else {
                            throw APIError.requestFailed(statusCode: -1, message: nil)
                        }
                        guard (200...299).contains(httpResponse.statusCode) else {
                            if httpResponse.statusCode == 409 {
                                throw APIError.agentResponseFailed("The event draft changed. Review the latest version and resend your message.")
                            }
                            throw APIError.requestFailed(statusCode: httpResponse.statusCode, message: nil)
                        }

                        var receivedDone = false
                        try await parseSSE(bytes) { name, payload in
                            let event = try decodeStreamEvent(name: name, payload: payload)
                            if case .done = event { receivedDone = true }
                            continuation.yield(event)
                        }
                        guard receivedDone else {
                            throw APIError.agentResponseFailed("The reply was interrupted. Saved changes were kept. Please try again.")
                        }
                        continuation.finish()
                    } catch {
                        continuation.finish(throwing: error)
                    }
                }
                continuation.onTermination = { _ in task.cancel() }
            }
        }

        /// Splits a byte stream into SSE events per the spec: `event:`/`data:`
        /// lines accumulate, a blank line closes the event out. Multiple
        /// `data:` lines within one event join with `\n`, matching how the
        /// backend frames a piece that itself contains a newline.
        ///
        /// Deliberately doesn't use `AsyncBytes.lines`: that view was found to
        /// swallow the blank lines this format depends on to mark where one
        /// event ends and the next begins, silently merging every event in
        /// the response into one. Splitting the raw bytes on a literal `"\n\n"`
        /// sideskips that — and is exactly what `sse_format`'s per-line
        /// `data:` prefixing on the backend is for: a blank line *inside* a
        /// piece's own text can never produce a bare `\n\n`, because even an
        /// empty line gets re-prefixed with `data: ` before it goes out.
        private static func parseSSE(
            _ bytes: URLSession.AsyncBytes,
            onEvent: (_ name: String?, _ payload: String) throws -> Void
        ) async throws {
            let terminator: [UInt8] = [0x0A, 0x0A] // "\n\n"
            var buffer: [UInt8] = []

            func handle(_ blockBytes: some Collection<UInt8>) throws {
                guard !blockBytes.isEmpty else { return }
                let block = String(decoding: blockBytes, as: UTF8.self)

                var eventName: String?
                var dataLines: [String] = []
                for line in block.split(separator: "\n", omittingEmptySubsequences: false) {
                    if let name = line.sseField("event") {
                        eventName = name
                    } else if let data = line.sseField("data") {
                        dataLines.append(data)
                    }
                }
                guard !dataLines.isEmpty else { return }
                try onEvent(eventName, dataLines.joined(separator: "\n"))
            }

            for try await byte in bytes {
                buffer.append(byte)
                while let range = buffer.firstRange(of: terminator) {
                    try handle(buffer[..<range.lowerBound])
                    buffer.removeSubrange(..<range.upperBound)
                }
            }
            try handle(buffer) // trailing event with no final blank line, if any
        }
    }

    private actor GenerationCache {
        private var values: [String: String] = [:]
        private var epoch = 0

        func value(for base: String) async throws -> String {
            if let value = values[base] { return value }
            let requestEpoch = epoch
            guard let url = URL(string: base + "/system") else { throw APIError.invalidURL }
            var req = URLRequest(url: url)
            TrialConnection.authorize(&req)
            let (data, response) = try await URLSession.shared.data(for: req)
            guard let result = response as? HTTPURLResponse, result.statusCode == 200 else {
                throw APIError.requestFailed(statusCode: (response as? HTTPURLResponse)?.statusCode ?? -1,
                                             message: nil)
            }
            let identity = try JSONDecoder().decode(SystemIdentity.self, from: data)
            guard requestEpoch == epoch else { throw APIError.connectionFailed }
            if let existing = values[base] { return existing }
            values[base] = identity.generation
            return identity.generation
        }

        func reset() {
            epoch += 1
            values.removeAll()
        }
    }

    private nonisolated struct SystemIdentity: Decodable { let generation: String }
    private static let generationCache = GenerationCache()

    static func reconnect() async { await generationCache.reset() }

    private static func authorize(_ request: inout URLRequest) async throws {
        TrialConnection.authorize(&request)
        let base = Constants.API.baseURL
        let generation = try await generationCache.value(for: base)
        guard base == Constants.API.baseURL else { throw APIError.connectionFailed }
        request.setValue(generation, forHTTPHeaderField: "X-Max-Generation")
    }

    // MARK: - Transport

    enum Method: String {
        case get = "GET"
        case post = "POST"
        case put = "PUT"
        case patch = "PATCH"
        case delete = "DELETE"
    }

    /// Builds the URL, sends the request, checks the status code, decodes the body.
    static func request<Input: Encodable, Output: Decodable>(
        _ method: Method,
        _ path: String,
        query: [URLQueryItem] = [],
        body: Input?
    ) async throws -> Output {

        // url (URLComponents percent-encodes query values for us)
        guard var components = URLComponents(string: "\(Constants.API.baseURL)\(path)") else {
            throw APIError.invalidURL
        }
        if !query.isEmpty { components.queryItems = query }
        guard let url = components.url else { throw APIError.invalidURL }

        // request
        var req = URLRequest(url: url)
        if path == "/system" || path == "/health" {
            TrialConnection.authorize(&req)
        } else {
            try await authorize(&req)
        }
        req.httpMethod = method.rawValue
        if let body {
            let encoder = JSONEncoder()
            encoder.keyEncodingStrategy = .convertToSnakeCase
            do {
                req.httpBody = try encoder.encode(body)
            } catch {
                throw APIError.encodingFailed(underlyingError: error)
            }
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }

        // send
        let result: Data
        let response: URLResponse
        do {
            (result, response) = try await URLSession.shared.data(for: req)
        } catch {
            throw APIError.connectionFailed
        }

        // status code check
        guard let httpResponse = response as? HTTPURLResponse else {
            throw APIError.requestFailed(statusCode: -1, message: nil)
        }
        guard (200...299).contains(httpResponse.statusCode) else {
            // FastAPI puts a useful reason (e.g. 422 validation detail) in the body
            throw APIError.requestFailed(
                statusCode: httpResponse.statusCode,
                message: String(data: result, encoding: .utf8)
            )
        }

        // decode
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        do {
            return try decoder.decode(Output.self, from: result)
        } catch {
            throw APIError.decodingFailed(underlyingError: error)
        }
    }

    /// Same as above, for requests without a body.
    private struct EmptyBody: Encodable {}
    static func request<Output: Decodable>(
        _ method: Method,
        _ path: String,
        query: [URLQueryItem] = []
    ) async throws -> Output {
        try await request(method, path, query: query, body: EmptyBody?.none)
    }
}

private extension StringProtocol {
    /// Pulls the value out of an SSE line shaped `field: value` (or
    /// `field:value`). Per spec, at most one leading space after the colon
    /// is stripped — no other trimming — so a piece's own leading/trailing
    /// whitespace survives the trip.
    nonisolated func sseField(_ name: String) -> String? {
        guard hasPrefix("\(name):") else { return nil }
        let rest = dropFirst(name.count + 1)
        return String(rest.first == " " ? rest.dropFirst() : rest)
    }
}
