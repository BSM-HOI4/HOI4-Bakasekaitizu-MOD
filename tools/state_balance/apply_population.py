"""Write the state populations of population.txt.

usage: apply_population.py MOD [--dry]
"""
import collections
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MP = re.compile(r'^([^#\n]*\bmanpower\s*=\s*)([\d.]+)', re.M)


def pairs(s):
    return {int(a): float(b) for a, b in (x.split('=') for x in s.split())}


def main():
    st = {}
    for f in sorted((Path(sys.argv[1]) / 'history' / 'states').glob('*.txt')):
        t = f.read_bytes().decode('utf-8')
        c = re.sub(r'#[^\n]*', '', t)
        m = MP.findall(t)
        i = int(re.search(r'\bid\s*=\s*(\d+)', c)[1])
        o = re.search(r'\bowner\s*=\s*(\w+)', c)
        st[i] = [f, t, float(m[0][1]) if len(m) == 1 else None, o and o[1]]
    new, seen = {}, set()
    for l in (HERE / 'population.txt').read_text(encoding='utf-8').splitlines():
        if not l or l[0] == '#':
            continue
        t = [x.strip() for x in l.split('|')]
        if t[0] == 'set':
            got = {i: round(v) for i, v in pairs(t[1]).items()}
        else:
            fix, w = pairs(t[2]), pairs(t[3])
            total = sum(round(st[i][2]) for i in (*fix, *w))
            rest = total - sum(round(v) for v in fix.values())
            assert rest > 0, t[1]
            k = sum(w.values())
            got = {i: int(rest * v / k) for i, v in w.items()}
            got[max(w, key=w.get)] += rest - sum(got.values())   # rounding goes to the largest
            got.update({i: round(v) for i, v in fix.items()})
            assert sum(got.values()) == total
        assert not seen & set(got), seen & set(got)
        seen |= set(got)
        new.update(got)
    old = collections.Counter()
    now = collections.Counter()
    n = 0
    for i, (f, t, v, o) in st.items():
        q = new.get(i, v or 0)
        old[o] += v or 0
        now[o] += q
        if i in new and q != v:
            n += 1
            if '--dry' in sys.argv:
                print(i, f.stem, o, f'{v:.0f} -> {q}')
            else:
                f.write_bytes(MP.sub(lambda m: f'{m[1]}{q}', t).encode('utf-8'))
    print(f'{n} states changed')
    for o in old:
        if abs(old[o] - now[o]) >= 1:
            print(f'{o} {old[o]:.0f} -> {now[o]:.0f}')
    print(f'world {sum(old.values()):.0f} -> {sum(now.values()):.0f}')


if __name__ == '__main__':
    main()
