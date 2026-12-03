#!/usr/bin/env bash
# Render one frame and overlay the reference's edges on it (cyan) to check positions.
# usage: gen/still.sh <frame> [tag]   -> iter/<tag>_<frame>.png, _ov.png (edge overlay), _sbs.png (side by side)
cd "$(dirname "$0")/.." || exit 1
F=$1; T=${2:-still}
mkdir -p iter
npx remotion still src/index.ts Remake "iter/${T}_${F}.png" --frame="$F" --log=error || exit 1
python3 - "$F" "$T" <<'PY'
import sys, cv2, numpy as np
f, t = int(sys.argv[1]), sys.argv[2]
r = cv2.imread('ref/frames/%03d.png' % (f + 1)); o = cv2.imread(f'iter/{t}_{f}.png')
e = cv2.Canny(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY), 60, 140)
ov = o.copy(); ov[e > 0] = (255, 255, 0)
cv2.imwrite(f'iter/{t}_{f}_ov.png', ov)
cv2.imwrite(f'iter/{t}_{f}_sbs.png', np.hstack([r, o]))
PY
