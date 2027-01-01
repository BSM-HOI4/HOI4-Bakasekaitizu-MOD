# 地形・川・配置の生成（2026-12-31）

実在の標高と川から heightmap / world_normal / rivers を作り、provinces と州から unitstacks / buildings を作り直す。にゃーメキシコ（NMX）は、島の形と province もニューメキシコ州に合わせて作り替える。`tools/map_rescale` の縮尺変換を終えたマップが対象。

## 元データ（リポジトリには入れていない）

- ETOPO 2022 60秒角 surface（NOAA、`ETOPO_2022_v1_60s_N90W180_surface.nc`、478,290,125バイト）
- Natural Earth 10m `ne_10m_rivers_lake_centerlines`（パブリックドメイン）

## 実行

`REF_ORIG` は、作り直す前の MOD フォルダ（commit 0b4791c7b の `bakasekai`）。`OUT` は空のフォルダ。

```bash
cd tools/map_terrain
cp -R REF_ORIG REF    # REF_ORIG = 元の MOD フォルダ。NMX の作り替えは REF の3ファイルに書き込まれる
uv run --no-project --with numpy --with scipy --with scikit-image --with pyshp python3 reshape_nmx.py REF_ORIG ne_10m_rivers_lake_centerlines REF
uv run --no-project --with numpy --with h5py python3 make_elev.py ETOPO.nc elev.npy
uv run --no-project --with numpy --with scipy --with scikit-image python3 register.py REF elev.npy elev_reg.npy registration.npy
uv run --no-project --with numpy --with scipy --with h5py python3 place_moved.py REF ETOPO.nc elev_reg.npy elev_fin.npy OUT
uv run --no-project --with numpy --with scipy --with h5py python3 drain_rivers.py ETOPO.nc OUT
uv run --no-project --with numpy --with scipy python3 make_heightmap.py REF elev_fin.npy OUT
uv run --no-project --with numpy --with scipy python3 make_terrain.py REF OUT/heightmap.bmp OUT/terrain.bmp
cp OUT/terrain.bmp REF/map/terrain.bmp
uv run --no-project --with numpy --with scipy --with h5py python3 terrain_jsh.py REF elev_fin.npy OUT/moved_mask.npy OUT    # definition.csv と terrain.bmp を書く
uv run --no-project --with numpy --with scipy --with scikit-image --with pyshp python3 make_rivers.py REF ne_10m_rivers_lake_centerlines elev_fin.npy OUT
uv run --no-project --with numpy --with scipy python3 make_positions.py REF OUT OUT
uv run --no-project --with numpy --with scipy python3 check_positions.py <OUTのファイルを入れたMODフォルダ>
```

provinces を細分化したあとは、`make_rivers.py`（川を新しい境界に寄せ直す）と `make_positions.py` を実行し直せばよい。標高は作り直さなくてよい。

## 位置合わせ

- `registration.npy` は、地図と実在の緯度経度のずれ（64px間隔）。縦は緯度によって最大約15px、横は0。`tools/map_rescale` の緯度校正に残っていた誤差を、地形の照合で補正している。

## 実在と違う場所にある陸地

`place_moved.py` の `MOVED` に登録したものは、実在の海岸線を BSM の形に重ねて、標高と川を一緒に移す（結果は `moved_fits.json`）。

| 陸地 | BSMでの位置 | 大きさ（実在比） |
|---|---|---|
| 本州・北海道・九州 | 東の太平洋 | 約1.5倍 |
| 朝鮮半島 | 南へ拡大 | 約1.7倍 |
| 四国（JSH） | オーストラリアの位置 | 約16倍 |
| オーストラリア・タスマニア | インド洋 | 等倍 |
| ハワイ島 | インド洋 | 等倍 |
| ポーランド | 北極海 | 約1.1倍（外形の範囲で合わせた） |
| ニューメキシコ州（NMX） | カリフォルニア半島の西 | 約0.9倍（外形の範囲で合わせ、海岸だけ低くした） |
| 沖縄・八重山・宮古・多良間・与那国・大東（州526） | NMX の北西 | 約2〜13倍。並びが南北逆なので、標高も南北を反転 |

## にゃーメキシコの作り替え（`reshape_nmx.py`）

