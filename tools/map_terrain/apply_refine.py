"""Apply refine_sea.py's result: provinces, named seas, strait rows and passage rules (run once, 2026-12-31).

usage: apply_refine.py MOD_DIR DEPTH.npy OUT_DIR
Run make_positions.py afterwards.
"""
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import H, W, expand_shift, kind_masks, load_provinces, row2lat, x2lon  # noqa: E402
from reshape_sea import KEEP_REGIONS  # noqa: E402

SHALLOW, DEEP, COPY = 'water_shallow_sea', 'water_deep_ocean', 'copy'
# id: Japanese, English, regions it is taken from, where, naval_terrain ('copy' = like the region it comes from)
SEAS = {
    285: ('カラ海', 'Kara Sea', (252,), lambda x, y: (y < 81.2) & (x < 103) & ((x > 66) | (y < 77) & (x > 55)), SHALLOW),
    286: ('ラプテフ海', 'Laptev Sea', (251, 252), lambda x, y: (x >= 103) & (x < 139) & (y < 79), SHALLOW),
    287: ('東シベリア海', 'East Siberian Sea', (251,), lambda x, y: (x >= 139) & (y < 79), SHALLOW),
    288: ('チュクチ海', 'Chukchi Sea', (251, 256), lambda x, y: (x < -157) & (y < 76), SHALLOW),
    289: ('ボーフォート海', 'Beaufort Sea', (256,), lambda x, y: (x >= -157) & (x < 0) & (y < 76), DEEP),
    290: ('バフィン湾', 'Baffin Bay', (263,), lambda x, y: (x > -79) & (y < 78.3), None),
    291: ('グリーンランド海', 'Greenland Sea', (45,), lambda x, y: (y > 71) & (x < 15), COPY),
    292: ('アンダマン海', 'Andaman Sea', (101,), lambda x, y: x > 93, COPY),
    293: ('アデン湾', 'Gulf of Aden', (100,), lambda x, y: (x > 43.4) & (y < 15), COPY),
    294: ('イオニア海', 'Ionian Sea', (29,), lambda x, y: (x > 15.3) & (x < 22) & (y > 35.4), COPY),
    295: ('ケルト海', 'Celtic Sea', (43,), lambda x, y: (y < 54.9) & (x > -13), SHALLOW),
    296: ('アラスカ湾', 'Gulf of Alaska', (171,), lambda x, y: x < -137, None),
    297: ('西カリブ海', 'Western Caribbean', (53,), lambda x, y: x < -76.5, COPY),
    298: ('南シナ海南部', 'Southern South China Sea', (75,), lambda x, y: y < 11, COPY),
    299: ('アンゴラ海盆', 'Angola Basin', (62,), lambda x, y: y < -7, COPY),
    300: ('アルゼンチン海盆', 'Argentine Basin', (64,), lambda x, y: y > -49, COPY),
    301: ('ソマリ海盆', 'Somali Basin', (60,), lambda x, y: x < 61, COPY),
    302: ('マスカリン海盆', 'Mascarene Basin', (85,), lambda x, y: y > -31, COPY),
}
AI = {'arctic_area': (285, 286, 287, 288, 289), 'indian_ocean_hawaii': (301, 302), 'english_channel_canal': (295,)}
CANALS = {'KORINTH_STRAIT': 7096, 'Irish_CANAL': 6350, 'Canso_Strait': 10244}         # ships pass through this land province
CHANNELS = {'HOKUBEI_CANAL': 14217, 'HOKUBEI_CANAL_2': 14621}                         # sea mouth of the waterway (region 258)
NEW_RULES = {'Kitan_Strait': ('紀淡海峡', 'Kitan Strait', (7113,), 'Akashi_Strait'),
             'Magellan_Strait': ('マゼラン海峡', 'Strait of Magellan', (5215, 14795, 8218), 'Beagle_Strait'),
             'Mamiya_Strait': ('間宮海峡', 'Mamiya Strait', (1742, 7868), 'Tsugaru_Strait')}
BERING = 13614, (8608, 8662)                                                          # ships pass beside the ice (lake 13562) here
# wrong provinces, or ones a new rule takes over: the game allows each province in one rule only
REQUIRED = {'Naruto_Strait': (9965,), 'SOYA_Strait': (4576, 12207), 'Beagle_Strait': (5209, 11009, 5201)}

