"""Rebuild unitstacks.txt and buildings.txt from the province map and heightmap.

usage: make_positions.py MOD_DIR NEW_MAP_DIR OUT_DIR
NEW_MAP_DIR holds the new heightmap.bmp and rivers.bmp; MOD_DIR gives provinces, states and the current
buildings.txt, whose port -> sea province choices are kept.

Placement rules measured on vanilla 1.20.2 and BSM (nudge output):
unitstacks  0 centre | 1-8 half way to each neighbour's border, from south to north, facing it | 9, 10, 38 left and
            right of the centre at 9 x scale | 21 idle | 22-29 = 1-8 | sea only: 11-18 at 1.6 x the distance, 30-37 same
buildings   ports on the shore facing their sea province, floating harbours in the sea facing the shore
Distances follow the size of the province or state, so enlarged and tiny landmasses both fit.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, kind_masks, load_provinces, pix, read_bmp  # noqa: E402

MOD, NEW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
pid, defs, states = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
hm = pix(read_bmp(NEW / 'heightmap.bmp')).astype(float)
river = pix(read_bmp(NEW / 'rivers.bmp')) < 12
slope = np.hypot(*np.gradient(nd.uniform_filter(hm, 3)))
N = max(defs) + 1
P = 24                                                       # wrapped margin, so no crop crosses the seam


def wrap(a):
    return np.concatenate([a, a[:, :W // 2]], 1)


big = wrap(pid)                                              # x runs to 1.5 W: seam provinces are whole there
boxes = nd.find_objects(pid, N)
seam = {i + 1 for i, b in enumerate(boxes) if b and b[1].stop - b[1].start > W // 2}
if seam:
    m = np.where(np.isin(big, list(seam)), big, 0)
    m[:, :W // 2] = 0
    for i, b in enumerate(nd.find_objects(m, N)):
        if b:
            boxes[i] = b


def height(x, z):
    """bilinear height at map position (x, z up), never below the water line"""
    c, r = (x % W) - 0.5, H - z - 0.5
    c0, r0 = int(np.floor(c)), int(np.floor(r))
    fc, fr = c - c0, r - r0
    a, b = min(max(r0, 0), H - 1), min(max(r0 + 1, 0), H - 1)
    v = (hm[a, c0 % W] * (1 - fc) + hm[a, (c0 + 1) % W] * fc) * (1 - fr) \
        + (hm[b, c0 % W] * (1 - fc) + hm[b, (c0 + 1) % W] * fc) * fr
    return max(v / 10, 9.5)


def at(x, z):
    r = H - 1 - int(np.floor(z))
    return int(pid[r, int(np.floor(x)) % W]) if 0 <= r < H else 0


def facing(dx, dz):
    a = float(np.arctan2(dx, -dz))
    return a + 2 * np.pi if a < -np.pi / 2 else a


# ---------------------------------------------------------------- borders: mean point and southern end per pair
bp, bq, bx, bz = [], [], [], []
for a, b, ox, oy in ((big[:, :-1], big[:, 1:], 1.0, 0.5), (big[:-1], big[1:], 0.5, 1.0)):
    r, c = np.nonzero(a != b)
    u, v = a[r, c], b[r, c]
    bp += [u, v]
    bq += [v, u]
    bx += [c + ox] * 2
    bz += [H - (r + oy)] * 2
bp, bq, bx, bz = map(np.concatenate, (bp, bq, bx, bz))
lo = np.array([b[1].start if b else 0 for b in boxes] + [0])[bp - 1]
hi = np.array([b[1].stop if b else 0 for b in boxes] + [0])[bp - 1]
k = (bx >= lo) & (bx <= hi)                                  # the copy that belongs to the box of p
bp, bq, bx, bz = bp[k], bq[k], bx[k], bz[k]
key, inv, cnt = np.unique(bp.astype(np.int64) * N + bq, return_inverse=True, return_counts=True)
mx, mz = np.bincount(inv, bx) / cnt, np.bincount(inv, bz) / cnt
south = np.full(len(key), 1e9)
np.minimum.at(south, inv, bz)
near = defaultdict(list)
for i, q in enumerate(key):
    near[int(q // N)].append((int(q % N), mx[i], mz[i], int(cnt[i]), south[i]))

# ---------------------------------------------------------------- unitstacks
lines, stat = [], Counter()
centre = {}
for p in sorted(defs):
    if defs[p][0] == 'lake' or boxes[p - 1] is None:
        continue
    b = boxes[p - 1]
    m = np.pad(big[b] == p, 1)
    d = nd.distance_transform_edt(m)
    r, c = np.nonzero(m)
    size = np.sqrt(len(r))
    s = d[r, c] / d.max() - 0.6 * np.hypot(r - r.mean(), c - c.mean()) / size
    j = int(np.argmax(s))
    x, z = b[1].start + c[j] - 1 + 0.5, H - (b[0].start + r[j] - 1) - 0.5
    centre[p] = (x, z)
    scale = min(3.0, max(0.04, 0.02 * round(0.25 * size / 9 / 0.02)))
    while scale > 0.05 and not (at(x - 9 * scale, z) == p == at(x + 9 * scale, z)):
        scale -= 0.02
    rows = {0: (x, z, 0.0)}
    nb = sorted(sorted(near[p], key=lambda q: -q[3])[:8], key=lambda q: (q[4], q[0]))
    for i, (_, qx, qz, _, _) in enumerate(nb):
        dx, dz = qx - x, qz - z
        rot = facing(dx, dz)

        def reach(f):
            while f > 0.05 and at(x + f * dx, z + f * dz) != p:
                f -= 0.05
            f = max(f, 0.0)
            return x + f * dx, z + f * dz, rot
        rows[1 + i] = rows[22 + i] = reach(0.5)
        if defs[p][0] == 'sea':
            rows[11 + i] = rows[30 + i] = reach(0.8)
    w = 9 * scale
    rows[9] = (x - w, z, np.pi / 2)
    rows[10] = rows[38] = (x + w, z, -np.pi / 2)
    if defs[p][0] == 'sea':
        rows[21] = rows[0]
    else:
        off = next((o for o in (-3, 3, -2, 2, -1, 1) if at(x + o, z) == p), 0)
        rows[21] = (x + off, z, 0.0)
    for t in sorted(rows):
        a, c_, rot = rows[t]
        stat['in' if at(a, c_) == p else 'out'] += 1
        h = 9.5 if defs[p][0] == 'sea' else height(a, c_)
        lines.append(f'{p};{t};{a % W:.2f};{h:.2f};{c_:.2f};{rot:.2f};{scale:.2f}')
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'unitstacks.txt').write_text('\n'.join(lines) + '\n')
print('unitstacks', len(lines), dict(stat))

# ---------------------------------------------------------------- buildings
coast_near = defaultdict(list)                               # land province -> [(sea province, border length)]
for p, q in near.items():
    if defs.get(p, ('',))[0] == 'land':
        coast_near[p] = sorted(((n, c) for n, _, _, c, _ in q if defs.get(n, ('',))[0] == 'sea'), key=lambda t: -t[1])
port_sea, harbour_sea = {}, {}
for line in (MOD / 'map/buildings.txt').read_text().splitlines():
    f = line.split(';')
    if len(f) != 7:
        continue
    q = at(float(f[2]), float(f[4]))
    if f[1] == 'naval_base_spawn' or (f[1] == 'naval_base' and q not in port_sea):
        port_sea[q] = int(f[6])
    elif f[1] == 'floating_harbor':
        harbour_sea[int(f[6])] = q
vps = defaultdict(list)
for f in (MOD / 'history/states').glob('*.txt'):
    t = re.sub(r'#[^\n]*', '', f.read_text(encoding='utf-8-sig', errors='replace'))
    i = re.search(r'\bid\s*=\s*(\d+)', t)
    if i:
        vps[int(i.group(1))] = [(float(b), int(a)) for a, b in re.findall(
            r'victory_points\s*=\s*\{\s*(\d+)\s+([\d.]+)', t)]
inner = nd.distance_transform_edt(np.pad(land & ~nd.binary_dilation(river), ((0, 0), (P, P)), mode='wrap'))[:, P:-P]
dsea = nd.distance_transform_edt(np.pad(sea, ((0, 0), (P, P)), mode='wrap'))[:, P:-P]
edge = np.zeros((H, W), bool)
for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
    edge |= np.roll(pid, s, ax) != pid
cross = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
out, bstat = [], Counter()
STATE = [('arms_factory', 6), ('industrial_complex', 6), ('air_base', 1), ('anti_air_building', 3),
         ('synthetic_refinery', 1), ('fuel_silo', 1), ('radar_station', 1), ('stronghold_network', 1)]


def pixels(p):
    """pixel rows and unwrapped columns of a province"""
    b = boxes[p - 1]
    r, c = np.nonzero(big[b] == p)
    return r + b[0].start, c + b[1].start


def toward(r, c, want):
    """direction (dx, dz) from pixel to the nearby pixels where want(crop) holds"""
    for rad in (3, 7):
        rr = np.clip(np.arange(r - rad, r + rad + 1), 0, H - 1)
        cc = np.arange(c - rad, c + rad + 1) % W
        a, b = np.nonzero(want(np.ix_(rr, cc)))
        if len(a):
            d = np.hypot(a - rad, b - rad)
            k_ = d <= d.min() + 2.0
            dx, dz = (b - rad)[k_].mean(), -(a - rad)[k_].mean()
            if abs(dx) + abs(dz) > 0.2:
                return dx, dz
    return 0.0, -1.0


for sid in sorted(states):
    provs = [p for p in states[sid] if p in defs and defs[p][0] == 'land']
    if not provs:
        continue
    rng = np.random.default_rng(sid)
    rec = defaultdict(list)
    px = {p: pixels(p) for p in provs}
    # columns of all provinces on one side of the seam
    ref = np.median(px[provs[0]][1])
    for p in provs:
        r, c = px[p]
        px[p] = (r, c + W * int(np.round((ref - np.median(c)) / W)))
    area = sum(len(v[0]) for v in px.values())
    gap = float(np.clip(0.22 * np.sqrt(area), 1.5, 9))
    used = []

    def add(kind, r, c, rot=None, ref_=0):
        x, z = c + 0.5, H - r - 0.5
        rot = rng.uniform(0, 2 * np.pi) if rot is None else rot
        rec[kind].append(f'{sid};{kind};{x % W:.2f};{height(x, z):.2f};{z:.2f};{rot:.2f};{ref_}')

    def spread(r, c, score, g):
        """best scored pixel that keeps the distance g to what is already placed"""
        k_ = rng.permutation(len(r))[:160]
        s = score[k_]
        if used:
            u = np.array(used)
            d = np.hypot(r[k_, None] - u[None, :, 0], c[k_, None] - u[None, :, 1]).min(1)
            s = s + 3 * np.minimum(d / g, 1)
        j_ = k_[int(np.argmax(s))]
        used.append((r[j_], c[j_]))
        return int(r[j_]), int(c[j_])

    # ports first: they have the least choice
    ports = []
    for p in provs:
        seas = coast_near.get(p)
        if not seas:
            continue
        r, c = px[p]
        ids = [n for n, _ in seas]
        want = port_sea.get(p)
        if want in ids:
            bstat['port keeps its sea'] += 1
        else:
            bstat['port gets the longest shore'] += 1
            want = ids[0]
        by_sea = np.zeros(len(r), bool)
        any_sea = np.zeros(len(r), bool)
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = pid[np.clip(r + dr, 0, H - 1), (c + dc) % W]
            by_sea |= n == want
            any_sea |= sea[np.clip(r + dr, 0, H - 1), (c + dc) % W]
        flat = -0.15 * slope[r, c % W] - 1.0 * river[r, c % W]
        k_ = np.nonzero(by_sea)[0]
        mid = np.hypot(r[k_] - np.median(r[k_]), c[k_] - np.median(c[k_]))
        g = float(np.clip(0.3 * np.sqrt(len(r)), 1.0, 5))
        a, b = spread(r[k_], c[k_], flat[k_] - 0.1 * mid, g)
        rot = facing(*toward(a, b, lambda i: pid[i] == want))
        add('naval_base', a, b, rot, want)
        add('naval_base_spawn', a, b, rot, want)
        ports.append((p, r[any_sea], c[any_sea]))
        k_ = np.nonzero(any_sea)[0]
        for kind in ('coastal_bunker', 'naval_supply_hub', 'naval_headquarters'):
            a2, b2 = spread(r[k_], c[k_], flat[k_], g)
            add(kind, a2, b2, facing(*toward(a2, b2, lambda i: sea[i])))
        # floating harbour: off the shore, in a sea province that touches p
        hs = harbour_sea.get(p)
        hs = hs if hs in ids else want
        sb = np.nonzero(pid[max(0, r.min() - 14):r.max() + 15][:, np.arange(c.min() - 14, c.max() + 15) % W] == hs)
        sr, sc = sb[0] + max(0, r.min() - 14), sb[1] + c.min() - 14
        cr, cc = r[any_sea], c[any_sea]
        if len(cr) > 60:
            q = rng.choice(len(cr), 60, replace=False)
            cr, cc = cr[q], cc[q]
        if len(sr) > 4000:
            q = rng.choice(len(sr), 4000, replace=False)
            sr, sc = sr[q], sc[q]
        dist = np.hypot(sr[:, None] - cr, sc[:, None] - cc).min(1)
        lim = float(np.clip(0.35 * np.sqrt(len(r)), 1.5, 6))
        s = -np.abs(dist - lim) - 0.05 * np.hypot(sr - a, sc - b) + np.minimum(dsea[sr, sc % W], 3) * 0.3
        j = int(np.argmax(s))
        t = int(np.argmin(np.hypot(cr - sr[j], cc - sc[j])))
        add('floating_harbor', int(sr[j]), int(sc[j]), facing(cc[t] - sc[j], -(cr[t] - sr[j])), p)
    if ports:
        r = np.concatenate([q[1] for q in ports])
        c = np.concatenate([q[2] for q in ports])
        a, b = spread(r, c, -0.15 * slope[r, c % W], gap)
        add('dockyard', a, b, facing(*toward(a, b, lambda i: sea[i])))

    def quality(r, c):
        c = c % W
        return np.minimum(inner[r, c], 3) * 0.8 - 0.6 * edge[r, c] - 0.25 * np.minimum(slope[r, c], 8)
    for p in provs:
        r, c = px[p]
        g = float(np.clip(0.3 * np.sqrt(len(r)), 1.0, 6))
        q = quality(r, c)
        for kind in ('supply_node', 'bunker', 'special_project_facility_spawn'):
            add(kind, *spread(r, c, q, g))
    r = np.concatenate([px[p][0] for p in provs])
    c = np.concatenate([px[p][1] for p in provs])
    q = quality(r, c)
    vp = [(v, p) for v, p in vps[sid] if p in px]
    if vp:                                                   # industry gathers around the main city
        p = max(vp)[1]
        q = q - 1.5 * np.minimum(np.hypot(r - np.median(px[p][0]), c - np.median(px[p][1])) / np.sqrt(area), 1.5)
    for kind, n in STATE:
        for _ in range(n):
            add(kind, *spread(r, c, q, gap))
    for legacy, kind in (('rocket_site', 'rocket_site_spawn'), ('nuclear_reactor', 'nuclear_reactor_spawn')):
        a, b = spread(r, c, q, gap)
        rot = rng.uniform(0, 2 * np.pi)
        add(legacy, a, b, rot)
        add(kind, a, b, rot)
    for kind in ('arms_factory', 'industrial_complex', 'air_base', 'supply_node', 'naval_base', 'bunker',
                 'coastal_bunker', 'dockyard', 'anti_air_building', 'synthetic_refinery', 'fuel_silo',
                 'radar_station', 'rocket_site', 'nuclear_reactor', 'floating_harbor', 'stronghold_network',
                 'naval_supply_hub', 'naval_headquarters', 'nuclear_reactor_spawn',
                 'special_project_facility_spawn', 'rocket_site_spawn', 'naval_base_spawn'):
        out += rec[kind]
(OUT / 'buildings.txt').write_text('\n'.join(out))           # no final newline: the game counts it as a bad line
print('buildings', len(out), dict(bstat))