- 島の外形を、元の島の外接範囲（80×79px）に収めたニューメキシコ州の輪郭にする。面積は 4,006px → 5,730px。
- 51個の province と7州の ID・色・所属はそのまま。境界はリオグランデ川・ペコス川などに沿わせ、港のある4つ（14543・14548・14550・14551）は沿岸に残す。
- `definition.csv` の coastal と地形、`terrain.bmp` の模様は、BSM の本土側ニューメキシコから写す。

登録していない架空の陸地（北極海の STATE_850〜852、香港府、新シンガポール群島など）は、元の高さのまま。海にある実在の陸地の跡（元の日本など）は、元の海底のまま。

## 島の移動（`move_islands.py`）

ガーンジー・ジャージー・レドンダ・ココス諸島を実在の位置に移した一度だけのスクリプト。provinces / heightmap / terrain / rivers と `definition.csv` の coastal を書き換える。再実行しない。

## 南米の描き直し（`samerica_states.py`、`reshape_samerica.py`、`apply_samerica.py`、`tidy_provinces.py`）

州を細かく分けるのではなく、州と province の輪郭を実在の第1級行政区画（県・州）に合わせる方針（2026-12-31、ユーザー指定）。州は 79 → 98。province の数と番号は変わらない。

- 元データは Natural Earth 10m `ne_10m_admin_1_states_provinces`（パブリックドメイン）と川の線。
- `samerica_states.py` が、どの行政区画をどの州にまとめるかの表。首都や港など48都市は、その province を実在の座標に固定する。
- province の境界は、州の輪郭、大きな川、行政区画の境界の順に沿わせる。BSM の国どうしの国境も、実在の境界に動いた。
- 299 フォークランド諸島と 996 チョノス諸島は対象外。
- 順番は `reshape_samerica.py MOD ADMIN1 RIVERS OUT` → `make_rivers.py`（南米の範囲だけ貼る）→ `apply_samerica.py MOD OUT` → `tidy_provinces.py MOD` → `make_state_weights.py` → `make_owner_names.py` → `make_positions.py`。一度だけのスクリプトなので再実行しない。

## 海の描き直し（`reshape_sea.py`、`apply_sea.py`）

海岸線は動かさず、海の province 3,464個を戦略地域ごとに並べ直した（2026-12-31）。海峡・運河・川・湖と、`adjacencies.csv` や `adjacency_rules.txt` に出てくる province は形を残す。

- 大きさをそろえ、海岸から25px以内は約2.2倍の密度にした。縦横比が3:1を超える province は187個から4個に減った。
- 地図の左右端（x=0）では必ず province を分ける。ゲームは外接矩形を折り返して測らないので、またぐと TOO LARGE BOX になる。
- 海を含む戦略地域は一続きにする。離れた province があると「マップのロードに失敗」の警告が出る。
- バレンツ海（46）をスヴァールバルとフランツ・ヨシフまで広げ、南米南端の63を太平洋側だけにし、大西洋側を新しい 284 アルゼンチン海にした。陸の地域に入っていた海は、隣の海に移した。
- `naval_terrain` は、本体と同じ海なら本体の値を残す（指定なしも本体どおり）。BSM が加えた海と、実際の水深と合わない海だけを直した。値は `apply_sea.py` の `TERRAIN`。
- `terrain.bmp` は本体と同じく、陸の模様が海に及ぶのは海岸から約3pxまで。その先は海の番号15。
- 順番は `reshape_sea.py MOD OUT` → `apply_sea.py MOD OUT` → `make_positions.py`。再実行しない。

## 海の細分化と海峡（`refine_sea.py`、`apply_refine.py`）

水深データ（ETOPO）を海図の代わりに使い、海の province を 3,735 → 4,174 個に分けた（2026-12-31、+439個）。既存の province を分けるだけで、海岸線と陸は変えない。

- 切り口は3種類。通行規則のある海峡の最も狭い所、大陸棚の縁（200m の等深線）、大きすぎる province（上限は沿岸 2,700px、外洋 4,600px、北極・南極 5,200px）。
- 海峡は、岸から岸までの線で両側の海を切り離し、その線をまたぐ組に `海;海;;-1;…;規則名` の行を付ける。海どうしの行は船の通行を、陸どうしの行は陸軍の通行を制限する。
- 運河（コリントス・アイルランド・カンソ）は `海;海;sea;陸province` の行。
- 新しい海域は 285〜302 の18個（カラ海、ラプテフ海、ケルト海など）。表は `apply_refine.py` の `SEAS`。
- 1つの province は1つの規則の `required_provinces` にしか書けない。アイコンも規則ごとに別の province にする（重なると error.log に出る）。
- 規則はあるが行を付けていないもの: カラ海峡（湖 13525 でふさがっている）、カルマル海峡・ジョホール海峡・バリ海峡・クイーンシャーロット海峡（陸でふさがっていて通り抜けられない）、ケベック海峡（位置が不明）、ブランスフィールド海峡（片側が島だけ）、ヴァージン海峡（周りがすべて開いていて意味がない）。
- 順番は `refine_sea.py MOD DEPTH OUT` → `apply_refine.py MOD DEPTH OUT` → `make_positions.py`。再実行しない。

