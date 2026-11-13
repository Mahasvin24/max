# Milestone 1: durable goals and tasks

Status: implemented and verified locally on November 12, 2026. Not deployed.
The broader target remains in [MAX_PLAN.md](MAX_PLAN.md).

## What is available

The existing chat can create, retrieve, edit, and record outcomes for goals and
one-off tasks. A task can belong to a goal or be unassigned. Records are shared
across conversations and survive backend restarts. The macOS Goals workspace
browses the same service and directly completes/reopens tasks.

This is the data foundation for future accountability, not the complete planning
agent. There is no automatic task reminder, time-blocking, calendar sync,
WhatsApp adapter, iPhone app, trend interpretation, or memory consolidation in
this milestone. Assistant suggestions remain conversation until accepted; there
are no formal draft-plan/version objects yet. Existing routine behavior remains.

## Persistence and behavior

- `work_goals`: title, description, optional target date, active/completed/archived
  state, and recording timestamps.
- `work_tasks`: title, notes, optional goal, either a date-only or exact deadline,
  open/done/cancelled state, completion date/time, and recording timestamps.
- `work_history`: service-appended creation/edit/status events with before/after
  changes, recording time, optional reported completion date/time, origin, and
  original user-message ID when available.

Initialization only creates the new tables/indexes. Writes use `BEGIN IMMEDIATE`;
record changes and their history commit together or roll back together. A batch
of 1–20 tasks validates all fields and associations before any task is committed.
Repeated status actions and unchanged edits do not add history events.

Goal closure does not close tasks. Reopening a task clears its current completion
fields while retaining its earlier completion event. A deadline passing does not
change a task's status. Cancellation is distinct from completion.

Date-only values use `YYYY-MM-DD`, with no inferred hour. Exact deadlines and
reported times require an offset and normalize to UTC. Reporting “yesterday”
without a time preserves a date-only completion. The recording timestamp remains
separate. Relative-date interpretation uses the routine timezone supplied to chat.

Deleting a conversation leaves work and history intact; its deleted user-message
reference becomes null. History events are not rewritten by normal work actions.
No permanent-delete route is exposed.

## HTTP and tool contract

All HTTP routes and foreground tools call the same database service and shared
Pydantic validation. JSON input rejects unknown fields. Missing records return
404; invalid inputs/associations return 422 using the existing `detail` error
shape. Create routes return 201; other successful routes return 200.

| Route | Purpose |
| --- | --- |
| `GET /work/goals` | Goals; default active |
| `GET /work/tasks` | Tasks; default open |
| `GET /work/history` | Changes for `entity_type=goal|task` and `entity_id` |
| `POST /work/goals`, `POST /work/tasks` | Create one agreed record |
| `PATCH /work/goals/{id}`, `PATCH /work/tasks/{id}` | Change only supplied editable fields |
| `POST /work/goals/{id}/actions` | `complete`, `reopen`, or `archive` |
| `POST /work/tasks/{id}/actions` | `complete`, `reopen`, or `cancel` |

Lists return `{items, total, limit, offset}`, newest IDs first. Default limit is
50, maximum 100, and offset starts at zero. `status=all` includes closed records.
`query` searches goal title/description or task title/notes literally,
case-insensitively. Tasks accept `goal_id=<id>` or `goal_id=none` for unassigned.
History is newest event first and uses the same pagination envelope.

Goal writes use `title`, `description`, `target_date`. Task writes use `title`,
`notes`, `goal_id`, `due_date`, `due_at`. A patch omits unchanged fields; explicit
null clears a nullable field. Switching deadline precision requires clearing the
previous date/time explicitly. Status changes use an action route rather than a
patch. Completion actions optionally accept `reported_date` or `reported_at`,
never both; other actions do not accept reported completion times.

Foreground tools are `list_goals`, `list_tasks`, `get_work_history`, `create_goal`,
`create_tasks`, `update_goal`, `update_task`, `goal_action`, and `task_action`.
`create_tasks` is the atomic batch operation. Chat provenance comes from the
actual submitted user message, not a model-supplied source ID. Background turns
retain their existing read/check-in tool allowlist and cannot call work mutations.

