# Graph Report - max  (2026-12-16)

## Corpus Check
- 173 files · ~87,827 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 5, .example 3, .service 3)

## Summary
- 2030 nodes · 5489 edges · 148 communities (79 shown, 69 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 337 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `39d93ee8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- RoutineStore
- Expanded Max product scope baseline and locally implemented first milestone
- WorkPage
- .sendMessage
- Routine Agent Tool Schemas
- json
- chat.py
- WorkspaceSection
- backend/README.md
- PhoneAttendance
- run_once
- InitialSplitPosition
- telegram_bridge.py
- proactive.py
- database/__init__.py
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Logo Build and Design
- WorkInput
- TrialEvent
- WorkGoal
- Outcome
- MessageListView
- BaseModel
- ChatFormCard
- ChatScreen
- build.cjs
- stamp
- WorkTaskEditor
- reply
- Decodable
- Milestone 1: durable goals and tasks, locally verified and not deployed
- turns.py
- IconButtonBody
- MaxVortex
- Max logo: six black curved pinwheel arms arranged around an open center on white
- ComposerView
- database/work.py
- BreakTimerViewModel
- wakeups.py
- WorkTask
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
- routine_worker.py
- .stamp
- WorkStore
- TrialPlan
- WorkspaceDestination
- String
- WorkScreen
- FetchStatus
- memory.py
- planning.py
- PROJECT_MEMORY.md
- create_app
- BreakTimerRow
- Conversation
- .request
- TrialConnection
- Legacy GPT Max prompt: concise support with session-only memory
- Max personal trial
- WorkScope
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
- .body
- Anthropic model/base URL, MAX_DATABASE and router configuration template
- SwiftUI
- APIClient
- ChatViewModel
- ConversationRow
- RowBody
- .act
- chat_forms.py
- max_appApp
- View
- _connection
- APIError
- CodingKeys
- _connection
- StreamEvent
- task_insights.py
- update-droplet.sh
- Spacing.swift
- routers/calendar.py

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 148 edges
2. `stamp()` - 78 edges
3. `now_utc()` - 49 edges
4. `run_once()` - 47 edges
5. `TrialScreen` - 47 edges
6. `WorkInput` - 43 edges
7. `ChatViewModel` - 43 edges
8. `snapshot()` - 43 edges
9. `WorkStore` - 38 edges
10. `RoutineTests` - 38 edges

## Surprising Connections (you probably didn't know these)
- `Responsive preview with reduced-motion support` --semantically_similar_to--> `Soft sidebar and deeper-black design foundation`  [INFERRED] [semantically similar]
  logo/styles.css → max-app/DESIGN.md
- `Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC` --semantically_similar_to--> `Goal navigation, All/Unassigned tasks, status/search and date-precise metadata`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → max-app/DESIGN.md
- `SQLite expiring context, long-term facts and dated episodic recall` --semantically_similar_to--> `Chat work provenance comes from actual submitted user message, never model-supplied source ID`  [INFERRED] [semantically similar]
  backend/README.md → docs/WORK_MILESTONE.md
- `BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries` --semantically_similar_to--> `Atomic Max check-ins messages and desktop notification outbox`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → backend/README.md
- `.body` --calls--> `RowButtonStyle`  [INFERRED]
  max-app/max-app/Features/Sidebar/ConversationRow.swift → max-app/max-app/Shared/DesignSystem/RowButtonStyle.swift

## Import Cycles
- 2-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/routines.py`
- 2-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/memory.py`
- 2-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/night.py`
- 2-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/database/proactive.py`
- 2-file cycle: `backend/database/wakeups.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py`
- 2-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/night.py`
- 2-file cycle: `backend/database/__init__.py -> backend/database/messages.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/calendar.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/calendar.py`
- 3-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py -> backend/database/routines.py`
- 3-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py`
- 3-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/services/task_insights.py -> backend/database/routines.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/messages.py -> backend/database/routines.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/routines.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/messages.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/messages.py`
- 3-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/night.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/conversations.py -> backend/database/messages.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/tables.py -> backend/database/messages.py -> backend/database/__init__.py`
- 4-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py -> backend/database/night.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (148 total, 69 thin omitted)

### Community 0 - "RoutineStore"
Cohesion: 0.16
Nodes (6): RoutineAction, RoutinePersistence, .backend, .noticesKey, .queueKey, RoutineStore

### Community 1 - "Expanded Max product scope baseline and locally implemented first milestone"
Cohesion: 0.14
Nodes (27): Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded, Google Calendar actual events and Max internal task blocks, Target daily loop separates assessment wakes from message delivery and supports optional morning/weekly reviews, Deferred planning states, wake arbitration, sync, pairing, location, retention, operations and trial criteria, Expanded Max product scope baseline and locally implemented first milestone (+19 more)

### Community 3 - "WorkPage"
Cohesion: 0.32
Nodes (5): WorkPage, .visibleTasks, goal(), task(), WorkTests

### Community 4 - ".sendMessage"
Cohesion: 0.19
Nodes (6): Conversation, .id, .isNew, ConversationList, ChatViewModelTests, TestStream

### Community 5 - "Routine Agent Tool Schemas"
Cohesion: 0.07
Nodes (45): Archive, CancelFollowUp, Forget, NightReminder, Remember, Reminder, RoutineLookup, SaveGroup (+37 more)

### Community 6 - "json"
Cohesion: 0.16
Nodes (16): confirmation(), execute(), connection(), event(), record_attendance(), _record_attendance(), store(), _access() (+8 more)

### Community 7 - "chat.py"
Cohesion: 0.14
Nodes (15): EventFields, FormInput, GoalFields, HabitFields, TaskFields, fetch_conversation_history(), get_messages(), message_agent() (+7 more)

### Community 8 - "WorkspaceSection"
Cohesion: 0.22
Nodes (8): .desktopIntegrations, .desktopPlans, WorkspaceNotice, .body, WorkspaceSection, .body, WorkspaceTitle, .body

### Community 9 - "backend/README.md"
Cohesion: 0.15
Nodes (25): Historical raw Groq chunk streaming contract, Historical FastAPI bug notes and scratch-database verification, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox, Bounded routine and wind-down deferrals with eligibility-checked fallback; model-outage generic heartbeats silent, Chat-first routine management; hidden retained manual UI, Flask backend operational and service contracts, Additive durable goals, linked/standalone tasks and atomic change history separate from routines/conversations (+17 more)

### Community 10 - "PhoneAttendance"
Cohesion: 0.14
Nodes (7): CoreLocation, MapKit, MaxPhoneApp, .body, Observation, PhoneAttendance, Venue

### Community 11 - "run_once"
Cohesion: 0.17
Nodes (10): list_all(), cancel_commitment(), commitments(), history(), save_commitment(), run_once(), decide(), dispatch() (+2 more)

### Community 12 - "InitialSplitPosition"
Cohesion: 0.15
Nodes (7): AppKit, Coordinator, InitialSplitPosition, SplitPositionProbe, WorkspaceHeader, .body, .workspaceIndicator

### Community 13 - "telegram_bridge.py"
Cohesion: 0.27
Nodes (8): bridge(), deliver(), main(), pair(), private_message(), request(), run(), telegram()

### Community 14 - "proactive.py"
Cohesion: 0.14
Nodes (5): _create_conversations_table(), _get_time(), _create_messages_table(), create_tables(), chat_tools()

### Community 15 - "database/__init__.py"
Cohesion: 0.16
Nodes (3): _add_legacy_windows(), save_habit_in_transaction(), normalize_clock()

### Community 17 - "Logo Build and Design"
Cohesion: 0.20
Nodes (18): Per-window chat ownership and streaming state, Soft sidebar and deeper-black design foundation, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft, Window-local keyboard shortcuts and persistent growing composer with explicit send state (+10 more)

### Community 18 - "WorkInput"
Cohesion: 0.06
Nodes (40): Fact, Facts, PlanID, PlanRevision, ReviewSettings, RoutineBaseline, Search, Message (+32 more)

### Community 19 - "TrialEvent"
Cohesion: 0.13
Nodes (12): TrialEvent, .listID, TrialScreen, .agendaDays, .body, .calendarRows, .connectionRows, .currentWeek (+4 more)

### Community 20 - "WorkGoal"
Cohesion: 0.14
Nodes (10): APIClient, CreatedTasks, TaskBatch, Work, WorkAction, WorkGoal, WorkTaskInput, .selectedGoal (+2 more)

### Community 21 - "Outcome"
Cohesion: 0.13
Nodes (13): Outcome, archived, completed, cutoffElapsed, .label, legacySkip, skipped, unknown (+5 more)

### Community 22 - "MessageListView"
Cohesion: 0.17
Nodes (6): TimelineScrollMetrics, MessageListView, .body, PhoneChat, .composer, .transcript

### Community 23 - "BaseModel"
Cohesion: 0.32
Nodes (3): Range, Wake, WakeID

### Community 24 - "ChatFormCard"
Cohesion: 0.16
Nodes (16): FormEdit, ChatFormCard, .clockDate, .clockFormatter, .dayFormatter, .editable, .eventFields, .fields (+8 more)

### Community 25 - "ChatScreen"
Cohesion: 0.28
Nodes (3): ChatScreen, ErrorBanner, .body

### Community 26 - "build.cjs"
Cohesion: 0.06
Nodes (20): Historical backend backlog: CWD paths, response model and dotenv, Offscreen menu bar rendering cannot verify AppKit controls, check, fs, path, Vortex motion and actual-size preview, Approved six-arm vortex identity, render-dock-icons.sh script (+12 more)

### Community 27 - "stamp"
Cohesion: 0.11
Nodes (28): publish_app(), paused(), claim(), dates(), eligible(), notice(), ordinary_paused(), plan() (+20 more)

### Community 28 - "WorkTaskEditor"
Cohesion: 0.12
Nodes (11): Deadline, .dayFormatter, Precision, day, .id, none, time, WorkTaskEditor (+3 more)

### Community 29 - "reply"
Cohesion: 0.11
Nodes (11): message(), shared_listing(), attach_forms(), page(), chat(), ChatFormTests, DeploymentTests, PromptBudgetTests (+3 more)

### Community 30 - "Decodable"
Cohesion: 0.24
Nodes (16): Area, .id, Day, .id, Deadline, .total, Event, .displayTitle (+8 more)

### Community 31 - "Milestone 1: durable goals and tasks, locally verified and not deployed"
Cohesion: 0.15
Nodes (30): Suggestions remain conversation until agreement; query service before duplicate/edit; claim success only after tool success, Chat work provenance comes from actual submitted user message, never model-supplied source ID, BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries, Documented 72 backend tests, 36 Swift tests and successful macOS Xcode build, Background retains read/check-in allowlist and cannot call work mutations, Goal open/completed task totals are counts rather than estimated goal achievement, Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC, Milestone 1: durable goals and tasks, locally verified and not deployed (+22 more)

### Community 33 - "IconButtonBody"
Cohesion: 0.33
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 36 - "ComposerView"
Cohesion: 0.12
Nodes (12): .body, ComposerView, .canSend, .sendButton, EmptyChatView, .body, ThinkingIndicator, .body (+4 more)

### Community 37 - "database/work.py"
Cohesion: 0.13
Nodes (25): execute(), delete(), confirm(), _plan(), act(), _association(), create(), _create() (+17 more)

### Community 39 - "wakeups.py"
Cohesion: 0.11
Nodes (33): system_wakes(), execute(), items(), settings(), report(), now_utc(), settings(), cancel() (+25 more)

### Community 40 - "WorkTask"
Cohesion: 0.23
Nodes (6): WorkDate, WorkTask, .displayTitle, .body, PhoneWork, .body

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 43 - "RoutineEditorTarget"
Cohesion: 0.11
Nodes (12): RoutineEditor, .body, .title, .valid, RoutineEditorTarget, group, habit, .id (+4 more)

### Community 44 - "snapshot"
Cohesion: 0.10
Nodes (24): context(), execute(), initialize(), list_for_conversation(), decide(), initialize(), initialize(), initialize() (+16 more)

### Community 46 - "routers/work.py"
Cohesion: 0.24
Nodes (14): body(), decorate(), create_goal(), create_task(), create_tasks(), execute(), goal_action(), goals() (+6 more)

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
Cohesion: 0.20
Nodes (10): Section, integrations, trends, SettingsScreen, .body, .sectionPicker, .canvas, .pageContent (+2 more)

### Community 60 - "routine_worker.py"
Cohesion: 0.11
Nodes (8): text_content(), channel_status(), Message, require_bridge(), trial_status(), run(), run_scheduled(), run_scheduler()

### Community 61 - ".stamp"
Cohesion: 0.15
Nodes (4): RoutineDate, .detail, AppFont, RoutineModelsTests

### Community 62 - "WorkStore"
Cohesion: 0.19
Nodes (4): WorkStore, .canLoadMore, .currentQueryLoaded, .error

### Community 63 - "TrialPlan"
Cohesion: 0.13
Nodes (15): APIClient, Attendance, Block, CalendarState, Change, Draft, Entry, GoogleLink (+7 more)

### Community 64 - "WorkspaceDestination"
Cohesion: 0.15
Nodes (11): SidebarView, .body, .destinations, WorkspaceDestination, calendar, chat, goals, plans (+3 more)

### Community 65 - "String"
Cohesion: 0.38
Nodes (11): RoutineGroup, RoutineHabit, RoutineID, RoutineMemory, RoutineNightPlan, RoutineNightSession, RoutineNotice, RoutineOccurrence (+3 more)

### Community 66 - "WorkScreen"
Cohesion: 0.22
Nodes (8): EditorRequest, WorkScreen, .body, .emptyTitle, .goalList, .taskList, WorkTaskRow, RowButtonStyle

### Community 67 - "FetchStatus"
Cohesion: 0.40
Nodes (5): FetchStatus, failed, fetching, notStarted, success

### Community 68 - "memory.py"
Cohesion: 0.33
Nodes (3): budget_history(), for_agent(), model_content()

### Community 70 - "planning.py"
Cohesion: 0.13
Nodes (16): execute(), get(), initialize(), list_plans(), save(), StalePlan, Version, all_plans() (+8 more)

### Community 71 - "PROJECT_MEMORY.md"
Cohesion: 0.14
Nodes (20): Historical backend read-only ownership rule, Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Backend work authorized on 2026-10-30, Chat-first routine management with hidden manual editor, Project decisions and invariants (+12 more)

### Community 72 - "create_app"
Cohesion: 0.14
Nodes (8): initialize(), initialize(), initialize(), initialize(), initialize(), create_app(), initialize(), WorkTests

### Community 73 - "BreakTimerRow"
Cohesion: 0.23
Nodes (3): BreakTimerRow, .body, .idleState

### Community 74 - "Conversation"
Cohesion: 0.16
Nodes (11): .body, Filters, ChatForm, ChatFormInput, Message, MessageResponse, .isFromUser, .speaker (+3 more)

### Community 76 - "TrialConnection"
Cohesion: 0.25
Nodes (4): .query, TrialConnection, .baseURL, Security

### Community 77 - "Legacy GPT Max prompt: concise support with session-only memory"
Cohesion: 0.29
Nodes (4): Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory, SQLite expiring context, long-term facts and dated episodic recall

### Community 78 - "Max personal trial"
Cohesion: 0.20
Nodes (9): Max personal trial, Prepare the Droplet, Read Trends, Rehearse and cut over, Run a local rehearsal, Update the existing Droplet, Upgrade to the shared timeline, Use Telegram on your phone (+1 more)

### Community 79 - "WorkScope"
Cohesion: 0.27
Nodes (5): WorkScope, all, goal, unassigned, WorkTaskQuery

### Community 94 - "Foundation"
Cohesion: 0.12
Nodes (11): CoreGraphics, Foundation, ImageIO, StringProtocol, TestFailure, disconnected, timedOut, MaxChatState (+3 more)

### Community 95 - ".body"
Cohesion: 0.18
Nodes (6): .body, .body, PanelSectionHeader, .body, SurfacePanel, .body

### Community 96 - "Anthropic model/base URL, MAX_DATABASE and router configuration template"
Cohesion: 0.27
Nodes (5): Anthropic model/base URL, MAX_DATABASE and router configuration template, Claude Haiku 5.5 native Anthropic default, Optional lazy Laya conversation router; Anthropic routing default and failure creates new chat, Optional Laya, Torch, Transformers, Hugging Face, safetensors and NumPy stack, Flask, Anthropic, Pydantic and python-dotenv runtime dependencies

### Community 97 - "SwiftUI"
Cohesion: 0.10
Nodes (9): Charts, MarkdownUI, AssistantMessageView, .body, Theme, UserMessageView, .body, SwiftUI (+1 more)

### Community 98 - "APIClient"
Cohesion: 0.13
Nodes (9): APIClient, Method, delete, get, patch, post, put, System (+1 more)

### Community 99 - "ChatViewModel"
Cohesion: 0.14
Nodes (6): .body, ContentView, .body, ChatViewModel, WorkspaceNavigation, .body

### Community 100 - "ConversationRow"
Cohesion: 0.29
Nodes (3): ConversationRow, .body, .displayTitle

### Community 101 - "RowBody"
Cohesion: 0.38
Nodes (3): RowBody, .background, .body

### Community 104 - "chat_forms.py"
Cohesion: 0.07
Nodes (36): EventCreate, EventTimes, Move, Range, complete(), stream(), dispatch(), record_usage() (+28 more)

### Community 108 - "max_appApp"
Cohesion: 0.17
Nodes (5): max_appApp, .body, FocusedValues, MaxCommands, BreakTimerMenuBarScreen

### Community 112 - "View"
Cohesion: 0.17
Nodes (8): APIClient, Trends, TrendsReport, TrendsScreen, .body, .content, MessageTextStyle, View

### Community 114 - "_connection"
Cohesion: 0.11
Nodes (14): _enqueue(), followups(), route(), schedule(), write_sync(), report_model_outage(), save_settings(), set_channel_status() (+6 more)

### Community 118 - "APIError"
Cohesion: 0.15
Nodes (11): APIError, agentResponseFailed, connectionFailed, decodingFailed, encodingFailed, .errorDescription, invalidURL, requestFailed (+3 more)

### Community 119 - "CodingKeys"
Cohesion: 0.04
Nodes (47): CodingKeys, allDay, area, attendance, description, dueAt, dueDate, endsAt (+39 more)

### Community 120 - "_connection"
Cohesion: 0.06
Nodes (34): run(), recent_history(), initialize(), create(), ensure_shared(), initialize_shared(), resolve(), shared_id() (+26 more)

### Community 122 - "StreamEvent"
Cohesion: 0.14
Nodes (8): Chat, ConversationSelection, StreamEvent, accepted, chunk, conversation, done, StreamFailure

### Community 123 - "task_insights.py"
Cohesion: 0.14
Nodes (16): read(), task_records(), activity_day(), completion_outcome(), deadline(), deadline_outcomes(), monday(), summarize() (+8 more)

### Community 131 - "routers/calendar.py"
Cohesion: 0.13
Nodes (10): set_baseline(), http_error(), invalid_query(), query(), Attendance, connect(), invalid(), report() (+2 more)

## Knowledge Gaps
- **181 isolated node(s):** `PackageDescription`, `offline`, `.body`, `.workspaceIndicator`, `.zone` (+176 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 507 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **69 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `View` connect `View` to `.sendMessage`, `WorkspaceSection`, `InitialSplitPosition`, `TrialEvent`, `MessageListView`, `ChatFormCard`, `ChatScreen`, `WorkTaskEditor`, `IconButtonBody`, `ComposerView`, `WorkTask`, `RoutineEditorTarget`, `Section`, `.stamp`, `WorkspaceDestination`, `WorkScreen`, `BreakTimerRow`, `.body`, `SwiftUI`, `ChatViewModel`, `ConversationRow`, `RowBody`, `.act`, `max_appApp`?**
  _High betweenness centrality (0.101) - this node is a cross-community bridge._
- **What connects `PackageDescription`, `offline`, `.body` to the rest of the system?**
  _181 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Expanded Max product scope baseline and locally implemented first milestone` be split into smaller, more focused modules?**
  _Cohesion score 0.1354679802955665 - nodes in this community are weakly interconnected._
- **Why does `SwiftUI` connect `SwiftUI` to `WorkspaceDestination`, `IconButtonBody`, `WorkScreen`, `MaxVortex`, `ComposerView`, `ConversationRow`, `WorkspaceSection`, `BreakTimerRow`, `RoutineEditorTarget`, `max_appApp`, `InitialSplitPosition`, `Spacing.swift`, `Constants`, `View`, `MessageListView`, `ChatScreen`, `WorkTaskEditor`, `.body`?**
  _High betweenness centrality (0.099) - this node is a cross-community bridge._
- **Should `Routine Agent Tool Schemas` be split into smaller, more focused modules?**
  _Cohesion score 0.06875 - nodes in this community are weakly interconnected._
- **Why does `ChatViewModel` connect `ChatViewModel` to `FetchStatus`, `.sendMessage`, `Conversation`, `MessageListView`, `APIError`, `ChatFormCard`, `ChatScreen`, `Foundation`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Should `chat.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13666666666666666 - nodes in this community are weakly interconnected._