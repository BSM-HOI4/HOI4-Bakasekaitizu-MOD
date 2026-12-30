"""Give the NMX island the outline of the state of New Mexico and redraw its provinces along the rivers.

usage: reshape_nmx.py MOD_DIR NE_SHAPEFILE(without .shp) OUT_MOD_DIR
OUT_MOD_DIR is a copy of MOD_DIR; its map/provinces.bmp, map/definition.csv (coastal, terrain) and map/terrain.bmp
are rewritten. Province ids, colours and states stay; every province keeps roughly its place on the island.
"""
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapefile
from scipy import ndimage as nd
from skimage.draw import line as draw_line
from skimage.draw import polygon
from skimage.graph import MCP

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import expand_shift, lat2row, load_provinces, lon2x, pix, read_bmp, real_to_map, write_bmp  # noqa: E402

MOD, NE, OUT = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
STATES = (840, 1091, 1092, 1093, 1094, 1095, 1096)
BOX = (1176, 795, 1255, 875)                                 # rows, columns the island has always filled
LON, LAT = (-109.05, -103.0), (37.0, 31.33)
OUTLINE = [(-109.05, 37.0), (-103.0, 37.0), (-103.06, 32.0), (-106.62, 32.0), (-106.63, 31.9), (-106.53, 31.78),
           (-108.21, 31.78), (-108.21, 31.33), (-109.05, 31.33)]
PORTS = (14543, 14551, 14548, 14550)                         # hold a naval base at the start: must stay on the coast
N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])

pid, defs, states = load_provinces(MOD)
r0, c0, r1, c1 = BOX
rows = lat2row(np.array(LAT))


def to_box(lon, lat):
    """row, column inside BOX (floats)"""
    return ((lat2row(lat) - rows[0]) / (rows[1] - rows[0]) * (r1 - r0),
            (np.asarray(lon, float) - LON[0]) / (LON[1] - LON[0]) * (c1 - c0))


ids = [p for s in STATES for p in states[s]]
state_of = {p: s for s in STATES for p in states[s]}
old = np.where(np.isin(pid, ids), pid, 0)[r0:r1, c0:c1]
assert (np.isin(pid, ids).sum() == (old > 0).sum()), 'island outside BOX'
o = np.array(OUTLINE)
rr, cc = to_box(o[:, 0], o[:, 1])
new = np.zeros(old.shape, bool)
new[polygon(rr - 0.5, cc - 0.5, new.shape)] = True
other = np.array([defs[p][0] == 'land' for p in pid[r0 - 2:r1 + 2, c0 - 2:c1 + 2].ravel()]).reshape(r1 - r0 + 4, -1)
other[2:-2, 2:-2] &= old == 0
new &= ~nd.binary_dilation(other, np.ones((3, 3)), iterations=2)[2:-2, 2:-2]     # clear of islets of other states

river = np.zeros(new.shape, bool)
for sr in shapefile.Reader(NE).shapeRecords():
    p = np.array(sr.shape.points, float)
    if not len(p) or p[:, 0].max() < LON[0] or p[:, 0].min() > LON[1] or p[:, 1].max() < LAT[1] or p[:, 1].min() > LAT[0]:
        continue
    for a, b in zip(list(sr.shape.parts), list(sr.shape.parts[1:]) + [len(p)]):
        y, x = to_box(p[a:b, 0], p[a:b, 1])
        y, x = np.floor(y).astype(int), np.floor(x).astype(int)
        for i in range(len(y) - 1):
            ly, lx = draw_line(y[i], x[i], y[i + 1], x[i + 1])
            k = (ly >= 0) & (ly < new.shape[0]) & (lx >= 0) & (lx < new.shape[1])
            river[ly[k], lx[k]] = True

# old centres carried over by stretching every row of the old island to the row of the new one
span = lambda m, r: (lambda q: (q.min(), q.max() + 1))(np.nonzero(m[r])[0])  # noqa: E731
top, bot = np.nonzero(old.any(1))[0][[0, -1]]
seeds = {}
for p in ids:
    r, c = np.argwhere(old == p).mean(0)
    a, b = span(old > 0, int(round(r)))
    q = min(new.shape[0] - 1, (r - top) / (bot + 1 - top) * new.shape[0])
    a2, b2 = span(new, int(q))
    seeds[p] = (q, a2 + np.clip((c + 0.5 - a) / (b - a), 0.02, 0.98) * (b2 - a2))
