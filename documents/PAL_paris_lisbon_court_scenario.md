# パリ（リスボン宮廷）シナリオ案

タグは `PAL`。1936年1月1日開始。国家方針樹、決定、固有イベント、国民精神、通貨トークンは未作成である。指導者 `PALIS`（パリ議会）と国旗 `PAL.tga`、陸海空 OOB は既存。この案は FRA・ESP シナリオ文書で確定した関係正史と、既存の領有・保証・コアを継承する導入案である。

## 地図

ポルトガル本土全域を領有する。首都はリスボン（州112、city、海軍基地8、タングステン50、`PAL`・`ESP` 二重コア）。残る保有州はポルト（州180、large_town、`PAL`・`ESP`）、グアルダ（州181、town、`PAL`・`ESP`）、ベジャ（州179、rural、`PAL`・`ESP`）、サンタレン（州795、rural、`PAL`・`ESP`）、マデイラ（州697、small_island、`PAL` 単独）の五州である。

「パリ」を名乗りながらパリを持たない。本来の中枢であるイル＝ド＝フランス（州16）には `FRA`・`PAL` の二重コアが残り、`FRA` が領有する。このコアがパリ議会の「正統性の権利書」であり、FRA 側の `FRA_pal_separation` 系または PAL 側の売却選択で初めて剥がれる。

陸の接点は `FRA` のイベリア諸州のみで、四周は FRA と大西洋に囲まれる。大西洋上の隣接勢力は、アゾレス（州698）・ギアナ（州309・310・687・972）・ゴア（州321）にコアを持つ `PRT`（ポルトガル、首都アゾレス）と、カリブ沿岸五州に退く `ESP`（亡命スペイン、リスボンを含む PAL 四州にコアを持つ）である。

## 開幕

正式名称は「パリ」。化粧タグは未設定。与党は博愛主義（`philanthropy`）で支持率60、民主20、ファシズム・共産各10。元首は個人ではなく議会組織 `PALIS`（パリ議会、サブイデオロギー `non_resistance`、選挙禁止）。`FRA` と `ITA` の双方から独立保障を受けている。

軍事は歩兵9個師団・騎兵1個旅団規模の陸軍（`PAL_1936`）、軽巡1・駆逐3・潜水2の亡命艦隊（`PAL_1936_naval`、母港リスボン・プロビンス11805）、小規模航空隊（`PAL_1936_air`）を持つ。技術は陸軍系が level_2 と小国としては高く、海軍は level_B。輸送船は100隻。開幕安定度0.75（LaR 環境では0.6・戦争支持0.15）。

`nc_PAL` トークンは未登録。表示単位は「リスボン・クラウン (Cr)」を案とし、実装時に `_bsm_nc_tokens` へ登録する。

## 立ち位置の確定済み正史（FRA文書より）

- パリ議会とは「本来の都であるパリの座を失ったままリスボンに逃れた宮廷」。州16の PAL コアは正統性の権利書。
- `FRA` の独立保障は皇帝が権利書の有効性を公認した証拠。
- 王冠の配分は `FRA_crown_seat`（-100〜+100、負がパリ宮廷・正がリスボン宮廷の優位）を FRA 側の正本変数とし、PAL 側の受容度は `PAL_crown_consent` を正本とする。両変数は FRA 側で既に実装済み。
- 結末は三つ。**王冠統合**（PAL が併合される）、**二重戴冠**（対等な同君連合）、**王冠分離**（PAL が州16コアを放棄し、保障を攻守同盟へ格上げ）。
- FRA から PAL への同意要請は `fra_scenario.10`（統合）と `fra_scenario.11`（分離）として実装済み。現状 PAL は選択肢を押すだけで、自ら仕掛ける手段も固有の思惑も持たない。
- ESP 側の `ESP_lisbon_question` は PAL へのリスボン交渉を予定するが、PAL 側の受け手イベントは未実装。

## 政治

