//
//  max_appApp.swift
//  max-app
//
//  Created by Mahasvin Shanmugapriya Manikandan on 7/7/26.
//

import SwiftUI

@main
struct max_appApp: App {
    @NSApplicationDelegateAdaptor(AppIconDelegate.self) private var appIconDelegate

    @Environment(\.openWindow) private var openWindow

    var body: some Scene {
        WindowGroup(id: "main") {
            ContentView()
                .onAppear { appIconDelegate.openMainWindow = { openWindow(id: "main") } }
                .preferredColorScheme(.dark)
                .tint(Color.accentColor)
        }
        .defaultSize(width: 1536, height: 864)
        .windowToolbarStyle(.unifiedCompact(showsTitle: false))
        .commands { MaxCommands() }

        // Keep a bare template image label and the existing bundle identifier.
        // macOS owns its rendering; diagnostics are documented in AGENT.md.
        MenuBarExtra("Max", image: "LogoMark") {
            Button("Open Max") {
                openWindow(id: "main")
                NSApp.activate()
            }
            Button("Quit Max") { NSApp.terminate(nil) }
                .keyboardShortcut("q")
        }

    }
}
