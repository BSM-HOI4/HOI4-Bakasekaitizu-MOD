"""Rescale the BSM map vertically (rows only; columns unchanged).

usage: python convert.py SRC_MOD_DIR OUT_MOD_DIR CALIB_COEF.npy [ANT_ROWS] [CAP_LAT]
Reads SRC_MOD_DIR/map/*, writes OUT_MOD_DIR/map/* (never writes into SRC).
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

SRC, OUT, COEF = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
ANT = int(sys.argv[4]) if len(sys.argv) > 4 else 120
CAP = float(sys.argv[5]) if len(sys.argv) > 5 else 70.0
W, H, SEAM = 5120, 2560, 2192
WATER = 95                                    # heightmap value of WATER_HEIGHT 9.5
(OUT / 'map' / 'terrain').mkdir(parents=True, exist_ok=True)
log = {}

# ---------------------------------------------------------------- mapping
c = np.load(COEF)                             # lat = poly(t), t = top-down edge coordinate
tt = np.linspace(0, H, 200001)
lat_t = np.polyval(c, tt)
assert np.all(np.diff(lat_t[tt < SEAM]) < 0), 'calibration not monotone'
EQ = float(np.interp(0, -lat_t, tt))
TOP = float(np.polyval(c, 0))
SOUTH = SEAM - EQ
NORTH = H - ANT - SOUTH
k = W / 360
L = np.linspace(0, TOP, 40001)


def dens(p):
    return k / np.cos(np.radians(np.minimum(L, CAP))) ** p


lo, hi = 0.0, 1.5
for _ in range(60):
    m = (lo + hi) / 2
    if np.trapezoid(dens(m), L) > NORTH:
        hi = m
    else:
        lo = m
P = lo
d = dens(P)
cum = np.concatenate([[0], np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(L))])
cum *= NORTH / cum[-1]


def F(nt):
    """new top-down coordinate -> old top-down coordinate (continuous, monotone)."""
    nt = np.asarray(nt, float)
    out = np.empty_like(nt)
    n = nt < NORTH
    lat = np.interp(NORTH - nt[n], cum, L)
    out[n] = np.interp(-lat, -lat_t, tt)
    s = (nt >= NORTH) & (nt < NORTH + SOUTH)
    out[s] = EQ + (nt[s] - NORTH)
    a = nt >= NORTH + SOUTH
    out[a] = SEAM + (nt[a] - NORTH - SOUTH) * (H - SEAM) / ANT
    return np.clip(out, 0, H)


grid = np.linspace(0, H, 400001)
Fg = F(grid)


def G(ot):
    """old top-down coordinate -> new top-down coordinate."""
    return np.interp(ot, Fg, grid)


log.update(p=P, north_rows=NORTH, eq_old=EQ, top_lat=TOP, antarctic_rows=ANT, cap=CAP)


def src_rows(h):
    """nearest old row index for every new row, for an image of height h."""
    s = h / H
    return np.clip(np.floor(F((np.arange(h) + 0.5) / s) * s), 0, h - 1).astype(int)


def resample_smooth(a, h):
    """rows of a (top-down, float) to new rows: linear where stretched, box-average where compressed."""
    s = h / H
    e0 = F(np.arange(h) / s) * s                 # old edges for new row [i, i+1)
    e1 = F((np.arange(h) + 1) / s) * s
    a = a.astype(np.float64)
    csum = np.concatenate([np.zeros((1,) + a.shape[1:]), np.cumsum(a, axis=0)])

    def integ(t):                                # integral of rows over [0, t)
        i = np.clip(np.floor(t).astype(int), 0, h - 1)
        f = (t - i)[(...,) + (None,) * (a.ndim - 1)]
        return csum[i] + f * a[i]
    out = np.empty((h,) + a.shape[1:])
    comp = (e1 - e0) > 1.0
    if comp.any():
        out[comp] = (integ(e1[comp]) - integ(e0[comp])) / (e1[comp] - e0[comp])[(...,) + (None,) * (a.ndim - 1)]
    st = ~comp
    if st.any():
        cen = (e0[st] + e1[st]) / 2 - 0.5
        i0 = np.clip(np.floor(cen).astype(int), 0, h - 1)
        i1 = np.clip(i0 + 1, 0, h - 1)
        f = np.clip(cen - i0, 0, 1)[(...,) + (None,) * (a.ndim - 1)]
        out[st] = a[i0] * (1 - f) + a[i1] * f
    return out


# ---------------------------------------------------------------- bmp io
def read_bmp(p):
    b = p.read_bytes()
    off = struct.unpack('<I', b[10:14])[0]
    w, h = struct.unpack('<ii', b[18:26])
    bpp = struct.unpack('<H', b[28:30])[0]
    assert h > 0, f'{p} is top-down'
    rb = w * bpp // 8
    stride = (rb + 3) & ~3
    rows = np.frombuffer(b, np.uint8, stride * h, off).reshape(h, stride)[::-1]  # top-down
    return dict(b=b, off=off, w=w, h=h, bpp=bpp, stride=stride, rows=rows.copy())


def write_bmp(p, info, rows):
    assert rows.shape == (info['h'], info['stride'])
    b = info['b']
    end = info['off'] + info['stride'] * info['h']
    p.write_bytes(b[:info['off']] + np.ascontiguousarray(rows[::-1]).tobytes() + b[end:])


def pix(info):
    return info['rows'][:, :info['w'] * info['bpp'] // 8].reshape(info['h'], info['w'], -1)


# ---------------------------------------------------------------- definition
defs = {}
for line in (SRC / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines():
    p = line.split(';')
    if len(p) >= 5 and p[0].isdigit():
        defs[int(p[0])] = p
col = {i: (int(p[1]) << 16) | (int(p[2]) << 8) | int(p[3]) for i, p in defs.items()}
col2id = {v: i for i, v in col.items()}
typ = {i: p[4] for i, p in defs.items()}
seak = np.array([col[i] for i in defs if typ[i] == 'sea'], np.uint32)
lakek = np.array([col[i] for i in defs if typ[i] == 'lake'], np.uint32)


def to_int(px3):
    return (px3[..., 2].astype(np.uint32) << 16) | (px3[..., 1].astype(np.uint32) << 8) | px3[..., 0]


# ---------------------------------------------------------------- provinces
pinfo = read_bmp(SRC / 'map/provinces.bmp')
old = to_int(pix(pinfo))
sr = src_rows(H)
new = old[sr].copy()


def xcross(img):
    e = np.concatenate([img, img[:, :1]], axis=1)
    a, b, c_, d_ = e[:-1, :-1], e[:-1, 1:], e[1:, :-1], e[1:, 1:]
    return np.argwhere((a != b) & (a != c_) & (a != d_) & (b != c_) & (b != d_) & (c_ != d_))


oldset = set(np.unique(old).tolist())
fix_log = []

def land_sea_pairs(img):
    pos = np.clip(np.searchsorted(lut_k0, img), 0, len(lut_k0) - 1)
    ids = np.where(lut_k0[pos] == img, lut_v0[pos], -1)
    out = set()
    for a_, b_ in ((ids, np.roll(ids, -1, 1)), (ids[:-1], ids[1:])):
        m = a_ != b_
        pr = np.unique(np.stack([a_[m], b_[m]], 1), axis=0)
        for u, w_ in pr.tolist():
            if typ.get(u) == 'land' and typ.get(w_) == 'sea':
                out.add((u, w_))
            elif typ.get(w_) == 'land' and typ.get(u) == 'sea':
                out.add((w_, u))
    return out


lut_k0 = np.array(sorted(col2id), np.uint32)
lut_v0 = np.array([col2id[x] for x in lut_k0.tolist()], np.int64)
old_coast = {u for u, _ in land_sea_pairs(old)}
oc = dict(zip(*[v_.tolist() for v_ in np.unique(old, return_counts=True)]))
for outer in range(10):
    for it in range(30):
        present = set(np.unique(new).tolist())
        missing = sorted(oldset - present)
        for cval in missing:                                  # repaint lost provinces at mapped rows
            ys, xs = np.nonzero(old == cval)
            ny = np.clip(np.round(G(ys + 0.5) - 0.5).astype(int), 0, H - 1)
            new[ny, xs] = cval
            fix_log.append(f'iter {it}: repainted province {col2id.get(cval)} ({len(ys)} old px)')
        # isolated 1-pixel fragments of provinces that have other pixels
        up = np.roll(new, 1, 0); dn = np.roll(new, -1, 0); lf = np.roll(new, 1, 1); rt = np.roll(new, -1, 1)
        iso = (new != up) & (new != dn) & (new != lf) & (new != rt)
        iso[0] = iso[-1] = False
        cnt = dict(zip(*[v_.tolist() for v_ in np.unique(new, return_counts=True)]))
        nfrag = 0
        for y, x in np.argwhere(iso):
            if cnt.get(int(new[y, x]), 0) > 1:
                neigh = [int(up[y, x]), int(dn[y, x]), int(lf[y, x]), int(rt[y, x])]
                cnt[int(new[y, x])] -= 1
                new[y, x] = max(set(neigh), key=neigh.count)
                nfrag += 1
        if nfrag:
            fix_log.append(f'iter {it}: filled {nfrag} one-pixel fragments')
        xs_ = xcross(new)
        for y, x in xs_:                                      # break crossing with the safest single-pixel change
            cells = [(y, x), (y, (x + 1) % W), (y + 1, x), (y + 1, (x + 1) % W)]
            done = False
            for cy, cx in cells:
                own = int(new[cy, cx])
                if (new == own).sum() <= 1:                   # never erase a province
                    continue
                for oy, ox in cells:
                    if (oy, ox) == (cy, cx) or (oy != cy and ox != cx):
                        continue                              # copy from a 4-neighbour inside the 2x2
                    cand = int(new[oy, ox])
                    cp = col2id.get(cand)
                    if typ.get(cp) == 'land' and cp not in old_coast:
                        nb = [int(new[(cy + dy) % H, (cx + dx) % W]) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                        if any(typ.get(col2id.get(q)) == 'sea' for q in nb):
                            continue                          # would make a new coast
                    win = new[max(0, cy - 1):cy + 2, :].copy()
                    win[cy - max(0, cy - 1), cx] = cand
                    if xcross(win).size:
                        continue
                    new[cy, cx] = cand
                    done = True
                    break
                if done:
                    break
            if not done:
                fix_log.append(f'iter {it}: could not break crossing at {y},{x}')
        if not missing and len(xs_) == 0 and nfrag == 0:
            break
        fix_log.append(f'iter {it}: {len(missing)} missing, {len(xs_)} x-crossings')
    for it in range(10):
        added = [(u, w_) for u, w_ in land_sea_pairs(new) if u not in old_coast]
        if not added:
            break
        coast_cols = {col[q] for q in old_coast}
        for u, w_ in added:                     # give u's contact pixels to an already-coastal land neighbour
            cu, cw = col[u], col[w_]
            touch = np.zeros(new.shape, bool)
            for sh in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                touch |= np.roll(new, sh, (0, 1)) == cw
            given = 0
            for y, x in np.argwhere((new == cu) & touch):
                nb4 = [int(new[(y + dy) % H, (x + dx) % W]) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                nb8 = [int(new[(y + dy) % H, (x + dx) % W]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
                cand = [q for q in nb4 if q in coast_cols and q != cu] or \
                    [q for q in nb8 if q in coast_cols and q != cu]
                if cand:
                    new[y, x] = max(set(cand), key=cand.count)
                    given += 1
            fix_log.append(f'coast {it}: province {u} newly touched sea {w_}; {given} px given to coastal neighbours')
    # provinces that shrank to one pixel: grow them by one vertical neighbour
    for it in range(5):
        cnt = dict(zip(*[v_.tolist() for v_ in np.unique(new, return_counts=True)]))
        ones = [cv for cv, n_ in cnt.items() if n_ == 1 and oc.get(cv, 0) > 1]
        if not ones:
            break
        for cv in ones:
            (y, x), = np.argwhere(new == cv)
            best = None
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, (x + dx) % W
                if not 0 <= yy < H:
                    continue
                victim = int(new[yy, xx])
                if cnt.get(victim, 0) < 20:
                    continue
                trial = new[max(0, min(y, yy) - 1):max(y, yy) + 2, :].copy()
                trial[yy - max(0, min(y, yy) - 1), xx] = cv
                if xcross(trial).size:
                    continue
                if best is None or cnt[victim] > best[0]:
                    best = (cnt[victim], yy, xx)
            if best:
                new[best[1], best[2]] = cv
                fix_log.append(f'grow: province {col2id.get(cv)} 1 px -> 2 px')
            else:
                fix_log.append(f'grow: province {col2id.get(cv)} could not grow')
    cnt = dict(zip(*[v_.tolist() for v_ in np.unique(new, return_counts=True)]))
    up = np.roll(new, 1, 0); dn = np.roll(new, -1, 0); lf = np.roll(new, 1, 1); rt = np.roll(new, -1, 1)
    iso = (new != up) & (new != dn) & (new != lf) & (new != rt)
    iso[0] = iso[-1] = False
    frag = sum(1 for y, x in np.argwhere(iso) if cnt[int(new[y, x])] > 1)
    shrunk = [cv for cv, n_ in cnt.items() if n_ == 1 and oc.get(cv, 0) > 1]
    newcoast = [u for u, _ in land_sea_pairs(new) if u not in old_coast]
    lost = oldset - set(cnt)
    fix_log.append(f"outer {outer}: x {len(xcross(new))} frag {frag} shrunk {len(shrunk)} newcoast {len(newcoast)} lost {len(lost)}")
    if not len(xcross(new)) and not frag and not shrunk and not newcoast and not lost:
        break
assert not xcross(new).size, 'x-crossing after coast fix'
up = np.roll(new, 1, 0); dn = np.roll(new, -1, 0); lf = np.roll(new, 1, 1); rt = np.roll(new, -1, 1)
iso = (new != up) & (new != dn) & (new != lf) & (new != rt)
iso[0] = iso[-1] = False
cnt = dict(zip(*[v_.tolist() for v_ in np.unique(new, return_counts=True)]))
log['isolated_fragments_left'] = int(sum(1 for y, x in np.argwhere(iso) if cnt[int(new[y, x])] > 1))
log['one_pixel_provinces_left'] = [col2id.get(cv) for cv, n_ in cnt.items() if n_ == 1]
log['province_fix'] = fix_log
outp = np.zeros((H, pinfo['stride']), np.uint8)
v = outp[:, :W * 3].reshape(H, W, 3)
v[..., 0] = new & 255
v[..., 1] = (new >> 8) & 255
v[..., 2] = (new >> 16) & 255
write_bmp(OUT / 'map/provinces.bmp', pinfo, outp)

# masks on the new province image
sea =np.isin(new, seak)
lake = np.isin(new, lakek)
land = ~sea & ~lake

# ---------------------------------------------------------------- heightmap
hinfo = read_bmp(SRC / 'map/heightmap.bmp')
oh = hinfo['rows'][:, :W].astype(float)
# repair land pixels below the water line (e.g. the 71-valued strip at old row 514)
old_land = ~np.isin(old, seak) & ~np.isin(old, lakek)
bad = old_land & (oh < WATER + 1)
log['heightmap_old_land_below_water'] = int(bad.sum())
for _ in range(200):
    if not bad.any():
        break
    good = ~bad & old_land
    acc = np.zeros_like(oh)
    n = np.zeros_like(oh)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
        acc += np.roll(np.roll(np.where(good, oh, 0), dy, 0), dx, 1)
        n += np.roll(np.roll(good, dy, 0), dx, 1)
    fill = bad & (n > 0)
    oh[fill] = acc[fill] / n[fill]
    bad &= ~fill
hm = resample_smooth(oh, H)
hm = np.clip(np.round(hm), 0, 255).astype(np.uint8)
low_land = land & (hm < WATER + 1)
high_sea = sea & (hm >= WATER)
log['heightmap_land_raised_to_96'] = int(low_land.sum())
log['heightmap_sea_lowered_to_94'] = int(high_sea.sum())
hm[low_land] = WATER + 1
hm[high_sea] = WATER - 1
rows = hinfo['rows'].copy()
rows[:, :W] = hm
write_bmp(OUT / 'map/heightmap.bmp', hinfo, rows)

# ---------------------------------------------------------------- nearest-neighbour 8bit maps
for name in ('terrain.bmp', 'trees.bmp', 'cities.bmp'):
    info = read_bmp(SRC / f'map/{name}')
    assert info['bpp'] == 8 and info['h'] == H, name
    write_bmp(OUT / f'map/{name}', info, info['rows'][src_rows(info['h'])])

# rivers.bmp: no river lines exist (only the 254 sea / 255 land mask); rebuild the mask from provinces
rinfo = read_bmp(SRC / 'map/rivers.bmp')
rv = rinfo['rows'][:, :W]
assert set(np.unique(rv).tolist()) <= {254, 255}, 'rivers.bmp has river pixels: needs line-aware remap'
rows = rinfo['rows'][src_rows(H)].copy()
rows[:, :W] = np.where(land, 255, 254).astype(np.uint8)
write_bmp(OUT / 'map/rivers.bmp', rinfo, rows)

# ---------------------------------------------------------------- world_normal (rebuilt from new heightmap)
ninfo = read_bmp(SRC / 'map/world_normal.bmp')
nh, nw = ninfo['h'], ninfo['w']
assert (nw, nh) == (W // 2, H // 2)
h2 = hm.astype(float).reshape(nh, 2, nw, 2).mean((1, 3))
gx = (np.roll(h2, -1, 1) - np.roll(h2, 1, 1)) / 2           # wraps east-west
gy = np.gradient(h2, axis=0)                                 # +down
nrm = np.empty((nh, nw, 3), np.uint8)
nrm[..., 0] = 255                                            # byte0 (B): up, as the current file
nrm[..., 1] = np.clip(np.round(128 + 5.66 * gy), 0, 255)     # byte1 (G): calibrated on vanilla
nrm[..., 2] = np.clip(np.round(128 - 5.67 * gx), 0, 255)     # byte2 (R): calibrated on vanilla
rows = np.zeros((nh, ninfo['stride']), np.uint8)
rows[:, :nw * 3] = nrm.reshape(nh, -1)
write_bmp(OUT / 'map/world_normal.bmp', ninfo, rows)

# ---------------------------------------------------------------- colormap dds
from PIL import Image  # noqa: E402
im = Image.open(SRC / 'map/terrain/colormap_rgb_cityemissivemask_a.dds')
a = np.asarray(im.convert('RGBA'))
assert a.shape[:2] == (H // 2, W // 2)
ca = np.clip(np.round(resample_smooth(a.astype(float), H // 2)), 0, 255).astype(np.uint8)
Image.fromarray(ca, 'RGBA').save(OUT / 'map/terrain/colormap_rgb_cityemissivemask_a.dds', pixel_format='DXT5')


# ---------------------------------------------------------------- coordinate files
def newz(z):
    """bottom-up z; points outside the map (frame borders at -140 / 2640 / 2700) keep their offset from the edge."""
    z = np.asarray(z, float)
    return np.where((z < 0) | (z > H), z, H - G(H - np.clip(z, 0, H)))


# province id images (bottom-up row index = z) and province -> state
import re  # noqa: E402
lut_k = np.array(sorted(col2id), np.uint32)
lut_v = np.array([col2id[x] for x in lut_k.tolist()], np.int64)


def id_img(img_topdown):
    pos = np.clip(np.searchsorted(lut_k, img_topdown), 0, len(lut_k) - 1)
    return np.where(lut_k[pos] == img_topdown, lut_v[pos], -1)[::-1]


old_id = id_img(old)
new_id = id_img(new)
p2s = {}
for f in (SRC / 'history/states').glob('*.txt'):
    t = re.sub(r'#[^\n]*', '', f.read_text(encoding='utf-8-sig', errors='replace'))
    sid = re.search(r'\bid\s*=\s*(\d+)', t)
    if not sid:
        continue
    for m in re.finditer(r'provinces\s*=\s*\{([^}]*)\}', t):
        for x in re.findall(r'\d+', m.group(1)):
            p2s[int(x)] = int(sid.group(1))
s_lut = np.full(int(lut_v.max()) + 2, -1, np.int64)
for pid_, sid_ in p2s.items():
    if pid_ < len(s_lut):
        s_lut[pid_] = sid_
old_sid = np.where(old_id >= 0, s_lut[np.clip(old_id, 0, None)], -1)
new_sid = np.where(new_id >= 0, s_lut[np.clip(new_id, 0, None)], -1)


def snap(x, z_old, z_new, key, kind):
    """keep a point inside its province/state if it was inside before the remap."""
    xi = min(W - 1, max(0, int(x)))
    zo = min(H - 1, max(0, int(z_old)))
    zn = min(H - 1, max(0, int(z_new)))
    oimg, nimg = (old_id, new_id) if kind == 'prov' else (old_sid, new_sid)
    if oimg[zo, xi] != key or nimg[zn, xi] == key:
        return z_new, False
    for r in range(1, 9):
        y0, y1 = max(0, zn - r), min(H, zn + r + 1)
        x0, x1 = max(0, xi - r), min(W, xi + r + 1)
        ys, xs = np.nonzero(nimg[y0:y1, x0:x1] == key)
        if len(ys):
            j = np.argmin((ys + y0 - zn) ** 2 + (xs + x0 - xi) ** 2)
            return ys[j] + y0 + 0.25, (xs[j] + x0 != xi) and (xs[j] + x0 + 0.25)
    return z_new, False


# old top-down row -> median new top-down row that copies it (None if dropped)
_rows_of = {}
for r_, t_ in enumerate(sr.tolist()):
    _rows_of.setdefault(t_, []).append(r_)


def newz_pt(z):
    b = int(np.floor(z))
    frac = z - b
    t = H - 1 - min(H - 1, max(0, b))
    rs = _rows_of.get(t)
    if not rs:
        return float(newz(z)), False
    r_m = rs[len(rs) // 2]
    return (H - 1 - r_m) + frac, True


def conv_csv(name, zcol, enc='utf-8', idcol=None, kind=None, xcol=None):
    src = (SRC / f'map/{name}').read_bytes().decode(enc)
    lines = src.split('\n')
    n = snapped = 0
    for i, line in enumerate(lines):
        p = line.rstrip('\r').split(';')
        if len(p) <= zcol:
            continue
        try:
            z = float(p[zcol])
        except ValueError:
            continue
        dec = len(p[zcol].split('.')[1]) if '.' in p[zcol] else 0
        zn, exact = newz_pt(z)
        if kind and p[idcol].isdigit() and not exact:
            zs, xs_ = snap(float(p[xcol]), z, zn, int(p[idcol]), kind)
            if zs != zn:
                snapped += 1
                zn = zs
                if xs_:
                    xdec = len(p[xcol].split('.')[1]) if '.' in p[xcol] else 0
                    p[xcol] = f'{xs_:.{xdec}f}'
        p[zcol] = f'{zn:.{dec}f}'
        lines[i] = ';'.join(p) + ('\r' if line.endswith('\r') else '')
        n += 1
    (OUT / f'map/{name}').write_bytes('\n'.join(lines).encode(enc))
    return {'converted': n, 'snapped': snapped}


log['coords'] = {
    'unitstacks.txt': conv_csv('unitstacks.txt', 4, idcol=0, kind='prov', xcol=2),
    'buildings.txt': conv_csv('buildings.txt', 4, idcol=0, kind='state', xcol=2),
    'weatherpositions.txt': conv_csv('weatherpositions.txt', 3),
}
# adjacencies: start_y (5) and stop_y (7); keep BOM
raw = (SRC / 'map/adjacencies.csv').read_bytes()
bom = raw.startswith(b'\xef\xbb\xbf')
txt = raw.decode('utf-8-sig')
lines = txt.split('\n')
na = 0
for i, line in enumerate(lines):
    p = line.rstrip('\r').split(';')
    if len(p) > 7 and p[5].lstrip('-').isdigit() and int(p[5]) >= 0:
        p[5] = str(int(round(float(newz(int(p[5]))))))
        p[7] = str(int(round(float(newz(int(p[7]))))))
        lines[i] = ';'.join(p) + ('\r' if line.endswith('\r') else '')
        na += 1
(OUT / 'map/adjacencies.csv').write_bytes((b'\xef\xbb\xbf' if bom else b'') + '\n'.join(lines).encode('utf-8'))
log['coords']['adjacencies.csv'] = na

# ambient_object: position={ x y z }
amb = (SRC / 'map/ambient_object.txt').read_bytes().decode('utf-8')
cnt = [0]


def amb_sub(m):
    x, y, z = m.group(2), m.group(3), m.group(4)
    cnt[0] += 1
    dec = len(z.split('.')[1]) if '.' in z else 0
    return f'{m.group(1)}{x} {y} {newz(float(z)):.{dec}f}{m.group(5)}'


amb = re.sub(r'(position=\{\s*)(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)(\s*\})', amb_sub, amb)
(OUT / 'map/ambient_object.txt').write_bytes(amb.encode('utf-8'))
log['coords']['ambient_object.txt'] = cnt[0]

np.save(OUT / 'F_grid.npy', np.stack([grid, Fg]))
json.dump(log, open(OUT / 'convert_log.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k_: v_ for k_, v_ in log.items() if k_ != 'province_fix'}, ensure_ascii=False))
print('\n'.join(log['province_fix'][-12:]))