Tool instructions require querying before edits or potential duplicates, asking
about ambiguous matches, distinguishing suggestions from agreement, and waiting
for tool success before claiming a write. Work facts are queried from the service,
not copied into free-form memory. Consent interpretation remains model behavior;
it is not a formal approval-state machine in this slice.

## Desktop workspace

The Goals sidebar destination uses the existing native palette and components.
The workspace shows active/completed/archived goals, All tasks, Unassigned,
status filters, search, deadlines, goal task counts, and direct task actions.
Counts are counts, not a percentage estimate of goal achievement. Creation,
edits, cancellations, and goal changes remain conversational through Talk to Max.

Typed Foundation models and `APIClient.Work` can be reused by a future iPhone
app. `WorkStore` has injectable readers/writers for tests. It rejects stale read
results, keeps last-good data on refresh failure, preserves explicit action
failures until retry, and applies changes only after server confirmation. No
new offline write queue exists. Task pages load in batches of 50 and the loaded
range is retained on periodic refreshes; the goal list follows all pages.

Refreshes occur on entry/activation, after successful mutations, and every 15
seconds while the workspace is visible and active. Switching Chat/Routine/Goals
preserves the existing conversation and draft; New chat still explicitly resets
it. Desktop break/screen-time behavior is unchanged.

## Validation and acceptance

Commands run:

```sh
backend/.venv/bin/python -m unittest discover -s backend/tests -p 'test_*.py'
swift test --package-path max-app
xcodebuild -project max-app/max-app.xcodeproj -scheme max-app \
  -configuration Debug -derivedDataPath /private/tmp/max-work-build \
  CODE_SIGNING_ALLOWED=NO build
```

Results: 72 backend tests and 36 Swift tests passed; the macOS build succeeded.
Backend tests use disposable SQLite databases. Swift tests cover API decoding,
date precision, query parameters, refresh races, failed-action retry, pagination,
closed task reopening, pending-action guards, and navigation/draft preservation.

A scripted-provider acceptance test creates a goal and two linked tasks via the
actual `/messages` route, completes one through the HTTP API, retrieves the same
records from another conversation, and verifies restart persistence. Other tests
cover atomic batch rollback, additive initialization, history/idempotency,
conversation deletion, unknown IDs, suggestions without writes, background tool
isolation, and saved writes surviving final-stream failure without replay.

A separate live check through the configured UCSB Claude gateway passed the same
creation/completion/recall/restart flow and verified that a brainstorming-only
request did not save a task. It used a temporary database, never the personal DB.
The live script was a disposable validation artifact, not an always-running test.

**Token observation:** the user measured approximately **100,000 input tokens**
for that small live acceptance run (three conversational turns, with multiple
model requests/tool rounds). This was higher than expected. It is an externally
reported measurement; SDK usage totals and per-request counts were not captured.
It is about 0.29% of the reported 35 million monthly token allowance, not a cost
estimate for an ordinary single message. No further live model tests were run.
Repeated full context/tool schemas and separate final-stream requests are likely
contributors, not a measured breakdown. Add per-request usage accounting and
consider tool/context selection before expanding the agent's tool surface.

Visual QA used the actual SwiftUI workspace and sidebar with fixture data at
1120×740 and 900×640. Native `NSHostingView` captures covered populated, completed,
empty, loading, and failure states. `ImageRenderer` initially omitted AppKit
controls and scroll content, so it was not used as final visual evidence. Browser
inspection does not apply to this native screen. Keyboard/native focus behavior
is covered by the shared navigation state and build checks, not an automated
full-app interaction session. No production app launch or deployment was needed.

The design follows the existing Max system: neutral selected rows, task-state
color only where meaningful, explicit counts, compact task metadata, and one
primary conversational action. No new font/palette, images, or dashboard metrics
were introduced. Fixture content was confined to the disposable renderer; the
shipping workspace renders API records.

## Trying it and next work

Run the updated backend and rebuild the Mac app. Its existing API base URL must
point to that updated backend; the hosted instance was not deployed as part of
this work. New tables initialize when the updated web app starts.

Next layers can use these records for durable plan drafts, reminder scheduling,
query-based progress/trends, and the later external interfaces. Those require
separate implementation scope. Instrument model usage before using this live
acceptance run as a basis for token budgeting.
