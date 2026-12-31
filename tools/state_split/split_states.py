"""Split history/states files by hre_table.py and korea_states.json (written by split_korea.py).

usage: split_states.py MOD_DIR
Manpower, resources, factories and building slots of an old state are shared out by area and victory points, so the
totals stay. Ports, bunkers and victory points follow their province. New states get the ids after the highest one.
Also writes the state names (localisation/*/replace/bakasekai/BSM_split_state_l_*.yml) and states.json here.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'map_terrain')]
from geo import load_provinces  # noqa: E402
from hre_table import rows  # noqa: E402

KOREA = {'京畿道': ('Gyeonggi', 525), '平安南道': ('South Pyongan', 527), '忠清北道': ('North Chungcheong', None),
         '忠清南道': ('South Chungcheong', None), '全羅北道': ('North Jeolla', None), '全羅南道': ('South Jeolla', None),
         '慶尚北道': ('North Gyeongsang', None), '慶尚南道': ('South Gyeongsang', None), '江原道': ('Gangwon', None),
         '黄海道': ('Hwanghae', None), '平安北道': ('North Pyongan', None), '咸鏡南道': ('South Hamgyong', None),
         '咸鏡北道': ('North Hamgyong', None)}
SLOTS = [('enclave', 1), ('rural', 2), ('pastoral_town', 3), ('town', 4), ('medium_towm', 5), ('large_town', 6), ('city', 7),
         ('medium_city', 8), ('large_city', 10), ('sp_large_city', 12), ('metropolis', 14), ('sp_metropolis', 16),
         ('megalopolis', 18)]
SHARED = ('arms_factory', 'industrial_complex')               # shared out; other state buildings stay with the old id
CATEGORY = dict(SLOTS, wasteland=1, pastoral=2, small_island=1, medium_island=3, large_island=3, tiny_island=0, sp_megalopolis=22)
mod = Path(sys.argv[1])
pid, defs, states = load_provinces(mod)
area = np.bincount(pid.ravel(), minlength=max(defs) + 1)


def tree(t):
    """HOI4 script -> list of (key, value) with value a string, or a list for a block; bare words get key None"""
    tok = re.findall(r'"[^"]*"|[{}=<>]|[^\s{}=<>]+', re.sub(r'#[^\n]*', '', t))

    def block(i):
        out = []
        while i < len(tok) and tok[i] != '}':
            if i + 1 < len(tok) and tok[i + 1] == '=':
                if tok[i + 2] == '{':
                    v, j = block(i + 3)
                else:
                    v, j = tok[i + 2], i + 2
                out.append((tok[i], v))
                i = j + 1
            else:
                out.append((None, tok[i]))
                i += 1
        return out, i
    return block(0)[0]


def get(b, k, d=None):
    return next((v for key, v in b if key == k), d)


def shares(total, w):
    """integers that add up to total, in proportion to w"""
    w = np.array(w, float)
    x = total * w / w.sum()
    n = np.floor(x).astype(int)
    n[np.argsort(-(x - n), kind='stable')[:int(round(total)) - n.sum()]] += 1
    return n.tolist()


files, info = {}, {}
for f in (mod / 'history/states').glob('*.txt'):
    t = f.read_text(encoding='utf-8-sig')
    s = get(tree(t), 'state')
    files[int(get(s, 'id'))], info[int(get(s, 'id'))] = f, s
plan = [dict(r, korea=False) for r in rows()]
korea = json.load(open(HERE / 'korea_states.json'))
plan += [dict(id=KOREA[k][1], ja=k, en=KOREA[k][0], tag=None, provs=korea[k], korea=True) for k in KOREA]
top = max(info)
for r in plan:
    r['new'] = r['id'] is None
    if r['new']:
        top += 1
        r['id'] = top
old_ids = {r['id'] for r in plan if not r['new']}
p2s = {p: s for s in old_ids for p in states[s]}
home = {}                                                     # cut Korean provinces: a new id lies in the old state it came from
if korea:
    mine = {p for v in korea.values() for p in v}
    lost = mine - set(p2s)
    old = np.array([p in p2s for p in range(len(area))])
    for p in lost:                                            # nearest old province decides
        y, x = np.argwhere(pid == p).mean(0).astype(int)
        w = pid[y - 25:y + 26, x - 25:x + 26]
        c = np.argwhere(old[w])
        c = c[np.argsort(((c - 25) ** 2).sum(1))]
        p2s[p] = next(p2s[int(w[tuple(q)])] for q in c if p2s[int(w[tuple(q)])] in (525, 527))

vps, sites = {}, {}
for s in old_ids:
    for k, v in get(info[s], 'history'):
        if k == 'victory_points':
            vps[int(v[0][1])] = int(v[1][1])
        elif k == 'buildings':
            sites.update({int(p): b for p, b in v if p and p.isdigit()})
weight = lambda p: area[p] + 25 * vps.get(p, 0)  # noqa: E731
for r in plan:
    r.update(manpower=0, res={}, build={}, slots=0.0, src={p2s[p] for p in r['provs']})
for s in old_ids:
    part = [r for r in plan if s in r['src']]
    w = [sum(weight(p) for p in r['provs'] if p2s[p] == s) for r in part]
    b, h = info[s], get(info[s], 'history')
    build = dict((k, v) for k, v in get(h, 'buildings', []) if k and not k.isdigit())
    for r, n in zip(part, shares(int(get(b, 'manpower')), w)):
        r['manpower'] += n
    for k, v in get(b, 'resources', []):
        for r, n in zip(part, shares(round(float(v)), w)):
            r['res'][k] = r['res'].get(k, 0) + n
    for k in SHARED:
        for r, n in zip(part, shares(int(build.get(k, 0)), w)):
            r['build'][k] = r['build'].get(k, 0) + n
    for r, q in zip(part, w):
        r['slots'] += CATEGORY[get(b, 'state_category').strip('"')] * q / sum(w)
        r['infra'] = max(r.get('infra', 0), int(build.get('infrastructure', 0)))
        r['owner'] = get(h, 'owner')
        r['factor'] = get(b, 'buildings_max_level_factor')
        r['demil'] = get(h, 'set_demilitarized_zone')
        r['control'] = get(h, 'controller')


for s in old_ids:                                             # dockyards need a coast: they go where the biggest port is
    n = int(dict(get(get(info[s], 'history'), 'buildings', [])).get('dockyard', 0))
    part = [r for r in plan if s in r['src']]
    port = lambda r: max([int(get(sites[p], 'naval_base', 0)) for p in r['provs'] if p in sites and p2s[p] == s] + [0])  # noqa: E731
    r = max(part, key=lambda r: (port(r), any(defs[p][1] for p in r['provs']))) if n else None
    if r:
        r['yard'] = r.get('yard', 0) + n
        if not any(defs[p][1] for p in r['provs']):
            print('dockyard without a coast, as before:', s)


def dump(b, d):
    out = ''
    for k, v in b:
        if isinstance(v, list):
            out += '\t' * d + f'{k} = {{\n{dump(v, d + 1)}' + '\t' * d + '}\n'
        else:
            out += '\t' * d + (f'{k} = {v}\n' if k else f'{v}\n')
    return out


for r in plan:
    need = sum(r['build'].values())
    old = None if r['new'] else info[r['id']]
    keep = dict(get(get(old, 'history'), 'buildings', [])) if old else {}
    need += r.get('yard', 0) + sum(int(keep.get(k, 0)) for k in ('fuel_silo', 'synthetic_refinery'))
    r['cat'] = (get(old, 'state_category').strip('"') if old and len([q for q in plan if q['src'] == r['src']]) == 1 else
                next((c for c, n in SLOTS if n >= max(need, round(r['slots']))), SLOTS[-1][0]))
    mine = [(str(p), sites[p]) for p in r['provs'] if p in sites]
    buildings = [('infrastructure', str(r['infra']))] + [(k, str(n)) for k, n in r['build'].items() if n]
    buildings += [('dockyard', str(r['yard']))] if 'yard' in r else []
    buildings += [(k, v) for k, v in keep.items() if not k.isdigit() and k not in (*SHARED, 'infrastructure', 'dockyard')] + mine
    hist = [('owner', r['owner'])] + [('victory_points', [(None, str(p)), (None, str(vps[p]))]) for p in r['provs'] if p in vps]
    hist += [('buildings', buildings)]
    cores = [r['owner']] + ([r['tag']] if r['tag'] else [])
    if old:
        cores += [v for k, v in get(old, 'history') if k == 'add_core_of']
        hist += [(k, v) for k, v in get(old, 'history') if k not in ('owner', 'victory_points', 'buildings', 'add_core_of')]
    else:
        hist += [(k, r[v]) for k, v in (('controller', 'control'), ('set_demilitarized_zone', 'demil')) if r[v]]
    hist += [('add_core_of', c) for c in dict.fromkeys(cores)]
    body = [('id', str(r['id'])), ('name', f'"STATE_{r["id"]}"'), ('manpower', str(r['manpower'])),
            ('resources', [(k, str(n)) for k, n in r['res'].items() if n])]
    if r['factor']:
        body.append(('buildings_max_level_factor', r['factor']))
    body += [('state_category', r['cat']), ('history', hist)]
    text = 'state = {\n' + dump(body, 1) + '\tprovinces = {\n\t\t' + ' '.join(map(str, r['provs'])) + '\n\t}\n\tlocal_supplies = 0.0\n}\n'
    f = files[r['id']] if old else mod / 'history/states' / f"{r['id']}-{r['en'].encode('ascii', 'ignore').decode()}.txt"
    f.write_text(text)

for lang, key in (('japanese', 'ja'), ('english', 'en')):
    out = mod / f'localisation/{lang}/replace/bakasekai/BSM_split_state_l_{lang}.yml'
    out.write_text(f'l_{lang}:\n' + ''.join(f'STATE_{r["id"]}: "{r[key]}"\n' for r in plan), encoding='utf-8-sig')
json.dump([{k: r[k] for k in ('id', 'ja', 'en', 'tag', 'owner', 'new', 'provs')} for r in plan],
          open(HERE / 'states.json', 'w'), ensure_ascii=False, indent=0)
tot = lambda f: sum(f(info[s]) for s in old_ids)  # noqa: E731
fac = lambda b, k: int(dict(get(get(b, 'history'), 'buildings', [])).get(k, 0))  # noqa: E731
print('states', len(old_ids), '->', len(plan), 'ids up to', top)
print('manpower', tot(lambda b: int(get(b, 'manpower'))), sum(r['manpower'] for r in plan))
for k in SHARED:
    print(k, tot(lambda b: fac(b, k)), sum(r['build'].get(k, 0) for r in plan))
for own in sorted({r['owner'] for r in plan}):
    print(own, 'slots', sum(CATEGORY[get(info[s], 'state_category').strip('"')] for s in old_ids if get(get(info[s], 'history'), 'owner') == own),
          '->', sum(CATEGORY[r['cat']] for r in plan if r['owner'] == own), 'states', sum(r['owner'] == own for r in plan))
