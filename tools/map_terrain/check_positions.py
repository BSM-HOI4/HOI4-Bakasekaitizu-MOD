"""Independent check of unitstacks.txt, buildings.txt, rivers.bmp, heightmap.bmp and terrain.bmp of a mod folder.

usage: check_positions.py MOD_DIR      (exit code 1 when a hard rule fails)
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, kind_masks, load_provinces, pix, read_bmp  # noqa: E402

MOD = Path(sys.argv[1])
pid, defs, states = load_provinces(MOD)
land, sea, lake = kind_masks(pid, defs)
hm, rv = pix(read_bmp(MOD / 'map/heightmap.bmp')), pix(read_bmp(MOD / 'map/rivers.bmp'))
p2s = {p: s for s, ps in states.items() for p in ps}
bad = 0


def rule(name, n, note='', hard=True):
    global bad
    bad += bool(n) and hard
    print(('OK  ' if not n else 'NG  ' if hard else 'WARN'), name, n or '', note)


def rows(name):
    for line in (MOD / 'map' / name).read_text().splitlines():
        f = line.split(';')
        if len(f) == 7:
            yield f


def here(x, z):
    r = H - 1 - int(np.floor(z))
    return int(pid[r, int(np.floor(x)) % W]) if 0 <= r < H else 0


pairs = set()
for a, b in ((pid, np.roll(pid, -1, 1)), (pid[:-1], pid[1:])):
    m = a != b
    pairs |= {(int(u), int(v)) for u, v in np.unique(np.stack([a[m], b[m]], 1), axis=0)}
pairs |= {(v, u) for u, v in pairs}
coastal = {u for u, v in pairs if defs[u][0] == 'land' and defs[v][0] == 'sea'}

rule('land below the water line', int((land & (hm < 96)).sum()))
rule('sea above the water line', int((sea & (hm > 94)).sum()))
rule('land with the sea texture in terrain.bmp', int((land & (pix(read_bmp(MOD / 'map/terrain.bmp')) == 15)).sum()))
r = rv < 12
lab, n = nd.label(r)
deg = nd.convolve(r.astype(int), [[0, 1, 0], [1, 0, 1], [0, 1, 0]], mode='constant')
rule('river systems without exactly one source', int((np.bincount(lab[rv == 0], minlength=n + 1)[1:] != 1).sum()) if n else 0)
rule('river loops or thick rivers', int((r[:, :-1] & r[:, 1:]).sum() + (r[:-1] & r[1:]).sum() - r.sum() + n))
rule('river pixels off land', int((r & ~land).sum()))
rule('flow-in pixels with a wrong degree', int((deg[rv == 1] != 2).sum()))
rule('rivers.bmp land mask differs from provinces', int((land & (rv == 254)).sum() + (~land & (rv == 255)).sum()))

have, off, tot, oob = set(), 0, 0, 0
for f in rows('unitstacks.txt'):
    p, x, z = int(f[0]), float(f[2]), float(f[4])
    have.add(p)
    tot += 1
    off += here(x, z) != p
    oob += not (0 <= x <= W and 0 <= z <= H)
rule('unitstacks: provinces without entries', len({p for p in defs if defs[p][0] != 'lake'} - have))
rule('unitstacks: outside the map', oob)
rule('unitstacks: outside their province', off, f'of {tot}', hard=off > tot * 0.001)

typ, wrong, port, land_h, shore = Counter(), Counter(), 0, 0, 0
per = defaultdict(set)
for f in rows('buildings.txt'):
    s, t, x, z, ref = int(f[0]), f[1], float(f[2]), float(f[4]), int(f[6])
    q = here(x, z)
    typ[t] += 1
    if t == 'floating_harbor':
        land_h += defs.get(q, ('',))[0] != 'sea'
        port += (ref, q) not in pairs
        per[t].add(ref)
    else:
        wrong[t] += p2s.get(q) != s or defs[q][0] != 'land'
        per[t].add(q)
        if t in ('naval_base', 'naval_base_spawn'):
            port += (q, ref) not in pairs or defs[ref][0] != 'sea'
rule('buildings: outside their state', sum(wrong.values()), str({k: v for k, v in wrong.items() if v} or ''))
rule('buildings: floating harbour not in the sea', land_h)
rule('buildings: port and sea province do not touch', port)
allland = {p for p in defs if defs[p][0] == 'land'}
for t, want in [('supply_node', allland), ('bunker', allland), ('special_project_facility_spawn', allland)] + [
        (t, coastal) for t in ('naval_base_spawn', 'coastal_bunker', 'floating_harbor', 'naval_supply_hub', 'naval_headquarters')]:
    rule(f'buildings: provinces without {t}', len(want - per[t]))
print('types', dict(typ))
sys.exit(bool(bad))
