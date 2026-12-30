"""Fit the offset between the map grid and real elevation, first by row, then block by block.

usage: register.py REF_MOD_DIR ELEV.npy OUT_ELEV.npy OUT_REGISTRATION.npy
REF_MOD_DIR holds a heightmap that follows real terrain (the one before make_heightmap.py was applied).
Map pixel (y, x) shows the real point (y + dy, x + dx).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage as nd
from skimage.feature import match_template

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, expand_shift, kind_masks, load_provinces, pix, read_bmp  # noqa: E402

BY, BX = 40, 80                  # block grid: every 64 px


def padded(a, p):
    return np.pad(np.pad(a, ((p, p), (0, 0)), mode='edge'), ((0, 0), (p, p)), mode='wrap')


def match(args):
    old, real, b, r = args       # one row of blocks
    h, out = b // 2, []
    for x in ((np.arange(BX) + 0.5) * W / BX).astype(int):
        c = x + h + r
        a = old[:, c - h:c + h]
        if a.std() < 1.5:
            out.append((0, 0, 0))
            continue
        s = match_template(real[:, c - h - r:c + h + r], a)
        k = np.unravel_index(np.argmax(s), s.shape)
        if not (0 < k[0] < 2 * r and 0 < k[1] < 2 * r):
            out.append((0, 0, 0))
            continue
        d = []
        for e in ((1, 0), (0, 1)):                           # sub-pixel peak
            lo, hi = s[k[0] - e[0], k[1] - e[1]], s[k[0] + e[0], k[1] + e[1]]
            d.append((lo - hi) / (2 * (lo - 2 * s[k] + hi) - 1e-9))
        out.append((k[0] - r + d[0], k[1] - r + d[1], s[k]))
    return out


def blocks(pool, old, real, b, r):
    h, p = b // 2, b // 2 + r
    o, e = padded(old, p), padded(real, p)
    ys = ((np.arange(BY) + 0.5) * H / BY).astype(int)
    res = np.array(list(pool.map(match, [(o[y + p - h:y + p + h], e[y + p - h - r:y + p + h + r], b, r) for y in ys])))
    return res[..., 0], res[..., 1], res[..., 2]


def warp(z, sh):
    yy, xx = np.meshgrid(np.arange(H, dtype=np.float32), np.arange(W, dtype=np.float32), indexing='ij')
    return nd.map_coordinates(np.pad(z, ((0, 0), (64, 64)), mode='wrap'), [yy + sh[0], xx + sh[1] + 64], order=1,
                              mode='nearest').astype(np.float32)


def scale(z):
    return np.where(z > 0, 1 + np.maximum(z, 0) ** 0.62 / 2.2, -4).astype(np.float32)


def main():
    mod, el = Path(sys.argv[1]), np.load(sys.argv[2])
    pid, defs, _ = load_provinces(mod)
    land, _, _ = kind_masks(pid, defs)
    old = np.where(land, pix(read_bmp(mod / 'map/heightmap.bmp')).astype(np.float32) - 95, -4)

    def report(n, z):
        print(n, 'land agreement', round(float(((z > 0) == land).mean()), 4), 'corr',
              round(float(np.corrcoef(old[land], scale(z)[land])[0, 1]), 3))
    report('before', el)
    with ProcessPoolExecutor(4) as pool:
        dy, _, q = blocks(pool, old, scale(el), 144, 24)     # pass 1: by row
        rows, val = [], []
        for i in range(BY):
            m = q[i] > 0.85
            if m.sum() >= 5:
                rows.append(i)
                val.append(np.median(dy[i][m]))
        band = nd.gaussian_filter1d(np.interp(np.arange(BY), rows, val), 0.7)
        print('row offsets', dict(zip([int(64 * r + 32) for r in rows], np.round(val, 1).tolist())))
        c1 = np.stack([np.repeat(band[:, None], BX, 1), np.zeros((BY, BX))])
        z1 = warp(el, expand_shift(c1))
        report('by row', z1)
        dy, dx, q = blocks(pool, old, scale(z1), 128, 8)     # pass 2: local
    ok = q > 0.88
    for d in (dy, dx):                                       # reject blocks that disagree with neighbours
        f = np.pad(np.where(ok, d, np.nan), 3, mode='wrap')
        v = np.lib.stride_tricks.sliding_window_view(f, (7, 7)).reshape(BY, BX, -1)
        with np.errstate(all='ignore'):
            med = np.nanmedian(v, -1)
        ok &= np.abs(d - np.nan_to_num(med, nan=99)) < 2
    w = np.where(ok, (q - 0.8).clip(0) ** 2, 0)
    loc = []
    for d in (dy, dx):
        num = den = 0
        for sg, k in ((0.8, 1.0), (2.5, 1e-2), (8.0, 1e-5)):  # fine where there is evidence, broad elsewhere
            num = num + k * nd.gaussian_filter(np.pad(d * w, 24, mode='wrap'), sg)[24:-24, 24:-24]
            den = den + k * nd.gaussian_filter(np.pad(w, 24, mode='wrap'), sg)[24:-24, 24:-24]
        loc.append(num / (den + 1e-9))
    c = (c1 + np.stack(loc)).astype(np.float32)
    z = warp(el, expand_shift(c))
    report('local', z)
    print('blocks used', int(ok.sum()), 'local dy', np.percentile(loc[0], [1, 50, 99]).round(1),
          'dx', np.percentile(loc[1], [1, 50, 99]).round(1))
    np.save(sys.argv[3], z)
    np.save(sys.argv[4], c)


if __name__ == '__main__':
    main()
