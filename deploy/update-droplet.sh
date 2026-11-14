#!/usr/bin/env bash
# Deploy the backend from a committed revision using the Mac's existing SSH access.
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "Usage: $0 SSH_TARGET [GIT_REVISION]" >&2
  exit 2
fi

target=$1
cd "$(dirname "$0")/.."
revision=$(git rev-parse --verify "${2:-HEAD}^{commit}")
echo "Deploying $revision to $target"

git archive --format=tar "$revision" backend ':(exclude)backend/database/data.db' |
  ssh "$target" 'set -eu
    cd /opt/max
    stage=$(mktemp -d /opt/max/.update.XXXXXX)
    trap '"'"'rm -rf "$stage"'"'"' EXIT
    tar -xf - -C "$stage"
    test -f "$stage/backend/wsgi.py"
    test -x backend/.venv/bin/python
    if ! cmp -s "$stage/backend/requirements.txt" backend/requirements.txt; then
      backend/.venv/bin/pip install -r "$stage/backend/requirements.txt"
    fi
    cp -R "$stage/backend/." backend/
    systemctl restart max-web
    curl --retry 6 --retry-connrefused --retry-delay 1 --max-time 5       -fsS http://127.0.0.1:8000/health
    echo
    for service in max-worker max-telegram; do
      if systemctl is-active --quiet "$service"; then
        systemctl restart "$service"
        systemctl is-active "$service"
      fi
    done'
