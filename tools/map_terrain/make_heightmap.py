"""Rebuild heightmap.bmp and world_normal.bmp from real elevation.

usage: make_heightmap.py MOD_DIR ELEV.npy OUT_DIR

Land : real elevation, matched to the value distribution of the current heightmap (monotone quantile curve).
Sea  : real depth squeezed into 71 (deep) .. 94 (shore).
Land that is sea in reality (Japan, Hawaii and other moved land) keeps the current heights; sea that is land in
reality (old Japan, canals) keeps the current floor. Both are blended into the surroundings.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import W, WATER, kind_masks, load_provinces, pix, read_bmp, write_bmp  # noqa: E402

MOD, ELEV, OUT = Path(sys.argv[1]), np.load(sys.argv[2]).astype(float), Path(sys.argv[3])
DEEP, FLOOR = 71, 4000.0         # value of the deep sea, depth (m) where it is reached
REACH = 12                       # px: real land/sea further away than this does not fill mismatched pixels
PAD = 64
pid, defs, _ = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
hinfo = read_bmp(MOD / 'map/heightmap.bmp')
old = pix(hinfo).astype(float)
log = {}


def wrap(a):
    return np.concatenate([a[:, -PAD:], a, a[:, :PAD]], 1)


def fill(value, good, where):
    """nearest good value and its distance, wrapping east-west."""
    d, (iy, ix) = nd.distance_transform_edt(~wrap(good), return_indices=True)
    v = wrap(value)[iy, ix][:, PAD:-PAD]
    return np.where(where & ~good, v, value), d[:, PAD:-PAD]


def blend(new, keep, dist_real, soft=6.0):
    """new where real data is near, keep where it is far, linear in between."""
    t = np.clip((dist_real - (REACH - soft)) / soft, 0, 1)
    return new * (1 - t) + keep * t


# ---------------------------------------------------------------- land
real = ELEV > 0
lab, nlab = nd.label(land, np.ones((3, 3)))
area = np.bincount(lab.ravel(), minlength=nlab + 1)
over = np.bincount(lab.ravel(), weights=real.ravel(), minlength=nlab + 1) / np.maximum(area, 1)
moved = land & ((over < 0.75) & (area > 300))[lab]           # landmasses that are elsewhere in reality
log['moved landmasses (px, top-down row, x)'] = [
    [int(area[i]), *map(int, nd.center_of_mass(lab == i))] for i in np.nonzero((over < 0.75) & (area > 1500))[0] if i]
good = land & ~moved & (real | nd.binary_erosion(land & (ELEV > -120), iterations=3))    # keeps depressions (Caspian, Turpan)
e, dl = fill(ELEV, good, land)
p = np.concatenate([np.linspace(0, 99, 397), np.linspace(99.02, 100, 50)])
qx, qy = np.percentile(ELEV[good], p), np.percentile(old[good], p)
qx, k = np.unique(qx, return_index=True)
curve = np.maximum(np.interp(e, qx, np.maximum.accumulate(qy)[k]), WATER + 1 + np.clip(e, 0, 200) / 100)
L = np.where(moved, old, blend(curve, old, dl))
log['land kept from the current map (px)'] = int((moved | (land & (dl > REACH))).sum())
log['curve (m -> value)'] = {str(m): round(float(np.interp(m, qx, qy[k])), 1)
                             for m in (0, 100, 300, 500, 1000, 2000, 3000, 4000, 5000)}
# ---------------------------------------------------------------- sea
phantom = nd.binary_opening(sea & (ELEV > 0), iterations=4)   # thick areas only: canals and coast noise stay out
phantom = nd.binary_propagation(phantom, mask=sea & (ELEV > 0) & ~nd.binary_dilation(land, iterations=2))
near = nd.distance_transform_edt(~wrap(phantom))[:, PAD:-PAD]
goods = sea & (ELEV < 0) & (near > 20)
d_, ds = fill(ELEV, goods, sea)
depth = np.clip(-d_, 0, FLOOR)
S = (WATER - 1) - (WATER - 1 - DEEP) * (depth / FLOOR) ** 0.45
t = np.clip((ds - 1) / 6, 0, 1)
S = S * (1 - t) + np.minimum(old, WATER - 1) * t
# ---------------------------------------------------------------- compose
hm = np.where(land, L, S)
hm = np.where(lake, np.minimum(old, WATER - 1), hm)          # lakes keep their floor
hm = np.clip(np.round(hm), 0, 255)
hm[land & (hm < WATER + 1)] = WATER + 1
hm[~land & (hm >= WATER)] = WATER - 1
hm = hm.astype(np.uint8)
OUT.mkdir(parents=True, exist_ok=True)
write_bmp(OUT / 'heightmap.bmp', hinfo, hm)

# world_normal: gradient coefficients calibrated on vanilla 1.20.2 (see tools/map_rescale)
ninfo = read_bmp(MOD / 'map/world_normal.bmp')
nh, nw = ninfo['h'], ninfo['w']
h2 = hm.astype(float).reshape(nh, 2, nw, 2).mean((1, 3))
gx = (np.roll(h2, -1, 1) - np.roll(h2, 1, 1)) / 2
gy = np.gradient(h2, axis=0)
nrm = np.empty((nh, nw, 3), np.uint8)
nrm[..., 0] = 255
nrm[..., 1] = np.clip(np.round(128 + 5.66 * gy), 0, 255)
nrm[..., 2] = np.clip(np.round(128 - 5.67 * gx), 0, 255)
write_bmp(OUT / 'world_normal.bmp', ninfo, nrm)

g = np.hypot(*np.gradient(hm.astype(float)))
log['land percentiles 5/50/95/99.9 old'] = np.percentile(old[land], [5, 50, 95, 99.9]).tolist()
log['land percentiles 5/50/95/99.9 new'] = np.percentile(hm[land], [5, 50, 95, 99.9]).tolist()
log['land gradient 50/90/99 new'] = np.percentile(g[land], [50, 90, 99]).round(2).tolist()
log['correlation with the current land heights'] = round(float(np.corrcoef(hm[land & ~moved], old[land & ~moved])[0, 1]), 3)
print(json.dumps(log, ensure_ascii=False, indent=1))