パリ議会は一個の君主ではなく議席の集まりである。政治列はイデオロギー転向ではなく「亡命政権が何を正統と名乗るか」の四派閥を軸にする。議会派閥は国変数 `PAL_assembly_dominant`（0=博愛派・1=回帰派・2=宮廷派・3=民衆派）で管理し、決定で議席を動かす。

**博愛派**（開幕支配、philanthropy・non_resistance 維持）。権利書を「売り物」ではなく「担保」にする路線。中立の仲裁廷・亡命者銀行・亡命者会議の開催を通じて、FRA と ESP、PAL と PRT のあいだに裁く者として座る。戦争しない力で地位を確定する。

**回帰派**（パリ回帰を掲げる maximalist）。権利書の行使を主張し、二重戴冠を「リスボン側優位」に取るか、FRA が戦乱で沈む隙にイル＝ド＝フランスへ戻るかを狙う。正面戦争は自殺行為なので、列の効果は同意工作・ITA 保障の軍事化・FRA 内乱待ちに割く。終端は「パリ帰還」で、FRA の首都失陥か崩壊を条件とする。

**宮廷派**（リスボン宮廷）。「失われたパリではなく、得たリスボンを王座にする」路線。ポルトガル諸州の統合を進め、PRT の海外遺産の継承を名乗り、最終的に ESP のリスボンコアの棚上げと引き換えに「西イベリア宮廷」として自己を確立する。王冠分離を PAL 側から切り出せる列でもある。

**民衆派**（サンキュロットの亡霊）。議会の亡命貴族趣味に対する急進化。短い列で communism か fascism へ転向し、「民衆のパリ」をリスボンに仮設する。終端後は FRA・ESP 両方と緊張する挑発的小国となる。思想変更はこの列経由のみとし、開幕の philanthropy 体制を尊重する。

## 固有メカニクス：権利書と議席

国変数 `PAL_charter_legitimacy`（0〜100）を「権利書の正統性」として定義する。州16コアを保持している間だけ存在する資産であり、戴冠請願・亡命者会議・帝国継承の宣言といった外交行動の対価として消費する。権利書を放棄（分離・売却）すると変数は権利売却金（PP・UC・保障強化）へ一括転換される。

`PAL_crown_consent`（0〜100）は既存の王冠受容度としてそのまま使い、PAL 側の方針・決定・FRA からの陳情結果で上下する。PAL 側が `FRA_crown_seat` を直接動かすことはせず、FRA 側既存の `FRA_pal_consent_*` エフェクトを経由する。

`PAL_assembly_dominant`（0〜3）は「どの派閥が議場を取るか」の現在値。各派閥列の進行は「その派閥が dominant であること」を available 条件とし、決定「議席の割り振り」で政治力を払って移す。AI は開幕0（博愛派）から `ai_will_do` 既定の宮廷派か博愛派へ進む。

## 対FRA：王冠の受け手から請願者へ

既存の `fra_scenario.10`（統合要請）・`fra_scenario.11`（分離要請）は PAL が受け取るイベントとして維持し、PAL 側の方針進行に応じて既定回答の傾向を変える。PAL が PAL 側列で「二重戴冠希望」の旗を立てていれば同意要請に前向きに、「分離志向」なら統合要請を冷やす、という対応を `ai_chance` と flag で表現する。

逆方向として、PAL から FRA へ仕掛ける二つの請願イベントを新設する。いずれも90日間隔と PP コストを要する決定から発火し、FRA 側には承認・拒否の選択肢を残す。既存イベントと同じく「同意を取らずに結果を発生させない」構造にする。

**戴冠請願** `pal_scenario.2`：PAL が `PAL_crown_consent` 高かつ `FRA_crown_seat` がリスボン側に傾いた状態で、FRA へ二重戴冠を申し入れる。FRA が承認すれば既存の同君連合処理（FRA 側 `FRA_dual_coronation` 系と同じ扱い）へ合流し、拒否なら consent を減らし再請願コストが上がる。

**権利書売却** `pal_scenario.3`：PAL が宮廷派列を進めた状態で、州16の PAL コア放棄と引き換えに攻守同盟と産業共有を求める。FRA 承認時は既存 `fra_scenario.11.a` と同じ効果（`remove_state_core = 16`、相互保障・同盟格上げ）を PAL 側起点で発生させる。

