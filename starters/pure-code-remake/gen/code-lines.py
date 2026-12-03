"""Collect real source lines for the scrolling code strip in the side-by-side film.

Reads codeFiles from src/remake.config.json, writes src/codeLines.json.
usage: python3 gen/code-lines.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(ROOT, 'src', 'remake.config.json')))
out = []
for f in cfg['codeFiles']:
    lines = open(os.path.join(ROOT, f), encoding='utf-8').read().split('\n')
    keep = [[k + 1, t if len(t) <= 72 else t[:71] + '…'] for k, t in enumerate(l.rstrip() for l in lines) if t.strip()]
    out.append({'file': f, 'total': len(lines), 'lines': keep})
json.dump(out, open(os.path.join(ROOT, 'src', 'codeLines.json'), 'w'), ensure_ascii=False)
print([(o['file'], o['total']) for o in out])