mod, out = Path(sys.argv[1]), Path(sys.argv[3])
job = json.load(open(out / 'refine.json'))
parent = {int(p): v[0] for p, v in job['new'].items()}
before, defs0, _ = load_provinces(mod)
assert max(defs0) + 1 == min(parent), 'already applied'
assert not set(SEAS) & {int(f.name.split('-')[0]) for f in (mod / 'map/strategicregions').glob('*.txt')}, 'region ids are in use'


def text(f):
    return f.read_bytes().decode('utf-8-sig'), f.read_bytes().startswith(b'\xef\xbb\xbf')


def save(f, t, bom):
    f.write_bytes((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))


# ---------------------------------------------------------------- provinces.bmp and definition.csv
shutil.copyfile(out / 'provinces.bmp', mod / 'map/provinces.bmp')
f = mod / 'map/definition.csv'
t, bom = text(f)
assert t.count('\n') == max(defs0) + 1 and t.endswith('\n') and '\r' not in t
save(f, t + ''.join(f'{p};{v[1]};{v[2]};{v[3]};sea;false;ocean;0\n' for p, v in sorted((int(p), v) for p, v in job['new'].items())), bom)
pid, defs, _ = load_provinces(mod)
assert set(np.unique(pid)) == set(defs) and sorted(defs) == list(range(1, max(defs) + 1))
land, sea, _ = kind_masks(pid, defs)
n = max(defs) + 1
is_sea = np.array([p in defs and defs[p][0] == 'sea' for p in range(n)])
near = defaultdict(Counter)
for a, b in ((pid[:-1], pid[1:]), (pid, np.roll(pid, -1, 1))):
    k = a != b
    for (p, q), c in zip(*np.unique(np.stack([a[k], b[k]], 1), axis=0, return_counts=True)):
        near[int(p)][int(q)] += int(c)
        near[int(q)][int(p)] += int(c)
kind = {p: d[0] for p, d in defs.items()}
t, bom = text(f)
flips = Counter()


def coastal(m):
    v = 'true' if any(kind[q] == 'land' for q in near[int(m[1])]) else 'false'
    flips[int(m[1]) >= min(parent)] += v != m[3]
    return f'{m[1]};{m[2]};sea;{v};'


save(f, re.sub(r'(?m)^(\d+);(\d+;\d+;\d+);sea;(true|false);', coastal, t), bom)
print('provinces', n - 1, '| coast flags set: new', flips[True], 'old', flips[False])

