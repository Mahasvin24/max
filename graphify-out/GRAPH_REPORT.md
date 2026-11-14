# Graph Report - max  (2026-11-13)

## Corpus Check
- 171 files · ~81,214 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 5, .example 3, .service 3)

## Summary
- 1878 nodes · 5056 edges · 127 communities (77 shown, 50 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 319 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c71cf152`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- RoutineStore
- Expanded Max product scope baseline and locally implemented first milestone
- channels.py
- Work Models and Transport
- .sendMessage
- Routine Agent Tool Schemas
- database/work.py
- View
- TrialScreen
- backend/README.md
- BreakTimerViewModel
- run_once
- InitialSplitPosition
- .body
- llm.py
- telegram_bridge.py
- Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim
- Logo Build and Design
- work_models.py
- execute
- _connection
- CodingKeys
- MessageListView
- wakeups.py
- ChatFormCard
- RoutineTests
- build.cjs
- Section
- stamp
- snapshot
- Identifiable
- Milestone 1: durable goals and tasks, locally verified and not deployed
- turns.py
- IconButtonBody
- MaxVortex
- Max logo: six black curved pinwheel arms arranged around an open center on white
- Chat Screen Composition
- PhoneAttendance
- Outcome
- APIError
- TrialConnection
- ChatScreen
- Graph Scope and Exclusions
- RoutineEditorTarget
- notifications
- .body
- routers/work.py
- .messages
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
- database/routines.py
- .stamp
- llm.py
- Decodable
- WorkspaceDestination
- String
- inset-dock-icon.swift
- Spacing.swift
- recall
- ComposerView
- planning.py
- PROJECT_MEMORY.md
- WorkTests
- Anthropic model/base URL, MAX_DATABASE and router configuration template
- Conversation
- .request
- Foundation
- Legacy GPT Max prompt: concise support with session-only memory
- Max personal trial
- .streamMessage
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
- SwiftUI
- APIClient
- ChatViewModel
- chat_forms.py
- conversations.py
- main.py
- create_app
- TrendsReport
- _connection
- .act
- View
- CodingKeys
- create
- update-droplet.sh
- plan_tools.py

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 132 edges
2. `stamp()` - 75 edges
3. `TrialScreen` - 47 edges
4. `run_once()` - 47 edges
5. `now_utc()` - 44 edges
6. `snapshot()` - 43 edges
7. `WorkInput` - 40 edges
8. `WorkStore` - 38 edges
9. `RoutineTests` - 38 edges
10. `ChatViewModel` - 37 edges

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
- 2-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/night.py`
- 2-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/database/proactive.py`
- 2-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/memory.py`
- 2-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/routines.py`
- 2-file cycle: `backend/database/wakeups.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py`
- 2-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/night.py`
- 2-file cycle: `backend/database/__init__.py -> backend/database/messages.py -> backend/database/__init__.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/routines.py -> backend/database/night.py`
- 3-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py -> backend/database/routines.py`
- 3-file cycle: `backend/database/calendar.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/calendar.py`
- 3-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/proactive.py`
- 3-file cycle: `backend/database/__init__.py -> backend/database/tables.py -> backend/database/messages.py -> backend/database/__init__.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/proactive.py -> backend/database/memory.py`
- 4-file cycle: `backend/database/__init__.py -> backend/database/messages.py -> backend/database/chat_forms.py -> backend/database/routines.py -> backend/database/__init__.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/night.py -> backend/database/memory.py`
- 4-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py -> backend/database/night.py`
- 4-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/services/outreach_policy.py -> backend/database/wakeups.py -> backend/database/proactive.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (127 total, 50 thin omitted)

### Community 0 - "RoutineStore"
Cohesion: 0.13
Nodes (6): RoutineAction, RoutinePersistence, .backend, .noticesKey, .queueKey, RoutineStore

### Community 1 - "Expanded Max product scope baseline and locally implemented first milestone"
Cohesion: 0.14
Nodes (27): Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded, Google Calendar actual events and Max internal task blocks, Target daily loop separates assessment wakes from message delivery and supports optional morning/weekly reviews, Deferred planning states, wake arbitration, sync, pairing, location, retention, operations and trial criteria, Expanded Max product scope baseline and locally implemented first milestone (+19 more)

### Community 2 - "channels.py"
Cohesion: 0.12
Nodes (15): EventFields, FormInput, GoalFields, HabitFields, TaskFields, fetch_conversation_history(), get_messages_for_conversation(), message_agent() (+7 more)

### Community 3 - "Work Models and Transport"
Cohesion: 0.08
Nodes (25): Work, WorkAction, WorkDate, WorkGoal, WorkPage, WorkScope, all, goal (+17 more)

### Community 4 - ".sendMessage"
Cohesion: 0.19
Nodes (5): ChatViewModelTests, TestFailure, disconnected, timedOut, TestStream

### Community 5 - "Routine Agent Tool Schemas"
Cohesion: 0.07
Nodes (42): Archive, CancelFollowUp, Forget, NightReminder, Remember, Reminder, RoutineLookup, SaveGroup (+34 more)

### Community 6 - "database/work.py"
Cohesion: 0.23
Nodes (16): confirm(), StalePlan, act(), _association(), _create(), create_tasks(), _get(), _history() (+8 more)

### Community 7 - "View"
Cohesion: 0.11
Nodes (13): SettingsScreen, .body, .sectionPicker, .desktopIntegrations, .desktopPlans, MessageTextStyle, View, WorkspaceNotice (+5 more)

### Community 8 - "TrialScreen"
Cohesion: 0.23
Nodes (9): TrialEvent, .listID, TrialScreen, .agendaDays, .calendarRows, .currentWeek, .desktopCalendar, .undatedEvents (+1 more)

### Community 9 - "backend/README.md"
Cohesion: 0.15
Nodes (25): Historical raw Groq chunk streaming contract, Historical FastAPI bug notes and scratch-database verification, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox, Bounded routine and wind-down deferrals with eligibility-checked fallback; model-outage generic heartbeats silent, Chat-first routine management; hidden retained manual UI, Flask backend operational and service contracts, Additive durable goals, linked/standalone tasks and atomic change history separate from routines/conversations (+17 more)

### Community 10 - "BreakTimerViewModel"
Cohesion: 0.05
Nodes (14): max_appApp, .body, FocusedValues, MaxCommands, .body, BreakNotificationService, BreakTimerMenuBarScreen, .body (+6 more)

### Community 11 - "run_once"
Cohesion: 0.19
Nodes (7): cancel_commitment(), history(), save_commitment(), run_once(), decide(), dispatch(), AgentTests

### Community 12 - "InitialSplitPosition"
Cohesion: 0.24
Nodes (3): Coordinator, InitialSplitPosition, SplitPositionProbe

### Community 13 - ".body"
Cohesion: 0.12
Nodes (9): ConversationRow, .body, .displayTitle, .body, API, .baseURL, BreakTimer, Constants (+1 more)

### Community 14 - "llm.py"
Cohesion: 0.13
Nodes (5): message(), chat_tools(), PromptBudgetTests, reply(), text_stream()

### Community 15 - "telegram_bridge.py"
Cohesion: 0.13
Nodes (12): Range, Wake, WakeID, bridge(), deliver(), main(), pair(), private_message() (+4 more)

### Community 17 - "Logo Build and Design"
Cohesion: 0.20
Nodes (18): Per-window chat ownership and streaming state, Soft sidebar and deeper-black design foundation, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft, Window-local keyboard shortcuts and persistent growing composer with explicit send state (+10 more)

### Community 18 - "work_models.py"
Cohesion: 0.13
Nodes (14): ActGoal, ActTask, EditGoal, EditTask, GoalList, TaskBatch, DeadlineInput, GoalAction (+6 more)

### Community 19 - "execute"
Cohesion: 0.20
Nodes (10): execute(), save_settings(), get(), list_plans(), _plan(), save(), _add_legacy_windows(), report() (+2 more)

### Community 20 - "_connection"
Cohesion: 0.09
Nodes (30): confirmation(), execute(), connection(), event(), initialize(), record_attendance(), _record_attendance(), store() (+22 more)

### Community 21 - "CodingKeys"
Cohesion: 0.12
Nodes (15): CodingKeys, allDay, attendance, description, dueAt, dueDate, endsAt, goalId (+7 more)

### Community 22 - "MessageListView"
Cohesion: 0.15
Nodes (7): MessageListView, .body, .currentTurnIndex, ThinkingIndicator, .body, UserMessageView, .body

### Community 23 - "wakeups.py"
Cohesion: 0.18
Nodes (19): system_wakes(), items(), settings(), cancel(), delivery_started(), delivery_status(), details(), event_timing() (+11 more)

### Community 24 - "ChatFormCard"
Cohesion: 0.16
Nodes (16): ChatFormCard, .body, .clockDate, .clockFormatter, .dayFormatter, .editable, .eventFields, .fields (+8 more)

### Community 25 - "RoutineTests"
Cohesion: 0.25
Nodes (3): midnight(), RoutineTests, interrupted()

### Community 26 - "build.cjs"
Cohesion: 0.06
Nodes (20): Historical backend backlog: CWD paths, response model and dotenv, Offscreen menu bar rendering cannot verify AppKit controls, check, fs, path, Vortex motion and actual-size preview, Approved six-arm vortex identity, render-dock-icons.sh script (+12 more)

### Community 27 - "Section"
Cohesion: 0.16
Nodes (10): Section, integrations, trends, .canvas, .body, .connectionRows, .pageContent, .planRows (+2 more)

### Community 28 - "stamp"
Cohesion: 0.13
Nodes (24): execute(), publish_app(), record_episode(), allowed(), claim(), commitments(), complete(), initialize() (+16 more)

### Community 29 - "snapshot"
Cohesion: 0.10
Nodes (29): context(), execute(), active(), initialize(), claim(), dates(), decide(), eligible() (+21 more)

### Community 30 - "Identifiable"
Cohesion: 0.31
Nodes (9): Day, .id, Event, Goal, Habit, Occurrence, TaskState, Week (+1 more)

### Community 31 - "Milestone 1: durable goals and tasks, locally verified and not deployed"
Cohesion: 0.15
Nodes (30): Suggestions remain conversation until agreement; query service before duplicate/edit; claim success only after tool success, Chat work provenance comes from actual submitted user message, never model-supplied source ID, BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries, Documented 72 backend tests, 36 Swift tests and successful macOS Xcode build, Background retains read/check-in allowlist and cannot call work mutations, Goal open/completed task totals are counts rather than estimated goal achievement, Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC, Milestone 1: durable goals and tasks, locally verified and not deployed (+22 more)

### Community 33 - "IconButtonBody"
Cohesion: 0.33
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 36 - "Chat Screen Composition"
Cohesion: 0.20
Nodes (9): .sendButton, EmptyChatView, .body, .brandArtwork, .content, LogoMark, .body, LogoSpinner (+1 more)

### Community 37 - "PhoneAttendance"
Cohesion: 0.09
Nodes (9): CoreLocation, MapKit, AppIconDelegate, MaxPhoneApp, .body, PhoneChat, Observation, PhoneAttendance (+1 more)

### Community 38 - "Outcome"
Cohesion: 0.14
Nodes (13): Outcome, archived, completed, cutoffElapsed, .label, legacySkip, skipped, unknown (+5 more)

### Community 39 - "APIError"
Cohesion: 0.14
Nodes (10): APIError, agentResponseFailed, connectionFailed, decodingFailed, encodingFailed, .errorDescription, invalidURL, requestFailed (+2 more)

### Community 40 - "TrialConnection"
Cohesion: 0.27
Nodes (3): .query, TrialConnection, .baseURL

### Community 41 - "ChatScreen"
Cohesion: 0.28
Nodes (4): ChatScreen, .body, ErrorBanner, .body

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 43 - "RoutineEditorTarget"
Cohesion: 0.09
Nodes (13): RoutineEditor, .body, .title, .valid, RoutineEditorTarget, group, habit, .id (+5 more)

### Community 44 - "notifications"
Cohesion: 0.16
Nodes (12): paused(), notice(), ordinary_paused(), notice_relevant(), act(), claim_due(), decide(), eligible() (+4 more)

### Community 45 - ".body"
Cohesion: 0.21
Nodes (4): ContentView, .body, WorkspaceNavigation, .body

### Community 46 - "routers/work.py"
Cohesion: 0.25
Nodes (12): body(), decorate(), create_goal(), create_task(), execute(), goal_action(), goals(), history() (+4 more)

### Community 49 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 50 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

### Community 60 - "database/routines.py"
Cohesion: 0.13
Nodes (6): settings(), search_transcript(), settings(), run(), run_scheduled(), run_scheduler()

### Community 61 - ".stamp"
Cohesion: 0.18
Nodes (3): RoutineDate, .detail, RoutineModelsTests

### Community 62 - "llm.py"
Cohesion: 0.07
Nodes (26): Facts, run(), complete(), create_title(), stream(), dispatch(), recent_history(), record_usage() (+18 more)

### Community 63 - "Decodable"
Cohesion: 0.26
Nodes (10): Block, CalendarState, Change, Draft, Entry, TelegramState, TrialHealth, TrialItems (+2 more)

### Community 64 - "WorkspaceDestination"
Cohesion: 0.12
Nodes (11): WorkspaceHeader, .body, .workspaceIndicator, SidebarView, WorkspaceDestination, calendar, chat, goals (+3 more)

### Community 65 - "String"
Cohesion: 0.38
Nodes (11): RoutineGroup, RoutineHabit, RoutineID, RoutineMemory, RoutineNightPlan, RoutineNightSession, RoutineNotice, RoutineOccurrence (+3 more)

### Community 66 - "inset-dock-icon.swift"
Cohesion: 0.40
Nodes (3): CoreGraphics, ImageIO, UniformTypeIdentifiers

### Community 68 - "recall"
Cohesion: 0.15
Nodes (9): fetch_conversation_previews(), list_all(), for_agent(), forget(), recall(), save(), create(), list_for_conversation() (+1 more)

### Community 69 - "ComposerView"
Cohesion: 0.18
Nodes (5): ComposerView, .body, .canSend, SurfacePanel, .body

### Community 70 - "planning.py"
Cohesion: 0.20
Nodes (9): all_plans(), confirm_plan(), get_plan(), invalid(), missing(), new_plan(), revise_plan(), search() (+1 more)

### Community 71 - "PROJECT_MEMORY.md"
Cohesion: 0.14
Nodes (20): Historical backend read-only ownership rule, Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Backend work authorized on 2026-10-30, Chat-first routine management with hidden manual editor, Project decisions and invariants (+12 more)

### Community 72 - "WorkTests"
Cohesion: 0.16
Nodes (8): execute(), delete(), create(), history(), list_records(), update(), WorkChatTests, WorkTests

### Community 73 - "Anthropic model/base URL, MAX_DATABASE and router configuration template"
Cohesion: 0.27
Nodes (5): Anthropic model/base URL, MAX_DATABASE and router configuration template, Claude Haiku 5.5 native Anthropic default, Optional lazy Laya conversation router; Anthropic routing default and failure creates new chat, Optional Laya, Torch, Transformers, Hugging Face, safetensors and NumPy stack, Flask, Anthropic, Pydantic and python-dotenv runtime dependencies

### Community 74 - "Conversation"
Cohesion: 0.23
Nodes (11): ChatForm, ChatFormInput, Conversation, .id, .isNew, ConversationList, Message, MessageResponse (+3 more)

### Community 75 - ".request"
Cohesion: 0.15
Nodes (5): Routines, Attendance, GoogleLink, Trial, Version

### Community 76 - "Foundation"
Cohesion: 0.16
Nodes (6): Foundation, StringProtocol, MaxChatState, Observation, Security, Testing

### Community 77 - "Legacy GPT Max prompt: concise support with session-only memory"
Cohesion: 0.29
Nodes (4): Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory, SQLite expiring context, long-term facts and dated episodic recall

### Community 78 - "Max personal trial"
Cohesion: 0.22
Nodes (8): Max personal trial, Prepare the Droplet, Read Trends, Rehearse and cut over, Run a local rehearsal, Update the existing Droplet, Use Telegram on your phone, Verify the live trial

### Community 79 - ".streamMessage"
Cohesion: 0.19
Nodes (6): Chat, StreamEvent, chunk, conversation, done, StreamFailure

### Community 97 - "SwiftUI"
Cohesion: 0.12
Nodes (8): AppKit, Charts, MarkdownUI, AssistantMessageView, .body, Theme, SwiftUI, UserNotifications

### Community 98 - "APIClient"
Cohesion: 0.13
Nodes (11): Trends, APIClient, EmptyBody, Method, delete, get, patch, post (+3 more)

### Community 99 - "ChatViewModel"
Cohesion: 0.14
Nodes (7): ChatViewModel, FetchStatus, failed, fetching, notStarted, success, FormEdit

### Community 104 - "chat_forms.py"
Cohesion: 0.16
Nodes (15): EventCreate, active(), _active(), attach(), CalendarUnavailable, _complete(), _create_local(), discard() (+7 more)

### Community 105 - "conversations.py"
Cohesion: 0.23
Nodes (10): initialize(), _create_conversations_table(), exists(), _external_thread_tables(), is_external(), update_title(), _get_time(), _create_messages_table() (+2 more)

### Community 106 - "main.py"
Cohesion: 0.10
Nodes (12): http_error(), invalid_query(), query(), Attendance, callback(), connect(), invalid(), list_items() (+4 more)

### Community 108 - "create_app"
Cohesion: 0.15
Nodes (7): initialize(), initialize(), initialize(), initialize(), initialize(), create_app(), initialize()

### Community 112 - "TrendsReport"
Cohesion: 0.29
Nodes (5): TrendsReport, Filters, TrendsScreen, .body, .content

### Community 114 - "_connection"
Cohesion: 0.15
Nodes (11): _enqueue(), followups(), route(), schedule(), report_model_outage(), set_channel_status(), status(), relevant() (+3 more)

### Community 118 - "View"
Cohesion: 0.16
Nodes (9): WorkScreen, .body, .emptyTitle, .goalList, WorkTaskRow, RowBody, .background, .body (+1 more)

### Community 119 - "CodingKeys"
Cohesion: 0.12
Nodes (17): CodingKeys, description, dueAt, dueDate, dueTime, end, goalId, groupId (+9 more)

### Community 120 - "create"
Cohesion: 0.17
Nodes (3): create(), ChatFormTests, DeploymentTests

### Community 131 - "plan_tools.py"
Cohesion: 0.09
Nodes (22): EventTimes, Move, Range, Fact, PlanID, PlanRevision, review_text(), ReviewSettings (+14 more)

## Knowledge Gaps
- **155 isolated node(s):** `calendar`, `connection`, `.currentWeek`, `.weekTitle`, `.backend` (+150 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 449 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **50 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Foundation` connect `Foundation` to `String`, `inset-dock-icon.swift`, `Work Models and Transport`, `.sendMessage`, `Conversation`, `.body`, `Decodable`?**
  _High betweenness centrality (0.128) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `TrialScreen` (e.g. with `.body` and `.body`) actually correct?**
  _`TrialScreen` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `calendar`, `connection`, `.currentWeek` to the rest of the system?**
  _155 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `RoutineStore` be split into smaller, more focused modules?**
  _Cohesion score 0.1268939393939394 - nodes in this community are weakly interconnected._
- **Why does `SwiftUI` connect `SwiftUI` to `WorkspaceDestination`, `IconButtonBody`, `MaxVortex`, `Spacing.swift`, `Chat Screen Composition`, `ComposerView`, `PhoneAttendance`, `View`, `ChatScreen`, `BreakTimerViewModel`, `RoutineEditorTarget`, `.body`, `MessageListView`, `View`?**
  _High betweenness centrality (0.111) - this node is a cross-community bridge._
- **Should `Expanded Max product scope baseline and locally implemented first milestone` be split into smaller, more focused modules?**
  _Cohesion score 0.1354679802955665 - nodes in this community are weakly interconnected._
- **Why does `ChatViewModel` connect `ChatViewModel` to `WorkspaceDestination`, `.sendMessage`, `PhoneAttendance`, `ChatScreen`, `Conversation`, `Foundation`, `.body`, `MessageListView`, `ChatFormCard`?**
  _High betweenness centrality (0.109) - this node is a cross-community bridge._