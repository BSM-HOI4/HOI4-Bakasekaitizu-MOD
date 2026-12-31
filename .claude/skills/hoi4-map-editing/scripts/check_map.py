#!/usr/bin/env python3
"""HOI4 map integrity checker (BSM mod).

Checks the invariants whose violation causes DELAYED crashes
(works on 1st launch, SIGSEGV on 2nd launch via naval_dist.cache):
  1. strategic region id duplicates
  2. province assigned to >1 strategic region
  3. definition.csv: duplicate province ids / duplicate RGB colors
  4. province assigned to >1 state
  5. state/strategic-region provinces missing from definition.csv
  6. every land province in a state, every province in a strategic region,
     no sea province in a state, all provinces of a state in one strategic
     region (crash otherwise)

Image checks (need numpy; skipped with a SKIP line when it is missing):
  7. provinces.bmp is 24bit and terrain/heightmap/rivers.bmp are 8bit,
     all with the same size
  8. every provinces.bmp color is in definition.csv, every definition row
     (id>0) has pixels
  9. X crossings: 4 different provinces meeting at one 2x2 pixel point
     (the map wraps horizontally)
 10. province bounding box over 1/8 of map width or height (TOO LARGE BOX);
     no province may lie on both sides of the left/right edge
 12. a strategic region with sea in it is one connected piece (the game shows
     "map failed to load" otherwise and an unattended run never starts)
 11. WARN only: single-pixel pieces of a province, definition.csv coastal flag differs from the pixels (the game
     derives coastal from the bitmap since 1.11), provinces smaller than
     --min-pixels (MINIMUM_PROVINCE_SIZE_IN_PIXELS = 8)

Usage: python3 check_map.py [--base /path/to/repo_or_mod_root] [--no-image]
  without numpy: uv run --no-project --with numpy python3 check_map.py
Exit code 0 = all OK (WARN/SKIP do not fail), 1 = violations found.
"""

import argparse
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

PROV_BLOCK_RE = re.compile(r'provinces\s*=\s*\{([^}]*)\}')
ID_RE = re.compile(r'\bid\s*=\s*(\d+)')


def strip_comments(text):
    return re.sub(r'#[^\n]*', '', text)


def read(path):
    return path.read_text(encoding='utf-8-sig', errors='replace')


def collect_provinces(text):
    out = []
    for m in PROV_BLOCK_RE.finditer(text):
        out.extend(int(n) for n in re.findall(r'\d+', m.group(1)))
    return out


def read_bmp(path):
    """Return (width, height, bpp, rows) where rows is top-down uint8 [h, w*bpp/8]."""
    import numpy as np
    b = path.read_bytes()
    off = struct.unpack('<I', b[10:14])[0]
    w, h = struct.unpack('<ii', b[18:26])
    bpp = struct.unpack('<H', b[28:30])[0]
    comp = struct.unpack('<I', b[30:34])[0]
    if comp != 0:
        raise ValueError(f'compressed BMP (compression={comp})')
    rowbytes = w * bpp // 8
    stride = (rowbytes + 3) & ~3
    rows = np.frombuffer(b, dtype=np.uint8, count=stride * abs(h),
                         offset=off).reshape(abs(h), stride)[:, :rowbytes]
    if h > 0:
        rows = rows[::-1]
    return w, abs(h), bpp, rows


def bmp_header(path):
    b = path.read_bytes()[:30]
    w, h = struct.unpack('<ii', b[18:26])
    return w, abs(h), struct.unpack('<H', b[28:30])[0]


