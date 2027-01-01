"""Give every coast a shallow shelf, so that the shore line is smooth in the game.

usage: soften_coast.py MOD [--dry]
Where deep water touches the land (Japan, Korea and other moved land, Antarctica) the terrain drops in one pixel and the
shore is drawn as a staircase.  The sea floor is raised to at least 93 - distance (px) next to the land; land, deeper
water further out and the shore line stay as they are.  world_normal.bmp is redone only where the floor changed.
The city pattern of terrain.bmp (13, which spawns houses) is taken off the water as well: it becomes the nearest land pattern;
so are the ones on islets below 30 px that are only a scrap of a bigger province.
Can be run again.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import WATER, kind_masks, load_provinces, pix, read_bmp, write_bmp  # noqa: E402

MOD = Path(sys.argv[1])
PAD = 32
pid, defs, _ = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
info = read_bmp(MOD / 'map/heightmap.bmp')
old = pix(info).astype(int)
dist = nd.distance_transform_edt(~np.concatenate([land[:, -PAD:], land, land[:, :PAD]], 1))[:, PAD:-PAD]
hm = np.where(land, old, np.maximum(old, np.round(WATER - 2 - dist).astype(int)))
new = hm != old
print('raised', int(new.sum()), 'px, sea', int((new & sea).sum()), 'lake', int((new & lake).sum()), '| land changed', int((new & land).sum()),
      '| highest water', int(hm[~land].max()))
tinfo = read_bmp(MOD / 'map/terrain.bmp')
ter = pix(tinfo).copy()
CITY = 13
isle, _ = nd.label(land)
tiny = land & (np.bincount(isle.ravel()) < 30)[isle] & (np.bincount(pid.ravel()) >= 60)[pid]     # houses would stand in the sea
wet = (~land | tiny) & (ter == CITY)
iy, ix = nd.distance_transform_edt(~(land & (ter != CITY)), return_indices=True)[1]
print('houses taken off the water', int(wet.sum()), 'px')
if '--dry' in sys.argv:
    sys.exit()
if wet.any():
    ter[wet] = ter[iy[wet], ix[wet]]
    write_bmp(MOD / 'map/terrain.bmp', tinfo, ter)
if not new.any():
    sys.exit()
write_bmp(MOD / 'map/heightmap.bmp', info, hm.astype(np.uint8))

ninfo = read_bmp(MOD / 'map/world_normal.bmp')                # same formula as make_heightmap.py
nh, nw = ninfo['h'], ninfo['w']
h2 = hm.astype(float).reshape(nh, 2, nw, 2).mean((1, 3))
gx = (np.roll(h2, -1, 1) - np.roll(h2, 1, 1)) / 2
gy = np.gradient(h2, axis=0)
nrm = pix(ninfo).copy()
at = nd.binary_dilation(new.reshape(nh, 2, nw, 2).any((1, 3)), np.ones((3, 3)))
nrm[at, 1] = np.clip(np.round(128 + 5.66 * gy), 0, 255)[at]
nrm[at, 2] = np.clip(np.round(128 - 5.67 * gx), 0, 255)[at]
write_bmp(MOD / 'map/world_normal.bmp', ninfo, nrm)
