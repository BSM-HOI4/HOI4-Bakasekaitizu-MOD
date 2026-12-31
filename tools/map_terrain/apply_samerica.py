"""Write the states of South America after reshape_samerica.py (run once, 2026-12-31).

usage: apply_samerica.py MOD_DIR OUT_DIR      MOD_DIR still holds the old provinces.bmp; OUT_DIR is that of reshape_samerica.py
Copies provinces.bmp and definition.csv, moves victory points and ports with their province, shares manpower out by area,
and writes state files, strategic regions, names (BSM_split_state_l_*.yml) and tools/state_split/states.json.
Factories, resources, air bases and cores stay with the old state ids, so their totals do not change.
"""
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geo import load_provinces  # noqa: E402
from samerica_states import FIRST_NEW, STATES  # noqa: E402

MOD, OUT = Path(sys.argv[1]), Path(sys.argv[2])
plan = {int(k): v for k, v in json.load(open(OUT / 'samerica.json')).items()}
rows, n = {}, FIRST_NEW
for ln in STATES.strip().splitlines():
    f = [x.strip() for x in ln.split('|')]
    i = n if f[0] == '+' else int(f[0])
    n += f[0] == '+'
    rows[i] = dict(ja=f[1], en=f[2], owner=f[3], region=int(f[4]))
assert set(rows) == set(plan), set(rows) ^ set(plan)
pid, defs, states = load_provinces(MOD)
assert not any(i in states for i in rows if i >= FIRST_NEW), 'already applied'
old_of = {p: i for i in rows if i in states for p in states[i]}
new_of = {p: i for i, v in plan.items() for p in v}
assert set(old_of) == set(new_of)

files, text = {}, {}
for f in (MOD / 'history/states').glob('*.txt'):
    t = f.read_bytes().decode('utf-8-sig')
    i = int(re.search(r'\bid\s*=\s*(\d+)', t)[1])
    if i in rows:
        files[i], text[i] = f, t

# ---------------------------------------------------------------- victory points and province buildings leave their old state
vp, site = {}, {}
for i, t in text.items():
    def out_vp(m):
        vp[int(m[1])] = m[2]
        return ''
    t = re.sub(r'\n[ \t]*victory_points\s*=\s*\{\s*(\d+)\s+(\d+)\s*\}', out_vp, t)

    def out_site(m):
        site[int(m[1])] = ' '.join(m[2].split())
        return ''
    text[i] = re.sub(r'\n[ \t]*(\d+)\s*=\s*\{([^{}]*)\}', out_site, t)
assert set(vp) | set(site) <= set(new_of)

# ---------------------------------------------------------------- manpower by area, 25 px extra for a victory point
load = defaultdict(float)
new = load_provinces(OUT.parent / 'sa_mod')[0] if (OUT.parent / 'sa_mod').exists() else None
assert new is not None, 'OUT_DIR/../sa_mod must be a copy of MOD_DIR with the new provinces.bmp and definition.csv'
top = max(defs) + 1
lut_old, lut_new = np.zeros(top, int), np.zeros(top, int)
for p in new_of:
    lut_old[p], lut_new[p] = old_of[p], new_of[p]
m = lut_old[pid] > 0
pair = Counter(zip(lut_old[pid][m].tolist(), lut_new[new][m].tolist()))
for p, v in vp.items():
    pair[old_of[p], new_of[p]] += 25 * int(v)
people = {i: int(re.search(r'\bmanpower\s*=\s*(\d+)', t)[1]) for i, t in text.items()}
for (a, b), k in pair.items():
    load[b] += people[a] * k / sum(v for (x, _), v in pair.items() if x == a)
load = {i: max(1, round(v)) for i, v in load.items()}
source = {i: max((k, a) for (a, b), k in pair.items() if b == i)[1] for i in rows}

