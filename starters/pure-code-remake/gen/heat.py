"""Region delta-E heatmap (8x6 grid) for the first, middle and last frame, with the worst cells and
their signed L/a/b offsets, so the next round fixes the biggest error first.

usage: python3 gen/heat.py <tag>
"""
import glob, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1]
R = sorted(glob.glob(os.path.join(ROOT, 'ref', 'frames', '*.png')))
O = sorted(glob.glob(os.path.join(ROOT, 'iter', tag, 'frames', '*.png')))
GY, GX = 6, 8
for i in (0, len(O) // 2, len(O) - 1):
    la = cv2.cvtColor(cv2.GaussianBlur(cv2.imread(R[i]), (15, 15), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    lb = cv2.cvtColor(cv2.GaussianBlur(cv2.imread(O[i]), (15, 15), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    d = np.sqrt(((la - lb) ** 2).sum(2))
    H, W = d.shape
    cell = lambda r, c, a: a[r * H // GY:(r + 1) * H // GY, c * W // GX:(c + 1) * W // GX]
    print(f'frame {i}: mean {d.mean():.1f}')
    for r in range(GY):
        print('  ' + ' '.join(f'{cell(r, c, d).mean():5.1f}' for c in range(GX)))
    worst = sorted(((cell(r, c, d).mean(), r, c) for r in range(GY) for c in range(GX)), reverse=True)[:4]
    for v, r, c in worst:
        off = cell(r, c, lb - la).reshape(-1, 3).mean(0)
        print(f'   worst x{c * W // GX}-{(c + 1) * W // GX} y{r * H // GY}-{(r + 1) * H // GY}: '
              f'{v:.1f}  dL {off[0] * 100 / 255:+.1f} da {off[1]:+.1f} db {off[2]:+.1f}  (positive dL = render too light)')
