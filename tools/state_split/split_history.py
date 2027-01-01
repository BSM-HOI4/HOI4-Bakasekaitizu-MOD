"""Let the state borders follow the historic borders of history_lines.py (run once, 2027-01-01).

usage: split_history.py MOD NE_ADMIN1(without .shp) table            prints the states that straddle a border and their cells
       split_history.py MOD NE_ADMIN1 apply [--dry PICTURE_DATA.npz]  cuts them as history_table.txt says
Every map pixel gets its real latitude and longitude (registration.npy, moved_fits.json).  Borders of today's countries, of groups of
admin-1 units and hand drawn lines are laid over the states; a state that has a sizeable part on both sides is cut there.  A province
goes where most of it lies, and its rest goes to the provinces of the other side, so the new state border runs along the real line.
A piece with less than two provinces gets a new one.  People, factories, resources are shared out by area and victory points; ports,
bunkers and victory points follow their province.
Afterwards: update_refs_europe.py MOD asia 2085, make_state_weights.py, make_owner_names.py, state_balance/apply_victory_points.py,
map_terrain/make_rivers.py, make_positions.py.
"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import shapefile
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from skimage.segmentation import watershed

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'map_terrain')]
from geo import H, W, expand_shift, kind_masks, lat2row, load_provinces, lon2x, pix, read_bmp, real_to_map, row2lat, write_bmp, x2lon  # noqa: E402
from history_lines import LINES, UNITS  # noqa: E402

MOD, ADMIN, WHAT = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
DRY = '--dry' in sys.argv
SHARE, SMALL, STRONG_SHARE, STRONG_SMALL, THIN = 0.15, 80, 0.08, 55, 3   # when a cell is too small to be a piece of its own
FIRST_STATE, KOREA = 2085, (525, *range(1708, 1719))
N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
SLOTS = [('enclave', 1), ('rural', 2), ('pastoral_town', 3), ('town', 4), ('medium_towm', 5), ('large_town', 6), ('city', 7),
         ('medium_city', 8), ('large_city', 10), ('sp_large_city', 12), ('metropolis', 14), ('sp_metropolis', 16), ('megalopolis', 18)]
WORTH = dict(SLOTS, wasteland=1, pastoral=2, small_island=1, medium_island=3, large_island=3, tiny_island=0, sp_megalopolis=22)
SHARED = ('arms_factory', 'industrial_complex')


# ---------------------------------------------------------------- script files
def tree(t):
    """HOI4 script -> list of (key, value) with value a string, or a list for a block; bare words get key None"""
    tok = re.findall(r'"[^"]*"|[{}=<>]|[^\s{}=<>"]+', re.sub(r'#[^\n]*', '', t))

    def block(i):
        out = []
        while i < len(tok) and tok[i] != '}':
            if tok[i + 1:i + 2] == ['=']:
                v, j = block(i + 3) if tok[i + 2] == '{' else (tok[i + 2], i + 2)
                out.append((tok[i], v))
                i = j + 1
            else:
                out.append((None, tok[i]))
                i += 1
        return out, i
    return block(0)[0]


def dump(b, d):
    return ''.join('\t' * d + (f'{k} = {{\n{dump(v, d + 1)}' + '\t' * d + '}\n' if isinstance(v, list) else f'{k} = {v}\n' if k else f'{v}\n')
                   for k, v in b)


def get(b, k, d=None):
    return next((v for key, v in b if key == k), d)


def shares(total, w):
    """integers that add up to total, in proportion to w"""
    x = total * np.array(w, float) / sum(w)
    n = np.floor(x).astype(int)
    n[np.argsort(-(x - n), kind='stable')[:round(total) - n.sum()]] += 1
    return n.tolist()


# ---------------------------------------------------------------- real position of every pixel
pid, defs, states = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
home = np.zeros(max(defs) + 1, int)
for i, ps in states.items():
    home[ps] = i
sid = np.where(land, home[pid], 0)
area = np.bincount(sid.ravel(), minlength=max(states) + 1)
fits = json.load(open(HERE.parent / 'map_terrain/moved_fits.json'))
shift = expand_shift(np.load(HERE.parent / 'map_terrain/registration.npy'))
rr, cc = np.mgrid[0:H, 0:W].astype(np.float32)
Y, X, moved = rr + .5 + shift[0], cc + .5 + shift[1], np.zeros((H, W), np.uint8)
owner = {}
for f in (MOD / 'history/states').glob('*.txt'):
    s = get(tree(f.read_text(encoding='utf-8-sig')), 'state')
    owner[int(get(s, 'id'))] = get(get(s, 'history'), 'owner')
POLES = [i for i, o in owner.items() if o == 'POL']
for f in fits:                                               # only the moved lands whose borders matter here
    who_ = {'Korea': KOREA, 'Poland (POL)': POLES, 'New Mexico (NMX)': [i for i, o in owner.items() if o == 'NMX']}.get(f['name'])
    if who_:
        r, c = np.nonzero(np.isin(sid, who_))
        q = (np.stack([r, c], 1) - np.array(f['m0'])) @ np.array(f['A']).T + np.array(f['r0'])
        Y[r, c], X[r, c], moved[r, c] = q[:, 0], q[:, 1], f['index']
lat, lon = row2lat(Y), x2lon(X)

# ---------------------------------------------------------------- admin-1 units and the lines as barriers
STEP = 0.03
canvas = Image.new('I', (round(360 / STEP), round(180 / STEP)), 0)
draw = ImageDraw.Draw(canvas)
rd = shapefile.Reader(ADMIN, encoding='utf-8')
rec = [r.as_dict() for r in rd.records()]
for k, s in enumerate(rd.shapes()):
    for a, b in zip(list(s.parts), list(s.parts[1:]) + [len(s.points)]):
        q = np.array(s.points[a:b])
        if len(q) > 3 and np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) < 0:   # outer ring
            draw.polygon([((x + 180) / STEP, (90 - y) / STEP) for x, y in q], fill=k + 1)
grid = np.array(canvas)
unit = grid[np.clip((90 - lat) / STEP, 0, grid.shape[0] - 1).astype(int), np.clip((lon + 180) / STEP, 0, grid.shape[1] - 1).astype(int)]
number = {}
nation = np.array([0] + [number.setdefault(r['admin'], len(number) + 1) for r in rec])[unit]
wall, line, names = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8), ['', '国境']


def border(lab, force, k, inside=True):
    for ax in (0, 1):
        o = np.roll(lab, -1, ax)
        m = (lab != o) & (lab > 0) & (o > 0) & land & np.roll(land, -1, ax) & (wall < force)
        if inside:
            m &= nation == np.roll(nation, -1, ax)
        wall[m], line[m] = force, k


border(nation, 5, 1, False)
for n, (force, d) in UNITS.items():
    g, k = np.zeros(len(rec) + 1, int), 0
    for land_, groups in d.items():
        k += 1
        mine = [i for i, r in enumerate(rec) if r['admin'] == land_]
        if groups == 'geonunit':
            sub = {v: k + j for j, v in enumerate(sorted({rec[i]['geonunit'] for i in mine}))}
            for i in mine:
                g[i + 1] = sub[rec[i]['geonunit']]
            k += len(sub)
            continue
        for i in mine:
            g[i + 1] = k
        for q in groups:
            k += 1
            for i in mine:
                if rec[i]['name'] in q:
                    g[i + 1] = k
    names.append(n)
    border(g[unit], force, len(names) - 1)
for n, (force, l) in LINES.items():
    names.append(n)
    q = np.array([[float(v) for v in p.split(',')] for p in l.split()])
    x, y = lon2x(q[:, 0]), lat2row(q[:, 1])
    pts = np.concatenate([np.linspace((x[a], y[a]), (x[a + 1], y[a + 1]), max(2, int(np.hypot(x[a + 1] - x[a], y[a + 1] - y[a]) * 4))) for a in range(len(q) - 1)])
    at = [(0, *real_to_map(pts[:, 0], pts[:, 1], shift))]
    for f in fits:
        if (moved == f['index']).any():
            m = (pts[:, ::-1] - np.array(f['r0'])) @ np.linalg.inv(np.array(f['A'])).T + np.array(f['m0'])
            at.append((f['index'], m[:, 1], m[:, 0]))
    for own, mx, my in at:
        r, c = np.floor(my).astype(int), np.floor(mx).astype(int)
        d = (np.diff(r) != 0) & (np.diff(c) != 0)             # corners of the diagonal steps
        r, c = np.r_[r, r[:-1][d]], np.r_[c, c[1:][d]]
        m = (r >= 0) & (r < H) & (c >= 0) & (c < W)
        r, c = r[m], c[m]
        m = land[r, c] & (moved[r, c] == own) & (wall[r, c] < force)
        wall[r[m], c[m]], line[r[m], c[m]] = force, len(names) - 1

# ---------------------------------------------------------------- cells: the parts of a state between the lines
box, cells, found = nd.find_objects(sid), np.zeros((H, W), np.int32), {}


def touching(L, bar):
    E = collections.defaultdict(list)
    for ax in (0, 1):
        o = np.roll(L, -1, ax)
        e = (L != o) & (L > 0) & (o > 0)
        for p, q, f in zip(L[e].tolist(), o[e].tolist(), np.maximum(bar, np.roll(bar, -1, ax))[e].tolist()):
            E[min(p, q), max(p, q)].append(f)
    return E


for i in sorted(states):
    if i > len(box) or box[i - 1] is None or area[i] < 2 * STRONG_SMALL:
        continue
    b = box[i - 1]
    m = np.pad(sid[b] == i, 1)
    bar = np.pad(wall[b], 1) * m
    lab, n = nd.label(m & (bar == 0))
    if n < 2 or not bar.any():
        continue
    ix = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    L = np.where(m, lab[tuple(ix)], 0)
    while True:
        ids, size = (v.tolist() for v in np.unique(L[L > 0], return_counts=True))
        if len(ids) < 2:
            break
        E = touching(L, bar)
        top = {k: max([np.median(v) for e, v in E.items() if k in e and len(v) >= 6], default=0) for k in ids}
        bad = [(s, k) for k, s in zip(ids, size) if s < (max(STRONG_SMALL, STRONG_SHARE * area[i]) if top[k] >= 9 else max(SMALL, SHARE * area[i]))
               or nd.distance_transform_edt(L == k).max() < THIN]
        bad += [(0, k) for k in ids if not any(k in e for e in E)]   # an island: no line cuts it off
        if not bad:
            break
        k = min(bad)[1]
        near = [(np.median(v), -len(v), (set(e) - {k}).pop()) for e, v in E.items() if k in e]
        if near:
            t = min(near)[2]
        else:
            d, ix = nd.distance_transform_edt(~((L > 0) & (L != k)), return_indices=True)
            y, x = np.nonzero(L == k)
            j = d[y, x].argmin()
            t = L[ix[0][y[j], x[j]], ix[1][y[j], x[j]]]
        L[L == k] = t
    ids = np.unique(L[L > 0])
    if len(ids) < 2:
        continue
    L = np.where(m, np.searchsorted(ids, L) + 1, 0)
    w, seen = np.pad(line[b], 1), collections.Counter()
    for ax in (0, 1):
        o = np.roll(L, -1, ax)
        seen.update(np.where(bar > 0, w, 0)[(L != o) & (L > 0) & (o > 0)].tolist())
    found[i] = [names[k] for k, v in seen.most_common() if k and v >= 4]
    q = cells[b]
    q[m[1:-1, 1:-1]] = L[1:-1, 1:-1][m[1:-1, 1:-1]]
print(len(found), 'states straddle a border')

# ---------------------------------------------------------------- the table
table, cur = {}, None
for z in (HERE / 'history_table.txt').read_text(encoding='utf-8').splitlines():
    if z[:1] == '@':
        w = z[1:].split(None, 1)
        cur = table[int(w[0])] = dict(rows=[], pins={}, old=None, vp=None, nation={})
        opt = w[1] if len(w) > 1 else ''
        cur['pins'] = {int(a): int(b) for a, b in re.findall(r'pin (\d+)=(\d+)', opt)}
        cur['nation'] = {int(a): b for a, b in re.findall(r'country (\d+)=(.+)$', opt)}
        for k in ('old', 'vp'):
            if re.search(rf'\b{k}=(\d+)', opt):
                cur[k] = int(re.search(rf'\b{k}=(\d+)', opt)[1])
    elif z and z[0] != '#':
        c, ja, en, *more = [x.strip() for x in z.split('|')]
        town = more[0].split('/') if more and more[0] else [ja, en]
        cur['rows'].append(dict(cells=[int(v) for v in c.split('+')], ja=ja, en=en, town=town, drop=more[1:2]))
if WHAT == 'table':
    for i, l in found.items():
        n = cells[box[i - 1]][sid[box[i - 1]] == i]
        print(f'@{i}', '/'.join(l), np.bincount(n)[1:].tolist(), '' if i in table else 'not in history_table.txt')
    sys.exit()
assert max(states) == FIRST_STATE - 1, 'already done'
missing = [i for i in table if i not in found]
assert not missing, missing
print('left alone:', {i: found[i][:2] for i in found if i not in table})

# ---------------------------------------------------------------- provinces
info, files = {}, {}
for f in (MOD / 'history/states').glob('*.txt'):
    s = get(tree(f.read_text(encoding='utf-8-sig')), 'state')
    info[int(get(s, 'id'))], files[int(get(s, 'id'))] = s, f
old, new_of, plan, next_id = pid.copy(), {}, [], max(defs) + 1
rng = np.random.default_rng(1914)


def tidy(P, C):
    """every province of the state in one piece within its cell (crumbs go to a neighbour in the same cell)"""
    for _ in range(4):
        change = False
        for p in np.unique(P[C > 0]):
            lab, n = nd.label((P == p) & (C > 0), N4)
            if n < 2:
                continue
            size = np.bincount(lab.ravel())
            size[0] = 0
            for k in range(1, n + 1):
                if k == size.argmax() or size[k] > 40:
                    continue
                part = lab == k
                ring = nd.binary_dilation(part, N4) & ~part & (C == C[part][0])
                if ring.any():
                    P[part] = collections.Counter(P[ring].tolist()).most_common(1)[0][0]
                    change = True
        if not change:
            return


for i, t in table.items():
    b = box[i - 1]
    y0, y1, x0, x1 = max(b[0].start - 1, 0), min(b[0].stop + 1, H), max(b[1].start - 1, 0), min(b[1].stop + 1, W)
    win = np.s_[y0:y1, x0:x1]
    m = sid[win] == i
    C, P = np.where(m, cells[win], 0), pid[win].copy()
    for k, name in t['nation'].items():
        C[m] = np.where(nation[win][m] == number[name], k, 3 - k)
        for _ in range(3):                                    # drop the specks this leaves
            for v in (1, 2):
                lab, n = nd.label(C == v)
                size = np.bincount(lab.ravel())
                C[(C == v) & (size < 400)[lab]] = 3 - v
    group = {c: r for r in t['rows'] if r['cells'] != [0] for c in r['cells']}
    rest = [c for c in range(1, C.max() + 1) if c not in group]
    assert rest, i
    main = t['old'] or rest[0]
    assert main in rest, (i, main, rest)
    for c, r in group.items():
        C[C == c] = r['cells'][0]
    for c in rest:
        C[C == c] = main
    for c in np.unique(C[C > 0]):                            # a ribbon left between the line and the old border goes across
        lab, n = nd.label((C == c) & ~nd.binary_dilation(nd.binary_opening(C == c, np.ones((4, 4))), N4))
        for k in range(1, n + 1):
            part = lab == k
            ring = nd.binary_dilation(part) & (C > 0) & (C != c)
            if part.sum() >= 12 and ring.sum() >= part.sum() / 4 and (C == c).sum() - part.sum() >= 150:
                C[part] = np.bincount(C[ring]).argmax()
    vps = {int(v[0][1]): float(v[1][1]) for k, v in get(info[i], 'history') if k == 'victory_points'}
    to, lakes = {}, set()
    for p in states[i]:
        v = C[(P == p) & m]
        if not len(v):                                       # a lake goes with the nearest shore
            lakes.add(p)
            y, x = np.nonzero(pid == p)
            d = np.where(C > 0, np.hypot(*(np.indices(C.shape) - np.array([y.mean() - y0, x.mean() - x0])[:, None, None])), 1e9)
            to[p] = int(C.ravel()[d.argmin()])
            continue
        to[p] = t['pins'].get(p) or (t['vp'] if p in vps and t['vp'] else None) or (int(np.bincount(v)[1:].argmax()) + 1 if len(v) else main)
    ids = [main] + [r['cells'][0] for r in t['rows'] if r['cells'] != [0]]
    Q = np.where(m & (np.vectorize(lambda p: to.get(p, 0))(P) == C), P, 0)
    for c in ids:                                            # a pinned province needs ground on its side
        for p in states[i]:
            if to[p] == c and p not in lakes and not (Q == p).any():
                y, x = np.nonzero((P == p) & m)
                d = np.where(C == c, np.hypot(*(np.indices(C.shape) - np.array([y.mean(), x.mean()])[:, None, None])), 1e9)
                k = np.argsort(d.ravel())[:max(40, min(len(y) // 2, int((C == c).sum() / 3)))]
                Q.ravel()[k] = p
    for c in ids:
        mine = [p for p in np.unique(Q[C == c]).tolist() if p]
        if not mine:                                         # the biggest province there gives a new one
            src = collections.Counter(P[C == c].tolist()).most_common(1)[0][0]
            Q[(C == c) & (P == src)] = next_id
            new_of[next_id], to[next_id] = src, c
            mine, next_id = [next_id], next_id + 1
        for p in mine:                                       # a town squeezed to a crumb or a strip gets room around itself
            was, now = (P == p) & m, Q == p
            if len(mine) > 1 and was.any() and (now.sum() < min(45, was.sum()) or
                                                nd.distance_transform_edt(np.pad(now, 1)).max() < 3 <= nd.distance_transform_edt(np.pad(was, 1)).max()):
                y, x = np.nonzero(was)
                d = np.where(C == c, np.hypot(*(np.indices(C.shape) - np.array([y.mean(), x.mean()])[:, None, None])), 1e9)
                n = min(max(45, int(was.sum() / 2)), int((C == c).sum() / len(mine)))
                Q[now] = 0
                Q.ravel()[np.argsort(d.ravel(), kind='stable')[:n]] = p
        # flood the ground of the cell from what its provinces already hold
        s = watershed(np.zeros(C.shape), Q * (C == c), mask=C == c)
        left = (C == c) & (s == 0)                           # an island without a province of this cell
        if left.any():
            ix = nd.distance_transform_edt(s == 0, return_distances=False, return_indices=True)
            s[left] = s[tuple(ix)][left]
        Q[C == c] = s[C == c]
        if len(mine) == 1 and (C == c).sum() >= 56:
            y, x = np.nonzero(C == c)
            z = np.stack([y - y.mean(), x - x.mean()], 1)
            u = z @ np.linalg.svd(z, full_matrices=False)[2][0]
            half = u + 1.1 * nd.gaussian_filter(rng.normal(size=C.shape), 1.5)[y, x] * 3 > np.median(u)
            if mine[0] in vps:                               # the town stays with the old number
                yy, xx = np.nonzero((P == mine[0]) & m)
                near = np.hypot(y - yy.mean(), x - xx.mean()).argmin()
                half = half != half[near]
            Q[y[half], x[half]] = next_id
            new_of[next_id], to[next_id] = new_of.get(mine[0], mine[0]), c
            next_id += 1
    tidy(Q, C)
    Pn = pid[win]
    Pn[m] = Q[m]
    have = set(np.unique(Q[m]).tolist())
    assert have == set(to) - lakes, (i, have ^ set(to), lakes)
    t.update(main=main, to=to, vps=vps)

# four provinces at one point
state_of = home.copy()
state_of = np.r_[state_of, [home[new_of[p]] for p in range(max(defs) + 1, next_id)]].astype(int)
piece = np.zeros(next_id, int)
for i, t in table.items():
    for p, c in t['to'].items():
        piece[p] = i * 10 + c
for _ in range(20):
    a, b, c, e = pid[:-1, :-1], pid[:-1, 1:], pid[1:, :-1], pid[1:, 1:]
    ys, xs = np.nonzero((a != b) & (a != c) & (a != e) & (b != c) & (b != e) & (c != e))
    if not len(ys):
        break
    for y, x in zip(ys, xs):
        quad = [(y, x), (y, x + 1), (y + 1, x), (y + 1, x + 1)]
        pairs = [(0, 1), (2, 3), (0, 2), (1, 3), (1, 0), (3, 2), (2, 0), (3, 1)]
        for same in (piece, state_of):
            k = next(((s, t) for s, t in pairs if land[quad[s]] and land[quad[t]] and piece[pid[quad[s]]] and same[pid[quad[s]]] == same[pid[quad[t]]]), None)
            if k:
                pid[quad[k[0]]] = pid[quad[k[1]]]
                break
assert not len(ys), 'crossings left'
size = np.bincount(pid.ravel(), minlength=next_id)
gone = [p for p in range(1, next_id) if not size[p] and (p > max(defs) or (old == p).any())]
assert not gone, gone
wet = np.unique(pid[nd.binary_dilation(sea, N4) & land])
hit = np.unique(np.r_[pid[pid != old], old[pid != old]])
print('new provinces', len(new_of), 'up to', next_id - 1, '| pixels moved', int((pid != old).sum()), '| smallest province touched', int(size[hit].min()))
if DRY:
    np.savez_compressed(sys.argv[sys.argv.index('--dry') + 1], pid=pid, piece=piece)

# ---------------------------------------------------------------- states
top = FIRST_STATE - 1
near_real = lambda p: (lat[pid == p].mean(), lon[pid == p].mean())
for i, t in table.items():
    h = get(info[i], 'history')
    keep = next((r for r in t['rows'] if r['cells'] == [0]), None)
    got = [dict(ja=None, en=None, town=None, drop=[], **{}) | (keep or {}) | dict(cell=t['main'])]
    got += [r | dict(cell=r['cells'][0]) for r in t['rows'] if r['cells'] != [0]]
    for r in got:
        r['provs'] = sorted(p for p, c in t['to'].items() if c == r['cell'])
    weight = [sum(size[p] + 25 * t['vps'].get(p, 0) for p in r['provs']) for r in got]
    build = get(h, 'buildings', [])
    sites = {int(k): v for k, v in build if k and k.isdigit()}
    plain = {k: v for k, v in build if k and not k.isdigit()}
    for p, v in list(sites.items()):
        if get(v, 'naval_base') and p not in wet:
            c = t['to'][p]
            other = [q for q, k in t['to'].items() if k == c and q in wet] or [q for q in t['to'] if q in wet]
            print('port moved', i, p, '->', other[:1])
            sites[other[0]] = sites.pop(p)
    port = [max([int(float(get(sites.get(p, []), 'naval_base', 0))) for p in r['provs']]) for r in got]
    shore = [any(p in wet for p in r['provs']) for r in got]
    yard = max(range(len(got)), key=lambda k: (port[k], shore[k]))
    split = {k: shares(int(plain.get(k, 0)), weight) for k in SHARED}
    res = {k: shares(round(float(v)), weight) for k, v in get(info[i], 'resources', []) if k}
    people, cat = shares(int(float(get(info[i], 'manpower'))), weight), get(info[i], 'state_category').strip('"')
    slots = shares(WORTH[cat], weight)
    for n, r in enumerate(got):
        r.update(old=i, id=i if n == 0 else (top := top + 1), new=n > 0, owner=get(h, 'owner'), town_at=None)
        mine = [(p, t['vps'][p]) for p in r['provs'] if p in t['vps']]
        if not mine and r['town']:
            y, x = np.nonzero(np.isin(pid, r['provs']))
            r['town_at'] = min(r['provs'], key=lambda p: np.hypot(*(np.argwhere(pid == p).mean(0) - (y.mean(), x.mean()))) - 0.05 * size[p] ** .5)
            mine = [(r['town_at'], 1)]
        if not mine:
            print('no town:', i, r['cell'])
        b = [('infrastructure', plain['infrastructure'])] if 'infrastructure' in plain else []
        b += [(k, str(split[k][n])) for k in SHARED if split[k][n]]
        b += [('dockyard', plain['dockyard'])] if 'dockyard' in plain and n == yard else []
        b += [(k, v) for k, v in plain.items() if n == 0 and k not in (*SHARED, 'infrastructure', 'dockyard')]
        need = sum(int(float(v)) for k, v in b if k in (*SHARED, 'dockyard', 'fuel_silo', 'synthetic_refinery'))
        b += [(str(p), sites[p]) for p in r['provs'] if p in sites]
        c = cat if WORTH[cat] <= 2 and WORTH[cat] >= need else next(c for c, s in SLOTS if s >= max(1, need, slots[n]))
        skip = ('owner', 'victory_points', 'buildings', 'add_core_of')
        rest = [(k, v) for k, v in h if k not in skip and (n == 0 or k in ('controller', 'set_demilitarized_zone', 'add_claim_by', 'add_dynamic_modifier'))]
        cores = [v for k, v in h if k == 'add_core_of' and v not in r['drop']]
        body = [('id', str(r['id'])), ('name', f'"STATE_{r["id"]}"'), ('manpower', str(people[n])),
                ('resources', [(k, str(v[n])) for k, v in res.items() if v[n]])]
        body += [(k, v) for k, v in info[i] if k in ('buildings_max_level_factor', 'impassable')] + [('state_category', c)]
        body += [('history', [('owner', r['owner'])] + [('victory_points', [(None, str(p)), (None, f'{v:g}')]) for p, v in mine]
                  + [('buildings', b)] + rest + [('add_core_of', x) for x in dict.fromkeys(cores)]),
                 ('provinces', [(None, ' '.join(map(str, r['provs'])))]), ('local_supplies', '0.0')]
        r['text'], r['people'] = 'state = {\n' + dump(body, 1) + '}\n', people[n]
        plan.append(r)
print(len(table), 'states ->', len(plan), 'ids up to', top)
single = [(r['id'], r['ja'], int(size[r['provs']].sum())) for r in plan if len(r['provs']) < 2]
print('single province', single)

# railways: every step must join neighbours
adj = collections.defaultdict(set)
for a, b in ((pid[:, :-1], pid[:, 1:]), (pid[:-1], pid[1:])):
    m = (a != b) & (np.isin(a, hit) | np.isin(b, hit))
    for p, q in np.unique(np.stack([a[m], b[m]], 1), axis=0).tolist():
        adj[p].add(q)
        adj[q].add(p)
dry_ground = set(np.unique(pid[land]).tolist())
raw = (MOD / 'map/railways.txt').read_bytes().decode('utf-8-sig').split('\n')
for n, l in enumerate(raw):
    v = [int(x) for x in l.split('#')[0].split()]
    way = v[2:3]
    for a, b in zip(v[2:], v[3:]):
        if (a in hit or b in hit) and b not in adj[a]:
            prev, todo = {a: None}, collections.deque([a])
            while todo and b not in prev:
                z = todo.popleft()
                for q in sorted(adj[z], key=lambda q: (state_of[q] != state_of[a], q)):
                    if q not in prev and q in dry_ground:
                        prev[q] = z
                        todo.append(q)
            assert b in prev, (a, b)
            steps = [b]
            while prev[steps[-1]] != a:
                steps.append(prev[steps[-1]])
            print('railway', a, b, 'by', steps[:0:-1])
            way += steps[:0:-1]
        way.append(b)
    if len(way) != len(v[2:]):
        raw[n] = ' '.join(map(str, [v[0], len(way), *way])) + (' ' if l.rstrip('\r').endswith(' ') else '')
if DRY:
    sys.exit()

# ---------------------------------------------------------------- write
picture = read_bmp(MOD / 'map/provinces.bmp')
img = pix(picture).copy()
rows = (MOD / 'map/definition.csv').read_bytes().decode('utf-8').split('\n')
at = {int(l.split(';')[0]): n for n, l in enumerate(rows) if l.split(';')[0].isdigit()}
used = {tuple(l.split(';')[1:4]) for l in rows}
colour = np.zeros((next_id, 3), np.uint8)
for p, n in at.items():
    colour[p] = [int(v) for v in rows[n].split(';')[3:0:-1]]
for p in hit.tolist():
    if p in at:
        f = rows[at[p]].split(';')
        f[5] = 'true' if p in wet else 'false'
        rows[at[p]] = ';'.join(f)
while rows and not rows[-1].strip():
    rows.pop()
for p, q in new_of.items():
    while True:
        c = tuple(str(v) for v in rng.integers(20, 245, 3))
        if c not in used:
            used.add(c)
            break
    f = rows[at[q]].split(';')
    rows.append(';'.join([str(p), *c, f[4], 'true' if p in wet else 'false', *f[6:]]))
    colour[p] = [int(v) for v in c[::-1]]
k = pid != old
img[k] = colour[pid[k]]
write_bmp(MOD / 'map/provinces.bmp', picture, img)
(MOD / 'map/definition.csv').write_bytes(('\n'.join(rows) + '\n').encode('utf-8'))
(MOD / 'map/railways.txt').write_text('\n'.join(raw))
for f in (MOD / 'map/strategicregions').glob('*.txt'):
    t = f.read_bytes().decode('utf-8')
    m = re.search(r'provinces\s*=\s*\{([^}]*)\}', t)
    ids = set(m[1].split())
    more = [p for p, q in new_of.items() if str(q) in ids]
    if more:
        end = m.start(1) + len(m[1].rstrip())
        f.write_bytes((t[:end] + ' ' + ' '.join(map(str, more)) + t[end:]).encode('utf-8'))
for r in plan:
    f = files[r['id']] if not r['new'] else MOD / 'history/states' / f"{r['id']}-{re.sub(r'[^A-Za-z0-9 .()-]', '', r['en'])}.txt"
    f.write_text(r['text'], encoding='utf-8')
js = json.load(open(HERE / 'states.json'))
known = {s['id']: s for s in js}
for r in plan:                                               # the name of an old state stays unless cell 0 gave a new one
    if not r['ja'] and r['id'] in known:
        r['ja'], r['en'] = known[r['id']]['ja'], known[r['id']]['en']
named = {r['id']: r for r in plan if r['new'] or r['town'] and r['ja']}
for lang, k in (('japanese', 'ja'), ('english', 'en')):
    for f in (MOD / f'localisation/{lang}/replace/bakasekai').glob('BSM_*state_l_*.yml'):
        t = f.read_text(encoding='utf-8-sig')
        u = re.sub(r'(?m)^\s*STATE_(\d+):.*\n', lambda q: '' if int(q[1]) in named else q[0], t)
        if 'BSM_split_state_l' in f.name:
            u += ''.join(f'STATE_{i}: "{r[k]}"\n' for i, r in sorted(named.items()))
        if u != t:
            f.write_text(u, encoding='utf-8-sig')
tags = {s['id']: s.get('tag') for s in js}
js = [s for s in js if s['id'] not in {r['id'] for r in plan}]
js += [dict(id=r['id'], ja=r['ja'], en=r['en'], tag=tags.get(r['id'] if not r['new'] else r['old']) if not r['drop'] else None, owner=r['owner'],
            new=r['new'] or bool(known.get(r['id'], {}).get('new')), provs=[int(p) for p in r['provs']],
            old=r['old'] if r['new'] else known.get(r['id'], {}).get('old', r['id'])) for r in plan]
json.dump(js, open(HERE / 'states.json', 'w'), ensure_ascii=False, indent=0)
json.dump({str(p): int(q) for p, q in new_of.items()}, open(HERE / 'history_provinces.json', 'w'))
f = HERE.parent / 'state_balance/victory_point_names.txt'
f.write_text(f.read_text(encoding='utf-8') + '# historic borders\n' + ''.join(f'{r["town_at"]}|{r["town"][0]}|{r["town"][1]}\n' for r in plan if r['town_at']), encoding='utf-8')
