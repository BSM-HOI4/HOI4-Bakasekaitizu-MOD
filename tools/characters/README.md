# 国家元首・将軍・提督・政治家

| ファイル | 内容 |
|---|---|
| `leaders.txt` | 国家元首の表。1行が1か国 |
| `people.txt` | 将軍・提督・政治家の表 |
| `make_characters.py` | 2つの表から人物、登用の行、日本語・英語の名前を書き出す |
| `image_list.py` | まだ画像がない人物の一覧 `images.md`・`images.csv` を書き出す |
| `licences.json` | 候補の画像のライセンスと作者（Wikimedia Commons） |
| `existing.txt` | 前からいる人物で、自分の画像がないもの |

```bash
python3 tools/characters/make_characters.py
python3 tools/characters/image_list.py
```

- 書き出し先は `common/characters/BSM_people.txt`、`localisation/*/bakasekai/bsm_people_l_*.yml`、`history/countries` の各ファイルの末尾（`# >>> tools/characters/make_characters.py` から `# <<<` まで）。この範囲は毎回作り直すので、手で直さず表を直す。
- `tools/state_split/make_countries.py` と `make_princes.py` は国のファイルを書き直すので、動かしたあとは `make_characters.py` も動かす。
- 人物は Wikidata と Wikipedia の史実の人で、1936年に存命の人から選んだ（NMR のモリーだけ故人）。将軍と政治家は、出生地がその国の領土にある人。ナチ党・親衛隊・ファシスト党・戦争犯罪に関わった人も、史実の再現として入れてある（`people.txt` の後半）。表で「架空」とあるのは BSM 独自の人物。
- 能力は作り物で、史実の評価ではない。技能はウィキペディアの言語版の数（20で2、45で3）、特性は年齢、顧問の特性は職業と政党から決めている。政党の指導者になるのは、各国の各イデオロギーグループで表の先頭にいる1人だけで、残りは顧問。
- 元首が表示されるのは、イデオロギーの種類が与党のグループに入っているときだけ。小文字の `conservatism` はどのグループにもないので、書くと元首が出ず、名前が自動生成される。
- 従属国の政体は、宗主国のファイルの `set_autonomy` や `puppet` で宗主国の政体に書き換わる。残したいときは、その後ろで `set_politics` をやり直す（GBR の藩王国、JPN の SCC）。