def check_images(base, defs, report, warn, min_pixels):
    try:
        import numpy as np
    except ImportError:
        print('SKIP image checks: numpy not found '
              '(uv run --no-project --with numpy python3 check_map.py)')
        return
    mapdir = base / 'map'
    prov_bmp = mapdir / 'provinces.bmp'
    if not prov_bmp.exists():
        print(f'?? provinces.bmp not found under {mapdir}')
        return

    # 7. formats and sizes
    w, h, bpp, rows = read_bmp(prov_bmp)
    fmt = []
    if bpp != 24:
        fmt.append(f'provinces.bmp is {bpp}bit (need 24bit)')
    for name in ('terrain.bmp', 'heightmap.bmp', 'rivers.bmp'):
        f = mapdir / name
        if not f.exists():
            continue
        fw, fh, fbpp = bmp_header(f)
        if (fw, fh) != (w, h):
            fmt.append(f'{name} is {fw}x{fh}, provinces.bmp is {w}x{h}')
        if fbpp != 8:
            fmt.append(f'{name} is {fbpp}bit (need 8bit indexed)')
    report('bitmap format and size', fmt)
    if bpp != 24:
        return

    px = rows.reshape(h, w, 3)
    img = ((px[:, :, 2].astype(np.uint32) << 16)
           | (px[:, :, 1].astype(np.uint32) << 8) | px[:, :, 0])

    def at(y, x):
        # map coordinates as nudge shows them: origin bottom-left
        return f'x={x} y={h - 1 - y}'

    # 8. colors <-> definition.csv
    col2id = {}
    for pid, p in defs.items():
        col2id[(int(p[1]) << 16) | (int(p[2]) << 8) | int(p[3])] = pid
    cols, first, counts = np.unique(img, return_index=True, return_counts=True)
    undefined, present, pixels = [], set(), {}
    for c, fi, n in zip(cols.tolist(), first.tolist(), counts.tolist()):
        pid = col2id.get(c)
        if pid is None:
            y, x = divmod(fi, w)
            undefined.append(f'RGB {c >> 16};{(c >> 8) & 255};{c & 255}: '
                             f'{n} px, first at {at(y, x)}')
        else:
            present.add(pid)
            pixels[pid] = n
    report('provinces.bmp colors missing from definition.csv', undefined)
    report('definition.csv provinces without pixels',
           [f'province {pid}' for pid in sorted(defs) if pid and pid not in present])

    # 9. X crossings (wrap the right edge onto the left edge)
    ext = np.concatenate([img, img[:, :1]], axis=1)
    a, b, c, d = ext[:-1, :-1], ext[:-1, 1:], ext[1:, :-1], ext[1:, 1:]
    xc = (a != b) & (a != c) & (a != d) & (b != c) & (b != d) & (c != d)
    report('X crossings in provinces.bmp',
           [f'2x2 at {at(y, x)}' for y, x in zip(*[v.tolist() for v in np.nonzero(xc)])])

    # 10. coastal flag (land province touching a sea province, 4-neighbourhood)
    keys = np.array(sorted(col2id), dtype=np.uint32)
    vals = np.array([col2id[k] for k in keys.tolist()], dtype=np.int64)
    pos = np.clip(np.searchsorted(keys, img), 0, len(keys) - 1)
    ids = np.where(keys[pos] == img, vals[pos], -1)
    pairs = np.concatenate([
        np.stack([ids.ravel(), np.roll(ids, -1, axis=1).ravel()], 1),
        np.stack([ids[:-1].ravel(), ids[1:].ravel()], 1)])
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1), axis=0)
    typ = {pid: p[4] for pid, p in defs.items()}
    touches_sea = set()
    for u, v in pairs.tolist():
        if typ.get(u) == 'sea' and typ.get(v) == 'land':
            touches_sea.add(v)
        elif typ.get(v) == 'sea' and typ.get(u) == 'land':
            touches_sea.add(u)
    bad_coast = []
    for pid, p in sorted(defs.items()):
        if not pid or p[4] != 'land':
            continue
        flag = p[5].strip() == 'true'
        if flag != (pid in touches_sea):
            want = 'true' if pid in touches_sea else 'false'
            bad_coast.append(f'province {pid}: coastal={p[5].strip()}, pixels say {want}')
    warn('definition.csv coastal flag vs provinces.bmp', bad_coast)

    # 11. bounding boxes; the game does not wrap them, so a province on both
    # sides of the left/right edge is as wide as the map
    flat = ids.ravel()
    keep = flat >= 0
    pid_s = flat[keep]
    yy = np.repeat(np.arange(h, dtype=np.int64), w)[keep]
    xx = np.tile(np.arange(w, dtype=np.int64), h)[keep]
    n = int(pid_s.max()) + 1

    def span(v):
        lo = np.full(n, np.iinfo(np.int64).max)
        hi = np.full(n, -1)
        np.minimum.at(lo, pid_s, v)
        np.maximum.at(hi, pid_s, v)
        return hi - lo + 1
    bw = span(xx)
    bh = span(yy)
    big = [f'province {pid}: box {int(bw[pid])}x{int(bh[pid])} px'
           for pid in sorted(present)
           if bw[pid] > w // 8 or bh[pid] > h // 8]
    report(f'province box over 1/8 of map ({w // 8}x{h // 8} px)', big)

    # 12. strategic regions with sea in them must hang together
    prov = np.where(ids < 0, 0, ids)
    region, parent = {}, {}
    for f in sorted((mapdir / 'strategicregions').glob('*.txt')):
        t = strip_comments(read(f))
        m = ID_RE.search(t)
        for p in collect_provinces(t) if m else ():
            region[p] = int(m.group(1))
            parent[p] = p

    def root(p):
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p
    links = [np.unique(np.stack([a[a != b], b[a != b]], 1), axis=0)
             for a, b in ((prov, np.roll(prov, -1, 1)), (prov[:-1], prov[1:]))]
    for p, q in np.concatenate(links).tolist():
        if p in region and region.get(q) == region[p]:
            parent[root(p)] = root(q)
    for ln in read(mapdir / 'adjacencies.csv').splitlines()[1:]:
        q = [int(v) if v.strip().isdigit() else 0 for v in ln.split(';')[:2]]
        if len(q) == 2 and q[0] in region and region.get(q[1]) == region[q[0]]:
            parent[root(q[0])] = root(q[1])
    groups = defaultdict(lambda: defaultdict(list))
    for p, r in region.items():
        if p in present:
            groups[r][root(p)].append(p)
    report('strategic region with sea in separate pieces',
           [f'region {r}: {sorted(map(len, g.values()))} provinces, apart: {sorted(min(g.values(), key=len))[:6]}'
            for r, g in sorted(groups.items())
            if len(g) > 1 and any(typ.get(p) == 'sea' for v in g.values() for p in v)])

    # 11. single-pixel pieces and tiny provinces (warning only)
    lone = np.ones(prov.shape, bool)
    lone[1:] &= prov[1:] != prov[:-1]
    lone[:-1] &= prov[1:] != prov[:-1]
    lone[:, 1:] &= prov[:, 1:] != prov[:, :-1]
    lone[:, :-1] &= prov[:, 1:] != prov[:, :-1]
    warn('single-pixel pieces', [f'province {prov[y, x]} at {at(y, x)}' for y, x in np.argwhere(lone)])
    warn(f'provinces under {min_pixels} px',
         [f'province {pid} ({typ.get(pid)}): {n} px'
          for n, pid in sorted((n, pid) for pid, n in pixels.items() if n < min_pixels)])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', default='.', help='repo or mod root')
    ap.add_argument('--details', type=int, default=10,
                    help='max detail lines per violation type')
    ap.add_argument('--no-image', action='store_true',
                    help='skip the provinces.bmp checks')
    ap.add_argument('--min-pixels', type=int, default=8,
                    help='WARN for provinces smaller than this')
    args = ap.parse_args()

    base = Path(args.base).resolve()
    if (base / 'bakasekai').is_dir():
        base = base / 'bakasekai'
    bad = 0
    D = args.details

    def report(label, problems):
        nonlocal bad
        if problems:
            bad += 1
            print(f'NG {label}: {len(problems)}')
            for p in problems[:D]:
                print(f'   - {p}')
            if len(problems) > D:
                print(f'   - ... {len(problems) - D} more')
        else:
            print(f'OK {label}')

    def warn(label, problems):
        if problems:
            print(f'WARN {label}: {len(problems)}')
            for p in problems[:D]:
                print(f'   - {p}')
            if len(problems) > D:
                print(f'   - ... {len(problems) - D} more')
        else:
            print(f'OK {label}')

    # --- definition.csv ---
    defs = {}                        # id -> columns (rows with 8 columns)
    defids = set()
    dup_ids, dup_rgb = [], []
    rgb_seen = {}
    def_csv = base / 'map' / 'definition.csv'
    if def_csv.exists():
        for ln, line in enumerate(read(def_csv).splitlines(), 1):
            parts = line.split(';')
            if len(parts) < 4 or not parts[0].strip().isdigit():
                continue
            pid = int(parts[0])
            if pid in defids:
                dup_ids.append(f'province {pid} (line {ln})')
            defids.add(pid)
            if len(parts) >= 8:
                defs[pid] = [x.strip() for x in parts]
            rgb = tuple(parts[1:4])
            if pid != 0:
                if rgb in rgb_seen:
                    dup_rgb.append(f'RGB {";".join(rgb)}: province {rgb_seen[rgb]} and {pid}')
                else:
                    rgb_seen[rgb] = pid
        report('definition.csv duplicate ids', dup_ids)
        report('definition.csv duplicate colors', dup_rgb)
    else:
        print(f'?? definition.csv not found under {base}/map')

    # --- strategic regions ---
    sr_dir = base / 'map' / 'strategicregions'
    region_ids = defaultdict(list)   # id -> [files]
    prov_region = defaultdict(list)  # province -> [region files]
    missing_sr = []
    for f in sorted(sr_dir.glob('*.txt')):
        text = strip_comments(read(f))
        m = ID_RE.search(text)
        if m:
            region_ids[int(m.group(1))].append(f.name)
        for p in collect_provinces(text):
            prov_region[p].append(f.name)
            if defids and p not in defids:
                missing_sr.append(f'province {p} in {f.name}')
    report('strategic region id duplicates',
           [f'id {i}: {" / ".join(fs)}' for i, fs in sorted(region_ids.items()) if len(fs) > 1])
    report('province in multiple strategic regions',
           [f'province {p}: {" / ".join(sorted(set(fs)))}'
            for p, fs in sorted(prov_region.items()) if len(set(fs)) > 1 or len(fs) > 1])
    report('strategic region provinces missing from definition.csv', missing_sr)

    # --- states ---
    st_dir = base / 'history' / 'states'
    prov_state = defaultdict(list)
    state_provs = {}
    missing_st = []
    for f in sorted(st_dir.glob('*.txt')):
        text = strip_comments(read(f))
        state_provs[f.name] = collect_provinces(text)
        for p in state_provs[f.name]:
            prov_state[p].append(f.name)
            if defids and p not in defids:
                missing_st.append(f'province {p} in {f.name}')
    report('province in multiple states',
           [f'province {p}: {" / ".join(sorted(set(fs)))}'
            for p, fs in sorted(prov_state.items()) if len(fs) > 1])
    report('state provinces missing from definition.csv', missing_st)

    # --- coverage ---
    if defs:
        report('land provinces in no state',
               [f'province {p}' for p, r in sorted(defs.items())
                if p and r[4] == 'land' and p not in prov_state])
        report('sea provinces in a state',
               [f'province {p}: {" / ".join(sorted(set(prov_state[p])))}'
                for p, r in sorted(defs.items()) if r[4] == 'sea' and p in prov_state])
        split = []
        for f, ps in sorted(state_provs.items()):
            regions = sorted({r for p in ps for r in prov_region.get(p, [])
                              if defs.get(p, [''] * 5)[4] == 'land'})
            if len(regions) > 1:
                split.append(f'{f}: {" / ".join(regions)}')
        report('state split across strategic regions', split)
        report('provinces in no strategic region',
               [f'province {p} ({r[4]})' for p, r in sorted(defs.items())
                if p and p not in prov_region])

    # --- images ---
    if not args.no_image and defs:
        check_images(base, defs, report, warn, args.min_pixels)

    print(f'## {"NG: fix before launching" if bad else "all map invariants OK"}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
