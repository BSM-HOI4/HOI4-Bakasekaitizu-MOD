"""Split sea provinces along straits and depth lines, and name more seas (run once, after reshape_sea.py / apply_sea.py).

usage: refine_sea.py MOD_DIR DEPTH.npy OUT_DIR
DEPTH.npy is the registered ETOPO 2022 elevation (register.py's elev_reg.npy). Provinces are only split, never merged or moved:
  1. straits: every line in STRAITS is a wall from coast to coast. A province that lies on both sides is split there, and the
     pairs of provinces that meet across the wall become the adjacency rows that carry the passage rule.
  2. depth: a province lying on both the shelf (< 200 m) and deep water is split along the 200 m line; oversized ones in halves.
Writes provinces.bmp and refine.json (new provinces with their parent, strait rows, region -> provinces) to OUT_DIR.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, expand_shift, kind_masks, load_provinces, pix, read_bmp, row2lat, write_bmp, x2lon  # noqa: E402
from reshape_sea import KEEP_REGIONS, N4, alone, cells, crossings, regions  # noqa: E402

# rule -> land provinces on either side of each gap that has to be closed
STRAITS = {
    'Vilkitsky_STRAIT': [(14817, 11261), (14818, 14817)], 'Long_Strait': [(13542, 13063)], 'Smith_SOUND': [(13551, 14643)],
    'Lancaster_Sound': [(13550, 13532)], 'Hudson_Strait': [(3691, 12147)], 'Belle_Strait': [(12698, 7810)],
    'Dixon_Entrance': [(1869, 13202)], 'Hecate_STRAIT': [(1869, 10228)],
    'Georgia_STRAIT': [(7259, 1408)], 'JDF_STRAIT': [(7259, 10242)], 'Mackinac_Strait': [(10233, 5205)],
    'Florida_Strait': [(1843, 7622)], 'Yucatan_Channel': [(12715, 4600)], 'Windward_Passage': [(1594, 7590)],
    'Jamaica_Channel': [(1635, 12304)], 'Mona_Channel': [(7660, 1440)],
    'The_Sound_Channel': [(6287, 9279)], 'Bornholmsgattet': [(6361, 6120)], 'Irbe_Strait': [(185, 6322)],
    'Otranto_Strait': [(10203, 6979), (10203, 9805)], 'Sicily_STRAIT': [(7059, 10091)], 'Malta_STRAIT': [(12003, 4014)],
    'Bonifacio_STRAIT': [(3838, 6891)], 'KERUTI_STRAIT': [(9680, 6741)], 'Tiran_Strait': [(10099, 12101)],
    'Mozambique_Channel': [(5185, 2123)], 'Zanzibar_STRAIT': [(13500, 2196)],
    'Malacca_Strait': [(7463, 4412)], 'Singapore_STRAIT': [(12299, 12113), (12113, 12168)], 'Selat_Sunda': [(10279, 1342)],
    'Karimata_Strait': [(4409, 4211)], 'Lombok_Strait': [(4273, 7293), (7293, 10191), (12162, 1298)],
    'Mentawai_Strait': [(12126, 1460)], 'Makassar_Strait': [(12358, 10237)], 'Balabac_Strait': [(10145, 4282)],
    'San_Bernardino_STRAIT': [(4228, 1311)], 'Kipot_ng_Surigaw': [(1293, 4269)], 'Bashi_CANAL': [(11914, 10241)],
    'TAIWAN_Strait': [(7214, 13770)], 'KEISYU_Strait': [(4160, 1070)], 'DAIREN_Strait': [(1104, 6851)], 'TENSHIN_Strait': [(12043, 3783)],
    'Dampier_Strait': [(10251, 1329)], 'New_Georgia_Strait': [(4252, 10319)], 'Torres_Strait': [(12645, 10637)],
    'Bass_CANAL': [(10665, 1759)], 'Bungo_Strait': [(14766, 10445)], 'Cook_Strait': [(1814, 12632)],
    'SAIPAN_STRAIT': [(3995, 13024)], 'Kaulakahi_Channel': [(4180, 7112)], 'Alenuihaha_Channel': [(12021, 7195)],
    'SOYA_Strait': [(4576, 12207)], 'Tsugaru_Strait': [(9859, 3962)], 'Sado_Strait': [(1117, 9952)], 'NEMRO_Channel': [(13037, 1512)],
    'ETOROF_Channel': [(14571, 14567)],
    'Akashi_Strait': [(14585, 7072)], 'Naruto_Strait': [(9965, 14585)], 'Kitan_Strait': [(14585, 7113)], 'Kanmon_Strait': [(11985, 15033)],
    'Kurushima_Strait': [(11946, 4179)], 'Hoyo_Strait': [(7046, 4027)], 'Pok_Strait': [(10201, 7265)],
    'Beagle_Strait': [(5215, 5209)], 'Antarctic_Sound': [(14034, 14029)], 'Magellan_Strait': [(5215, 14795)], 'Mamiya_Strait': [(1742, 7868)],
}
FULL = np.ones((3, 3))
SHELF, CAP_COAST, CAP_SEA, CAP_ARCTIC = 200, 2700, 4600, 5200


def pairs(a, b):
    return np.stack([np.minimum(a, b), np.maximum(a, b)], 1)


def contacts(new, sea, box=None):
    """pixel pairs of different sea provinces that touch: (lower id, higher id, row, column)"""
    out = []
    for dy, dx in ((1, 0), (0, 1)):
        a, b = new[:H - dy, :W - dx], new[dy:, dx:]
        r, c = np.nonzero((a != b) & sea[:H - dy, :W - dx] & sea[dy:, dx:])
        out.append(np.column_stack([pairs(a[r, c], b[r, c]), r, c]))
    c = np.nonzero((new[:, -1] != new[:, 0]) & sea[:, -1] & sea[:, 0])[0]
    out.append(np.column_stack([pairs(new[c, -1], new[c, 0]), c, np.full(len(c), W - 1)]))
    return np.concatenate(out)


def shape(m):
    """aspect ratio of the box, and how much of its convex-ish circle the piece fills"""
    r, c = np.nonzero(m)
    h, w = np.ptp(r) + 1, np.ptp(c) + 1
    return max(h / w, w / h), len(r) / (np.pi * max(np.hypot(r - r.mean(), c - c.mean()).max(), 1) ** 2)


def main():
    mod, out = Path(sys.argv[1]), Path(sys.argv[3])
    pid, defs, _ = load_provinces(mod)
    land, sea, _ = kind_masks(pid, defs)
    first = n0 = max(defs) + 1
    assert n0 == 15388, 'already applied'
    is_sea = [p in defs and defs[p][0] == 'sea' for p in range(n0)]
    reg = np.zeros(n0, int)
    for r, v in regions(mod).items():
        reg[v] = r
    area0 = np.bincount(pid.ravel(), minlength=n0)
    box0 = nd.find_objects(pid)
    new, parent = pid.copy(), {}

    def add(mask_rc, p):
        nonlocal n0
        parent[n0] = p
        new[mask_rc] = n0
        n0 += 1
        return n0 - 1

    # ------------------------------------------------------------ 1. straits
    def rim(p):
        b = box0[p - 1]
        m = np.pad(pid[b] == p, 1)
        return np.argwhere(m & ~nd.binary_erosion(m)) + (b[0].start - 1, b[1].start - 1)

    def grow(m, seed):
        """spread the marks in seed through m, step by step"""
        g, front = np.where(m, seed, 0), None
        front = g > 0
        while front.any():
            nxt = np.zeros_like(front)
            f = np.pad(np.where(front, g, 0), 1)
            for src in (f[:-2, 1:-1], f[2:, 1:-1], f[1:-1, :-2], f[1:-1, 2:]):
                t = m & (g == 0) & (src > 0)
                g[t] = src[t]
                nxt |= t
            front = nxt
        return g

    def give(at, p):
        """pixels cut off p become a new province, or join the sea province beside them when they are few"""
        cc = Counter()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = np.clip(at[0] + dy, 0, H - 1), np.clip(at[1] + dx, 0, W - 1)
            cc.update(new[yy, xx][sea[yy, xx] & (new[yy, xx] != p)].tolist())
        if len(at[0]) < 40 and cc:
            new[at] = cc.most_common(1)[0][0]
        else:
            add(at, p)

    def across(win, side, block):
        """pairs of provinces that meet across the wall, and how often"""
        z, k, c = new[win], nd.binary_dilation(block, FULL, iterations=2), Counter()
        for dy, dx in ((1, 0), (0, 1)):
            y, x = side.shape[0] - dy, side.shape[1] - dx
            t = (side[:y, :x] > 0) & (side[dy:, dx:] > 0) & (side[:y, :x] != side[dy:, dx:]) & k[:y, :x]
            for e in map(tuple, pairs(z[:y, :x][t], z[dy:, dx:][t])):
                c[int(e[0]), int(e[1])] += 1
        return c

    def touching(p, q):
        """length of the border between two provinces"""
        r, c = np.nonzero(new == p)
        b = np.s_[max(0, r.min() - 1):r.max() + 2, max(0, c.min() - 1):c.max() + 2]
        z = new[b]
        return sum(int((((u == p) & (v == q)) | ((u == q) & (v == p))).sum()) for u, v in ((z[1:], z[:-1]), (z[:, 1:], z[:, :-1])))

    walls, notes = {}, {}
    for name, gaps in STRAITS.items():
        walls[name] = []
        for a, b in gaps:
            pa, pb = rim(a), rim(b)
            d, i = cKDTree(pb).query(pa)
            for k in np.argsort(d, kind='stable')[:60]:                                 # the narrowest place that has water in it
                u, v = pa[k], pb[i[k]]
                m = int(np.abs(u - v).max())
                ln = np.unique(np.round(u + (v - u) * np.linspace(0, 1, m + 1)[:, None]).astype(int), axis=0)
                ln = ln[sea[ln[:, 0], ln[:, 1]]]
                if len(ln):
                    break
            if not len(ln):
                notes[name] = f'{a}-{b}: no water between them'
                continue
            mid = (u + v) // 2
            for rad in (max(30, int(1.5 * m)), max(20, m), int(0.75 * m) + 6, m // 2 + 5, m // 2 + 3, m // 2 + 2):
                y0, x0 = max(0, mid[0] - rad), max(0, mid[1] - rad)
                win = np.s_[y0:min(H, mid[0] + rad + 1), x0:min(W, mid[1] + rad + 1)]
                block = np.zeros(sea[win].shape, bool)
                block[ln[:, 0] - y0, ln[:, 1] - x0] = True
                lab, _ = nd.label(sea[win] & ~block, N4)
                ring = nd.binary_dilation(block, FULL) & ~block & (lab > 0)
                c = Counter(lab[ring].tolist()).most_common(2)
                if len(c) == 2 and c[1][1] >= max(1, m // 3):
                    break
                c = None
            if c:
                side = np.where(lab == c[0][0], 1, np.where(lab == c[1][0], 2, 0)).astype(np.int8)
            else:                                                                       # islets beside the line: spread from its two sides
                rad = max(12, int(0.75 * m) + 6)
                y0, x0 = max(0, mid[0] - rad), max(0, mid[1] - rad)
                win = np.s_[y0:min(H, mid[0] + rad + 1), x0:min(W, mid[1] + rad + 1)]
                block = np.zeros(sea[win].shape, bool)
                block[ln[:, 0] - y0, ln[:, 1] - x0] = True
                ry, rx = np.nonzero(nd.binary_dilation(block, FULL) & ~block & sea[win])
                sg = np.sign((v[0] - u[0]) * (rx + x0 - u[1]) - (v[1] - u[1]) * (ry + y0 - u[0]))
                seed = np.zeros(block.shape, np.int8)
                seed[ry, rx] = np.where(sg > 0, 1, np.where(sg < 0, 2, 0))
                side = grow(sea[win] & ~block, seed)
            q = nd.distance_transform_edt(side == 0, return_indices=True, return_distances=False)
            side = np.where((block | (side == 0)) & sea[win], side[tuple(q)], side)      # the line itself goes to its nearer side
            hall = nd.binary_dilation(block, FULL, iterations=2)
            for p in np.unique(new[win][hall & sea[win]]):                              # split what lies on both sides
                r, c = np.nonzero(new == p)
                r0, r1, c0, c1 = min(r.min(), y0), max(r.max() + 1, win[0].stop), min(c.min(), x0), max(c.max() + 1, win[1].stop)
                seed = np.zeros((r1 - r0, c1 - c0), np.int8)
                seed[y0 - r0:win[0].stop - r0, x0 - c0:win[1].stop - c0] = np.where(hall, side, 0)
                mm = new[r0:r1, c0:c1] == p
                if len(np.unique(seed[mm & (seed > 0)])) < 2:
                    continue
                g = grow(mm, seed)
                s_ = 1 if (g == 1).sum() < (g == 2).sum() else 2
                r, c = np.nonzero(g == s_)
                give((r + r0, c + c0), p)
            meet = across(win, side, block)
            if any(touching(*e) > 1.25 * n_ + 3 for e, n_ in meet.items() if e[0] != e[1]):
                best = None                                                             # they also meet elsewhere: a small province fills the gap
                for s_ in (1, 2):
                    reach = nd.distance_transform_edt(~block)
                    dep = max(5.0, 0.55 * m)
                    t = (side == s_) & (reach <= dep)
                    while t.sum() < 70 and dep < rad:
                        dep += 1
                        t = (side == s_) & (reach <= dep)
                    l, n_ = nd.label(t, N4)
                    t = l == np.bincount(l.ravel(), np.where(hall, 1, 0).ravel())[1:].argmax() + 1 if n_ else t
                    o = nd.binary_dilation(t, N4) & (side == 3 - s_) & ~hall
                    if best is None or (o.sum(), -t.sum()) < best[0]:
                        best = (o.sum(), -t.sum()), t
                r, c = np.nonzero(best[1])
                at = r + y0, c + x0
                donors = Counter(new[at].tolist())
                add(at, donors.most_common(1)[0][0])
                for p in donors:                                                        # a donor stays in as many pieces as it was
                    w_ = np.nonzero(new == p)
                    if not len(w_[0]):
                        notes[name] = f'{a}-{b}: {p} was used up'
                        continue
            walls[name].append((win, side, block, float(d[k])))
    strait_new = n0 - first

    def root(p):
        return p if p < first else root(parent[p])

    # ------------------------------------------------------------ 2. depth and size
    keep = np.zeros(n0, bool)
    for ln in (mod / 'map/adjacencies.csv').read_text(encoding='utf-8-sig', errors='replace').splitlines():
        f = ln.split(';')
        for v in (f[0], f[1], f[3]) if len(f) > 3 else ():
            if v.strip().isdigit() and int(v) < first:
                keep[int(v)] = True
    for p, q in parent.items():
        keep[p] = keep[root(q)] and area0[root(q)] < 700
    elev = nd.gaussian_filter(np.load(sys.argv[2]).astype(np.float32), 3, mode=('nearest', 'wrap'))
    shift = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
    shore = nd.distance_transform_edt(~land)
    boxes = nd.find_objects(new)
    todo = [p for p in range(1, n0) if (p >= first or is_sea[p]) and boxes[p - 1] is not None and reg[root(p)] not in KEEP_REGIONS]
    count = Counter()
    for p in todo:
        b = boxes[p - 1]
        m = new[b] == p
        ar = int(m.sum())
        if not ar:
            continue
        lat = float(row2lat((b[0].start + b[0].stop) / 2))
        coast = shore[b][m].mean() < 28
        if keep[p] and ar < 2600 or ar < 1150:
            continue
        done = False
        deep = m & (elev[b] < -SHELF)
        if 0.25 * ar < deep.sum() < 0.75 * ar:                                          # the shelf edge runs through it
            two = np.where(m, np.where(deep, 2, 1), 0)
            for v in (1, 2):                                                            # loose bits go to the other side
                l, k = nd.label(two == v, N4)
                if k > 1:
                    big = np.bincount(l.ravel())[1:].argmax() + 1
                    two[(l > 0) & (l != big)] = 3 - v
            parts = [two == 1, two == 2]
            if all(nd.label(q, N4)[1] == 1 and q.sum() >= max(420, 0.22 * ar) and shape(q)[0] <= 3 and shape(q)[1] > 0.24 for q in parts):
                s = parts[int(parts[0].sum() > parts[1].sum())]
                r, c = np.nonzero(s)
                add((r + b[0].start, c + b[1].start), p)
                count['shelf edge'] += 1
                done = True
        cap = CAP_ARCTIC if lat > 70 else CAP_COAST if coast else CAP_SEA
        if not done and ar > cap:
            k = max(2, round(ar / (cap * 0.72)))
            l, _ = nd.label(m, N4)
            m = l == np.bincount(l.ravel())[1:].argmax() + 1
            px = np.argwhere(m)
            lab = cells((px, np.where(shore[b][m] < 25, 1.6, 1.0), k, p))
            for v in np.argsort(-np.bincount(lab))[1:]:
                r, c = px[lab == v].T
                add((r + b[0].start, c + b[1].start), p)
                count['size'] += 1

    # ------------------------------------------------------------ tidy: no crossings, no single pixels, walls stay closed
    guard = np.zeros(pid.shape, np.int32)                                               # id of wall side near each wall
    g = 0
    for v in walls.values():
        for win, side, block, _ in v:
            k = nd.binary_dilation(block, FULL, iterations=3) & (side > 0)
            guard[win] = np.where(k, g + side.astype(np.int32), guard[win])
            g += 2

    def may(a, b):
        return not (guard[a] and guard[b] and guard[a] != guard[b])
    rng = np.random.default_rng(2)
    for turn in range(120):
        x, one = crossings(new), np.argwhere(alone(new) & sea)
        if not len(x) and not len(one):
            break
        for y, c in one:
            near = [q for q in ((y - 1, c), (y + 1, c), (y, c - 1), (y, c + 1)) if 0 <= q[0] < H and 0 <= q[1] < W and sea[q] and may(q, (y, c))]
            if near:
                new[y, c] = new[near[int(rng.integers(len(near)))]]
        for i, j in x:
            c = [(i, j), (i, (j + 1) % W), (i + 1, (j + 1) % W), (i + 1, j)]
            opt = [(c[t], c[(t + e) % 4]) for t in range(4) for e in (1, 3) if sea[c[t]] and sea[c[(t + e) % 4]]
                   and abs(c[t][1] - c[(t + e) % 4][1]) < 2 and may(c[t], c[(t + e) % 4])]
            if opt:
                a, b = opt[rng.integers(len(opt))]
                new[a] = new[b]
            elif j < W - 1:                                   # one side takes a small patch
                a, b = (tuple(v) for v in rng.permutation([v for v in c if sea[v]])[:2])
                r = 1 + turn // 10
                ys, xs = np.s_[max(0, a[0] - r):a[0] + r + 1], np.s_[max(0, a[1] - r):a[1] + r + 1]
                l, _ = nd.label((new[ys, xs] == new[a]) & sea[ys, xs], N4)
                if may(a, b) or turn > 60:
                    new[ys, xs][l == l[a[0] - ys.start, a[1] - xs.start]] = new[b]
    print('crossings left', [(int(i), int(j)) for i, j in crossings(new)], '| alone', int((alone(new) & sea).sum()), '| turns', turn)
    broken = [p for p, b in enumerate(nd.find_objects(new), 1) if b and (p >= first or is_sea[p]) and nd.label(new[b] == p, N4)[1] > 1]
    before = [p for p, b in enumerate(box0, 1) if b and is_sea[p] and nd.label(pid[b] == p, N4)[1] > 1]
    print('provinces newly in pieces', [(p, root(p), [int(v) for v in np.bincount(nd.label(new[b] == p, N4)[0].ravel())[1:]])
                                        for p, b in enumerate(nd.find_objects(new), 1) if p in broken and p not in before])

    size = np.bincount(new.ravel(), minlength=n0)
    for p in [p for p in range(first, n0) if 0 < size[p] < 45]:                          # scraps join a neighbour on their own side
        r, c = np.nonzero(new == p)
        cc = Counter()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = np.clip(r + dy, 0, H - 1), np.clip(c + dx, 0, W - 1)
            for i, j, y, x in zip(yy, xx, r, c):
                if sea[i, j] and new[i, j] != p:
                    cc[int(new[i, j])] += 1 if may((i, j), (y, x)) else -99
        cc = [(n_, q) for q, n_ in cc.items() if n_ > 0 or len(r) < 6]                 # a scrap with no neighbour there goes across
        if cc:
            new[r, c] = max(cc)[1]
    was_split = {p for p, b in enumerate(box0, 1) if b and nd.label(pid[b] == p, N4)[1] > 1}
    for p, b in enumerate(nd.find_objects(new), 1):                                     # specks cut loose from their province
        if b is None or p in was_split or not (p >= first or is_sea[p]):
            continue
        l, k = nd.label(new[b] == p, N4)
        sz = np.bincount(l.ravel())
        for v in range(1, k + 1):
            if sz[v] < 12 and sz[v] < sz[1:].max():
                r, c = np.nonzero(l == v)
                r, c, cc = r + b[0].start, c + b[1].start, Counter()
                if guard[r, c].any():                                                   # leave the walls as they are
                    continue
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    yy, xx = np.clip(r + dy, 0, H - 1), np.clip(c + dx, 0, W - 1)
                    cc.update(new[yy, xx][sea[yy, xx] & (new[yy, xx] != p)].tolist())
                w_ = np.s_[max(0, r.min() - 3):r.max() + 4, max(0, c.min() - 3):c.max() + 4]
                for q, _ in cc.most_common():                                           # unless that makes four provinces meet
                    new[r, c] = q
                    if not len(crossings(new[w_])) and not (alone(new[w_]) & sea[w_])[1:-1, 1:-1].any():
                        break
                    new[r, c] = p
    assert not len(crossings(new)) and not (alone(new) & sea).any(), crossings(new)
    left = [p for p in range(first, n0) if (new == p).any()]
    lut = np.arange(n0)
    lut[left] = np.arange(first, first + len(left))
    new, parent, n0 = lut[new], {first + i: root(p) for i, p in enumerate(left)}, first + len(left)

    # ------------------------------------------------------------ rows for the rules
    con = contacts(new, sea)
    a1 = np.bincount(new.ravel(), minlength=n0)
    yc = np.bincount(new.ravel(), np.repeat(np.arange(H), W), n0) / np.maximum(a1, 1)
    xc = np.bincount(new.ravel(), np.tile(np.arange(W), H), n0) / np.maximum(a1, 1)
    edges = np.unique(con[:, :2], axis=0)
    dx = np.abs(xc[edges[:, 0]] - xc[edges[:, 1]])
    length = np.hypot(np.minimum(dx, W - dx), yc[edges[:, 0]] - yc[edges[:, 1]])
    rows = {}
    for name, v in walls.items():
        gate = Counter()
        for win, side, block, _ in v:
            gate += across(win, side, block)
        if not gate:
            notes.setdefault(name, 'nothing meets across the gap')
            continue
        same = {a: k for (a, b), k in gate.items() if a == b}
        if same:
            notes[name] = f'one province lies on both sides {same}'
            gate = Counter({e: k for e, k in gate.items() if e[0] != e[1]})
            if not gate:
                print('NOT CLOSED', name, same)
                continue
        shut = {e for e in gate}
        spill = {e: round(gate[e] / max(1, int(((con[:, 0] == e[0]) & (con[:, 1] == e[1])).sum())), 2) for e in gate}
        k = np.array([(int(a), int(b)) not in shut for a, b in edges])
        gr = coo_matrix((length[k], (edges[k, 0], edges[k, 1])), (n0, n0))
        src = sorted({e[0] for e in shut} | {e[1] for e in shut})
        dist = dijkstra(gr, directed=False, indices=src)
        det = min(dist[src.index(a), b] - np.hypot(xc[a] - xc[b], yc[a] - yc[b]) for a, b in shut)
        rows[name] = dict(gates=sorted(map(list, shut)), detour=None if np.isinf(det) else int(det), share=min(spill.values()))
    use = rows
    print('\nstraits closed', len(use))
    for k, v in rows.items():
        print(' ', k, 'detour', v['detour'], 'share', v['share'], v['gates'])
    print('no gate:', notes)

    # ------------------------------------------------------------ write
    colour = np.zeros((n0, 3), np.uint8)
    taken = set()
    for m in re.finditer(r'(?m)^(\d+);(\d+);(\d+);(\d+);', (mod / 'map/definition.csv').read_text(encoding='utf-8-sig')):
        taken.add((int(m[2]), int(m[3]), int(m[4])))
        colour[int(m[1])] = int(m[4]), int(m[3]), int(m[2])
    rng = np.random.default_rng(3)
    for p in range(first, n0):
        while True:
            c = (int(rng.integers(5, 130)), int(rng.integers(5, 130)), int(rng.integers(120, 256)))
            if c not in taken:
                break
        taken.add(c)
        colour[p] = c[::-1]
    info = read_bmp(mod / 'map/provinces.bmp')
    img = pix(info).copy()
    k = new != pid
    assert not (k & ~sea).any()
    img[k] = colour[new[k]]
    out.mkdir(exist_ok=True)
    write_bmp(out / 'provinces.bmp', info, img)
    json.dump(dict(new={p: [int(parent[p]), *map(int, colour[p][::-1])] for p in parent}, rules={k: v['gates'] for k, v in use.items()}),
              open(out / 'refine.json', 'w'))
    s0, s1 = area0[[p for p in range(first) if is_sea[p]]], a1[[p for p in range(1, n0) if p >= first or is_sea[p]]]
    print('\nnew provinces', n0 - first, '| at straits', strait_new, '| by', dict(count), '| px 1/50/99/max', np.percentile(s0, [1, 50, 99, 100]).astype(int),
          '->', np.percentile(s1, [1, 50, 99, 100]).astype(int), '| smallest new', sorted(int(a1[p]) for p in range(first, n0))[:8])
    old = np.bincount([reg[p] for p in range(first) if is_sea[p]], minlength=400)
    now = np.bincount([reg[root(p)] for p in parent], minlength=400)
    print('regions that gained', {int(r): (int(old[r]), int(now[r])) for r in np.argsort(-now) if now[r]})


if __name__ == '__main__':
    main()
