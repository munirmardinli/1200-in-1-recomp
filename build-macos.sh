#!/bin/sh
# Build the macOS player kit on this Mac.
# No ROM is used. The first start builds the game from the player's own dump.
#
# ./build-macos.sh
# ./build-macos.sh --play
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PLAY=0

for arg in "$@"; do
  case "$arg" in
    --play) PLAY=1 ;;
    --help|-h)
      echo "usage: ./build-macos.sh [--play]"
      exit 0
      ;;
    *)
      echo "unexpected argument: $arg" >&2
      echo "usage: ./build-macos.sh [--play]" >&2
      exit 1
      ;;
  esac
done

if [ "$(uname -s)" != "Darwin" ]; then
  echo "build-macos.sh runs on macOS" >&2
  exit 1
fi

cd "$ROOT"

if [ "$PLAY" -eq 1 ]; then
  ROM=""
  while IFS= read -r candidate; do
    if [ -n "$candidate" ] && [ -f "$candidate" ]; then
      ROM=$candidate
      break
    fi
  done <<EOF
$(find game -maxdepth 1 -type f \( -iname '*.nes' \) -print)
EOF
  if [ -z "$ROM" ]; then
    echo "put your .nes dump in game/" >&2
    exit 1
  fi
  python3 tools/prepare.py --rom "$ROM"
  exit 0
fi

python3 tools/release.py
