"""Redraw the coast of Korea from the real 10 m coast line and add its islands (run once, 2027-01-01).

usage: reshape_korea.py MOD NE_ADMIN1(without .shp) ETOPO.nc [--dry PICTURE]
Korea stands enlarged on the map; moved_fits.json holds its place, and the real coast is laid on the map with it.  Bays, capes and
islands follow it, North Hamgyong gets the land that was open sea, Jeju and Ulleung become provinces.  The land border with China
stays, and so do ids and colours; the coastal provinces of a state share its ground again where the coast took more than half.
Writes provinces, heightmap, terrain, world_normal.bmp, definition.csv, the state files and the strategic region.
Afterwards: make_rivers.py, soften_coast.py, make_positions.py.
"""
import json
import re
import sys
from pathlib import Path

import netCDF4
import numpy as np
import shapefile
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geo import WATER, kind_masks, lat2row, load_provinces, lon2x, pix, read_bmp, row2lat, write_bmp, x2lon  # noqa: E402

MOD, ADMIN, ETOPO = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
Y0, Y1, X0, X1, K = 960, 1250, 4270, 4500, 8
NORTH = 990                                                    # the sea north of this row stays: the gulf of Peter the Great
KOREA = (525, 527, *range(1708, 1719))
JEJU, ULLEUNG, HAMGYONG = 1711, 1712, 1718
N4, N8 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]), np.ones((3, 3))
fit = next(f for f in json.load(open(HERE / 'moved_fits.json')) if f['name'] == 'Korea')
A, r0, m0 = (np.array(fit[k]) for k in ('A', 'r0', 'm0'))
box = np.s_[Y0:Y1, X0:X1]
pid_all, defs, states = load_provinces(MOD)
assert max(defs) == 15827 and len(states[JEJU]) == 7, 'already done'
old = pid_all[box]
land, sea, lake = (m[box] for m in kind_masks(pid_all, defs))
home = np.zeros(max(defs) + 100, int)
for i in KOREA:
    home[states[i]] = i
now = home[old] > 0
other = land & ~now

# ---- the real land, as the share of every pixel
im = Image.new('L', ((X1 - X0) * K, (Y1 - Y0) * K))
draw = ImageDraw.Draw(im)
for sr in shapefile.Reader(ADMIN).iterShapeRecords():
    if sr.record['adm0_a3'] in ('KOR', 'PRK'):
        q = np.array(sr.shape.points)
        for a, b in zip(list(sr.shape.parts), list(sr.shape.parts[1:]) + [len(q)]):
            r = np.stack([lat2row(q[a:b, 1]), lon2x(q[a:b, 0])], 1)
            m = (r - r0) @ np.linalg.inv(A).T + m0
            draw.polygon([((x - X0) * K, (y - Y0) * K) for y, x in m], fill=255)
share = np.array(im.resize((X1 - X0, Y1 - Y0), Image.BOX)) / 255
rows, cols = np.indices(old.shape)
want = share >= 0.5
lab, n = nd.label(share >= 0.3, N8)
for i, s in enumerate(nd.find_objects(lab), 1):                # small islands count with less
    m = lab[s] == i
    if m.sum() < 60 and share[s][m].sum() >= 2:
        want[s] |= m
lab, n = nd.label(want, N8)
want &= (np.bincount(lab.ravel()) >= 3)[lab]
wave = nd.gaussian_filter1d(np.random.default_rng(5).normal(size=X1 - X0), 2.2)
limit = np.round(NORTH + 1.8 * wave / wave.std() + np.clip((cols[0] + X0 - 4444) * 0.45, -3, 5))
want &= rows + Y0 >= limit
# ---- new shore: only where Korea meets the sea
gone = now & ~want
lab, n = nd.label(gone, N4)
wet = np.unique(lab[nd.binary_dilation(sea, N4) & gone])
gone &= np.isin(lab, wet)
gone &= ~nd.binary_dilation(other, N8, 2)                      # the border with China keeps its end at the sea
new_land = sea & want
korea = (now & ~gone) | new_land
close = nd.distance_transform_edt(~(now | want)) <= 3
for _ in range(2):                                             # one pixel wide spikes and slits
    c = nd.convolve(korea.astype(int), N4, mode='constant')
    big = nd.label(korea, N8)[0]
    big = (np.bincount(big.ravel()) > 200)[big] & korea
    korea &= ~(big & (c <= 2) & now & ~other)
    hole = close & ~korea & ~other & (nd.convolve((korea | other).astype(int), N4, mode='constant') >= 3)
    korea |= hole
