"""Rewrite the weather of strategic regions that carried a copy of another climate.

usage: apply_weather.py MOD VANILLA
Regions that already equal the base game are not touched.  Rewriting is idempotent.
"""
import math
import re
import sys
from pathlib import Path

KEYS = ['no_phenomenon', 'rain_light', 'rain_heavy', 'snow', 'blizzard', 'arctic_water', 'mud', 'sandstorm',
        'min_snow_level']
DAYS = [30, 27, 30, 29, 30, 29, 30, 30, 29, 30, 29, 30]

# region -> base game region of the same climate
DONOR = {
    5: 5, 17: 17, 126: 126, 127: 127, 128: 128, 156: 156, 182: 182, 193: 193, 216: 216, 225: 225,  # base game values
    76: 76, 94: 94, 95: 95, 96: 96, 97: 97,        # Pacific seas that had East Siberian weather
    15: 90, 255: 18,                               # Seto Inland Sea = Japanese coast, Dover = English Channel
    257: 257, 261: 188,                            # north of the Far East, New Singapore = Malaya
    248: 193, 247: 194,                            # Shikoku lies where Australia is on the real map
    269: 154, 272: 154,                            # Kanto, Kasumigaura
    264: 217, 275: 216, 276: 128,                  # the Nile from the lakes to the delta
}
# (region, degrees) applied on top of DONOR
WARMER = {274: (194, 4), 246: (303, 3), 266: (300, 3)}


def clim(jan, jul, spread, dry, light, heavy, snow, bliz, ice=(0,) * 12, mud=.5, sand=(0,) * 4, base=0.0):
    """jan / jul: mean temperature.  light, heavy, snow, bliz, sand, dry: Jan, Apr, Jul, Oct.  ice: 12 months."""
    return dict(jan=jan, jul=jul, spread=spread, no_phenomenon=dry, rain_light=light, rain_heavy=heavy, snow=snow,
                blizzard=bliz, arctic_water=ice, mud=mud, sandstorm=sand, min_snow_level=base)


Z = (0, 0, 0, 0)
ICE = (1.0,) * 12
# the Arctic route is open from May to October (bsm_arctic_update_season)
ROUTE = (1.0, 1.0, 1.0, 1.0, .6, .4, .2, .1, .1, .4, 1.0, 1.0)
HIGH_ARCTIC = clim(-30, 2, 7, (.4, .5, .7, .4), (0, 0, .2, 0), Z, (.35, .3, .1, .35), (.3, .1, 0, .15), base=.3)
CANADA_ISLES = clim(-32, 5, 7, (.4, .5, .7, .4), (0, 0, .25, 0), Z, (.35, .3, .05, .35), (.3, .1, 0, .15), base=.2)
ANTARCTIC = clim(-15, -45, 8, (.7, .5, .4, .5), Z, Z, (.3, .35, .35, .35), (.05, .2, .3, .2), mud=0, base=.5)
POLAR_SEA = clim(-30, 0, 5, (.5, .5, .6, .5), (.1, .1, .25, .1), Z, (.3, .3, .1, .3), (.2, .1, 0, .1), ICE)
ROUTE_SEA = clim(-26, 3, 5, (.5, .5, .6, .5), (.1, .1, .25, .2), (0, 0, .05, .05), (.3, .3, 0, .2), (.2, .1, 0, .05), ROUTE)
SOUTH_SEA = clim(2, -5, 5, (.4,) * 4, (.4, .4, .3, .4), (.3,) * 4, (0, .1, .3, .1), (0, .05, .1, .05))
CUSTOM = {
    36: clim(-25, 2, 8, (.4, .5, .6, .5), (0, 0, .25, .1), (0, 0, .1, 0), (.6, .4, .2, .4), (.4, .1, 0, .15), mud=0, base=.3),
    233: ANTARCTIC, 234: ANTARCTIC, 235: ANTARCTIC,
    254: clim(-3, -26, 7, (.5, .45, .4, .45), (.1, 0, 0, 0), Z, (.3, .4, .4, .4), (0, .1, .25, .15), mud=0, base=.2),
    236: clim(5, -2, 6, (.4,) * 4, (.3, .25, .1, .2), (.1, .1, .05, .1), (.05, .2, .45, .25), (0, .05, .15, .05)),
    237: HIGH_ARCTIC, 238: HIGH_ARCTIC, 239: HIGH_ARCTIC, 240: HIGH_ARCTIC, 241: HIGH_ARCTIC,
    262: clim(-14, 6, 6, (.4, .5, .6, .4), (0, 0, .25, .1), (0, 0, .05, 0), (.4, .3, 0, .35), (.25, .1, 0, .1), base=.1),
    263: CANADA_ISLES,
    259: clim(-28, 11, 8, (.4, .5, .5, .45), (0, .05, .35, .2), (0, 0, .1, .05), (.5, .3, 0, .25), (.15, .05, 0, 0), mud=.3, base=.1),
    251: POLAR_SEA, 252: POLAR_SEA, 253: POLAR_SEA, 256: POLAR_SEA,
    285: ROUTE_SEA, 286: ROUTE_SEA, 287: ROUTE_SEA, 288: ROUTE_SEA, 289: ROUTE_SEA, 290: ROUTE_SEA,
    242: SOUTH_SEA, 243: SOUTH_SEA, 244: SOUTH_SEA, 245: SOUTH_SEA,
    258: clim(-17, 13, 7, (.35, .45, .4, .45), (.05, .25, .4, .35), (0, .05, .15, .05), (.5, .2, 0, .15), (.1, .05, 0, 0), mud=.3),
    249: clim(24, 15, 7, (.5,) * 4, (.25,) * 4, (.2, .1, .1, .15), Z, Z, mud=1),
    250: clim(25, 22, 7, (.3, .65, .95, .5), (.3, .2, .05, .25), (.4, .15, 0, .25), Z, Z, mud=1),
    260: clim(14, 25, 8, (.8, .9, .8, .85), (.15, .05, .1, .1), (.05, 0, .1, .05), Z, Z, mud=1, sand=(0, .1, .05, 0)),
    278: clim(14, 22, 5, (.6, .65, .7, .6), (.3, .25, .15, .25), (.1, .1, .1, .15), Z, Z, mud=1),
    273: clim(19, 28, 4, (.7, .7, .5, .5), (.25, .25, .25, .25), (.05, .1, .25, .25), Z, Z, mud=1),
    265: clim(-8, 13, 6, (.4, .5, .5, .5), (.05, .25, .35, .35), (0, .05, .1, .1), (.45, .2, 0, .05), (.15, .03, 0, 0), mud=1),
    154: clim(-6, 20, 6, (.4, .5, .6, .55), (.05, .3, .25, .35), (0, .05, .12, .08), (.45, .1, 0, .03), (.12, 0, 0, 0), mud=1),
    271: clim(-1, 23, 6, (.45, .5, .6, .6), (.2, .33, .25, .3), (.02, .08, .15, .08), (.3, .03, 0, 0), (.05, 0, 0, 0), mud=1),
    270: clim(1, 25, 6, (.35, .5, .6, .55), (.25, .33, .25, .33), (.05, .1, .15, .08), (.35, .02, 0, 0), (.06, 0, 0, 0), mud=1),
}


