# 英連邦諸国 1936–1956 フルシナリオ・国家開発設計書

本書は、先行実装済みのイギリス本国（`GBR`・71 NF）およびロンドン市庁（`LON`・34 NF・1936–1956年歴代市長）を中核として、英連邦および関連諸国 12 カ国（`CAN`・`ZAF`・`AST`・`HRH`・`IND`・`ERO`・`MDV`・`JEY`・`GGY`・`GIB`・`IRE`・`POS`）に固有の政治・経済・軍事（陸/海/空）・外交・没落帝国危機（1946–1956年）コンテンツを実装した全体設計を記録する。

---

## 1. 全体サマリー（12カ国 + 中核2カ国）

| 国タグ | 主担当 | 新規/拡張NF数 | 既存NF保持 | イベント名前空間 (件数) | 国民精神数 | 日本語ローカライズ (`bakasekai/localisation/japanese/`) |
|---|---|---|---|---|---|---|
| `GBR` *(先行)* | イギリス本国 | 30 CW拡張 | 41 既存 (`71`合計) | `gbr_scenario` (`83`) | 既存+CW | `GBR_*` / `bsm_fallen_empire_l_japanese.yml` *(553 keys検証対象)* |
| `LON` *(先行)* | ロンドン市庁 | 18 拡張 | 16 既存 (`34`合計) | `LON` (`68`定義/`57`到達) | 既存+CW | `LON_scenario_*` *(276 keys検証対象)* |
| `CAN` | カナダ | 33 | — | `can_bsm` (`12`) | 16 | `CAN_scenario_l_japanese.yml` (`155` keys) |
| `ZAF` | 南アフリカ | 25 | — | `zaf_bsm` (`11`) | 10 | `ZAF_scenario_l_japanese.yml` (`125` keys) |
| `AST` | オーストラリア | 23 | 15 (`AST_sew_*`) | `ast_bsm` (`10`) | 9 | `AST_commonwealth_l_japanese.yml` (`108` keys) |
| `HRH` | ハット・リバー | 18 | 13 (`HRH_focus_*`) | `hrh_bsm` (`8`) | 6 | `HRH_commonwealth_l_japanese.yml` (`89` keys) |
| `IND` | インド | 20 (`15 shared + 5 base`) | Vanilla / `TfV` / `GoE`全保持 | `ind_cw` (`8`) | 7 | `IND_commonwealth_l_japanese.yml` (`96` keys) |
| `ERO` | エロマンガ諸島 | 21 | — | `ero_bsm` (`8`) | 7 | `ERO_scenario_l_japanese.yml` (`98` keys) |
| `MDV` | モルディブ | 23 | — | `mdv_bsm` (`8`) | 7 | `MDV_scenario_l_japanese.yml` (`105` keys) |
| `JEY` | ジャージー | 22 | — | `jey_bsm` (`8`) | 7 | `JEY_scenario_l_japanese.yml` (`102` keys) |
| `GGY` | ガーンジー | 22 | — | `ggy_bsm` (`8`) | 7 | `GGY_scenario_l_japanese.yml` (`102` keys) |
| `GIB` | ジブラルタル | 24 | — | `gib_bsm` (`8`) | 7 | `GIB_scenario_l_japanese.yml` (`108` keys) |
| `IRE` | アイルランド *(被解放想定)* | 24 | — | `ire_bsm` (`8`) | 7 | `IRE_scenario_l_japanese.yml` (`101` keys) |
| `POS` | シーランド公国 | 6 (`POS_cw_*`) | 51 (`sealand_focus`、`57`合計) | `pos_bsm` (`3`) | 3 | `POS_commonwealth_l_japanese.yml` (`29` keys) |

**12カ国新規追加計**: NF **261** 本、イベント **100** 件、国民精神 **93** 件、日本語ローカライズ **1,218** キー（他国・既存 `.yml` との重複 0）。

---

## 2. 四本柱シナリオ構造（1936–1956年・非戦時対応）

12カ国（および `POS` 拡張）は、すべて以下の共通設計原則に基づいて構築されている。

1. **非戦時プレイ完全対応（War-Agnostic Progression）**:
   - 大戦が勃発しない世界線でも 1936–1956 年のコンテンツが詰まらないよう、中・後期NFの `available` には裸の `has_war = yes` を使わず、`OR = { date > YYYY.1.1 has_war = yes }` や `has_global_flag = bsm_fe_crisis_active` を採用。
