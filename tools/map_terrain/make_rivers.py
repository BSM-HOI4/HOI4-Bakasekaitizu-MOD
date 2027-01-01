"""Draw rivers.bmp from Natural Earth 10m river centerlines on the rescaled BSM map.

usage: make_rivers.py MOD_DIR NE_SHAPEFILE(without .shp) ELEV.npy OUT_DIR
ELEV.npy is the output of place_moved.py (metres on the map grid); OUT_DIR holds its moved_fits.json and
moved_mask.npy, moved_raw.npy and the drained.json of drain_rivers.py. Rivers of moved landmasses are drawn at the
BSM place and size, never at the real one. Courses keep to province borders like vanilla (86 % of its river pixels
touch one) and leave the real course by up to CORRIDOR pixels for that.

Rules kept (measured on vanilla 1.20.2): one pixel wide, 4-connected, every connected system is a tree with
exactly one source (index 0), every tributary ends in one flow-in pixel (index 1) touching one pixel of the
river it joins, nothing else touches.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapefile
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from skimage.graph import MCP

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import (H, W, expand_shift, kind_masks, lat2row, load_provinces, lon2x, pix, read_bmp, real_to_map,  # noqa: E402
                 row2lat, write_bmp)

MOD, NE, ELEV, OUT = Path(sys.argv[1]), sys.argv[2], np.load(sys.argv[3]), Path(sys.argv[4])
MIN_LEN = 12                     # shortest river in pixels
MIN_TRIB = 9
SNAP = 3.0                       # px: line end to another line
EXTEND = 25                      # px: carry a river mouth on to the BSM coast
CORRIDOR = 14                    # px: allowed distance from the real course
OFF_BORDER = 9.0                 # extra cost of a pixel inside a province
SHORT = 0.6                      # derived rivers (Japan) may be this much shorter than the limits above
SHARE = (0.40, 0.53, 0.68, 0.72)  # vanilla cumulative share of widths 3, 4, 6, 9 (rest 11)

SHIFT = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
pid, defs, _ = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
MASK = np.load(OUT / 'moved_mask.npy')
FITS = json.load(open(OUT / 'moved_fits.json'))
RAW = np.load(OUT / 'moved_raw.npy')                         # ELEV before plateau shores were lowered
DRAINED = {int(k): v for k, v in json.load(open(OUT / 'drained.json')).items()}
water = ~land
NORTH = np.s_[330:870, 100:1760]                             # northern North America: straight borders do not attract rivers
RUN = 10                                                     # px: such a border is at least this long


def drop_runs(e, line):
    lab, _ = nd.label(e[NORTH], line)
    e[NORTH] &= np.bincount(lab.ravel())[lab] < RUN
    return e


east = drop_runs(np.pad(pid[:, :-1] != pid[:, 1:], ((0, 0), (0, 1))), [[0, 1, 0]] * 3)
south = drop_runs(np.pad(pid[:-1] != pid[1:], ((0, 1), (0, 0))), [[0] * 3, [1] * 3, [0] * 3])
border = east | south
side = border.copy()                                         # both sides of every border
side[:, 1:] |= east[:, :-1]
side[1:] |= south[:-1]
wet4 = nd.binary_dilation(water, [[0, 1, 0], [1, 1, 1], [0, 1, 0]])

# ---------------------------------------------------------------- vertex graph
stats = defaultdict(int)
verts, edges, ends, names, tips, dom = [], [], [], [], [], []


def elev_at(x, y):
    return RAW[min(H - 1, max(0, int(y))), int(x) % W]


def courses():
    """points (lon, lat) of a line, its name and the only landmass it belongs to (None: any)"""
    for sr in shapefile.Reader(NE).shapeRecords():
        s, name = sr.shape, sr.record['name_en'] or sr.record['name'] or '?'
        p = np.array(s.points, float)
        if len(p) and 'canal' not in f"{sr.record['featurecla']} {name}".lower():
            for a, b in zip(list(s.parts), list(s.parts[1:]) + [len(p)]):
                yield p[a:b], name, None
    for k, v in DRAINED.items():
        for i, c in enumerate(v):
            yield np.array(c, float), f"{next(f['name'] for f in FITS if f['index'] == k)} {i}", k


for p, name, only in courses():
    for a, b in ((0, len(p)),):
        real = np.stack(real_to_map(lon2x(p[a:b, 0]), lat2row(p[a:b, 1]), SHIFT), 1)
        places = [(0, real)] if only is None else []
        for f in FITS:
            if (f['index'] != only) if only is not None else (f['index'] in DRAINED):
                continue
            q = (real[:, ::-1] - f['r0']) @ np.linalg.inv(np.array(f['A'])).T + f['m0']
            on = (q[:, 0] >= 0) & (q[:, 0] < H) & (q[:, 1] >= 0) & (q[:, 1] < W)
            if (MASK[q[on, 0].astype(int), q[on, 1].astype(int)] == f['index']).any():
                places.append((f['index'], q[:, ::-1]))
        for place, xy in places:
            # densify to <= 1 px
            d = np.abs(np.diff(xy, axis=0)).max(1)
            seg = [xy[:1]]
            for i, n in enumerate(np.maximum(1, np.ceil(d)).astype(int)):
                f = np.arange(1, n + 1)[:, None] / n
                seg.append(xy[i] + (xy[i + 1] - xy[i]) * f)
            xy = np.concatenate(seg)
            o = sum(map(len, verts))
            verts.append(xy)
            dom.append(np.full(len(xy), place))
            edges.append(np.stack([np.arange(o, o + len(xy) - 1), np.arange(o + 1, o + len(xy))], 1))
            names.append(name)
            tips += [o, o + len(xy) - 1]
            # only the downstream end may be joined to another line: joining sources would link separate basins
            de = elev_at(*xy[-1]) - elev_at(*xy[0]) if only is None else 0
            stats['lines drawn upstream'] += int(de > 30)
            ends.append((o if de > 30 else o + len(xy) - 1, len(verts) - 1))
line_of = np.concatenate([np.full(len(v), i) for i, v in enumerate(verts)])
V = np.concatenate(verts)
dom = np.concatenate(dom)
E = np.concatenate(edges)
tree = cKDTree(V)
extra = [np.array(sorted(tree.query_pairs(0.02)), int).reshape(-1, 2)]
for v, ln in ends:                                           # snap loose ends to the nearest other line
    near = [j for j in tree.query_ball_point(V[v], SNAP) if line_of[j] != ln and dom[j] == dom[v]]
    if near:
        extra.append(np.array([[v, min(near, key=lambda j: np.hypot(*(V[j] - V[v])))]]))
E = np.concatenate([E] + extra)
xi, yi = np.floor(V[:, 0]).astype(int), np.floor(V[:, 1]).astype(int)
ok = (xi >= 2) & (xi < W - 2) & (yi >= 2) & (yi < H - 2)
ok[ok] = land[yi[ok], xi[ok]] & (MASK[yi[ok], xi[ok]] == dom[ok])
touch = np.zeros(len(V), bool)                               # last land vertex before water
wetedge = ok[E[:, 0]] != ok[E[:, 1]]
touch[E[wetedge].ravel()] = True
touch &= ok
inb = np.zeros(len(V), bool)
inb[ok] = nd.binary_dilation(water, iterations=4)[yi[ok], xi[ok]]
touch &= inb                                                 # not at the seam of a moved landmass
E = E[ok[E[:, 0]] & ok[E[:, 1]]]
wgt = np.hypot(*(V[E[:, 0]] - V[E[:, 1]]).T) + 1e-6
n = len(V)
g = coo_matrix((wgt, (E[:, 0], E[:, 1])), (n, n)).tocsr()
g = g.maximum(g.T)
is_tip = np.zeros(n, bool)
is_tip[tips] = True
_, comp = connected_components(g, directed=False)
members = defaultdict(list)
for v in np.nonzero(ok)[0]:
    members[comp[v]].append(v)
near_sea = nd.binary_dilation(sea, iterations=5)
km = 111.2 * np.abs(row2lat(V[:, 1]) - row2lat(V[:, 1] + 1))  # km per px (rows)

outlets = []
for vs in members.values():
    vs = np.array(vs)
    if len(vs) < MIN_LEN * SHORT:
        continue
    t = vs[touch[vs]]
    tip = vs[is_tip[vs] & inb[vs]]                       # ends just short of the coast
    cand = np.unique(np.concatenate([t, tip]))
    if len(cand):                                            # a source can also lie near the shore: keep the low ones
        ce = np.maximum(RAW[yi[cand], xi[cand]], 0)
        low = min(ce.min(), np.maximum(RAW[yi[vs], xi[vs]], 0).min() + 200)
        cand = cand[ce <= low + 60]
    s_ = cand[near_sea[yi[cand], xi[cand]]] if len(cand) else cand
    if len(s_):
        outlets += s_.tolist()
        stats['systems to sea'] += 1
    else:
        pool = cand if len(cand) else vs[is_tip[vs]]
        if len(pool):                                        # lake or inland basin: lowest point
            outlets.append(int(pool[np.argmin(RAW[yi[pool], xi[pool]])]))
            stats['systems to lake/inland'] += 1
dist, pred, root = dijkstra(g, directed=False, indices=outlets, return_predecessors=True, min_only=True)

# ---------------------------------------------------------------- trees: upstream length, main stems
order = np.argsort(-np.where(np.isfinite(dist), dist, -1))
up = np.zeros(n)                                             # upstream network length (km)
far = np.where(np.isfinite(dist), dist, 0)                   # farthest source distance
child = defaultdict(list)
for v in order:
    if not np.isfinite(dist[v]):
        break
    p = pred[v]
    if p >= 0:
        up[p] += up[v] + (dist[v] - dist[p]) * km[v]
        far[p] = max(far[p], far[v])
        child[p].append(v)
stems = []
stack = [(r, None) for r in sorted(set(root[root >= 0].tolist()))]
while stack:                                                 # Horton order: follow the largest upstream length
    v, parent = stack.pop()
    path = [v]
    me = len(stems)
    stems.append(None)
    while child[v]:
        c = sorted(child[v], key=lambda q: (up[q] + far[q] * 10), reverse=True)
        stack += [(q, me) for q in c[1:]]
        v = c[0]
        path.append(v)
    stems[me] = (path[::-1], parent)                         # source -> mouth
ln = [dist[p[0]] - dist[p[-1]] for p, _ in stems]


def shortest(i):
    return (MIN_LEN if stems[i][1] is None else MIN_TRIB) * (SHORT if dom[stems[i][0][0]] in DRAINED else 1)


idx = [i for i in range(len(stems)) if ln[i] >= shortest(i)]
depth, top = {}, {}
for i in range(len(stems)):
    d, q = 0, stems[i][1]
    while q is not None:
        d, q = d + 1, stems[q][1]
    depth[i] = d
    q = i
    while stems[q][1] is not None:
        q = stems[q][1]
    top[i] = q
idx.sort(key=lambda i: (depth[i], -up[stems[i][0][-1]]))

# ---------------------------------------------------------------- routing
riv = np.zeros((H, W), np.int32)                             # stem index + 1
deg_px = np.zeros((H, W), np.uint8)
flow = np.zeros((H, W))
source, merge, tail = [], [], {}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


_, (wy, wx) = nd.distance_transform_edt(land, return_indices=True)     # nearest water pixel


def route(i, corridor, wide=False, hug=OFF_BORDER):
    path, parent = stems[i]
    xy = V[path]
    if parent is None:                                       # carry a course that stops short on to the water
        x, y = xy[-1]
        t = np.array([wx[int(y), int(x)] + 0.5, wy[int(y), int(x)] + 0.5])
        k = int(np.ceil(np.abs(t - xy[-1]).max()))
        if 1 < k <= EXTEND:
            f = np.arange(1, k)[:, None] / k
            xy = np.concatenate([xy, xy[-1] + (t - xy[-1]) * f])
            path = list(path) + [path[-1]] * (k - 1)
    x0, y0 = np.maximum(np.floor(xy.min(0)).astype(int) - corridor - 2, 1)
    x1, y1 = np.minimum(np.floor(xy.max(0)).astype(int) + corridor + 3, [W - 1, H - 1])
    sl = np.s_[y0:y1, x0:x1]
    base = np.ones((y1 - y0, x1 - x0), bool)
    px = np.floor(xy).astype(int) - [x0, y0]
    base[px[:, 1], px[:, 0]] = False
    d, (ny, nx) = nd.distance_transform_edt(base, return_indices=True)
    ground = RAW[sl]
    climb = np.clip((ground - ground[ny, nx] - 60) / 150, 0, 6)     # stay in the valley
    occ = riv[sl] > 0
    block8 = nd.binary_dilation(occ, np.ones((3, 3)))
    soft = 2.5 if hug < 2 else 6.0
    if NORTH[1].start < xy[:, 0].mean() < NORTH[1].stop and NORTH[0].start < xy[:, 1].mean() < NORTH[0].stop:
        soft, hug = 1.0, min(hug, 1.0)                       # the borders were moved on to the rivers: keep to the real course
    cost = 1 + (d / soft) ** 2 + hug * ~side[sl] + 0.3 * ~border[sl] + climb
    free = land[sl] & ~block8 & (d <= corridor)
    if parent is None:
        # stay off the shore except at the mouth
        w = wet4[sl]
        end_d = np.hypot(*(np.indices(d.shape)[::-1] - px[-1][:, None, None]))
        mouth = free & w & (end_d <= corridor + 4)
        if mouth.any():
            goal, extra_c = mouth, end_d * 2
        else:
            goal, extra_c = free & (end_d <= 2), end_d
        free = (free & ~w) | goal
    else:
        if wide:                                             # any river of the same system, further away
            same = np.isin(riv[sl], [j + 1 for j in tail if top[j] == top[i]])
        else:
            same = riv[sl] == parent + 1
        tgt = same & (deg_px[sl] == 2)
        nt = nd.convolve(tgt.astype(int), [[0, 1, 0], [1, 0, 1], [0, 1, 0]], mode='constant')
        no = nd.convolve(occ.astype(int), [[0, 1, 0], [1, 0, 1], [0, 1, 0]], mode='constant')
        end_d = np.hypot(*(np.indices(d.shape)[::-1] - px[-1][:, None, None]))
        goal = land[sl] & ~occ & (nt == 1) & (no == 1) & ((d <= corridor + 1) if wide else (end_d <= corridor + 6))
        n8 = nd.convolve((occ & ~same).astype(int), np.ones((3, 3), int), mode='constant')
        goal &= n8 == 0
        extra_c = end_d
        free = (free & ~wet4[sl]) | goal
    if not goal.any():
        FAIL[0] = 'no goal'
        return None
    # start only where a goal can be reached
    fl4 = nd.label(free & ~goal)[0]
    reach = np.unique(fl4[nd.binary_dilation(goal, [[0, 1, 0], [1, 1, 1], [0, 1, 0]])])
    st = np.argwhere(np.isin(fl4, reach[reach > 0]) & (d <= 1.5))
    if not len(st):
        FAIL[0] = 'no start'
        return None
    # first free cell along the course
    f2 = free & ~goal
    ti = cKDTree(px[:, ::-1]).query(st)[1]
    s = st[np.argmin(ti)]
    if hug >= 2:                                             # begin on a border close to the source
        s2 = np.argwhere(np.isin(fl4, reach[reach > 0]) & side[sl] & (d <= corridor * 0.7))
        if len(s2):
            t2 = cKDTree(px[:, ::-1]).query(s2)[1]
            k = np.maximum(t2 - ti.min(), 0) + 1.5 * d[tuple(s2.T)]
            k[t2 - ti.min() >= MIN_LEN] = np.inf             # further down would cut off the upper course
            if k.min() <= 25:
                s = s2[np.argmin(k)]
    c = np.where(f2, cost, -1.0)
    c[goal] = 1 + extra_c[goal] + hug * ~side[sl][goal]
    # goals are terminal: search over free cells, then take the best goal
    m = MCP(np.where(goal, 1e6 + c, c), fully_connected=False)
    cum, _ = m.find_costs([tuple(s)])
    gc = np.where(goal, cum, np.inf)
    b = np.unravel_index(np.argmin(gc), gc.shape)
    if not np.isfinite(gc[b]) or gc[b] >= 2e6:
        FAIL[0] = 'no path'
        return None
    tb = np.array(m.traceback(b))
    if len(tb) < shortest(i):
        FAIL[0] = 'short'
        return None
    ti = cKDTree(px[:, ::-1]).query(tb)[1]
    fl = np.maximum.accumulate(up[np.array(path)[ti]])
    return tb + [y0, x0], fl, float(d[tuple(tb.T)].mean()), int(ti[0])


off, skipped = [], []
FAIL = ['']
queue = list(idx)
while queue:
    i = queue.pop(0)
    path, parent = stems[i]
    r = None
    if parent is None or parent in tail:
        r = route(i, CORRIDOR) or route(i, 10, hug=1.5) or route(i, CORRIDOR + 6)
    if r is None and parent is not None:
        r = route(i, CORRIDOR * 2, True) or route(i, CORRIDOR * 4, True)
    if r is None:
        stats['skipped: no room'] += 1
        skipped.append((names[line_of[path[len(path) // 2]]], round(ln[i]), *V[path[-1]].astype(int).tolist(), parent in tail, FAIL[0]))
        continue
    tb, fl, od, cut = r
    cut = min(cut, len(path))
    if cut >= MIN_LEN:                                       # upstream part cut off by water or another river
        stems.append((path[:cut], parent))
        ln.append(dist[path[0]] - dist[path[cut - 1]])
        top[len(stems) - 1] = top[i]
        queue.insert(0, len(stems) - 1)
        stats['split'] += 1
    off.append(od)
    riv[tuple(tb.T)] = i + 1
    flow[tuple(tb.T)] = fl
    deg_px[tuple(tb.T)] = 2
    deg_px[tuple(tb[0])] = deg_px[tuple(tb[-1])] = 1
    tail[i] = tb
    if parent is None:
        source.append(tuple(tb[0]))
        stats['main rivers'] += 1
    else:
        y, x = tb[-1]
        merge.append((y, x))
        deg_px[y, x] = 9
        for dy, dx in N4:
            if 0 < riv[y + dy, x + dx] != i + 1:
                deg_px[y + dy, x + dx] = 3
        stats['tributaries'] += 1

# ---------------------------------------------------------------- widths
m = riv > 0
q = np.quantile(flow[m], SHARE)
idxv = np.array([3, 4, 6, 9, 11], np.uint8)
img = np.where(land, 255, 254).astype(np.uint8)
img[m] = idxv[np.searchsorted(q, flow[m], side='right')]
for p in source:
    img[p] = 0
for p in merge:
    img[p] = 1

# ---------------------------------------------------------------- checks
r = img < 12
lab, nc = nd.label(r)
nb = nd.convolve(r.astype(int), [[0, 1, 0], [1, 0, 1], [0, 1, 0]], mode='constant')
assert not (r[:-1, :-1] & r[1:, :-1] & r[:-1, 1:] & r[1:, 1:]).any(), '2x2 block'
assert (np.bincount(lab[img == 0], minlength=nc + 1)[1:] == 1).all(), 'source count'
assert (nb[img == 0] == 1).all() and (nb[img == 1] == 2).all() and nb[r].max() <= 3
ed = (r[:, :-1] & r[:, 1:]).sum() + (r[:-1] & r[1:]).sum()
assert ed == r.sum() - nc, 'not a forest'
assert not (r & ~land).any()
info = read_bmp(MOD / 'map/rivers.bmp')
OUT.mkdir(parents=True, exist_ok=True)
write_bmp(OUT / 'rivers.bmp', info, img)
stats.update(systems=nc, pixels=int(r.sum()), share_of_land=round(float(r.sum() / land.sum()), 4),
             on_border=round(float(side[r].mean()), 3), mean_offset_px=round(float(np.mean(off)), 2),
             thresholds_km=[round(float(v)) for v in q],
             widths={int(k): int(c) for k, c in zip(*np.unique(img[r], return_counts=True))})
print(json.dumps(stats, ensure_ascii=False))
for f in FITS:
    k = MASK == f['index']
    if (r & k).any():
        print(f"  {f['name']:17s} river share {(r & k).sum() / k.sum():.3f} on border {side[r & k].mean():.2f}"
              f" systems {(img[k] == 0).sum()} tributaries {(img[k] == 1).sum()}")
print('skipped (name, px):', sorted(skipped, key=lambda q: -q[1]))