def block(text):
    """span of `weather={...}` including the braces."""
    m = re.search(r'\bweather\s*=\s*\{', text)
    depth, i = 1, m.end()
    while depth:
        depth += {'{': 1, '}': -1}.get(text[i], 0)
        i += 1
    return m.start(), i


def donor_months(vanilla, region, degrees=0):
    f = next((vanilla / 'map/strategicregions').glob(f'{region}-*.txt'))
    t = re.sub(r'#[^\n]*', '', f.read_text(encoding='utf-8-sig'))
    s, e = block(t)
    out = []
    for b in re.split(r'\bperiod\s*=\s*\{', t[s:e])[1:]:
        lo, hi = map(float, re.search(r'temperature\s*=\s*\{\s*(\S+)\s+(\S+)', b).groups())
        d = {k: float(re.search(rf'\b{k}\s*=\s*([-\d.]+)', b)[1]) if re.search(rf'\b{k}\s*=', b) else 0.0 for k in KEYS}
        out.append(((lo + degrees, hi + degrees), d))
    assert len(out) == 12, f
    return out


def custom_months(c):
    out = []
    for m in range(12):
        mean = (c['jan'] + c['jul']) / 2 + (c['jan'] - c['jul']) / 2 * math.cos(2 * math.pi * m / 12)
        i, f = m // 3, m % 3 / 3
        d = {}
        for k in KEYS:
            v = c[k]
            d[k] = v if not isinstance(v, tuple) else v[m] if len(v) == 12 else v[i] * (1 - f) + v[(i + 1) % 4] * f
        # the ground keeps some snow only while the month stays below freezing
        if mean > -2:
            d['min_snow_level'] = 0.0
        out.append(((round(mean - c['spread']), round(mean + c['spread'])), d))
    return out


def render(months):
    s = 'weather={\n'
    for m, ((lo, hi), d) in enumerate(months):
        s += f'\t\tperiod={{\n\t\t\tbetween={{ 0.{m} {DAYS[m]}.{m} }}\n\t\t\ttemperature={{ {lo:.1f} {hi:.1f} }}\n'
        s += ''.join(f'\t\t\t{k}={d[k]:.3f}\n' for k in KEYS) + '\t\t}\n'
    return s + '\t}'


def main():
    mod, vanilla = Path(sys.argv[1]), Path(sys.argv[2])
    plan = {i: donor_months(vanilla, d) for i, d in DONOR.items()}
    plan |= {i: donor_months(vanilla, d, t) for i, (d, t) in WARMER.items()}
    plan |= {i: custom_months(c) for i, c in CUSTOM.items()}
    assert len(plan) == len(DONOR) + len(WARMER) + len(CUSTOM), 'region listed twice'
    done = 0
    for f in sorted((mod / 'map/strategicregions').glob('*.txt')):
        raw = f.read_bytes().decode('utf-8').replace('\r\n', '\n')
        i = int(re.search(r'\bid\s*=\s*(\d+)', raw)[1])
        if i in plan:
            s, e = block(raw)
            new = raw[:s] + render(plan.pop(i)) + raw[e:]
            done += new != raw
            f.write_bytes(new.encode('utf-8'))
    assert not plan, f'no such region: {sorted(plan)}'
    print('regions rewritten:', done)


if __name__ == '__main__':
    main()
