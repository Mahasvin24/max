# Max repository graph

This directory contains a local Graphify map for future repository work.
Application features were not implemented as part of building the map.

## Start here

- `graph.html`: interactive graph.
- `GRAPH_REPORT.md`: community summary, central nodes, relationships, and questions.
- `graph.json`: queryable graph with source provenance.
- `COVERAGE.json`: indexed files, exclusions, extraction coverage, and limitations.
- `manifest.json`: content hashes used for incremental refreshes.

The graph combines deterministic code extraction with session-agent extraction
of documentation and visual assets. Statements in planning docs remain plans;
older documentation may describe superseded implementations. Verify behavior
against the cited code before changing it.

## Query and maintain

The Graphify Codex skill is installed in `~/.codex/skills/graphify/`. The CLI is
available as `graphify` through `~/.local/bin/graphify`; it uses an isolated tool
environment under `~/.local/share/graphify/venv`, not Max's backend environment.

From the repository root:

```sh
graphify query "scheduled model wakes and chat compaction" --budget 1500
graphify explain "run_tools"
graphify path "ChatViewModel" "APIClient"
graphify update .
```

Use `/graphify . --update` in an agent session to refresh changed semantic
documents/images as well as code. `graphify update .` is the inexpensive local
AST refresh; it does not replace semantic reading of changed product documents.
When rebuilding, preserve the supplemental file coverage recorded in
`COVERAGE.json`: Xcode project/workspace files, ignore files, `.env.example`,
stylesheets, and dependency lock files may need explicit handling beyond the
default extension detector.

`.graphifyignore` and Git ignore rules exclude credentials, runtime SQLite data,
installed dependencies, downloaded model weights, build caches, user-specific
Xcode state, and Graphify's own output. Schema definitions and database access
code remain included. No runtime conversation data is needed for this map.

Generated caches and session intermediates are ignored by Git. The graph,
report, HTML, coverage, cost metadata, and this guide can be reviewed/committed
as shared artifacts. No automatic Git commit hooks or background watcher were
installed. Repository `AGENTS.md` supplies the future navigation guidance;
Graphify's Codex hook is an intentional no-op on this client.

## Token accounting

Code parsing is local and does not call a model API. Semantic extraction used
agents in the current Codex session. This client's collaboration tools do not
expose actual per-agent token usage, so those counts and dollar cost are
**unavailable**, not zero. No separate Gemini, Anthropic, or OpenAI API requests
were made by Graphify for extraction. `cost.json` records this distinction.
