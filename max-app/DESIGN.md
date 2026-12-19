# Max for Mac

The main window follows the system appearance. Use neutral ink and paper for navigation,
controls and messages. Reverse the foreground on outgoing bubbles. Reserve green
for progress and completion, orange for deadlines and the current hour, and
purple for scheduled work. Use SF Pro through the system font.

Max is primarily a personal tool for Mahasvin. Optimize for his daily workflow
and keep controls and copy purposeful.

## Designing a workspace

Start with the question the screen answers and the next action someone can take.
Plans puts review next to a draft. Calendar puts the current range beside week
navigation. Goals opens a grid of progress cards. Tasks keeps area and status filters above the list.
Settings keeps the profile gear as its entry point and puts service status next
to the corresponding action.

- Use the 28 pt `AppFont.workspaceTitle` for the workspace name and the 15 pt
  `AppFont.workspaceSection` for meaningful groups. Use 14 pt body text and
  12 pt metadata. Use one alignment for titles, sections, and controls.
- For a single scrolling column, use `WorkspaceCanvas` and its 720 pt maximum
  width. Use `WorkspaceSection` when related controls or rows benefit from a
  shared neutral surface. A list and detail layout such as Goals can use the
  full workspace width.
- Use native buttons, menus, pickers, and secure inputs. Give icon controls a
  visible hover or selection state and an accessible name that describes the
  action. Keep keyboard focus visible. Use the prominent style for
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
| Canvas | Surface | #141414 |
| Sidebar | SurfaceSecondary | #090909 |
| Composer and cards | SurfaceElevated | #242424 |
| User message | BubbleUser | #F4F4F4 |
| Selection | SurfaceSelected | #393939 |
| Hover and Max messages | SurfaceHover | #2C2C2C |
| Border | BorderSubtle | #3C3C3C |
| Primary text | TextPrimary | #FAFAFA |
| Secondary text | TextSecondary | #B8B8B8 |
| Sidebar labels | SidebarForeground | #CDCDCD |
| Primary action | AccentColor | #FAFAFA |

The menu bar popover retains its local appearance. Use the system font for chat with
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

- Command-N opens another window onto the shared chat. Control-Command-S toggles the sidebar.
- Up/down arrows navigate enabled sidebar rows when focus is in the sidebar.
- An empty timeline uses the Max mark and an invitation to start chatting.
  Connection failures offer Retry and a route to Settings.
- The gear beside the profile in the sidebar footer opens Settings, with
  Integrations, Memory, History, Data, and Advanced. Trends has its own sidebar row.
- Return sends; Shift-Return inserts a newline. Text remains editable during a
  response, but Send stays disabled until completion or failure.
- The native composer input starts at two lines, grows to six, then scrolls.
- Chat uses one reading column with date dividers, alternating bubbles, local times,
  and Telegram labels. New replies follow the bottom when the reader is there.
  Loading older messages preserves the reader's position.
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


## Goals and Tasks

Goals and Tasks are separate workspaces backed by the same task records.
Workspace changes preserve the current conversation and unsent draft.
New chat intentionally clears both.

Goals opens a grid. Selecting a card shows the goal’s milestones and tasks.
Max proposes independent weights totaling 100 in a versioned plan. Progress
sums completed weights. Reopening a milestone subtracts its weight.

Every task has one area. Some areas represent goals. Group open tasks by soft
target, then by hard deadline when no soft target exists. A missed target
remains distinct from an overdue hard deadline. Show both dates.

Create and edit work through chat or its inline forms. Submitted forms collapse
into expandable confirmations. Direct check-offs wait for server confirmation
and preserve retry state. The Mac workspace loads all pages for grouping and
refreshes every 15 seconds while active.

Calendar opens in Week, remembering Day, Week, Month, or a custom duration
after selection. Trends uses the selected time range for activity and outcomes,
current values for open work and goals, and an equal forward range for upcoming
deadlines.
