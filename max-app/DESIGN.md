# Max's dark UI foundation

The visual reference is **Soft sidebar · Deeper black**. Opaque neutral surfaces,
system typography, and continuous rounded corners keep the main window quiet.

Max is primarily a personal tool for Mahasvin. Optimize for his daily workflow
and keep controls and copy purposeful.

## Designing a workspace

Start with the question the screen answers and the next action someone can take.
Plans puts review next to a draft. Calendar puts the current range beside week
navigation. Goals puts search and filters directly above the tasks they affect.
Settings keeps the profile gear as its entry point and puts service status next
to the corresponding action.

- Use the 26 pt `AppFont.workspaceTitle` for the workspace name and the 15 pt
  `AppFont.workspaceSection` for meaningful groups. Use 14 pt body text and
  12 pt metadata. Use one alignment for titles, sections, and controls.
- For a single scrolling column, use `WorkspaceCanvas` and its 720 pt maximum
  width. Use `WorkspaceSection` when related controls or rows benefit from a
  shared neutral surface. A list and detail layout such as Goals can use the
  full workspace width.
- Use native buttons, menus, pickers, and secure inputs. Give icon controls a
  visible hover or selection state and an accessible name that describes the
  action. Keep keyboard focus visible. Use the neutral prominent style for
  an action that commits a change, such as Confirm plan or Save connection.
- Use sentence case and action verbs. Give empty states a next step, name the
  scope of filtered results, and put errors beside the failed action. A retry
  should be discoverable without dismissing an error. Keep and identify
  last-good data during a refresh. Clear results when moving to a new scope
  whose data has not loaded.
- Keep chart summaries, units, date ranges, and denominators visible. Trends
  gives daily and weekly details through keyboard-accessible pickers and labels
  outcomes in text. Show a measured zero as zero and describe missing data in
  words. Use semantic colors on data and text or symbols for the same meaning.
- Preserve commitment boundaries in the UI. Confirm the revision shown on
  screen. A conflict keeps the review open and requires fresh review before
  confirmation. Calendar uses local time for timed entries and preserves the
  date of all-day entries.

