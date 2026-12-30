"""Give land that still carries the sea texture (index 15) of terrain.bmp a texture that fits its terrain type.

usage: make_terrain.py MOD_DIR HEIGHTMAP.bmp OUT_TERRAIN.bmp
Only those pixels change. The type comes from definition.csv, the variant from shares measured on vanilla 1.20.2:
dry mountains (desert within some 40 px) are sand coloured, humid ones change with height, lands whose other
textures are permanent snow (Greenland) stay white. Variants form patches of about 50 px like in vanilla.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, kind_masks, load_provinces, pix, read_bmp, write_bmp  # noqa: E402

SEA = 15
MIX = {                                                      # type -> ((index, share), ...) from low to high rank
    'plains': ((5, .08), (0, .90), (17, .02)),
    'hills': ((17, .40), (2, .60)),
    'forest': ((4, .34), (1, .66)),
    'desert': ((12, .06), (7, .44), (3, .50)),
    'jungle': ((22, .40), (21, .60)),                        # BSM uses 21 more than vanilla does
    'marsh': ((0, .15), (9, .85)),
    'urban': ((0, .15), (13, .85)),
    'mountain': ((0, .04), (20, .43), (11, .53)),
    'mountain dry': ((3, .10), (10, .47), (8, .43)),
    'low snow': ((19, 1.0),),
    'high snow': ((19, .50), (11, .50)),
}

mod = Path(sys.argv[1])
pid, defs, _ = load_provinces(mod)
land, _, _ = kind_masks(pid, defs)
info = read_bmp(mod / 'map/terrain.bmp')
old = pix(info)
hm = pix(read_bmp(sys.argv[2])).astype(np.float32)
bad = land & (old == SEA)
good = land & (old != SEA)
rng = np.random.default_rng(15)


def blur(a, s):
    return nd.gaussian_filter(a.astype(np.float32), s, mode=('nearest', 'wrap'))


def noise(s):
    a = blur(rng.normal(size=(H, W)), s)
    return a / a.std()


kinds = sorted({d[2] for d in defs.values()})
lut = np.zeros(max(defs) + 1, np.int16)
for i, d in defs.items():
    lut[i] = kinds.index(d[2])
kind = lut[pid]
dry = blur(land & (kind == kinds.index('desert')), 40) / np.maximum(blur(land, 40), 1e-3) > 0.15
near = blur(good, 40)
snow = (blur(good & np.isin(old, (16, 19)), 40) > 0.5 * near) & (near > 0.01)

# fringe the edges between terrain types: look the type up a few pixels away
yy, xx = np.nonzero(bad)
ty = np.clip(np.round(yy + 1.6 * noise(3)[yy, xx]).astype(int), 0, H - 1)
tx = np.round(xx + 1.6 * noise(3)[yy, xx]).astype(int) % W
ok = land[ty, tx]
k = np.where(ok, kind[ty, tx], kind[yy, xx])
name = np.array(kinds, object)[k]
s, d = snow[yy, xx], dry[yy, xx]
high = np.isin(name, ('mountain', 'hills'))
name[(name == 'mountain') & d & ~s] = 'mountain dry'
name[s & high] = 'high snow'
name[s & ~high & (name != 'urban')] = 'low snow'

grain = noise(2.5)[yy, xx]
relief = (hm - blur(np.where(land, hm, 95), 12))[yy, xx]     # above or below the surroundings
new = np.full(len(yy), 255, np.uint8)
for n in set(name):
    m = name == n
    v = grain[m]
    if n.startswith('mountain') or n == 'high snow':
        v = v * 0.6 + relief[m] / max(float(relief[m].std()), 1e-3)
    r = np.argsort(np.argsort(v, kind='stable'), kind='stable') / max(m.sum(), 1)
    edge = np.cumsum([q for _, q in MIX[n]])
    new[m] = np.array([i for i, _ in MIX[n]], np.uint8)[np.minimum(np.searchsorted(edge, r, side='right'), len(edge) - 1)]
assert (new != 255).all()
res = old.copy()
res[yy, xx] = new
assert not (land & (res == SEA)).any() and (res[~bad] == old[~bad]).all()
write_bmp(sys.argv[3], info, res)
print(json.dumps({'painted px': len(yy), 'share of land': round(len(yy) / int(land.sum()), 3),
                  'by type': dict(Counter(name.tolist()).most_common()),
                  'by index': {int(i): c for i, c in Counter(new.tolist()).most_common()}}))
