# Max backend

The Flask web server and the scheduler share one SQLite database. Use Python 3.11 or newer. Install `requirements.txt` in a virtual environment and put the provider configuration in `backend/.env` or the process environment. For a disposable development run choose a new path.

```sh
cd backend
export MAX_DATABASE="$(mktemp /tmp/max-dev.XXXXXX)"
export MAX_TIMEZONE=America/Los_Angeles
. .venv/bin/activate
python -m flask --app wsgi:application run --port 8000
```

In another terminal, use the same database path and run `python worker.py`. Start `telegram_bridge.py` only when you intend to use the authorized Telegram bot. Configure its paired chat and bridge credential separately from the app API credential. The default local store is `backend/database/max.sqlite3`.

## Source layout

| Owner | Code |
| --- | --- |
| Chat | `features/chat` owns the shared transcript, forms, saved memory, and compaction |
| Tasks and Goals | `features/work` owns work records, history, trends, and scheduling queries |
| Calendar | `features/calendar` owns the Google cache, attendance, calendar trends, work blocks, and versioned plans |
| Wakes | `features/wakes` owns the queue, task snoozes, model decisions, and change receipts |
| Shared | `database` owns SQLite connections, settings, and delivery. `agent` owns model transport, tool discovery, and turn serialization. `routers` adapts those features to HTTP. |

`main.create_app()` initializes the store. `worker.py` runs separately from Gunicorn. The task planner and reports read the canonical work and Calendar stores. The [tool reference](../docs/TOOLS.md) describes inputs, outputs, examples, and authority.

## API behavior

- `GET /system` returns the database generation and local time zone. When generation fencing is enabled, app requests send that value in `X-Max-Generation` along with the configured bearer token.
- `GET /messages` pages the recent timeline. `POST /messages` streams the saved user row as `accepted`, text as ordinary SSE data, and the saved reply as `done`. An incomplete turn emits a terminal `error`.
- `/chat/forms/submit` and `/chat/forms/discard` use the card ID and revision. Versioned plan confirmation applies work and blocks atomically.
- `/data/overview` inventories Max’s data. `/data/archive` reads compacted original chat. The archive and work clear endpoints require the displayed preview token. Forgetting a saved memory suppresses the source in model recall.
- `/data/wakes` shows wake history, including missed reminders. The bridge and app claim outbound notifications from a durable queue. Acknowledgment means submission to Telegram or the operating system. An uncertain send remains recorded for review.

## Scheduling and memory

The worker checks the durable queue every ten seconds. It wakes Max every six hours and schedules deadline, workload, and user-requested checks. It supplies state and private notes. Max chooses whether to send a message. Task snoozes suppress automatic wakes on that task and trigger one reassessment at expiry. Explicit reminders retry until the earlier of their stated expiry or one hour after their due time.

Quiet hours default to 11 PM through 7:30 AM in the configured time zone. A user-requested reminder can go out during quiet hours. The scheduler rechecks source eligibility and expiry when publishing and before transport claim.

Ordinary model context and transcript search use the last 24 hours. Every six hours, the model compacts eligible older messages. Accepted checkpoints and memory from user evidence commit together with the cursor. Original chat remains available in the archive until it is cleared. Temporary memories expire at local midnight by default.

## Verification

```sh
PYTHONPATH=backend ANTHROPIC_API_KEY=fixture backend/.venv/bin/python -m unittest discover -s backend/tests
PYTHONPATH=backend backend/.venv/bin/python -m agent.tool_reference > docs/TOOLS.md
```

The hosted procedures are in the [runbook](../docs/TRIAL_RUNBOOK.md).
