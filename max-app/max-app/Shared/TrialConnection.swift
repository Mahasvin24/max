import Foundation
import Security

nonisolated enum TrialConnection {
    static let localServer = "http://127.0.0.1:8000"

    static var baseURL: String {
        resolvedServer(UserDefaults.standard.string(forKey: "maxServerURL"))
    }

    static func resolvedServer(_ savedServer: String?) -> String {
        guard let savedServer, !savedServer.isEmpty else { return localServer }
        let normalized = savedServer.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        if ["https://riddlist.pythonanywhere.com", "http://127.0.0.1:5000", "http://localhost:5000"]
            .contains(normalized) { return localServer }
        return savedServer
    }

    private static func key(_ server: String) -> [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: "Max API", kSecAttrAccount as String: server]
    }

    static func authorize(_ request: inout URLRequest) {
        guard let url = request.url else { return }
        let server = baseURL
        guard let base = URL(string: server), validScheme(base.scheme, host: base.host),
              url.scheme == base.scheme, url.host == base.host, url.port == base.port else { return }
        var query = key(server)
        query[kSecReturnData as String] = true
        var item: CFTypeRef?
        guard SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data, let token = String(data: data, encoding: .utf8) else { return }
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
    }

    private static func validScheme(_ scheme: String?, host: String?) -> Bool {
        guard let host, !host.isEmpty else { return false }
        return scheme == "https" || (scheme == "http" && ["127.0.0.1", "localhost"].contains(host))
    }

    static func save(server: String, token: String) throws {
        guard var url = URLComponents(string: server.trimmingCharacters(in: .whitespacesAndNewlines)),
              validScheme(url.scheme, host: url.host), url.user == nil, url.password == nil,
              url.query == nil, url.fragment == nil, ["", "/"].contains(url.path) else {
            throw APIError.invalidURL
        }
        url.path = ""
        guard let entered = url.string else { throw APIError.invalidURL }
        let value = resolvedServer(entered)
        let query = key(value)
        let data = [kSecValueData as String: Data(token.utf8)]
        var status = SecItemUpdate(query as CFDictionary, data as CFDictionary)
        if status == errSecItemNotFound {
            status = SecItemAdd(query.merging(data) { _, new in new } as CFDictionary, nil)
        }
        guard status == errSecSuccess else { throw APIError.connectionFailed }
        UserDefaults.standard.set(value, forKey: "maxServerURL")
    }
}
