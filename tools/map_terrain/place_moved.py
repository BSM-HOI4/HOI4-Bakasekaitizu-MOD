"""Fit real landmasses onto the ones BSM moved, enlarged or turned, and carry their elevation along.

usage: place_moved.py MOD_DIR ETOPO.nc ELEV_REG.npy OUT_ELEV.npy OUT_DIR
Writes OUT_ELEV.npy (elevation with the moved landmasses filled in), OUT_DIR/moved_mask.npy (index + 1 of the
landmass that covers a pixel), OUT_DIR/moved_fits.json (affine map pixel -> real pixel, for make_rivers.py) and
OUT_DIR/moved_raw.npy (elevation before the shores of a plateau are lowered: tells upstream from downstream).
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h5py
import numpy as np
from scipy import ndimage as nd
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, expand_shift, kind_masks, lat2row, load_provinces, lon2x, row2lat, x2lon  # noqa: E402

# name, a point on the BSM landmass (x, row), map window (None = around the point), real lon0 lon1 lat0 lat1,
# source samples per map pixel, turns to try, and how to match:
#   'fit' coastline, 'box' the outline is a border: match the extents, 'plateau' = 'box' with lowered shores,
#   'isle' small islands drawn far too large and upside down (north is south): match the extents of the island
MOVED = [
    ('Honshu', (4847, 1043), None, (130.8, 142.2, 33.4, 41.6), 2, (0,), 'fit'),
    ('Hokkaido', (4943, 868), None, (139.3, 145.9, 41.3, 45.6), 2, (0,), 'fit'),
    ('Kyushu', (4699, 1135), None, (129.5, 132.1, 31.0, 34.0), 3, (0,), 'fit'),
    ('Korea', (4400, 1150), (4335, 1062, 4456, 1210), (124.5, 129.7, 34.2, 39.9), 2, (0,), 'fit'),
    ('Shikoku (JSH)', (4372, 1950), (4050, 1760, 4780, 2190), (131.8, 134.85, 32.6, 34.45), 8, (0,), 'fit'),
    ('Australia (AUS)', (3687, 1978), (3370, 1760, 3990, 2180), (112.5, 154.0, -39.3, -10.5), 1, (0,), 'fit'),
    ('Tasmania', (3861, 2211), None, (144.4, 148.5, -43.8, -40.6), 2, (0,), 'fit'),
    ('Hawaii (HAW)', (3719, 1625), (3700, 1612, 3735, 1640), (-156.2, -154.7, 18.8, 20.35), 5, (0,), 'fit'),
    ('Poland (POL)', (4260, 150), (4170, 70, 4350, 230), (14.12, 24.15, 49.0, 54.84), 1, (0,), 'box'),
    ('New Mexico (NMX)', (834, 1215), (790, 1170, 880, 1260), (-109.05, -103.0, 31.33, 37.0), 2, (0,), 'plateau'),
    ('Yaeyama', (703, 1073), (684, 1056, 720, 1090), (123.65, 124.35, 24.2, 24.62), 6, (0,), 'isle'),
    ('Okinawa', (766, 1150), (747, 1131, 788, 1172), (127.6, 128.36, 26.05, 26.9), 6, (0,), 'isle'),
    ('Miyako', (739, 1110), (732, 1105, 748, 1117), (125.1, 125.5, 24.68, 24.96), 6, (0,), 'isle'),
    ('Tarama', (724, 1092), (719, 1086, 731, 1100), (124.6, 124.8, 24.6, 24.75), 6, (0,), 'isle'),
    ('Yonaguni', (677, 1069), (672, 1065, 684, 1077), (122.9, 123.1, 24.4, 24.52), 6, (0,), 'isle'),
    ('Daito', (822, 1155), (815, 1150, 829, 1162), (131.18, 131.35, 25.78, 25.98), 6, (0,), 'isle'),
]
MIN_IOU = 0.78                   # below this the landmass keeps the current heights


def biggest(m, at=None):
    lab, n = nd.label(m, np.ones((3, 3)))
    if at is not None:
        k = lab[at]
        if k == 0:                                           # nearest landmass
            k = lab[tuple(i[at] for i in nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True))]
        return lab == k
    a = np.bincount(lab.ravel())
    a[0] = 0
    return lab == a.argmax()


def moments(m):
    p = np.argwhere(m).astype(float)
    w, v = np.linalg.eigh(np.cov((p - p.mean(0)).T))
    return p.mean(0), v @ np.diag(np.sqrt(w)) @ v.T


def fit(job):
    """affine (row, x): source sample = A (target - ct) + b; returns A, ct, b, iou, turn"""
    name, t, src, turns, how = job
    ct, mt = moments(t)
    cs, ms = moments(src)
    if how != 'fit':
        p, q = np.argwhere(t), np.argwhere(src)
        lo, hi = p.min(0), p.max(0) + 1
        slo, shi = q.min(0), q.max(0) + 1
        s = (shi - slo) / (hi - lo)
        b = slo + (ct + 0.5 - lo) * s - 0.5
        if how == 'isle':                                    # north and south swapped
            b[0] = slo[0] + (hi[0] - ct[0] - 0.5) * s[0] - 0.5
            s = s * [-1, 1]
        return np.diag(s), ct, b, None, 0
    P = 40 + int(max(src.shape) * 0.3)
    sd = nd.distance_transform_edt(np.pad(src, P)) - nd.distance_transform_edt(~np.pad(src, P))
    near = nd.binary_dilation(t, iterations=25)
    pts, tv = np.argwhere(near).astype(float), t[near]
    if len(pts) > 25000:
        s = np.random.default_rng(0).choice(len(pts), 25000, replace=False)
        pts, tv = pts[s], tv[s]
    scale = np.sqrt(src.sum() / t.sum())
    ext = np.sqrt(t.sum())

    def inside(z, soft):
        a = (z[:4] / ext).reshape(2, 2) * scale
        d = nd.map_coordinates(sd, ((pts - ct) @ a.T + cs + z[4:] * scale + P).T, order=1, mode='nearest')
        return 1 / (1 + np.exp(-np.clip(d / (soft * scale), -30, 30))) if soft else d > 0

    best = None
    for turn in turns:
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        rot = np.array([[c, -s], [s, c]])
        a = ms @ rot @ np.linalg.inv(mt) if len(turns) == 1 else rot * scale
        z = np.concatenate([a.ravel() / scale * ext, [0, 0]])
        for soft in (ext / 30, 1.0):
            def loss(q):
                i = inside(q, soft)
                return 1 - (i * tv).sum() / np.maximum(i, tv).sum()
            z = minimize(loss, z, method='Nelder-Mead', options=dict(
                initial_simplex=np.vstack([z, z + np.diag([ext / 15] * 6)]), maxiter=600)).x
        i = inside(z, 0)
        iou = float((i & tv).sum() / (i | tv).sum())
        if best is None or iou > best[3]:
            best = ((z[:4] / ext).reshape(2, 2) * scale, ct, cs + z[4:] * scale, iou, turn)
    return best


def main():
    mod, el, out = Path(sys.argv[1]), np.load(sys.argv[3]), Path(sys.argv[5])
    shift = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
    pid, defs, _ = load_provinces(mod)
    land, _, _ = kind_masks(pid, defs)
    res, raw, mask, fits, jobs, meta = el.copy(), el.copy(), np.zeros((H, W), np.uint8), [], [], []
    with h5py.File(sys.argv[2]) as f:
        north = f['lat'][0] > 0
        for name, (px, py), box, (lo0, lo1, la0, la1), n, turns, how in MOVED:
            x0, y0, x1, y1 = box or (px - 140, max(0, py - 140), px + 140, py + 140)
            t = biggest(land[y0:y1, x0:x1], (py - y0, px - x0))
            s0 = np.array([float(lat2row(la1)), float(lon2x(lo0))])
            s1 = np.array([float(lat2row(la0)), float(lon2x(lo1))])
            i, j = s0.astype(int)
            s0 = s0 - [shift[0, i, j], shift[1, i, j]] if how != 'fit' else np.floor(s0)
            k = np.ceil((s1 - np.array([lat2row(la1), lon2x(lo0)])) * n).astype(int)
            yy = s0[0] + (np.arange(k[0]) + 0.5) / n           # real pixel coordinates (registered grid)
            xx = s0[1] + (np.arange(k[1]) + 0.5) / n
            ci, cj = int(yy.mean()), int(xx.mean()) % W
            la, lo = row2lat(yy + shift[0, ci, cj]), x2lon(xx + shift[1, ci, cj])
            r, c = (90 - la) * 60 - 0.5, (lo + 180) * 60 - 0.5
            r0, c0 = max(0, int(r.min()) - 3), max(0, int(c.min()) - 3)
            r1, c1 = int(r.max()) + 4, int(c.max()) + 4
            z = f['z'][r0:r1, c0:c1] if north else f['z'][10800 - r1:10800 - r0, c0:c1][::-1]
            q = max(1.0, 60 * 360 / W / n)                    # native cells per sample
            z = nd.gaussian_filter(z.astype(float), 0.4 * q if q > 1.3 else 0)
            g = nd.map_coordinates(z, np.meshgrid(r - r0, c - c0, indexing='ij'), order=1, mode='nearest')
            src = np.ones(g.shape, bool) if how in ('box', 'plateau') else g > 0 if how == 'isle' else biggest(g > 0)
            jobs.append((name, t, src, turns, how))
            meta.append((g, s0, n, (x0, y0, x1, y1)))
    with ProcessPoolExecutor(4) as pool:
        sol = list(pool.map(fit, jobs))
    for idx, ((name, t, src, _, how), (g, s0, n, (x0, y0, x1, y1)), (a, ct, b, iou, turn)) in enumerate(zip(jobs, meta, sol)):
        size = n / np.sqrt(abs(np.linalg.det(a)))
        use = iou is None or iou >= MIN_IOU
        print(f"{name:17s} IoU {'  - ' if iou is None else f'{iou:.2f}'} size x{size:.2f} (rows x{n / np.hypot(*a[:, 0]):.2f},"
              f" cols x{n / np.hypot(*a[:, 1]):.2f}) turn {turn} px {int(t.sum())}{'' if use else '  -> keeps current heights'}")
        if not use:
            continue
        u = (np.argwhere(t) - ct) @ a.T + b
        blur = max(0.0, 0.4 * size ** -1 * n)                 # box average when the landmass shrinks
        v = np.zeros(t.shape)
        v[t] = nd.map_coordinates(nd.gaussian_filter(np.where(src, g, 0), blur if size < 0.9 else 0), u.T, order=1)
        good = np.zeros(t.shape, bool)
        good[t] = nd.map_coordinates(src.astype(float), u.T, order=1, mode='constant') > 0.6
        d, ii = nd.distance_transform_edt(~good, return_indices=True)
        v = np.where(good, v, v[tuple(ii)] * np.exp(-d / (8 * max(1, size / 3))))   # BSM-only land: down to the shore
        win = res[y0:y1, x0:x1]
        if name == 'Korea':                                  # ease into the mainland at the neck
            k = np.clip(np.indices(t.shape)[0] / 18, 0, 1)
            v = v * k + np.maximum(win, 1) * (1 - k)
        raw[y0:y1, x0:x1][t] = np.maximum(v, 1.0)[t]
        if how == 'plateau':                                 # inland heights right up to the sea would be cliffs
            v = v * (1 - np.exp(-(nd.distance_transform_edt(np.pad(t, 1))[1:-1, 1:-1] - 0.7) / 4))
        win[t] = np.maximum(v, 1.0)[t]
        mask[y0:y1, x0:x1][t] = idx + 1
        # affine in map pixel coordinates, order (row, x): real = A (map - m0) + r0
        fits.append(dict(index=idx + 1, name=name, A=(a / n).tolist(), m0=(ct + [y0 + 0.5, x0 + 0.5]).tolist(),
                         r0=((b + 0.5) / n + s0).tolist(), size=round(float(size), 2)))
    out.mkdir(parents=True, exist_ok=True)
    np.save(sys.argv[4], res)
    np.save(out / 'moved_mask.npy', mask)
    np.save(out / 'moved_raw.npy', raw.astype(np.float32))
    json.dump(fits, open(out / 'moved_fits.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
