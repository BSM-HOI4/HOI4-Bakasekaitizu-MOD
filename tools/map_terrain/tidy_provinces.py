"""Remove the leftovers of the South American redraw from provinces.bmp (2026-12-31).

usage: tidy_provinces.py MOD_DIR
One-pixel land pieces go to the land province beside them (the game logs every single pixel). Isla de los Estados joins 5201 and
11009 takes the western half of Tierra del Fuego instead, because an island province of its own splits strategic region 228.
"""
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import kind_masks, load_provinces, pix, read_bmp, write_bmp  # noqa: E402

mod = Path(sys.argv[1])
pid, defs, _ = load_provinces(mod)
land, sea, _ = kind_masks(pid, defs)
state = {}
for f in (mod / 'history/states').glob('*.txt'):
    for p in re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', re.sub(r'#.*', '', f.read_text(encoding='utf-8-sig', errors='replace')))[1].split():
        state[int(p)] = f.name
old = pid.copy()
if (pid == 11009).sum() < 60:
    pid[pid == 11009] = 5201
    y, x = np.nonzero(pid == 5201)
    main_part = y < y.max() + 1
    west = x < np.median(x)
    pid[y[west & main_part], x[west & main_part]] = 11009
for _ in range(5):
    lone = land.copy()
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        lone &= np.roll(pid, d, ax) != pid
    pts = np.argwhere(lone)
    if not len(pts):
        break
    for y, x in pts:
        near = [pid[a, b % pid.shape[1]] for a, b in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if land[a, b % pid.shape[1]]]
        if near:
            pid[y, x] = sorted(near, key=lambda p: state[int(p)] != state[int(pid[y, x])])[0]
a = np.concatenate([pid, pid[:, :1]], 1)
p, q, r, t = a[:-1, :-1], a[:-1, 1:], a[1:, :-1], a[1:, 1:]
assert not ((p != q) & (p != r) & (p != t) & (q != r) & (q != t) & (r != t)).any()
assert set(np.unique(pid)) == set(np.unique(old))
colour = {int(m[1]): (int(m[4]), int(m[3]), int(m[2])) for m in re.finditer(r'(?m)^(\d+);(\d+);(\d+);(\d+);', (mod / 'map/definition.csv').read_text(encoding='utf-8-sig'))}
info = read_bmp(mod / 'map/provinces.bmp')
img = pix(info).copy()
k = pid != old
img[k] = [colour[int(v)] for v in pid[k]]
write_bmp(mod / 'map/provinces.bmp', info, img)
print('changed', int(k.sum()), 'px | lone land pixels left', len(pts), '| 11009', int((pid == 11009).sum()), '5201', int((pid == 5201).sum()))
