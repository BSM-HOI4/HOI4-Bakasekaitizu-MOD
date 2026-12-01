# GBR・LON・英連邦・没落した帝国 1936–1956年 長期シナリオ設計

## 1. 全体構成（1936〜1956年・約20年間）

世界大戦（WWII相当）が勃発するタイムラインでも、大戦が起きないまま平時・冷戦・武装中立が続くタイムラインでも完走できるよう、**大戦非依存（War-Agnostic）**の三本柱構造（左: 政治・外交 / 中央: 産業 / 右: 軍事）と 1936–1956 年長期展開を採用している。

| 対象 | NF 規模・配置 | 主要分岐・反応コンテンツ | イベント / ローカライズ / AI 規模 |
|---|---|---|---|
| **イギリス (`GBR`)** | **115 NF** (`pol` `x=1..32, y=0..11`, `ind` `x=36..38`, `mil` `x=42..48`, `cfp=(50,1950)`) | `y=2` の **非収束5分岐**（再合流なし）＋BSM固有イデオロギー遷移（9政体・任意サブ分岐）＋右翼ドヴァー／古代異常対外線 | `gbr_scenario`: **120** 定義（到達不能0）、日本語キー **918**、AI戦略計画 **9** 種 (`BSM_GBR_AI_BEHAVIOR`) |
| **ロンドン市庁 (`LON`)** | **42 NF** (`pol` `x=0..13`, `ind` `x=17..19`, `mil` `x=23..27`, `cfp=(50,1750)`) | 1936–1956市政・金融・テムズ防衛に加え、GBR 5路線反応NF 3本 (`LON_ts_city_exile_vault` 等) と 1947–56 歴代市長 | `LON`: **71** 定義（シナリオ到達 **60**）、日本語キー **334**、AI戦略計画 **4** 種 |
| **英連邦ドミニオン・関連12国** (`CAN`/`ZAF`/`AST`/`HRH`/`IND`/`ERO`/`MDV`/`JEY`/`GGY`/`GIB`/`IRE`/`POS`) | 新規/CW **293 NF**（既存 `AST_sew_*` 15・`HRH_focus_*` 13・原`POS` 51・`IND` 3系統DLC配置を完全保持、全 **15** ツリー構成で CFP 重複 0） | カナダ王室亡命受入、南ア・オーストリッチ＝アルビオン枢軸、アイルランド赤色連帯／800年防壁、豪州動乱対応、インド大英博物館コ・イ・ヌール返還要求、チャネル諸島・モルディブ・エロマンガ・ジブラルタル・ハットリバー・シーランド反応NF群 | 12カ国新規イベント/国民精神・日本語キー **1,530**、対象 **450 NF** アイコン一意率 `>=90%`（カスタム **67** 枚全消費）、14タグ合計 **48** AI戦略計画 |
| **没落した帝国 (`NPL` / `MON` / `SPL`)** | — | 1941+ 圧力蓄積 → 1946–54 覚醒＆極地天上の戦い → 共通ディシジョンで 1956 年決着 | `bsm_fallen_empire` + スーパーイベント `baka_super.10–12` (`BSM_FE_CRISIS_MODE`) |

### GBR 非収束 5 大政治路線（`y=2` 相互排他・再合流 0）
1. **`GBR_steady_as_she_goes` (`x=1..5`)**: 連邦コモンウェルス (`1A`, `democratic_ideology` / `socialism`・アトリー NHS)、立憲連邦 (`1B`, `constitutional_monarchy` / 任意 `conservative_democracy`・チャーチル / 1952 エリザベス2世戴冠)、本国孤立主義 (`1C`, `philanthropy` / `constitutional_monarchy`・ロンドン移転交渉・第二次滋賀通貨会議)。
2. **`GBR_the_kings_party` (`x=7..9`)**: エドワード8世王党派親政 (`rightneutrality` / `Kingdom`→`Empires` 又は `mythologicalism` / `Christianity`、外装タグ `GBR_royal_empire`)。
3. **`GBR_organize_the_blackshirts` (`x=11..13`)**: モズレー黒シャツ隊独裁 (`fascism_ideology` / 任意 `coastisim`、外装タグ `GBR_britannian_empire`)、自治領強制服従・欧州単一国家路線。
4. **`GBR_concessions_to_trade_unions` (`x=15..17`)**: 英国革命 (`GBR_crown_exiled_to_canada` でカナダ王室亡命発火) → `anarchism` (`Anarcho_syndicalism`・パンクハースト、`GBR_union_of_britain`) 又は `communism_ideology` (`leninism`・ポリット真理省、`GBR_peoples_britannia`)。
5. **`GBR_eccentric_britannia` (`x=20..22`)**: ブレッチリー暗号官僚制 (`technicalism` / `hightechnicalism` 又は `intellectualism` / `knowledge_intensiveism`・チューリング、大英博物館収奪 `GBR_museum_hoarding_active`) 又は愚策省・コーギー枢密院 (`stupidism` / `exclusionism`、外装タグ `GBR_perfidious_albion`)。

---

## 2. 没落した帝国（古代文明国家）の動向とスーパーイベント

