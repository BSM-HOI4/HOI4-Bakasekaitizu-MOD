"""Redraw the states and provinces of South America along real divisions and rivers (run once, 2026-12-31).

usage: reshape_samerica.py MOD_DIR NE_ADMIN1 NE_RIVERS(both without .shp) OUT_DIR
The coast, lakes and wide rivers of provinces.bmp do not move. State shapes come from samerica_states.py; inside a state the
provinces get even sizes, and their borders settle on the real rivers and on the real first-level divisions. Province ids and
colours are kept. Writes OUT_DIR/provinces.bmp, definition.csv (coastal, terrain) and samerica.json (state -> provinces).
"""
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.optimize import linear_sum_assignment
from skimage.graph import MCP

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import expand_shift, lat2row, load_provinces, lon2x, pix, read_bmp, real_to_map, write_bmp  # noqa: E402
from samerica_states import CITIES, FIRST_NEW, STATES  # noqa: E402

X0, Y0, X1, Y1 = 1300, 1400, 2150, 2450
N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
COUNTRIES = 'ARG BOL BRA CHL COL ECU GUF GUY PER PRY SUR URY VEN FRA'.split()


def grow(cost, seeds, weight):
    """nearest seed by travel cost; -1 where no seed gets"""
    best, lab = np.full(cost.shape, np.inf), np.full(cost.shape, -1)
    for k, s in enumerate(seeds):
        d = MCP(cost, fully_connected=False).find_costs([s])[0] + weight[k]
        m = d < best
        best[m], lab[m] = d[m], k
    return lab


def snap(px, p):
    return tuple(px[np.argmin(((px + 0.5 - p) ** 2).sum(1))])


def layout(job):
    """mask, cost, start points, fixed flags, shore flags -> label image (index of the start point)"""
    mask, river, edge, shore, start, fixed, port, trials, steps = job
    n, px, area = len(start), np.argwhere(mask), mask.sum()
    if n == 1:
        return np.where(mask, 0, -1)
    sh_px = np.argwhere(shore & mask)
    out = None
    for trial in range(trials):
        rng = np.random.default_rng(trial)
        noise = nd.gaussian_filter(rng.normal(size=mask.shape), 1.5)
        cost = np.where(mask, np.exp(2.0 * noise) + 9.0 * river + 6.0 * edge, -1)
        seeds, w = [np.array(s, float) for s in start], np.zeros(n)
        lim = 0.35 * (area / n) ** 0.5
        for step in range(steps):
            at = [snap(sh_px if port[k] and len(sh_px) else px, seeds[k]) for k in range(n)]
            for k in range(n):                                # no two on one pixel
                while at[k] in at[:k]:
                    at[k] = tuple(px[rng.integers(len(px))])
            lab = grow(cost, at, w)
            if step == steps - 1:
                break
            size = np.bincount(lab[lab >= 0], minlength=n)
            w = np.clip(w + np.clip((size / (area / n) - 1) * 0.8, -1, 0.8), -lim, lim)
            for k in range(n):
                if not fixed[k] and size[k]:
                    seeds[k] = 0.5 * seeds[k] + 0.5 * (np.argwhere(lab == k).mean(0) + 0.5)
            if step in (12, 20, 28):
                for k in range(n):
                    if size[k] < 0.35 * area / n and not fixed[k]:
                        q = int(np.argmax(size))
                        c = np.argwhere(lab == q)
                        seeds[k] = c[np.argmax(((c + 0.5 - seeds[q]) ** 2).sum(1))] + 0.5
                        w[k], size[q] = w[q], 0
        for k in range(n):                                    # single pieces only
            l, m = nd.label(lab == k, N4)
            if m > 1:
                lab[(l > 0) & (l != np.bincount(l.ravel())[1:].argmax() + 1)] = -1
        i = nd.distance_transform_edt(lab < 0, return_indices=True, return_distances=False)
        lab = np.where(mask, lab[tuple(i)], -1)
        size = np.bincount(lab[mask], minlength=n)
        bad = sum(nd.label(lab == k, N4)[1] != 1 for k in range(n)) \
            + sum(port[k] and (shore & (lab == k)).sum() < 3 for k in range(n))
        score = (bad, -size.min())
        if out is None or score < out[0]:
            out = score, lab
    return out[1]


def crossings(a):
    s = np.sort(np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, :-1], a[1:, 1:]]), 0)
    return np.argwhere((np.diff(s, axis=0) != 0).all(0))