PAL が統合要請を受け入れた場合は現行どおり `annex_country` で PAL は消滅する。プレイヤー PAL が選んだ場合は「王冠に還る」エピローグイベントで終わる扱いとし、PAL 側樹の終端は併合ではなく二重戴冠・分離・帰還・仲裁の四つに置く。

## 対ESP：亡命者の回廊

PAL は「フランスを追われた亡命者」、ESP は「イベリアを追われた亡命者」、PRT は「ポルトガルを追われた亡命者」であり、三者は本国を失った点で同型である。ESP の問題はリスボン四州の `ESP` コアである。PAL 側の選択は二つ。

**亡命者条約** `pal_scenario.5`：ESP が `ESP_lisbon_question` を完了済みで `ESP_FRA_rapport` が敵対方向にある場合、PAL から「リスボンコアの棚上げ」と「反FRAの亡命者協調」を申し入れる。ESP 同意で相互コア凍結（除去ではなく棚上げ合意の flag と意見改善）、拒否なら PAL 側は要塞化・FRA 提訴の列へ進む。ESP 側のコア自体は消さない。

**リスボン先取り**：ESP が復帰戦争を選んだ場合の予備列。PAL は FRA 保証枠内で沿岸要塞化と亡命艦隊の迎撃配置を取る。`ESP_french_gate` / `ESP_operation_return` の存在を前提条件に据える。

## 対PRT：もう一つのポルトガル

PRT はギアナ・ゴアを領有しアゾレスに首都を置くが、本土諸州にコアを持たない。PAL は本土を持ち海外を持たない。「本土のポルトガル」と「海外のポルトガル」を併せる案を PAL 側から切れる。

**二つのポルトガル協議** `pal_scenario.6`：宮廷派列の中盤以降、PRT に対して合邦協議を申し入れる。PRT 同意で PAL は PRT を併合せず同じ経済圏・防衛協約の関係（意見・貿易・保障の相互強化）に留め、アゾレス寄港権とギアナ通商の実利を取る。PRT が AI なら `PAL_charter_legitimacy` 高で承諾傾向を上げる。

**帝国継承の宣言** `pal_scenario.7`：PRT が消滅か自国の属国化した場合に限り、PAL が「ポルトガル帝国の継承宮廷」を宣言し、PRT の残存コアへ請求権を主張する代替分岐。PRT が健在な間は実行しない（PRT のコアを奪わない）。

## 対ITA・GBR・その他

- `ITA`：両国への保障国（FRA・PAL 双方を保障）。回帰派列では ITA 保障の軍事化（義勇軍・装備供与の要請）を、博愛派列では仲裁廷への列席要請を置く。
- `GBR`：海の向こうの第三保証国候補。亡命艦隊の寄港・観艦式の小列に留める。
- `ADR`：ESP・FRA 間の共治問題を PAL が仲裁廷列で席を持つ小口。解放済み ADR が存在する場合に限る。
- `FRA` 内の `CAT`/`GLC`/`NAV`/`ADU`/`OCC`/`BRI` 等の分離派コアとは絡まない。PAL は「失われた国」の側であり、他者のコア問題は ESP 経由でのみ扱う。

## 産業

**リスボン港**。海軍基地8の整備列。FRA 側の `FRA_lisbon_dock_concern` 合弁に対応する PAL 側の受け手として、王冠協調列では合弁拡張、対立列では港湾の自営化を置く。

**タングステン**。州112のタングステン50を核に「欧州の窓の地下資源」列。輸出と製錬の二枝。ESP・FRA 両方への供給交渉を産業層の rapport 変動に使う。

**ポルトワインとマデイラ**。州180・697の小列。消費財緩和と通商実利。亡命者の気晴らしという説明枠。

**亡命者送金**。在外フランス人亡命者からの送金・献金を PP と UC に変換する定期的決定枠。博愛派列で強化。

## 軍事

