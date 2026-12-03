#!/usr/bin/env bash
# Render the ORIGINAL | 100% CODE side-by-side film.  usage: gen/film.sh [name]
cd "$(dirname "$0")/.." || exit 1
python3 gen/code-lines.py >/dev/null || exit 1
npx remotion render src/index.ts Compare "out/${1:-side-by-side}.mp4" --concurrency=4 --log=error
