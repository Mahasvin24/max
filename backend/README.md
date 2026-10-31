FastAPI backend for Max.

Run these commands from the `backend` directory using the project's virtual
environment:

```sh
source .venv/bin/activate
fastapi dev
```

You can also run `.venv/bin/fastapi dev` without activating the environment.
Using the project's environment avoids picking up a globally installed
`fastapi` command that may lack the CLI dependencies.

For a fresh checkout, create the environment and install dependencies first:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The `fastapi[standard]` dependency includes the development CLI. Configure
`GROQ_API_KEY` in `.env` and provide the Laya checkpoint in `models/laya` for
chat requests. The health endpoint is available at `http://127.0.0.1:8000/health`.

## Routines

Starting FastAPI creates the additive routine tables and starts a 30-second
scheduler. No database reset is needed. The macOS app polls the notification
outbox every 15 seconds while running, including when its window is closed.
Both processes must run for v1 reminders; macOS notification permission is also
required. This does not schedule remote or phone notifications.

`GET /routines` returns groups, habit definitions, seven days of occurrence
snapshots, active memory, and settings. Group/habit creation and editing use
`POST`/`PUT /routines/groups` and `/routines/habits` (PUT includes the ID).
`POST /routines/actions` accepts occurrence IDs and done/snooze/skip; snooze
requires an absolute timestamp with a timezone. `/routines/memory` supports
create/edit/delete; `/routines/settings` updates timezone, quiet-hours end and
cutoff. Full request schemas are available in FastAPI's `/docs`.

Schedules use IANA timezones. HTTP/database weekdays use Monday=0 through
Sunday=6; the agent tool accepts weekday names and converts them to avoid
off-by-one edits. Morning and Night start empty and are untimed labels.
Each habit has its own optional `due_time` (for example, `9:00 AM`). The agent
asks for a missing or ambiguous completion target; an explicitly flexible habit
can have no target and receives no overdue reminders or inferred missed status.
User-facing clocks use AM/PM; internal clock comparisons use normalized values.
Existing dated history stays fixed when a definition changes; confirmed target
edits apply on following days. A previously unknown target can be confirmed for
today immediately. Making a habit untimed stops its pending reminders. Archiving
skips outstanding occurrences and keeps history. Days when neither process
materialized occurrences are untracked, rather than invented missed history.

Startup migrates legacy group-window schedules without resetting the database.
It preserves completed occurrences, clears assumed targets on pending ones, and
leaves existing habit targets unset until clarified. Legacy group time columns
remain solely for SQLite compatibility and are not exposed or used for scheduling.
A one-time migration renames Evening to Night (merging into an existing Night
group if needed), while preserving completed occurrence labels in history.

Chat is the primary interface for routine creation, editing, archiving, memory,
and reminder settings (`save_routine_settings`). Manual management UI is retained
but hidden while this workflow is evaluated.

Chat and scheduled turns use the same routine tools and Groq model. Scheduled
turns can inspect/notify/defer, but cannot edit habits or invent user context.
Illness memory can pause ordinary reminders; medication is excluded. Decisions,
next checks and the notification outbox persist in SQLite. Notification state
`requested` means the app requested native delivery, not that the user saw it.

Run offline tests from this directory:

```sh
.venv/bin/python -m unittest discover -s tests -v
```

An optional live model smoke test uses a temporary database and synthetic data:

```sh
.venv/bin/python tests/smoke_routine_model.py
.venv/bin/python tests/smoke_routine_model.py --management
.venv/bin/python tests/smoke_routine_model.py --timing
```

### Night wind-down

The personal Night plan starts nightly care at **10:30 PM**, aiming to be in bed
before **11:00 PM**. This explicit intention is separate from group labels and
habit completion targets. It runs daily in the configured timezone, including
when no Night habits have been defined. The agent can notify or defer using
`decide_checkin`; spacing, quiet hours, sickness context and bedtime are
enforced in code. Wind-down cues never mark tasks late, complete habits, infer
sleep, or add fake adherence records.

`night_plan` and tonight's `night_session` are included in `GET /routines`.
Chat can change or disable the intention with `save_night_plan`; the HTTP
equivalent is `PUT /routines/night-plan`. Changes persist across restarts.
`POST /routines/actions` can snooze a night session using `night_day`, an empty
`occurrence_ids` array, `action=snooze`, and a timezone-aware `until`. This
pauses wind-down and ordinary Night nudges, while preserving medication
reminders. Native wind-down cues offer Open Max and Snooze; they have no Done
action because starting a routine is not proof its habits were completed.

