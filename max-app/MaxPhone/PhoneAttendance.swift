import CoreLocation
import MapKit

@MainActor
final class PhoneAttendance: NSObject, CLLocationManagerDelegate {
    private struct Venue: Codable {
        let event: String
        let start: Date
        let end: Date
    }

    private struct Observation: Codable {
        let event: String
        let time: Date
    }

    private let manager = CLLocationManager()
    private var syncing = false
    private let defaults = UserDefaults.standard

    override init() {
        super.init()
        manager.delegate = self
    }

    func requestPermission() {
        manager.requestAlwaysAuthorization()
    }

    func sync() async {
        guard !syncing, manager.authorizationStatus == .authorizedAlways,
              CLLocationManager.isMonitoringAvailable(for: CLCircularRegion.self) else { return }
        syncing = true
        defer { syncing = false }
        let server = TrialConnection.baseURL
        await upload()
        guard let events = try? await APIClient.Trial.events(start: .now, end: .now.addingTimeInterval(86400)),
              server == TrialConnection.baseURL else { return }
        var venues: [String: Venue] = [:]
        var activeRegions: [CLCircularRegion] = []
        let existing = manager.monitoredRegions
        for event in events.prefix(40) where venues.count < 20 {
            guard event.kind == "event", event.allDay == false, event.attendance == "unknown",
                  let address = event.location, !address.isEmpty,
                  let start = RoutineDate.parse(event.startsAt), let end = RoutineDate.parse(event.endsAt) else { continue }
            let key = "max:" + event.id
            let request = MKLocalSearch.Request()
            request.naturalLanguageQuery = address
            request.resultTypes = .address
            if let location = manager.location {
                request.region = MKCoordinateRegion(center: location.coordinate,
                    latitudinalMeters: 40_000, longitudinalMeters: 40_000)
            }
            guard let response = try? await MKLocalSearch(request: request).start(),
                  response.mapItems.count == 1, let place = response.mapItems.first else { continue }
            venues[key] = Venue(event: event.id, start: start, end: end)
            if let old = existing.first(where: { $0.identifier == key }) { manager.stopMonitoring(for: old) }
            let region = CLCircularRegion(center: place.location.coordinate, radius: 100, identifier: key)
            region.notifyOnExit = false
            manager.startMonitoring(for: region)
            if start <= .now, .now < end { activeRegions.append(region) }
        }
        for region in existing where venues[region.identifier] == nil { manager.stopMonitoring(for: region) }
        save(venues, key: "venues:" + server)
        for region in activeRegions { manager.requestState(for: region) }
    }

    nonisolated func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        Task { @MainActor in await sync() }
    }

    nonisolated func locationManager(_ manager: CLLocationManager, didEnterRegion region: CLRegion) {
        let key = region.identifier
        Task { @MainActor in await observed(key) }
    }

    nonisolated func locationManager(_ manager: CLLocationManager, didDetermineState state: CLRegionState, for region: CLRegion) {
        if state == .inside {
            let key = region.identifier
            Task { @MainActor in await observed(key) }
        }
    }

    private func observed(_ key: String) async {
        let server = TrialConnection.baseURL
        let venues: [String: Venue] = read("venues:" + server) ?? [:]
        let now = Date.now
        let active = venues.values.filter { $0.start <= now && now < $0.end }
        guard active.count == 1, let venue = venues[key], venue.start <= now, now < venue.end else { return }
        let queueKey = "attendance:" + server
        var queue: [Observation] = read(queueKey) ?? []
        if !queue.contains(where: { $0.event == venue.event }) {
            queue.append(.init(event: venue.event, time: now))
            save(queue, key: queueKey)
        }
        await upload()
    }

    private var uploading = false
    private func upload() async {
        guard !uploading else { return }
        uploading = true
        defer { uploading = false }
        let server = TrialConnection.baseURL
        let key = "attendance:" + server
        let queue: [Observation] = read(key) ?? []
        for item in queue {
            guard server == TrialConnection.baseURL else { break }
            do {
                try await APIClient.Trial.attendance(item.event, observedAt: item.time, source: "device", status: "attended")
                var latest: [Observation] = read(key) ?? []
                latest.removeAll { $0.event == item.event }
                save(latest, key: key)
            } catch { continue }
        }
    }

    private func read<T: Decodable>(_ key: String) -> T? {
        defaults.data(forKey: key).flatMap { try? JSONDecoder().decode(T.self, from: $0) }
    }

    private func save<T: Encodable>(_ value: T, key: String) {
        defaults.set(try? JSONEncoder().encode(value), forKey: key)
    }
}
