# Graph Report - max  (2026-11-12)

## Corpus Check
- Corpus is ~47,573 words - fits in a single context window. You may not need a graph.

## Summary
- 1033 nodes · 2709 edges · 62 communities (32 shown, 30 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 167 edges (avg confidence: 0.86)
- Token cost: unavailable (Codex session-agent usage is not exposed; AST uses no model API)

## Community Hubs (Navigation)
- Routine UI and Delivery
- Product Plan and Guidance
- Chat State and Tests
- Routine Agent Tool Schemas
- HTTP Validation and Routing
- Claude Tool Execution
- Database Mutations and Dispatch
- Logo Build and Design
- Swift HTTP Transport
- Mac Lifecycle and Notifications
- Proactive Worker and Outbox
- Memory and Followup Tests
- Application Shell and Navigation
- Conversation SQLite Storage
- App Icon Raster Assets
- Night Winddown Scheduling
- Sidebar and Logo Animation
- Markdown Message Rendering
- Message List and Indicators
- Break Timer Presentation
- Composer and Surface Layout
- Icon Button Styling
- Source Backed Memory
- Native Vortex Geometry
- Light Dark Logo Assets
- Chat Screen Composition
- Row Interaction Styling
- Graph Scope and Exclusions
- Message Typography
- Conversation Sidebar Rows
- Application Constants
- Empty Chat Presentation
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
1. `_connection()` - 47 edges
2. `stamp()` - 45 edges
3. `snapshot()` - 41 edges
4. `run_once()` - 40 edges
5. `RoutineTests` - 38 edges

## Surprising Connections (you probably didn't know these)
- Planned 24-hour recall connects to existing SQLite memory and episodic recall. [INFERRED] `docs/MAX_PLAN.md` → `backend/README.md`
- Planned purposeful outreach connects to the persisted heartbeat and trigger-driven wakes. [INFERRED] `docs/MAX_PLAN.md` → `backend/README.md`
- Historical Groq streaming guidance connects to the newer native Anthropic tool/streaming contract. [INFERRED] `AGENT.md` → `backend/README.md`

These are navigation links, not evidence that planned features are implemented.

## Import Cycles
- 2-file cycle: `backend/database/night.py -> backend/database/routines.py -> backend/database/night.py`
- 2-file cycle: `backend/database/proactive.py -> backend/database/routines.py -> backend/database/proactive.py`
- 2-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/memory.py`
- 3-file cycle: `backend/database/night.py -> backend/database/proactive.py -> backend/database/routines.py -> backend/database/night.py`
- 3-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/proactive.py -> backend/database/memory.py`
- 4-file cycle: `backend/database/memory.py -> backend/database/routines.py -> backend/database/night.py -> backend/database/proactive.py -> backend/database/memory.py`

## Hyperedges (group relationships)
- **Shared foreground and background agent runtime** — backend_readme_flask_wsgi, backend_readme_separate_worker, backend_readme_shared_sqlite_lock, backend_readme_sqlite_memory, backend_readme_heartbeat, backend_readme_atomic_checkins_outbox [EXTRACTED 1.00]
- **Shared vortex identity across preview and native surfaces** — logo_readme_vortex, logo_readme_geometry_pipeline, logo_readme_adaptive_icons, logo_index_preview, max_app_agent_template_artwork [EXTRACTED 1.00]

## Communities (62 total, 30 thin omitted)

### Community 0 - "Routine UI and Delivery"
Cohesion: 0.05
Nodes (40): HTTP path /routines/notifications, HTTP path /routines/settings, RoutineAction, RoutineDate, RoutineGroup, RoutineHabit, RoutineID, RoutineMemory (+32 more)

### Community 1 - "Product Plan and Guidance"
Cohesion: 0.05
Nodes (51): Historical backend read-only ownership rule, Historical raw Groq chunk streaming contract, Repository and Graphify guidance, Query Graphify before source searching for codebase questions, Run graphify update after code changes; graph output churn is expected, Graphify query, path and explain provide scoped subgraphs, Anthropic model/base URL, MAX_DATABASE and router configuration template, Historical FastAPI bug notes and scratch-database verification (+43 more)

### Community 2 - "Chat State and Tests"
Cohesion: 0.08
Nodes (23): Foundation, .body, ChatViewModel, FetchStatus, failed, fetching, notStarted, success (+15 more)

### Community 3 - "Routine Agent Tool Schemas"
Cohesion: 0.08
Nodes (40): Archive, CancelFollowUp, Forget, NightReminder, Remember, Reminder, SaveGroup, SaveHabit (+32 more)

### Community 4 - "HTTP Validation and Routing"
Cohesion: 0.06
Nodes (29): local_model(), route_to_conversation(), route_with_laya(), body(), decorate(), validated(), http_error(), invalid_query() (+21 more)

### Community 5 - "Claude Tool Execution"
Cohesion: 0.07
Nodes (22): complete(), create_title(), message(), stream(), run_tools(), malformed_tool_error(), next_turn(), resolve() (+14 more)

### Community 6 - "Database Mutations and Dispatch"
Cohesion: 0.11
Nodes (24): context(), execute(), initialize(), initialize(), commitments(), initialize(), midnight(), remember() (+16 more)

### Community 7 - "Logo Build and Design"
Cohesion: 0.05
Nodes (26): check, fs, path, Vortex motion and actual-size preview, Approved six-arm vortex identity, render-dock-icons.sh script, pathData(), svg() (+18 more)

### Community 8 - "Swift HTTP Transport"
Cohesion: 0.08
Nodes (23): Chat, ConversationSelection, Method, delete, get, patch, post, put (+15 more)

### Community 9 - "Mac Lifecycle and Notifications"
Cohesion: 0.08
Nodes (10): AppKit, CoreGraphics, AppIconDelegate, BreakNotificationService, BreakTimerMenuBarScreen, .body, BreakTimerViewModel, PanelSectionHeader (+2 more)

### Community 10 - "Proactive Worker and Outbox"
Cohesion: 0.16
Nodes (21): forget(), ordinary_paused(), allowed(), claim(), complete(), initialize(), note_interaction(), publish_decision() (+13 more)

### Community 11 - "Memory and Followup Tests"
Cohesion: 0.17
Nodes (10): recall(), save(), cancel_commitment(), history(), save_commitment(), run_once(), AgentTests, call() (+2 more)

### Community 12 - "Application Shell and Navigation"
Cohesion: 0.12
Nodes (10): max_appApp, .body, MaxCommands, .body, ContentView, Coordinator, InitialSplitPosition, SplitPositionProbe (+2 more)

### Community 13 - "Conversation SQLite Storage"
Cohesion: 0.16
Nodes (14): create(), _create_conversations_table(), delete(), exists(), fetch_conversation_previews(), list_all(), update_title(), _connection() (+6 more)

### Community 14 - "App Icon Raster Assets"
Cohesion: 0.10
Nodes (10): Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim, Max app icon at 128 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim, Max app icon at 16 pixels: light curved vortex mark on a dark rounded square, Max app icon: six white curved pinwheel arms on a dark rounded square, Max app icon at 256 pixels: six white curved vortex arms on a dark rounded square with a highlighted rim, White six-arm vortex app icon on dark rounded square, White six-arm vortex app icon on dark rounded square, Max app icon: six white curved vortex arms on a dark rounded square with a highlighted rim (+2 more)

### Community 15 - "Night Winddown Scheduling"
Cohesion: 0.19
Nodes (14): claim(), dates(), decide(), eligible(), notice(), plan(), reconcile(), save() (+6 more)

### Community 16 - "Sidebar and Logo Animation"
Cohesion: 0.20
Nodes (6): SidebarView, .body, LogoMark, .body, LogoSpinner, .body

### Community 17 - "Markdown Message Rendering"
Cohesion: 0.16
Nodes (8): MarkdownUI, FocusedValues, AssistantMessageView, .body, Theme, AppRadius, AppSpacing, SwiftUI

### Community 18 - "Message List and Indicators"
Cohesion: 0.20
Nodes (7): MessageListView, .body, .currentTurnIndex, ThinkingIndicator, .body, UserMessageView, .body

### Community 19 - "Break Timer Presentation"
Cohesion: 0.30
Nodes (3): BreakTimerRow, .body, .idleState

### Community 20 - "Composer and Surface Layout"
Cohesion: 0.21
Nodes (6): ComposerView, .body, .canSend, .sendButton, SurfacePanel, .body

### Community 21 - "Icon Button Styling"
Cohesion: 0.42
Nodes (5): ButtonStyle, .icon, IconButtonBody, .body, IconButtonStyle

### Community 22 - "Source Backed Memory"
Cohesion: 0.31
Nodes (4): active(), paused(), prepare_history(), record_episode()

### Community 24 - "Light Dark Logo Assets"
Cohesion: 0.22
Nodes (4): Max logo: six black curved pinwheel arms arranged around an open center on white, Max logo: six black curved vortex arms around an open center on a white square, Max dark logo: six white curved vortex arms around an open center on a flat dark square, Off-white six-arm vortex logo centered on full charcoal square

### Community 25 - "Chat Screen Composition"
Cohesion: 0.36
Nodes (4): ChatScreen, .body, ErrorBanner, .body

### Community 26 - "Row Interaction Styling"
Cohesion: 0.42
Nodes (4): RowBody, .background, .body, RowButtonStyle

### Community 27 - "Graph Scope and Exclusions"
Cohesion: 0.48
Nodes (4): Git exclusions for runtime and Graphify intermediates, Ignore machine/session Graphify caches, requests, chunks and update markers, Ignore Python caches, backend secrets/venv and agent lock files, Graph extraction source exclusions

### Community 29 - "Conversation Sidebar Rows"
Cohesion: 0.38
Nodes (3): ConversationRow, .body, .displayTitle

### Community 30 - "Application Constants"
Cohesion: 0.43
Nodes (4): API, BreakTimer, Constants, MenuBar

### Community 31 - "Empty Chat Presentation"
Cohesion: 0.70
Nodes (4): EmptyChatView, .body, .brandArtwork, .content

### Community 33 - "Canonical Vortex SVG"
Cohesion: 0.83
Nodes (3): Max vortex: square SVG logo with six rotationally repeated curved arms, Vortex arm: reusable closed cubic Bézier shape, Vortex rotor: six arms at 60-degree intervals, filled with currentColor

### Community 34 - "Logo Design References"
Cohesion: 0.83
Nodes (3): Geometric logo motifs: four rounded quadrants and layered cube-like bands, Corporate logo reference sheet: four black abstract marks with COMPANY and SLOGAN placeholders, Rotational logo motifs: four-blade pointed swirl and six rounded curved arms

## Knowledge Gaps
- **36 isolated node(s):** `PackageDescription`, `CoreGraphics`, `Observation`, `Empty repository README`, `Historical backend read-only ownership rule` (+31 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 201 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
- How do chat replies and background checks share `run_tools()`?
- What path connects `RoutineStore` to `APIClient`?
- Which existing memory and heartbeat components can support the expanded Max plan?

## Extraction coverage and limitations

- Indexed 151 repository files, including 53 fully processed semantic sources. See COVERAGE.json.
- Code extraction is local. Semantic extraction used Codex agents; actual token counts and dollar cost are unavailable from this client.
- Planned features are marked as targets; historical documentation is not current implementation evidence.
- External import names are explicit reference nodes, not indexed dependency implementations. The default undirected graph combines some repeated relations between the same endpoints. HEALTH.json records extraction counts, self-loops, and collapse rather than hiding them.
- Runtime databases, .env credentials, installed dependencies, model weights, build output, and user-specific Xcode state are intentionally excluded.
- graphify-out/ is in the working tree; caches/intermediates are ignored, while final outputs can be committed.