Optional live-model check: `.venv/bin/python tests/smoke_routine_model.py --night`.

### Chat tool-call recovery

Tool turns use complete, non-streaming JSON to avoid Groq's streaming tool-argument
parser failure. Invalid generations are retried once before any calls in that
generation execute; earlier successful tool results are retained rather than
replayed. The final answer still streams as normal text with tools omitted.

If recovery fails, `/messages` emits an SSE `error` event instead of crashing the
ASGI response or reporting `done`. The app ends its loading state and explains
that already completed routine changes were kept. Rebuild the app alongside the
backend update to enable this error-event handling.

Optional real-provider check using synthetic data:
`.venv/bin/python tests/smoke_routine_model.py --chat-tools`.


### Shared agent memory and wake-ups

SQLite remains the source of truth. `routine_memory` now distinguishes short-term
context from long-term preferences, with effective dates, expiry, source user
message IDs, and correction revisions. Short-term context without an expiry
ends at local midnight. Ordinary-routine pauses always have an expiry and never
pause medication. `remember_context`, `forget_context`, and `search_memory` work
across chats. Memory topics help deduplicate corrections; temporary exceptions
coexist with the durable baseline and expire independently. Explicit schedule
changes still use routine/night/settings tools; a remembered preference alone
does not override enforced quiet hours or rewrite schedules.

Dated episodic recall stores bounded original user-message excerpts, searchable
on demand. Entire transcripts are not loaded on every wake. There is no vector
service or autonomous long-term consolidation in this version: useful user facts
are saved through conversational tools, and background turns have read-only
memory access. This prevents background narration from reinforcing itself.
Corrections/forgetting suppress old source evidence from recall and model history
without erasing the visible chat transcript. Forget also clears that memory's
revision prose. Legacy memories without source IDs cannot retrospectively redact
an unidentified original message.

`agent_clock` persists a 30-minute general heartbeat and a background-turn lease.
The worker checks for work every 30 seconds. Routine deadlines, wind-down starts,
snooze expiry and agreed follow-ups can wake Max between heartbeats. Heartbeat
checks are silent unless the model finds something worth saying; they yield to
chat streaming and avoid optional check-ins within ten minutes of a user message.
Quiet hours and at least 20 minutes between proactive messages apply globally in
the worker. Coincident heartbeat/follow-up/routine reasons share one decision;
other due groups wait for subsequent eligible checks. Only promises explicitly
addressed in a message are marked addressed. `save_follow_up`, `get_follow_ups`,
and `cancel_follow_up` manage these persisted commitments; they are distinct from
recurring habits. The next heartbeat is rebased on the current time after a run,
so downtime never replays missed ticks.

Overdue habit decisions retry in 20–30 minutes and permit two consecutive model
deferrals before a bounded fallback nudge. Explicit pauses/snoozes still win.
Wind-down checks retry after 20 minutes, preserving a 10:50 PM follow-up opportunity
before the 11:00 PM bedtime cutoff. A second consecutive deferred wind-down check
uses a gentle fallback cue. A model outage leaves generic heartbeats silent and
uses existing eligibility checks for routine/promised-follow-up fallback messages.

Every proactive notification decision atomically creates an assistant message in
**Max check-ins** before exposing the desktop notification. The app refreshes chat
history while idle and opens that conversation when a notification is clicked.
Desktop states are `pending`, `blocked`, `failed`, `requested`, and `cancelled`;
`requested` means submitted to macOS, never read. Blocked/failed submissions retry
while fresh. Outbox items are revalidated against completion, snooze, pauses and
quiet hours, and expire after 20 minutes; durable chat messages remain available.
Both backend and app still need to run for desktop banners.

Inspection endpoints: `GET /routines/memory`, `/routines/follow-ups`, and
`/routines/agent-runs`. Delivery reporting uses
`POST /routines/notifications/{id}/delivery`; the old `/ack` remains compatible.

Synthetic live checks (never use the personal database):

```sh
.venv/bin/python tests/smoke_agent_memory.py
.venv/bin/python tests/smoke_agent_memory.py --wake
```

Architecture references: [OpenClaw memory](https://docs.openclaw.ai/concepts/memory-architecture),
[heartbeat](https://docs.openclaw.ai/gateway/heartbeat),
[Muse design](https://introducing-muse.com/),
[Grok Bot design](https://x.ai/news/designing-grok-bot), and
[Letta memory](https://docs.letta.com/configuration/memory).
