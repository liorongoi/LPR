#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
unset DOCKER_CONTEXT
export DOCKER_HOST=unix:///var/run/docker.sock PATH=/opt/platewise-engine:$PATH
[[ $(docker inspect -f '{{index .Config.Labels "app"}}' platewise-http) == platewise-http ]]
docker stop -t 60 platewise-http
docker rm platewise-http
docker image rm platewise-offline:2.2.9-http || echo 'Image still in use or absent.'
echo 'Application removed. Saved data stays in /data/platewise/state. Docker stays installed.'
