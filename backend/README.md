Flask backend for Max (Python 3.12+).

Run from `backend/`:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
# Set ANTHROPIC_API_KEY in .env, then:
.venv/bin/flask --app main:create_app run --port 8000 --debug
```

The health endpoint is `http://127.0.0.1:8000/health`. In a second terminal,
start the reminder/heartbeat worker:

```sh
.venv/bin/python routine_worker.py
```

The web process initializes tables but does not launch a scheduler or local model.
The worker is a separate process; run one copy. Both load `backend/.env` using an
absolute path, independent of their working directory. `MAX_DATABASE` can select
an absolute SQLite file path (its parent directory must already exist); both
processes must use the same file. Otherwise `backend/database/data.db` is used.
Foreground/background agent turns share an advisory lock file next to the database
(`.agent.lock` suffix), so the worker still yields while chat streams across
processes. The directory must be writable. This uses Unix file locking, matching
macOS/Linux hosting.
Back up an existing database before deployment and stop writers while copying it.

Chat and scheduled turns use Claude Haiku 5.5
(`claude-haiku-5-5`) by default. Set `ANTHROPIC_MODEL` to override the model and
`ANTHROPIC_BASE_URL` to use a gateway such as UCSB AI Commons; the SDK calls its
native `/messages` endpoint. The gateway URL in `.env` is used as supplied.