for i, r in rows.items():
    src = text[source[i]]
    if i not in text:
        infra = re.search(r'\binfrastructure\s*=\s*(\d+)', src)
        poor = re.search(r'state_category\s*=\s*"?(\w+)', src)[1] == 'pastoral'
        text[i] = (f'state = {{\n\tid = {i}\n\tname = "STATE_{i}"\n\tmanpower = 0\n\tstate_category = {"pastoral" if poor else "rural"}\n'
                   f'\thistory = {{\n\t\towner = {r["owner"]}\n\t\tbuildings = {{\n\t\t\tinfrastructure = {infra[1] if infra else 1}\n\t\t}}\n'
                   f'\t\tadd_core_of = {r["owner"]}\n\t}}\n\tprovinces = {{\n\t}}\n\tlocal_supplies = 0.0\n}}\n')
        files[i] = MOD / 'history/states' / f"{i}-{r['en'].encode('ascii', 'ignore').decode()}.txt"
    t = text[i]
    assert re.search(r'\bowner\s*=\s*(\w+)', t)[1] == r['owner'], i
    b = ''.join(f'\n\t\t\t{p} = {{ {v} }}' for p, v in site.items() if new_of[p] == i)
    if b:
        t, k = re.subn(r'(\bbuildings\s*=\s*\{[^\n]*)', lambda q: q[1] + b, t, count=1)
        assert k, ('no buildings block', i)
    b = ''.join(f'\n\t\tvictory_points = {{ {p} {v} }}' for p, v in vp.items() if new_of[p] == i)
    t = re.sub(r'(\bowner\s*=\s*\w+)', lambda q: q[1] + b, t, count=1)
    t = re.sub(r'\bmanpower(\s*=\s*)\d+', lambda q: f'manpower{q[1]}{load[i]}', t, count=1)
    t, k = re.subn(r'\bprovinces(\s*=\s*)\{[^}]*\}', lambda q: f'provinces{q[1]}{{\n\t\t' + ' '.join(map(str, sorted(plan[i]))) + '\n\t}', t)
    assert k == 1, i
    files[i].write_bytes(t.encode('utf-8'))

# ---------------------------------------------------------------- strategic regions
want = defaultdict(set)
for i, r in rows.items():
    want[r['region']] |= set(plan[i])
for f in (MOD / 'map/strategicregions').glob('*.txt'):
    t = f.read_bytes().decode('utf-8-sig')
    i = int(re.search(r'\bid\s*=\s*(\d+)', t)[1])
    q = re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', t)
    have = [int(x) for x in q[1].split()]
    now = sorted((set(have) - set(new_of)) | want.pop(i, set()))
    if set(now) != set(have):
        f.write_bytes((t[:q.start(1)] + '\n\t\t' + ' '.join(map(str, now)) + '\n\t' + t[q.end(1):]).encode('utf-8'))
        print('region', f.name, len(have), '->', len(now))
assert not want

# ---------------------------------------------------------------- names, states.json, map
for lang, key in (('japanese', 'ja'), ('english', 'en')):
    d = MOD / f'localisation/{lang}/replace/bakasekai'
    for f in d.glob('BSM_*state_l_*.yml'):
        t = f.read_text(encoding='utf-8-sig')
        u = re.sub(r'(?m)^\s*STATE_(\d+):.*\n', lambda q: '' if int(q[1]) in rows else q[0], t)
        if 'BSM_split_state_l' in f.name:
            u += ''.join(f'STATE_{i}: "{rows[i][key]}"\n' for i in sorted(rows))
        if u != t:
            f.write_text(u, encoding='utf-8-sig')
js = HERE.parent / 'state_split/states.json'
old = [s for s in json.load(open(js)) if s['id'] not in rows]
old += [dict(id=i, ja=r['ja'], en=r['en'], tag=None, owner=r['owner'], new=i >= FIRST_NEW, provs=sorted(plan[i])) for i, r in sorted(rows.items())]
json.dump(old, open(js, 'w'), ensure_ascii=False, indent=0)
for f in ('provinces.bmp', 'definition.csv'):
    shutil.copy(OUT / f, MOD / 'map' / f)
print('states', len(rows), 'new', sum(i >= FIRST_NEW for i in rows), '| manpower', sum(people.values()), '->', sum(load.values()))
print('victory points moved', {p: (old_of[p], new_of[p]) for p in vp if old_of[p] != new_of[p]})
print('ports moved', {p: (old_of[p], new_of[p]) for p in site if old_of[p] != new_of[p]})
