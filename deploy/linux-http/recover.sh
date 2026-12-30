#!/bin/bash
set -euo pipefail
umask 077
[[ $EUID == 0 ]] || { echo 'Use sudo.'; exit 1; }
[[ ${1:-} =~ ^[a-f0-9]{32}$ ]] || { echo 'Usage: sudo ./recover.sh JOB_ID'; exit 2; }
unset DOCKER_CONTEXT
export DOCKER_HOST=unix:///var/run/docker.sock PATH=/opt/platewise-engine:$PATH
out=$(mktemp /data/Platewise-recovery-XXXXXXXX)
trap 'rm -f -- "$out"' EXIT
docker exec platewise-http python http_server.py --recover "$1" > "$out"
[[ $(wc -c < "$out") -eq 141 ]]
mv -n "$out" "$out.pwkey"
[[ ! -e "$out" ]]
trap - EXIT
echo "Private file: $out.pwkey. Verify ownership before handing over access to the entire workspace."
