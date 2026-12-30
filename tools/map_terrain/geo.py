"""Shared helpers: BMP io, province ids, and lon/lat <-> pixel of the rescaled BSM map.

Pixel coordinates are top-down (row 0 = north edge) unless noted.
"""
import re
import struct
from pathlib import Path

import numpy as np

W, H, SEAM, ANT, CAP = 5120, 2560, 2192, 120, 70.0
WATER = 95                       # heightmap value of WATER_HEIGHT 9.5
X_SHIFT = 0.0                    # x = (lon + 180) / 360 * W + X_SHIFT (measured by register.py)
COEF = np.load(Path(__file__).resolve().parent.parent / 'map_rescale' / 'calib_coef.npy')


def _build():
    """same layout as tools/map_rescale/convert.py: new row -> old row."""
    tt = np.linspace(0, H, 200001)
    lat_t = np.polyval(COEF, tt)
    eq = float(np.interp(0, -lat_t, tt))
    top = float(np.polyval(COEF, 0))
    south = SEAM - eq
    north = H - ANT - south
    lat = np.linspace(0, top, 40001)

    def dens(p):
        return W / 360 / np.cos(np.radians(np.minimum(lat, CAP))) ** p
    lo, hi = 0.0, 1.5
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if np.trapezoid(dens(m), lat) > north else (m, hi)
    d = dens(lo)
    cum = np.concatenate([[0], np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(lat))])
    cum *= north / cum[-1]
    # new row -> latitude, north of the equator / south to the seam / Antarctica (linear to the pole)
    lat_seam = float(np.polyval(COEF, SEAM))
    s_old = np.linspace(eq, SEAM, 4001)
    rows = np.concatenate([north - cum[::-1], (s_old - eq + north)[1:], [H]])
    lats = np.concatenate([lat[::-1], np.polyval(COEF, s_old)[1:], [-90.0]])
    return rows, lats, lat_seam


ROWS, LATS, LAT_SEAM = _build()


def row2lat(r):
    return np.interp(r, ROWS, LATS)


def lat2row(lat):
    return np.interp(-np.asarray(lat, float), -LATS, ROWS)


def x2lon(x):
    return ((np.asarray(x, float) - X_SHIFT) / W * 360) % 360 - 180


def lon2x(lon):
    return ((np.asarray(lon, float) + 180) / 360 * W + X_SHIFT)


def read_bmp(p):
    b = Path(p).read_bytes()
    off = struct.unpack('<I', b[10:14])[0]
    w, h = struct.unpack('<ii', b[18:26])
    bpp = struct.unpack('<H', b[28:30])[0]
    stride = (w * bpp // 8 + 3) & ~3
    rows = np.frombuffer(b, np.uint8, stride * h, off).reshape(h, stride)[::-1].copy()
    return dict(b=b, off=off, w=w, h=h, bpp=bpp, stride=stride, rows=rows)


def pix(i):
    a = i['rows'][:, :i['w'] * i['bpp'] // 8]
    return a if i['bpp'] == 8 else a.reshape(i['h'], i['w'], -1)


def write_bmp(p, info, px):
    """write px (top-down) with the header and palette of info."""
    rows = np.zeros((info['h'], info['stride']), np.uint8)
    rows[:, :info['w'] * info['bpp'] // 8] = px.reshape(info['h'], -1)
    end = info['off'] + info['stride'] * info['h']
    Path(p).write_bytes(info['b'][:info['off']] + rows[::-1].tobytes() + info['b'][end:])


def load_provinces(mod):
    """returns pid image (top-down), kind[] / coastal[] / terrain[] by id, state -> provinces."""
    mod = Path(mod)
    px = pix(read_bmp(mod / 'map/provinces.bmp')).astype(np.int32)
    key = (px[..., 2] << 16) | (px[..., 1] << 8) | px[..., 0]
    defs, c2i = {}, np.zeros(1 << 24, np.int32)
    for line in (mod / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines():
        p = line.split(';')
        if len(p) >= 7 and p[0].isdigit() and p[0] != '0':
            defs[int(p[0])] = (p[4], p[5] == 'true', p[6])
            c2i[(int(p[1]) << 16) | (int(p[2]) << 8) | int(p[3])] = int(p[0])
    pid = c2i[key]
    states = {}
    for f in sorted((mod / 'history/states').glob('*.txt')):
        t = re.sub(r'#[^\n]*', '', f.read_text(encoding='utf-8-sig', errors='replace'))
        i = re.search(r'\bid\s*=\s*(\d+)', t)
        if i:
            states[int(i.group(1))] = [int(x) for m in re.findall(r'provinces\s*=\s*\{([^}]*)\}', t)
                                       for x in m.split()]
    return pid, defs, states


def kind_masks(pid, defs):
    n = max(defs) + 1
    lut = np.zeros(n, np.uint8)                    # 1 land, 2 sea, 3 lake
    for i, d in defs.items():
        lut[i] = {'land': 1, 'sea': 2, 'lake': 3}.get(d[0], 0)
    k = lut[pid]
    return k == 1, k == 2, k == 3


def expand_shift(coarse):
    """registration.npy (block grid, written by register.py) -> [2, H, W] offsets (dy, dx)."""
    from scipy import ndimage as nd
    n = coarse.shape[2]
    yy, xx = np.meshgrid((np.arange(H) + 0.5) / H * coarse.shape[1] - 0.5, (np.arange(W) + 0.5) / W * n - 0.5,
                         indexing='ij')
    return np.stack([nd.map_coordinates(np.concatenate([c[:, -2:], c, c[:, :2]], 1), [yy, xx + 2], order=1,
                                        mode='nearest').astype(np.float32) for c in coarse])


def real_to_map(x, y, shift):
    """position by latitude/longitude -> pixel on the map, undoing the registration offsets."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    mx, my = x, y
    for _ in range(6):
        i, j = np.clip(my.astype(int), 0, H - 1), mx.astype(int) % W
        my, mx = y - shift[0, i, j], x - shift[1, i, j]
    return mx, my
