#!/usr/bin/env bash
# Render the remake as out/<tag>.mp4 and score it.  usage: gen/render.sh r1
cd "$(dirname "$0")/.." || exit 1
npx remotion render src/index.ts Remake "out/$1.mp4" --concurrency=4 --log=error || exit 1
python3 gen/compare.py "$1"