**亡命衛兵**。歩兵9個師団を衛兵化する質路線。要塞防御と人的節約。

**大西洋戦隊**。軽巡1・駆逐3・潜水2の小艦隊を「リスボン哨戒」として整備。FRA 合同艦隊（`FRA_lisbon_joint_fleet`）の PAL 側受け手。

**マデイラ要塞**。州697の沿岸要塞・飛行場拡張。大西洋の不沈空母という説明枠。

**義勇航空隊**。小規模航空隊の強化。回帰派列で FRA 領空への亡命宣伝飛行という説明枠を置く。

## 方針樹

接頭辞は `PAL_`。幹を上部中央、政治四列を左、外交（FRA・ESP・PRT・保証国）を右、産業・軍事を下部に置く。合計 **約60本** の中規模設計。効果の方向のみ固定する。

### 幹（4本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_parliament_opens` | — | — | 起点。議会開会。`PAL_charter_legitimacy` 初期化 |
| `PAL_charter_of_paris` | `PAL_parliament_opens` | — | 権利書の確認。州16コアの説明 |
| `PAL_court_without_crown` | `PAL_charter_of_paris` | — | 王のいない宮廷。`PAL_crown_consent` 初期化 |
| `PAL_two_guarantors` | `PAL_court_without_crown` | — | FRA・ITA 二保障の確認。外交列開放 |

### 博愛派列（7本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_philanthropy_hall` | `PAL_court_without_crown` | 他派閥列 | 博愛会堂。博愛派 dominant 化の確認 |
| `PAL_exiles_bank` | `PAL_philanthropy_hall` | — | 亡命者銀行。UC・PP |
| `PAL_letter_of_charter` | `PAL_exiles_bank` | — | 権利書の担保化。legitimacy 毎週加算 |
| `PAL_exiles_congress` | `PAL_letter_of_charter` | — | 亡命者会議。ESP・PRT 招待事件 |
| `PAL_arbitration_seat` | `PAL_exiles_congress` | — | 仲裁廷の常設。意見・安定方向 |
| `PAL_lisbon_conference` | `PAL_arbitration_seat` | — | リスボン会議。FRA-ESP 間の調停小口 |
| `PAL_court_of_nations` | `PAL_lisbon_conference` | — | 終端。西洋の仲裁廷。philanthropy 確定 |

### 回帰派列（8本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_returnist_faction` | `PAL_court_without_crown` | 他派閥列 | 回帰派の議場確保 |
| `PAL_charter_muster` | `PAL_returnist_faction` | — | 権利書の動員。legitimacy 加算 |
| `PAL_italian_shield` | `PAL_charter_muster` | — | ITA 保障の軍事化要請 |
| `PAL_crown_petition` | `PAL_charter_muster` | — | 戴冠請願の解禁（`pal_scenario.2` 決定） |
| `PAL_senior_throne` | `PAL_crown_petition` | — | リスボン側優位の戴冠。consent・seat 方向 |
| `PAL_paris_or_nothing` | `PAL_senior_throne` | — | 「パリか無か」。戦争支持・揺さぶり |
| `PAL_waiting_for_1648` | `PAL_paris_or_nothing` | — | FRA 内乱待ち。諜報・抵抗力方向 |
| `PAL_return_to_paris` | 上記 + FRA 崩壊か首都喪失 | — | 終端。パリ帰還。州16の回復 |

### 宮廷派列（7本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_lisbon_court` | `PAL_court_without_crown` | 他派閥列 | リスボン宮廷の宣言 |
| `PAL_portuguese_learn` | `PAL_lisbon_court` | — | ポルトガル語の宮廷。安定 |
| `PAL_azores_window` | `PAL_portuguese_learn` | — | アゾレスの窓。PRT 協議解禁 |
| `PAL_west_iberian_crown` | `PAL_azores_window` | — | 西イベリア宮廷。ESP コア棚上げ交渉 |
| `PAL_charter_sale` | `PAL_west_iberian_crown` | `PAL_senior_throne` | 権利書売却の解禁（`pal_scenario.3` 決定） |
| `PAL_crown_of_saint` | `PAL_charter_sale` | — | 聖者の王冠。legitimacy 転換完了 |
| `PAL_grand_lisbon` | `PAL_crown_of_saint` | — | 終端。大リスボン宮廷の確立 |

