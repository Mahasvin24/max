# Max personal trial

## Prepare the Droplet

Use one Linux Droplet with DNS for Max, Python 3.11 or newer, SQLite, and Caddy. Install the code in `/opt/max`, create an unprivileged `max` system user, and give that user write access to `/var/lib/max`. Keep the application source and systemd units root-owned. Keep ports 80 and 443 available for Caddy and restrict SSH to your administrative access.

Create `/opt/max/backend/.venv` and install `backend/requirements.txt` plus Gunicorn. Install the three units in `/etc/systemd/system`. Copy `deploy/max.env.example` to the root-owned `/etc/max.env` with mode 0600. Generate distinct random API and bridge tokens and enter them there with the model credentials. Keep the Flask listener on loopback. Set the actual domain in Caddy and reload it.

Configure a Google OAuth web client with the exact HTTPS callback from the env file. Enable Calendar API and allow the account that owns the personal calendar. In **Settings → Integrations**, save the server URL and API token, then choose **Connect Google Calendar** and grant consent. On Mac, open Settings with the gear beside your name. On iPhone, open it from **More**. Reconnect from the same screen if Google revokes the grant.


## Rehearse and cut over

1. Stop the old scheduler before exporting the final database. Use the SQLite backup API or `sqlite3 OLD_DB ".backup '/secure/path/max-backup.sqlite3'"`. Keep a copy independent of the Droplet. Backups contain personal data and may include the Google refresh token.
2. Test the new backend with a disposable copy of the old database. Start just the Flask app with `MAX_DATABASE` pointed at the copy. Check `PRAGMA integrity_check`, the shared chat, goals/tasks, and routines. Keep the rehearsal scheduler and bridge off.
3. With the new services stopped, install the final copy at `MAX_DATABASE` and give `max` ownership. Start the web service and check `/health` and authenticated `/trial/status`. Start one worker and then the bridge. Enable the three units after verification. Set the Droplet’s server URL in **Settings → Integrations** on Mac and iPhone.
4. In Xcode open the shared `MaxPhone` scheme, select your Personal Team and a unique bundle identifier if required, and build to the phone. Reinstall when free signing expires. Open Calendar and grant Always Location for attendance. Telegram handles background conversational delivery.

For rollback, stop the three new units before restarting the old worker. Export the current database before restoring anything. Preserve new trial data for reconciliation if reverting to the pre-cutover snapshot. Restore into a stopped service and verify integrity before restarting. Before bringing a restored worker online, expire obsolete queued outreach. Treat restored in-flight sends as uncertain and verify any recently submitted messages in Telegram before retrying.

## Upgrade to the shared timeline

1. Rehearse startup against a disposable SQLite backup with the worker and bridge off. Check `PRAGMA integrity_check` and `PRAGMA foreign_key_check`. Verify that app and Telegram history appear under one conversation and that message IDs and timestamps match the backup.
2. Stop `max-telegram`, `max-worker`, and `max-web` before upgrading the live database. Back up the SQLite file configured by `MAX_DATABASE` using SQLite's backup command. Keep the backup private. Install the same release for all three services.
3. Start `max-web` first and check `/health` and authenticated `GET /messages?limit=50`. If startup reports multiple submitting calendar forms, use the previous release to reconcile those submissions and repeat the backup before retrying. Start `max-worker` and `max-telegram` after the web check passes.
4. Rebuild both apps. Send one message in an app and one in Telegram. Check all four messages on Mac and iPhone, and confirm that the Telegram reply was delivered once. Scroll back and verify that an older message keeps its timestamp. Open and submit a form from the timeline.

## Verify the live trial

- Check `/trial/status` for Calendar sync age, Telegram heartbeat, uncertain sends, and model token totals. Inspect the units with `systemctl status` and `journalctl -u max-web -u max-worker -u max-telegram`.
- Confirm a plan in one app, then open the other app and inspect the same plan and schedule. With the Mac off, receive a scheduled Telegram message and reply with an outcome. Verify it in Progress and ask about it in the shared chat.
- Use a timed calendar event with a resolvable address for the attendance test. Open the iPhone app beforehand so it can register the venue. Visit while it is backgrounded, try an offline arrival and later upload, and verify that a missed signal stays unknown. Verify that a manual correction wins.
- Exercise an expired Google grant, bridge disconnect, and model outage before relying on the trial. Review recovery and recorded token usage after the test.