The web and worker initialize one shared timeline for the apps, Telegram, and
proactive messages. See the [migration runbook](../docs/TRIAL_RUNBOOK.md#upgrade-to-the-shared-timeline)
before updating an existing server. `GET /messages?limit=50` loads the latest
page. Use exclusive `before_id` for scrollback and `after_id` for refresh.
A streamed reply identifies the persisted user message in the `conversation`
event and the persisted assistant message in `done`.

## Deploy on PythonAnywhere

1. Upload/clone the repository to `/home/YOUR_USERNAME/max`. In a Bash console:

   ```sh
   cd /home/YOUR_USERNAME/max/backend
   python3.13 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   cp .env.example .env
   ```

   Set `ANTHROPIC_API_KEY` in `.env`. Use an available Python version >=3.12 and select
   that same version in the Web tab. If you want existing history, transfer your
   SQLite database before starting the app; otherwise an empty one initializes.

2. In **Web → Add a new web app → Manual configuration**, set the virtualenv to
   `/home/YOUR_USERNAME/max/backend/.venv`. Replace the Web tab's WSGI file with:

   ```python
   import sys

   backend_path = '/home/YOUR_USERNAME/max/backend'
   if backend_path not in sys.path:
       sys.path.insert(0, backend_path)

   from wsgi import application
   ```

   Reload the web app and visit `https://YOUR_USERNAME.pythonanywhere.com/health`.
   Do not run the Flask development server to serve the deployed app.
   See [PythonAnywhere's Flask setup guide](https://help.pythonanywhere.com/pages/Flask/).

3. For proactive reminders, add an **Always-on task** with this command:

   ```sh
   /home/YOUR_USERNAME/max/backend/.venv/bin/python -u /home/YOUR_USERNAME/max/backend/routine_worker.py
   ```

   Always-on tasks require a paid account. Without the worker, chat and manual
   routine actions work, but background check-ins do not run. Restart the task
   when deploying worker changes. See [Always-on tasks](https://help.pythonanywhere.com/pages/AlwaysOnTasks/).

4. Set `Constants.API.baseURL` in `max-app/max-app/Shared/Constants.swift` to the
   HTTPS URL above and rebuild the macOS app. The app must still run for native
   notification banners. Health alone does not verify Anthropic connectivity: send a
   chat message and check `/routines` and notification polling after deployment.
   Free accounts restrict outbound hosts, so verify Anthropic access for your account;
   see [PythonAnywhere's outbound access rules](https://help.pythonanywhere.com/pages/403ForbiddenError/).

Chat remains SSE (`conversation`, text chunks, then `done` or `error`), with cache
and proxy-buffering disabled by response headers. A streaming reply occupies a
WSGI worker until it finishes; size web workers for simultaneous chat/poll requests.
Actual proxy streaming and host connectivity must be checked on the deployed site.

## Routines

Creating the Flask app creates the additive routine tables. The separate worker
checks for work every 30 seconds. No database reset is needed. The macOS app polls the notification
outbox every 15 seconds while running, including when its window is closed.
Both processes must run for v1 reminders; macOS notification permission is also
required. This does not schedule remote or phone notifications.

`GET /routines` returns groups, habit definitions, seven days of occurrence
snapshots, active memory, and settings. Group/habit creation and editing use
`POST`/`PUT /routines/groups` and `/routines/habits` (PUT includes the ID).
`POST /routines/actions` accepts occurrence IDs and done/snooze/skip; snooze
requires an absolute timestamp with a timezone. `/routines/memory` supports
create/edit/delete; `/routines/settings` updates timezone, quiet-hours end and
cutoff. Request schemas live in `routine_models.py`; JSON validation errors return HTTP
422 with a `detail` field. Flask does not provide the former automatic `/docs`.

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

Chat and scheduled turns use the same routine tools and Anthropic model. Scheduled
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

Tool turns use complete, non-streaming native Anthropic tool blocks. Invalid generations are retried once before any calls in that
generation execute; earlier successful tool results are retained rather than
replayed. The final answer streams with no tools available. Completed tool exchanges are
rendered as text data in that final request: the UCSB Bedrock gateway rejects
disabling tools while native tool blocks remain in history.

If recovery fails, `/messages` emits an SSE `error` event instead of crashing the
streaming response or reporting `done`. The app ends its loading state and explains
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
Quiet hours and outreach spacing apply to proactive nudges. Coincident
heartbeat, follow-up, and routine reasons can share one model decision. Only
the checks that the message addresses are marked addressed. The heartbeat keeps
its own next-check time and downtime never replays missed ticks.

Chat and background turns receive the current date, local time, and timezone in
their system prompt. `list_wakeups` takes inclusive, timezone-aware start and end
times and shows both persisted Max-created jobs and system wake times derived
from current routines, tasks, calendar, and review settings. These are scheduled
times. Eligibility and delivery are checked when the job runs.

`schedule_wakeup` saves a note and a time. A discretionary `check` can run
silently or defer. A background turn can create one such check before making
its decision. A foreground `reminder` sends the saved message through the normal
delivery queue, independently of the model and ordinary nudge spacing or quiet
hours. A timed calendar reminder stores the event ID and lead time, so it
follows changes in the synced calendar until delivery starts. It expires when
the event starts and takes precedence over the default heads-up for that event.
`get_wakeup` shows a job's latest decision or delivery state by ID.
`cancel_wakeup` cancels a pending Max-created job. Existing promised follow-ups
keep their original behavior and remain accessible through the legacy tools.

Overdue habit decisions retry in 20–30 minutes and permit two consecutive model
deferrals before a bounded fallback nudge. Explicit pauses/snoozes still win.
Wind-down checks retry after 20 minutes, preserving a 10:50 PM follow-up opportunity
before the 11:00 PM bedtime cutoff. A second consecutive deferred wind-down check
uses a gentle fallback cue. A model outage leaves generic heartbeats silent and
uses existing eligibility checks for routine/promised-follow-up fallback messages.

Every proactive notification decision atomically creates an assistant message in
the shared timeline before exposing the desktop notification. The app refreshes chat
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


## Goals and one-off tasks

The additive work service stores goals, standalone/linked tasks, and atomic
change history separately from routines and conversations. It is available to
foreground chat and the macOS Goals workspace. Nothing in this milestone
schedules task reminders or changes background tool permissions.

The `/work` blueprint provides goal/task lists, create/PATCH routes, status
actions, and per-record history. Lists use `items`, `total`, `limit`, `offset`;
default to 50 records and active goals/open tasks; accept `status=all` and a
literal `query`; tasks additionally support `goal_id=<id>|none`. Exact deadlines
require timezone offsets, date-only values retain their precision, and a PATCH
only changes supplied fields. Missing IDs return 404; invalid inputs return 422.

Foreground tools use the same Pydantic models and service. `create_tasks` batches
1–20 tasks atomically. Chat writes receive their provenance from an actual user
message. Deleting its conversation nulls that reference without deleting work.
History distinguishes recording time from reported completion time; reopening
preserves prior outcomes. Closing a goal never marks its tasks complete.

See [the milestone contract](../docs/WORK_MILESTONE.md) for the complete API,
behavior, validation results, and the user-observed ~100k input-token cost of the
small live acceptance run. All automated database checks use temporary databases:

```sh
.venv/bin/python -m unittest discover -s tests -p 'test_work*.py'
```
