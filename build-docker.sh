#!/bin/sh
# Build the Linux x86-64 player kit in Docker.
# No ROM is mounted. The first start builds the game from the player's dump.
#
# ./build-docker.sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is required for the Linux build" >&2
  exit 1
fi

IMAGE=in1200-linux-builder

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker build --platform linux/amd64 \
    -f "$ROOT/packaging/docker/Dockerfile" \
    -t "$IMAGE" \
    "$ROOT/packaging/docker"
fi

docker run --rm --platform linux/amd64 \
  -v "$ROOT:/work" \
  -w /work \
  "$IMAGE" \
  bash -lc '
    set -eu
    git config --global --add safe.directory /work
    git config --global --add safe.directory /work/nesrecomp
    git config --global --add safe.directory /work/recomp-ui
    python3 tools/release.py
  '