def main():
    import shapefile
    mod, ne, ne_rivers, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    pid, defs, states = load_provinces(mod)
    shift = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
    kind = np.array([{'land': 1, 'sea': 2, 'lake': 3}.get(defs[p][0], 0) if p in defs else 0 for p in range(max(defs) + 1)])
    win = pid[Y0:Y1, X0:X1].copy()

    def at(lat, lon):
        x, y = real_to_map(lon2x(np.array([lon])), lat2row(np.array([lat])), shift)
        return np.array([y[0] - Y0, x[0] - X0])

    # ------------------------------------------------------------ real divisions on the map grid
    im, codes, k4 = Image.new('I', ((X1 - X0) * 4, (Y1 - Y0) * 4), 0), [''], 4
    d = ImageDraw.Draw(im)
    for s in shapefile.Reader(ne, encoding='utf-8').iterShapeRecords():
        r = s.record
        if r['adm0_a3'] not in COUNTRIES or (r['adm0_a3'] == 'FRA' and r['name'] != 'Guyane française') \
                or r['iso_3166_2'] in ('CO-SAP', 'EC-W') or '~' in r['iso_3166_2']:
            continue
        codes.append(r['iso_3166_2'])
        p = np.array(s.shape.points)
        mx, my = real_to_map(lon2x(p[:, 0]), lat2row(p[:, 1]), shift)
        for a, b in zip(s.shape.parts, list(s.shape.parts[1:]) + [len(p)]):
            if (p[a:b, 0] * np.roll(p[a:b, 1], -1) - np.roll(p[a:b, 0], -1) * p[a:b, 1]).sum() < 0:
                d.polygon(list(zip((mx[a:b] - X0) * k4, (my[a:b] - Y0) * k4)), fill=len(codes) - 1)
    unit = np.array(im)[2::4, 2::4]
    unit = unit[tuple(nd.distance_transform_edt(unit == 0, return_indices=True, return_distances=False))]
    names = np.array(codes)[unit]

    # ------------------------------------------------------------ states
    rows, new_id = [], FIRST_NEW
    for ln in STATES.strip().splitlines():
        f = [x.strip() for x in ln.split('|')]
        if f[0] == '+':
            f[0], new_id = new_id, new_id + 1
        u, _, pt = f[5].partition('@')
        rows.append(dict(id=int(f[0]), units=u.split(), at=[float(v) for v in pt.split(',')] if pt else None))
    old_ids = [r['id'] for r in rows if r['id'] < FIRST_NEW]
    provs = [p for i in old_ids for p in states[i] if kind[p] == 1]
    lakes = [p for i in old_ids for p in states[i] if kind[p] != 1]      # they stay, in the state around them
    land = np.isin(win, provs)
    lost = [r for r in rows if r['id'] < FIRST_NEW and r['id'] not in states]
    assert not lost, lost
    im = Image.new('L', (X1 - X0, Y1 - Y0), 0)
    d = ImageDraw.Draw(im)
    for s in shapefile.Reader(ne_rivers).iterShapes():
        p = np.array(s.points, float)
        if len(p) and p[:, 0].min() < -34 and p[:, 0].max() > -83 and p[:, 1].min() < 13:
            mx, my = real_to_map(lon2x(p[:, 0]), lat2row(p[:, 1]), shift)
            for a, b in zip(s.parts, list(s.parts[1:]) + [len(p)]):
                d.line([(float(x) - X0 - 0.5, float(y) - Y0 - 0.5) for x, y in zip(mx[a:b], my[a:b])], fill=1)
    river = (np.array(im) > 0) & land
    sea = kind[win] == 2
    shore = land & nd.binary_dilation(sea, N4)
    st = np.zeros(win.shape, int)
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r['units'])].append(r)
    for u, rs in groups.items():
        m = land & np.isin(names, u)
        if len(rs) == 1:
            st[m] = rs[0]['id']
            continue
        comp, n = nd.label(m, N4)
        big = np.argwhere(np.isin(comp, [c for c in range(1, n + 1) if (comp == c).sum() > 400]))
        seeds = [snap(big, at(*r['at'])) for r in rs]
        lab = np.full(win.shape, -1)
        for c in {comp[s] for s in seeds}:
            ks = [k for k, s in enumerate(seeds) if comp[s] == c]
            z = np.zeros(win.shape, bool)
            r0, c0 = np.argwhere(comp == c).min(0)
            r1, c1 = np.argwhere(comp == c).max(0) + 1
            q = np.s_[r0:r1, c0:c1]
            g = layout(((comp == c)[q], river[q], z[q], z[q], [np.array(seeds[k]) - (r0, c0) for k in ks],
                        [True] * len(ks), [False] * len(ks), 3, 30))
            v = lab[q]
            v[g >= 0] = np.array(ks)[g[g >= 0]]
        i = nd.distance_transform_edt(lab < 0, return_indices=True, return_distances=False)
        st[m] = np.array([r['id'] for r in rs])[lab[tuple(i)][m]]
    i = nd.distance_transform_edt(~(st > 0), return_indices=True, return_distances=False)
    st = np.where(land, st[tuple(i)], 0)
    for _ in range(4):                                        # specks cut off by the coast join the state around them
        for s in np.unique(st[st > 0]):
            l, n = nd.label(st == s, N4)
            sz = np.bincount(l.ravel())
            for c in range(1, n + 1):
                if c != sz[1:].argmax() + 1 and sz[c] < 150:
                    ring = nd.binary_dilation(l == c, N4) & (st != s) & (st > 0)
                    if ring.any():
                        st[l == c] = Counter(st[ring].tolist()).most_common(1)[0][0]

    # ------------------------------------------------------------ which province goes where
    size = np.bincount(win[land], minlength=len(kind))
    dens = np.where(land, 1 / np.maximum(size[win], 1), 0)
    comp, n = np.zeros(win.shape, int), 0
    slots = []
    for s in np.unique(st[st > 0]):
        l, m = nd.label(st == s, N4)
        sz = np.bincount(l.ravel())
        for c in range(1, m + 1):
            if sz[c] >= 40 or c == sz[1:].argmax() + 1:
                n += 1
                comp[l == c] = n
                slots.append(int(s))
    need = np.array([dens[comp == c].sum() for c in range(1, n + 1)])
    count = np.maximum(1, np.round(need)).astype(int)
    pins = {}
    for ln in CITIES.strip().splitlines():
        f = [x.strip() for x in ln.split('|')]
        q = at(float(f[1]), float(f[2]))
        port = len(f) > 3
        s = snap(np.argwhere((shore if port else land) & (comp > 0)), q)
        pins[int(f[0])] = (s, port)
        if np.hypot(*(np.array(s) - q)) > 5:
            print('city moved to the shore', f[0], np.round(np.array(s) - q, 1))
    pinned = Counter(comp[s] for s, _ in pins.values())
    for c, k in pinned.items():
        count[c - 1] = max(count[c - 1], k)
    while count.sum() != len(provs):
        step = 1 if count.sum() < len(provs) else -1
        gap = (need - count) * step
        if step < 0:
            gap[[count[c] <= max(1, pinned.get(c + 1, 0)) for c in range(n)]] = -9
        count[int(np.argmax(gap))] += step
    cen = {p: np.argwhere(win == p).mean(0) for p in provs}
    dist = [nd.distance_transform_edt(comp != c) for c in range(1, n + 1)]
    cols = [c for c in range(n) for _ in range(count[c])]
    cost = np.zeros((len(provs), n))
    for a, p in enumerate(provs):
        y, x = np.round(cen[p]).astype(int)
        cost[a] = [dist[c][y, x] ** 1.5 for c in range(n)]
        if p in pins:
            cost[a] = 1e6
            cost[a, comp[pins[p][0]] - 1] = 0
    a, b = linear_sum_assignment(cost[:, cols])
    member = defaultdict(list)
    for i, j in zip(a, b):
        member[cols[j] + 1].append(provs[i])
        assert cost[i, cols[j]] < 1e6, ('city outside its state', provs[i])
    print('components', n, 'provinces', len(provs), '| not in the state of their old centre',
          sum(cost[i, cols[j]] > 0 for i, j in zip(a, b)))

    # ------------------------------------------------------------ draw
    e = np.zeros(win.shape, bool)
    e[:, 1:] |= unit[:, 1:] != unit[:, :-1]
    e[1:] |= unit[1:] != unit[:-1]
    jobs, boxes = [], []
    for c in range(1, n + 1):
        m = comp == c
        r0, c0 = np.argwhere(m).min(0)
        r1, c1 = np.argwhere(m).max(0) + 1
        q = np.s_[r0:r1, c0:c1]
        px = np.argwhere(m)
        start = [np.array(pins[p][0], float) + 0.5 if p in pins else np.array(snap(px, cen[p]), float) for p in member[c]]
        jobs.append((m[q], river[q], e[q] & m[q], shore[q], [s - (r0, c0) for s in start], [p in pins for p in member[c]],
                     [p in pins and pins[p][1] for p in member[c]], 8, 40))
        boxes.append(q)
    res = np.zeros(win.shape, int)
    with ProcessPoolExecutor(8) as pool:
        for c, q, lab in zip(range(1, n + 1), boxes, pool.map(layout, jobs, chunksize=2)):
            v = res[q]
            v[lab >= 0] = np.array(member[c])[lab[lab >= 0]]
    left = land & (res == 0)                                  # islets: the nearest province of the same state
    for s in np.unique(st[left]):
        i = nd.distance_transform_edt(~((st == s) & (res > 0)), return_indices=True, return_distances=False)
        m = left & (st == s)
        res[m] = res[tuple(i)][m]
    new = np.where(land, res, win)
    state_of = {p: slots[c - 1] for c in member for p in member[c]}
    for turn in range(30):
        x = crossings(new)
        if not len(x):
            break
        for i, j in x:
            v = new[i:i + 2, j:j + 2]
            done = False
            for (a, b), (c, d2) in (((0, 0), (0, 1)), ((0, 0), (1, 0)), ((1, 1), (0, 1)), ((1, 1), (1, 0))):
                p, q = v[a, b], v[c, d2]
                if p in state_of and q in state_of and state_of[p] == state_of[q] and (new == p).sum() > 40:
                    v[a, b], done = q, True
                    break
            if not done:
                for (a, b), (c, d2) in (((0, 0), (0, 1)), ((0, 0), (1, 0)), ((1, 1), (0, 1)), ((1, 1), (1, 0))):
                    if v[a, b] in state_of and v[c, d2] in state_of:
                        if turn % 2:
                            v[c, d2] = v[a, b]
                        else:
                            v[a, b] = v[c, d2]
                        break
                else:                                         # land and sea on the diagonals
                    for (a, b), (c, d2) in (((0, 0), (1, 1)), ((0, 1), (1, 0))):
                        if v[a, b] in state_of and v[c, d2] in state_of:
                            v[c, d2] = v[a, b]
    assert ((new != win) <= land).all()

    # ------------------------------------------------------------ write
    info = read_bmp(mod / 'map/provinces.bmp')
    img = pix(info).copy()
    txt = (mod / 'map/definition.csv').read_bytes().decode('utf-8')
    colour = np.zeros((len(kind), 3), np.uint8)
    for m in re.finditer(r'(?m)^(\d+);(\d+);(\d+);(\d+);', txt):
        colour[int(m[1])] = int(m[4]), int(m[3]), int(m[2])
    img[Y0:Y1, X0:X1][land] = colour[new[land]]
    out.mkdir(exist_ok=True)
    write_bmp(out / 'provinces.bmp', info, img)
    wet = nd.binary_dilation(sea, N4)
    for p in provs:
        m = new == p
        t = Counter(defs[q][2] for q in win[m]).most_common(1)[0][0]
        c = str(bool((wet & m).any())).lower()
        txt, k = re.subn(rf'(?m)^({p};\d+;\d+;\d+;land;)\w+;\w+;', rf'\g<1>{c};{t};', txt)
        assert k == 1, p
    (out / 'definition.csv').write_bytes(txt.encode('utf-8'))
    for p in lakes:
        y, x = np.argwhere(win == p).mean(0).astype(int)
        i = nd.distance_transform_edt(~(st > 0), return_indices=True, return_distances=False)
        state_of[p] = int(st[i[0][y, x], i[1][y, x]])
    json.dump({str(s): sorted(p for p in state_of if state_of[p] == s) for s in sorted(set(slots))}, open(out / 'samerica.json', 'w'))

    # ------------------------------------------------------------ report
    size2 = np.bincount(new[land], minlength=len(kind))
    b = np.zeros(win.shape, bool)
    for a1, a2 in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1], np.s_[1:])):
        k = new[a1] != new[a2]
        b[a1] |= k
        b[a2] |= k
    print('province px min/median/max', size2[provs].min(), int(np.median(size2[provs])), size2[provs].max(),
          '| was', size[provs].min(), int(np.median(size[provs])), size[provs].max())
    assert not len(crossings(new)), 'X crossing'
    print( '| rivers on a border', round(float(b[river].mean()), 2),
          '| state = real division', round(float(np.mean([st[y, x] in {r['id'] for r in rows if names[y, x] in r['units']}
                                                         for y, x in np.argwhere(land)[::7]])), 3))
    print('pieces > 1', {p: nd.label(new == p, N4)[1] for p in provs if nd.label(new == p, N4)[1] > 1})
    print('ports without sea', [p for p, (_, port) in pins.items() if port and not (wet & (new == p)).any()])


if __name__ == '__main__':
    main()
