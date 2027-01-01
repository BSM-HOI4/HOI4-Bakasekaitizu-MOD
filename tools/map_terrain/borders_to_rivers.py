"""Move the province borders of northern North America on to the real rivers (run once, 2026-12-31).

usage: borders_to_rivers.py MOD NE_RIVERS NE_ADMIN1(both without .shp) [--dry]
Alaska and Canada north of 49 N have many straight province borders, and rivers that keep to them turn at right angles.
Within REACH px of a river the borders are drawn again: every province grows from its untouched part and stops at the
river.  Coast, lakes, everything further away and the real straight borders (141 W and those between the Canadian
provinces) stay.  Ids and colours are kept; the coastal column of definition.csv is redone for the provinces touched.
Afterwards run make_rivers.py, soften_coast.py and make_positions.py.
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import shapefile
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, expand_shift, kind_masks, lat2row, load_provinces, lon2x, pix, read_bmp, real_to_map, write_bmp  # noqa: E402

MOD, RIVERS, ADMIN = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
X0, X1, Y0, Y1 = 100, 1760, 330, 1060         # box around the area; rivers south of 48 N are left alone
REACH, WALL, MIN_LEN = 24, 80.0, 12
OWN = ('Alaska', 'British Columbia')         # their outer borders stay (141 W, the Rockies)
N8 = np.ones((3, 3))
SHIFT = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
pid, defs, states = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
old = pid.copy()


def to_map(p):
    return np.stack(real_to_map(lon2x(p[:, 0]), lat2row(p[:, 1]), SHIFT), 1)


# ---------------------------------------------------------------- which provinces, and the lines they must not cross
canvas = Image.new('I', (W, H), 0)
draw = ImageDraw.Draw(canvas)
blocs = {}
for sr in shapefile.Reader(ADMIN).iterShapeRecords():
    r = sr.record
    if r['adm0_a3'] == 'CAN' or r['name'] == 'Alaska':
        name = r['name'] if r['name'] in OWN else 'Canada'
        k = blocs.setdefault(name, len(blocs) + 1)
        q = np.array(sr.shape.points)
        for a, b in zip(list(sr.shape.parts), list(sr.shape.parts[1:]) + [len(q)]):
            if np.ptp(q[a:b, 0]) < 180:
                draw.polygon([tuple(v) for v in to_map(q[a:b])], fill=k)
real = np.array(canvas)
box = np.zeros((H, W), bool)
box[Y0:Y1, X0:X1] = True
bloc = np.zeros(max(defs) + 1, int)
size0 = np.bincount(pid.ravel(), minlength=len(bloc))
real = np.where(land, real, 0)[Y0:Y1, X0:X1]
for i, ps in states.items():
    m = np.isin(pid[Y0:Y1, X0:X1], ps)
    if not m.any() or m.sum() != size0[ps].sum():
        continue
    c = Counter(real[m & (real > 0)].tolist()).most_common(1)
    if c and c[0][1] > 0.5 * m.sum():
        bloc[ps] = c[0][0]
T = land & (bloc[pid] > 0)
home = np.zeros(len(bloc), int)
for i, ps in states.items():
    home[ps] = i
may = np.ones((home.max() + 1,) * 2, bool)                   # may these two states trade ground?
run_px, all_px = np.zeros(may.shape, int), np.zeros(may.shape, int)
for ax, line in ((1, [[0, 1, 0]] * 3), (0, [[0] * 3, [1] * 3, [0] * 3])):
    a, b = np.where(T, home[pid], 0), np.where(np.roll(T, -1, ax), np.roll(home[pid], -1, ax), 0)
    e = (a != b) & (a > 0) & (b > 0)
    lab, _ = nd.label(e, line)
    long_ = np.bincount(lab.ravel())[lab] >= 12
    for m, count in ((e, all_px), (e & long_, run_px)):
        np.add.at(count, (np.minimum(a, b)[m], np.maximum(a, b)[m]), 1)
straight = run_px > 0.6 * np.maximum(all_px, 1)
may &= ~(straight | straight.T)


def ok(p, q):
    return (bloc[p] == bloc[q]) & may[home[p], home[q]]



print('straight state borders kept', int(straight.sum()), '| provinces', len(np.unique(pid[T])), 'in', {n: int((bloc == k).sum()) for n, k in blocs.items() if (bloc == k).any()})

# ---------------------------------------------------------------- the rivers as walls one pixel wide, 4-connected
wall = np.zeros((H, W), bool)
for s in shapefile.Reader(RIVERS).iterShapes():
    q = np.array(s.points)
    if not len(q) or q[:, 0].max() > -50 or q[:, 1].min() < 48:
        continue
    q = to_map(q)
    for a, b in zip(list(s.parts), list(s.parts[1:]) + [len(q)]):
        for (x0, y0), (x1, y1) in zip(q[a:b], q[a + 1:b]):
            n = max(1, int(np.ceil(max(abs(x1 - x0), abs(y1 - y0)) * 4)))
            f = np.linspace(0, 1, n + 1)
            wall[np.clip((y0 + f * (y1 - y0)).astype(int), 0, H - 1), np.clip((x0 + f * (x1 - x0)).astype(int), 0, W - 1)] = True
wall &= T
lab, n = nd.label(wall, N8)
wall &= (np.bincount(lab.ravel()) >= MIN_LEN)[lab]
for dy, dx in ((1, 1), (1, -1)):                             # close the diagonal steps
    a = np.roll(wall, (dy, dx), (0, 1)) & wall
    y, x = np.nonzero(a & ~np.roll(wall, dy, 0) & ~np.roll(wall, dx, 1))
    wall[y, x - dx] = True
wall &= T

# ---------------------------------------------------------------- grow
zone = T & (nd.distance_transform_edt(~wall) <= REACH)
edge = np.zeros((H, W), bool)
for ax in (0, 1):
    e = pid != np.roll(pid, -1, ax)
    edge |= e | np.roll(e, 1, ax)
deep = nd.distance_transform_edt(~edge)
seed = T & ~zone
area = np.bincount(pid.ravel(), minlength=len(bloc))
kept = np.bincount(pid[seed], minlength=len(bloc))
for p in np.unique(pid[zone]):
    if kept[p] < 0.25 * area[p]:                             # hold on to the middle of small provinces
        m = pid[Y0:Y1, X0:X1] == p
        dp = deep[Y0:Y1, X0:X1]
        seed[Y0:Y1, X0:X1] |= m & (dp >= 0.55 * dp[m].max()) & ~wall[Y0:Y1, X0:X1]
free = T.copy()
node = np.full((H, W), -1)
ys, xs = np.nonzero(free & box)
node[ys, xs] = np.arange(len(ys))
noise = nd.gaussian_filter(np.random.default_rng(3).normal(size=(H, W)), 2.5)
cost = np.exp(noise / noise[T].std() * 0.45) + WALL * wall
i, j, c = [], [], []
for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
    a, b = (ys, xs), (ys + dy, xs + dx)
    k = (node[b] >= 0) & ok(pid[a], pid[b])
    if dy and dx:                                            # no slipping through a wall or past a corner of water
        for q in ((ys + dy, xs), (ys, xs + dx)):
            k &= (node[q] >= 0) & ~wall[q] & ok(pid[q], pid[a])
    i.append(node[a][k])
    j.append(node[b][k])
    c.append((cost[a] + cost[b])[k] / 2 * np.hypot(dy, dx))
g = coo_matrix((np.concatenate(c), (np.concatenate(i), np.concatenate(j))), (len(ys), len(ys))).tocsr()
d, _, src = dijkstra(g, directed=False, indices=node[seed & box], return_predecessors=True, min_only=True)
got = np.where(np.isfinite(d), src, np.arange(len(ys)))
pid[ys, xs] = old[ys[got], xs[got]]

for _ in range(3):                                           # round the corners away from the rivers
    y, x = np.nonzero(zone & ~nd.binary_dilation(wall, N8) & ~nd.binary_dilation(~T, N8))
    win = np.stack([pid[y + a, x + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    votes = (win[:, None] == win[None]).sum(1)
    best = win[votes.argmax(0), np.arange(len(y))]
    good = (votes.max(0) >= 5) & ok(best, old[y, x])
    pid[y[good], x[good]] = best[good]

# ---------------------------------------------------------------- tidy: crumbs, lone pixels, four provinces at one point
def crumbs(limit):
    done = 0
    around = nd.find_objects(np.where(T, pid, 0)[Y0:Y1, X0:X1])
    for p in np.unique(np.r_[pid[T & (pid != old)], old[T & (pid != old)]]).tolist():
        sy, sx = around[p - 1]
        box_ = np.s_[max(sy.start + Y0 - 3, 0):sy.stop + Y0 + 3, max(sx.start + X0 - 3, 0):sx.stop + X0 + 3]
        P, land_, moved = pid[box_], T[box_], (pid != old)[box_]
        m = P == p
        lab, n = nd.label(m)
        if n < 2:
            continue
        size = np.bincount(lab.ravel())
        size[0] = 0
        for k in range(1, n + 1):
            part = lab == k
            if k == size.argmax() or size[k] > min(limit, max(400, 0.25 * size.max())):
                continue
            ring = nd.binary_dilation(part, [[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & ~part & land_
            near = [v for v in P[ring].tolist() if ok(v, p)]
            if near and moved[nd.binary_dilation(part, N8)].any():
                P[part] = Counter(near).most_common(1)[0][0]
                done += 1
    return done


def uncross(back=False):
    a, b, c_, e = pid[:-1, :-1], pid[:-1, 1:], pid[1:, :-1], pid[1:, 1:]
    y, x = np.nonzero((a != b) & (a != c_) & (a != e) & (b != c_) & (b != e) & (c_ != e))
    for v, u in zip(y, x):
        if back:                                             # no good neighbour: the old borders had no crossing
            pid[v - 2:v + 4, u - 2:u + 4] = old[v - 2:v + 4, u - 2:u + 4]
            continue
        quad = [(v, u), (v, u + 1), (v + 1, u), (v + 1, u + 1)]
        for s, t in ((0, 1), (2, 3), (0, 2), (1, 3), (1, 0), (3, 2), (2, 0), (3, 1)):
            if T[quad[s]] and T[quad[t]] and ok(pid[quad[s]], pid[quad[t]]):
                pid[quad[s]] = pid[quad[t]]
                break
    return len(y)


for limit in (1500, 1500, 1500, 60, 10, 10):
    crumbs(limit)
    uncross()
for k in range(40):
    if not uncross(back=k % 4 == 3):
        break
assert not uncross(), 'crossings left'
new = np.bincount(pid.ravel(), minlength=len(bloc))
assert ((new > 0) == (area > 0)).all(), 'a province is gone'
assert ((pid != old) <= T).all()
hit = np.unique(np.r_[pid[pid != old], old[pid != old]])
ratio = new[hit] / area[hit]
print('moved', int((pid != old).sum()), 'px in', len(hit), 'provinces | size now/before', np.percentile(ratio, [0, 5, 50, 95, 100]).round(2),
      '| smallest', int(new[hit].min()))

# ---------------------------------------------------------------- what depends on the shapes
def pairs(q):
    s = set()
    for a, b in ((q[:, :-1], q[:, 1:]), (q[:-1], q[1:])):
        k = a != b
        s |= {tuple(sorted(v)) for v in np.unique(np.stack([a[k], b[k]], 1), axis=0).tolist()}
    return s


before, after = pairs(old), pairs(pid)
near = {}
for a, b in after:
    near.setdefault(a, set()).add(b)
    near.setdefault(b, set()).add(a)
rails = (MOD / 'map/railways.txt').read_text().split('\n')
for n, l in enumerate(rails):                                # provinces that no longer touch: go by the one between them
    v = [int(t) for t in l.split()]
    path = v[2:3]
    for a, b in zip(v[2:], v[3:]):
        k = tuple(sorted((a, b)))
        if k in before and k not in after:
            by = [q for q in near[a] & near[b] if land.ravel()[np.argmax(pid.ravel() == q)] and q not in v]
            by.sort(key=lambda q: (home[q] not in (home[a], home[b]), -new[q]))
            print('railway', k, 'now by', by[:1])
            path += by[:1]
        path.append(b)
    if len(path) != len(v[2:]):
        rails[n] = ' '.join(map(str, [v[0], len(path), *path])) + (' ' if l.endswith(' ') else '')
wet = np.unique(pid[nd.binary_dilation(sea, [[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & land])
rows = (MOD / 'map/definition.csv').read_bytes().decode('utf-8').split('\n')
swap = []
for n, l in enumerate(rows):
    f = l.split(';')
    if f[0].isdigit() and int(f[0]) in set(hit.tolist()):
        now = 'true' if int(f[0]) in wet else 'false'
        if f[5] != now:
            swap.append((int(f[0]), now))
            f[5] = now
            rows[n] = ';'.join(f)
print('coastal changed', swap)
ports = {int(p) for f in (MOD / 'history/states').glob('*.txt') for p in re.findall(r'(\d+)\s*=\s*\{[^{}]*naval_base', f.read_text(encoding='utf-8-sig', errors='replace'))}
print('ports without a coast', [p for p in hit.tolist() if p in ports and p not in wet])
for i, ps in states.items():
    if set(ps) & set(hit.tolist()):
        a, b = (nd.label(np.isin(q[Y0:Y1, X0:X1], ps))[1] for q in (old, pid))
        if b > a:
            print('state', i, 'pieces', a, '->', b)
if '--dry' not in sys.argv:
    info = read_bmp(MOD / 'map/provinces.bmp')
    img = pix(info).copy()
    first = np.unique(old, return_index=True)
    colour = np.zeros((len(bloc), 3), np.uint8)
    colour[first[0]] = img.reshape(-1, 3)[first[1]]
    k = pid != old
    img[k] = colour[pid[k]]
    write_bmp(MOD / 'map/provinces.bmp', info, img)
    (MOD / 'map/railways.txt').write_text('\n'.join(rails))
    (MOD / 'map/definition.csv').write_bytes('\n'.join(rows).encode('utf-8'))