2. **政治路線（1936–1956年の内政分岐と人物刷新）**:
   - **立憲・英連邦維持 / 連邦自治拡大 / 固有イデオロギー維持・革新** の 3 系統分岐を基準に、`BSM` 正規イデオロギー（`democratic_ideology` / `constitutional_monarchy` / `neutrality_ideology` / `mythologicalism` 等）と対応指導者を連動。
   - **戦後1948–1956年指導者**: `CAN`（マッケンジー・キング → ルイ・サン＝ローラン / ディーフェンベーカー）、`ZAF`（オーストリッチ評議会 / スマッツ / ルツーリ / フェルウート）、`AST`（チフリー / ホルト）、`HRH`（キャスリー王家）、`IND`（ネルー / パテール）、`MDV`（アミン・ディディ / スルタン / ナシル内閣）、`JEY`（クータンシュ / ル・ケーヌ）、`GGY`（ヴィクター・キャリー / シャーウィル）、`GIB`（ジョシュア・ハッサン / ハリントン総督体制）、`IRE`（デ・ヴァレラ / ノートン）。
3. **経済路線（滋賀会議後の再建〜1950年代高度化）**:
   - 各国固有の特産・インフラ（例: カナダのサンローラン水路・鉱山、南アのウィットウォーターズランド金鉱とサソール石炭液化、豪州のスノーウィー・マウンテンズとエミュー共生産業、ハット・リバーの小麦・郵便切手、モルディブの乾鰹・自由貿易港、ジャージー牛・チャネル信託、ガーンジー温室トマト・潮汐発電、ジブラルタル乾ドック・ジェット空港、アイルランドのシャノン電化・IDA、シーランドの海賊放送と河口金融）を整備。
4. **軍事路線（陸・海・空ドクトリン＋1950年代レーダー/ジェット近代化）**:
   - 陸軍は `add_doctrine_cost_reduction` (`land_doctrine`) と精鋭歩兵/海兵/砲兵/機甲、海軍は `naval_doctrine` と護衛駆逐艦・船団防衛、空軍は `air_doctrine` と迎撃機・海洋哨戒・ジェット機へ接続。
   - 全要衝国家（`CAN`・`ZAF`・`AST`・`IND`・`MDV`・`JEY`・`GGY`・`GIB`・`IRE`・`POS`）に早期警戒レーダー網と対空防備を実装。
5. **外交・没落帝国危機（1946–1956年）**:
   - `GBR`・`LON` との安全保障・通商協定に加え、地域間二国間連携（`AST`–`HRH`、`JEY`–`GGY`、`MDV`–`IND`、`IRE`–`LON`/`GBR` 及び 119 州越境対話、`GIB`–`GBR` フォースH協定）を配置。
   - 1945年以降または `bsm_fe_crisis_active` 時に稼働する観測NF・ディシジョン・イベントにより、北極 DEW ライン、南氷洋、ヒマラヤ国境、インド洋ガン島、チャネル海峡、ヘラクレスの柱、ケルト海、ドッガーバンクから古代遺物資源 (`COUNTRY_resource_minor_artifacts`) と警戒態勢を確保できる。

---

## 3. 既存コンテンツ保護と `IND` 3系統 DLC レイアウト

### 3.1 `IND` (`IND_bsm_shared.txt` + `india_bsm_commonwealth.txt`) の 3 モード非干渉配置
`IND` は所有 DLC の有無によって異なるフォーカスツリーが選択されるため、`IND_cw_bsm_root`（子ツリー幅 `x-8 .. x+8`、`y=0..7`）に `offset` 条件を設定し、どの DLC 構成でも座標衝突が起きない位置へ自動配置している。

| DLC 構成 | 選択ツリー | 既存ツリー `x` 範囲 | `IND_cw_bsm_root` 実効 `x` | 子NF展開 `x` 範囲 |
|---|---|---|---|---|
| `Graveyard of Empires` 有効 (`GoE`) | `india_goe.txt` | `-85 .. 57` | `72` *(offset `0`)* | `64 .. 80` |
| `Together for Victory` のみ (`TfV & !GoE`) | `india.txt` | `-1 .. 39` | `52` *(offset `-20`)* | `44 .. 60` |
| DLC なし (`!TfV & !GoE`) | `india_bsm_commonwealth.txt` | `3 .. 9` | `22` *(offset `-50`)* | `14 .. 30` |

