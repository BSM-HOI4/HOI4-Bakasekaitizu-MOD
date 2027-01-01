"""Split the Asian states by asia_seeds.txt.  Run once (--dry only prints and writes nothing).

usage: split_asia.py MOD [--dry]
Every province joins the nearest town of its old state, so owners and strategic regions stay as they are.  A loose part
joins the neighbour it touches most, a piece with a single province joins its neighbour.  People, factories, resources and
building slots are shared out by area and victory points; ports, bunkers and victory points follow their province.  The
old id stays with the best victory point and keeps the other buildings.  A piece without a victory point gets its chief town.
Afterwards: update_refs_europe.py MOD asia, make_state_weights.py, make_owner_names.py, map_terrain/make_positions.py.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'map_terrain'))
from geo import H, W, expand_shift, load_provinces, row2lat, x2lon  # noqa: E402

MOD, DRY = Path(sys.argv[1]), '--dry' in sys.argv
SLOTS = [('enclave', 1), ('rural', 2), ('pastoral_town', 3), ('town', 4), ('medium_towm', 5), ('large_town', 6), ('city', 7),
         ('medium_city', 8), ('large_city', 10), ('sp_large_city', 12), ('metropolis', 14), ('sp_metropolis', 16), ('megalopolis', 18)]
WORTH = dict(SLOTS, wasteland=1, pastoral=2, small_island=1, medium_island=3, large_island=3, tiny_island=0, sp_megalopolis=22)
SHARED = ('arms_factory', 'industrial_complex')


def tree(t):
    """HOI4 script -> list of (key, value) with value a string, or a list for a block; bare words get key None"""
    tok = re.findall(r'"[^"]*"|[{}=<>]|[^\s{}=<>"]+', re.sub(r'#[^\n]*', '', t))

    def block(i):
        out = []
        while i < len(tok) and tok[i] != '}':
            if tok[i + 1:i + 2] == ['=']:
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


def dump(b, d):
    return ''.join('\t' * d + (f'{k} = {{\n{dump(v, d + 1)}' + '\t' * d + '}\n' if isinstance(v, list) else f'{k} = {v}\n' if k else f'{v}\n')
                   for k, v in b)


def get(b, k, d=None):
    return next((v for key, v in b if key == k), d)


def shares(total, w):
    """integers that add up to total, in proportion to w"""
    x = total * np.array(w, float) / sum(w)
    n = np.floor(x).astype(int)
    n[np.argsort(-(x - n), kind='stable')[:round(total) - n.sum()]] += 1
    return n.tolist()


pid, defs, states = load_provinces(MOD)
n = int(pid.max()) + 1
area = np.bincount(pid.ravel(), minlength=n)
shift = expand_shift(np.load(HERE.parent / 'map_terrain/registration.npy'))
yy, xx = np.indices(pid.shape)
cy, cx = (np.bincount(pid.ravel(), q.ravel(), n) / np.maximum(area, 1) for q in (yy, xx))
iy, ix = cy.round().astype(int).clip(0, H - 1), cx.round().astype(int).clip(0, W - 1)
lat, lon = row2lat(cy + shift[0, iy, ix]), x2lon(cx + shift[1, iy, ix])
near = {}
for a, b in ((pid[:, :-1], pid[:, 1:]), (pid[:-1], pid[1:])):
    m = a != b
    for (p, q), k in zip(*np.unique(np.stack([a[m], b[m]], 1), axis=0, return_counts=True)):
        for s, t in ((int(p), int(q)), (int(q), int(p))):
            near.setdefault(s, {})[t] = near.get(s, {}).get(t, 0) + int(k)

seeds, sid = {}, None
for z in (HERE / 'asia_seeds.txt').read_text(encoding='utf-8').splitlines():
    if z[:1] == '@':
        sid = int(z[1:])
        seeds[sid] = []
    elif z and z[0] != '#':
        ja, en, tag, pts, *town = (x.strip() for x in z.split(' | '))
        town = town[0].split('/') if town else [ja, en]
        seeds[sid].append(dict(ja=ja, en=en, tag=None if tag == '-' else tag, pts=[tuple(map(float, q.split(','))) for q in pts.split()], town=town))
files, info = {}, {}
for f in (MOD / 'history/states').glob('*.txt'):
    s = get(tree(f.read_text(encoding='utf-8-sig')), 'state')
    files[int(get(s, 'id'))], info[int(get(s, 'id'))] = f, s
top = max(info)
if not DRY:
    assert top == 1768, 'already split'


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


def far(p, q):
    return (lat[p] - q[0]) ** 2 + ((lon[p] - q[1]) * np.cos(np.radians(lat[p]))) ** 2


plan = []
for sid, towns in seeds.items():
    ps, live = states[sid], list(range(len(towns)))
    while True:
        to = {p: min(live, key=lambda k: min(far(p, q) for q in towns[k]['pts'])) for p in ps}
        for _ in range(8):
            change = False
            for k in live:
                for g in parts([p for p in ps if to[p] == k])[1:]:
                    touch = {}
                    for p in g:
                        for q, w in near[p].items():
                            if q in to and to[q] != k:
                                touch[to[q]] = touch.get(to[q], 0) + w
                    if touch:                                 # none: an island
                        for p in g:
                            to[p] = max(touch, key=touch.get)
                        change = True
            if not change:
                break
        size = {k: sum(v == k for v in to.values()) for k in live}
        small = [k for k in live if size[k] < 2]
        if not small or len(live) == 1:
            break
        k = min(small, key=lambda k: size[k])
        print('dropped:', sid, towns[k]['ja'], 'provinces', size[k])
        live.remove(k)
    h = get(info[sid], 'history')
    vps = {int(v[0][1]): float(v[1][1]) for k, v in h if k == 'victory_points'}
    got = [dict(towns[k], provs=[p for p in ps if to[p] == k]) for k in live]
    got.sort(key=lambda r: (-sum(vps.get(p, 0) for p in r['provs']), -area[r['provs']].sum()))
    weight = [sum(area[p] + 25 * vps.get(p, 0) for p in r['provs']) for r in got]
    build = get(h, 'buildings', [])
    sites = {int(k): v for k, v in build if k and k.isdigit()}
    plain = {k: v for k, v in build if k and not k.isdigit()}
    port = [max([int(float(get(sites.get(p, []), 'naval_base', 0))) for p in r['provs']]) for r in got]
    shore = [any(defs[p][1] for p in r['provs']) for r in got]
    yard = max(range(len(got)), key=lambda k: (port[k], shore[k]))
    split = {k: shares(int(plain.get(k, 0)), weight) for k in SHARED}
    res = {k: shares(round(float(v)), weight) for k, v in get(info[sid], 'resources', []) if k}
    people, cat = shares(int(float(get(info[sid], 'manpower'))), weight), get(info[sid], 'state_category').strip('"')
    slots = shares(WORTH[cat], weight)
    for i, r in enumerate(got):
        r.update(old=sid, id=sid if i == 0 else (top := top + 1), new=i > 0, owner=get(h, 'owner'), town_at=None)
        mine = [(p, vps[p]) for p in r['provs'] if p in vps]
        if not mine:
            r['town_at'] = min(r['provs'], key=lambda p: far(p, r['pts'][0]))
            mine = [(r['town_at'], 1)]
        b = [('infrastructure', plain['infrastructure'])] if 'infrastructure' in plain else []
        b += [(k, str(split[k][i])) for k in SHARED if split[k][i]]
        b += [('dockyard', plain['dockyard'])] if 'dockyard' in plain and i == yard else []
        b += [(k, v) for k, v in plain.items() if i == 0 and k not in (*SHARED, 'infrastructure', 'dockyard')]
        need = sum(int(float(v)) for k, v in b if k in (*SHARED, 'dockyard', 'fuel_silo', 'synthetic_refinery'))
        b += [(str(p), sites[p]) for p in r['provs'] if p in sites]
        c = cat if len(got) == 1 or (WORTH[cat] <= 2 and WORTH[cat] >= need) else next(c for c, s in SLOTS if s >= max(1, need, slots[i]))
        skip = ('owner', 'victory_points', 'buildings', 'add_core_of')
        rest = [(k, v) for k, v in h if k not in skip and (i == 0 or k in ('controller', 'set_demilitarized_zone', 'add_claim_by', 'add_dynamic_modifier'))]
        cores = dict.fromkeys([v for k, v in h if k == 'add_core_of'] + ([r['tag']] if r['tag'] else []))
        body = [('id', str(r['id'])), ('name', f'"STATE_{r["id"]}"'), ('manpower', str(people[i])),
                ('resources', [(k, str(v[i])) for k, v in res.items() if v[i]])]
        body += [(k, v) for k, v in info[sid] if k in ('buildings_max_level_factor', 'impassable')] + [('state_category', c)]
        body += [('history', [('owner', r['owner'])] + [('victory_points', [(None, str(p)), (None, f'{v:g}')]) for p, v in mine]
                  + [('buildings', b)] + rest + [('add_core_of', x) for x in cores]),
                 ('provinces', [(None, ' '.join(map(str, r['provs'])))]), ('local_supplies', '0.0')]
        r['text'], r['people'], r['px'] = 'state = {\n' + dump(body, 1) + '}\n', people[i], int(area[r['provs']].sum())
        plan.append(r)
print(len(seeds), 'states ->', len(plan), 'ids up to', top)
if DRY:
    np.save(sys.argv[3], np.array([(p, r['id']) for r in plan for p in r['provs']]))
    json.dump({r['id']: (r['ja'], r['tag'], r['old'], len(r['provs']), r['px'], r['people']) for r in plan}, open(sys.argv[3] + '.json', 'w'), ensure_ascii=False)
    sys.exit()

js = json.load(open(HERE / 'states.json'))
have = {s['ja']: s['id'] for s in js}
for r in plan:
    f = files[r['id']] if not r['new'] else MOD / 'history/states' / f"{r['id']}-{r['en'].encode('ascii', 'ignore').decode()}.txt"
    f.write_text(r['text'], encoding='utf-8')
names = {r['id']: r for r in plan}
for lang, k in (('japanese', 'ja'), ('english', 'en')):
    for f in (MOD / f'localisation/{lang}/replace/bakasekai').glob('BSM_*state_l_*.yml'):
        t = f.read_text(encoding='utf-8-sig')
        u = re.sub(r'(?m)^\s*STATE_(\d+):.*\n', lambda q: '' if int(q[1]) in names else q[0], t)
        if 'BSM_split_state_l' in f.name:
            u += ''.join(f'STATE_{i}: "{r[k]}"\n' for i, r in sorted(names.items()))
        if u != t:
            f.write_text(u, encoding='utf-8-sig')
js = [s for s in js if s['id'] not in names] + [{k: r[k] for k in ('id', 'ja', 'en', 'tag', 'owner', 'new', 'provs', 'old')} for r in plan]
json.dump(js, open(HERE / 'states.json', 'w'), ensure_ascii=False, indent=0)
f = HERE.parent / 'state_balance/victory_point_names.txt'
f.write_text(f.read_text(encoding='utf-8') + '# Asia\n' + ''.join(f'{r["town_at"]}|{r["town"][0]}|{r["town"][1]}\n' for r in plan if r['town_at']), encoding='utf-8')