Use [Apple’s accessibility guidance](https://developer.apple.com/design/human-interface-guidelines/accessibility),
[chart guidance](https://developer.apple.com/design/human-interface-guidelines/charts),
and [settings guidance](https://developer.apple.com/design/human-interface-guidelines/settings)
for native control behavior and accessibility review.

## Ownership and components

- `max_appApp` owns the break timer. Each `ContentView` owns its chat model,
  draft, sidebar visibility, and focus request.
- `HSplitView` owns native resizing. Sidebar rows are native buttons with one
  shared `RowButtonStyle`; selection, hover, focus, and disabled states are explicit.
  The sidebar starts at 230 pt and can be resized from 200 to 294 pt.
- `ChatScreen` keeps one composer alive while its content switches between the
  empty state, loading, and transcript. Small components receive values and actions.
- `ChatViewModel` owns request state. Sending remains busy through stream completion;
  waiting ends at the first nonempty chunk. Request identities isolate late results
  after navigation. A stream closure is the only injected testing dependency.
- `MenuBarExtra`, the timer warning, and sleep/wake behavior retain their
  existing ownership. The popover's appearance override is local to its screen.

## Tokens

Use asset-catalog colors, `AppFont`, `AppSpacing`, and `AppRadius` in components.
Do not add a second theme manager or embed color literals in view code.

| Role | Asset | Dark value |
| --- | --- | --- |
| Canvas | Surface | #181818 |
| Sidebar | SurfaceSecondary | #1D1D1D |
| Composer and cards | SurfaceElevated | #202020 |
| User message | BubbleUser | #202020 |
| Selection | SurfaceSelected | #303030 |
| Hover | SurfaceHover | #252525 |
| Border | BorderSubtle | #353535 |
| Primary text | TextPrimary | #E4E4E4 |
| Secondary text | TextSecondary | #A0A0A0 |
| Sidebar labels | SidebarForeground | #D4D4D4 |
| Primary action | AccentColor | #EDEDED |

Custom colors include high-contrast variants. Existing light values are retained
for future light-mode work; main window and popover currently prefer dark mode.
Disabled controls may be dimmer, but readable content uses the primary/secondary
text tokens. Links are underlined. Information never depends on color alone.

The approved Soft typography uses the rounded system design for the main chat:
a 38 pt medium greeting, 14 pt introduction, and 15 pt messages/input, including
Markdown. Code stays monospaced. The sidebar uses the default system sans:
14 pt regular rows with 34 pt row height and 2 pt between rows, plus a 22 pt
semibold wordmark.
Menu bar sizes remain separate. Surface radii must be explicit:
25 pt composer, 18 pt message bubbles, 11 pt rows, 10 pt popover cards.

## Identity

The approved vortex is used in the sidebar wordmark, welcome artwork, menu bar,
and indeterminate chat/loading states. `LogoMark` wraps the native `MaxVortex`
shape and inherits the surrounding foreground style; `LogoSpinner` respects
Reduce Motion. The timer's determinate progress bar continues to show elapsed
progress. The native app icon uses a black vortex on a full white background
in Default appearance and a off-white (#E9E9E9) vortex on charcoal (#181818) in Dark. macOS supplies its
outer mask; the artwork has no pre-rounded inset tile or transparent margin.

Geometry and regeneration commands live in [`../logo/README.md`](../logo/README.md).

## Interaction

- Command-Shift-N starts a chat in the focused window; Command-N retains the
  native New Window command. Control-Command-S toggles that window's sidebar.
- Up/down arrows navigate enabled sidebar rows when focus is in the sidebar.
- New chats center the personal greeting and orbital logo artwork in the space
  above the composer. The composer is the only starting action; there are no
  preset prompts or decorative capability labels in the input.
- The gear beside the profile in the sidebar footer opens Settings, with
  Integrations and Trends. Chat and Routine retain their workspace indicator.
- Return sends; Shift-Return inserts a newline. Text remains editable during a
  response, but Send stays disabled until completion or failure.
- The native composer input starts at two lines, grows to six, then scrolls.
- A newly submitted message scrolls to the top of the conversation area. The
  reply appears beneath it; a flexible bottom inset preserves that position
  until the reply fills the available height. The first bubble rises into place;
  later turns animate their scroll. Reduce Motion keeps both transitions instant.
- Unbuilt features remain visibly disabled with tooltips. They perform no actions.

## Verification

Build the `max-app` Xcode scheme. Run the dependency-free chat-state tests with:

```sh
swift test --package-path max-app
```

The Swift package compiles the same model and transport sources as the app; it
introduces no additional runtime dependencies. Tests cover waiting, chunked and
unchunked completion, failures, duplicate sends, and obsolete responses.

For visual QA, inspect 1024 × 670 and 900 × 640 content sizes, collapsed sidebar,
long titles/drafts, Markdown, error/loading states, and increased contrast.
`ImageRenderer` cannot rasterize HSplitView or native text inputs; placeholders
from that renderer do not establish whether those controls work in a live window.
Use native app inspection for text editing, keyboard focus, window chrome,
divider resizing, and the popover switch.

### UI review checklist

- Capture the existing and updated SwiftUI views with synthetic data at
  1024 × 670 and 900 × 640. Include a collapsed sidebar and verify long content
  at the narrowest workspace width. Record the finding, user impact, and
  expected result.
- Verify the primary action and its loading, empty, error, and retry states.
  Include stale data or rejected writes wherever the workflow supports them.
- Use a native window for focus order, keyboard activation, menus, and
  text editing. Check VoiceOver labels and reading order, Increase Contrast,
  and Reduce Motion. Verify status and chart meaning without color.
- Use an offscreen `NSHostingView` attached to an `NSWindow` to capture native
  controls when screen access is unavailable. Allow layout to settle before
  capture. Report offscreen appearance checks and interactive checks separately.
- Build the Mac app, run the Swift package tests, and compile-check MaxPhone
  when its shared sources changed. Use fixtures for credentials and external
  service behavior, and record which behaviors still need live verification.

## Routine

`Routine` replaces the disabled Scheduled sidebar entry. Today groups recurring
habits by part of day; History shows seven days of stored occurrences; Context
lets the user inspect agent memory. Routine creation, edits, archiving, memory
changes, and reminder settings are managed through chat. The screen uses the
existing neutral palette and typography, with quiet responsive group
surfaces and a Talk to Max button that returns to the current chat and draft.
Today uses the available content width, with Morning and Night beside each other
when two 360-point group panels fit, and stacked otherwise. A habit title aligns
with its check-off circle; the target and status sit below the title. Status text
uses semantic asset colors: green for completed, amber for overdue, red for
missed, blue for paused/snoozed, and neutral for upcoming/skipped/untimed. Labels
remain visible so color is not the only indicator. Group headings carry no time window. Any confirmed target is shown on its habit
in AM/PM format; untimed habits show that no completion target is set. Snoozes,
context expiration, and retained manual editor fields also use AM/PM.

Manual management controls and their editor remain compiled behind
`RoutineScreen.manualManagementEnabled = false` while chat management is evaluated.
Flip that one flag to restore them. Check-offs, snoozes, skips, notification
permission, history, and context viewing remain directly available.

`RoutineStore` is app-owned through its shared instance and continues polling
with windows closed. Done/Snooze notification actions target occurrence IDs;
notifications use a stable identifier per group. Local action retries are saved
in UserDefaults and synced before new notifications are fetched. See
`../backend/README.md` for reminder execution and persistence boundaries.

Night also displays the user's explicit wind-down intention: start at 10:30 PM
and aim to be in bed before 11:00 PM. Other groups stay untimed. The dedicated
wind-down notification uses Open Max/Snooze, with no completion action; its
session is separate from adherence history and is cleared at bedtime or pause.


## Goals and tasks

Goals is a third workspace alongside Chat and Routine. Explicit destination state
replaces the routine Boolean; workspace changes preserve the current conversation
and unsent draft. New chat still intentionally clears it.

The view answers “what have I committed to, and what work is still open?” using
a goal navigation column and task rows. It reuses the neutral asset palette,
existing fonts/spacing, selected navigation rows, and completed-state color.
Goal counts state open/completed task totals, not estimated goal progress.
Completed and archived goals remain accessible through the goal filter; tasks
support Open, Completed, Cancelled and All plus search. All tasks and Unassigned
are explicit scopes. Task metadata preserves date-only deadlines and completions.

Direct task actions wait for server confirmation; failed actions retain current
state and offer Retry. The store preserves last-good data, rejects stale reads,
and refreshes on entry/activation, after successful actions, and every 15 seconds
while visible and active. Talk to Max handles creation and edits. There is no
new offline action queue. Shared Foundation models/store and testable navigation
are included in the Swift package tests. See `../docs/WORK_MILESTONE.md` for the
acceptance evidence, native rendering method, and trial limits.
