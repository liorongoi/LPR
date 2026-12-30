#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
fail(){ echo "Check failed. $*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Use sudo ./check.sh'
[[ $(uname -sm) == 'Linux x86_64' ]] || fail 'Linux x86_64 required'
for tool in ip tar gzip sha256sum df awk install chmod stat; do command -v "$tool" >/dev/null || fail "Missing $tool"; done
sha256sum --check --quiet SHA256SUMS || fail 'Damaged kit'
[[ -d /data && ! -L /data && -w /data ]] || fail 'Use a writable /data directory'
for path in /data/platewise /data/platewise/state; do
  [[ ! -L $path && ( ! -e $path || -d $path ) ]] || fail "Unexpected path $path"
done
[[ ! -d /data/platewise || $(stat -c %u /data/platewise) == 0 ]] || fail '/data/platewise must belong to root'
[[ ! -d /data/platewise/state || $(stat -c %u /data/platewise/state) == 10001 ]] || fail 'Existing state directory has the wrong owner'
[[ $(df -Pk /data | awk 'END{print $4}') -ge 3145728 ]] || fail 'Provide 3 GiB free plus space for uploads'
unset DOCKER_CONTEXT
export DOCKER_HOST=unix:///var/run/docker.sock PATH=/opt/platewise-engine:$PATH
if command -v docker >/dev/null; then
  docker info >/dev/null || fail 'Start the local Docker service and run as root'
  storage=$(docker info -f '{{.DockerRootDir}}')
  [[ $(docker info -f '{{.OSType}}') == linux ]] || fail 'Linux containers required'
else
  command -v systemctl >/dev/null && [[ -d /run/systemd/system ]] || fail 'Install Docker or use systemd'
  command -v iptables >/dev/null || fail 'Host iptables required for bundled Docker'
  [[ -e /sys/fs/cgroup ]] || fail 'Enable cgroups'
  [[ ! -S /var/run/docker.sock && ! -e /opt/platewise-engine && ! -e /var/lib/docker ]] || fail 'Existing Docker state found. Restore your managed Docker installation.'
  storage=/var/lib
  echo 'Bundled Docker Engine required. Add --with-engine to install.sh.'
fi
[[ $(df -Pk "$storage" | awk 'END{print $4}') -ge 3145728 ]] || fail 'Provide 3 GiB free for installation plus job storage'
echo 'Prerequisites and package checks passed.'
