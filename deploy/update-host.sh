#!/usr/bin/env bash
set -euo pipefail
umask 077

archive=$1
revision=$2
mode=$3
[[ $archive =~ ^/opt/max/\.update-incoming\.[a-zA-Z0-9]+$ && $revision =~ ^[a-f0-9]{40}$ ]]
[[ $mode == activate || $mode == rehearse ]]
cd /opt/max
mkdir -p -m 700 /var/backups/max
exec 9>/var/backups/max/.cutover.lock
if ! flock -n 9; then
    rm -f -- "$archive"
    printf 'Another MAX deployment holds the update lock.\n' >&2
    exit 1
fi

stage=$(mktemp -d /opt/max/.update.XXXXXX)
backup=
former=
runtime=
quiesced=0
reused_venv=0
migrating=0
exposed=0
services=(max-web)
for service in max-worker max-telegram; do
    if systemctl is-active --quiet "$service"; then services+=("$service"); fi
done

restore() {
    systemctl stop "${services[@]}" || return
    if [[ -d "$former/backend" ]]; then
        if ((reused_venv)); then mv backend/.venv "$former/backend/.venv" || return; fi
        if [[ -d backend ]]; then mv backend "$stage/failed-backend" || return; fi
        mv "$former/backend" backend || return
    fi
    if ((migrating)); then
        local replacement
        replacement=$(mktemp "$(dirname "$database")/.max-restore.XXXXXX") || return
        cp "$backup/database.sqlite3" "$replacement" || return
        chown --reference="$database" "$replacement" || return
        chmod --reference="$database" "$replacement" || return
        rm -f -- "$database-wal" "$database-shm" || return
        mv "$replacement" "$database" || return
    fi
    systemctl start "${services[@]}" || return
    systemctl is-active "${services[@]}"
}

finish() {
    local status=$?
    trap - EXIT
    set +e
    if ((status != 0 && quiesced && !exposed)); then
        if ! (restore); then
            printf 'Automatic restore failed. See %s, %s, and %s.\n' "$backup" "$former" "$stage" >&2
            rm -f -- "$archive"
            exit "$status"
        fi
    elif ((status != 0 && exposed)); then
        printf 'Post-start verification failed. Check live writes before restoring %s. Previous backend: %s/backend\n' "$backup" "$former" >&2
    fi
    rm -rf -- "$stage"
    rm -f -- "$archive"
    if ((!exposed)) && [[ -n $runtime ]]; then
        rm -rf -- "$runtime"
    fi
    exit "$status"
}
trap finish EXIT

tar -xf "$archive" -C "$stage"
test -f "$stage/backend/wsgi.py"
test -x backend/.venv/bin/python
test ! -L backend

baseline_pid=$(systemctl show -p MainPID --value max-web)
database=$(backend/.venv/bin/python - "$baseline_pid" <<'PY'
import sys
from pathlib import Path

env = dict(item.split(b'=', 1) for item in Path(f'/proc/{sys.argv[1]}/environ').read_bytes().split(b'\0') if b'=' in item)
print(env[b'MAX_DATABASE'].decode())
PY
)
[[ $database =~ ^/var/lib/max/[a-zA-Z0-9._-]+$ && -f $database && ! -L $database ]]

probe() {
    local pid
    pid=$(systemctl show -p MainPID --value max-web)
    backend/.venv/bin/python - "$pid" <<'PY'
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

env = dict(item.split(b'=', 1) for item in Path(f'/proc/{sys.argv[1]}/environ').read_bytes().split(b'\0') if b'=' in item)
headers = {'Authorization': 'Bearer ' + env[b'MAX_API_TOKEN'].decode()}

def get(path):
    with urlopen(Request('http://127.0.0.1:8000' + path, headers=headers), timeout=15) as response:
        return json.load(response)

assert get('/health')['status'] == 'ok'
system = get('/system')
headers['X-Max-Generation'] = system['generation']
assert get('/work/tasks?limit=1')['total'] >= 0
assert get('/work/goals?limit=1')['total'] >= 0
assert 'areas' in get('/trends?days=7')['task_insights']
get('/messages')
status = get('/trial/status')
print(json.dumps([system['generation'], status['calendar']['connected']]))
PY
}