# ---------------------------------------------------------------- regions
files, listed = {}, {}
for f in (mod / 'map/strategicregions').glob('*.txt'):
    t = re.sub(r'#.*', '', text(f)[0])
    r = int(re.search(r'\bid\s*=\s*(\d+)', t)[1])
    files[r], listed[r] = f, [int(p) for p in re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', t)[1].split()]
assert not set(SEAS) & set(files), 'region ids are in use'
reg = np.zeros(n, int)
for r, v in listed.items():
    reg[v] = r
for p, q in parent.items():
    reg[p] = reg[q]
area = np.bincount(pid.ravel(), minlength=n)
shift = expand_shift(np.load(Path(__file__).resolve().parent / 'registration.npy'))
rows = np.bincount(pid.ravel(), (np.arange(H)[:, None] + 0.5 + shift[0]).ravel(), n) / np.maximum(area, 1)
ang = (np.arange(W)[None, :] + 0.5 + shift[1]) / W * 2 * np.pi
cols = np.arctan2(np.bincount(pid.ravel(), np.sin(ang).ravel(), n), np.bincount(pid.ravel(), np.cos(ang).ravel(), n)) / (2 * np.pi) * W % W
lat, lon = row2lat(rows), x2lon(cols)
source, was = {}, reg.copy()
for r, (_, _, src, where, _) in SEAS.items():
    hit = is_sea & np.isin(was, src) & where(lon, lat) & (area > 0)
    reg[hit] = r
    source[r] = Counter(was[hit].tolist()).most_common(1)[0][0]


def parts(r):
    todo, res = {int(p) for p in np.nonzero(reg == r)[0]}, []
    while todo:
        stack, part = [todo.pop()], set()
        while stack:
            p = stack.pop()
            part.add(p)
            more = {q for q in near[p] if q in todo}
            todo -= more
            stack += more
        res.append(part)
    return sorted(res, key=len)


touched = sorted(set(SEAS) | {int(was[p]) for p in np.nonzero(reg != was)[0]})
for _ in range(4):                                                                    # loose pieces join the sea around them
    for r in touched:
        for part in parts(r)[:-1]:
            c = Counter()
            for p in part:
                for q, k in near[p].items():
                    if is_sea[q] and reg[q] != r and reg[q] not in KEEP_REGIONS:
                        c[int(reg[q])] += k
            if c:
                print('piece of', r, 'joins', c.most_common(1)[0][0], sorted(part))
                reg[list(part)] = c.most_common(1)[0][0]
print('still in pieces', {r: [len(v) for v in parts(r)] for r in touched if len(parts(r)) > 1})
elev = np.load(sys.argv[2], mmap_mode='r')
for r in sorted(set(SEAS) | set(files)):
    want = np.nonzero(reg == r)[0].tolist()
    if r in SEAS:
        ja, en, _, _, nt = SEAS[r]
        t, bom = text(files[source[r]])
        t = re.sub(r'\bid\s*=\s*\d+', f'id={r}', t, count=1)
        t = re.sub(r'STRATEGICREGION_\d+', f'STRATEGICREGION_{r}', t)
        if nt != COPY:
            t = re.sub(r'\n[ \t]*naval_terrain\s*=\s*\w+[^\n]*', '', t)
            if nt:
                i = re.search(r'\bprovinces\s*=\s*\{[^}]*\}', t).end()
                t = t[:i] + f'\n\tnaval_terrain={nt}' + t[i:]
        files[r] = mod / f'map/strategicregions/{r}-{en}.txt'
        d = -np.asarray(elev[reg[pid] == r])
        print(r, ja, 'provinces', len(want), 'from', source[r], 'depth 10/50/90 %', np.percentile(d, [10, 50, 90]).astype(int),
              re.findall(r'naval_terrain\s*=\s*(\w+)', t), 'lat', round(lat[want].min()), round(lat[want].max()))
    elif set(want) != set(listed[r]):
        t, bom = text(files[r])
    else:
        continue
    m = re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', t)
    nl = '\r\n' if '\r\n' in t else '\n'
    body = nl.join('\t\t' + ' '.join(map(str, want[i:i + 16])) for i in range(0, len(want), 16))
    save(files[r], t[:m.start(1)] + nl + body + nl + '\t' + t[m.end(1):], bom)
for lang, k in (('japanese', 0), ('english', 1)):
    f = mod / f'localisation/{lang}/replace/bakasekai/BSM_strategic_region_l_{lang}.yml'
    t, bom = text(f)
    for r, v in SEAS.items():
        t, c = re.subn(rf'(?m)^( STRATEGICREGION_{r}:\d* )"[^"]*"', lambda m: f'{m[1]}"{v[k]}"', t)
        if not c:
            t = t.rstrip('\n') + f'\n STRATEGICREGION_{r}:0 "{v[k]}"\n'
    save(f, t, bom)
f = mod / 'common/ai_areas/default.txt'
t, bom = text(f)
for a, ids in AI.items():
    t, c = re.subn(rf'(\b{a}\s*=\s*\{{[^{{}}]*strategic_regions\s*=\s*\{{[^}}]*?)(\s*\}})',
                   lambda m: m[1] + ''.join(f'\n            {r} # {SEAS[r][1]} ({SEAS[r][0]})' for r in ids) + m[2], t, count=1)
    assert c == 1, a
save(f, t, bom)

# ---------------------------------------------------------------- weather positions
f = mod / 'map/weatherpositions.txt'
t, bom = text(f)
nl, zone, done, res = '\r\n' if '\r\n' in t else '\n', reg[pid], set(), []


def middle(r):
    e = nd.distance_transform_edt(np.pad(zone == r, 1))
    y, x = np.unravel_index(int(np.argmax(e)), e.shape)
    return x - 0.5, H - (y - 0.5)


for ln in t.splitlines():
    m = re.match(r'(\d+):(\d+);([\d.]+);([\d.]+);([\d.]+);(\w+)$', ln.strip())
    if m and int(m[1]) in touched and zone[min(max(int(H - float(m[5])), 0), H - 1), int(float(m[3])) % W] != int(m[1]):
        x, z = middle(int(m[1]))
        ln = f'{m[1]}:{m[2]};{x:.2f};{m[4]};{z:.2f};{m[6]}'
        done.add(int(m[1]))
    res.append(ln)
for r in SEAS:
    x, z = middle(r)
    res.append(f'{r}:1;{x:.2f};9.90;{z:.2f};small')
save(f, nl.join(res) + nl, bom)
print('weather positions moved', sorted(done))

# ---------------------------------------------------------------- adjacencies: crossing water, strait rows
f = mod / 'map/adjacencies.csv'
t, bom = text(f)
nl = '\r\n' if '\r\n' in t else '\n'
lines, moved = t.split(nl), []
old_near = defaultdict(set)
for a, b in ((before[:-1], before[1:]), (before, np.roll(before, -1, 1))):
    k = a != b
    for p, q in np.unique(np.stack([a[k], b[k]], 1), axis=0):
        old_near[int(p)].add(int(q))
        old_near[int(q)].add(int(p))
for i, ln in enumerate(lines):
    v = ln.split(';')
    if len(v) > 8 and v[2] == 'sea' and all(s.isdigit() for s in (v[0], v[1], v[3])):
        a, b, th = int(v[0]), int(v[1]), int(v[3])
        ok = th in near[a] and th in near[b]
        if not ok and th in old_near[a] and th in old_near[b]:                        # the split took the crossing away from it
            both = [q for q in near[a] if q in near[b] and is_sea[q]]
            fam = [p for p in [th, *parent] if p == th or parent[p] == th]
            pick = max(both, key=lambda q: min(near[a][q], near[b][q])) if both else max(fam, key=lambda q: (q in near[a]) + (q in near[b]))
            moved.append((a, b, th, pick, bool(both)))
            v[3] = str(pick)
            lines[i] = ';'.join(v)
end = next(i for i, ln in enumerate(lines) if ln.startswith('-1;-1'))
gate = {k: [tuple(e) for e in v] for k, v in job['rules'].items()}
for k, p in CHANNELS.items():
    gate[k] = [(p, q) for q in near[p] if is_sea[q] and reg[q] != 258]
gate['Bering_Strait'] = [(BERING[0], q) for q in BERING[1] if q in near[BERING[0]]]
add = [f'{a};{b};;-1;-1;-1;-1;-1;{k};{k}' for k, v in gate.items() for a, b in v]
for k, p in CANALS.items():
    s = sorted((q for q in near[p] if is_sea[q]), key=lambda q: -near[p][q])
    far = [q for q in s[1:] if q not in near[s[0]]] or s[1:]
    if not far:
        print('NO CANAL', k, 'only one coast', {q: near[p][q] for q in s})
        continue
    add.append(f'{s[0]};{far[0]};sea;{p};-1;-1;-1;-1;{k};{k}')
    print('canal', k, add[-1], 'coasts', {q: near[p][q] for q in s})
save(f, nl.join(lines[:end] + add + lines[end:]), bom)
print('rows added', len(add), '| crossings moved to another sea province', moved)

# ---------------------------------------------------------------- passage rules
f = mod / 'map/adjacency_rules.txt'
t, bom = text(f)
nl = '\r\n' if '\r\n' in t else '\n'


def block(k):
    m = re.search(rf'(?m)^adjacency_rule\s*=\s*\{{\s*name\s*=\s*"{k}"', t)
    i = d = 0
    for i in range(m.start(), len(t)):
        d += (t[i] == '{') - (t[i] == '}')
        if t[i] == '}' and d == 0:
            return m.start(), i + 1


icons = Counter(int(i) for i in re.findall(r'\bicon\s*=\s*(\d+)', re.sub(r'#.*', '', t)))


def change(b, k, need=None):
    if k not in NEW_RULES:
        icons[int(re.search(r'\bicon\s*=\s*(\d+)', b)[1])] -= 1
    icon = min({p for e in gate[k] for p in e}, key=lambda p: (icons[p] > 0, area[p])) if k in gate else CANALS[k]
    icon = need[0] if icons[icon] > 0 and need else icon
    icons[icon] += 1
    b = re.sub(r'\bicon\s*=\s*\d+', f'icon = {icon}', b, count=1)
    if need:
        b = re.sub(r'(required_provinces\s*=\s*\{)[^}]*\}', lambda m: m[1] + ''.join(f'{nl}\t\t{p}' for p in need) + f'{nl}\t}}', b, count=1)
    return b


for k in [*gate, *CANALS]:
    if k not in NEW_RULES:
        i, j = block(k)
        t = t[:i] + change(t[i:j], k, REQUIRED.get(k)) + t[j:]
for k, (_, _, need, like) in NEW_RULES.items():
    i, j = block(like)
    t = t.rstrip() + nl + change(t[i:j].replace(f'"{like}"', f'"{k}"'), k, need) + nl
save(f, t, bom)
for lang, c in (('japanese', 0), ('english', 1)):
    f = mod / f'localisation/{lang}/replace/bakasekai/BSM_adjacency_rules_l_{lang}.yml'
    t, bom = text(f)
    save(f, t.rstrip() + '\n' + ''.join(f'{k}: "{v[c]}"\n' for k, v in NEW_RULES.items()), bom)
