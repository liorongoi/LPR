#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mode=$1
shift
args=(--rm --pull never -i --read-only --network host --user 0 --cap-drop ALL --cap-add NET_BIND_SERVICE --security-opt no-new-privileges -v "$PWD/ports.py:/ports.py:ro")
site=()
if [[ $mode != local ]]; then
  args+=(-v /etc/platewise/directory.json:/directory.json:ro)
  site=(--site /directory.json)
fi
docker run "${args[@]}" platewise-offline:2.2.7-local python -B /ports.py "${site[@]}" "$@"
