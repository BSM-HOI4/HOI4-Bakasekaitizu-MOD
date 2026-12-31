"""Cut the provinces of Korea in two and group them into the thirteen provinces (do) of 1896.

usage: split_korea.py MOD_DIR
Rewrites map/provinces.bmp, definition.csv, strategicregions/186-Korea.txt and railways.txt in MOD_DIR and writes
korea_states.json (state -> provinces) next to this script; split_states.py turns that into history/states files.
The do of a pixel is the do of the nearest town after moving the towns with the fit place_moved.py found for Korea.
An old id stays on the piece that holds its port, victory point, supply node or railway junction.
"""
import json
import re
import sys
from collections import Counter, deque
from pathlib import Path

import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'map_terrain'))
from geo import lat2row, load_provinces, lon2x, pix, read_bmp, write_bmp  # noqa: E402

DO = {
    '京畿道': '126.98,37.57 127.0,37.27 126.7,37.46 126.55,37.97 127.05,37.83 127.44,37.27 127.64,37.3 127.5,37.83 127.27,37.0 127.07,38.1 127.5,37.5 127.08,36.99 126.45,37.72',
    '忠清北道': '127.49,36.64 127.93,36.98 128.2,37.13 127.78,36.17 127.73,36.49 128.36,36.98 127.79,36.81 127.44,36.86',
    '忠清南道': '127.12,36.45 127.4,36.33 126.66,36.6 127.15,36.81 126.45,36.78 126.6,36.35 127.1,36.2 127.49,36.1 126.9,36.27 126.7,36.08 126.3,36.75 126.63,36.9',
    '全羅北道': '127.15,35.82 126.71,35.97 126.86,35.57 127.38,35.41 127.66,36.0 127.52,35.65 126.73,35.73 126.7,35.44 126.95,35.95 127.42,35.79',
    '全羅南道': '126.85,35.16 126.39,34.81 127.49,34.95 127.66,34.76 126.6,34.57 127.28,34.6 126.51,35.28 126.99,35.32 127.46,35.2 126.75,34.31 126.77,34.64 127.08,34.77 126.5,33.4',
    '慶尚北道': '128.6,35.87 128.73,36.57 129.36,36.02 129.21,35.85 128.11,36.14 128.16,36.41 128.62,36.81 129.4,36.99 129.37,36.42 128.7,36.35 128.19,36.6 128.9,36.9 128.73,35.65 128.28,35.92 129.11,36.67 128.94,35.97',
    '慶尚南道': '129.04,35.12 128.11,35.19 129.31,35.54 128.68,35.23 128.42,34.85 128.17,35.57 127.91,35.69 128.75,35.5 127.73,35.52 127.75,35.07 127.89,34.84 128.62,34.88 129.04,35.34 128.49,35.54',
    '江原道': '127.73,37.88 127.95,37.35 128.9,37.75 129.17,37.45 127.3,38.2 128.46,37.18 128.17,38.07 128.4,38.4 127.9,38.95 127.6,38.7 126.9,38.5 128.66,37.38 128.39,37.37 127.7,38.1 127.3,38.42 127.89,37.69 127.6,38.35 128.99,37.16',
    '黄海道': '125.71,38.04 125.76,38.51 125.78,38.67 125.1,38.25 125.5,38.5 126.5,38.5 126.67,38.78 126.15,37.9 126.4,38.33 125.35,37.93 125.13,38.36 126.36,38.7',
    '平安南道': '125.75,39.02 125.4,38.74 125.66,39.62 126.3,39.76 126.2,39.25 126.6,39.2 126.6,39.65 126.55,39.85 125.93,39.42 125.45,38.95',
    '平安北道': '124.4,40.1 125.22,39.69 126.6,40.97 126.28,40.17 125.24,39.98 125.8,40.82 126.29,41.15 125.8,40.1 125.4,40.6 126.65,41.45 127.05,41.4 125.8,39.8 125.05,40.4',
    '咸鏡南道': '127.54,39.92 127.44,39.15 128.3,40.24 128.9,40.46 128.18,41.4 128.3,41.1 127.2,40.4 127.9,41.3 127.25,39.55 127.5,39.05 128.15,40.82 127.6,40.2 127.35,39.25',
    '咸鏡北道': '129.78,41.8 129.6,41.58 129.2,40.67 129.33,40.96 129.2,42.23 129.75,42.44 130.0,42.95 130.3,42.25 130.6,42.6 129.4,41.07 129.7,42.0 129.8,42.75',
}
NAMES = list(DO)
OLD, MIN_PX, REGION = (525, 527), 110, '186-Korea.txt'
N4 = nd.generate_binary_structure(2, 1)
mod = Path(sys.argv[1])
info = read_bmp(mod / 'map/provinces.bmp')
pid, defs, states = load_provinces(mod)
olds = [p for s in OLD for p in states[s]]
yy, xx = np.nonzero(np.isin(pid, olds))
r0, c0 = yy.min() - 2, xx.min() - 2
win = np.s_[r0:yy.max() + 3, c0:xx.max() + 3]
P = pid[win].copy()
inside = np.isin(P, olds)