### 民衆派列（5本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_sans_culottes` | `PAL_court_without_crown` | 他派閥列 | 議場の急進化 |
| `PAL_peoples_tribune` | `PAL_sans_culottes` | — | 民衆護民官。communism 方向 |
| `PAL_jacobin_lisbon` | `PAL_peoples_tribune` | `PAL_nationalist_mob` | リスボンのジャコバン。communism 確定 |
| `PAL_nationalist_mob` | `PAL_sans_culottes` | `PAL_jacobin_lisbon` | 復讐の民衆。fascism 確定 |
| `PAL_peoples_paris` | どちらか | — | 終端。民衆のパリ（リスビン）仮設 |

### 外交列（9本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_crown_desk` | `PAL_two_guarantors` | — | 王冠問題の席。consent 管理開始 |
| `PAL_lisbon_envoy_fra` | `PAL_crown_desk` | — | 対FRA 特使。consent 加算方向 |
| `PAL_madeira_exchange` | `PAL_lisbon_envoy_fra` | — | マデイラ寄港の相互 |
| `PAL_exiles_corridor` | `PAL_crown_desk` | — | 亡命者の回廊。ESP 交渉解禁 |
| `PAL_lisbon_cores_treaty` | `PAL_exiles_corridor` | — | リスボンコア棚上げ条約（`pal_scenario.5`） |
| `PAL_two_portugueses` | `PAL_exiles_corridor` | — | 二つのポルトガル（`pal_scenario.6`） |
| `PAL_italian_guarantor` | `PAL_two_guarantors` | — | ITA 保障の確認 |
| `PAL_british_observer` | `PAL_italian_guarantor` | — | GBR 観艦・寄港の小枝 |
| `PAL_andorra_seat` | `PAL_lisbon_conference` or `PAL_lisbon_envoy_fra` | — | アンドラ仲裁席。ADR 解放済みが条件 |

### 産業列（8本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_lisbon_dockyard` | `PAL_parliament_opens` | — | リスボン港拡張 |
| `PAL_joint_dock_response` | `PAL_lisbon_dockyard` | `PAL_self_shipyard` | 合同船渠の受け手。FRA 合弁列と接続 |
| `PAL_self_shipyard` | `PAL_lisbon_dockyard` | `PAL_joint_dock_response` | 港湾自営化 |
| `PAL_tungsten_window` | `PAL_lisbon_dockyard` | — | タングステン輸出。資源・通商 |
| `PAL_wolfram_refinery` | `PAL_tungsten_window` | — | 製錬。軍需方向 |
| `PAL_port_wine` | `PAL_parliament_opens` | — | ポルトワイン。消費財緩和 |
| `PAL_madeira_cable` | `PAL_port_wine` | — | マデイラ中継。通商・諜報微増 |
| `PAL_emigrant_remit` | `PAL_port_wine` | — | 亡命者送金。UC・PP 定期 |

### 軍事列（8本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_exile_guard` | `PAL_two_guarantors` | — | 亡命衛兵。師団質方向 |
| `PAL_fortress_coast` | `PAL_exile_guard` | — | 沿岸要塞。防御方向 |
| `PAL_atlantic_squadron` | `PAL_exile_guard` | — | 大西洋戦隊。艦隊経験 |
| `PAL_joint_fleet_seat` | `PAL_atlantic_squadron` | — | FRA 合同艦隊の PAL 席 |
| `PAL_madeira_fort` | `PAL_atlantic_squadron` | — | マデイラ要塞化 |
| `PAL_volunteer_air` | `PAL_exile_guard` | — | 義勇航空隊 |
| `PAL_leaflet_squadron` | `PAL_volunteer_air` | — | 亡命宣伝飛行（回帰派で強化） |
| `PAL_last_enclave` | `PAL_fortress_coast` | — | 最後の飛び地。決死防御の精神 |

