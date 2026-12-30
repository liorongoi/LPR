#!/bin/bash
set -eu
unset DOCKER_CONTEXT
export DOCKER_HOST=unix:///var/run/docker.sock PATH=/opt/platewise-engine:$PATH
docker inspect -f '{{.State.Status}} {{.State.Health.Status}}' platewise-http
docker exec platewise-http python -c 'import os
print("Open in Chrome: http://"+os.environ["PW_ADDRESS"]+":"+os.environ["PLATEWISE_LOCAL_PORT"])
print("Allowed clients:",os.environ["PW_CLIENTS"])'
