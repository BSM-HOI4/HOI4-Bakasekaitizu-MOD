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

## rivers.bmp の規則

バニラ1.20.2の実データに合わせた。1px幅で上下左右につながり、水系ごとに始点（0）が1つ、支流の終点は合流（1）で本流の1画素に接する。太さは上流の長さで決め、割合をバニラに揃えた。川は province 境界を優先し、そのために実際の流路から約14pxまで離れてよい。境界に接する割合は 87%（バニラ 86%。境界の両側の画素を数える）。日本（本州・北海道・九州・四国）は Natural Earth に川がほとんどないので、`drain_rivers.py` が標高から水の流れを計算して補う。本数は同ファイルの `START` で変えられる（小さいほど多い）。運河は描かない。

## terrain.bmp の規則

陸地の約15%（日本・朝鮮・ポーランド・グリーンランド沿岸など）が、海の番号15のままだった。`make_terrain.py` は、その画素だけを `definition.csv` の地形種別に合う番号で塗る。番号の割合はバニラ1.20.2の実測値で、乾燥地の山は砂色、湿潤な山は高さで塗り分ける。`definition.csv` は変えないので、戦闘の地形には影響しない。

四国連邦（JSH）だけは `terrain_jsh.py` で、`definition.csv` の地形種別も実在の標高から決める。80m未満を平地、400m超を山岳、間を丘陵とし、province 内で過半を占める区分を採る（400m は、日本本土の丘陵 約270m と山岳 約530m の中間）。

## unitstacks / buildings の規則

- unitstacks: 0=中心、1〜8=隣接provinceの境界までの半分（南から順）、9・10・38=左右、11〜18=海戦用。距離はprovinceの大きさに比例する。
- buildings: 港と海provinceの組は元の `buildings.txt` を引き継ぐ。1.20で増えた `naval_supply_hub` と `naval_headquarters` も置く。末尾に改行を付けると、ゲームが不正な行として数える。