fit = next(f for f in json.load(open(HERE.parent / 'map_terrain/moved_fits.json')) if f['name'] == 'Korea')
town, label = [], []
for k, v in enumerate(DO.values()):
    for q in v.split():
        lo, la = map(float, q.split(','))
        town.append([float(lat2row(la)), float(lon2x(lo))])
        label.append(k)
yy, xx = np.indices(P.shape)
real = (np.stack([yy + r0 + 0.5, xx + c0 + 0.5], -1) - fit['m0']) @ np.array(fit['A']).T + fit['r0']
do = np.array(label)[cKDTree(town).query(real)[1]]

read = lambda f: re.sub(r'#[^\n]*', '', (mod / f).read_text(encoding='utf-8-sig', errors='replace'))  # noqa: E731
rails = [[int(v) for v in line.split()] for line in read('map/railways.txt').splitlines() if line.split()]
nodes = [int(line.split()[1]) for line in read('map/supply_nodes.txt').splitlines() if len(line.split()) > 1]
hist = ''.join(f.read_text(encoding='utf-8-sig', errors='replace') for s in OLD for f in (mod / 'history/states').glob(f'{s}-*'))
port = {int(p) for p in re.findall(r'(\d+)\s*=\s*\{\s*naval_base', hist)}
sea = np.array([defs[q][0] == 'sea' for q in P.ravel()]).reshape(P.shape)
by_sea = nd.binary_dilation(sea, N4) & inside


def tidy(half, m):
    """make both halves of m connected: stray bits go to the other half"""
    for _ in range(4):
        moved = False
        for v in (0, 1):
            lab, n = nd.label(m & (half == v), N4)
            if n > 1:
                size = np.bincount(lab.ravel())
                size[0] = 0
                half[(lab > 0) & (lab != size.argmax())] = 1 - v
                moved = True
        if not moved:
            return
    raise SystemExit('could not split cleanly')


def cut(p):
    m = P == p
    n = m.sum()
    if n < MIN_PX or nd.label(m, N4)[1] > 1:
        return None
    share = np.bincount(do[m], minlength=len(NAMES))
    a, b = np.argsort(-share)[:2]
    half = np.zeros(P.shape, int)
    if share[b] >= max(45, 0.25 * n):                         # the border of two do runs through this province
        half[do == b] = 1
        half[m & (do != a) & (do != b)] = 0
    else:                                                     # across the long axis, slightly bent
        q = np.argwhere(m).astype(float)
        ctr = q.mean(0)
        w, v = np.linalg.eigh(np.cov((q - ctr).T))
        t = (np.stack([yy, xx], -1) - ctr) @ v[:, 1]
        u = (np.stack([yy, xx], -1) - ctr) @ v[:, 0]
        t = t + 1.3 * np.sin(u / 2.6 + p)
        half[t > np.median(t[m])] = 1
    half[~m] = -1
    tidy(half, m)
    if min((half == 0).sum(), (half == 1).sum()) < 35:
        return None
    return half


used = {tuple(z.split(';')[1:4]) for z in (mod / 'map/definition.csv').read_text().splitlines()}
next_id, new_of = max(defs) + 1, {}
N = P.copy()
for p in olds:
    half = cut(p)
    if half is None:
        continue
    keep = 0 if (half == 0).sum() >= (half == 1).sum() else 1
    if p in port and not (by_sea & (half == keep)).any():
        keep = 1 - keep
    if p in port:                                             # the port keeps the longer shore
        keep = int((by_sea & (half == 1)).sum() > (by_sea & (half == 0)).sum())
    N[half == 1 - keep] = next_id
    new_of[next_id] = p
    next_id += 1

for _ in range(20):                                           # no point where four provinces meet
    q = np.stack([N[:-1, :-1], N[:-1, 1:], N[1:, :-1], N[1:, 1:]])
    s = np.sort(q, 0)
    bad = np.argwhere((np.diff(s, axis=0) != 0).all(0))
    if not len(bad):
        break
    for y, x in bad:
        c = [(y, x), (y, x + 1), (y + 1, x), (y + 1, x + 1)]
        mine = [z for z in c if N[z] in new_of or inside[z]]
        for z in mine:                                        # recolour one pixel with a neighbour of the same old province
            o = [w for w in c if w != z and inside[w] and P[w] == P[z] and abs(w[0] - z[0]) + abs(w[1] - z[1]) == 1]
            if o:
                N[z] = N[o[0]]
                break
        else:
            z, w = next((z, w) for z in mine for w in mine if z != w and abs(w[0] - z[0]) + abs(w[1] - z[1]) == 1)
            N[z] = N[w]
ids = [int(i) for i in np.unique(N[inside])]
for i in ids:
    assert nd.label(N == i, np.ones((3, 3)))[1] == nd.label(P == new_of.get(i, i), np.ones((3, 3)))[1] or i in new_of, i

