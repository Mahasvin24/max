#!/usr/bin/env bash
# Invoked by clean-cutover.sh on the single Max service host.
set -euo pipefail
umask 077

archive=$1
revision=$2
[[ $archive =~ ^/opt/max/\.incoming\.[a-zA-Z0-9]+$ && $revision =~ ^[a-f0-9]{40}$ ]]
mkdir -p -m 700 /var/backups/max
exec 9>/var/backups/max/.cutover.lock
flock -n 9
cd /opt/max
stage=$(mktemp -d /opt/max/.stage.XXXXXX)
backup=$(mktemp -d /var/backups/max/clean-cutover.XXXXXX)
former=$(mktemp -d /opt/max/.previous.XXXXXX)
services=(max-web max-worker max-telegram)
recovery_needed=0

on_exit() {
    local status=$?
    trap - EXIT
    rm -rf -- "$stage"
    rm -f -- "$archive"
    if ((status != 0 && recovery_needed)); then
        printf 'Activation failed. Restoring the previous web service with scheduled delivery paused.\n' >&2
        bash "$backup/restore.sh" || printf 'Automatic restore failed. Snapshot is %s\n' "$backup" >&2
    fi
    exit "$status"
}
trap on_exit EXIT

tar -xf "$archive" -C "$stage"
test -f "$stage/backend/wsgi.py"
test -f "$stage/backend/worker.py"
test -x /opt/max/backend/.venv/bin/python
cmp -s "$stage/backend/requirements.txt" /opt/max/backend/requirements.txt
old_database=$(awk -F= '$1=="MAX_DATABASE" {print substr($0,index($0,"=")+1)}' /etc/max.env)
[[ $old_database =~ ^/var/lib/max/[a-zA-Z0-9._-]+$ && -f $old_database ]]
new_database="/var/lib/max/max-${revision:0:12}-$(date -u +%s).sqlite3"
test ! -e "$new_database"

MAX_DATABASE="$stage/preflight.sqlite3" MAX_REQUIRE_GENERATION=1 ANTHROPIC_API_KEY=fixture PYTHONPATH="$stage/backend" \
    /opt/max/backend/.venv/bin/python - <<'PY'
from main import create_app

client = create_app().test_client()
assert client.get('/health').status_code == 200
generation = client.get('/system').json['generation']
assert client.get('/work/tasks').status_code == 409
header = {'X-Max-Generation': generation}
assert client.get('/work/tasks', headers=header).json['total'] == 0
assert client.get('/data/overview', headers=header).json['archive_count'] == 0
PY

install -m 600 /etc/max.env "$backup/max.env"
install -m 644 /etc/systemd/system/max-worker.service "$backup/max-worker.service"
cat >"$backup/paths" <<EOF
old_database=$old_database
former=$former
EOF
cat >"$backup/restore.sh" <<'BASH_RESTORE'
#!/bin/bash
set -euo pipefail
umask 077
backup=$(dirname "$0")
source "$backup/paths"
systemctl stop max-telegram max-worker max-web
if [[ -d "$former/backend" ]]; then
    if [[ -d /opt/max/backend ]]; then
        failed=$(mktemp -d /opt/max/.failed.XXXXXX)
        if [[ -d /opt/max/backend/.venv ]]; then mv /opt/max/backend/.venv "$former/backend/.venv"; fi
        mv /opt/max/backend "$failed/backend"
    fi
    mv "$former/backend" /opt/max/backend
fi
install -m 600 "$backup/max.env" /etc/max.env
install -m 644 "$backup/max-worker.service" /etc/systemd/system/max-worker.service
if [[ -s "$backup/previous.sqlite3" ]]; then
    staged=$(mktemp /var/lib/max/.restore.XXXXXX)
    cp "$backup/previous.sqlite3" "$staged"
    chown max:max "$staged"
    rm -f -- "$old_database-wal" "$old_database-shm"
    mv "$staged" "$old_database"
fi
/opt/max/backend/.venv/bin/python - "$old_database" <<'PY'
import sqlite3
import sys

with sqlite3.connect(sys.argv[1]) as conn:
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='outreach'").fetchone():
        conn.execute("UPDATE outreach SET state='cancelled' WHERE state IN ('pending','ready','sending')")
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='routine_decisions'").fetchone():
        conn.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE delivery_state='pending'")
PY
systemctl daemon-reload
systemctl disable max-worker max-telegram
systemctl start max-web
curl --retry 6 --retry-connrefused --retry-delay 1 --max-time 5 -fsS http://127.0.0.1:8000/health
printf '\nPrevious web service restored. The previous worker and bridge remain stopped.\n'
BASH_RESTORE
chmod 700 "$backup/restore.sh"
printf 'Private rollback snapshot directory %s\n' "$backup"

recovery_needed=1
systemctl stop max-telegram max-worker max-web
/opt/max/backend/.venv/bin/python - "$old_database" "$backup/previous.partial" <<'PY'
import sqlite3
import sys

with sqlite3.connect(f'file:{sys.argv[1]}?mode=ro', uri=True) as source:
    with sqlite3.connect(sys.argv[2]) as snapshot:
        source.backup(snapshot)
        assert snapshot.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
PY
mv "$backup/previous.partial" "$backup/previous.sqlite3"

mv /opt/max/backend "$former/backend"
mv "$stage/backend" /opt/max/backend
mv "$former/backend/.venv" /opt/max/backend/.venv
if [[ -f "$former/backend/.env" ]]; then cp -p "$former/backend/.env" /opt/max/backend/.env; fi
awk '$0 !~ /^(MAX_DATABASE|MAX_REQUIRE_GENERATION)=/' "$backup/max.env" >"$stage/max.env"
printf '\nMAX_DATABASE=%s\nMAX_REQUIRE_GENERATION=1\n' "$new_database" >>"$stage/max.env"
install -m 600 "$stage/max.env" /etc/max.env
install -m 644 "$stage/deploy/max-worker.service" /etc/systemd/system/max-worker.service
systemctl daemon-reload

systemctl start max-web
curl --retry 6 --retry-connrefused --retry-delay 1 --max-time 5 -fsS http://127.0.0.1:8000/health
printf '\n'
/opt/max/backend/.venv/bin/python - "$(systemctl show -p MainPID --value max-web)" <<'PY'
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

environment = dict(item.split(b'=', 1) for item in Path(f'/proc/{sys.argv[1]}/environ').read_bytes().split(b'\0')
                   if b'=' in item)
headers = {'Authorization': 'Bearer ' + environment[b'MAX_API_TOKEN'].decode()}

def get(path, extra=None):
    request = Request('http://127.0.0.1:8000' + path, headers=headers | (extra or {}))
    with urlopen(request, timeout=10) as response:
        return json.load(response)

generation = get('/system')['generation']
try:
    get('/data/overview', {'X-Max-Generation': '12700000000000000000000000000000'})
    raise RuntimeError('The service accepted a stale generation')
except HTTPError as error:
    assert error.code == 409
current = {'X-Max-Generation': generation}
overview = get('/data/overview', current)
assert all(overview[key] == 0 for key in ('tasks', 'goals', 'recent_count', 'archive_count', 'work_blocks', 'synced_events'))
assert not overview['memories']
assert not get('/messages', current)
assert not get('/trial/status', current)['calendar']['connected']
print('Verified empty hosted workspace, active generation and stale-client rejection.')
PY
systemctl start max-worker max-telegram
systemctl is-active "${services[@]}"
recovery_needed=0
printf 'Activated Max revision %s\n' "$revision"
