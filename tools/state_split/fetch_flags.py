"""Get the flag (or arms) of every principality from Wikimedia Commons.  usage: fetch_flags.py CHOICE.json WORK_DIR [LIST.tsv]

CHOICE.json: {tag: [kind, Commons file name]} with kind 'flag' or 'arms'. Only files under a free licence are taken.
Writes WORK_DIR/<tag>.png and flags.tsv here (tag, kind, file, licence, author), the source for the credits.
"""
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wiki import api, get  # noqa: E402

choice, work = json.load(open(sys.argv[1])), Path(sys.argv[2])
work.mkdir(parents=True, exist_ok=True)
FREE = re.compile(r'^(public domain|pd|cc0|cc[ -]by|gfdl|attribution|copyrighted free use|fal|no restrictions|ogl|see below|mit)', re.I)
names = sorted({f for _, f in choice.values()})
info = {}
for i in range(0, len(names), 40):
    q = api('commons.wikimedia.org', action='query', redirects=1, titles='|'.join('File:' + n for n in names[i:i + 40]),
            prop='imageinfo', iiprop='url|extmetadata|size', iiurlwidth=250,
            iiextmetadatafilter='LicenseShortName|Artist|License')['query']
    to = {x['from']: x['to'] for k in ('normalized', 'redirects') for x in q.get(k, [])}
    page = {p['title']: p['imageinfo'][0] for p in q['pages'].values() if 'imageinfo' in p}
    for n in names[i:i + 40]:
        t = 'File:' + n
        for _ in range(3):
            t = to.get(t, t)
        if t in page:
            m = page[t]['extmetadata']
            plain = lambda k: ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', m.get(k, {}).get('value', ''))).split())  # noqa: E731
            info[n] = (page[t]['thumburl'], plain('LicenseShortName'), plain('Artist')[:120], t[5:])
rows = []
for tag, (kind, n) in sorted(choice.items()):
    if n not in info:
        print('missing on Commons:', tag, n, flush=True)
        continue
    url, licence, author, title = info[n]
    if not FREE.match(licence):
        print('not free:', tag, n, licence, flush=True)
        continue
    f = work / f'{tag}.png'
    src = work / f'{tag}.src'
    if not f.exists() or not src.exists() or src.read_text() != title:
        f.write_bytes(get(url, 1.0))
        src.write_text(title)
    rows.append((tag, kind, title, licence, author))
(HERE / (sys.argv[3] if len(sys.argv) > 3 else 'flags.tsv')).write_text(''.join('\t'.join(r) + '\n' for r in rows), encoding='utf-8')
print(len(rows), 'flags of', len(choice), flush=True)
