"""The portraits still to be made, as a spreadsheet and a short overview.  usage: python3 tools/characters/image_list.py

Reads images.json (written by make_characters.py), licences.json (licence and author of every suggested picture, from
Wikimedia Commons) and existing.txt (older characters without a picture of their own)."""
import csv, json, re
from collections import Counter
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
MOD = HERE.parents[1] / 'bakasekai'
ART = MOD / 'gfx/leaders/BSM'
images = json.load(open(HERE / 'images.json', encoding='utf-8'))
lic = json.load(open(HERE / 'licences.json', encoding='utf-8'))
names = {}
for f in (MOD / 'localisation/japanese').rglob('*.yml'):
    for m in re.finditer(r'^\s*([A-Z]\w\w(?:_\w+)?):\d*\s+"([^"]+)"', f.read_text(encoding='utf-8-sig'), re.M):
        names[m[1]] = m[2]
owners = {re.search(r'owner\s*=\s*(\w+)', re.sub(r'#.*', '', f.read_text(encoding='utf-8-sig')))[1] for f in (MOD / 'history/states').glob('*.txt')}
rows = []
for x in images:
    if (ART / f'{x["key"]}.dds').exists():
        continue
    onmap, head = x['tag'] in owners, x['kind'] == '国家元首'
    prio = 'A' if onmap and head else 'B' if head else 'C' if onmap else 'D'
    l = lic.get(x['image'], {}) if x['image'] else {}
    free = bool(re.match(r'Public domain|CC0|No restrictions|Copyrighted free use|PDM', l.get('l', '')))
    note = ('BSM独自の人物。絵を描き起こす' if x['wd'] == '架空' else '候補なし。別に探すか描き起こす' if not x['image']
            else '' if free else 'ライセンスの確認が必要' if not l.get('l') else '作者名の表示が必要')
    small = '' if head else f'gfx/leaders/BSM/{x["key"]}_small.dds'
    rows.append([prio, x['tag'], names.get(x['tag'], ''), x['kind'], x['ja'], x['en'], x['years'], f'gfx/leaders/BSM/{x["key"]}.dds', small,
                 'https://commons.wikimedia.org/wiki/File:' + quote(x['image'].replace(' ', '_')) if x['image'] else '', l.get('l', ''), l.get('a', ''),
                 f'{l["w"]}x{l["h"]}' if l.get('w') else '', f'https://www.wikidata.org/wiki/{x["wd"]}' if x['wd'][:1] == 'Q' else '', note])
for l in (HERE / 'existing.txt').read_text(encoding='utf-8').splitlines():
    if l and l[0] != '#':
        tag, key, ja, sprite, why = [c.strip() for c in l.split(' | ')]
        rows.append(['E', tag, names.get(tag, ''), '既存の人物', ja, key, '', sprite, '', '', '', '', '', '', why])
rows.sort(key=lambda r: (r[0], r[1], r[3] != '国家元首'))
head = ['優先度', 'タグ', '国名', '役割', '人物', '英語名・キー', '生没年', '置くファイル（大 156x210）', '置くファイル（小 65x67）', '候補の画像', 'ライセンス', '作者', '元の大きさ', 'Wikidata', '備考']
with open(HERE / 'images.csv', 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows([head] + rows)
c = Counter(r[0] for r in rows)
have = Counter(r[0] for r in rows if r[9])
text = f"""# 追加すべき画像の一覧

全{len(rows)}件の詳細（置く場所、候補の画像、ライセンス、作者）は [images.csv](images.csv)。この2つは `image_list.py` が作る。

| 優先度 | 内容 | 件数 | 候補の画像あり |
|---|---|---|---|
| A | 開始時に地図にある国の国家元首 | {c['A']} | {have['A']} |
| B | 地図にまだない国（独立・分裂で出る国）の国家元首 | {c['B']} | {have['B']} |
| C | 地図にある国の将軍・提督・政治家 | {c['C']} | {have['C']} |
| D | 地図にまだない国の将軍・提督・政治家 | {c['D']} | {have['D']} |
| E | 前からいる人物で、自分の画像がないもの | {c['E']} | {have['E']} |

いまは全員に本体の汎用の肖像を当ててあるので、画像がなくてもゲームは動く。

## 画像の入れ方

1. 大きい肖像は 156x210、顧問と指揮官の小さい絵は 65x67 の DDS にする。どちらも4の倍数ではないので、ミップマップは付けない（1.20 ではエラーになる）。
2. 一覧の「置くファイル」の名前で `bakasekai/gfx/leaders/BSM/` に置く。小さい絵は省いてもよい。
3. `python3 tools/characters/make_characters.py` を動かすと、置いた分だけ汎用の肖像と入れ替わる。続けて `image_list.py` を動かすと一覧からも消える。

ライセンスが「作者名の表示が必要」のものは、使うときに作者とライセンスを `bakasekai/gfx/leaders/BSM/CREDITS.txt` などに書く。

## 優先度 A

| タグ | 国 | 人物 | 生没年 | 候補 | 備考 |
|---|---|---|---|---|---|
""" + ''.join(f'| {r[1]} | {r[2]} | {r[4]} | {r[6]} | {f"[{r[10] or chr(0x753b)+chr(0x50cf)}]({r[9]})" if r[9] else "なし"} | {r[14]} |\n' for r in rows if r[0] == 'A') + """
## 優先度 E

| タグ | 人物 | いまの指定 | 状態 |
|---|---|---|---|
""" + ''.join(f'| {r[1]} | {r[4]} | `{r[7]}` | {r[14]} |\n' for r in rows if r[0] == 'E')
(HERE / 'images.md').write_text(text, encoding='utf-8')
print(dict(c), 'with a suggestion', dict(have))
