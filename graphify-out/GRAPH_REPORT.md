# Graph Report - max  (2026-12-18)

## Corpus Check
- 171 files · ~76,721 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 5, .example 3, .service 3)

## Summary
- 1903 nodes · 4524 edges · 242 communities (80 shown, 162 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 287 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Expanded Max product scope baseline and locally implemented first milestone
- work/work.py
- routers/work.py
- WorkTaskEditor
- backend/README.md
- PhoneAttendance
- now_utc
- InitialSplitPosition
- telegram_bridge.py
- resolve
- _connection
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Logo Build and Design
- reply
- Foundation
- CodingKeys
- String
- ChatFormCard
- LogoMark
- max-app/AGENT.md
- stamp
- RowBody
- ChatViewModel
- task_insights.py
- Milestone 1: durable goals and tasks, locally verified and not deployed
- turns.py
- IconButtonBody
- MaxVortex
- Max logo: six black curved pinwheel arms arranged around an open center on white
- WorkPage
- String
- Decodable
- ChatScreen
- settings.py
- Graph Scope and Exclusions
- append
- APIError
- Constants
- Browser Logo Animation
- Canonical Vortex SVG
- Logo Design References
- Dark Dock Icon
- Light Dock Icon
- Backend Secret Exclusion
- Local Checkpoint Exclusion
- WorkspaceNotice
- Swift Build Exclusion
- Swift Package Manifest
- execute
- CalendarScreen
- WorkspaceDestination
- ChatFormFields
- AGENTS.md
- View
- WorkScreen
- PROJECT_MEMORY.md
- WorkTask
- .sendMessage
- logo/README.md
- TrialConnection
- Legacy GPT Max prompt: concise support with session-only memory
- Hosted Max operations
- Max vortex app icon artwork: six black curved arms around an open center
- Max app icon at 128 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim
- Max app icon at 16 pixels: light curved vortex mark on a dark rounded square
- Max app icon: six white curved pinwheel arms on a dark rounded square
- Max app icon at 256 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim
- White six-arm vortex app icon on dark rounded square
- White six-arm vortex app icon on dark rounded square
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Max app icon at 512 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim
- White six-arm vortex app icon on dark rounded square with fine light border
- Max logo: six black curved vortex arms around an open center on a white square
- Max dark logo: six white curved vortex arms around an open center on a flat dark square
- Off-white six-arm vortex logo centered on full charcoal square
- Black 18-point vector vortex with six repeated curved arms
- Component provenance headers
- WorkTests
- Flask, Anthropic, Pydantic and python-dotenv runtime dependencies
- SwiftUI
- build.cjs
- ContentView
- PhoneNotificationDelegate
- run_tools
- create_app
- Max application build target
- plans.py
- Group
- llm.py
- AppIconDelegate
- SidebarView
- ChatViewModelTests.swift
- AGENT.md
- cutover-host.sh
- update-droplet.sh
- Max cleanup and release decisions
- Spacing.swift
- clean-cutover.sh
- main.py
- .body
- tool_registry.py
- planning.py
- MaxPhoneApp.swift
- memory.py
- CodingKeys
- WorkTask
- EventTimes
- PanelSectionHeader
- View
- execute
- ComposerView
- PhoneAttendance.swift
- task
- MessageListView
- run_wake
- create_tasks
- WorkInput
- update-host.sh
- UserMessageView
- agent/schemas.py

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 129 edges
2. `WorkInput` - 59 edges
3. `CalendarScreen` - 55 edges
4. `stamp()` - 45 edges
5. `WorkStore` - 41 edges
6. `Max tool reference` - 37 edges
7. `Milestone 1: durable goals and tasks, locally verified and not deployed` - 34 edges
8. `ChatFormCard` - 32 edges
9. `now_utc()` - 31 edges
10. `WorkTask` - 30 edges

## Surprising Connections (you probably didn't know these)
- ``create_calendar_event`` --references--> `EventCreate`  [INFERRED]
  docs/TOOLS.md → backend/features/calendar/calendar_tools.py
- ``propose_plan`` --references--> `Draft`  [INFERRED]
  docs/TOOLS.md → backend/features/calendar/plan_models.py
- ``create_tasks`` --references--> `TaskBatch`  [INFERRED]
  docs/TOOLS.md → backend/features/work/work_models.py
- ``get_work_history`` --references--> `HistoryQuery`  [INFERRED]
  docs/TOOLS.md → backend/features/work/work_models.py
- ``get_calendar_trends`` --references--> `WorkInput`  [INFERRED]
  docs/TOOLS.md → backend/features/work/work_models.py

## Import Cycles
- 2-file cycle: `backend/agent/llm.py -> backend/features/chat/consolidation.py -> backend/agent/llm.py`
- 2-file cycle: `backend/agent/tool_reference.py -> backend/agent/tool_registry.py -> backend/agent/tool_reference.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (242 total, 162 thin omitted)

### Community 1 - "Expanded Max product scope baseline and locally implemented first milestone"
Cohesion: 0.14
Nodes (27): Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded, Google Calendar actual events and Max internal task blocks, Target daily loop separates assessment wakes from message delivery and supports optional morning/weekly reviews, Deferred planning states, wake arbitration, sync, pairing, location, retention, operations and trial criteria, Expanded Max product scope baseline and locally implemented first milestone (+19 more)

### Community 3 - "work/work.py"
Cohesion: 0.26
Nodes (17): confirm(), act(), _association(), autonomous_update(), _create(), _get(), _history(), initialize() (+9 more)

### Community 6 - "routers/work.py"
Cohesion: 0.19
Nodes (16): body(), decorate(), confirm_plan(), new_plan(), create_goal(), create_task(), create_tasks(), execute() (+8 more)

### Community 8 - "WorkTaskEditor"
Cohesion: 0.12
Nodes (11): Deadline, .dayFormatter, Precision, day, .id, none, time, WorkTaskEditor (+3 more)

### Community 9 - "backend/README.md"
Cohesion: 0.14
Nodes (28): Anthropic model/base URL, MAX_DATABASE and router configuration template, Historical FastAPI bug notes and scratch-database verification, Claude Haiku 5.5 native Anthropic default, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox, Bounded routine and wind-down deferrals with eligibility-checked fallback; model-outage generic heartbeats silent, Chat-first routine management; hidden retained manual UI, Flask backend operational and service contracts (+20 more)

### Community 10 - "PhoneAttendance"
Cohesion: 0.31
Nodes (3): Observation, PhoneAttendance, Venue

### Community 11 - "now_utc"
Cohesion: 0.10
Nodes (22): initialize(), midnight(), now_utc(), zone(), items(), move_block(), finish_authorization(), report() (+14 more)

### Community 12 - "InitialSplitPosition"
Cohesion: 0.16
Nodes (6): AppKit, Coordinator, InitialSplitPosition, SplitPositionProbe, WorkspaceHeader, .body

### Community 13 - "telegram_bridge.py"
Cohesion: 0.19
Nodes (9): bridge(), deliver(), main(), pair(), private_message(), request(), run(), telegram() (+1 more)

### Community 14 - "resolve"
Cohesion: 0.14
Nodes (6): resolve(), shared_id(), page(), get_messages(), optional_integer(), DeploymentTests

### Community 15 - "_connection"
Cohesion: 0.09
Nodes (24): initialize(), _connection(), initialize(), record(), totals(), initialize(), record_attendance(), _record_attendance() (+16 more)

### Community 17 - "Logo Build and Design"
Cohesion: 0.22
Nodes (17): Per-window chat ownership and streaming state, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft, Window-local keyboard shortcuts and persistent growing composer with explicit send state, Retained routine editor behind RoutineScreen.manualManagementEnabled=false (+9 more)

### Community 18 - "reply"
Cohesion: 0.06
Nodes (40): message(), stream(), dispatch(), write_reference(), catalog(), initial(), pick(), tokens() (+32 more)

### Community 20 - "Foundation"
Cohesion: 0.22
Nodes (6): CoreGraphics, Foundation, ImageIO, Observation, Security, UniformTypeIdentifiers

### Community 21 - "CodingKeys"
Cohesion: 0.07
Nodes (27): CodingKeys, allDay, area, attendance, description, dueAt, dueDate, endsAt (+19 more)

### Community 22 - "String"
Cohesion: 0.18
Nodes (8): CalendarChip, .body, .calendarTrendsSheet, CalendarTrendsView, .body, Report, Week, MaxDate

### Community 24 - "ChatFormCard"
Cohesion: 0.16
Nodes (12): ChatFormCard, .areaPicker, .dayFormatter, .editable, .eventFields, .fields, .goalFields, .item (+4 more)

### Community 25 - "LogoMark"
Cohesion: 0.24
Nodes (8): .body, .sendButton, EmptyChatView, .body, LogoMark, .body, LogoSpinner, .body

### Community 26 - "max-app/AGENT.md"
Cohesion: 0.24
Nodes (5): render-dock-icons.sh script, pathData(), svg(), Native eye-break reminder, Mirrored macOS development guidance

### Community 27 - "stamp"
Cohesion: 0.13
Nodes (27): channel_status(), claim(), publish_wake(), route(), set_channel_status(), valid_for_delivery(), quiet(), stamp() (+19 more)

### Community 28 - "RowBody"
Cohesion: 0.12
Nodes (10): .body, SettingsScreen, .body, .sectionPicker, SettingsValueStyle, RowBody, .background, .body (+2 more)

### Community 29 - "ChatViewModel"
Cohesion: 0.15
Nodes (5): ChatViewModel, PhoneChat, .body, .composer, .transcript

### Community 30 - "task_insights.py"
Cohesion: 0.18
Nodes (15): activity_day(), _area_rows(), completion_outcome(), deadline(), deadline_outcomes(), monday(), summarize(), area_stats() (+7 more)

### Community 31 - "Milestone 1: durable goals and tasks, locally verified and not deployed"
Cohesion: 0.15
Nodes (30): Suggestions remain conversation until agreement; query service before duplicate/edit; claim success only after tool success, Chat work provenance comes from actual submitted user message, never model-supplied source ID, BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries, Documented 72 backend tests, 36 Swift tests and successful macOS Xcode build, Background retains read/check-in allowlist and cannot call work mutations, Goal open/completed task totals are counts rather than estimated goal achievement, Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC, Milestone 1: durable goals and tasks, locally verified and not deployed (+22 more)

### Community 33 - "IconButtonBody"
Cohesion: 0.33
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 36 - "WorkPage"
Cohesion: 0.14
Nodes (10): WorkPage, .goal, WorkStore, .canLoadMore, .currentQueryLoaded, .error, .visibleTasks, goal() (+2 more)

### Community 37 - "String"
Cohesion: 0.12
Nodes (14): APIClient, Attendance, Block, CalendarState, Change, Draft, Entry, GoogleLink (+6 more)

### Community 39 - "Decodable"
Cohesion: 0.09
Nodes (35): TrialItems, Archive, ClearRequest, ClearResult, ClearWorkRequest, DataScreen, .body, .dataSections (+27 more)

### Community 40 - "ChatScreen"
Cohesion: 0.28
Nodes (3): ChatScreen, ErrorBanner, .body

### Community 41 - "settings.py"
Cohesion: 0.12
Nodes (5): _get_time(), connect(), invalid(), compact(), run()

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 44 - "append"
Cohesion: 0.15
Nodes (13): attach_message(), confirm(), preference(), save_settings(), ensure_shared(), initialize_shared(), append(), migrate_metadata() (+5 more)

### Community 46 - "APIError"
Cohesion: 0.05
Nodes (29): APIClient, Chat, EmptyBody, GenerationCache, Method, delete, get, patch (+21 more)

### Community 47 - "Constants"
Cohesion: 0.29
Nodes (4): API, .baseURL, Constants, MenuBar

### Community 49 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 50 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

### Community 56 - "WorkspaceNotice"
Cohesion: 0.11
Nodes (19): .pageContent, Page, calendar, connection, .settingsContent, Section, advanced, data (+11 more)

### Community 60 - "execute"
Cohesion: 0.21
Nodes (16): connection(), event(), store(), confirmation(), execute(), write_sync(), _access(), authorization_url() (+8 more)

### Community 62 - "CalendarScreen"
Cohesion: 0.15
Nodes (14): TrialEvent, .listID, CalendarScreen, .agendaDays, .body, .calendarRows, .dayCount, .desktopCalendar (+6 more)

### Community 64 - "WorkspaceDestination"
Cohesion: 0.24
Nodes (8): WorkspaceDestination, calendar, chat, goals, settings, tasks, trends, WorkspaceNavigation

### Community 66 - "ChatFormFields"
Cohesion: 0.17
Nodes (12): .body, .confirmation, ChatForm, ChatFormFields, ChatFormInput, Message, MessageResponse, .isFromUser (+4 more)

### Community 67 - "AGENTS.md"
Cohesion: 0.43
Nodes (5): Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Empty repository README

### Community 68 - "View"
Cohesion: 0.17
Nodes (13): Charts, DashboardView, .body, .consistency, .days, .deadlines, .overview, .range (+5 more)

### Community 70 - "WorkScreen"
Cohesion: 0.29
Nodes (3): WorkScreen, .overview, .tasks

### Community 71 - "PROJECT_MEMORY.md"
Cohesion: 0.26
Nodes (14): Backend work authorized on 2026-10-30, Chat-first routine management with hidden manual editor, Project decisions and invariants, Implemented durable goals, one-off tasks and atomic history shared by chat and macOS, Expanded goals/tasks/events/WhatsApp/iPhone target; first durable work milestone implemented, Foreground user evidence owns personal memory; no vector service or automatic consolidation, User-reported ~100k input tokens for three synthetic live acceptance turns; no per-request SDK totals, One persisted heartbeat and trigger-driven proactive Max (+6 more)

### Community 72 - "WorkTask"
Cohesion: 0.13
Nodes (15): APIClient, Array, .progressPercent, TaskBatch, Work, WorkAction, WorkGoal, WorkScope (+7 more)

### Community 74 - "logo/README.md"
Cohesion: 0.28
Nodes (3): Vortex motion and actual-size preview, Approved six-arm vortex identity, Soft sidebar and deeper-black design foundation

### Community 76 - "TrialConnection"
Cohesion: 0.42
Nodes (3): .query, TrialConnection, .baseURL

### Community 77 - "Legacy GPT Max prompt: concise support with session-only memory"
Cohesion: 0.33
Nodes (3): Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory

### Community 78 - "Hosted Max operations"
Cohesion: 0.22
Nodes (7): After activation, Fresh hosted cutover, Hosted Max operations, Rehearse a release, Restore, Services and logs, Update the active generation

### Community 94 - "Component provenance headers"
Cohesion: 0.32
Nodes (4): Live swift-markdown-ui dependency, Apache License 2.0, OpenAI Apps SDK UI light token values, Enchanted composer adaptation

### Community 97 - "SwiftUI"
Cohesion: 0.20
Nodes (5): MarkdownUI, AssistantMessageView, .body, Theme, SwiftUI

### Community 98 - "build.cjs"
Cohesion: 0.29
Nodes (3): check, fs, path

### Community 101 - "ContentView"
Cohesion: 0.17
Nodes (6): max_appApp, .body, FocusedValues, MaxCommands, .body, ContentView

### Community 104 - "run_tools"
Cohesion: 0.21
Nodes (10): complete(), record_usage(), reported_usage(), run_tools(), malformed_tool_error(), next_turn(), resolve(), stream() (+2 more)

### Community 106 - "create_app"
Cohesion: 0.12
Nodes (10): settings(), create_tables(), initialize(), _create_conversations_table(), _create_messages_table(), report(), create_app(), authorize() (+2 more)

### Community 108 - "Max application build target"
Cohesion: 0.33
Nodes (4): Max application build target, MarkdownUI package product, Self-referencing Xcode workspace, Resolved Markdown dependency versions

### Community 109 - "plans.py"
Cohesion: 0.17
Nodes (13): execute(), _draft_task_goal(), get(), initialize(), list_plans(), _plan(), _review_areas(), save() (+5 more)

### Community 112 - "Group"
Cohesion: 0.13
Nodes (12): .connectionRows, .desktopIntegrations, .desktopPlans, Group, missed, overdue, today, tomorrow (+4 more)

### Community 119 - "SidebarView"
Cohesion: 0.28
Nodes (3): SidebarView, .body, .destinations

### Community 120 - "ChatViewModelTests.swift"
Cohesion: 0.14
Nodes (6): ChatTransportTests, TestFailure, disconnected, timedOut, MaxChatState, Testing

### Community 121 - "AGENT.md"
Cohesion: 0.25
Nodes (4): Historical backend read-only ownership rule, Historical raw Groq chunk streaming contract, Historical backend backlog: CWD paths, response model and dotenv, Offscreen menu bar rendering cannot verify AppKit controls

### Community 126 - "Max cleanup and release decisions"
Cohesion: 0.40
Nodes (4): Hosted rollout, Max cleanup and release decisions, Research applied, Verification

### Community 131 - "main.py"
Cohesion: 0.10
Nodes (10): report(), http_error(), invalid_query(), query(), require_bridge(), cancel(), ClearWork, forget() (+2 more)

### Community 132 - ".body"
Cohesion: 0.25
Nodes (4): Acknowledgment, MaxNotifications, MaxPhoneApp, .body

### Community 134 - "tool_registry.py"
Cohesion: 0.15
Nodes (10): SearchTools, EventFields, FormInput, GoalFields, TaskFields, Message, `search_tools`, `show_event_form` (+2 more)

### Community 136 - "planning.py"
Cohesion: 0.19
Nodes (10): Revision, Version, PlanID, PlanRevision, invalid(), missing(), revise_plan(), stale() (+2 more)

### Community 137 - "MaxPhoneApp.swift"
Cohesion: 0.33
Nodes (3): Notification.Name, UIKit, UserNotifications

### Community 140 - "memory.py"
Cohesion: 0.21
Nodes (8): confirmation(), Checkpoint, Fact, run(), for_agent(), forget(), suppress(), execute()

### Community 142 - "CodingKeys"
Cohesion: 0.14
Nodes (14): CodingKeys, area, description, dueAt, dueDate, end, goalId, location (+6 more)

### Community 143 - "WorkTask"
Cohesion: 0.15
Nodes (8): CreatedTasks, WorkDate, WorkTask, .belongsToMilestones, .displayTitle, EditorRequest, PhoneWork, .body

### Community 147 - "EventTimes"
Cohesion: 0.17
Nodes (7): EventTimes, Move, Range, WorkBlockMove, `list_calendar`, `move_work_block`, `propose_calendar_move`

### Community 209 - "execute"
Cohesion: 0.35
Nodes (4): history(), list_records(), execute(), WorkChatTests

### Community 214 - "ComposerView"
Cohesion: 0.18
Nodes (5): ComposerView, .body, .canSend, SurfacePanel, .body

### Community 217 - "task"
Cohesion: 0.22
Nodes (4): review_text(), mark_shown(), task(), DashboardTests

### Community 218 - "MessageListView"
Cohesion: 0.22
Nodes (5): TimelineScrollMetrics, MessageListView, .body, ThinkingIndicator, .body

### Community 222 - "run_wake"
Cohesion: 0.25
Nodes (9): recent_history(), budget_history(), model_content(), prepare_history(), wake_context(), run_wake(), mark_reported(), pending() (+1 more)

### Community 223 - "create_tasks"
Cohesion: 0.28
Nodes (3): create_tasks(), update(), TrendsTests

### Community 225 - "WorkInput"
Cohesion: 0.04
Nodes (70): Baseline, Draft, GoalChange, Milestone, TaskChange, WorkBlock, Forget, Remember (+62 more)

### Community 226 - "update-host.sh"
Cohesion: 0.48
Nodes (6): check_migration(), finish(), probe(), restore(), update-host.sh script, snapshot()

## Knowledge Gaps
- **161 isolated node(s):** `title`, `description`, `targetDate`, `notes`, `dueAt` (+156 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 544 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **162 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ChatViewModel` connect `ChatViewModel` to `ChatFormFields`, `ContentView`, `ChatScreen`, `.sendMessage`, `APIError`, `Foundation`, `ChatFormCard`, `MessageListView`?**
  _High betweenness centrality (0.118) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `WorkInput` (e.g. with ``get_calendar_trends`` and ``get_progress``) actually correct?**
  _`WorkInput` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `title`, `description`, `targetDate` to the rest of the system?**
  _161 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Expanded Max product scope baseline and locally implemented first milestone` be split into smaller, more focused modules?**
  _Cohesion score 0.1354679802955665 - nodes in this community are weakly interconnected._
- **Why does `View` connect `View` to `WorkTaskEditor`, `InitialSplitPosition`, `WorkTask`, `String`, `ChatFormCard`, `LogoMark`, `RowBody`, `ChatViewModel`, `IconButtonBody`, `PanelSectionHeader`, `Decodable`, `ChatScreen`, `WorkspaceNotice`, `CalendarScreen`, `View`, `WorkScreen`, `ComposerView`, `MessageListView`, `SwiftUI`, `ContentView`, `UserMessageView`, `Group`, `SidebarView`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `CalendarScreen` (e.g. with `.body` and `.body`) actually correct?**
  _`CalendarScreen` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `WorkTaskEditor` be split into smaller, more focused modules?**
  _Cohesion score 0.11594202898550725 - nodes in this community are weakly interconnected._