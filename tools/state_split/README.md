# 欧州と朝鮮の州の細分化、領邦、ヴェストファーレン条約

分割前の `bakasekai/` に対して一度だけ、次の順に実行する（分割後に再実行しない。やり直すときは分割前のコミットの写しに対して行う）。

```bash
export PYTHONDONTWRITEBYTECODE=1
P="uv run --no-project --with numpy --with scipy python3"
$P tools/state_split/make_europe_table.py MOD      # europe_seeds.py の都市 -> europe_table.txt
$P tools/state_split/split_korea.py MOD            # 朝鮮のプロビンスを約2倍に、十三道の割り当て
$P tools/state_split/split_states.py MOD           # 州を分ける。states.json と州名も書く
python3 tools/state_split/update_refs.py MOD       # 既存スクリプト（ドイツ・朝鮮などの手直し分）
python3 tools/state_split/update_refs_europe.py MOD  # 既存スクリプト（欧州の一括分）
python3 tools/state_split/make_countries.py MOD    # 新しい国
python3 tools/state_split/make_state_weights.py MOD 分割前のコミット  # 州の数を分割前の数え方に直す重み
python3 tools/state_split/make_treaty.py MOD       # 条約の scripted_trigger / scripted_effect
uv run --no-project --with pillow python3 tools/state_split/draw_flags.py MOD 画像の置き場
python3 tools/state_split/make_owner_names.py MOD HOI4のフォルダ  # 本体の所有国ごとの州名を止める。本体の更新後にも実行
```

続けて `tools/map_terrain/make_rivers.py` と `make_positions.py`、最後に `check_map.py` と `check_positions.py`。

## 決まりごと

- 元の州IDは、勝利点が一番多い区画に残る。だから `controls_state = 16` のような既存の条件は「中心都市のある州」を指す。
- 欧州の州は元の州の中だけで分ける。旧神聖ローマ帝国の区画だけは、同じ国・同じ戦略地域の元の州を二つ以上またぐことがある。所有国は変わらない。
- 州の数で効き目が変わる仕組み（通貨の州数上限、州を失ったときの減少、政治力の負担、傭兵の上限、亡命政府の支援、AIの傀儡化の判断）は、`bsm_count_full_states` の `bsm_full_states`（分割前の数え方）を使う。新しく作るときも `num_owned_states` を直接使わない。
- 人口・資源・工場は面積と勝利点で分け、合計は変わらない。港・要塞・勝利点はプロビンスに付いていく。
- `hre_table.py` は旧神聖ローマ帝国の手作りの表、`europe_seeds.py` はそれ以外の欧州。タグ `-` は、敗れても元の国に残る土地。
- `principalities.txt` は新しい国の一覧（名前・種類・首都・旗を探した記事）。新しいタグは本体の旗や国名とも重ならないようにする。
- 旗は Wikimedia Commons の自由なライセンスの画像だけを使う（`fetch_flags.py`、出典は `flags.tsv`）。作者とライセンスは `bakasekai/gfx/flags/CREDITS_historic_flags.md`。

## アジアの州（`split_asia.py`）

`asia_seeds.txt` の都市で、アジアの州を欧州と同じ細かさに分けた（2027-01-01、一度だけ実行）。
順番は `split_asia.py MOD` → `update_refs_europe.py MOD asia` → `make_state_weights.py` → `make_owner_names.py` → `make_positions.py`。
条約（`make_treaty.py`）は欧州だけを対象にする。`states.json` にはアジアの州も入っているので、所有国の一覧 `EUROPE` で絞っている。

## インドの藩王国（`make_princes.py`）

一覧は `princes.txt`。印 `S` の藩王国は開始時から IND の従属国で、残りは独立のイベント（`bsm_ind_independence_events.txt`）で現れる。旗の出典は `flags_princes.tsv` と `bakasekai/gfx/flags/CREDITS_princely_flags.md`。
ゲーム本体は、ある国を従属国にすると、その国の従属国をすべて解放する。そのため開始時の従属は `GBR - Britain.txt` で、IND を GBR の従属国にした後に設定する。途中で IND の自治度が変わったときは、`_bsm_india_on_actions.txt` が印 `bsm_prince_of_india` の付いた藩王国を翌日戻す。

## 歴史的国境（`split_history.py`）

38度線・17度線、ポーランド分割（1772・1795）、立憲王国、1914年・1922年の独波国境、リガ条約、独ソ1939、ズデーテン、南北戦争、イランの英露協商などを、州の境でなぞれるようにした（2027-01-01、一度だけ実行）。

- 線と行政区画の組は `history_lines.py`、切り分けた州の名前は `history_table.txt`。現代の国境も線として使う。
- 線の両側に一定以上（面積の15%かつ80px、強い線は8%かつ55px）残る州だけを割る。それより小さい食い違いは残る。
- プロビンスの境も線に合わせて引き直す。1プロビンスの州ができないように、新しいプロビンスを切り出す（番号は `history_provinces.json`）。
- 位置は実在の緯度経度で測り、移動した朝鮮・ポーランド・にゃーメキシコは `moved_fits.json` で合わせる。南米は粗いままにする方針なので対象外。
- ペツァモ（722）は、地図の海岸が実際の国境より東にしかないので割らない。
- 順番は `split_history.py MOD NE_ADMIN1 apply` → `update_refs_europe.py MOD asia 2085` → `make_treaty.py` → `make_state_weights.py` → `make_owner_names.py` → `state_balance/apply_victory_points.py` → `make_positions.py`。`table` を付けると、今の州がまたいでいる線だけを表示する。

## 北方と南極の巨大な州

`split_north.py`（表は `north_table.txt`）で、4万pxを超える16州を47州に分けた。一度だけ実行する道具。
バフィン島は3プロビンスしかなく、分けると1プロビンス州ができるので、13532 を先に2つ（13532・15827）に切っている。
資源と工場は元の番号の州に残し、人口は面積で割ってから `state_balance/population.txt` で直す。
ベーリング海峡の東岸は、アラスカ463ではなくノーム1749になった（北極圏航路の条件もこの番号）。

## ヴェストファーレン条約

`bakasekai/events/_bsm_westphalia_events.txt` と `bakasekai/common/on_actions/_bsm_westphalia_on_actions.txt` は手書き。
欧州の国が降伏するか、国土を大きく失って（surrender_progress が 0.3 超）講和会議で敗れると、翌日、勝者のうち工業力が最大の国に条約のイベントが出る。承認すると、敗者が会議の前に持っていた領邦の州が
それぞれの国として独立する（敗者・その勝者・AIの勝者が持つ州が対象で、ほかのプレイヤーの取り分には触れない）。敗者の首都の州は残る。

`make_countries.py` と `make_princes.py` は国のファイルを書き直すので、動かしたあとに `python3 tools/characters/make_characters.py` で国家元首と将軍の登用を戻す。
