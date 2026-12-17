# Graph Report - max  (2026-12-17)

## Corpus Check
- 170 files · ~70,995 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 5, .example 3, .service 3)

## Summary
- 1817 nodes · 4314 edges · 231 communities (75 shown, 156 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 287 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `621b2a86`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Expanded Max product scope baseline and locally implemented first milestone
- WorkPage
- .sendMessage
- json
- chat_forms.py
- CalendarScreen
- backend/README.md
- PhoneAttendance
- work/work.py
- InitialSplitPosition
- telegram_bridge.py
- worker.py
- stamp
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Logo Build and Design
- Max tool reference
- WorkGoal
- CodingKeys
- ChatFormCard
- ChatScreen
- max-app/AGENT.md
- stream
- WorkTaskEditor
- ChatViewModel
- Decodable
- Milestone 1: durable goals and tasks, locally verified and not deployed
- turns.py
- IconButtonBody
- MaxVortex
- Max logo: six black curved pinwheel arms arranged around an open center on white
- MessageListView
- Decodable
- DataScreen
- WorkTask
- tool_registry.py
- Graph Scope and Exclusions
- pydantic
- APIError
- Constants
- Browser Logo Animation
- Canonical Vortex SVG
- Logo Design References
- Dark Dock Icon
- Light Dock Icon
- Backend Secret Exclusion
- Local Checkpoint Exclusion
- Foundation
- Swift Build Exclusion
- Swift Package Manifest
- llm.py
- CalendarScreen
- Trial
- WorkspaceDestination
- WorkScreen
- AGENTS.md
- _connection
- routers/work.py
- PROJECT_MEMORY.md
- work/work.py
- logo/README.md
- CalendarTrendsView
- TrialConnection
- Legacy GPT Max prompt: concise support with session-only memory
- Hosted Max operations
- APIClient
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
- ComposerView
- Anthropic model/base URL, MAX_DATABASE and router configuration template
- SwiftUI
- build.cjs
- ContentView
- EventTimes
- PhoneNotificationDelegate
- TaskCreate
- Max application build target
- memory_tools.py
- View
- messages.py
- AppIconDelegate
- .streamMessage
- CodingKeys
- plan_tools.py
- BACKLOG.md
- cutover-host.sh
- update-droplet.sh
- Max cleanup and release decisions
- Spacing.swift
- clean-cutover.sh
- data.py
- .body
- MaxPhoneApp.swift
- WorkInput
- text_stream
- PanelSectionHeader
- PhoneAttendance.swift
- LogoMark
- .request
- ChatTransportTests
- TaskID
- Method
- PhoneChat

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 127 edges
2. `WorkInput` - 59 edges
3. `CalendarScreen` - 48 edges
4. `stamp()` - 44 edges
5. `Max tool reference` - 38 edges
6. `WorkStore` - 38 edges
7. `Milestone 1: durable goals and tasks, locally verified and not deployed` - 34 edges
8. `ChatFormCard` - 31 edges
9. `now_utc()` - 31 edges
10. `ChatViewModel` - 30 edges

## Surprising Connections (you probably didn't know these)
- ``create_calendar_event`` --references--> `EventCreate`  [INFERRED]
  docs/TOOLS.md → backend/features/calendar/calendar_tools.py
- ``get_calendar_trends`` --references--> `WorkInput`  [INFERRED]
  docs/TOOLS.md → backend/features/work/work_models.py
- ``get_progress`` --references--> `WorkInput`  [INFERRED]
  docs/TOOLS.md → backend/features/work/work_models.py
- ``create_goal`` --references--> `create_goal()`  [INFERRED]
  docs/TOOLS.md → backend/routers/work.py
- ``create_tasks`` --references--> `TaskBatch`  [INFERRED]
  docs/TOOLS.md → backend/features/work/work_models.py

## Import Cycles
- 2-file cycle: `backend/agent/llm.py -> backend/features/chat/consolidation.py -> backend/agent/llm.py`
- 2-file cycle: `backend/agent/tool_reference.py -> backend/agent/tool_registry.py -> backend/agent/tool_reference.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (231 total, 156 thin omitted)

### Community 1 - "Expanded Max product scope baseline and locally implemented first milestone"
Cohesion: 0.11
Nodes (30): Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded, Google Calendar actual events and Max internal task blocks, Target daily loop separates assessment wakes from message delivery and supports optional morning/weekly reviews, Deferred planning states, wake arbitration, sync, pairing, location, retention, operations and trial criteria, Expanded Max product scope baseline and locally implemented first milestone (+22 more)

### Community 3 - "WorkPage"
Cohesion: 0.16
Nodes (9): WorkPage, WorkStore, .canLoadMore, .currentQueryLoaded, .error, .visibleTasks, goal(), task() (+1 more)

### Community 6 - "json"
Cohesion: 0.14
Nodes (18): connection(), event(), store(), confirmation(), execute(), write_sync(), _access(), authorization_url() (+10 more)

### Community 7 - "chat_forms.py"
Cohesion: 0.21
Nodes (17): EventCreate, active(), _active(), attach(), CalendarUnavailable, _complete(), _create_local(), discard() (+9 more)

### Community 8 - "CalendarScreen"
Cohesion: 0.13
Nodes (13): TrialPlan, CalendarScreen, .body, .connectionRows, .currentWeek, .desktopIntegrations, .desktopPlans, .planRows (+5 more)

### Community 9 - "backend/README.md"
Cohesion: 0.17
Nodes (24): Historical raw Groq chunk streaming contract, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox, Bounded routine and wind-down deferrals with eligibility-checked fallback; model-outage generic heartbeats silent, Chat-first routine management; hidden retained manual UI, Flask backend operational and service contracts, Additive durable goals, linked/standalone tasks and atomic change history separate from routines/conversations, Persisted follow-ups distinct from recurring habits (+16 more)

### Community 10 - "PhoneAttendance"
Cohesion: 0.28
Nodes (4): Attendance, Observation, PhoneAttendance, Venue

### Community 11 - "work/work.py"
Cohesion: 0.11
Nodes (24): autonomous_update(), GoalAction, HistoryQuery, ReportedTime, TaskAction, TaskBatch, TaskPatch, TaskSubmission (+16 more)

### Community 12 - "InitialSplitPosition"
Cohesion: 0.16
Nodes (6): AppKit, Coordinator, InitialSplitPosition, SplitPositionProbe, WorkspaceHeader, .body

### Community 13 - "telegram_bridge.py"
Cohesion: 0.09
Nodes (21): complete(), record_usage(), reported_usage(), run_tools(), malformed_tool_error(), next_turn(), resolve(), stream() (+13 more)

### Community 15 - "stamp"
Cohesion: 0.08
Nodes (45): claim(), route(), set_channel_status(), valid_for_delivery(), initialize(), midnight(), now_utc(), quiet() (+37 more)

### Community 17 - "Logo Build and Design"
Cohesion: 0.20
Nodes (18): Per-window chat ownership and streaming state, Soft sidebar and deeper-black design foundation, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft, Window-local keyboard shortcuts and persistent growing composer with explicit send state (+10 more)

### Community 18 - "Max tool reference"
Cohesion: 0.09
Nodes (23): Search, Decision, Range, Snooze, Wake, WakeID, EditGoal, TaskTrends (+15 more)

### Community 20 - "WorkGoal"
Cohesion: 0.13
Nodes (14): APIClient, CreatedTasks, TaskBatch, Work, WorkAction, WorkGoal, WorkScope, all (+6 more)

### Community 21 - "CodingKeys"
Cohesion: 0.09
Nodes (21): CodingKeys, allDay, area, attendance, description, dueAt, dueDate, endsAt (+13 more)

### Community 24 - "ChatFormCard"
Cohesion: 0.06
Nodes (37): ChatFormCard, .body, .dayFormatter, .editable, .eventFields, .fields, .goalFields, .item (+29 more)

### Community 25 - "ChatScreen"
Cohesion: 0.19
Nodes (6): ChatScreen, .body, ErrorBanner, .body, EmptyChatView, .body

### Community 26 - "max-app/AGENT.md"
Cohesion: 0.24
Nodes (5): render-dock-icons.sh script, pathData(), svg(), Native eye-break reminder, Mirrored macOS development guidance

### Community 27 - "stream"
Cohesion: 0.12
Nodes (22): dispatch(), recent_history(), Checkpoint, run(), budget_history(), checkpoint_context(), for_agent(), forget() (+14 more)

### Community 28 - "WorkTaskEditor"
Cohesion: 0.12
Nodes (11): Deadline, .dayFormatter, Precision, day, .id, none, time, WorkTaskEditor (+3 more)

### Community 29 - "ChatViewModel"
Cohesion: 0.19
Nodes (3): .body, ChatViewModel, .body

### Community 30 - "Decodable"
Cohesion: 0.24
Nodes (13): Area, .id, Deadline, .total, Event, .displayTitle, Goal, TaskInsights (+5 more)

### Community 31 - "Milestone 1: durable goals and tasks, locally verified and not deployed"
Cohesion: 0.16
Nodes (27): SQLite expiring context, long-term facts and dated episodic recall, Separate WhatsApp/app transcripts with shared understanding, Chat work provenance comes from actual submitted user message, never model-supplied source ID, Documented 72 backend tests, 36 Swift tests and successful macOS Xcode build, Background retains read/check-in allowlist and cannot call work mutations, Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC, Milestone 1: durable goals and tasks, locally verified and not deployed, list_goals, list_tasks, get_work_history, create_goal, create_tasks, update_goal, update_task, goal_action and task_action (+19 more)

### Community 33 - "IconButtonBody"
Cohesion: 0.33
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 36 - "MessageListView"
Cohesion: 0.22
Nodes (5): TimelineScrollMetrics, MessageListView, .body, ThinkingIndicator, .body

### Community 37 - "Decodable"
Cohesion: 0.27
Nodes (11): Block, CalendarState, Change, Draft, Entry, TelegramState, TrialHealth, TrialItems (+3 more)

### Community 39 - "DataScreen"
Cohesion: 0.23
Nodes (12): Archive, ClearRequest, ClearResult, ClearWorkRequest, DataScreen, .body, Memory, Overview (+4 more)

### Community 40 - "WorkTask"
Cohesion: 0.23
Nodes (7): WorkDate, WorkTask, .displayTitle, .body, EditorRequest, PhoneWork, .body

### Community 41 - "tool_registry.py"
Cohesion: 0.16
Nodes (10): stream(), write_reference(), catalog(), initial(), pick(), SearchTools, tokens(), Tool (+2 more)

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 44 - "pydantic"
Cohesion: 0.17
Nodes (9): EventFields, FormInput, GoalFields, TaskFields, Message, MessageResponse, `show_event_form`, `show_goal_form` (+1 more)

### Community 46 - "APIError"
Cohesion: 0.14
Nodes (11): APIError, agentResponseFailed, connectionFailed, decodingFailed, encodingFailed, .errorDescription, invalidURL, requestFailed (+3 more)

### Community 47 - "Constants"
Cohesion: 0.29
Nodes (4): API, .baseURL, Constants, MenuBar

### Community 49 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 50 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

### Community 56 - "Foundation"
Cohesion: 0.15
Nodes (10): CoreGraphics, Foundation, ImageIO, TestFailure, disconnected, timedOut, MaxChatState, Observation (+2 more)

### Community 60 - "llm.py"
Cohesion: 0.08
Nodes (6): text_content(), get(), _plan(), Message, invalid(), reply()

### Community 62 - "CalendarScreen"
Cohesion: 0.13
Nodes (7): TrialEvent, .listID, .agendaDays, .calendarRows, .desktopCalendar, .undatedEvents, MaxDate

### Community 63 - "Trial"
Cohesion: 0.25
Nodes (3): GoogleLink, Trial, Version

### Community 64 - "WorkspaceDestination"
Cohesion: 0.16
Nodes (10): SidebarView, .body, .destinations, WorkspaceDestination, calendar, chat, goals, settings (+2 more)

### Community 66 - "WorkScreen"
Cohesion: 0.13
Nodes (11): EditorRequest, WorkScreen, .body, .emptyTitle, .goalList, .taskList, WorkTaskRow, RowBody (+3 more)

### Community 67 - "AGENTS.md"
Cohesion: 0.27
Nodes (6): Historical backend read-only ownership rule, Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Empty repository README

### Community 68 - "_connection"
Cohesion: 0.07
Nodes (30): attach_message(), channel_status(), confirm(), initialize(), preference(), publish_wake(), save_settings(), _connection() (+22 more)

### Community 70 - "routers/work.py"
Cohesion: 0.05
Nodes (49): execute(), list_plans(), save(), StalePlan, report(), activity_day(), completion_outcome(), deadline() (+41 more)

### Community 71 - "PROJECT_MEMORY.md"
Cohesion: 0.26
Nodes (14): Backend work authorized on 2026-10-30, Chat-first routine management with hidden manual editor, Project decisions and invariants, Implemented durable goals, one-off tasks and atomic history shared by chat and macOS, Expanded goals/tasks/events/WhatsApp/iPhone target; first durable work milestone implemented, Foreground user evidence owns personal memory; no vector service or automatic consolidation, User-reported ~100k input tokens for three synthetic live acceptance turns; no per-request SDK totals, One persisted heartbeat and trigger-driven proactive Max (+6 more)

### Community 72 - "work/work.py"
Cohesion: 0.07
Nodes (31): message(), confirm(), resolve(), create(), list_for_conversation(), act(), _association(), create() (+23 more)

### Community 75 - "CalendarTrendsView"
Cohesion: 0.36
Nodes (5): .calendarTrendsSheet, CalendarTrendsView, .body, Report, Week

### Community 76 - "TrialConnection"
Cohesion: 0.32
Nodes (4): .query, TrialConnection, .baseURL, Security

### Community 77 - "Legacy GPT Max prompt: concise support with session-only memory"
Cohesion: 0.33
Nodes (3): Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory

### Community 78 - "Hosted Max operations"
Cohesion: 0.25
Nodes (6): After activation, Fresh hosted cutover, Hosted Max operations, Rehearse a release, Restore, Services and logs

### Community 79 - "APIClient"
Cohesion: 0.18
Nodes (5): Trends, APIClient, EmptyBody, GenerationCache, StringProtocol

### Community 94 - "Component provenance headers"
Cohesion: 0.32
Nodes (4): Live swift-markdown-ui dependency, Apache License 2.0, OpenAI Apps SDK UI light token values, Enchanted composer adaptation

### Community 95 - "ComposerView"
Cohesion: 0.18
Nodes (5): ComposerView, .body, .canSend, SurfacePanel, .body

### Community 96 - "Anthropic model/base URL, MAX_DATABASE and router configuration template"
Cohesion: 0.19
Nodes (7): Anthropic model/base URL, MAX_DATABASE and router configuration template, Historical FastAPI bug notes and scratch-database verification, Claude Haiku 5.5 native Anthropic default, Flask HTTP and SSE through main.create_app and wsgi.application, Optional lazy Laya conversation router; Anthropic routing default and failure creates new chat, Optional Laya, Torch, Transformers, Hugging Face, safetensors and NumPy stack, Flask, Anthropic, Pydantic and python-dotenv runtime dependencies

### Community 97 - "SwiftUI"
Cohesion: 0.12
Nodes (8): Charts, MarkdownUI, AssistantMessageView, .body, Theme, UserMessageView, .body, SwiftUI

### Community 98 - "build.cjs"
Cohesion: 0.29
Nodes (3): check, fs, path

### Community 101 - "ContentView"
Cohesion: 0.17
Nodes (6): max_appApp, .body, FocusedValues, MaxCommands, .body, ContentView

### Community 102 - "EventTimes"
Cohesion: 0.17
Nodes (7): EventTimes, Move, Range, WorkBlockMove, `list_calendar`, `move_work_block`, `propose_calendar_move`

### Community 104 - "TaskCreate"
Cohesion: 0.20
Nodes (3): DeadlineInput, TaskCreate, TaskInput

### Community 108 - "Max application build target"
Cohesion: 0.33
Nodes (4): Max application build target, MarkdownUI package product, Self-referencing Xcode workspace, Resolved Markdown dependency versions

### Community 109 - "memory_tools.py"
Cohesion: 0.20
Nodes (5): Message, Forget, Remember, `forget_context`, `remember_context`

### Community 112 - "View"
Cohesion: 0.10
Nodes (18): .pageContent, Section, data, integrations, SettingsScreen, .body, .sectionPicker, TrendsScreen (+10 more)

### Community 114 - "messages.py"
Cohesion: 0.09
Nodes (13): _get_time(), create_tables(), initialize(), _create_conversations_table(), ensure_shared(), initialize_shared(), shared_id(), _create_messages_table() (+5 more)

### Community 118 - ".streamMessage"
Cohesion: 0.17
Nodes (7): Chat, StreamEvent, accepted, chunk, done, StreamFailure, SystemIdentity

### Community 119 - "CodingKeys"
Cohesion: 0.20
Nodes (9): CodingKeys, area, dueAt, dueDate, goalId, notes, softDueAt, softDueDate (+1 more)

### Community 120 - "plan_tools.py"
Cohesion: 0.22
Nodes (7): confirmation(), PlanID, PlanRevision, review_text(), mark_shown(), `revise_plan`, `show_plan`

### Community 126 - "Max cleanup and release decisions"
Cohesion: 0.50
Nodes (3): Max cleanup and release decisions, Research applied, Verification

### Community 131 - "data.py"
Cohesion: 0.16
Nodes (12): active(), cancel(), clear(), preview(), archive(), cancel(), clear_archive(), clear_work() (+4 more)

### Community 132 - ".body"
Cohesion: 0.25
Nodes (4): Acknowledgment, MaxNotifications, MaxPhoneApp, .body

### Community 137 - "MaxPhoneApp.swift"
Cohesion: 0.33
Nodes (3): Notification.Name, UIKit, UserNotifications

### Community 142 - "WorkInput"
Cohesion: 0.15
Nodes (16): Baseline, Draft, GoalChange, Revision, TaskChange, Version, WorkBlock, Fact (+8 more)

### Community 222 - "LogoMark"
Cohesion: 0.38
Nodes (5): .sendButton, LogoMark, .body, LogoSpinner, .body

### Community 225 - "TaskID"
Cohesion: 0.33
Nodes (4): TaskID, TaskTime, `find_task_time`, `get_task`

### Community 226 - "Method"
Cohesion: 0.33
Nodes (6): Method, delete, get, patch, post, put

### Community 227 - "PhoneChat"
Cohesion: 0.50
Nodes (3): PhoneChat, .composer, .transcript

## Knowledge Gaps
- **145 isolated node(s):** `.body`, `.sectionPicker`, `.body`, `.body`, `.body` (+140 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 521 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **156 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ChatViewModel` connect `ChatViewModel` to `PhoneChat`, `.sendMessage`, `ContentView`, `MessageListView`, `APIError`, `Foundation`, `ChatScreen`, `ChatFormCard`?**
  _High betweenness centrality (0.139) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `WorkInput` (e.g. with ``get_calendar_trends`` and ``get_progress``) actually correct?**
  _`WorkInput` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `.body`, `.sectionPicker`, `.body` to the rest of the system?**
  _145 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Expanded Max product scope baseline and locally implemented first milestone` be split into smaller, more focused modules?**
  _Cohesion score 0.11491935483870967 - nodes in this community are weakly interconnected._
- **Why does `View` connect `View` to `CalendarScreen`, `InitialSplitPosition`, `ChatFormCard`, `ChatScreen`, `WorkTaskEditor`, `IconButtonBody`, `MessageListView`, `DataScreen`, `WorkTask`, `CalendarScreen`, `WorkspaceDestination`, `WorkScreen`, `CalendarTrendsView`, `PanelSectionHeader`, `LogoMark`, `ComposerView`, `SwiftUI`, `PhoneChat`, `ContentView`?**
  _High betweenness centrality (0.099) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `CalendarScreen` (e.g. with `.body` and `.body`) actually correct?**
  _`CalendarScreen` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.14193548387096774 - nodes in this community are weakly interconnected._