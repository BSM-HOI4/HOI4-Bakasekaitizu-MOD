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

## 北方と南極の巨大な州

`split_north.py`（表は `north_table.txt`）で、4万pxを超える16州を47州に分けた。一度だけ実行する道具。
バフィン島は3プロビンスしかなく、分けると1プロビンス州ができるので、13532 を先に2つ（13532・15827）に切っている。
資源と工場は元の番号の州に残し、人口は面積で割ってから `state_balance/population.txt` で直す。
ベーリング海峡の東岸は、アラスカ463ではなくノーム1749になった（北極圏航路の条件もこの番号）。

## ヴェストファーレン条約

`bakasekai/events/_bsm_westphalia_events.txt` と `bakasekai/common/on_actions/_bsm_westphalia_on_actions.txt` は手書き。
欧州の国が降伏するか、国土を大きく失って（surrender_progress が 0.3 超）講和会議で敗れると、翌日、勝者のうち工業力が最大の国に条約のイベントが出る。承認すると、敗者が会議の前に持っていた領邦の州が
それぞれの国として独立する（敗者・その勝者・AIの勝者が持つ州が対象で、ほかのプレイヤーの取り分には触れない）。敗者の首都の州は残る。