### 修正した既存バグ
- [\_bsm\_fallen\_empire\_on\_actions.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/common/on_actions/_bsm_fallen_empire_on_actions.txt)：毎月の `fallen_empire.1` スパムを廃止し、`on_yearly` 駆動＋クールダウンへ移行。
- [\_bsm\_fallen\_empire\_effects.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/common/scripted_effects/_bsm_fallen_empire_effects.txt)：`bsm_fallen_empire_setup` の二重適用防止、技術ギフトの無限 `add_research_slot = 1`・無効 `category = all` 撤去。
- [\_bsm\_fallen\_empire\_triggers.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/common/scripted_triggers/_bsm_fallen_empire_triggers.txt)：システム管理タグ `XXX`（`management_system`）を全FE活動から除外。
- [bsm\_fallen\_empire\_l\_japanese.yml](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/localisation/japanese/bsm_fallen_empire_l_japanese.yml) と [\_bsm\_fallen\_empire\_l\_japanese.yml](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/localisation/japanese/bakasekai/_bsm_fallen_empire_l_japanese.yml) の重複キー解消・UTF-8 BOM統一。

### 危機パターンとゲームルール (`BSM_FE_CRISIS_MODE`)
1. **ゲームルール**（[bsm\_fallen\_empire\_rules.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/common/game_rules/bsm_fallen_empire_rules.txt)）：`DYNAMIC`（既定）／`FORCE_WAR_IN_HEAVEN`／`FORCE_GANDARA`／`COLD_OBSERVERS`
2. **スーパーイベント**（[BAKA\_SuperEvents.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/events/BAKA_SuperEvents.txt)、[BSM\_super.gui](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/interface/BSM_super.gui)、[BSM\_super.gfx](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/interface/BSM_super.gfx)）：
   - `baka_super.10`：ガンダーラ古帝国の覚醒 (`MON` 覚醒時)
   - `baka_super.11`：極地天上の戦い — 北極対南極 (`NPL` と `SPL` 対抗覚醒時)
   - `baka_super.12`：非同盟諸国連盟の反逆（各国イベント／NF／ディシジョンで初回結成時）
3. **共通ディシジョン**（[bsm\_fallen\_empire\_decisions.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/common/decisions/bsm_fallen_empire_decisions.txt)）：全ての通常国家が特使派遣・古代信号解析・自主抑止態勢・守護者協調・非同盟諸国連盟結成を実行可能。

---

## 3. 1947–1956年 歴代ロンドン市長の追加

[LON.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/common/characters/LON.txt)、[LON - Ireland.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/history/countries/LON%20-%20Ireland.txt)、[LON\_events.txt](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/events/LON_events.txt)（`LON.70`–`LON.79`）に以下の10名を追加し、1947–1956年の指導者空白を解消した。

| 年 | イベント | キャラクターID | 日本語名 |
|---|---|---|---|
| 1947 | `LON.70` | `LON_frederick_wells` | サー・フレデリック・ウェルズ |
| 1948 | `LON.71` | `LON_george_aylwen` | サー・ジョージ・エイルウェン |
| 1949 | `LON.72` | `LON_frederick_rowland` | サー・フレデリック・ローランド |
| 1950 | `LON.73` | `LON_denys_lowson` | サー・デニス・ローソン |
| 1951 | `LON.74` | `LON_leslie_boyce` | サー・レスリー・ボイス |
| 1952 | `LON.75` | `LON_rupert_de_la_bere` | サー・ルパート・デ・ラ・ベール |
| 1953 | `LON.76` | `LON_noel_bowater` | サー・ノエル・ボウアター |
| 1954 | `LON.77` | `LON_seymour_howard` | サー・シーモア・ハワード |
| 1955 | `LON.78` | `LON_cuthbert_ackroyd` | サー・カスバート・アクロイド |
| 1956+ | `LON.79` | `LON_cullum_welch` | サー・カラム・ウェルチ |

---

## 4. 検証範囲の区別

- **静的検証・モデル検証（実施済み）**：
  - [verify\_gbr\_commonwealth\_scenario.py](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/tools/verify_gbr_commonwealth_scenario.py)：GBR 5分岐非収束（`115` NF / `cfp=(50,1950)` 重複0 / `9` イデオロギー遷移）、`120` イベント到達性、トリガー/効果境界、`918` 日本語キー一意性・BOM、領土/同意モデル `10` ケース、FE/スーパーイベント/1947–56市長検査 PASS。
  - [verify\_london\_scenario.py](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/tools/verify_london_scenario.py)：LON `42` NF、`71` イベント（`60` 到達）、`334` キー、領土/外交モデル `8+15` ケース PASS。
  - [verify\_commonwealth\_nations.py](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/tools/verify_commonwealth_nations.py)：12カ国（`1,530` キー）＋全14カ国（`15` ツリー構成）三本柱配置・間隔・CFP重複0・カスタムアイコン `67` 種全消費（`450` NF）・`48` AI戦略計画・ゲームルール検査 PASS。
  - [validate\_mod.py](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/tools/validate_mod.py)：エラー `0`（既存の無関係な警告 `59` 件のみ）PASS。
- **HOI4実機検証（未実施）**：1936–1956年通しプレイでのイベント発火・GUI描画・AI挙動・セーブ互換性。
