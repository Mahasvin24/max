#!/usr/bin/env bash
# Activate a committed release with a fresh SQLite generation on the Max host.
set -euo pipefail

if [[ $# -ne 2 ]]; then
    printf 'Usage: %s SSH_TARGET GIT_REVISION\n' "$0" >&2
    exit 2
fi
target=$1
cd "$(dirname "$0")/.."
revision=$(git rev-parse --verify "$2^{commit}")
bundle=$(mktemp)
trap 'rm -f "$bundle"' EXIT
git archive --format=tar "$revision" backend deploy/max-worker.service deploy/cutover-host.sh ':(exclude)backend/database/data.db' >"$bundle"
ssh_options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10)
incoming=$(ssh "${ssh_options[@]}" "$target" 'umask 077; mktemp /opt/max/.incoming.XXXXXX')
[[ $incoming =~ ^/opt/max/\.incoming\.[a-zA-Z0-9]+$ ]]
scp -q "${ssh_options[@]}" "$bundle" "$target:$incoming"
tar -xOf "$bundle" deploy/cutover-host.sh |
    ssh "${ssh_options[@]}" "$target" "bash -s -- '$incoming' '$revision'"
