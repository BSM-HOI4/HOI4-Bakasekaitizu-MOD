# インドの国家方針（Graveyard of Empires）の移植

`common/national_focus/india_goe.txt` は本体の方針ツリーのタグを IND に変えたもの。方針が呼ぶ国家精神・ディシジョン・イベントなどはBSMのフォルダに無かったので、`port.py` が本体から写す。

```bash
python3 tools/port_goe_india/port.py bakasekai HOI4のフォルダ
```

- 何度実行してもよい。書き出したファイルは手で直さず、`port.py` を直して作り直す（先頭行に印がある）。
- タグ・イデオロギー・州番号をBSMのものに置き換える。州の対応は `state_map.json`（本体の州 → 同じ場所にあるBSMの州）。州をさらに分けたら `inside` に新しい番号を足して実行し直す。
- BSMが既に定義しているものは写さない。
