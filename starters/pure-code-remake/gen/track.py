"""Measure the camera: chained per-frame affine registration (OpenCV ECC).

World space = the LAST frame. Writes src/camera.json (one 2x3 world->screen matrix per frame)
and iter/track-check.png: the last frame warped back onto the first. If the characters and props
line up with the background there, the shot is one painting under a camera move; whatever does
not line up is a separately animated layer.

usage: python3 gen/track.py [--mask-top 0.45]   (fraction of the frame, from the top, used for matching;
                                                 keep it on static background, away from animated layers)
"""
import glob, json, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(ROOT, 'src', 'remake.config.json')))
mask_top = float(sys.argv[sys.argv.index('--mask-top') + 1]) if '--mask-top' in sys.argv else cfg.get('registrationMaskTop', 0.45)
fr = [cv2.imread(f) for f in sorted(glob.glob(os.path.join(ROOT, 'ref', 'frames', '*.png')))]
g = [cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32) / 255 for f in fr]
H, W = g[0].shape
mask = np.zeros((H, W), np.uint8)
mask[0:int(H * mask_top), :] = 255
crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6)
acc = np.eye(3)
mats = [acc.copy()]  # frame0 -> frame i
for i in range(1, len(fr)):
    w = np.eye(2, 3, dtype=np.float32)
    try:
        cc, w = cv2.findTransformECC(g[i - 1], g[i], w, cv2.MOTION_AFFINE, crit, mask, 5)
    except cv2.error:
        cc = -1  # keep previous transform on failure
    acc = acc @ np.vstack([w, [0, 0, 1]])
    mats.append(acc.copy())
    s = np.sqrt(abs(np.linalg.det(acc[:2, :2])))
    print(f'{i:3d} ecc={cc:.3f} scale={s:.4f} tx={acc[0, 2]:.1f} ty={acc[1, 2]:.1f}')
inv_last = np.linalg.inv(mats[-1])
cams = [(m @ inv_last)[:2].round(5).tolist() for m in mats]
json.dump(cams, open(os.path.join(ROOT, 'src', 'camera.json'), 'w'))
os.makedirs(os.path.join(ROOT, 'iter'), exist_ok=True)
back = cv2.warpAffine(fr[-1], mats[-1][:2].astype(np.float32), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
cv2.imwrite(os.path.join(ROOT, 'iter', 'track-check.png'), np.hstack([fr[0], back]))
dups = [i for i in range(1, len(fr)) if np.abs(g[i] - g[i - 1]).mean() < 0.002]
print('duplicated frames (pulldown / holds):', dups)
print('wrote src/camera.json and iter/track-check.png')