### 終局列（4本）

| ID | 前提 | 排他 | 効果の方向 |
| --- | --- | --- | --- |
| `PAL_twin_thrones` | `PAL_crown_petition` + FRA 承認 | — | 双玉座。二重戴冠の PAL 側確定 |
| `PAL_arbitration_final` | `PAL_court_of_nations` | — | 西洋の仲裁廷の確定 |
| `PAL_lisbon_empire` | `PAL_grand_lisbon` + PRT 協議成立 | — | 大リスボンの確定 |
| `PAL_home_at_last` | `PAL_return_to_paris` | — | パリに還る。国名・首都回復 |

合計: 4+7+8+7+5+9+8+8+4 = **約60本**。

## 実装時に残すもの

- 州16の `FRA`・`PAL` 二重コア。PAL 側からの剥奪は `pal_scenario.3`（売却）または既存 `fra_scenario.11.a`（分離同意）の効果に限定し、開幕は変えない。
- PAL 四州（112・179・180・181・795）の `PAL`・`ESP` 共存コア。`pal_scenario.5` は棚上げ合意でありコア除去ではない。
- `FRA_crown_seat` / `PAL_crown_consent` / `FRA_pal_consent_*` の既存実装。PAL 側は `FRA_crown_seat` を直接いじらず FRA 側エフェクト経由とする。
- `fra_scenario.10` / `fra_scenario.11` の既存効果（統合時 `annex_country`、分離時 `remove_state_core = 16` と相互保障）。PAL 側に既定回答傾向の flag（`PAL_prefers_coronation` / `PAL_prefers_separation` / `PAL_refuses_union`）を足し、両イベントの `ai_chance` で参照する形に留める。効果本体は書き換えない。
- `ESP_lisbon_question` と `esp_scenario.7` の既存構造。`pal_scenario.5` を新設して PAL 側の受け手を足すが、ESP 側の方針進行は変えない。
- `PRT` のアゾレス・ギアナ・ゴア領有とコア。`pal_scenario.7` の帝国継承宣言は PRT 消滅・属国化が条件で、健在な PRT のコアを剥がさない。
- `PALIS`（パリ議会）キャラクター、`philanthropy` 与党・選挙禁止、`PAL_1936` 系 OOB、`PAL.tga`、`_bsm_israeli_autonomies` の `original_tag = PAL` 参照、ITA・FRA の `give_guarantee = PAL`。
- 民衆派転向は `PAL_sans_culottes` 列経由のみ。開幕の philanthropy 体制を既定に戻さない。

## 要調査の残件

- `nc_PAL` トークン新設と `nc_FRA` 未定の整合（両国の通貨体系を同系にするか別建てにするか）。
- `PAL_assembly_dominant` の派閥番号割り当てと `ai_will_do` 既定値（博愛派から宮廷派へ進む既定が妥当か）。
- `fra_scenario.10` の統合受諾時にプレイヤー PAL をどう扱うか（エピローグで終了か、FRA 側協力政府として続行できる選択を増やすか）。
- `PAL_crown_consent` の正本スコープで FRA 側 `FRA_pal_consent_*` が PAL 変数を直接増減させる既存仕様と、PAL 側 self-managed 加算の競合調整。
- `_bsm_israeli_autonomies` における `original_tag = PAL` の許可式が PAL を ISR 属国として解放しうる点の扱い（パリ宮廷とレバント属国のタグ共有を維持するか、別タグ化するか）。
- `ESP` が `ESP_operation_return`（復帰戦争）を選んだ場合の PAL 側対応（FRA 保証枠内での参戦・白平和・亡命受け入れ）。
- `pal_scenario.6` の PRT 協議で、PRT AI の承諾判定に使う変数（`PAL_charter_legitimacy` 閾値か `opinion@` か）。
- 博愛派列の「亡命者会議」に招待するタグ範囲（ESP・PRT 以外に LON・HRH 等の亡命・抵抗勢力を含めるか）。
