"""Derive the rivers of Japan from elevation: Natural Earth 10m has next to none there.

usage: drain_rivers.py ETOPO.nc OUT_DIR
Fills the pits of the real terrain (priority flood), lets every cell run downhill and keeps the cells that drain
enough land. Writes OUT_DIR/drained.json: landmass index of moved_fits.json -> courses [[lon, lat], ...] running
downstream; a tributary ends on the river it joins. make_rivers.py uses them instead of Natural Earth.
"""
import heapq
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h5py
import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from place_moved import MOVED, biggest  # noqa: E402

# landmass -> drained area (map pixels) at which a river starts: lower = more rivers
START = {'Honshu': 65, 'Hokkaido': 100, 'Kyushu': 50, 'Shikoku (JSH)': 700}
N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def drain(job):
    z, lat0, lon0, px_area, start = job
    land = biggest(z > 0)
    h, w = z.shape
    z = np.where(land, z, 0.0)
    fill, done, heap = z.copy(), ~land, []
    for i, j in np.argwhere(nd.binary_dilation(~land, np.ones((3, 3))) & land):
        heapq.heappush(heap, (z[i, j], i, j))
        done[i, j] = True
    while heap:
        e, i, j = heapq.heappop(heap)
        for a, b in N8:
            y, x = i + a, j + b
            if 0 <= y < h and 0 <= x < w and not done[y, x]:
                done[y, x] = True
                fill[y, x] = max(z[y, x], e + 0.01)
                heapq.heappush(heap, (fill[y, x], y, x))
    cos = np.cos(np.radians(lat0 - np.arange(h) / 60))
    cells = np.argwhere(land)
    cells = cells[np.argsort(-fill[land], kind='stable')]
    down, acc = {}, np.where(land, cos[:, None], 0.0)
    for i, j in map(tuple, cells):
        best = None
        for a, b in N8:
            y, x = i + a, j + b
            if 0 <= y < h and 0 <= x < w:
                s = (fill[i, j] - fill[y, x]) / np.hypot(a, b * cos[i])
                if s > 0 and (best is None or s > best[0]):
                    best = (s, y, x)
        if best:
            down[i, j] = best[1:]
            acc[best[1:]] += acc[i, j] if land[best[1:]] else 0
    lim = start * land.astype(float).sum() * cos.mean() / px_area
    big = land & (acc >= lim)
    feeder = {}
    for c in map(tuple, np.argwhere(big)):
        d = down.get(c)
        if d and big[d]:
            feeder.setdefault(d, []).append(c)
    lines, stack = [], [(c, None) for c in map(tuple, np.argwhere(big)) if not (down.get(c) and big[down[c]])]
    while stack:                                             # up the largest feeder, the others are tributaries
        c, join = stack.pop()
        path = [join] if join else [down[c]] if c in down else []
        while True:
            path.append(c)
            f = sorted(feeder.get(c, []), key=lambda q: -acc[q])
            if not f:
                break
            stack += [(q, c) for q in f[1:]]
            c = f[0]
        for _ in range(int(6 + np.sqrt(lim))):               # on towards the ridge
            i, j = c
            up = [(acc[i + a, j + b], i + a, j + b) for a, b in N8 if down.get((i + a, j + b)) == (i, j)]
            if not up:
                break
            c = max(up)[1:]
            path.append(c)
        p = np.array(path[::-1], float)
        if len(p) > 4:                                       # take the grid steps out, ends stay
            q = nd.gaussian_filter1d(p, 1.0, axis=0, mode='nearest')
            q[0], q[-1] = p[0], p[-1]
            p = q
        lines.append(np.stack([lon0 + p[:, 1] / 60, lat0 - p[:, 0] / 60], 1).round(4).tolist())
    return lines


def main():
    out = Path(sys.argv[2])
    fits, mask = json.load(open(out / 'moved_fits.json')), np.load(out / 'moved_mask.npy')
    jobs, idx = [], []
    with h5py.File(sys.argv[1]) as f:
        north = f['lat'][0] > 0
        for m in MOVED:
            k = next((q['index'] for q in fits if q['name'] == m[0]), None)
            if m[0] not in START or k is None:
                continue
            lo0, lo1, la0, la1 = m[3]
            r0, r1, c0, c1 = (round(v) for v in ((90 - la1) * 60, (90 - la0) * 60, (lo0 + 180) * 60, (lo1 + 180) * 60))
            z = f['z'][r0:r1, c0:c1] if north else f['z'][10800 - r1:10800 - r0, c0:c1][::-1]
            jobs.append((z.astype(float), 90 - (r0 + 0.5) / 60, (c0 + 0.5) / 60 - 180, int((mask == k).sum()), START[m[0]]))
            idx.append((k, m[0]))
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(drain, jobs))
    for (k, name), r in zip(idx, res):
        print(f'{name:15s} rivers {len(r)}')
    json.dump({str(k): r for (k, _), r in zip(idx, res)}, open(out / 'drained.json', 'w'))


if __name__ == '__main__':
    main()
