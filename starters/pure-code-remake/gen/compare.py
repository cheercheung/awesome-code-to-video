"""Score a render against the reference: per-frame SSIM (gray, half size) and mean delta-E (Lab, blurred).

usage: python3 gen/compare.py <tag>     (reads out/<tag>.mp4, writes iter/<tag>/, appends iter/metrics.jsonl)
"""
import glob, json, os, subprocess, sys
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1]
d = os.path.join(ROOT, 'iter', tag)
os.makedirs(os.path.join(d, 'frames'), exist_ok=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(ROOT, 'out', f'{tag}.mp4'), os.path.join(d, 'frames', '%03d.png')], check=True)
R = sorted(glob.glob(os.path.join(ROOT, 'ref', 'frames', '*.png')))
O = sorted(glob.glob(os.path.join(d, 'frames', '*.png')))


def lab(img):
    x = cv2.cvtColor(cv2.GaussianBlur(img, (9, 9), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    x[..., 0] *= 100 / 255
    x[..., 1:] -= 128
    return x


ss, de = [], []
for a, b in zip(R, O):
    A, B = cv2.imread(a), cv2.imread(b)
    h, w = A.shape[:2]
    ga = cv2.cvtColor(cv2.resize(A, (w // 2, h // 2)), cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(cv2.resize(B, (w // 2, h // 2)), cv2.COLOR_BGR2GRAY)
    ss.append(ssim(ga, gb))
    de.append(float(np.sqrt(((lab(A) - lab(B)) ** 2).sum(2)).mean()))
res = {'tag': tag, 'frames': len(O), 'ssim_mean': round(float(np.mean(ss)), 4), 'ssim_min': round(float(np.min(ss)), 4),
       'dE_mean': round(float(np.mean(de)), 2), 'dE_max': round(float(np.max(de)), 2)}
print(json.dumps(res))
open(os.path.join(ROOT, 'iter', 'metrics.jsonl'), 'a').write(json.dumps(res) + '\n')
n = len(O)
for name, idx in (('first.png', 0), ('middle.png', n // 2), ('last.png', n - 1)):
    cv2.imwrite(os.path.join(d, name), np.hstack([cv2.imread(R[idx]), cv2.imread(O[idx])]))
