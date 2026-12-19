#!/usr/bin/env bash
# Deploy the backend from an exact commit to the current hosted generation.
set -euo pipefail

if [[ $# -lt 1 || $# -gt 3 || ( $# -eq 3 && $3 != --rehearse ) ]]; then
    printf 'Usage: %s SSH_TARGET [GIT_REVISION [--rehearse]]\n' "$0" >&2
    exit 2
fi

target=$1
cd "$(dirname "$0")/.."
revision=$(git rev-parse --verify "${2:-HEAD}^{commit}")
mode=activate
if [[ ${3:-} == --rehearse ]]; then mode=rehearse; fi
bundle=$(mktemp)
trap 'rm -f "$bundle"' EXIT
git archive --format=tar "$revision" backend deploy/update-host.sh ':(exclude)backend/database/data.db' >"$bundle"
ssh_options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10)
incoming=$(ssh "${ssh_options[@]}" "$target" 'umask 077; mktemp /opt/max/.update-incoming.XXXXXX')
[[ $incoming =~ ^/opt/max/\.update-incoming\.[a-zA-Z0-9]+$ ]]
if ! scp -q "${ssh_options[@]}" "$bundle" "$target:$incoming"; then
    ssh "${ssh_options[@]}" "$target" "rm -f -- '$incoming'"
    exit 1
fi
tar -xOf "$bundle" deploy/update-host.sh |
    ssh "${ssh_options[@]}" "$target" "bash -s -- '$incoming' '$revision' '$mode'"