## Run a local rehearsal

Set `MAX_DATABASE` to a new file in a temporary directory and use the backend virtual environment. With model credentials configured, run `cd backend && .venv/bin/flask --app wsgi run --port 8000` and launch `max-app` from Xcode. Max defaults to `http://127.0.0.1:8000`. Start a separate `routine_worker.py` process with the same environment to exercise scheduled actions. Use a fixture calendar or an explicitly connected test calendar. A physical iPhone needs a reachable HTTPS endpoint configured in **Settings → Integrations**.

Set review times and delivery in chat, for example “Send check-ins in the app, start morning planning at 8 AM, and schedule the weekly review for Sunday at 5 PM.” Set a routine baseline by naming the habit and its agreed percentage. For plan agreement in chat, Max supplies the plan ID and exact revision in the confirmation phrase. The Plans view shows that revision before its Confirm action.

## Read Trends

Open **Settings → Trends** to see results in the server’s routine time zone. For a chosen habit, adherence
is completed occurrences divided by completed occurrences plus explicit skips.
A cutoff without a check-off, an older skip with unknown reason, and a pending
occurrence appear as unknown. Archive closures and days without an occurrence
remain visible in the daily detail. No occurrence can mean an off day or a gap
in collection. Archived habits remain selectable. The baseline shown is the
current agreed baseline.

Task activity uses the reported completion date or time when available.
Reopenings use their recording time. Weeks start on Monday, and the first and
last weeks can be partial. The goal filter uses the link recorded at the time of
the action. The current tasks list uses the current link and status.

The existing `/progress` endpoint retains its original adherence calculation.
Trends uses `GET /trends?days=7|30|90`, with optional `habit_id` and `goal_id`
filters. Each chart bucket contains the records behind its count. Future
attendance and planned-time charts can use newly preserved event snapshots and
replaced work blocks. Existing historical gaps cannot be reconstructed reliably.

## Use Telegram on your phone

Create a bot with Telegram’s [BotFather](https://t.me/BotFather) using `/newbot`.
Set `MAX_TELEGRAM_BOT_TOKEN` in the Droplet’s `/etc/max.env`. Leave the bot token
in that file and keep the existing `MAX_BRIDGE_TOKEN`. The Telegram bridge uses
outbound polling and uses Max’s private loopback API.

On the Droplet, get your private chat ID:

```bash
systemd-run --pty --wait --collect -p User=max -p EnvironmentFile=/etc/max.env \
  /opt/max/backend/.venv/bin/python /opt/max/backend/telegram_bridge.py --pair
```

Open your bot in Telegram and send the exact `/start` command printed in the
terminal. Copy the printed `MAX_TELEGRAM_CHAT_ID=...` into `/etc/max.env`.
Install and start the service:

```bash
install -m 644 /opt/max/deploy/max-telegram.service /etc/systemd/system/
systemctl daemon-reload
systemctl restart max-web max-worker
systemctl enable --now max-telegram
```

Send the bot a test message from your private chat. Telegram is the default reminder channel. The Mac app receives reminders when Telegram is offline or app delivery is selected. The Mac app
remains available for chat, routines, plans, and Trends. Telegram can be the
phone interface without installing the Max iPhone app.

## Update the existing Droplet

For the shared timeline release, follow the [migration steps](#upgrade-to-the-shared-timeline) before using this script. Commit the backend changes on your Mac, then run:

```bash
./deploy/update-droplet.sh root@max.mahasvin.dev
```

This uploads the committed backend from `HEAD` and restarts Max's running
services. It preserves the server database, environment file, virtual
environment, and service definitions. Pass a commit or tag as the second
argument to deploy that version. Apply systemd unit changes separately.
The script overlays files, so remove obsolete server files separately when a
release deletes or renames a backend module. A code rollback does not reverse
database migrations.

The current installation in `/opt/max` was uploaded as an archive. It has no
Git checkout. This command uses the Mac's SSH access and works without giving
the server GitHub credentials. GitHub can still be the source of truth for
committed versions.
