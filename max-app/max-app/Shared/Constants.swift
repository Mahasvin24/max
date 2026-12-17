//
//  Constants.swift
//  max-app
//
//  Created by Mahasvin Shanmugapriya Manikandan on 7/7/26.
//

import Foundation
import SwiftUI

struct Constants {
    static let maxString = "Max"
    static let userNameString = "Mahasvin"

    // API
    // nonisolated: APIClient runs off the main actor, so it must be able to
    // read this without hopping back to MainActor.
    nonisolated struct API {
        static var baseURL: String { TrialConnection.baseURL }
    }

    struct MenuBar {
        static let preferredPositionDefaultsKey = "NSStatusItem Preferred Position Item-0"
        static let visibilityDefaultsKey = "NSStatusItem Visible Item-0"
        static let migrationDefaultsKey = "didMigrateMenuBarItemPosition"
        static let initialPreferredPosition: CGFloat = 360
    }
}
