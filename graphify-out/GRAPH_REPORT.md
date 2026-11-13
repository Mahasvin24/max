# Graph Report - max  (2026-11-12)

## Corpus Check
- 163 files · ~56,985 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: (none) 5, .example 1, .css 1)

## Summary
- 1299 nodes · 3625 edges · 79 communities (44 shown, 35 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 225 edges (avg confidence: 0.86)
- Token cost: unavailable (Codex semantic-agent metrics not exposed; local AST uses no model API)

## Community Hubs (Navigation)
- RoutineModels.swift
- Work Milestone Contract
- database/work.py
- Work Models and Transport
- Chat State and Tests
- Routine Agent Tool Schemas
- Durable Work Persistence
- test_routines.py
- Swift HTTP Transport
- backend/README.md
- Mac Lifecycle and Notifications
- test_agent_memory.py
- Application Shell and Navigation
- database/routines.py
- _connection
- run_tools
- App Icon Raster Assets
- Logo Build and Design
- test_flask_deployment.py
- SidebarView
- proactive.py
- Message List and Indicators
- Mac Lifecycle and Notifications
- Composer and Surface Layout
- Logo Build and Design
- Logo Build and Design
- smoke_routine_model.py
- database/routines.py
- Markdown Message Rendering
- llm.py
- LogoSpinner
- turns.py
- IconButtonBody
- Native Vortex Geometry
- Light Dark Logo Assets
- Chat Screen Composition
- WorkStore
- AGENT.md
- Logo Build and Design
- Mac Lifecycle and Notifications
- Logo Build and Design
- Graph Scope and Exclusions
- View
- ConversationRow
- Logo Build and Design
- llm.py
- smoke_routine_model.py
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

## God Nodes (most connected - your core abstractions)
1. `_connection()` - 56 edges
2. `stamp()` - 46 edges
3. `snapshot()` - 43 edges
4. `run_once()` - 42 edges
5. `RoutineTests` - 38 edges
6. `WorkStore` - 37 edges
7. `Milestone 1: durable goals and tasks, locally verified and not deployed` - 34 edges
8. `Expanded Max product scope baseline and locally implemented first milestone` - 30 edges
9. `Flask backend operational and service contracts` - 30 edges
10. `ChatViewModel` - 29 edges

## Surprising Connections (you probably didn't know these)
- `Responsive preview with reduced-motion support` --semantically_similar_to--> `Soft sidebar and deeper-black design foundation`  [INFERRED] [semantically similar]
  logo/styles.css → max-app/DESIGN.md
- `BEGIN IMMEDIATE record/history transactions, validated 1–20-task batches and idempotent unchanged/status retries` --semantically_similar_to--> `Atomic Max check-ins messages and desktop notification outbox`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → backend/README.md
- `Date-only deadlines and completions retain YYYY-MM-DD precision; exact values require offsets and normalize to UTC` --semantically_similar_to--> `Goal navigation, All/Unassigned tasks, status/search and date-precise metadata`  [INFERRED] [semantically similar]
  docs/WORK_MILESTONE.md → max-app/DESIGN.md
- `SQLite expiring context, long-term facts and dated episodic recall` --semantically_similar_to--> `Chat work provenance comes from actual submitted user message, never model-supplied source ID`  [INFERRED] [semantically similar]
  backend/README.md → docs/WORK_MILESTONE.md
- `Historical raw Groq chunk streaming contract` --conceptually_related_to--> `Complete native Anthropic tool calls followed by text-only final streaming`  [INFERRED]
  AGENT.md → backend/README.md

## Import Cycles
- 2-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/night.py`
- 2-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/memory.py`
- 2-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/database/proactive.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/routines.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/memory.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/proactive.py -> backend/database/memory.py`

## Hyperedges (group relationships)
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]
- **Evidence-based outcomes preserve unknowns and avoid estimated completion** — docs_work_milestone_explicit_outcomes, docs_max_plan_positive_attendance, docs_max_plan_query_based_trends, max_app_design_goal_counts [INFERRED 0.85]
- **Implemented durable work shared across HTTP, foreground chat and native workspace** — docs_work_milestone_shared_service_validation, docs_work_milestone_foreground_work_tools, max_app_design_goals_workspace, backend_readme_durable_work_service [INFERRED 0.85]

## Communities (79 total, 35 thin omitted)

### Community 0 - "RoutineModels.swift"
Cohesion: 0.05
Nodes (40): HTTP path /routines/notifications, HTTP path /routines/settings, RoutineAction, RoutineDate, RoutineGroup, RoutineHabit, RoutineID, RoutineMemory (+32 more)

### Community 1 - "Work Milestone Contract"
Cohesion: 0.05
Nodes (76): Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Product authority: autonomous useful wakes; agreement for goals and moving calendar events; no event deletion, Baileys WhatsApp on a separate Max number, 90–95% routine completion example is not a universal configured threshold, One unanswered follow-up; silence is not proof of failure; persistent bedtime escalation excluded (+68 more)

### Community 2 - "database/work.py"
Cohesion: 0.06
Nodes (46): ActGoal, ActTask, EditGoal, EditTask, GoalList, TaskBatch, body(), decorate() (+38 more)

### Community 3 - "Work Models and Transport"
Cohesion: 0.08
Nodes (33): Foundation, APIClient, Work, WorkAction, WorkDate, WorkGoal, WorkPage, WorkScope (+25 more)

### Community 4 - "Chat State and Tests"
Cohesion: 0.07
Nodes (26): .body, ChatViewModel, FetchStatus, failed, fetching, notStarted, success, Conversation (+18 more)

### Community 5 - "Routine Agent Tool Schemas"
Cohesion: 0.09
Nodes (40): Archive, CancelFollowUp, Forget, NightReminder, Remember, Reminder, SaveGroup, SaveHabit (+32 more)

### Community 6 - "Durable Work Persistence"
Cohesion: 0.13
Nodes (22): execute(), act(), _association(), create(), _create(), create_tasks(), _get(), history() (+14 more)

### Community 7 - "test_routines.py"
Cohesion: 0.13
Nodes (16): context(), list_for_conversation(), act(), claim_due(), midnight(), save_habit(), snapshot(), main() (+8 more)

### Community 8 - "Swift HTTP Transport"
Cohesion: 0.08
Nodes (24): Chat, ConversationSelection, EmptyBody, Method, delete, get, patch, post (+16 more)

### Community 9 - "backend/README.md"
Cohesion: 0.09
Nodes (33): Anthropic model/base URL, MAX_DATABASE and router configuration template, Historical FastAPI bug notes and scratch-database verification, Legacy GPT Max prompt: concise support with session-only memory, Qwen Max prompt: concise plain text and purposeful single question, Max system prompt: concise support and successful tool-backed memory, Claude Haiku 5.5 native Anthropic default, OpenClaw memory/heartbeat, Muse, Grok Bot and Letta architecture references, Atomic Max check-ins messages and desktop notification outbox (+25 more)

### Community 10 - "Mac Lifecycle and Notifications"
Cohesion: 0.09
Nodes (6): AppKit, CoreGraphics, AppIconDelegate, BreakNotificationService, BreakTimerViewModel, UserNotifications

### Community 11 - "test_agent_memory.py"
Cohesion: 0.17
Nodes (10): recall(), save(), cancel_commitment(), history(), save_commitment(), run_once(), AgentTests, call() (+2 more)

### Community 12 - "Application Shell and Navigation"
Cohesion: 0.10
Nodes (11): max_appApp, .body, FocusedValues, MaxCommands, .body, ContentView, Coordinator, InitialSplitPosition (+3 more)

### Community 13 - "database/routines.py"
Cohesion: 0.16
Nodes (20): execute(), decide(), ordinary_paused(), acknowledge(), archive(), decide(), eligible(), forget() (+12 more)

### Community 14 - "_connection"
Cohesion: 0.14
Nodes (16): _create_conversations_table(), delete(), exists(), fetch_conversation_previews(), list_all(), update_title(), _connection(), _get_time() (+8 more)

### Community 15 - "run_tools"
Cohesion: 0.20
Nodes (12): complete(), create_title(), stream(), dispatch(), run_tools(), malformed_tool_error(), next_turn(), resolve() (+4 more)

### Community 16 - "App Icon Raster Assets"
Cohesion: 0.10
Nodes (10): Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim, Max app icon at 128 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim, Max app icon at 16 pixels: light curved vortex mark on a dark rounded square, Max app icon: six white curved pinwheel arms on a dark rounded square, Max app icon at 256 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim, White six-arm vortex app icon on dark rounded square, White six-arm vortex app icon on dark rounded square, Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim (+2 more)

### Community 17 - "Logo Build and Design"
Cohesion: 0.20
Nodes (18): Per-window chat ownership and streaming state, Soft sidebar and deeper-black design foundation, Asset colors, AppFont/AppSpacing/AppRadius, accessible text and explicit radii, Max native dark UI foundation and implemented workspaces, Open/completed task totals are explicit counts, not estimated goal progress, Goal navigation, All/Unassigned tasks, status/search and date-precise metadata, Implemented Goals workspace alongside Chat and Routine; navigation preserves current chat and draft, Window-local keyboard shortcuts and persistent growing composer with explicit send state (+10 more)

### Community 18 - "test_flask_deployment.py"
Cohesion: 0.20
Nodes (5): create(), DeploymentTests, attempt(), reply(), HTTP path /routines/groups

### Community 19 - "SidebarView"
Cohesion: 0.17
Nodes (6): SidebarView, .body, API, BreakTimer, Constants, MenuBar

### Community 21 - "proactive.py"
Cohesion: 0.28
Nodes (12): forget(), allowed(), claim(), commitments(), complete(), initialize(), note_interaction(), publish_decision() (+4 more)

### Community 22 - "Message List and Indicators"
Cohesion: 0.20
Nodes (7): MessageListView, .body, .currentTurnIndex, ThinkingIndicator, .body, UserMessageView, .body

### Community 23 - "Mac Lifecycle and Notifications"
Cohesion: 0.30
Nodes (3): BreakTimerRow, .body, .idleState

### Community 24 - "Composer and Surface Layout"
Cohesion: 0.21
Nodes (6): ComposerView, .body, .canSend, .sendButton, SurfacePanel, .body

### Community 25 - "Logo Build and Design"
Cohesion: 0.17
Nodes (6): check, fs, path, Max vortex app icon artwork: six black curved arms around an open center, Vortex arm: reusable closed cubic Bézier shape repeated at 60-degree intervals, Black 18-point vector vortex with six repeated curved arms

### Community 26 - "Logo Build and Design"
Cohesion: 0.24
Nodes (5): render-dock-icons.sh script, pathData(), svg(), Native eye-break reminder, Mirrored macOS development guidance

### Community 27 - "smoke_routine_model.py"
Cohesion: 0.33
Nodes (9): message(), chat_tools(), inspect(), management(), chat(), trace(), timing(), chat() (+1 more)

### Community 28 - "database/routines.py"
Cohesion: 0.30
Nodes (9): claim(), dates(), eligible(), notice(), plan(), reconcile(), save(), snapshot() (+1 more)

### Community 29 - "Markdown Message Rendering"
Cohesion: 0.21
Nodes (7): MarkdownUI, AssistantMessageView, .body, Theme, AppRadius, AppSpacing, SwiftUI

### Community 30 - "llm.py"
Cohesion: 0.22
Nodes (3): local_model(), route_to_conversation(), route_with_laya()

### Community 31 - "LogoSpinner"
Cohesion: 0.31
Nodes (8): EmptyChatView, .body, .brandArtwork, .content, LogoMark, .body, LogoSpinner, .body

### Community 33 - "IconButtonBody"
Cohesion: 0.42
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 35 - "Light Dark Logo Assets"
Cohesion: 0.22
Nodes (4): Max logo: six black curved pinwheel arms arranged around an open center on white, Max logo: six black curved vortex arms around an open center on a white square, Max dark logo: six white curved vortex arms around an open center on a flat dark square, Off-white six-arm vortex logo centered on full charcoal square

### Community 36 - "Chat Screen Composition"
Cohesion: 0.36
Nodes (4): ChatScreen, .body, ErrorBanner, .body

### Community 37 - "WorkStore"
Cohesion: 0.42
Nodes (4): RowBody, .background, .body, RowButtonStyle

### Community 38 - "AGENT.md"
Cohesion: 0.25
Nodes (4): Historical backend read-only ownership rule, Historical raw Groq chunk streaming contract, Historical backend backlog: CWD paths, response model and dotenv, Offscreen menu bar rendering cannot verify AppKit controls

### Community 40 - "Mac Lifecycle and Notifications"
Cohesion: 0.39
Nodes (4): BreakTimerMenuBarScreen, .body, PanelSectionHeader, .body

### Community 41 - "Logo Build and Design"
Cohesion: 0.32
Nodes (4): Live swift-markdown-ui dependency, Apache License 2.0, OpenAI Apps SDK UI light token values, Enchanted composer adaptation

### Community 42 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 44 - "ConversationRow"
Cohesion: 0.38
Nodes (3): ConversationRow, .body, .displayTitle

### Community 45 - "Logo Build and Design"
Cohesion: 0.33
Nodes (4): Max application build target, MarkdownUI package product, Self-referencing Xcode workspace, Resolved Markdown dependency versions

### Community 47 - "smoke_routine_model.py"
Cohesion: 0.50
Nodes (4): initialize(), initialize(), initialize(), nightly()

### Community 49 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 50 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

## Knowledge Gaps
- **33 isolated node(s):** `HTTP path /routines/notifications`, `HTTP path /routines/settings`, `HTTP path /routines/actions`, `HTTP path /routines/habits`, `HTTP path /routines/memory` (+28 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 209 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **35 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **How does a chat tool and the Goals workspace reach the same work service?**
  _The foreground registry, HTTP boundary, Swift transport, and persistence are indexed separately._
- **How are reported completion dates preserved through completion and reopening?**
  _Shared validation, current task state, append-only history, and tests provide the evidence._
- **Which accountability features remain planned after the durable goals/tasks milestone?**
  _Updated product and milestone docs distinguish implemented foundations from future scope._

## Coverage and interpretation

- Source hashes and extraction methods are recorded in COVERAGE.json. Runtime data, credentials, dependencies, and build outputs remain excluded.
- Plans are not implementation evidence. The durable goals/tasks milestone is implemented; external integrations, formal plans, trends, and scheduling remain future work.
- New documentation was semantically refreshed in the current Codex session, without extra model API calls. Actual session-agent token counts are unavailable.
- HEALTH.json diagnoses this merged post-build snapshot. Earlier parser edge collapse cannot be reconstructed from an already-collapsed graph; graph traversal is a navigation aid rather than exhaustive runtime analysis.
- Graphify output is intentionally versioned; caches and dated backups are ignored.