SEEDS0, target = dict(seeds), new.sum() / len(ids)
shore = new & nd.binary_dilation(~np.pad(new, 1), N4)[1:-1, 1:-1]
shore_px, new_px = np.argwhere(shore), np.argwhere(new)


def layout(trial):
    """cells around the centres; crossing a river is expensive, so borders settle on the rivers"""
    noise = nd.gaussian_filter(np.random.default_rng(trial).normal(size=new.shape), 1.5)
    cost = np.where(new, np.exp(2.0 * noise) + 9.0 * river, -1)
    seeds, weight = dict(SEEDS0), dict.fromkeys(ids, 0.0)
    for step in range(70):
        best, lab = np.full(new.shape, np.inf), np.zeros(new.shape, int)
        for p in ids:
            k = shore_px if p in PORTS else new_px           # ports keep to the coast
            s = tuple(k[np.argmin(((k + 0.5 - seeds[p]) ** 2).sum(1))])
            d = MCP(cost, fully_connected=False).find_costs([s])[0] + weight[p]
            m = d < best
            best[m], lab[m] = d[m], p
        if step == 69:
            break
        size = np.bincount(lab[new], minlength=max(ids) + 1)
        for p in ids:                                        # even sizes, centres drift to the middle
            weight[p] = np.clip(weight[p] + np.clip((size[p] / target - 1) * 0.6, -1, 0.6), -7, 7)
            if size[p]:
                seeds[p] = tuple(0.5 * np.array(seeds[p]) + 0.5 * (np.argwhere(lab == p).mean(0) + 0.5))
        if step in (15, 25, 35, 45):                         # squeezed out: restart inside the largest one of the state
            for p in ids:
                if size[p] < 0.4 * target and p not in PORTS:
                    q = max(states[state_of[p]], key=lambda v: size[v])
                    k = np.argwhere(lab == q)
                    seeds[p] = tuple(k[np.argmax(((k + 0.5 - seeds[q]) ** 2).sum(1))] + 0.5)
                    weight[p] = weight[q]
                    size[q] = 0
    for p in ids:                                            # single pieces only
        l, n = nd.label(lab == p, N4)
        if n > 1:
            lab[(l > 0) & (l != np.bincount(l.ravel())[1:].argmax() + 1)] = -1
    iy, ix = nd.distance_transform_edt(~(new & (lab > 0)), return_indices=True)[1]
    lab = np.where(new, lab[iy, ix], 0)
    size = {p: int((lab == p).sum()) for p in ids}
    bad = sum(nd.label(np.isin(lab, states[s]), N4)[1] - 1 for s in STATES) \
        + sum(nd.label(lab == p, N4)[1] != 1 for p in ids) + sum((shore & (lab == p)).sum() < 4 for p in PORTS)
    return (bad, -min(size.values())), trial, lab


with ThreadPoolExecutor(6) as pool:
    (bad, small), trial, lab = min(pool.map(layout, range(18)), key=lambda q: q[0])
print('trial', trial, 'violations', bad, 'smallest province', -small)

# old island that is sea now goes to the nearest sea province
pad = 12
sl = np.s_[r0 - pad:r1 + pad, c0 - pad:c1 + pad]
win = pid[sl].copy()
issea = np.array([defs[p][0] == 'sea' for p in win.ravel()]).reshape(win.shape)
near = win[tuple(nd.distance_transform_edt(~issea, return_indices=True)[1])]
win = np.where(np.isin(win, ids), near, win)
lost = Counter(win[pad:-pad, pad:-pad][new].tolist())
win[pad:-pad, pad:-pad][new] = lab[new]
res = pid.copy()
res[sl] = win


def crossings(a):
    q = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, :-1], a[1:, 1:]])
    s = np.sort(q, 0)
    return np.argwhere((np.diff(s, axis=0) != 0).all(0))


for _ in range(20):
    x = crossings(win)
    if not len(x):
        break
    for i, j in x:
        win[i, j] = win[i, j + 1] if defs[win[i, j]][0] == defs[win[i, j + 1]][0] else win[i + 1, j] \
            if defs[win[i, j]][0] == defs[win[i + 1, j]][0] else win[i, j]