water = ~korea & ~other & ~lake
lab, n = nd.label(water, N4)                                   # shut-in puddles become land
size = np.bincount(lab.ravel())
korea |= water & (size < 700)[lab] & (nd.distance_transform_edt(~korea) <= 14) & (rows + Y0 >= NORTH - 6)
water = ~korea & ~other & ~lake

# ---- provinces
new = old.copy()
seed = korea & now
ix = nd.distance_transform_edt(~seed, return_indices=True)[1]
new[korea] = old[ix[0], ix[1]][korea]
s_ix = nd.distance_transform_edt(~(sea & water), return_indices=True)[1]
new[water] = old[s_ix[0], s_ix[1]][water]
fresh, log = {}, []


def even(mask, ids, start, port=()):
    """share mask among the ids: weighted Lloyd steps from the start points"""
    p = np.argwhere(mask).astype(float)
    c, w = np.array(start, float), np.zeros(len(ids))
    aim = len(p) / len(ids)
    for step in range(150):
        k = (((p[:, None] - c) ** 2).sum(2) - w).argmin(1)
        cnt = np.bincount(k, minlength=len(ids))
        for j in range(len(ids)):
            if cnt[j]:
                c[j] += 0.5 * (p[k == j].mean(0) - c[j])
        w += 0.4 * (aim - cnt)
    q = np.argwhere(mask)
    new[q[:, 0], q[:, 1]] = np.array(ids)[k]


lab, n = nd.label(korea, N8)
nxt = max(defs) + 1


def isle(lat, lon, state):
    global nxt
    m = (np.array([lat2row(lat), lon2x(lon)]) - r0) @ np.linalg.inv(A).T + m0
    d = np.where(korea, np.hypot(rows + Y0 + .5 - m[0], cols + X0 + .5 - m[1]), 1e9)
    y, x = np.unravel_index(d.argmin(), d.shape)
    assert d[y, x] < 6, (lat, lon, d[y, x])
    part = lab == lab[y, x]
    if part.sum() < 9:                                         # big enough to click on
        part |= (np.abs(rows - y) <= 1) & (np.abs(cols - x) <= 1)
        korea[part] = True
    new[part] = nxt
    fresh[nxt] = state
    log.append((nxt, state, int(part.sum())))
    nxt += 1
    return part


isle(33.38, 126.55, JEJU)
isle(37.50, 130.87, ULLEUNG)
# North Hamgyong: its own provinces and new ones share the ground that was sea
gain = korea & ~now & (rows + Y0 < 1012) & (cols + X0 > 4395)
mine = np.isin(new, states[HAMGYONG]) & korea & now
main = lab == np.bincount(lab[korea]).argmax()
ground = (mine | gain) & main
grain = 105
more = max(0, round(ground.sum() / grain) - len(states[HAMGYONG]))
at = [np.argwhere(mine & (new == p)).mean(0) for p in states[HAMGYONG]]
spare = np.argwhere(gain & main).astype(float)
for _ in range(more):                                          # each new one starts far from the others
    d = np.min([((spare - a) ** 2).sum(1) for a in at], 0)
    at.append(spare[d.argmax()])
ids = states[HAMGYONG] + list(range(nxt, nxt + more))
for p in ids[len(states[HAMGYONG]):]:
    fresh[p] = HAMGYONG
nxt += more
even(ground, ids, at)
# provinces that lost more than half share ground with their neighbours of the same state
before = np.bincount(old.ravel(), minlength=nxt)
for i in KOREA:
    ps = states[i]
    for p in ps:
        after = np.bincount(new.ravel(), minlength=nxt)
        if before[p] and after[p] < max(0.5 * before[p], 35) and i != HAMGYONG:
            m = new == p
            near = [q for q in np.unique(new[nd.binary_dilation(m, N4) & korea]) if q != p and home[q] == i]
            if not near:
                log.append(('small, alone', p, int(after[p])))
                continue
            q = max(near, key=lambda v: after[v])
            both = ((new == p) | (new == q)) & main
            even(both, [p, q], [np.argwhere(m & main).mean(0), np.argwhere((new == q) & main).mean(0)])
            log.append(('evened', p, q, int(before[p]), int(after[p]), int((new == p).sum())))
# crumbs of a province on the mainland go to the neighbour
for p in np.unique(new[korea]):
    lab2, n = nd.label((new == p) & main, N4)
    if n > 1:
        size = np.bincount(lab2.ravel())
        for k in range(1, n + 1):
            if k != size[1:].argmax() + 1:
                part = lab2 == k
                ring = nd.binary_dilation(part, N4) & ~part & korea
                if ring.any():
                    new[part] = np.bincount(new[ring]).argmax()