# do of every province by majority; a do must be in one piece
group = {i: int(np.bincount(do[N == i], minlength=len(NAMES)).argmax()) for i in ids}
group[int(N[1145 - r0, 4419 - c0])] = NAMES.index('忠清北道')       # a sliver that would wrap 忠清南道 around it
adj = {}
for a, b in ((N[:, :-1], N[:, 1:]), (N[:-1], N[1:])):
    for u, v in np.unique(np.stack([a[a != b], b[a != b]], 1), axis=0):
        adj.setdefault(int(u), set()).add(int(v))
        adj.setdefault(int(v), set()).add(int(u))
for _ in range(5):
    fixed = True
    for k in range(len(NAMES)):
        mem, parts = {i for i in ids if group[i] == k}, []
        while mem:
            todo, seen = [mem.pop()], set()
            while todo:
                z = todo.pop()
                seen.add(z)
                new = adj[z] & mem
                mem -= new
                todo += new
            parts.append(seen)
        for part in sorted(parts, key=len)[:-1]:
            for z in part:
                c = Counter(group[w] for w in adj[z] if w in group and group[w] != k)
                if c:
                    group[z] = c.most_common(1)[0][0]
                    fixed = False
    if fixed:
        break

# railways: every step must join neighbours, so bridge the steps the cut broke
full = pid.copy()
full[win] = N


def path(a, b):
    prev, todo = {a: None}, deque([a])
    while todo:
        z = todo.popleft()
        if z == b:
            out = []
            while z is not None:
                out.append(z)
                z = prev[z]
            return out[::-1]
        for w in sorted(adj.get(z, ())):
            if w not in prev and (w in group or w == b):
                prev[w] = z
                todo.append(w)
    raise SystemExit(f'no way from {a} to {b}')


mended, lines = 0, []
for r in rails:
    level, ps = r[0], r[2:]
    out = [ps[0]]
    for a, b in zip(ps, ps[1:]):
        if (a in group or b in group) and b not in adj.get(a, ()):
            out += path(a, b)[1:]
            mended += 1
        else:
            out.append(b)
    lines.append(f'{level} {len(out)} ' + ' '.join(map(str, out)) + ' ')
if mended:
    raw = (mod / 'map/railways.txt').read_bytes().decode('utf-8-sig')
    src = [z for z in raw.splitlines() if z.split()]
    assert len(src) == len(lines)
    lines = [s if [int(v) for v in s.split('#')[0].split()] == [int(v) for v in n.split()] else n for s, n in zip(src, lines)]
    (mod / 'map/railways.txt').write_text('\n'.join(lines) + '\n')

# files
seed = np.random.default_rng(186)
csv = (mod / 'map/definition.csv').read_bytes().decode('utf-8')
rgb = {}
for i, p in new_of.items():
    while True:
        c = [int(v) for v in seed.integers(20, 245, 3)]
        if tuple(map(str, c)) not in used:
            used.add(tuple(map(str, c)))
            break
    rgb[i] = c
old_line = {int(z.split(';')[0]): z.split(';') for z in csv.splitlines() if z.split(';')[0].isdigit()}
end = '\r\n' if '\r\n' in csv else '\n'
csv = csv.rstrip('\r\n') + end
coast = lambda i: str(bool((by_sea & (N == i)).any())).lower()  # noqa: E731
for i, p in new_of.items():
    o = old_line[p]
    kind = 'plains' if o[6] == 'urban' else o[6]
    csv += ';'.join([str(i), *map(str, rgb[i]), 'land', coast(i), kind, o[7]]) + end
for p in set(new_of.values()):
    o = old_line[p]
    csv = re.sub(rf'(?m)^({p};\d+;\d+;\d+;land;)(true|false);', lambda m, p=p: f'{m[1]}{coast(p)};', csv)
(mod / 'map/definition.csv').write_bytes(csv.encode())
px = pix(info).copy()
for i, c in rgb.items():
    px[win][N == i] = c[::-1]
write_bmp(mod / 'map/provinces.bmp', info, px)
f = mod / 'map/strategicregions' / REGION
t = f.read_bytes().decode('utf-8')
t, n = re.subn(r'(provinces\s*=\s*\{[^}]*?)(\s*\})', lambda m: m[1] + ' ' + ' '.join(map(str, new_of)) + m[2], t, count=1)
assert n == 1
f.write_bytes(t.encode())
json.dump({NAMES[k]: sorted(i for i in ids if group[i] == k) for k in range(len(NAMES))},
          open(HERE / 'korea_states.json', 'w'), ensure_ascii=False, indent=1)
sz = [int((N == i).sum()) for i in ids]
print('provinces', len(olds), '->', len(ids), 'px min/median/max', min(sz), int(np.median(sz)), max(sz), 'rail steps mended', mended)
print({NAMES[k]: sum(g == k for g in group.values()) for k in range(len(NAMES))})
