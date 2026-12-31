#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
fail(){ echo "$*" >&2; exit 1; }
engine=no
address=''
clients=''
port=''
ask=no
while (( $# )); do
  case "$1" in
    --with-engine) engine=yes; shift ;;
    --address) address=${2:?Supply the server IP}; shift 2 ;;
    --clients) clients=${2:?Supply client IPs or networks separated by commas}; shift 2 ;;
    --port) port=${2:?Supply a port or auto}; shift 2 ;;
    *) fail "Unknown option $1" ;;
  esac
done
./check.sh
source ./network.sh
select_lan
echo 'Plain HTTP is unencrypted. Use only on a trusted, isolated network.'
echo 'Each Chrome profile gets its own job workspace. Watchlists and training examples are shared.'
echo 'Anyone with a workspace recovery file can access and delete its jobs. Keep it private.'
if [[ -t 0 && -z $port ]]; then ask=yes; fi
unset DOCKER_CONTEXT
export DOCKER_HOST=unix:///var/run/docker.sock PATH=/opt/platewise-engine:$PATH
if ! command -v docker >/dev/null; then
  [[ $engine == yes ]] || { echo 'Add --with-engine to authorize installing the bundled Docker service'; exit 1; }
  install -d /opt/platewise-engine
  tar -xzf docker.tgz -C /opt/platewise-engine --strip-components=1 --no-same-owner
  install -m 644 platewise-engine.service /etc/systemd/system/
  systemctl daemon-reload
  systemctl enable --now platewise-engine.service
  docker info >/dev/null
fi
img=platewise-offline:2.2.9-http
name=platewise-http
if docker container inspect "$name" >/dev/null 2>&1; then fail 'Already installed. Use ./status.sh or uninstall first.'; fi
docker load -i app.tar.gz
base=(--pull never --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:mode=1777 -e PW_ADDRESS="$address" -e PW_CLIENTS="$clients")
docker run --rm --network none "${base[@]}" "$img" python offline_check.py
port=$(docker run -i --rm --network host "${base[@]}" -e PW_ASK="$ask" -e PW_PORT="$port" "$img" python http_server.py --choose)
[[ $port =~ ^[0-9]+$ ]] || fail 'No port selected.'
state=/data/platewise/state
install -d -m 700 /data/platewise
if [[ ! -d $state ]]; then install -d -m 700 -o 10001 -g 10001 "$state"; fi
docker run --rm --network none "${base[@]}" -v "$state:/data:Z" "$img" python -c 'import tempfile,fcntl
with tempfile.TemporaryFile(dir="/data") as f: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)'
docker run -d --network host "${base[@]}" --restart unless-stopped --name "$name" --label app=platewise-http   -e TMPDIR=/data -e PLATEWISE_LOCAL_PORT="$port" -v "$state:/data:Z" "$img"
for n in {1..60}; do
  if docker exec "$name" python -c 'import urllib.request,sys;urllib.request.build_opener(urllib.request.ProxyHandler({})).open(sys.argv[1],timeout=2)' "http://$address:$port/health" 2>/dev/null; then
    echo "Open in Chrome on the other computers: http://$address:$port"
    exit 0
  fi
  sleep 1
done
fail "Check docker logs $name"
