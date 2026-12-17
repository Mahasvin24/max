# Project memory

- The user explicitly authorizes work on both the Swift apps and the backend. The [implementation decisions](docs/IMPLEMENTATION_DECISIONS.md) record the current release. [MAX_PLAN.md](docs/MAX_PLAN.md) is a historical product plan.
- Max, the iPhone app, and Telegram share one conversation. Ordinary prompts and raw search see the last 24 hours. Six-hour compaction persists a checkpoint, source-backed memory, and the cursor in a transaction. Original older chat is available from the archive. Clearing the archive and forgetting a memory have separate scopes.
- Resolve native tool calls from complete JSON. Retry only a malformed generation, with prior results preserved. The shared SSE wire sends `accepted`, data chunks and `done`; a terminal `error` never becomes assistant text. Clients reconcile repeated text by persisted message ID.
- Tasks and goals use one canonical store and an append-only work history. A reopened task keeps its previous transition evidence. Past deadline outcomes use the deadline in effect when it passed. A date-only completion does not establish a time on the day of a timed deadline.
- Versioned plan agreement commits accepted changes and work blocks together. Google autonomous moves require fresh ownership, attendee, type and version checks. Retain attendance evidence separately from scheduled time.
- The worker shares the model turn lock with web chat. Only the model authors proactive messages. Explicit reminders have a bounded retry window. Delivery acknowledgments record transport submission, and uncertain sends are never automatically replayed.
- The hosted web service, worker and Telegram bridge are separate systemd services. A new store uses a distinct database file and generation. See the [operations runbook](docs/TRIAL_RUNBOOK.md) for preflight, cutover and fenced restore.
- Use the project graph for navigation and the source for verification. [Graph maintenance](graphify-out/README.md)