res[sl] = win

# ---------------------------------------------------------------- write
info = read_bmp(MOD / 'map/provinces.bmp')
px = pix(info).copy()
col = {}
lines = (MOD / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines()
for ln in lines:
    f = ln.split(';')
    if len(f) >= 7 and f[0].isdigit():
        col[int(f[0])] = (int(f[3]), int(f[2]), int(f[1]))
ch = np.argwhere(res != pid)
for r, c in ch:
    px[r, c] = col[res[r, c]]
write_bmp(OUT / 'map/provinces.bmp', info, px)

tinfo = read_bmp(MOD / 'map/terrain.bmp')
ter = pix(tinfo).copy()
isle = np.isin(res, ids)
ter[np.isin(pid, ids) & ~isle] = 15
ter[np.isin(pid, states[526])] = 0                           # Okinawa had the sea texture; vanilla uses plains
yy, xx = np.nonzero(isle)
lat = np.interp((yy + 0.5 - r0) / (r1 - r0), np.linspace(0, 1, 200), np.interp(
    np.linspace(rows[0], rows[1], 200), lat2row(np.linspace(38, 31, 2000)), np.linspace(38, 31, 2000)))
lon = LON[0] + (xx + 0.5 - c0) / (c1 - c0) * (LON[1] - LON[0])
shift = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
mx, my = real_to_map(lon2x(lon), lat2row(lat), shift)
mx, my = np.clip(mx, 1004, 1089).astype(int), my.astype(int)
src = np.where(np.isin(pix(tinfo), (13, 15)) | (pix(tinfo) > 31), 255, pix(tinfo))     # no city or sea texture, no stray index
idx = nd.distance_transform_edt(src[1060:1200, 980:1110] == 255, return_indices=True, return_distances=False)
src = src[1060:1200, 980:1110][tuple(idx)]
ter[yy, xx] = src[my - 1060, mx - 980]
write_bmp(OUT / 'map/terrain.bmp', tinfo, ter)

kinds = {}
for p in ids:
    m = res[yy, xx] == p
    kinds[p] = Counter(defs[q][2] for q in pid[my[m], mx[m]] if defs[q][0] == 'land').most_common(1)[0][0]
wet = nd.binary_dilation(np.isin(res, [p for p, d in defs.items() if d[0] == 'sea']), N4)
coast = {p: bool((wet & (res == p)).any()) for p in ids}
raw = (MOD / 'map/definition.csv').read_bytes()
txt = raw.decode('utf-8')
for p in ids:
    txt, n = re.subn(rf'(?m)^({p};\d+;\d+;\d+;land;)(true|false);\w+;', lambda m: f"{m[1]}{str(coast[p]).lower()};{kinds[p]};", txt)
    assert n == 1
(OUT / 'map/definition.csv').write_bytes(txt.encode('utf-8'))

# ---------------------------------------------------------------- report and checks
size = {p: int((res == p).sum()) for p in ids}
two = np.zeros(res.shape, bool)
h, v = res[:, :-1] != res[:, 1:], res[:-1] != res[1:]
two[:, :-1] |= h
two[:, 1:] |= h
two[:-1] |= v
two[1:] |= v
rv = np.zeros(res.shape, bool)
rv[r0:r1, c0:c1] = river & new
print('island px', int((old > 0).sum()), '->', int(isle.sum()), '| province px', min(size.values()), '-', max(size.values()),
      '| changed px', len(ch), '| real river on a border', round(float(two[rv].mean()), 2))
print('sea provinces that lost pixels', {int(p): (n, int((res == p).sum())) for p, n in lost.items() if defs[p][0] == 'sea'})
print('coastal', sum(coast.values()), 'was', sum(defs[p][1] for p in ids), '| terrain', Counter(kinds.values()))
for s in STATES:
    print('state', s, 'px', sum(size[p] for p in states[s]), 'pieces', nd.label(np.isin(res, states[s]))[1])
for p in np.unique(win):
    a, b = nd.label(pid == p)[1], nd.label(res == p)[1]
    if b > a:
        print('WARN province split', p, a, '->', b)
assert all(coast[p] for p in PORTS), [p for p in PORTS if not coast[p]]
assert not len(crossings(win)), 'X crossing'
