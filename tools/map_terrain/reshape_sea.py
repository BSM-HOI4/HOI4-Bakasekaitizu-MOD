"""Redraw the sea provinces and sea regions (run once, 2026-12-31).

usage: reshape_sea.py MOD_DIR OUT_DIR
The coast does not move. Straits, canals, rivers, lakes, narrow waters and every province named in adjacencies.csv or
adjacency_rules.txt keep their shape. The other sea provinces are laid out anew inside their region: even sizes (smaller near
a coast), compact shapes in place of the long strips the map rescale left in the Arctic. Region borders are smoothed and a few
regions change: see MOVES. Writes provinces.bmp and sea_regions.json (region -> sea provinces) to OUT_DIR.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage as nd
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from skimage.segmentation import watershed

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, expand_shift, kind_masks, load_provinces, pix, read_bmp, row2lat, write_bmp, x2lon  # noqa: E402

N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
KEEP_REGIONS = {15, 121, 136, 151, 165, 198, 207, 217, 258, 264, 272, 275, 276, 277, 282, 283}
WHOLE = {1: 255, 165: 283, 217: 264}          # sea provinces that sat in a land region -> the water they belong to
LAND_REGIONS = {167, 228}                     # their few inlets join the sea outside
ARGENTINE_COAST = 284                         # new: the Atlantic side of region 63
NEAR, DENSE = 25, 2.2                         # px from a coast, and how much denser provinces are there


def regions(mod):
    out = {}
    for f in (mod / 'map/strategicregions').glob('*.txt'):
        t = re.sub(r'#.*', '', f.read_text(encoding='utf-8-sig', errors='replace'))
        out[int(re.search(r'\bid\s*=\s*(\d+)', t)[1])] = [int(p) for p in re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', t)[1].split()]
    return out


def cells(job):
    """pixels (n, 2), density, number of cells -> cell of every pixel: weighted Lloyd steps on a warped plane"""
    px, rho, n, seed = job
    rng = np.random.default_rng(seed)
    if n == 1:
        return np.zeros(len(px), int)
    sub = rng.permutation(len(px))[:max(400 * n, 4000)]
    p, w = px[sub].astype(float), rho[sub]
    c = p[rng.choice(len(p), n, replace=False, p=w / w.sum())]
    for k in range(n * 3):                                    # spread the start points
        d = cKDTree(c).query(c, 2)[0][:, 1]
        i = int(np.argmin(d))
        far = p[rng.integers(len(p), size=30)]
        c[i] = far[np.argmax(cKDTree(np.delete(c, i, 0)).query(far)[0])] if n > 1 else c[i]
    for _ in range(60):
        k = cKDTree(c).query(p)[1]
        s = np.bincount(k, w, n)
        m = np.stack([np.bincount(k, w * p[:, a], n) for a in (0, 1)], 1)
        c = np.where(s[:, None] > 0, m / np.maximum(s, 1e-9)[:, None], p[rng.integers(len(p), size=n)])
    r0, c0 = px.min(0) - 2
    shape = px.max(0) - (r0, c0) + 3
    warp = [nd.gaussian_filter(rng.normal(size=shape), 9) for _ in range(2)]
    q = px + np.stack([g[px[:, 0] - r0, px[:, 1] - c0] / g.std() * 3.0 for g in warp], 1)
    lab = np.zeros(shape, int)
    at = px[:, 0] - r0, px[:, 1] - c0
    lab[at] = cKDTree(c).query(q)[1] + 1
    mask = lab > 0
    for v, b in enumerate(nd.find_objects(lab), 1):           # single pieces only
        if b:
            l, k = nd.label(lab[b] == v, N4)
            if k > 1:
                lab[b][(l > 0) & (l != np.bincount(l.ravel())[1:].argmax() + 1)] = 0
    lab = watershed(np.zeros(shape, np.uint8), lab, connectivity=1, mask=mask)
    return lab[at] - 1


def crossings(a):
    a = np.concatenate([a, a[:, :1]], 1)
    p, q, r, t = a[:-1, :-1], a[:-1, 1:], a[1:, :-1], a[1:, 1:]
    return np.argwhere((p != q) & (p != r) & (p != t) & (q != r) & (q != t) & (r != t))


def alone(a):
    k = np.ones(a.shape, bool)
    k[1:] &= a[1:] != a[:-1]
    k[:-1] &= a[1:] != a[:-1]
    for d in (1, -1):
        k &= np.roll(a, d, 1) != a
    return k


def whole(final, new, is_sea):
    """every region is one connected piece of sea: smaller pieces join the region they share the longest border with"""
    edge = Counter()
    for a, b in ((new[:-1], new[1:]), (new, np.roll(new, -1, 1))):
        k = (a != b) & is_sea[a] & is_sea[b]
        for (p, q), c in zip(*np.unique(np.stack([a[k], b[k]], 1), axis=0, return_counts=True)):
            edge[int(p), int(q)] += int(c)
            edge[int(q), int(p)] += int(c)
    near = defaultdict(dict)
    for (p, q), c in edge.items():
        near[p][q] = c
    for z in sorted(set(final.values()) - KEEP_REGIONS):
        todo, parts = {p for p, r in final.items() if r == z}, []
        while todo:
            stack, part = [todo.pop()], set()
            while stack:
                p = stack.pop()
                part.add(p)
                more = {q for q in near[p] if q in todo}
                todo -= more
                stack += more
            parts.append(part)
        for part in sorted(parts, key=len)[:-1]:
            c = Counter()
            for p in part:
                for q, n in near[p].items():
                    if final[q] != z:
                        c[final[q]] += n
            if c:
                aim = c.most_common(1)[0][0]
                print('separate piece of', z, 'joins', aim, sorted(part))
                for p in part:
                    final[p] = aim


def main():
    mod, out = Path(sys.argv[1]), Path(sys.argv[2])
    pid, defs, _ = load_provinces(mod)
    land, sea, _ = kind_masks(pid, defs)
    n = max(defs) + 1
    is_sea = np.array([p in defs and defs[p][0] == 'sea' for p in range(n)])
    old_reg = regions(mod)
    reg = np.zeros(n, int)
    for r, v in old_reg.items():
        reg[v] = r
    assert ARGENTINE_COAST not in old_reg, 'already applied'
    area = np.bincount(pid.ravel(), minlength=n)
    shore = nd.distance_transform_edt(~land)

    # ------------------------------------------------------------ provinces that keep their shape
    keep = np.zeros(n, bool)
    for ln in (mod / 'map/adjacencies.csv').read_text(encoding='utf-8-sig', errors='replace').splitlines():
        f = ln.split(';')
        for v in (f[0], f[1], f[3]) if len(f) > 3 else ():
            if v.strip().isdigit() and int(v) < n:
                keep[int(v)] = True
    rules = re.sub(r'#.*', '', (mod / 'map/adjacency_rules.txt').read_text(encoding='utf-8-sig', errors='replace'))
    for b in re.findall(r'required_provinces\s*=\s*\{([^}]*)\}', rules):
        keep[[int(v) for v in b.split()]] = True
    keep[[int(v) for v in re.findall(r'\bicon\s*=\s*(\d+)', rules) if int(v) < n]] = True
    wide = nd.maximum(shore, pid, np.arange(n))
    keep |= (area < 250) | (np.nan_to_num(wide) < 5) | np.isin(reg, list(KEEP_REGIONS)) | ~is_sea
    for a, b in WHOLE.items():
        reg[(reg == a) & is_sea] = b
    free = ~keep[pid]

    # ------------------------------------------------------------ regions on the pixel grid
    zone = np.where(sea, reg[pid], 0)
    shift = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
    yy, xx = np.indices(pid.shape, dtype=np.float32)
    lat, lon = row2lat(yy + 0.5 + shift[0]), x2lon(xx + 0.5 + shift[1])
    zone[(zone == 63) & (lon > -67.3)] = ARGENTINE_COAST      # Cape Horn parts the Pacific from the Atlantic
    top, east = 79.6 + 0.5 * np.sin(lon / 5), 59 + 2 * np.sin(lat * 1.7)      # Barents Sea up to Svalbard and Franz Josef Land
    zone[(zone == 252) & (lat < top) & (lon > -30) & (lon < east) & (lat > 68)] = 46
    stray = np.isin(zone, list(LAND_REGIONS)) & sea
    i = nd.distance_transform_edt(~(sea & ~stray), return_indices=True, return_distances=False)
    zone[stray] = zone[tuple(i)][stray]                       # fjord provinces in a land region: the sea beside them
    best, pick = np.zeros(pid.shape, np.float32), zone.copy()
    s = 6
    for r in np.unique(zone[free & sea]):
        m = zone == r
        rows = np.nonzero(m.any(1))[0]
        a, b = max(0, rows[0] - 4 * s), min(H, rows[-1] + 4 * s + 1)
        g = nd.gaussian_filter(m[a:b].astype(np.float32), s, mode=('nearest', 'wrap'), truncate=3)
        k = g > best[a:b]
        best[a:b][k], pick[a:b][k] = g[k], r
    fixed_zone = zone.copy()
    zone = np.where(free, pick, fixed_zone)

    # ------------------------------------------------------------ which provinces, how many per piece of water
    ids = np.nonzero(~keep & (area > 0))[0]
    yv = np.bincount(pid.ravel(), np.repeat(np.arange(H), W), n) / np.maximum(area, 1)
    ang = np.arange(W) / W * 2 * np.pi
    sn, cs = np.bincount(pid.ravel(), np.tile(np.sin(ang), H), n), np.bincount(pid.ravel(), np.tile(np.cos(ang), H), n)
    xv = (np.arctan2(sn, cs) / (2 * np.pi) * W) % W
    home = {}
    order = np.lexsort((zone[free], pid[free]))
    pz = np.stack([pid[free][order], zone[free][order]], 1)
    u, cnt = np.unique(pz, axis=0, return_counts=True)
    for (p, z), c in zip(u, cnt):
        if c > home.get(p, (0, 0))[0]:
            home[int(p)] = (int(c), int(z))
    mine = defaultdict(list)
    for p in ids:
        mine[home[p][1]].append(int(p))
    rho = np.where(shore < NEAR, DENSE, 1.0)
    jobs, meta, left = [], [], np.zeros(pid.shape, bool)
    for z in np.unique(zone[free]):
        m = free & (zone == z)
        l, k = nd.label(m, N4)                                # x = 0 always parts two provinces: the game measures boxes without wrapping
        boxes = nd.find_objects(l)
        sz = np.bincount(l.ravel())
        parts = [c for c in range(1, k + 1) if sz[c] >= 120]
        if len(parts) < k:
            left |= np.isin(l, [c for c in range(1, k + 1) if sz[c] < 120])
        mass = nd.sum(rho, l, parts)
        want = mass / mass.sum() * len(mine[z])
        num = np.maximum(1, np.floor(want)).astype(int)
        while num.sum() < len(mine[z]):
            num[np.argmax(want - num)] += 1
        while num.sum() > len(mine[z]) and (num > 1).any():
            num[np.argmax(np.where(num > 1, num - want, -9))] -= 1
        if num.sum() > len(mine[z]):                          # more pieces than provinces: the smallest join a neighbour
            for c in np.argsort(mass)[:num.sum() - len(mine[z])]:
                num[c] = 0
                left |= l == parts[c]
        for c, q in zip(parts, num):
            if q:
                b = boxes[c - 1]
                px = np.argwhere(l[b] == c) + (b[0].start, b[1].start)
                jobs.append((px, rho[px[:, 0], px[:, 1]], int(q), int(z) * 100 + c))
                meta.append(int(z))
    new = np.where(free, 0, pid)
    got = defaultdict(list)
    with ProcessPoolExecutor(8) as pool:
        for z, job, lab in zip(meta, jobs, pool.map(cells, jobs, chunksize=2)):
            got[z].append((job[0], lab, job[2]))
    for z, v in got.items():                                  # ids stay near where they were
        cen, ref = [], []
        for a, (px, lab, q) in enumerate(v):
            s_ = np.maximum(np.bincount(lab, minlength=q), 1)
            y = np.bincount(lab, px[:, 0], q) / s_
            x = np.bincount(lab, px[:, 1], q) / s_
            cen += list(zip(y, x))
            ref += [(a, k) for k in range(q)]
        cen = np.array(cen)
        dx = np.abs(xv[mine[z]][:, None] - cen[None, :, 1])
        a, b = linear_sum_assignment((yv[mine[z]][:, None] - cen[None, :, 0]) ** 2 + np.minimum(dx, W - dx) ** 2)
        assert len(a) == len(ref) == len(mine[z]), (z, len(a), len(ref), len(mine[z]))
        names = {ref[j]: mine[z][i] for i, j in zip(a, b)}
        for a, (px, lab, q) in enumerate(v):
            t = np.array([names[a, k] for k in range(q)])
            new[px[:, 0], px[:, 1]] = t[lab]
    left |= new == 0
    new = np.where(sea, watershed(np.zeros(pid.shape, np.uint8), np.where(sea, new, 0), connectivity=1, mask=sea), pid)
    k = (new == 0) & sea
    new[k] = pid[k]
    rng = np.random.default_rng(1)
    for turn in range(80):
        x, one = crossings(new), np.argwhere(alone(new) & sea)
        if not len(x) and not len(one):
            break
        for y, c in one:                                      # single pixels join the sea province beside them
            near = [new[a, b] for a, b in ((y - 1, c), (y + 1, c), (y, c - 1), (y, c + 1)) if 0 <= a < H and 0 <= b < W and sea[a, b]]
            if near:
                new[y, c] = near[int(rng.integers(len(near)))]
        for i, j in x:
            c = [(i, j), (i, (j + 1) % W), (i + 1, (j + 1) % W), (i + 1, j)]
            opt = [(c[t], c[(t + d) % 4]) for t in range(4) for d in (1, 3) if sea[c[t]] and sea[c[(t + d) % 4]]
                   and abs(c[t][1] - c[(t + d) % 4][1]) < 2]  # never across x = 0
            # two kept provinces that meet at a corner give up one pixel; everywhere else kept shapes are left alone
            opt = [(a, b) for a, b in opt if (free[a] if turn < 20 else free[b])] or opt
            if opt:
                a, b = opt[rng.integers(len(opt))]
                new[a] = new[b]
            elif j < W - 1:                                   # two seas meet between two corners of land: one side takes a small patch
                a, b = rng.permutation([v for v in c if sea[v]])[:2]
                a, b, m = tuple(a), tuple(b), int(rng.integers(1, 3 + turn // 8))
                ys, xs = slice(max(0, a[0] - m), a[0] + m + 1), [min(max(a[1] + d, 0), W - 1) for d in range(-m, m + 1)]
                patch = new[ys][:, xs]
                g, _ = nd.label((patch == new[a]) & sea[ys][:, xs], N4)
                yy_, xx_ = np.nonzero(g == g[min(m, a[0]), m])
                new[yy_ + ys.start, np.array(xs)[xx_]] = new[b]
    x = crossings(new)
    assert not len(x) and not alone(new)[sea].any(), [(i, j, new[i:i + 2, j:j + 2].tolist(), free[i:i + 2, j:j + 2].tolist()) for i, j in x[:5]]
    assert (new[~free & ~left] != pid[~free & ~left]).sum() < 900 and (new[land] == pid[land]).all()
    missing = sorted(set(np.unique(pid)) - set(np.unique(new)))
    assert not missing, missing

    # ------------------------------------------------------------ write
    colour = np.zeros((n, 3), np.uint8)
    for m in re.finditer(r'(?m)^(\d+);(\d+);(\d+);(\d+);', (mod / 'map/definition.csv').read_text(encoding='utf-8-sig')):
        colour[int(m[1])] = int(m[4]), int(m[3]), int(m[2])
    info = read_bmp(mod / 'map/provinces.bmp')
    img = pix(info).copy()
    img[sea] = colour[new[sea]]
    out.mkdir(exist_ok=True)
    write_bmp(out / 'provinces.bmp', info, img)
    final = {int(p): z for z, v in mine.items() for p in v}
    for p in np.nonzero(is_sea & keep & (area > 0))[0]:
        final[int(p)] = int(Counter(zone[pid == p].tolist()).most_common(1)[0][0])
    whole(final, new, is_sea)
    res = defaultdict(list)
    for p, z in final.items():
        res[int(z)].append(p)
    json.dump({z: sorted(v) for z, v in sorted(res.items())}, open(out / 'sea_regions.json', 'w'))

    # ------------------------------------------------------------ report
    a2 = np.bincount(new.ravel(), minlength=n)
    ob = nd.find_objects(new)
    assert not set(new[:, 0]) & set(new[:, -1])
    asp = {p: max((b[0].stop - b[0].start) / (b[1].stop - b[1].start), (b[1].stop - b[1].start) / (b[0].stop - b[0].start))
           for p in ids for b in [ob[p - 1]] if b[1].stop - b[1].start < W // 2}
    print('sea provinces', int((is_sea & (area > 0)).sum()), 'redrawn', len(ids), '| px 1/10/50/90/99/max',
          np.percentile(area[ids], [1, 10, 50, 90, 99, 100]).astype(int), '->', np.percentile(a2[ids], [1, 10, 50, 90, 99, 100]).astype(int))
    print('longer than 3:1', sum(v > 3 for v in asp.values()), '| widest box', max(b[1].stop - b[1].start for p in ids for b in [ob[p - 1]] if p in asp),
          '| moved to another region', sum(reg[p] != z for p, z in final.items()))
    print('regions', {z: len(v) for z, v in res.items() if set(v) != {p for p in old_reg.get(z, []) if is_sea[p]}})


if __name__ == '__main__':
    main()
