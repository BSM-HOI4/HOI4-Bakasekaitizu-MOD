"""Apply reshape_sea.py's result and set the sea terrain (run once, 2026-12-31).

usage: apply_sea.py MOD_DIR OUT_DIR
Provinces and region lists come from OUT_DIR. naval_terrain keeps the base game's value wherever the region is the same water;
only regions that BSM added, moved or mislabelled are set here, by real depth. terrain.bmp follows the base game's rule: land
textures reach about 3 px into the sea, everything beyond is sea (15). Run make_positions.py afterwards.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, kind_masks, load_provinces, pix, read_bmp, write_bmp  # noqa: E402

DEEP, SHALLOW, FJORD = 'water_deep_ocean', 'water_shallow_sea', 'water_fjords'
TERRAIN = {
    18: DEEP, 96: DEEP, 177: DEEP, 232: DEEP, 256: DEEP,      # 3000-5700 m
    242: DEEP, 243: DEEP, 244: DEEP, 245: DEEP,               # open Southern Ocean, about 4000 m
    231: SHALLOW, 279: SHALLOW, 284: SHALLOW, 166: SHALLOW, 272: SHALLOW,      # Bohai 19 m, Azov 9 m, Patagonian shelf, Hudson Bay 96 m
    15: FJORD, 277: FJORD,                                    # Seto Inland Sea, Strait of Magellan
    281: None,                                                # Alboran Sea: like the rest of the western Mediterranean
}
NEW = {284: ('Argentine Sea', 'アルゼンチン海', 'Argentine Sea', 64)}      # id: file name, names, region whose weather it copies
REACH = 3

mod, out = Path(sys.argv[1]), Path(sys.argv[2])
sea_of = {int(k): v for k, v in json.load(open(out / 'sea_regions.json')).items()}
files = {}
for f in (mod / 'map/strategicregions').glob('*.txt'):
    files[int(re.search(r'\bid\s*=\s*(\d+)', f.read_text(encoding='utf-8-sig', errors='replace'))[1])] = f
assert not set(NEW) & set(files), 'already applied'
pid0, defs, _ = load_provinces(mod)
is_sea = {p for p, d in defs.items() if d[0] == 'sea'}

# ---------------------------------------------------------------- region files
for r, (name, _, _, src) in NEW.items():
    t = files[src].read_text(encoding='utf-8-sig')
    t = re.sub(r'\bid\s*=\s*\d+', f'id={r}', t, count=1).replace(f'STRATEGICREGION_{src}', f'STRATEGICREGION_{r}')
    files[r] = mod / f'map/strategicregions/{r}-{name}.txt'
    files[r].write_text(re.sub(r'(\bprovinces\s*=\s*\{)[^}]*\}', r'\1 }', t, count=1), encoding='utf-8')
changed = []
for r, f in sorted(files.items()):
    raw = f.read_text(encoding='utf-8-sig')
    bom = f.read_bytes().startswith(b'\xef\xbb\xbf')
    t = raw
    m = re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', t)
    old = [int(p) for p in re.sub(r'#.*', '', m[1]).split()]
    want = [p for p in old if p not in is_sea] + sea_of.get(r, [])
    if set(want) != set(old):
        want = sorted(want)
        body = '\n'.join('\t\t' + ' '.join(map(str, want[i:i + 16])) for i in range(0, len(want), 16))
        t = t[:m.start(1)] + '\n' + body + '\n\t' + t[m.end(1):]
    now = re.search(r'\n[ \t]*naval_terrain\s*=\s*(\w+)[^\n]*', t)
    aim = TERRAIN[r] if r in TERRAIN else (now[1] if now and r in sea_of else None)
    if aim != (now[1] if now else None):
        changed.append((r, now[1] if now else None, aim))
        if now:
            t = t[:now.start()] + t[now.end():]
        if aim:
            i = re.search(r'\bprovinces\s*=\s*\{[^}]*\}', t).end()
            t = t[:i] + f'\n\tnaval_terrain={aim}' + t[i:]
    if t != raw:
        f.write_text(t, encoding='utf-8-sig' if bom else 'utf-8')
print('naval_terrain', changed)

# ---------------------------------------------------------------- names
for lang, k in (('japanese', 1), ('english', 2)):
    f = mod / f'localisation/{lang}/replace/bakasekai/BSM_strategic_region_l_{lang}.yml'
    t = f.read_text(encoding='utf-8-sig')
    for r, v in NEW.items():
        t, c = re.subn(rf'(?m)^( STRATEGICREGION_{r}:\d* )"[^"]*"', lambda m: f'{m[1]}"{v[k]}"', t)
        assert c == 1
    f.write_text(t, encoding='utf-8-sig')

# ---------------------------------------------------------------- provinces, their coast flag and terrain
(mod / 'map/provinces.bmp').write_bytes((out / 'provinces.bmp').read_bytes())
f = mod / 'map/definition.csv'
raw = f.read_bytes().decode('utf-8')
assert raw.count('\n8913;121;4;244;sea;true;plains;0') == 1
f.write_bytes(raw.replace('\n8913;121;4;244;sea;true;plains;0', '\n8913;121;4;244;sea;true;ocean;0').encode('utf-8'))
pid, defs, _ = load_provinces(mod)
land, sea, _ = kind_masks(pid, defs)
touch = np.zeros(pid.shape, bool)
for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
    q = np.roll(land, d, ax)
    if ax == 0:
        q[0 if d == 1 else -1] = False
    touch |= q
coast = set(np.unique(pid[touch & sea]).tolist())
flips = 0


def flag(m):
    global flips
    v = 'true' if int(m[1]) in coast else 'false'
    flips += v != m[3]
    return f'{m[1]};{m[2]};sea;{v};'


raw = f.read_bytes().decode('utf-8')
f.write_bytes(re.sub(r'(?m)^(\d+);(\d+;\d+;\d+);sea;(true|false);', flag, raw).encode('utf-8'))

# ---------------------------------------------------------------- texture under the sea
reg = np.zeros(pid.max() + 1, int)
for r, v in sea_of.items():
    reg[v] = r
river = {r for r, f in files.items() if 'naval_terrain=large_river' in f.read_text(encoding='utf-8-sig').replace(' ', '')}
info = read_bmp(mod / 'map/terrain.bmp')
ter = pix(info)
good = land & (ter != 15)
d, i = nd.distance_transform_edt(~good, return_indices=True)
far = nd.distance_transform_edt(~land)
new = np.where(sea, np.where((far <= REACH + 0.7) & (d <= REACH + 3), ter[tuple(i)], 15), ter).astype(np.uint8)
stay = sea & np.isin(reg[pid], list(river))
new[stay] = ter[stay]
print('terrain.bmp', int((new != ter).sum()), 'px | sea with a land texture', int((sea & (ter != 15)).sum()), '->', int((sea & (new != 15)).sum()))
write_bmp(mod / 'map/terrain.bmp', info, new)

# ---------------------------------------------------------------- weather positions
full = np.zeros(pid.max() + 1, int)
for r, f in files.items():
    full[[int(p) for p in re.sub(r'#.*', '', re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', f.read_text(encoding='utf-8-sig'))[1]).split()]] = r
zone = full[pid]
f = mod / 'map/weatherpositions.txt'
raw = f.read_bytes().decode('utf-8')
nl = '\r\n' if '\r\n' in raw else '\n'
rows, seen, moved = [], set(), 0


def middle(r):
    k = np.pad(zone == r, 1)
    e = nd.distance_transform_edt(k)
    y, x = np.unravel_index(int(np.argmax(e)), e.shape)
    return x - 0.5, H - (y - 0.5)


for ln in raw.splitlines():
    m = re.match(r'(\d+):(\d+);([\d.]+);([\d.]+);([\d.]+);(\w+)$', ln.strip())
    if not m:
        rows.append(ln)
        continue
    r = int(m[1])
    x, z = float(m[3]), float(m[5])
    seen.add(r)
    if r in sea_of and zone[min(max(int(H - z), 0), H - 1), int(x) % pid.shape[1]] != r:
        x, z = middle(r)
        moved += 1
        ln = f'{r}:{m[2]};{x:.2f};{m[4]};{z:.2f};{m[6]}'
    rows.append(ln)
for r in NEW:
    if r not in seen:
        x, z = middle(r)
        rows.append(f'{r}:1;{x:.2f};9.90;{z:.2f};small')
f.write_bytes((nl.join(rows) + nl).encode('utf-8'))
print('coast flags changed', flips, '| weather positions moved', moved, '| sea regions', len(sea_of))
