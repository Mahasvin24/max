# Graph Report - max  (2026-11-12)

## Corpus Check
- 159 files · ~69,666 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 5, .example 3, .service 3)

## Summary
- 1651 nodes · 4249 edges · 114 communities (68 shown, 46 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 262 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `45831f5b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- RoutineStore
- Expanded Max product scope baseline and locally implemented first milestone
- routers/work.py
- Work Models and Transport
- ChatViewModel
- Routine Agent Tool Schemas
- WorkTests
- snapshot
- .streamMessage
- backend/README.md
- BreakTimerViewModel
- test_agent_memory.py
- Application Shell and Navigation
- recall
- test_routines.py
- main.py
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Logo Build and Design
- work_models.py
- Identifiable
- google_calendar.py
- notifications
- View
- _connection
- Composer and Surface Layout
- Logo Build and Design
- Logo Build and Design
- WorkspaceDestination
- stamp
- database/work.py
- Decodable
- Milestone 1: durable goals and tasks, locally verified and not deployed
- turns.py
- IconButtonBody
- Native Vortex Geometry
- Max logo: six black curved pinwheel arms arranged around an open center on white
- Chat Screen Composition
- PhoneAttendance
- BACKLOG.md
- Logo Build and Design
- list_records
- Logo Build and Design
- Graph Scope and Exclusions
- RoutineEditorTarget
- initialize
- Logo Build and Design
- bridge.mjs
- chat.py
- Browser Logo Animation
- Canonical Vortex SVG
- Logo Design References
- Dark Dock Icon
- Light Dock Icon
- Backend Secret Exclusion
- Local Checkpoint Exclusion
- Conversation Title Prompt
- Swift Build Exclusion
- Swift Package Manifest
- SidebarView
- database/routines.py
- .stamp
- llm.py
- RoutineTests
- View
- String
- APIError
- TrialConnection
- plans.py
- CodingKeys
- planning.py
- PROJECT_MEMORY.md
- SwiftUI
- Anthropic model/base URL, MAX_DATABASE and router configuration template
- View
- complete
- AGENTS.md
- Legacy GPT Max prompt: concise support with session-only memory
- Max personal trial
- DeploymentTests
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
- .messages
- Method
- RowButtonStyle
- PanelSectionHeader
- APIClient
- .act
- calendar_tools.py
- Spacing.swift
- APIClient.swift

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 119 edges
2. `stamp()` - 67 edges
3. `run_once()` - 44 edges
4. `snapshot()` - 42 edges
5. `WorkStore` - 38 edges
6. `RoutineTests` - 38 edges
7. `now_utc()` - 37 edges
8. `WorkInput` - 34 edges
9. `Milestone 1: durable goals and tasks, locally verified and not deployed` - 34 edges
10. `ChatViewModel` - 30 edges

## Surprising Connections (you probably didn't know these)
- `Responsive preview with reduced-motion support` --semantically_similar_to--> `Soft sidebar and deeper-black design foundation`  [INFERRED] [semantically similar]
  logo/styles.css → max-app/DESIGN.md
- `Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC` --semantically_similar_to--> `Goal navigation, All/Unassigned tasks, status/search and date-precise metadata`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → max-app/DESIGN.md
- `SQLite expiring context, long-term facts and dated episodic recall` --semantically_similar_to--> `Chat work provenance comes from actual submitted user message, never model-supplied source ID`  [INFERRED] [semantically similar]
  backend/README.md → docs/WORK_MILESTONE.md
- `BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries` --semantically_similar_to--> `Atomic Max check-ins messages and desktop notification outbox`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → backend/README.md
- `.body` --calls--> `MaxVortex`  [INFERRED]
  max-app/max-app/Shared/DesignSystem/LogoMark.swift → max-app/max-app/Shared/DesignSystem/MaxVortex.swift

## Import Cycles
- 2-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/night.py`
- 2-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/memory.py`
- 2-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/database/proactive.py`
- 2-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/routines.py`
- 2-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/routines.py -> backend/database/night.py`
- 3-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/calendar.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/calendar.py`
- 3-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/proactive.py -> backend/database/memory.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/night.py -> backend/database/memory.py`
- 4-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py -> backend/database/night.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py -> backend/database/memory.py`
- 5-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py -> backend/database/night.py -> backend/database/memory.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (114 total, 46 thin omitted)

### Community 0 - "RoutineStore"
Cohesion: 0.12
Nodes (7): RoutineAction, RoutinePersistence, .backend, .noticesKey, .queueKey, .body, RoutineStore

### Community 1 - "Expanded Max product scope baseline and locally implemented first milestone"
Cohesion: 0.11
Nodes (30): Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded, Google Calendar actual events and Max internal task blocks, Target daily loop separates assessment wakes from message delivery and supports optional morning/weekly reviews, Deferred planning states, wake arbitration, sync, pairing, location, retention, operations and trial criteria, Expanded Max product scope baseline and locally implemented first milestone (+22 more)

### Community 2 - "routers/work.py"
Cohesion: 0.25
Nodes (12): body(), decorate(), create_goal(), create_task(), execute(), goal_action(), goals(), history() (+4 more)

### Community 3 - "Work Models and Transport"
Cohesion: 0.07
Nodes (31): Filters, Work, WorkAction, WorkDate, WorkGoal, WorkPage, WorkScope, all (+23 more)

### Community 4 - "ChatViewModel"
Cohesion: 0.05
Nodes (30): Foundation, .body, MaxCommands, .body, ContentView, .body, ChatViewModel, FetchStatus (+22 more)

### Community 5 - "Routine Agent Tool Schemas"
Cohesion: 0.08
Nodes (40): Archive, CancelFollowUp, Forget, NightReminder, Remember, Reminder, SaveGroup, SaveHabit (+32 more)

### Community 6 - "WorkTests"
Cohesion: 0.27
Nodes (3): create(), update(), WorkTests

### Community 7 - "snapshot"
Cohesion: 0.18
Nodes (15): context(), execute(), decide(), commitments(), midnight(), remember(), save_group(), save_habit() (+7 more)

### Community 8 - ".streamMessage"
Cohesion: 0.18
Nodes (6): Chat, StreamEvent, chunk, conversation, done, StreamFailure

### Community 9 - "backend/README.md"
Cohesion: 0.17
Nodes (24): Historical raw Groq chunk streaming contract, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox, Bounded routine and wind-down deferrals with eligibility-checked fallback; model-outage generic heartbeats silent, Chat-first routine management; hidden retained manual UI, Flask backend operational and service contracts, Additive durable goals, linked/standalone tasks and atomic change history separate from routines/conversations, Persisted follow-ups distinct from recurring habits (+16 more)

### Community 10 - "BreakTimerViewModel"
Cohesion: 0.08
Nodes (7): BreakNotificationService, BreakTimerMenuBarScreen, .body, BreakTimerViewModel, BreakTimerRow, .body, .idleState

### Community 11 - "test_agent_memory.py"
Cohesion: 0.19
Nodes (7): fetch_conversation_previews(), list_all(), cancel_commitment(), history(), save_commitment(), run_once(), AgentTests

### Community 12 - "Application Shell and Navigation"
Cohesion: 0.18
Nodes (5): Coordinator, InitialSplitPosition, SplitPositionProbe, WorkspaceHeader, .body

### Community 13 - "recall"
Cohesion: 0.23
Nodes (9): active(), recall(), record_episode(), save(), note_interaction(), release(), now_utc(), inbound() (+1 more)

### Community 15 - "main.py"
Cohesion: 0.11
Nodes (12): read(), http_error(), invalid_query(), query(), callback(), connect(), invalid(), list_items() (+4 more)

### Community 17 - "Logo Build and Design"
Cohesion: 0.20
Nodes (18): Per-window chat ownership and streaming state, Soft sidebar and deeper-black design foundation, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft, Window-local keyboard shortcuts and persistent growing composer with explicit send state (+10 more)

### Community 18 - "work_models.py"
Cohesion: 0.08
Nodes (31): Fact, ReviewSettings, RoutineBaseline, Search, ActGoal, ActTask, EditGoal, EditTask (+23 more)

### Community 19 - "Identifiable"
Cohesion: 0.14
Nodes (21): APIClient, Day, .id, Event, Goal, Habit, Occurrence, Outcome (+13 more)

### Community 20 - "google_calendar.py"
Cohesion: 0.14
Nodes (18): confirmation(), execute(), connection(), event(), items(), store(), write_sync(), _access() (+10 more)

### Community 21 - "notifications"
Cohesion: 0.22
Nodes (6): snooze(), act(), claim_due(), decide(), notifications(), model()

### Community 22 - "View"
Cohesion: 0.15
Nodes (7): MessageListView, .body, .currentTurnIndex, ThinkingIndicator, .body, UserMessageView, .body

### Community 23 - "_connection"
Cohesion: 0.06
Nodes (38): schedule(), initialize(), initialize(), record_attendance(), _record_attendance(), _create_conversations_table(), delete(), exists() (+30 more)

### Community 24 - "Composer and Surface Layout"
Cohesion: 0.18
Nodes (5): ComposerView, .body, .canSend, SurfacePanel, .body

### Community 25 - "Logo Build and Design"
Cohesion: 0.29
Nodes (3): check, fs, path

### Community 26 - "Logo Build and Design"
Cohesion: 0.24
Nodes (5): render-dock-icons.sh script, pathData(), svg(), Native eye-break reminder, Mirrored macOS development guidance

### Community 27 - "WorkspaceDestination"
Cohesion: 0.13
Nodes (9): SidebarView, WorkspaceDestination, calendar, chat, connection, goals, plans, routine (+1 more)

### Community 28 - "stamp"
Cohesion: 0.14
Nodes (24): _enqueue(), followups(), route(), report_model_outage(), paused(), claim(), dates(), eligible() (+16 more)

### Community 29 - "database/work.py"
Cohesion: 0.37
Nodes (12): confirm(), act(), _association(), _create(), create_tasks(), _get(), _history(), now() (+4 more)

### Community 30 - "Decodable"
Cohesion: 0.12
Nodes (18): APIClient, Attendance, Block, CalendarState, Change, Draft, Entry, GoogleLink (+10 more)

### Community 31 - "Milestone 1: durable goals and tasks, locally verified and not deployed"
Cohesion: 0.16
Nodes (27): SQLite expiring context, long-term facts and dated episodic recall, Separate WhatsApp/app transcripts with shared understanding, Chat work provenance comes from actual submitted user message, never model-supplied source ID, Documented 72 backend tests, 36 Swift tests and successful macOS Xcode build, Background retains read/check-in allowlist and cannot call work mutations, Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC, Milestone 1: durable goals and tasks, locally verified and not deployed, list_goals, list_tasks, get_work_history, create_goal, create_tasks, update_goal, update_task, goal_action and task_action (+19 more)

### Community 33 - "IconButtonBody"
Cohesion: 0.33
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 36 - "Chat Screen Composition"
Cohesion: 0.12
Nodes (13): ChatScreen, .body, ErrorBanner, .body, .sendButton, EmptyChatView, .body, .brandArtwork (+5 more)

### Community 37 - "PhoneAttendance"
Cohesion: 0.10
Nodes (6): CoreLocation, MapKit, AppIconDelegate, Observation, PhoneAttendance, Venue

### Community 40 - "list_records"
Cohesion: 0.18
Nodes (8): execute(), create(), create(), history(), list_records(), reply(), text_stream(), WorkChatTests

### Community 41 - "Logo Build and Design"
Cohesion: 0.32
Nodes (4): Live swift-markdown-ui dependency, Apache License 2.0, OpenAI Apps SDK UI light token values, Enchanted composer adaptation

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 43 - "RoutineEditorTarget"
Cohesion: 0.14
Nodes (11): RoutineEditor, .body, .title, .valid, RoutineEditorTarget, group, habit, .id (+3 more)

### Community 44 - "initialize"
Cohesion: 0.14
Nodes (9): initialize(), initialize(), initialize(), initialize(), save_settings(), trace(), nightly(), timing() (+1 more)

### Community 45 - "Logo Build and Design"
Cohesion: 0.33
Nodes (4): Max application build target, MarkdownUI package product, Self-referencing Xcode workspace, Resolved Markdown dependency versions

### Community 46 - "bridge.mjs"
Cohesion: 0.15
Nodes (17): pino, qrcode-terminal, @whiskeysockets/baileys, bridge(), connect(), inbound, logger, tick() (+9 more)

### Community 47 - "chat.py"
Cohesion: 0.14
Nodes (13): local_model(), route_to_conversation(), route_with_laya(), delete_conversation(), fetch_conversation_history(), get_messages_for_conversation(), message_agent(), stream() (+5 more)

### Community 49 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 50 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

### Community 59 - "SidebarView"
Cohesion: 0.12
Nodes (8): ConversationRow, .displayTitle, .body, API, .baseURL, BreakTimer, Constants, MenuBar

### Community 60 - "database/routines.py"
Cohesion: 0.11
Nodes (4): confirmation(), _get_time(), run(), run_scheduled()

### Community 61 - ".stamp"
Cohesion: 0.15
Nodes (4): RoutineDate, .detail, AppFont, RoutineModelsTests

### Community 62 - "llm.py"
Cohesion: 0.10
Nodes (21): Facts, run(), complete(), create_title(), message(), stream(), dispatch(), record_usage() (+13 more)

### Community 63 - "RoutineTests"
Cohesion: 0.33
Nodes (3): list_for_conversation(), RoutineTests, interrupted()

### Community 64 - "View"
Cohesion: 0.22
Nodes (9): Page, calendar, connection, plans, TrialScreen, .body, .calendarRows, .connectionRows (+1 more)

### Community 65 - "String"
Cohesion: 0.20
Nodes (12): RoutineGroup, RoutineHabit, RoutineID, RoutineMemory, RoutineNightPlan, RoutineNightSession, RoutineNotice, RoutineOccurrence (+4 more)

### Community 66 - "APIError"
Cohesion: 0.13
Nodes (10): APIError, agentResponseFailed, connectionFailed, decodingFailed, encodingFailed, .errorDescription, invalidURL, requestFailed (+2 more)

### Community 67 - "TrialConnection"
Cohesion: 0.24
Nodes (4): .query, TrialConnection, .baseURL, Security

### Community 68 - "plans.py"
Cohesion: 0.13
Nodes (13): execute(), review_text(), save_settings(), get(), initialize(), list_plans(), mark_shown(), _plan() (+5 more)

### Community 69 - "CodingKeys"
Cohesion: 0.12
Nodes (15): CodingKeys, allDay, attendance, description, dueAt, dueDate, endsAt, goalId (+7 more)

### Community 70 - "planning.py"
Cohesion: 0.15
Nodes (13): PlanID, PlanRevision, Revision, Version, all_plans(), confirm_plan(), get_plan(), invalid() (+5 more)

### Community 71 - "PROJECT_MEMORY.md"
Cohesion: 0.26
Nodes (14): Backend work authorized on 2026-10-30, Chat-first routine management with hidden manual editor, Project decisions and invariants, Implemented durable goals, one-off tasks and atomic history shared by chat and macOS, Expanded goals/tasks/events/WhatsApp/iPhone target; first durable work milestone implemented, Foreground user evidence owns personal memory; no vector service or automatic consolidation, User-reported ~100k input tokens for three synthetic live acceptance turns; no per-request SDK totals, One persisted heartbeat and trigger-driven proactive Max (+6 more)

### Community 72 - "SwiftUI"
Cohesion: 0.10
Nodes (10): AppKit, Charts, CoreGraphics, MarkdownUI, FocusedValues, AssistantMessageView, .body, Theme (+2 more)

### Community 73 - "Anthropic model/base URL, MAX_DATABASE and router configuration template"
Cohesion: 0.19
Nodes (7): Anthropic model/base URL, MAX_DATABASE and router configuration template, Historical FastAPI bug notes and scratch-database verification, Claude Haiku 5.5 native Anthropic default, Flask HTTP and SSE through main.create_app and wsgi.application, Optional lazy Laya conversation router; Anthropic routing default and failure creates new chat, Optional Laya, Torch, Transformers, Hugging Face, safetensors and NumPy stack, Flask, Anthropic, Pydantic and python-dotenv runtime dependencies

### Community 74 - "View"
Cohesion: 0.23
Nodes (4): TrendsScreen, .body, MessageTextStyle, View

### Community 75 - "complete"
Cohesion: 0.20
Nodes (9): publish_app(), allowed(), claim(), complete(), publish_decision(), recent(), routed_delivery(), decide() (+1 more)

### Community 76 - "AGENTS.md"
Cohesion: 0.27
Nodes (6): Historical backend read-only ownership rule, Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Empty repository README

### Community 77 - "Legacy GPT Max prompt: concise support with session-only memory"
Cohesion: 0.33
Nodes (3): Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory

### Community 78 - "Max personal trial"
Cohesion: 0.29
Nodes (6): Max personal trial, Prepare the Droplet, Read Trends, Rehearse and cut over, Run a local rehearsal, Verify the live trial

### Community 95 - "Method"
Cohesion: 0.33
Nodes (6): Method, delete, get, patch, post, put

### Community 96 - "RowButtonStyle"
Cohesion: 0.27
Nodes (5): .body, RowBody, .background, .body, RowButtonStyle

### Community 98 - "APIClient"
Cohesion: 0.31
Nodes (3): APIClient, System, ChatTransportTests

### Community 99 - ".act"
Cohesion: 0.18
Nodes (6): max_appApp, MaxPhoneApp, .body, PhoneChat, PhoneRoutines, .body

### Community 100 - "calendar_tools.py"
Cohesion: 0.25
Nodes (4): EventCreate, EventTimes, Move, Range

## Knowledge Gaps
- **126 isolated node(s):** `Charts`, `.backend`, `.noticesKey`, `.queueKey`, `CoreGraphics` (+121 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 395 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Foundation` connect `ChatViewModel` to `String`, `APIError`, `Work Models and Transport`, `TrialConnection`, `SwiftUI`, `APIClient.swift`, `Identifiable`, `SidebarView`, `Decodable`?**
  _High betweenness centrality (0.282) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `run_once()` (e.g. with `run()` and `dispatch()`) actually correct?**
  _`run_once()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Charts`, `.backend`, `.noticesKey` to the rest of the system?**
  _126 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `RoutineStore` be split into smaller, more focused modules?**
  _Cohesion score 0.12436974789915967 - nodes in this community are weakly interconnected._
- **Why does `SwiftUI` connect `SwiftUI` to `RowButtonStyle`, `IconButtonBody`, `Native Vortex Geometry`, `.act`, `Chat Screen Composition`, `Work Models and Transport`, `PanelSectionHeader`, `WorkspaceDestination`, `Spacing.swift`, `BreakTimerViewModel`, `RoutineEditorTarget`, `Application Shell and Navigation`, `View`, `View`, `Composer and Surface Layout`, `SidebarView`?**
  _High betweenness centrality (0.172) - this node is a cross-community bridge._
- **Should `Expanded Max product scope baseline and locally implemented first milestone` be split into smaller, more focused modules?**
  _Cohesion score 0.11491935483870967 - nodes in this community are weakly interconnected._
- **Why does `_connection()` connect `_connection` to `plans.py`, `Routine Agent Tool Schemas`, `WorkTests`, `snapshot`, `list_records`, `test_agent_memory.py`, `complete`, `stamp`, `recall`, `initialize`, `main.py`, `test_routines.py`, `google_calendar.py`, `notifications`, `database/routines.py`, `database/work.py`, `llm.py`, `RoutineTests`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._