for _ in range(10):                                            # four provinces at one point
    a, b, c, e = new[:-1, :-1], new[:-1, 1:], new[1:, :-1], new[1:, 1:]
    y, x = np.nonzero((a != b) & (a != c) & (a != e) & (b != c) & (b != e) & (c != e))
    if not len(y):
        break
    for v, u in zip(y, x):
        for s, t in (((v, u), (v, u + 1)), ((v + 1, u), (v + 1, u + 1)), ((v, u), (v + 1, u)), ((v, u + 1), (v + 1, u + 1))):
            if (korea[s] and korea[t]) or (water[s] and water[t]):
                new[s] = new[t]
                break
water = ~korea & ~other & ~lake
print('sea -> land', int((korea & ~now).sum()), '| land -> sea', int((now & ~korea).sum()), '| new provinces', fresh)
for z in log:
    print(z)
area = np.bincount(new[korea], minlength=nxt)
ids = [p for i in KOREA for p in states[i]] + list(fresh)
shut = [int(p) for p in np.unique(old[nd.binary_dilation(sea, N4) & (land)]) if not (nd.binary_dilation(new == p, N4) & water).any()]
print('no longer on the sea', shut)
print('sizes', np.percentile(area[ids], [0, 5, 50, 95, 100]).tolist(), 'smallest', sorted((int(area[p]), p) for p in ids)[:8])
if '--dry' in sys.argv:
    rng = np.random.default_rng(1)
    col = rng.integers(90, 235, (nxt, 3)).astype(np.uint8)
    o = np.where(water[..., None], np.array([110, 150, 205], np.uint8), np.where(korea[..., None], col[new], np.uint8(205)))
    Image.fromarray(o.astype(np.uint8)).resize(((X1 - X0) * 5, (Y1 - Y0) * 5), 0).save(sys.argv[sys.argv.index('--dry') + 1])
    sys.exit()

# ---------------------------------------------------------------- height, terrain
MAP = MOD / 'map'
info = {f: read_bmp(MAP / f'{f}.bmp') for f in ('provinces', 'heightmap', 'terrain', 'world_normal')}
hall = pix(info['heightmap']).copy()
hm = hall[box].astype(float)
ds = netCDF4.Dataset(ETOPO)
name = next(k for k, v in ds.variables.items() if v.ndim == 2)
lat, lon = (np.array(ds[k][:], float) for k in ds[name].dimensions)
real = (np.stack([rows + Y0 + .5, cols + X0 + .5], -1) - m0) @ A.T + r0
la, lo = row2lat(real[..., 0]), x2lon(real[..., 1])
i0, i1, j0, j1 = [int(np.argmin(np.abs(a - v))) for a, v in ((lat, la.min() - .2), (lat, la.max() + .2), (lon, lo.min() - .2), (lon, lo.max() + .2))]
i0, i1 = min(i0, i1), max(i0, i1)
z = nd.uniform_filter(np.ma.filled(ds[name][i0:i1 + 1, j0:j1 + 1], 0).astype(float), max(1, round(0.045 / abs(lat[1] - lat[0]))))
elev = nd.map_coordinates(z, [(la - lat[i0]) / (lat[1] - lat[0]), (lo - lon[j0]) / (lon[1] - lon[0])], order=1, mode='nearest')
elev = np.maximum(elev, 1)
kept_land = korea & now
q = np.linspace(0, 1, 101)                                     # metres -> height value, as on the rest of Korea
curve = np.quantile(elev[kept_land], q), np.quantile(hm[kept_land], q)
fresh_land = korea & ~now
shore = nd.distance_transform_edt(np.pad(korea | other, 1))[1:-1, 1:-1]
hm[fresh_land] = np.clip(np.interp(elev, *curve), WATER + 1, WATER + 1 + 3.0 * shore)[fresh_land]
soft = nd.gaussian_filter(hm, 1.2)                             # no step where old and new ground meet
seam = nd.binary_dilation(fresh_land, N8, 3) & korea
hm[seam] = np.maximum(soft, WATER + 1)[seam]
cut = water & now
wet_d = nd.distance_transform_edt(water)
hm[cut] = np.maximum(WATER - 2 - wet_d, 80)[cut]
near_cut = korea & nd.binary_dilation(cut, N8, 3)              # the new shore is low
hm[near_cut] = np.minimum(hm, WATER + 1 + 4.0 * shore)[near_cut]
hm = np.round(hm)
assert (hm[korea] > WATER).all() and (hm[water] < WATER).all()
changed = np.zeros(hall.shape, bool)
changed[box] = hm != hall[box]
hall[box] = hm.astype(np.uint8)
write_bmp(MAP / 'heightmap.bmp', info['heightmap'], hall)
n_, (nh, nw) = pix(info['world_normal']).copy(), (info['world_normal']['h'], info['world_normal']['w'])
h2 = hall.astype(float).reshape(nh, 2, nw, 2).mean((1, 3))     # same formula as make_heightmap.py
gx, gy = (np.roll(h2, -1, 1) - np.roll(h2, 1, 1)) / 2, np.gradient(h2, axis=0)
at = nd.binary_dilation(changed.reshape(nh, 2, nw, 2).any((1, 3)), N8)
n_[at, 1] = np.clip(np.round(128 + 5.66 * gy), 0, 255)[at]
n_[at, 2] = np.clip(np.round(128 - 5.67 * gx), 0, 255)[at]
write_bmp(MAP / 'world_normal.bmp', info['world_normal'], n_)
tall = pix(info['terrain']).copy()
ter = tall[box].copy()
ter[cut] = 15
rough = nd.maximum_filter(elev, 7) - nd.minimum_filter(elev, 7)
grain_ = nd.gaussian_filter(np.random.default_rng(9).normal(size=elev.shape), 2.5)
grain_ /= grain_.std()
pick = np.where(elev + 120 * grain_ > 900, 11, np.where(elev + 120 * grain_ > 450, 20, np.where(rough + 60 * grain_ > 260, 2, np.where(grain_ > .3, 17, 0))))
ter[fresh_land] = pick[fresh_land]
tall[box] = ter
write_bmp(MAP / 'terrain.bmp', info['terrain'], tall)

