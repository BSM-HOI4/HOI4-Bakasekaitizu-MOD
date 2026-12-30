"""Terrain type (definition.csv) and texture (terrain.bmp) of JSH, the giant Shikoku, from its real elevation.

usage: terrain_jsh.py MOD_DIR ELEV.npy MOVED_MASK.npy OUT_DIR
ELEV.npy and MOVED_MASK.npy come from place_moved.py. Writes OUT_DIR/definition.csv and OUT_DIR/terrain.bmp.
A province takes the class that covers most of it: lowland below LOW m, mountain above HIGH m, hills otherwise.
HIGH lies half way between the typical hill (270 m) and mountain (530 m) province of the Japanese main islands.
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import load_provinces, pix, read_bmp, write_bmp  # noqa: E402
from place_moved import MOVED  # noqa: E402

LOW, HIGH = 80.0, 400.0
KINDS = np.array(['plains', 'hills', 'mountain'])
mod, elev, out = Path(sys.argv[1]), np.load(sys.argv[2]), Path(sys.argv[4])
isle = np.load(sys.argv[3]) == [m[0] for m in MOVED].index('Shikoku (JSH)') + 1
pid, defs, _ = load_provinces(mod)
y, x = np.nonzero(isle)
sl = np.s_[y.min():y.max() + 1, x.min():x.max() + 1]
isle, p, e = isle[sl], pid[sl], elev[sl].astype(float)
rng = np.random.default_rng(4)


def noise(s):
    a = nd.gaussian_filter(rng.normal(size=isle.shape), s)
    return a / a.std()


cls = np.digitize(e, (LOW, HIGH))
kind = {}
for i in np.unique(p[isle]):
    share = np.bincount(cls[p == i], minlength=3) / (p == i).sum()
    kind[int(i)] = str(KINDS[share.argmax()] if share.max() >= 0.5 else 'hills')
raw = (mod / 'map/definition.csv').read_bytes().decode('utf-8')
for i, k in kind.items():
    if defs[i][2] == 'urban':
        continue
    raw, n = re.subn(rf'(?m)^({i};\d+;\d+;\d+;land;(?:true|false);)\w+;', lambda m: f'{m[1]}{k};', raw)
    assert n == 1
(out / 'definition.csv').write_bytes(raw.encode('utf-8'))

# texture by pixel, so valleys and ridges show inside a province; a little noise roughens the contour lines
info = read_bmp(mod / 'map/terrain.bmp')
ter = pix(info).copy()
v = e * np.exp(0.12 * noise(2))
grain = noise(2.5)
peak = v + 60 * grain
t = np.where(v < LOW, np.where(grain > 1.4, 5, 0), np.where(v < HIGH, np.where(grain > 0.25, 17, 2), np.where(peak > 680, 11, 20)))
ter[sl][isle] = t[isle]
write_bmp(out / 'terrain.bmp', info, ter)
print('provinces was', dict(Counter(defs[i][2] for i in kind)), 'now', dict(Counter(kind.values())),
      'changed', sum(defs[i][2] != k for i, k in kind.items()))
print('texture', dict(Counter(ter[sl][isle].tolist()).most_common()))
