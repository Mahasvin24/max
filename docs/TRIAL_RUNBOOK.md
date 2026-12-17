# Hosted Max operations

A single Linux host runs Caddy, Gunicorn, one scheduler, and one Telegram bridge. The service code lives at `/opt/max/backend`, configuration at `/etc/max.env`, and SQLite under `/var/lib/max`. The environment file should be root-owned and mode 0600. Keep model, API, Google and bridge credentials there. Use separate API and bridge tokens. The Flask listener stays on loopback.

## Rehearse a release

1. Run the backend and Swift suites and build `max-app` and `MaxPhone` in Xcode.
2. With a fresh local store, verify Chat, Tasks, Goals and Calendar. Confirm a plan and check its work block in Calendar.
3. Exercise the synthetic cutover and reminder fixtures. Confirm that the new generation rejects the old header and an old Telegram update cannot create a row. Exercise quiet, expired, retry, and uncertain delivery outcomes.
4. Verify the launchable Mac and current iPhone clients before switching their endpoint. Both use `GET /system` and the shared chat contract.

## Fresh hosted cutover

Use the approved SSH target and an exact tested commit.

```sh
./deploy/clean-cutover.sh root@max.mahasvin.dev COMMIT
```

The launcher uploads only the committed backend and deployment scripts. The host runs a fresh SQLite preflight, stops all three old services, and makes a private SQLite backup and configuration snapshot. It swaps the source directory, activates a separate fresh database and enables request generation fencing. It verifies the hosted API has an empty workspace and rejects an old generation before restarting the worker and bridge.

The old database path and original release remain available for rollback. Keep the path printed by the cutover. A failed activation restores the previous web service with outbound transports paused. Recovery copies the private SQLite snapshot before cancelling old pending delivery.

For an ordinary update within the active generation, use `./deploy/update-droplet.sh TARGET COMMIT`. It restarts the services without switching databases.

## After activation

- Connect the current clients to the hosted URL. If a client has cached an earlier generation, save the connection again in Settings, then reopen Chat. A current client fetches a generation before issuing writes.
- Open Settings → Integrations → Connect Google Calendar and complete Google’s consent flow. The worker reads the authorized primary calendar and rebuilds Max’s cache. Check the Calendar connection status and one known upcoming event.
- Check Telegram status in Settings. A newly sent private Telegram message should appear once in Chat. The bridge discards updates timestamped at or before the cutover watermark.
- From the current client, request a reminder near the current time. Verify the wake and the one expected delivery. Review `/data/wakes` and Settings if the reminder expires or delivery is uncertain.

## Restore

Run the rollback script in the exact directory recorded during activation.

```sh
ssh root@max.mahasvin.dev 'bash /var/backups/max/clean-cutover.EXAMPLE/restore.sh'
```

The restore script brings the previous web service back and stops the old worker and bridge. Review their queued work and Telegram backlog before re-enabling them. The release database remains separately available for investigation.

## Services and logs

```sh
systemctl is-active max-web max-worker max-telegram
journalctl -u max-web -u max-worker -u max-telegram --since '20 minutes ago'
```

Use the [backend reference](../backend/README.md) for the API and the [tool reference](TOOLS.md) for model behavior.
