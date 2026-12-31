"""Put small islands where they really are (run once, 2026-12-31).  usage: move_islands.py MOD_DIR

Guernsey, Jersey  the gulf of Saint-Malo, which BSM had filled with land, is opened again and the islands go into it
Redonda           from the British Virgin Islands (that land joins province 4155) to its place between Nevis and Montserrat
Cocos Islands     330 km to the north-east
Writes provinces, heightmap, terrain and rivers.bmp and the coastal column of definition.csv. Run make_positions.py afterwards.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import load_provinces, pix, read_bmp, write_bmp  # noqa: E402

MAP = Path(sys.argv[1]) / 'map'
pid, defs, _ = load_provinces(sys.argv[1])
assert (pid == 15286).sum() == 7, 'already moved'
new = pid.copy()
info = {f: read_bmp(MAP / f'{f}.bmp') for f in ('provinces', 'heightmap', 'terrain', 'rivers')}
img = {f: pix(i).copy() for f, i in info.items()}
SEA, LAND = (90, 15, 254), (97, None, 255)


def paint(m, p, height, terrain, river):
    new[m] = p
    for f, v in (('heightmap', height), ('terrain', terrain), ('rivers', river)):
        if v is not None:
            img[f][m] = v


def box(x0, x1, y0, y1):
    m = np.zeros(pid.shape, bool)
    m[y0:y1 + 1, x0:x1 + 1] = True
    return m


xx = np.arange(pid.shape[1])[None, :]
yy = np.arange(pid.shape[0])[:, None]
CHANNEL = 14366
paint(np.isin(pid, (15286, 15287)), CHANNEL, *SEA)
paint((pid == 13286) & (xx > 2518), CHANNEL, *SEA)            # the west shore and the south shore of the gulf stay land
paint((pid == 13285) & (yy < 870) & ((yy < 868) | (xx > 2519)), CHANNEL, *SEA)
for p, b in ((15286, (2522, 2524, 859, 861)), (15287, (2528, 2531, 864, 866))):
    assert (new[box(*b)] == CHANNEL).all()
    paint(box(*b), p, 96, 0, 255)

new[pid == 13284] = 4155
b = box(1671, 1673, 1391, 1393)
assert all(defs[p][0] == 'sea' for p in np.unique(pid[b]))
paint(b, 13284, 97, 11, 255)

y, x = np.nonzero(pid == 13002)
old = {f: img[f][y, x].copy() for f in ('heightmap', 'terrain', 'rivers')}
paint(pid == 13002, 8924, 71, 15, 254)
y, x = y - 47, x + 33
assert (pid[y, x] == 7922).all()
new[y, x] = 13002
for f, v in old.items():
    img[f][y, x] = v

colour = np.zeros((max(defs) + 1, 3), np.uint8)
rows = (MAP / 'definition.csv').read_bytes().decode('utf-8-sig').split('\n')
for r in rows:
    c = r.split(';')
    if c[0].isdigit():
        colour[int(c[0])] = [int(c[3]), int(c[2]), int(c[1])]
m = new != pid
img['provinces'][m] = colour[new[m]]
for f, i in info.items():
    write_bmp(MAP / f'{f}.bmp', i, img[f])

wet = np.zeros(max(defs) + 1, bool)
wet[[p for p, d in defs.items() if d[0] == 'sea']] = True
touch = set()
for a, b in ((new[:, :-1], new[:, 1:]), (new[:-1], new[1:])):
    k = wet[a] != wet[b]
    touch |= set(np.unique(a[k]).tolist()) | set(np.unique(b[k]).tolist())
near = set()
yy, xx = np.nonzero(m)
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        near |= set(np.unique(new[yy + dy, xx + dx]).tolist()) | set(np.unique(pid[yy + dy, xx + dx]).tolist())
for k, r in enumerate(rows):
    c = r.split(';')
    if c[0].isdigit() and int(c[0]) in near and defs[int(c[0])][0] != 'lake':
        want = 'true' if int(c[0]) in touch else 'false'
        if c[5] != want:
            print('coastal', c[0], c[5], '->', want)
            c[5] = want
            rows[k] = ';'.join(c)
raw = (MAP / 'definition.csv').read_bytes()
(MAP / 'definition.csv').write_bytes((b'\xef\xbb\xbf' if raw[:3] == b'\xef\xbb\xbf' else b'') + '\n'.join(rows).encode())
print('pixels changed', int(m.sum()), {p: int((new == p).sum()) for p in (15286, 15287, 13285, 13286, 13284, 4155, 13002)})
