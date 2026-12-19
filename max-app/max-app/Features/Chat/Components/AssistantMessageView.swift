//
//  AssistantMessageView.swift
//  max-app
//
//  Provenance: HAND-BUILT
//  Built from: HStack — renders via MarkdownUI (gonzalezreal/swift-markdown-ui, MIT),
//  see Markdown/MarkdownTheme.swift.

import MarkdownUI
import SwiftUI

struct AssistantMessageView: View {
    let content: String

    var body: some View {
        HStack {
            Markdown(content)
                .markdownTheme(.max)
                .textSelection(.enabled)
                .padding(.horizontal, 16)
                .padding(.vertical, 11)
                .background(Color.surfaceHover, in: UnevenRoundedRectangle(topLeadingRadius: 18, bottomLeadingRadius: 5, bottomTrailingRadius: 18, topTrailingRadius: 18))
            Spacer(minLength: 42)
        }
    }
}

#Preview {
    AssistantMessageView(content: """
    Tokyo. It has been the capital since 1868, when the emperor moved the court there from Kyoto.

    A **bold** claim, some *emphasis*, and `inline code`:

    ```python
    def reverse(head):
        prev = None
        cur = head
        while cur:
            nxt = cur.next
            cur.next = prev
            prev, cur = cur, nxt
        return prev
    ```

    | Benefit | Why it matters |
    |---|---|
    | Speed | Generates boilerplate in seconds. |
    | Learning | Shows idiomatic patterns for unfamiliar APIs. |

    - Cuts boilerplate time
    - Speeds up prototyping
    """)
    .padding()
    .frame(width: 560)
}
