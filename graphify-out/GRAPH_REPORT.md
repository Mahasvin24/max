# Graph Report - max  (2026-11-16)

## Corpus Check
- 170 files · ~83,531 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 5, .example 3, .service 3)

## Summary
- 1915 nodes · 5187 edges · 135 communities (75 shown, 60 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 333 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0f3e1882`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- RoutineStore
- Expanded Max product scope baseline and locally implemented first milestone
- Work Models and Transport
- .sendMessage
- Routine Agent Tool Schemas
- json
- chat.py
- View
- backend/README.md
- PhoneAttendance
- run_once
- InitialSplitPosition
- telegram_bridge.py
- conversations.py
- database/__init__.py
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Logo Build and Design
- work_models.py
- TrialEvent
- RoutineTests
- CodingKeys
- MessageListView
- BaseModel
- ChatFormCard
- ChatScreen
- build.cjs
- stamp
- RoutineTests
- reply
- Identifiable
- Milestone 1: durable goals and tasks, locally verified and not deployed
- turns.py
- IconButtonBody
- MaxVortex
- Max logo: six black curved pinwheel arms arranged around an open center on white
- ComposerView
- database/work.py
- BreakTimerViewModel
- wakeups.py
- AssistantMessageView
- AppIconDelegate
- Graph Scope and Exclusions
- RoutineEditorTarget
- snapshot
- routers/work.py
- Constants
- Browser Logo Animation
- Canonical Vortex SVG
- Logo Design References
- Dark Dock Icon
- Light Dock Icon
- Backend Secret Exclusion
- Local Checkpoint Exclusion
- Section
- Swift Build Exclusion
- Swift Package Manifest
- channels.py
- .stamp
- midnight
- Decodable
- WorkspaceDestination
- String
- Method
- FetchStatus
- recall
- planning.py
- PROJECT_MEMORY.md
- WorkTests
- .health
- Conversation
- .request
- TrialConnection
- Legacy GPT Max prompt: concise support with session-only memory
- Max personal trial
- Chat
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
- Foundation
- SwiftUI
- APIClient
- ChatViewModel
- list_records
- WorkspaceHeader
- chat_forms.py
- record_attendance
- ContentView
- TrendsScreen
- _connection
- APIError
- CodingKeys
- _connection
- StreamEvent
- trends.py
- update-droplet.sh
- Spacing.swift
- WorkInput

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 140 edges
2. `stamp()` - 77 edges
3. `TrialScreen` - 47 edges
4. `run_once()` - 47 edges
5. `now_utc()` - 46 edges
6. `ChatViewModel` - 43 edges
7. `snapshot()` - 43 edges
8. `WorkInput` - 40 edges
9. `RoutineTests` - 38 edges
10. `WorkStore` - 38 edges

## Surprising Connections (you probably didn't know these)
- `Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC` --semantically_similar_to--> `Goal navigation, All/Unassigned tasks, status/search and date-precise metadata`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → max-app/DESIGN.md
- `SQLite expiring context, long-term facts and dated episodic recall` --semantically_similar_to--> `Chat work provenance comes from actual submitted user message, never model-supplied source ID`  [INFERRED] [semantically similar]
  backend/README.md → docs/WORK_MILESTONE.md
- `BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries` --semantically_similar_to--> `Atomic Max check-ins messages and desktop notification outbox`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → backend/README.md
- `Responsive preview with reduced-motion support` --semantically_similar_to--> `Soft sidebar and deeper-black design foundation`  [INFERRED] [semantically similar]
  logo/styles.css → max-app/DESIGN.md
- `.body` --calls--> `MaxVortex`  [INFERRED]
  max-app/max-app/Shared/DesignSystem/LogoMark.swift → max-app/max-app/Shared/DesignSystem/MaxVortex.swift

## Import Cycles
- 2-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/night.py`
- 2-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/memory.py`
- 2-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/database/proactive.py`
- 2-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/routines.py`
- 2-file cycle: `backend/database/wakeups.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py`
- 2-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/night.py`
- 2-file cycle: `backend/database/__init__.py -> backend/database/messages.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/messages.py -> backend/database/routines.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/routines.py -> backend/database/night.py`
- 3-file cycle: `backend/database/messages.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/messages.py`
- 3-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py -> backend/database/routines.py`
- 3-file cycle: `backend/database/calendar.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/calendar.py`
- 3-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/tables.py -> backend/database/messages.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/conversations.py -> backend/database/messages.py -> backend/database/__init__.py`
- 4-file cycle: `backend/database/__init__.py -> backend/database/tables.py -> backend/database/messages.py -> backend/database/routines.py -> backend/database/__init__.py`
- 4-file cycle: `backend/database/__init__.py -> backend/database/conversations.py -> backend/database/messages.py -> backend/database/routines.py -> backend/database/__init__.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (135 total, 60 thin omitted)

### Community 0 - "RoutineStore"
Cohesion: 0.14
Nodes (6): RoutineAction, RoutinePersistence, .backend, .noticesKey, .queueKey, RoutineStore

### Community 1 - "Expanded Max product scope baseline and locally implemented first milestone"
Cohesion: 0.14
Nodes (27): Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded, Google Calendar actual events and Max internal task blocks, Target daily loop separates assessment wakes from message delivery and supports optional morning/weekly reviews, Deferred planning states, wake arbitration, sync, pairing, location, retention, operations and trial criteria, Expanded Max product scope baseline and locally implemented first milestone (+19 more)

### Community 3 - "Work Models and Transport"
Cohesion: 0.05
Nodes (34): ConversationRow, .body, .displayTitle, Filters, Work, WorkAction, WorkGoal, WorkPage (+26 more)

### Community 4 - ".sendMessage"
Cohesion: 0.19
Nodes (5): ChatViewModelTests, TestFailure, disconnected, timedOut, TestStream

### Community 5 - "Routine Agent Tool Schemas"
Cohesion: 0.06
Nodes (45): Archive, CancelFollowUp, Forget, NightReminder, Remember, Reminder, RoutineLookup, SaveGroup (+37 more)

### Community 6 - "json"
Cohesion: 0.13
Nodes (16): confirmation(), execute(), connection(), event(), store(), _access(), authorization_url(), configured() (+8 more)

### Community 7 - "chat.py"
Cohesion: 0.22
Nodes (11): FormInput, fetch_conversation_history(), get_messages(), message_agent(), stream(), optional_integer(), sse_format(), submit_form() (+3 more)

### Community 8 - "View"
Cohesion: 0.12
Nodes (14): .canvas, .desktopIntegrations, .desktopPlans, .pageContent, MessageTextStyle, View, WorkspaceCanvas, .body (+6 more)

### Community 9 - "backend/README.md"
Cohesion: 0.11
Nodes (30): Historical raw Groq chunk streaming contract, Anthropic model/base URL, MAX_DATABASE and router configuration template, Historical FastAPI bug notes and scratch-database verification, Claude Haiku 5.5 native Anthropic default, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox, Bounded routine and wind-down deferrals with eligibility-checked fallback; model-outage generic heartbeats silent, Chat-first routine management; hidden retained manual UI (+22 more)

### Community 10 - "PhoneAttendance"
Cohesion: 0.18
Nodes (5): CoreLocation, MapKit, Observation, PhoneAttendance, Venue

### Community 12 - "InitialSplitPosition"
Cohesion: 0.24
Nodes (3): Coordinator, InitialSplitPosition, SplitPositionProbe

### Community 13 - "telegram_bridge.py"
Cohesion: 0.29
Nodes (8): bridge(), deliver(), main(), pair(), private_message(), request(), run(), telegram()

### Community 14 - "conversations.py"
Cohesion: 0.23
Nodes (10): _create_conversations_table(), delete(), ensure_shared(), initialize_shared(), shared_id(), _get_time(), _create_messages_table(), migrate_metadata() (+2 more)

### Community 15 - "database/__init__.py"
Cohesion: 0.12
Nodes (4): text_content(), Message, invalid(), normalize_clock()

### Community 17 - "Logo Build and Design"
Cohesion: 0.15
Nodes (19): Vortex motion and actual-size preview, Per-window chat ownership and streaming state, Soft sidebar and deeper-black design foundation, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft (+11 more)

### Community 18 - "work_models.py"
Cohesion: 0.14
Nodes (14): ActGoal, ActTask, EditTask, GoalList, TaskBatch, DeadlineInput, GoalAction, GoalCreate (+6 more)

### Community 19 - "TrialEvent"
Cohesion: 0.12
Nodes (12): TrialEvent, .listID, plans, TrialScreen, .agendaDays, .body, .connectionRows, .currentWeek (+4 more)

### Community 21 - "CodingKeys"
Cohesion: 0.10
Nodes (18): CodingKeys, allDay, attendance, description, dueAt, dueDate, endsAt, goalId (+10 more)

### Community 22 - "MessageListView"
Cohesion: 0.22
Nodes (5): TimelineScrollMetrics, MessageListView, .body, ThinkingIndicator, .body

### Community 23 - "BaseModel"
Cohesion: 0.33
Nodes (3): Range, Wake, WakeID

### Community 24 - "ChatFormCard"
Cohesion: 0.14
Nodes (16): FormEdit, ChatFormCard, .clockDate, .clockFormatter, .dayFormatter, .editable, .eventFields, .fields (+8 more)

### Community 25 - "ChatScreen"
Cohesion: 0.28
Nodes (3): ChatScreen, ErrorBanner, .body

### Community 26 - "build.cjs"
Cohesion: 0.06
Nodes (19): Historical backend backlog: CWD paths, response model and dotenv, Offscreen menu bar rendering cannot verify AppKit controls, check, fs, path, Approved six-arm vortex identity, render-dock-icons.sh script, pathData() (+11 more)

### Community 27 - "stamp"
Cohesion: 0.08
Nodes (45): context(), publish_app(), report_model_outage(), active(), communication_preferences(), paused(), shared_evidence(), store_consolidated() (+37 more)

### Community 28 - "RoutineTests"
Cohesion: 0.19
Nodes (9): ordinary_paused(), act(), claim_due(), decide(), eligible(), notifications(), save_habit(), RoutineTests (+1 more)

### Community 29 - "reply"
Cohesion: 0.18
Nodes (9): message(), shared_listing(), chat_tools(), call(), ChatFormTests, PromptBudgetTests, fresh_system(), reply() (+1 more)

### Community 30 - "Identifiable"
Cohesion: 0.17
Nodes (21): Day, .id, Event, Goal, Habit, Occurrence, Outcome, archived (+13 more)

### Community 31 - "Milestone 1: durable goals and tasks, locally verified and not deployed"
Cohesion: 0.15
Nodes (30): Suggestions remain conversation until agreement; query service before duplicate/edit; claim success only after tool success, Chat work provenance comes from actual submitted user message, never model-supplied source ID, BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries, Documented 72 backend tests, 36 Swift tests and successful macOS Xcode build, Background retains read/check-in allowlist and cannot call work mutations, Goal open/completed task totals are counts rather than estimated goal achievement, Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC, Milestone 1: durable goals and tasks, locally verified and not deployed (+22 more)

### Community 33 - "IconButtonBody"
Cohesion: 0.33
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 36 - "ComposerView"
Cohesion: 0.15
Nodes (10): .body, ComposerView, .canSend, .sendButton, EmptyChatView, .body, LogoMark, .body (+2 more)

### Community 37 - "database/work.py"
Cohesion: 0.37
Nodes (12): confirm(), act(), _association(), _create(), create_tasks(), _get(), _history(), now() (+4 more)

### Community 38 - "BreakTimerViewModel"
Cohesion: 0.06
Nodes (13): max_appApp, BreakNotificationService, BreakTimerMenuBarScreen, .body, BreakTimerViewModel, BreakTimerRow, .body, .idleState (+5 more)

### Community 39 - "wakeups.py"
Cohesion: 0.13
Nodes (25): _enqueue(), followups(), system_wakes(), execute(), items(), settings(), cancel(), delivery_started() (+17 more)

### Community 40 - "AssistantMessageView"
Cohesion: 0.29
Nodes (4): MarkdownUI, AssistantMessageView, .body, Theme

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 43 - "RoutineEditorTarget"
Cohesion: 0.13
Nodes (12): RoutineEditor, .body, .title, .valid, RoutineEditorTarget, group, habit, .id (+4 more)

### Community 44 - "snapshot"
Cohesion: 0.15
Nodes (15): execute(), initialize(), initialize(), initialize(), save_group(), save_settings(), snapshot(), main() (+7 more)

### Community 46 - "routers/work.py"
Cohesion: 0.14
Nodes (17): body(), decorate(), invalid_query(), query(), report(), set_baseline(), trend_report(), create_goal() (+9 more)

### Community 47 - "Constants"
Cohesion: 0.22
Nodes (5): API, .baseURL, BreakTimer, Constants, MenuBar

### Community 49 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 50 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

### Community 56 - "Section"
Cohesion: 0.15
Nodes (12): Section, integrations, trends, SettingsScreen, .body, .sectionPicker, MaxPhoneApp, .body (+4 more)

### Community 60 - "channels.py"
Cohesion: 0.13
Nodes (12): save_settings(), settings(), _message(), require_bridge(), result(), save_settings(), settings(), status() (+4 more)

### Community 61 - ".stamp"
Cohesion: 0.13
Nodes (4): RoutineDate, .detail, AppFont, RoutineModelsTests

### Community 63 - "Decodable"
Cohesion: 0.30
Nodes (9): Block, CalendarState, Change, Draft, Entry, TelegramState, TrialHealth, TrialPlan (+1 more)

### Community 64 - "WorkspaceDestination"
Cohesion: 0.16
Nodes (10): SidebarView, .body, .destinations, WorkspaceDestination, calendar, chat, goals, plans (+2 more)

### Community 65 - "String"
Cohesion: 0.38
Nodes (11): RoutineGroup, RoutineHabit, RoutineID, RoutineMemory, RoutineNightPlan, RoutineNightSession, RoutineNotice, RoutineOccurrence (+3 more)

### Community 66 - "Method"
Cohesion: 0.33
Nodes (6): Method, delete, get, patch, post, put

### Community 67 - "FetchStatus"
Cohesion: 0.40
Nodes (5): FetchStatus, failed, fetching, notStarted, success

### Community 68 - "recall"
Cohesion: 0.20
Nodes (7): create(), list_all(), for_agent(), recall(), record_episode(), save(), create()

### Community 70 - "planning.py"
Cohesion: 0.12
Nodes (18): execute(), review_text(), get(), list_plans(), mark_shown(), _plan(), save(), StalePlan (+10 more)

### Community 71 - "PROJECT_MEMORY.md"
Cohesion: 0.14
Nodes (20): Historical backend read-only ownership rule, Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Backend work authorized on 2026-10-30, Chat-first routine management with hidden manual editor, Project decisions and invariants (+12 more)

### Community 72 - "WorkTests"
Cohesion: 0.27
Nodes (3): create(), update(), WorkTests

### Community 74 - "Conversation"
Cohesion: 0.14
Nodes (14): .body, EmptyBody, ChatForm, ChatFormInput, Conversation, .id, .isNew, ConversationList (+6 more)

### Community 75 - ".request"
Cohesion: 0.15
Nodes (5): Routines, Attendance, GoogleLink, Trial, Version

### Community 76 - "TrialConnection"
Cohesion: 0.28
Nodes (3): .query, TrialConnection, .baseURL

### Community 77 - "Legacy GPT Max prompt: concise support with session-only memory"
Cohesion: 0.29
Nodes (4): Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory, SQLite expiring context, long-term facts and dated episodic recall

### Community 78 - "Max personal trial"
Cohesion: 0.20
Nodes (9): Max personal trial, Prepare the Droplet, Read Trends, Rehearse and cut over, Run a local rehearsal, Update the existing Droplet, Upgrade to the shared timeline, Use Telegram on your phone (+1 more)

### Community 94 - "Foundation"
Cohesion: 0.13
Nodes (9): CoreGraphics, Foundation, ImageIO, StringProtocol, MaxChatState, Observation, Security, Testing (+1 more)

### Community 97 - "SwiftUI"
Cohesion: 0.12
Nodes (7): AppKit, Charts, FocusedValues, UserMessageView, .body, SwiftUI, UserNotifications

### Community 98 - "APIClient"
Cohesion: 0.33
Nodes (3): Trends, APIClient, ChatTransportTests

### Community 99 - "ChatViewModel"
Cohesion: 0.13
Nodes (7): .body, ChatViewModel, WorkspaceNavigation, PhoneChat, .body, .composer, .transcript

### Community 101 - "list_records"
Cohesion: 0.28
Nodes (4): execute(), history(), list_records(), WorkChatTests

### Community 103 - "WorkspaceHeader"
Cohesion: 0.50
Nodes (3): WorkspaceHeader, .body, .workspaceIndicator

### Community 104 - "chat_forms.py"
Cohesion: 0.06
Nodes (35): EventCreate, EventTimes, Move, Range, complete(), stream(), dispatch(), record_usage() (+27 more)

### Community 106 - "record_attendance"
Cohesion: 0.29
Nodes (4): record_attendance(), _record_attendance(), attendance(), TrendsTests

### Community 108 - "ContentView"
Cohesion: 0.40
Nodes (4): .body, MaxCommands, .body, ContentView

### Community 112 - "TrendsScreen"
Cohesion: 0.22
Nodes (6): TrendsScreen, .body, .content, .calendarRows, WorkDate, .body

### Community 114 - "_connection"
Cohesion: 0.15
Nodes (7): route(), schedule(), write_sync(), set_channel_status(), TelegramTests, TrialTests, WakeTests

### Community 118 - "APIError"
Cohesion: 0.15
Nodes (11): APIError, agentResponseFailed, connectionFailed, decodingFailed, encodingFailed, .errorDescription, invalidURL, requestFailed (+3 more)

### Community 119 - "CodingKeys"
Cohesion: 0.12
Nodes (17): CodingKeys, description, dueAt, dueDate, dueTime, end, goalId, groupId (+9 more)

### Community 120 - "_connection"
Cohesion: 0.06
Nodes (30): Facts, initialize(), run(), recent_history(), initialize(), resolve(), channel_status(), initialize() (+22 more)

### Community 122 - "StreamEvent"
Cohesion: 0.17
Nodes (6): StreamEvent, accepted, chunk, conversation, done, StreamFailure

### Community 123 - "trends.py"
Cohesion: 0.32
Nodes (3): read(), report(), routine_outcome()

### Community 131 - "WorkInput"
Cohesion: 0.09
Nodes (25): Fact, confirmation(), PlanID, PlanRevision, ReviewSettings, RoutineBaseline, Search, EditGoal (+17 more)

## Knowledge Gaps
- **154 isolated node(s):** `disconnected`, `timedOut`, `.body`, `.workspaceIndicator`, `.body` (+149 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 462 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **60 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Foundation` connect `Foundation` to `String`, `Work Models and Transport`, `.sendMessage`, `Conversation`, `Constants`, `APIError`, `Decodable`?**
  _High betweenness centrality (0.142) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `TrialScreen` (e.g. with `.body` and `.body`) actually correct?**
  _`TrialScreen` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `disconnected`, `timedOut`, `.body` to the rest of the system?**
  _154 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `RoutineStore` be split into smaller, more focused modules?**
  _Cohesion score 0.14193548387096774 - nodes in this community are weakly interconnected._
- **Why does `SwiftUI` connect `SwiftUI` to `WorkspaceDestination`, `IconButtonBody`, `MaxVortex`, `Work Models and Transport`, `ComposerView`, `BreakTimerViewModel`, `AssistantMessageView`, `View`, `RoutineEditorTarget`, `Constants`, `MessageListView`, `ChatScreen`, `Spacing.swift`?**
  _High betweenness centrality (0.105) - this node is a cross-community bridge._
- **Should `Expanded Max product scope baseline and locally implemented first milestone` be split into smaller, more focused modules?**
  _Cohesion score 0.1354679802955665 - nodes in this community are weakly interconnected._
- **Why does `ChatViewModel` connect `ChatViewModel` to `FetchStatus`, `.sendMessage`, `Conversation`, `ContentView`, `APIError`, `MessageListView`, `ChatFormCard`, `ChatScreen`, `Foundation`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._