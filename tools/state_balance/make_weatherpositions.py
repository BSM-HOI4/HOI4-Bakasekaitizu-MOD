"""Place the weather effects of every strategic region inside that region (map/weatherpositions.txt).

usage: make_weatherpositions.py MOD
One to four points per region, as in the base game: well inside the region and far from each other.
"""
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'map_terrain'))
import geo  # noqa: E402

mod = Path(sys.argv[1])
pid, defs, _ = geo.load_provinces(mod)
height = geo.pix(geo.read_bmp(mod / 'map/heightmap.bmp'))
lut = np.zeros(max(defs) + 1, np.int32)
for f in (mod / 'map/strategicregions').glob('*.txt'):
    t = re.sub(r'#[^\n]*', '', f.read_text(encoding='utf-8-sig'))
    i = int(re.search(r'\bid\s*=\s*(\d+)', t)[1])
    for p in re.search(r'provinces\s*=\s*\{([^}]*)\}', t)[1].split():
        lut[int(p)] = i
region = lut[pid]
lines = []
for i, box in enumerate(nd.find_objects(region), 1):
    if box is None:
        continue
    m = region[box] == i
    area = int(m.sum())
    n = 1 if area < 3000 else 2 if area < 60000 else 3 if area < 120000 else 4
    inside = nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    yy, xx = np.nonzero(m)
    d = inside[yy, xx]
    far = np.full(len(yy), np.inf)
    for _ in range(n):
        k = int(np.argmax(np.minimum(d, 0.35 * far)))
        y, x = yy[k], xx[k]
        far = np.minimum(far, np.hypot(yy - y, xx - x))
        row, col = y + box[0].start, x + box[1].start
        h = max(9.9, height[row, col] / 10 + 0.4)
        lines.append(f"{i};{col + 0.5:.2f};{h:.2f};{geo.H - row - 0.5:.2f};{'big' if area / n > 6000 else 'small'}")
(mod / 'map/weatherpositions.txt').write_text('\n'.join(lines) + '\n', newline='\n')
print(len(lines), 'points')
