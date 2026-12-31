# 天候・勝利点・人口の調整

`map/strategicregions` の天候、`map/weatherpositions.txt`、`history/states` の勝利点と人口を、表から書き込む道具です。
どれも、もう一度実行しても変化しません（結果は同じになります）。

| 道具 | 表 | 書き込む先 |
|---|---|---|
| `apply_weather.py MOD VANILLA` | スクリプト内の `DONOR` `WARMER` `CUSTOM` | 戦略地域の `weather` だけ |
| `make_weatherpositions.py MOD` | なし（地図から計算） | `map/weatherpositions.txt` 全体 |
| `apply_victory_points.py MOD VANILLA [--dry] [-v]` | `victory_points.txt` `victory_point_names.txt` | 勝利点と `BSM_victory_points_l_*.yml` |
| `apply_population.py MOD [--dry]` | `population.txt` | `manpower` だけ |

`make_weatherpositions.py` と `apply_victory_points.py` は numpy・scipy・pillow を使います。

```bash
uv run --no-project --with numpy --with scipy --with pillow python3 tools/state_balance/apply_victory_points.py bakasekai "$VANILLA" --dry
```

## 決まり

- 勝利点は足すか上げるだけで、下げたり消したりしない。町は実際の緯度・経度で書き、動かした陸地（日本・朝鮮・四国・豪州・北極のポーランド）は `map_terrain/moved_fits.json` で写す。
- 欧州で町の名前が付いた州は、`state_split/europe_seeds.py` の座標にその町の勝利点を置く。
- 人口の `pool` は合計を変えずに配り直す。国の合計を変えるのは `set` の行だけ。
- 作者が意図して付けた人口（`population.txt` の冒頭に列挙）は変えない。
- 北極航路の海域285〜290の氷は、航路の開通期（5〜10月）に合わせてある。航路の時期を変えたら `CUSTOM` も直す。
- 戦略地域や海域のプロビンスを変えたら `make_weatherpositions.py` を実行し直す。
- 勝利点や州のプロビンスを変えたら `map_terrain/make_positions.py` を実行し、`buildings.txt` を差し替える。建物の位置が別の州に残ると、開始時に落ちる（1プロビンスの移動で確認、終了コード11）。