## rivers.bmp の規則

バニラ1.20.2の実データに合わせた。1px幅で上下左右につながり、水系ごとに始点（0）が1つ、支流の終点は合流（1）で本流の1画素に接する。太さは上流の長さで決め、割合をバニラに揃えた。川は province 境界を優先し、そのために実際の流路から約14pxまで離れてよい。境界に接する割合は 87%（バニラ 86%。境界の両側の画素を数える）。日本（本州・北海道・九州・四国）は Natural Earth に川がほとんどないので、`drain_rivers.py` が標高から水の流れを計算して補う。本数は同ファイルの `START` で変えられる（小さいほど多い）。運河は描かない。

## terrain.bmp の規則

陸地の約15%（日本・朝鮮・ポーランド・グリーンランド沿岸など）が、海の番号15のままだった。`make_terrain.py` は、その画素だけを `definition.csv` の地形種別に合う番号で塗る。番号の割合はバニラ1.20.2の実測値で、乾燥地の山は砂色、湿潤な山は高さで塗り分ける。`definition.csv` は変えないので、戦闘の地形には影響しない。

四国連邦（JSH）だけは `terrain_jsh.py` で、`definition.csv` の地形種別も実在の標高から決める。80m未満を平地、400m超を山岳、間を丘陵とし、province 内で過半を占める区分を採る（400m は、日本本土の丘陵 約270m と山岳 約530m の中間）。

## unitstacks / buildings の規則

- unitstacks: 0=中心、1〜8=隣接provinceの境界までの半分（南から順）、9・10・38=左右、11〜18=海戦用。距離はprovinceの大きさに比例する。
- buildings: 港と海provinceの組は元の `buildings.txt` を引き継ぐ。1.20で増えた `naval_supply_hub` と `naval_headquarters` も置く。末尾に改行を付けると、ゲームが不正な行として数える。

## 海岸の仕上げ（`soften_coast.py`）

`make_heightmap.py` は実際の水深を使うので、移動した日本・朝鮮・四国や南極の岸が深海（71）に直接落ち、海岸線がゲームで階段状に見えた。
岸から離れるほど1pxにつき1ずつ深くなる浅瀬を付け（最低でも 93 − 距離）、海にはみ出した都市の模様も消す。陸の高さと海岸線は変えない。
何度実行してもよい。`make_heightmap.py` を使った後は、これも実行してから `make_positions.py` を実行する。

## 北米北部の境界を川に合わせる（`borders_to_rivers.py`）

アラスカとカナダ（北緯48度以北）は province 境が四角く、境に寄せた川が直角に曲がっていた。境のほうを Natural Earth の川へ寄せ直した（一度だけ実行、2026-12-31）。

- 川から24px以内の境だけを引き直す。海岸・湖・番号・色は変えない。西経141度や州境など実在の直線の境と、アラスカ・ブリティッシュコロンビアの外周は残す。
- 隣り合わなくなった province を通る鉄道は、間の province を経由させる（2本）。
- `make_rivers.py` は、この範囲（`NORTH`）では直線の境に寄せず、実際の流路を優先する。ほかの地域の川は変わらない。
- 順番は `borders_to_rivers.py MOD NE_RIVERS NE_ADMIN1` → `make_rivers.py` → `soften_coast.py` → `make_positions.py`。

## 朝鮮の海岸（`reshape_korea.py`）

朝鮮の海岸線を実際の1000万分の1の海岸線から引き直し、島を足した（一度だけ実行、2027-01-01）。地図上の朝鮮は拡大してあるので、位置は `moved_fits.json` で合わせる。
済州島と鬱陵島は独立した province にした。中国との陸の境は変えない。
順番は `reshape_korea.py MOD NE_ADMIN1 ETOPO.nc` → `make_rivers.py` → `soften_coast.py` → `make_positions.py`。
