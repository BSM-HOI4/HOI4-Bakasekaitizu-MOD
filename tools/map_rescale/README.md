# マップの縦縮尺変換（2026-12-30）

5120x2560 のまま、行だけを並べ替えて縮尺を変える。列（経度）・province ID・state・戦略地域は変えない。

## 配分

| 範囲 | 変換前 | 変換後 |
|---|---|---|
| 北緯84.5度〜赤道 | 1385行 | 1633行（`k/cos(lat)^p`、p≈0.63、北緯70度以北は密度一定） |
| 赤道〜南緯57度（南極の継ぎ目 y=2192） | 807行 | 807行（そのまま） |
| 南極（継ぎ目から下） | 368行 | 120行 |

- 行と緯度の対応は、緯度が分かっている19島の上下端から3次式で当てはめた（`calib_landmarks.json`、`calib_coef.npy`、誤差はRMSで0.27度）。

## 実行

```bash
uv run --no-project --with numpy --with pillow python3 tools/map_rescale/convert.py <元のマップを含むMODフォルダ> <出力先> tools/map_rescale/calib_coef.npy 120 70
```

- 入力は変換前のマップ。変換済みのファイルに再度かけると二重にかかる。変換前のファイルは、このbranchの基点（`develop`）の git 履歴から取り出す。
- 引数の 120 は南極の行数、70 は密度を一定にする緯度。
- `<出力先>/map/` に書き出し、`convert_log.json` に修正の記録を残す。
- 変換後は `check_map.py` と、キャッシュを削除しての2回起動で確認する。

## ファイルごとの扱い

- **provinces.bmp**: 最近傍の行を写す。南極で起きる問題は自動で直す（消えたprovince、X字交差、1pxの欠片、1pxに縮んだprovince、新しく海に接した陸province）。
- **heightmap.bmp**: 伸ばす部分は線形補間、縮める部分は平均。陸は96以上、海は94以下に揃える。
- **world_normal.bmp**: 新しいheightmapから作り直す。勾配の係数はバニラ1.20.2から求めた。
- **rivers.bmp**: 川は描かれていない（海と陸の塗り分けだけ）。塗り分けをprovincesから作り直す。川を描き直すときは、この変換の後に行う。
- **terrain / trees / cities.bmp**: 最近傍の行を写す。
- **colormap DDS**: 補間してからDXT5で書き出す。
- **座標**（unitstacks、buildings、weatherpositions、ambient_object、adjacenciesのstart_yとstop_y）:
  - 元の行を写した新しい行のうち真ん中の行に移し、行内の小数位置は保つ。
  - 南極で行が落ちた点だけは、元のprovince（buildingsはstate）の近くのピクセルへ寄せる。
