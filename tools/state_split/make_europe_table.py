"""europe_seeds.py -> europe_table.txt (same line format as hre_table.py).  usage: make_europe_table.py MOD_DIR

MOD_DIR must hold the undivided states. Every province goes to the nearest town of its old state; a part of a state cut
off from the rest (on the same landmass) joins the neighbour it touches most. The old id stays with the piece that holds
the most victory points.
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'map_terrain')]
from europe_seeds import SEEDS  # noqa: E402
from geo import H, W, expand_shift, load_provinces, row2lat, x2lon  # noqa: E402

mod = Path(sys.argv[1])
pid, defs, _ = load_provinces(mod)
n = int(pid.max()) + 1
area = np.bincount(pid.ravel(), minlength=n)
shift = expand_shift(np.load(HERE.parent / 'map_terrain/registration.npy'))
yy, xx = np.indices(pid.shape)
cy = np.bincount(pid.ravel(), yy.ravel(), n) / np.maximum(area, 1)
cx = np.bincount(pid.ravel(), xx.ravel(), n) / np.maximum(area, 1)
iy, ix = cy.round().astype(int).clip(0, H - 1), cx.round().astype(int).clip(0, W - 1)
lat, lon = row2lat(cy + shift[0, iy, ix]), x2lon(cx + shift[1, iy, ix])
near = {}                                                     # province -> {neighbour: shared border}
for a, b in ((pid[:, :-1], pid[:, 1:]), (pid[:-1], pid[1:])):
    m = a != b
    for (p, q), k in zip(*np.unique(np.stack([a[m], b[m]], 1), axis=0, return_counts=True)):
        for s, t in ((int(p), int(q)), (int(q), int(p))):
            near.setdefault(s, {})[t] = near.get(s, {}).get(t, 0) + int(k)
old = {}
for f in (mod / 'history/states').glob('*.txt'):
    t = re.sub(r'#[^\n]*', '', f.read_text(encoding='utf-8-sig', errors='replace'))
    vp = {int(a): float(b) for a, b in re.findall(r'victory_points\s*=\s*\{\s*(\d+)\s+([\d.]+)', t)}
    old[int(re.search(r'\bid\s*=\s*(\d+)', t)[1])] = ([int(q) for q in re.search(r'\bprovinces\s*=\s*\{([^}]*)', t)[1].split()], vp)


def parts(ps):
    left, out = set(ps), []
    while left:
        todo, got = [left.pop()], set()
        while todo:
            p = todo.pop()
            got.add(p)
            for q in near.get(p, {}):
                if q in left:
                    left.discard(q)
                    todo.append(q)
        out.append(got)
    return sorted(out, key=lambda g: -area[list(g)].sum())


lines, moved, count = [], 0, 0
for row in SEEDS.strip().splitlines():
    sid, rest = row[1:].split(' ', 1)
    ps, vp = old[int(sid)]
    towns = [r.strip().split('|') for r in rest.split(';')]
    d = np.array([[(lat[p] - float(t[3])) ** 2 + ((lon[p] - float(t[4])) * np.cos(np.radians(lat[p]))) ** 2 for t in towns] for p in ps])
    to = dict(zip(ps, d.argmin(1).tolist()))
    for _ in range(6):
        change = False
        for k in range(len(towns)):
            for g in parts([p for p in ps if to[p] == k])[1:]:
                touch = {}
                for p in g:
                    for q, w in near[p].items():
                        if q in to and to[q] != k:
                            touch[to[q]] = touch.get(to[q], 0) + w
                if touch:                                     # none: an island
                    for p in g:
                        to[p] = max(touch, key=touch.get)
                    moved, change = moved + 1, True
        if not change:
            break
    got = [[p for p in ps if to[p] == k] for k in range(len(towns))]
    for t, g in zip(towns, got):
        if not g:
            print('no province:', sid, t[0])
    keep = [k for k in range(len(towns)) if got[k]]
    keep.sort(key=lambda k: (-sum(vp.get(p, 0) for p in got[k]), -area[got[k]].sum()))
    for i, k in enumerate(keep):
        ja, en, tag = towns[k][:3]
        lines.append(f"{sid if i == 0 else '+'} | {ja} | {en} | {tag} | {' '.join(map(str, got[k]))}")
        count += 1
names = [z.split(' | ')[1] for z in lines]
assert len(set(names)) == len(names), [x for x in names if names.count(x) > 1]
(HERE / 'europe_table.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
sizes = [area[[int(p) for p in z.split(' | ')[4].split()]].sum() for z in lines]
print(count, 'states from', len(SEEDS.strip().splitlines()), '; loose parts joined', moved, '; px min/median', min(sizes), np.median(sizes))
print('smallest:', sorted(zip(map(int, sizes), names))[:12])