# ---------------------------------------------------------------- provinces, definition.csv, states, region
raw = (MAP / 'definition.csv').read_bytes().decode('utf-8-sig').rstrip('\n').split('\n')
used = {tuple(r.split(';')[1:4]) for r in raw}
rng = np.random.default_rng(1827)
kinds = {}
for p in fresh:
    e = elev[new == p]
    kinds[p] = 'mountain' if e.mean() > 500 else 'hills' if e.mean() > 120 or np.ptp(e) > 350 else 'plains'
    while True:
        c = tuple(str(v) for v in rng.integers(1, 255, 3))
        if c not in used:
            break
    used.add(c)
    cont = next(r.split(';')[7] for r in raw if r.startswith(f'{states[HAMGYONG][0]};'))
    raw.append(';'.join((str(p), *c, 'land', 'false', kinds[p], cont)))
colour = np.zeros((nxt, 3), np.uint8)
for r in raw:
    c = r.split(';')
    if c[0].isdigit():
        colour[int(c[0])] = [int(c[3]), int(c[2]), int(c[1])]
px = pix(info['provinces']).copy()
m = new != old
px[box][m] = colour[new[m]]
write_bmp(MAP / 'provinces.bmp', info['provinces'], px)
full = pid_all.copy()
full[box] = new
wet_id = np.zeros(nxt, bool)
wet_id[[p for p, d in defs.items() if d[0] == 'sea']] = True
touch = set()
for a, b in ((full[:, :-1], full[:, 1:]), (full[:-1], full[1:])):
    k = wet_id[a] != wet_id[b]
    touch |= set(np.unique(a[k]).tolist()) | set(np.unique(b[k]).tolist())
seen = set(np.unique(new).tolist()) | set(np.unique(old).tolist())
for k, r in enumerate(raw):
    c = r.split(';')
    if c[0].isdigit() and int(c[0]) in seen and c[4] != 'lake':
        c[5] = 'true' if int(c[0]) in touch else 'false'
        raw[k] = ';'.join(c)
(MAP / 'definition.csv').write_bytes(('\n'.join(raw) + '\n').encode())


def add(f, ids):
    t = f.read_text(encoding='utf-8')
    b = re.sub(r'(\bprovinces\s*=\s*\{[^}]*?)(\s*\})', lambda q: q[1] + ''.join(f' {p}' for p in ids) + q[2], t, count=1)
    assert b != t
    f.write_text(b, encoding='utf-8')


for i in set(fresh.values()):
    add(next((MOD / 'history/states').glob(f'{i}-*.txt')), [p for p in fresh if fresh[p] == i])
add(MAP / 'strategicregions/186-Korea.txt', list(fresh))
print('written; terrain', kinds)
