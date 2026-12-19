// Return/Shift-Return handling adapted from gluonfield/enchanted (Apache-2.0).
// Original: Enchanted/UI/macOS/Chat/Components/InputFields_macOS.swift
// Copyright Augustinas Malinauskas and Enchanted contributors.
// Licence: THIRD_PARTY/enchanted-LICENSE.txt. Layout and styling are Max's own.

import SwiftUI
import AppKit

struct ComposerView: View {
    @Binding var text: String
    var isSending = false
    var isFocused: FocusState<Bool>.Binding
    var onSend: () -> Void
    var onTaskForm: () -> Void

    private var canSend: Bool {
        !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty && !isSending
    }

    var body: some View {
        SurfacePanel(cornerRadius: AppRadius.composer) {
            HStack(alignment: .bottom, spacing: 12) {
                Button("Open task form", systemImage: "plus.circle", action: onTaskForm)
                    .labelStyle(.iconOnly)
                    .buttonStyle(.plain)
                    .font(.system(size: 20))
                    .foregroundStyle(Color.textSecondary)
                    .frame(width: 32, height: 32)
                    .disabled(isSending)
                    .help("Open task form")

                TextField("Message Max", text: $text, axis: .vertical)
                    .textFieldStyle(.plain)
                    .font(AppFont.message)
                    .foregroundStyle(Color.textPrimary)
                    .lineLimit(1...6)
                    .focused(isFocused)
                    .accessibilityLabel("Message Max")
                    .onSubmit {
                        // Native multiline TextField handles Return before onKeyPress.
                        // This modifier check preserves Shift-Return without replacing the editor.
                        if NSApp.currentEvent?.modifierFlags.contains(.shift) == true {
                            text += "\n"
                        } else if canSend {
                            onSend()
                        }
                    }
                    .frame(minHeight: 32, alignment: .leading)
                    .frame(maxWidth: .infinity, alignment: .leading)

                sendButton
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 10)
        }
    }

    private var sendButton: some View {
        Button(action: onSend) {
            Group {
                if isSending {
                    LogoSpinner(size: 16)
                } else {
                    Image(systemName: "arrow.up").font(.system(size: 14, weight: .semibold))
                }
            }
            .foregroundStyle(canSend ? Color.surface : Color.textSecondary)
            .frame(width: 32, height: 32)
            .background(canSend ? Color.textPrimary : Color.surfaceSelected, in: .circle)
        }
        .buttonStyle(.plain)
        .disabled(!canSend)
        .accessibilityLabel(isSending ? "Waiting for response to finish" : "Send message")
        .help(isSending ? "Max is responding" : "Send message")
    }
}

#Preview {
    @Previewable @State var text = ""
    @Previewable @FocusState var focused: Bool
    ComposerView(text: $text, isFocused: $focused, onSend: {}, onTaskForm: {})
        .padding().frame(width: 720).background(Color.surface).preferredColorScheme(.dark)
}