### 3.2 既存国家ツリーの完全保全
- **`AST` (`AST_second_emu_war.txt`)**: 第二次エミュー戦争ツリー `AST_sew_*` 15 NF (`x=3..11`) を無改変で保持し、`x=17..39` に `AST_cw_*` 23 NF を増設。
- **`HRH` (`HRH_First.txt`)**: 既存 `HRH_focus_*` 13 NF (`x=0..4`) を保持し、`x=9..28` に `HRH_cw_*` 18 NF を増設。
- **`POS` (`POS.txt`)**: 既存 `sealand_focus` 51 NF (`x=0..22`) を保持し、`x=26..30` に `POS_cw_*` 6 NF を増設（計 57 NF）。
- **`IRE` (`ireland.txt`)**: 解放・戦後独立国家として `113`・`134`・`135` 固定前提を置かず、`capital_scope` と `random_owned_controlled_state`、および `119` 州の所有者判定で安全に動作する設計。
- **固有 `common/characters/` の既存定義保持**: `JEY_ieutenant_Governor_of_Jersey`・`GGY_ieutenant_Governor_of_Guernsey`・`GIB_Charles_Harington`・`SAF_*`・`RAJ_*` 等をすべて保持したまま新指導者・司令官・顧問を `recruit_character` で登録。

---

## 4. NF アイコン資産設計と品質管理

英連邦一式 14 カ国（`GBR`・`LON` および新規/拡張 12 カ国、対象計 **366** NF）のフォーカスアイコンは、汎用アイコンの偏りを解消しつつ各国の視覚的アイデンティティを確立するため、既存 MOD 資産と新規合成 `.tga` 資産を組み合わせて全面刷新した。

- **カスタムアイコン生成パイプライン**:
  - 生成スクリプト: `tools/generate_bsm_cw_focus_icons.py`（既存の R56/BSM `.dds` 台座＋公式国旗 `bakasekai/gfx/flags/<TAG>.tga` を 2 倍超解像合成し、`96x88` 32bpp 非圧縮 RGBA `.tga` へダウンサンプル出力）
  - 出力資産（新規 **63** 枚＋同数の通常/`_shine` スプライト定義）:
    - `bakasekai/gfx/interface/goals/bsm_cw/*.tga`（63 ファイル）
    - `bakasekai/interface/BSM_cw_goals.gfx`
    - `bakasekai/interface/BSM_cw_goals_shine.gfx`
  - 4 カテゴリ構成:
    1. **国家紋章クレスト (`crest` × 14)**: 各国主要政治NF向け `GFX_BSM_cw_<tag>_charter`
    2. **固有象徴モチーフ (`badge_motif` × 26)**: 王立造幣局・ウィットウォーターズランド鉱脈・フォースH要塞・テムズ乾ドック等の固有紋章
    3. **二国間外交協定 (`dual_pact` × 9)**: 交差二国国旗シールド（`GBR–LON`、`JEY–GGY`、`AST–HRH`、`MDV–IND`、`IRE–LON`、`GIB–GBR`、`POS–GBR`、`CAN–GBR`、`ZAF–GBR`）
    4. **1946–1956年 没落帝国異常監視 (`anomaly` × 14)**: シアン発光リング付き電探＋国旗シールド `GFX_BSM_cw_<tag>_anomaly`
- **一括割り当て・非干渉検証**:
  - 割当スクリプト: `tools/apply_bsm_cw_focus_icons.py`（`AST_sew_*` 15本、`HRH_focus_*` 13本、原 `POS` 51本は無改変のまま、対象 366 NF の `icon =` のみを更新）
  - 対象 14 カ国すべてで **同一ツリー内アイコン重複 0（固有率 100%）**・**他国固有フォルダ（`fra/`・`bel/`・`aus/` 等）への誤参照 0**・全 63 種のカスタムアイコン全消費・全スプライトの `_shine` 対応を自動検証済み。

---

## 5. 検証ツールと確認境界

- **統合チェッカー**: `tools/verify_commonwealth_nations.py`
  - 12カ国の歴史・人物・NF・イベント・国民精神・ディシジョン・外交評価・AI戦略・日本語 `.yml` を構文解析し、NF座標重複・前提循環・`IND` 3モードDLC重複・イベント到達性・人物採用 (`recruit_character` / `promote_character`)・効果/トリガー境界・`clamp_variable var=`・期限付きフラグ `flag=`・ドクトリン区分・単一 UTF-8 BOM・全 `.yml` 横断の重複キー 0、さらに 63 枚の生成 `.tga` 規格（`96x88` 32bpp 非透過画素チェック）・`_shine` 1:1 整合・14カ国 366 NF アイコン重複/他国フォルダ混入 0 を検証。
- **既存チェッカー**: `tools/verify_london_scenario.py`・`tools/verify_gbr_commonwealth_scenario.py`・`tools/validate_mod.py bakasekai`
- **未検証項目（手動テスト推奨）**: HOI4 実機起動後の各カントリー選択画面表示、ゲーム内フォーカスツリーのアイコン実描画・シマー効果(`_shine`)・イベント発火・AI の 1936–1956 年通年挙動およびセーブ互換性。
