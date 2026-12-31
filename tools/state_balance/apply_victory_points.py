"""Victory points: put back what vanilla has at the same place, then give populated states their main town.

usage: apply_victory_points.py MOD VANILLA [--dry]
Adds or raises only, never lowers or removes (a point written twice in a state is written once).  A second run changes nothing.
  1. a vanilla victory point whose province still lies at the same place is added, or raised to vanilla's value
  2. victory_points.txt: towns by real latitude and longitude (moved lands through map_terrain/moved_fits.json)
  3. victory_point_names.txt: names for points that had none
Names go to localisation/*/replace/bakasekai/BSM_victory_points_l_*.yml.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'map_terrain'))
from geo import W, expand_shift, lat2row, load_provinces, lon2x, row2lat  # noqa: E402

VP = re.compile(r"victory_points\s*=\s*\{\s*(\d+)\s+([\d.]+)\s*\}")
CAP = {6720: 3, 12930: 5}           # province: value, where vanilla values the town too high for BSM (Győr, Sucre)
# lands BSM moved: owners -> landmasses to look through
MOVED = {'JPN': ['Honshu', 'Kyushu', 'Hokkaido'], 'CTO': ['Honshu', 'Kyushu'], 'KOR': ['Korea'],
         'JSH': ['Shikoku (JSH)'], 'POL': ['Poland (POL)'], 'AUS': ['Australia (AUS)'], 'AST': ['Australia (AUS)']}


def states(root):
    out = {}
    for f in sorted((root / 'history' / 'states').glob('*.txt')):
        t = f.read_text(encoding='utf-8-sig', errors='replace')
        c = re.sub(r'#[^\n]*', '', t)
        i = int(re.search(r'\bid\s*=\s*(\d+)', c)[1])
        o = re.search(r'\bowner\s*=\s*(\w+)', c)
        out[i] = dict(file=f, text=f.read_bytes().decode('utf-8'), owner=o and o[1],
                      prov=[int(x) for x in re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', c)[1].split()],
                      vp=[(int(a), float(b)) for a, b in VP.findall(c)])
    return out


def centres(pid):
    n = int(pid.max()) + 1
    a = np.bincount(pid.ravel(), minlength=n)
    y, x = np.indices(pid.shape, dtype=np.float32)
    return a, *(np.bincount(pid.ravel(), v.ravel(), n) / np.maximum(a, 1) for v in (x, y))


def names(root, lang):
    out = {}
    for f in sorted(root.glob(f'localisation/{lang}/**/*.yml')):
        if f.name.startswith('BSM_victory_points_l_'):
            continue
        for m in re.finditer(r'^\s*VICTORY_POINTS_(\d+):\d*\s*"([^"]*)"', f.read_text(encoding='utf-8-sig', errors='replace'), re.M):
            out[int(m[1])] = m[2]
    return out


def same_place(v, b, van_pid_h, S):
    """vanilla provinces that lie at the same place in BSM"""
    va, vx, vy = v
    ba, bx, by = b
    vx = vx / 5632 * W + 9.56
    owned = {p for s in S.values() for p in s['prov']}
    ids = np.array([p for p in range(1, min(len(va), len(ba))) if va[p] and ba[p] and p in owned])
    lat = row2lat(by)
    ok = set()
    for side in (vx[ids] < 2150, vx[ids] >= 2150):          # the Americas are drawn at another scale
        q = ids[side]
        near = abs(vx[q] - bx[q]) < 20
        k = near.copy()
        for _ in range(10):
            z = np.polynomial.Polynomial.fit(vy[q][k], lat[q][k], 6, domain=[0, van_pid_h])
            k = near & (abs(z(vy[q]) - lat[q]) < 2)
        ok |= {int(p) for p in q[(abs(vx[q] - bx[q]) <= 32) & (abs(z(vy[q]) - lat[q]) <= 3.2)]}
    return ok


def main():
    mod, van, dry = Path(sys.argv[1]), Path(sys.argv[2]), '--dry' in sys.argv
    pid, _, _ = load_provinces(mod)
    vpid, _, _ = load_provinces(van)
    S, V = states(mod), states(van)
    b, v = centres(pid), centres(vpid)
    s_of = {p: i for i, s in S.items() for p in s['prov']}
    have = {p: q for s in S.values() for p, q in s['vp']}
    old = dict(have)
    ja = {**names(van, 'japanese'), **names(mod, 'japanese')}
    en = {**names(van, 'english'), **names(mod, 'english')}
    loc = {}
    for l in (HERE / 'victory_point_names.txt').read_text(encoding='utf-8').splitlines():
        if l and l[0] != '#':
            p, j, e = l.split('|')
            loc[int(p)] = (j, e)
    for n, lang in enumerate(('japanese', 'english')):       # names given by an earlier run
        f = mod / f'localisation/{lang}/replace/bakasekai/BSM_victory_points_l_{lang}.yml'
        for m in re.finditer(r'VICTORY_POINTS_(\d+): "([^"]*)"', f.read_text(encoding='utf-8-sig') if f.exists() else ''):
            p = int(m[1])
            if n == 0 and p in have:
                loc.setdefault(p, (m[2], ''))
            elif p in loc and not loc[p][1]:
                loc[p] = (loc[p][0], m[2])
    ja.update({p: x[0] for p, x in loc.items()})

    ok = same_place(v, b, vpid.shape[0], S)
    for s in V.values():
        for p, q in s['vp']:
            if p in ok and p in s_of and have.get(p, 0) < q:
                if q > 5 and p not in old:
                    print('high', p, q, ja.get(p), s_of[p])
                have[p] = max(have.get(p, 0), CAP.get(p, q))

    shift = expand_shift(np.load(HERE.parent / 'map_terrain' / 'registration.npy'))
    fits = {f['name']: f for f in json.loads((HERE.parent / 'map_terrain' / 'moved_fits.json').read_text())}

    def pixel(lat, lon, owner, i):
        r, x = float(lat2row(lat)), float(lon2x(lon))
        a = min(pid.shape[0] - 1, int(r)), int(x) % W
        r, x = r - shift[0][a], x - shift[1][a]
        best = None
        for n in MOVED.get(owner, []):
            f = fits[n]
            z = np.linalg.solve(np.array(f['A']), np.array([float(lat2row(lat)), float(lon2x(lon))]) - f['r0']) + f['m0']
            d = min(np.hypot(b[2][p] - z[0], b[1][p] - z[1]) for p in S[i]['prov'])
            if best is None or d < best[0]:
                best = d, z
        return best[1] if best and best[0] < 60 else (r, x)

    rows = [l for l in (HERE / 'victory_points.txt').read_text(encoding='utf-8').splitlines() if l and l[0] != '#']
    # a European state that is named after its town: the town the state was drawn around
    listed = {l.split('|')[0] for l in rows}
    seeds = re.findall(r'(?:^@\d+ |; ?|^\+ ?)([^|;\n]+)\|([^|;\n]+)\|[^|;\n]+\|(-?[\d.]+)\|(-?[\d.]+)',
                       (HERE.parent / 'state_split' / 'europe_seeds.py').read_text(encoding='utf-8'), re.M)
    seeds = {j.strip(): (e, a, o) for j, e, a, o in seeds}
    for s in json.loads((HERE.parent / 'state_split' / 'states.json').read_text(encoding='utf-8')):
        if s['ja'] in seeds and str(s['id']) not in listed and not any(p in have for p in S[s['id']]['prov']):
            rows.append('|'.join((str(s['id']), s['ja'], *seeds[s['ja']])))
    for l in rows:
        t = l.split('|')
        i, j, e, lat, lon, q = int(t[0]), t[1], t[2], float(t[3]), float(t[4]), float(t[5]) if len(t) > 5 else 1.0
        r, x = pixel(lat, lon, S[i]['owner'] if i else None, i)
        p = int(pid[min(pid.shape[0] - 1, max(0, int(r))), int(x) % W])
        if i == 0:
            if p not in s_of:
                yy, xx = np.ogrid[-12:13, -12:13]
                w = pid[int(r) - 12:int(r) + 13, int(x) - 12:int(x) + 13]
                d = np.where(np.isin(w, list(s_of)), yy ** 2 + xx ** 2, 9999)
                if d.min() == 9999:
                    print('NO LAND', l)
                    continue
                p = int(w[np.unravel_index(d.argmin(), d.shape)])
            i = s_of[p]
        far = 0
        if s_of.get(p) != i:                                 # nearest pixel of the state
            yx = np.argwhere(np.isin(pid, S[i]['prov']))
            d = np.hypot(yx[:, 0] - r, yx[:, 1] - x)
            far = d.min()
            p = int(pid[tuple(yx[d.argmin()])])
        same = [k for k in S[i]['prov'] if k in have and ja.get(k) == j]
        if same:
            if have[same[0]] < q:
                have[same[0]] = q
            continue
        if p in have:
            free = [k for k in S[i]['prov'] if k not in have]
            if any(k in have for k in S[i]['prov']) and (len(t) < 6 or not free or p not in loc):
                print(f'taken: {j} -> {i} {p} is {ja.get(p)}')
                continue
        if far > 25:
            print(f'far {far:.0f}px: {j} -> {i} {p}')
        dup = [k for k in have if ja.get(k) == j]
        if dup:
            print(f'name twice: {j} -> {i} {p}; also {dup} in {[s_of[k] for k in dup]}')
        if '-v' in sys.argv:
            print(f'{j} {q:g} -> {i} {p}')
        have[p] = max(q, have.get(p, 0))
        loc[p] = (j, e)
        ja[p] = j

    new = up = 0
    for i, s in S.items():
        t, seen = s['text'], set()

        def keep(m):
            p = int(m[2])
            if p in seen:
                return ''
            seen.add(p)
            return m[0] if have[p] == float(m[4]) else f'{m[1]}{m[2]}{m[3]}{have[p]:g}{m[5]}'
        t = re.sub(r'(?<![#\w])([ \t]*victory_points\s*=\s*\{\s*)(\d+)(\s+)([\d.]+)(\s*(?:#[^\n]*\s*)?\}[ \t]*\n?)', lambda m: m[0] if '#' in t[t.rfind('\n', 0, m.start()) + 1:m.start()] else keep(m), t)
        up += sum(old[p] != have[p] for p in seen)
        add = sorted(p for p in s['prov'] if p in have and p not in seen)
        if add:
            new += len(add)
            m = re.search(r'^([ \t]*)owner\s*=\s*\w+[^\n]*\n', t, re.M)
            k = m[1]
            t = t[:m.end()] + ''.join(f'{k}victory_points = {{\n{k}\t{p}\n{k}\t{have[p]:g}\n{k}}}\n' for p in add) + t[m.end():]
        if t != s['text'] and not dry:
            s['file'].write_bytes(t.encode('utf-8'))
    for n, lang in enumerate(('japanese', 'english')):
        f = mod / f'localisation/{lang}/replace/bakasekai/BSM_victory_points_l_{lang}.yml'
        if not dry:
            f.write_text('\ufeff' + f'l_{lang}:\n' + ''.join(f'VICTORY_POINTS_{p}: "{loc[p][n]}"\n' for p in sorted(loc)), encoding='utf-8')
    print(f'added {new}, raised {up}, total {len(have)} worth {sum(have.values()):g}, named {len(loc)}')
    none = [p for p in have if p not in ja]
    print('without a name:', none)
    own = {s['owner'] for s in S.values()} - {s['owner'] for s in S.values() if any(p in have for p in s['prov'])}
    print('countries without a point:', own)
    print('states without a point:', ' '.join(str(i) for i, s in S.items() if not any(p in have for p in s['prov'])))


if __name__ == '__main__':
    main()
