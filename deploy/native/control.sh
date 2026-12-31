#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
fail(){ echo "$*" >&2; exit 1; }
[[ $EUID != 0 && $(uname -sm) == 'Linux x86_64' ]] || fail 'Use a normal Linux x64 user.'
unset PYTHONHOME PYTHONPATH PLATEWISE_ORIGIN PLATEWISE_ADMINS
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
py="$PWD/.venv/bin/python3.12"
v=$(getconf GNU_LIBC_VERSION)
[[ $v =~ ^glibc\ 2\.([0-9]+)$ && ${BASH_REMATCH[1]} -ge 28 ]] || fail 'Requires glibc 2.28 or newer'
if (( BASH_REMATCH[1]>=36 )); then export LD_LIBRARY_PATH="$PWD/support${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"; fi
for lib in "$PWD"/.venv/lib/python3.12/site-packages/nvidia/*/lib; do export LD_LIBRARY_PATH="$lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"; done
export PLATEWISE_DATA="$(dirname "$PWD")/platewise-native-state"
running(){
 [[ -r pid ]] && read -r pid <pid && [[ $pid =~ ^[0-9]+$ && $(readlink "/proc/$pid/cwd") == "$PWD" ]] && grep -aq 'http_server.py' "/proc/$pid/cmdline"
}
cmd=$(basename "$0" .sh)
case "$cmd" in
check|install)
 for tool in ip sha256sum nohup grep; do command -v "$tool" >/dev/null || fail "Missing $tool"; done
 sha256sum --quiet -c SHA256SUMS
 [[ ! -L $PLATEWISE_DATA ]] || fail 'Unexpected data symlink.'
 mkdir -p "$PLATEWISE_DATA"
 [[ -O $PLATEWISE_DATA ]] || fail 'Choose a private writable installation folder.'
 chmod 700 "$PLATEWISE_DATA"
 "$py" offline_check.py
 [[ $cmd == install ]] || exit 0
 if running; then fail 'Stop first with ./stop.sh'; fi
 "$py" setup_network.py "${1:-}" "${2:-}"
 exec ./start.sh ;;
uninstall)
 ./stop.sh
 echo "Data retained at $PLATEWISE_DATA"
 [[ -f .pw230-native && $PWD == */Platewise-Linux-L40S-2.3.2 ]] || fail 'Unexpected installation path.'
 read -r -p "Remove application directory $PWD? Type REMOVE: " ok
 [[ $ok == REMOVE ]] || exit 1
 dir=$PWD
 cd ..
 rm -rf -- "$dir"
 exit ;;
stop)
 if running; then
  kill "$pid"
  for i in {1..30}; do if ! running; then break; fi; sleep 1; done
  if running; then fail 'Still running'; fi
 fi
 echo 'Stopped'; exit ;;
start|status)
 mapfile -t conf <listener
 export PW_ADDRESS="${conf[0]}" PW_CLIENTS="${conf[1]}" PLATEWISE_LOCAL_PORT="${conf[2]}" TMPDIR="$PLATEWISE_DATA"
 url="http://$PW_ADDRESS:$PLATEWISE_LOCAL_PORT"
 if [[ $cmd == start ]]; then
  if running; then fail 'Already running'; fi
  nohup "$py" http_server.py >server.log 2>&1 </dev/null &
  echo $! >pid
  sleep 1
 fi
 for i in {1..45}; do
  running || fail 'Stopped. Check server.log'
  if "$py" -c 'import sys,urllib.request as u; u.build_opener(u.ProxyHandler({})).open(sys.argv[1],timeout=2)' "$url/health" 2>/dev/null; then
   echo "Open $url in Chrome. HTTP is unencrypted. Use a trusted isolated LAN only."
   exit
  fi
  sleep 1
 done
 fail 'Not ready. Check server.log' ;;
*) fail 'Run install.sh, check.sh, start.sh, stop.sh, status.sh or uninstall.sh' ;;
esac
