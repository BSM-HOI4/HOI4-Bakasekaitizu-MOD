"""Split the huge northern and Antarctic states by north_table.txt.  Run once.

usage: split_north.py MOD
Province 13532 (northern Baffin Island) is cut in two first, so that no state is left with a single province.  People
and building slots are shared out by area and victory points; ports and victory points follow their
province.  The old id stays with the best victory point and keeps resources and factories.  Afterwards run make_state_weights.py, make_owner_names.py,
state_balance/apply_victory_points.py and map_terrain/make_positions.py.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'map_terrain'))
from geo import load_provinces, pix, read_bmp, write_bmp  # noqa: E402

MOD = Path(sys.argv[1])
CUT = 13532
SLOTS = [('enclave', 1), ('rural', 2), ('pastoral_town', 3), ('town', 4), ('medium_towm', 5), ('large_town', 6), ('city', 7)]
WORTH = dict(SLOTS, pastoral=2, wasteland=1)
VP = re.compile(r'[ \t]*victory_points\s*=\s*\{\s*(\d+)\s+([\d.]+)\s*\}[ \t]*\n?')
SITE = re.compile(r'[ \t]*\b(\d+)\s*=\s*\{([^{}]*)\}[ \t]*\n?')


def shares(total, w):
    """integers that add up to total, in proportion to w"""
    x = total * np.array(w, float) / sum(w)
    n = np.floor(x).astype(int)
    n[np.argsort(-(x - n), kind='stable')[:round(total) - n.sum()]] += 1
    return n.tolist()


pid, defs, states = load_provinces(MOD)
NEW = max(defs) + 1
assert 1738 not in states, 'already split'

# ---------------------------------------------------------------- one province more
m = pid == CUT
yx = np.argwhere(m)
wave = nd.gaussian_filter(np.random.default_rng(7).normal(size=pid.shape[0]), 5) * 40
key = yx[:, 1] + 0.25 * yx[:, 0] + wave[yx[:, 0]]
east = np.zeros_like(m)
east[tuple(yx[key > np.median(key)].T)] = True
for part, other in ((east, True), (m & ~east, False)):        # crumbs go to the other side, except real islands
    lab, n = nd.label(part)
    size = np.bincount(lab.ravel())
    size[0] = 0
    for k in range(1, n + 1):
        if k != size.argmax() and (nd.binary_dilation(lab == k) & m & (east != other)).any():
            east[lab == k] = not other
info = read_bmp(MOD / 'map/provinces.bmp')
px = pix(info).copy()
used = {tuple(int(v) for v in l.split(';')[1:4]) for l in (MOD / 'map/definition.csv').read_text().splitlines() if l[:1].isdigit()}
rgb = next(c for c in ((37 + 7 * i % 200, 201 - 3 * i % 150, 90 + i % 100) for i in range(500)) if c not in used)
px[east] = rgb[::-1]
write_bmp(MOD / 'map/provinces.bmp', info, px)
f = MOD / 'map/definition.csv'
t = f.read_bytes().decode('utf-8')
row = next(l for l in t.splitlines() if l.startswith(f'{CUT};')).split(';')
f.write_bytes((t.rstrip('\r\n') + '\n' + ';'.join([str(NEW), *map(str, rgb), *row[4:]]) + '\n').encode('utf-8'))
for f in (MOD / 'map/strategicregions').glob('*.txt'):
    t = f.read_bytes().decode('utf-8')
    if re.search(rf'\b{CUT}\b', t):
        f.write_bytes(re.sub(rf'\b{CUT}\b', f'{CUT} {NEW}', t, count=1).encode('utf-8'))
pid[east] = NEW
area = np.bincount(pid.ravel())
print('province', CUT, '->', area[CUT], '+', NEW, area[NEW])

# ---------------------------------------------------------------- the plan
plan, old = {}, None
top = max(states)
for l in (HERE / 'north_table.txt').read_text(encoding='utf-8').splitlines():
    if l[0] == '#':
        continue
    i, ja, en, vp, prov = (x.strip() for x in l.split('|'))
    if i == '+':
        top += 1
        i = top
    else:
        i = old = int(i)
        states[old] = states[old] + [NEW] * (CUT in states[old])
    plan.setdefault(old, []).append(dict(id=i, ja=ja, en=en, vp=None if vp == '-' else vp.replace('NEW', str(NEW)).split(', '),
                                         provs=prov if prov == '*' else [int(x) for x in prov.replace('NEW', str(NEW)).split()]))

text = {}
for f in (MOD / 'history/states').glob('*.txt'):
    t = f.read_bytes().decode('utf-8')
    i = int(re.search(r'\bid\s*=\s*(\d+)', re.sub(r'#[^\n]*', '', t))[1])
    if i in plan:
        text[i] = f, re.sub(r'[ \t]*#[^\n]*', '', t)

names, js = {}, json.load(open(HERE / 'states.json'))
towns = []
for o, parts in plan.items():
    for r in parts:
        if r['provs'] == '*':
            r['provs'] = sorted(set(states[o]) - {p for q in parts if q is not r for p in q['provs']})
    assert sorted(p for r in parts for p in r['provs']) == sorted(states[o]), o
    f, t = text[o]
    vps = {int(p): v for p, v in VP.findall(t)}
    t = VP.sub('', t)
    b = re.search(r'\bbuildings\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}', t)
    sites = {int(p): ' '.join(v.split()) for p, v in SITE.findall(b[1])}
    plain = dict(re.findall(r'(\w+)\s*=\s*(\d+)', SITE.sub('', b[1])))
    res = dict(re.findall(r'(\w+)\s*=\s*([\d.]+)', re.search(r'\bresources\s*=\s*\{([^}]*)\}', t)[1]))
    cats = re.findall(r'state_category\s*=\s*"?(\w+)', t)      # Alaska has two; the lines are kept as they are
    cat = cats[-1]
    owner = re.search(r'\bowner\s*=\s*(\w+)', t)[1]
    cores = re.findall(r'add_core_of\s*=\s*(\w+)', t)
    w = [sum(int(area[p]) + 25 * float(vps.get(p, 0)) for p in r['provs']) for r in parts]
    people = shares(int(float(re.search(r'\bmanpower\s*=\s*([\d.]+)', t)[1])), w)
    slots = shares(WORTH[cat], w)
    for n, r in enumerate(parts):
        first = r['id'] == o
        need = sum(int(plain.get(k, 0)) for k in ('arms_factory', 'industrial_complex', 'dockyard', 'fuel_silo', 'synthetic_refinery')) if first else 0
        c = 'wasteland' if cat == 'wasteland' else cat if WORTH[cat] <= 2 and first else next(c for c, s in SLOTS if s >= max(1, need, slots[n]))
        have = [(k, plain[k]) for k in plain if first or k == 'infrastructure']
        lines = [f'\t\t\t{k} = {v}' for k, v in have] + [f'\t\t\t{p} = {{ {sites[p]} }}' for p in r['provs'] if p in sites]
        mine = [(p, vps[p]) for p in r['provs'] if p in vps]
        if r['vp']:
            ja, en, p, v = r['vp']
            assert int(p) in r['provs'], r
            towns.append(f'{p}|{ja}|{en}')
            mine.append((int(p), v))
        vars_ = re.findall(r'set_variable\s*=\s*\{[^}]*\}', t) if first else []
        extra = [f'\tbuildings_max_level_factor = {x}' for x in re.findall(r'buildings_max_level_factor\s*=\s*([\d.]+)', t)]
        out = ['state = {', f'\tid = {r["id"]}', f'\tname = "STATE_{r["id"]}"', f'\tmanpower = {people[n]}', '\tresources = {',
               *(f'\t\t{k} = {v}' for k, v in res.items() if first), '\t}', *extra, *(f'\tstate_category = {x}' for x in (cats if first and len(cats) > 1 else [c])), '\thistory = {',
               f'\t\towner = {owner}', *(f'\t\tvictory_points = {{\n\t\t\t{p}\n\t\t\t{v}\n\t\t}}' for p, v in mine),
               '\t\tbuildings = {', *lines, '\t\t}', *(f'\t\tadd_core_of = {x}' for x in dict.fromkeys(cores)),
               *(f'\t\t{x}' for x in vars_), '\t}', '\tprovinces = {', '\t\t' + ' '.join(map(str, r['provs'])), '\t}',
               '\tlocal_supplies = 0.0', '}', '']
        (f if first else f.with_name(f"{r['id']}-{r['en'].encode('ascii', 'ignore').decode()}.txt")).write_text('\n'.join(out), encoding='utf-8')
        if r['ja'] != '=':
            names[r['id']] = r
        js = [s for s in js if s['id'] != r['id']]
        js.append(dict(id=r['id'], ja=r['ja'], en=r['en'], tag=None, owner=owner, new=not first, provs=r['provs']))
    print(o, len(parts), cat, slots, people)

for lang, k in (('japanese', 'ja'), ('english', 'en')):
    known = {}
    for f in (MOD / f'localisation/{lang}/replace/bakasekai').glob('BSM_*state_l_*.yml'):
        t = f.read_text(encoding='utf-8-sig')
        known.update((int(a), b) for a, b in re.findall(r'(?m)^\s*STATE_(\d+):\d*\s*"([^"]*)"', t))
        u = re.sub(r'(?m)^\s*STATE_(\d+):.*\n', lambda q: '' if int(q[1]) in names else q[0], t)
        if 'BSM_split_state_l' in f.name:
            u += ''.join(f'STATE_{i}: "{r[k]}"\n' for i, r in sorted(names.items()))
        if u != t:
            f.write_text(u, encoding='utf-8-sig')
    for s in js:
        if s[k] == '=':
            s[k] = known[s['id']]
json.dump(js, open(HERE / 'states.json', 'w'), ensure_ascii=False, indent=0)
f = HERE.parent / 'state_balance/victory_point_names.txt'
f.write_text(f.read_text(encoding='utf-8') + '# northern states\n' + '\n'.join(towns) + '\n', encoding='utf-8')
print('states up to', top, '| new', {r['id']: r['ja'] for v in plan.values() for r in v[1:]})
