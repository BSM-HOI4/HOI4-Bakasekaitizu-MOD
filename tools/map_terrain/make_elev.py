"""Average ETOPO 2022 (60 arc-second, surface) onto the rescaled BSM map grid.

usage: make_elev.py ETOPO.nc OUT.npy      -> float32 [2560, 5120], metres
"""
import sys
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, row2lat, x2lon  # noqa: E402

with h5py.File(sys.argv[1]) as f:
    lat, z = f['lat'][:], f['z']
    assert z.shape == (10800, 21600) and abs(f['lon'][0] + 180) < 0.02
    z = z[:].astype(np.float64)
if lat[0] < lat[-1]:
    z = z[::-1]                                             # north first
# integral images: exact box average over each map pixel
rows = np.clip((90 - row2lat(np.arange(H + 1))) * 60, 0, 10800)
c = np.concatenate([np.zeros((1, z.shape[1])), np.cumsum(z, 0)])
i = np.minimum(rows.astype(int), 10799)
cr = c[i] + (rows - i)[:, None] * z[i]
a = np.diff(cr, axis=0) / np.diff(rows)[:, None]
a = np.concatenate([a, a], 1)
c = np.concatenate([np.zeros((H, 1)), np.cumsum(a, 1)], 1)
step = 21600 / W
x0 = ((x2lon(np.arange(W)) + 180) * 60) % 21600


def at(t):
    j = np.minimum(t.astype(int), 43199)
    return c[:, j] + (t - j) * a[:, j]


out = (at(x0 + step) - at(x0)) / step
np.save(sys.argv[2], out.astype(np.float32))
print(out.shape, out.min(), out.max())
