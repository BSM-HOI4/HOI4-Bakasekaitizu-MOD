"""Commons pictures (fetch_flags.py) -> flags of the principalities.  usage: draw_flags.py MOD_DIR WORK_DIR [LIST.tsv CREDITS.md]

Flags are fitted to 82x52. Coats of arms, and flags that are square or upright, stand on a field in their own two main
colours. Also writes gfx/flags/CREDITS_historic_flags.md with the author and licence of every picture.
"""
import sys
from pathlib import Path

from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
mod, work = Path(sys.argv[1]), Path(sys.argv[2])
LIST, CREDITS = sys.argv[3:5] if len(sys.argv) > 4 else ('flags.tsv', 'CREDITS_historic_flags.md')
S = 6
SIZE = (82 * S, 52 * S)
TINCTURES = [(245, 245, 245), (200, 25, 40), (250, 205, 40), (25, 75, 165), (30, 125, 60), (110, 40, 110)]


def field(im):
    """the two heraldic colours that fill most of the picture"""
    n = [0] * len(TINCTURES)
    for r, g, b, a in im.resize((60, 60)).getdata():
        if a > 200 and r + g + b > 120:
            n[min(range(len(n)), key=lambda i: sum((x - y) ** 2 for x, y in zip(TINCTURES[i], (r, g, b))))] += 1
    a, b = sorted(range(len(n)), key=lambda i: -n[i])[:2]
    if n[b] < 0.06 * sum(n):
        b = a if a else 1
    out = Image.new('RGBA', SIZE, (*TINCTURES[a], 255))
    out.paste((*TINCTURES[b], 255), (0, SIZE[1] // 2, SIZE[0], SIZE[1]))
    return out


rows = [z.split('\t') for z in (HERE / LIST).read_text(encoding='utf-8').splitlines()]
for tag, kind, title, licence, author in rows:
    im = Image.open(work / f'{tag}.png').convert('RGBA')
    box = im.getchannel('A').getbbox()
    im = im.crop(box) if box else im
    ratio = im.width / im.height
    if kind == 'flag' and 1.15 < ratio < 2.6:
        base = Image.new('RGBA', SIZE, (245, 245, 245, 255))
        base.alpha_composite(im.resize(SIZE, Image.LANCZOS))
    else:
        base = field(im)
        h = int(SIZE[1] * .9)
        w = int(h * ratio)
        if w > SIZE[0] * .9:
            w = int(SIZE[0] * .9)
            h = int(w / ratio)
        im = im.resize((w, h), Image.LANCZOS)
        at = ((SIZE[0] - w) // 2, (SIZE[1] - h) // 2)
        rim = Image.new('RGBA', SIZE)
        rim.paste(im, at)
        edge = rim.getchannel('A').filter(ImageFilter.MaxFilter(2 * S + 1))
        base.paste((30, 30, 30, 255), (0, 0), edge)
        base.alpha_composite(rim)
    for sub, size in (('', (82, 52)), ('medium/', (41, 26)), ('small/', (10, 7))):
        base.resize(size, Image.LANCZOS).save(mod / f'gfx/flags/{sub}{tag}.tga')
(mod / f'gfx/flags/{CREDITS}').write_text(
    '# 歴史的な領邦の国旗の出典\n\nすべて Wikimedia Commons の画像を縮小・加工したもの。CC BY-SA の画像から作った旗は、同じライセンスで利用できる。\n\n'
    '| タグ | 元の画像 | 作者 | ライセンス |\n|---|---|---|---|\n'
    + ''.join(f'| {t} | [{f}](https://commons.wikimedia.org/wiki/File:{f.replace(" ", "_").replace("(", "%28").replace(")", "%29")}) | {a.replace("|", "/") or "-"} | {lic} |\n'
              for t, _, f, lic, a in rows), encoding='utf-8')
print(len(rows), 'flags drawn')