probe >"$stage/baseline.json"
expected=$(backend/.venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)[0])' <"$stage/baseline.json")
python=/opt/max/backend/.venv/bin/python
if ! cmp -s "$stage/backend/requirements.txt" backend/requirements.txt; then
    runtime=$(mktemp -d /opt/max/.max-venv.XXXXXX)
    chmod 755 "$runtime"
    "$python" -m venv "$runtime"
    "$runtime/bin/pip" install -r "$stage/backend/requirements.txt"
    ln -s "$runtime" "$stage/backend/.venv"
    python="$runtime/bin/python"
fi

snapshot() {
    "$python" - "$database" "$1" <<'PY'
import sqlite3
import sys

with sqlite3.connect(f'file:{sys.argv[1]}?mode=ro', uri=True) as source, sqlite3.connect(sys.argv[2]) as dest:
    source.backup(dest)
    assert dest.execute('PRAGMA quick_check').fetchone() == ('ok',)
PY
}

check_migration() {
    local source=$1 database_path=$2
    shift 2
    "$@" env MAX_DATABASE="$database_path" MAX_REQUIRE_GENERATION=1 MAX_API_TOKEN=fixture \
        ANTHROPIC_API_KEY=fixture PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$source" \
        "$python" - "$expected" <<'PY'
import sys
from main import create_app

client = create_app().test_client()
headers = {'Authorization': 'Bearer fixture'}
assert client.get('/system', headers=headers).json['generation'] == sys.argv[1]
headers['X-Max-Generation'] = sys.argv[1]
for path in ('/work/tasks?limit=1', '/work/goals?limit=1', '/trends?days=7', '/messages'):
    assert client.get(path, headers=headers).status_code == 200, path
PY
}

snapshot "$stage/rehearsal.sqlite3"
check_migration "$stage/backend" "$stage/rehearsal.sqlite3"
if [[ $mode == rehearse ]]; then
    printf 'Revision %s passed migration and read checks on a private SQLite copy.\n' "$revision"
    exit 0
fi

backup=$(mktemp -d /var/backups/max/update.XXXXXX)
former=$(mktemp -d /opt/max/.previous.XXXXXX)
printf '%s\n%s\n' "$database" "$former/backend" >"$backup/paths"
mv "$stage/baseline.json" "$backup/baseline.json"
printf '%s\n' "$revision" >"$stage/backend/.release-revision"
chmod 755 "$stage/backend"
printf 'Rollback files: %s (database) and %s/backend (source)\n' "$backup" "$former"

quiesced=1
systemctl stop "${services[@]}"
snapshot "$backup/database.sqlite3"
mv backend "$former/backend"
mv "$stage/backend" backend
if [[ -z $runtime ]]; then
    mv "$former/backend/.venv" backend/.venv
    reused_venv=1
fi
if [[ -f "$former/backend/.env" ]]; then cp -p "$former/backend/.env" backend/.env; fi
if [[ -d "$former/backend/models/laya" ]]; then
    mkdir -p -m 755 backend/models
    cp -a "$former/backend/models/laya" backend/models/
fi
migrating=1
check_migration /opt/max/backend "$database" runuser -u max --

# Once the public listener can receive writes, never overwrite the live database automatically.
exposed=1
systemctl start max-web
curl --retry 6 --retry-connrefused --retry-delay 1 --max-time 5 -fsS http://127.0.0.1:8000/health
probe >"$backup/activated.json"
cmp -s "$backup/baseline.json" "$backup/activated.json"
[[ $(cat backend/.release-revision) == "$revision" ]]
for service in "${services[@]:1}"; do systemctl start "$service"; done
systemctl is-active "${services[@]}"
printf 'Verified release %s with the same generation and Calendar connection state.\n' "$revision"
