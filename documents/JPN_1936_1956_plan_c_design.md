# JPN (日本) 1936–1956 大型フラッグシップ改修設計書 (Plan C 凍結仕様)

本仕様書は [HOI4-Bakasekaitizu-MOD](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD) における日本（`JPN`＋従属国 `JSH` コンパニオン＋予備タグ `JAP` 危機フック）の **Plan C（`GBR`/`FRA`/`ESP` 級 1936–1956 通史・非戦対応フラッグシップ改修）** の凍結契約である。並列実装トラックはすべて本書の識別子・座標・API規約を厳守すること。

---

## 1. 全体設計コンセプト（他大型MODエッセンス × バカ世界地図正史）

1. **コア世界観（[bsm_OE_l_japanese.yml](file:///Users/eightman/dev/hoi4/HOI4-Bakasekaitizu-MOD/bakasekai/localisation/japanese/bakasekai/bsm_OE_l_japanese.yml) 正史接続）**:
   - 1910年ハレー彗星騒動と国際酸素生成合弁会社（IGOC）破綻後の **滋賀会議（一刀氏主催）** で、地の利を活かして債務を処理し実質GDP世界1位・東亜連盟盟主・円（`bsm_nc_id = 4`）基軸国へ躍進した日本。
   - しかし急膨張の反動で **「滋賀バブルの歪み」「財閥硬直・省庁縦割り」「ゼロインフラ首都圏」「オセアニアへ飛んだ巨大四国 `JSH`（83州）」「瀬戸内に居座る `530 香港府`」「米西海岸沖へ漂着した沖縄 `526`」** という構造矛盾を抱えている。
2. **他大型MODからのメカニック統合**:
   - **TNO式**: 滋賀バブル歪み度と帳簿崩壊危機（安田危機オマージュ）／国政四派閥バランス／1940・44・48・52・56年の定期首相交代（戦後も止まらない政権劇）／専用スーパーイベント4本。
   - **Kaiserreich / Kaiserredux式**: 帝国議会法案・東亜連盟議会／陸海予算対立（`JPN_service_balance`）／8通りの多彩なイデオロギー分岐＆秘密崩壊ルート（`direct_democracy` 連邦再生 vs `stupidism`「日本？」再起動）。
   - **Red Flood式**: 進神党（天照大神）・縦長党（子午線帝国）・コミケ市民共和国といったBSM特有のトンデモ思想を、真面目な国家プロジェクト・制度設計として貫徹。
   - **Road to 56式**: 119本の冗長・半無効果だった軍事ツリー `JMNF` を高密度27 NFへ再編し、NSB/MtG装備バリアントと既存12 MIO・`1.19.*` グランドドクトリンへ直結。
3. **1936–1956 大戦非依存（War-Agnostic）**:
   - 中後期NF（1940s/1950s）と終盤危機は `OR = { date > YYYY.1.1 has_war = yes has_global_flag = bsm_fe_crisis_active }` 等を用い、平時・冷戦世界線でも1956年まで完走する。

---

## 2. 厳守すべき技術契約・ガードレール（実機・静的検証準拠）

- **イデオロギーは BSM 22 種のみ使用**（バニラ `democratic`/`communism`/`fascism`/`neutrality` 禁止）:
  `constitutional_monarchy` (`constitutional_emperor`), `democratic_ideology` (`liberalism`/`socialism`), `philanthropy` (`neutrality_democracy`), `rightneutrality` (`Empires`/`shogunate`), `mythologicalism` (`shinto`/`buddhism`), `longitudinalism` (`anti_horizontalism`), `technicalism` (`hightechnicalism`), `intellectualism` (`knowledge_intensiveism`), `futurism` (`paradise`), `civilism` (`urban_civicism`), `communism_ideology` (`marxism`/`leninism`), `direct_democracy` (`our_own_gov`), `stupidism` (`neoliberalism`/`exclusionism`), `fascism_ideology` (`fascism_ideology`), `neutrality_ideology` (`oligarchism`/`moderatism`).
- **数値スケール・型契約**:
  - `Cultural_Degree`: **`[-1.0, 1.0]` 小数スケール**（即時加算は `0.02`〜`0.05`、週次は `0.002`〜`0.005`、必ず `clamp_variable = { var = Cultural_Degree min = -1 max = 1 }`）。
  - `National_Unity_Power`: `min = -10000 max = 10000`。
  - Stellaris アセンションパーク: `bsm_stellaris_ascension_park_1` .. `bsm_stellaris_ascension_park_8`（`park_1` 単体は存在しない）。
  - 通貨システム: JPY は `bsm_nc_id = 4`（レート `149.0`）、TWD は `bsm_nc_id = 25`（`TWN` 保持）、CNY は `bsm_nc_id = 5`（`CHI` 保持）。通貨危機イベントは `nc.5`, `nc.10`, `nc.11`, `nc.12`。UC加減算は `set_temp_variable = { add_value = X } ucs_add_Unified_Currency = yes`。
  - `bsm_living_standard`, `bsm_nc_stability`, `bsm_nc_inflation`, `bsm_nc_union_convergence` は **国変数**（`add_to_variable` で操作し、`modifier = {}` 内に書かない）。
  - 経済同盟（EA）: 実プレイ方針は `global.bsm_ea_policy_@var:bsm_ea_sphere`（`0`=互恵 / `1`=収奪）および `bsm_ea_policy_mutual` / `bsm_ea_policy_extractive_leader` を使用。`ea_ai_benevolent`/`ea_ai_exploit` は AI 専用補助フラグとして併用。別経済圏作成・合流前には必ず `bsm_ea_leave_sphere = yes` を呼ぶ。既存東亜連盟拡張は `TARGET = { save_event_target_as = bsm_ea_recruit_target bsm_ea_recruit_promote = yes }`。
  - `UTP` 協定フラグ `UTP_jpn_accord_signed` は **`UTP` 側** に付与されるため、日本側トリガーでは `UTP = { has_country_flag = UTP_jpn_accord_signed }` を参照。
  - 従属国体系（`_bsm_jpn_subjects.txt`）:
    - 近代系（`bsm_jpn_modern_flag`）: `bsm_jpn_prefecture` → `bsm_jpn_tokubetsu_shi` → `bsm_jpn_tokubetsu_ku`（高吸上げ中央集権）。
    - 幕府系（`bsm_jpn_bakufu_flag`）: `bsm_jpn_tozama` → `bsm_jpn_han` → `bsm_jpn_fudai` → `bsm_jpn_tenryo` ＋ `bsm_jpn_ryoseikoku`（緩やかな封建自治）。
    - 全8段階ともUI手動変更不可（`can_take_level`/`can_lose_level = always = no`）なので、`set_autonomy` エフェクトでのみ遷移させる。
  - 没落帝国フラグ: `bsm_fe_first_awakened`/`bsm_fe_npl_awakened`/`bsm_fe_spl_awakened`/`bsm_fe_war_in_heaven_active`/`bsm_fe_crisis_active` は **global_flag**、`bsm_fe_non_aligned_member` は **country_flag**、`bsm_fe_scholarly_patronage` は **idea**、`bsm_fe_awakened_accord` は **opinion_modifier**。
  - Harvest 変数操作は必ず `has_game_rule = { rule = bsm_harvest_system_rule option = BSM_HARVEST_ENABLED }` でガード。
  - 構文・性能: 2 spaces、1行1命令、`clamp_variable`/`clamp_temp_variable` に `var =` 必須、期限付き `set_country_flag` に `flag =` 必須、トリガー内にエフェクト禁止、高頻度/月次トリガーで `any_state` / 無ガード `every_country` 禁止（`on_monthly` 内で `if = { limit = { original_tag = JPN } ... }` 限定）。
  - 非変更対象: `.wav` / `.ogg`、および `bakasekai/map/*`・州ファイルの `provinces = {}`。
  - 他国互換保護: `JPN_fate_of_japan`, `JPN_island_union`, `JPN_shikoku_redevelopment_plan`, `JPN_invade_paradise` の ID 保持、`533`（青森）の日本領有保持（`WES.40`）、`JSH`/`SCC`/`CTO` の開始時従属維持、`MME` を手動重複独立させない（`has_global_flag = chn_mme_civ` 監視）、`862`（西気別島）は開始時点で日本領・中核済み（ソ連領は `537`/`555`/`655`）、`856` は「高知道」。
  - 本土0インフラ是正: 開始時人口5658万の東京(`902`)等で `state_sum`（人口×インフラ×1.25）が暴騰しないよう、歴史ファイルの最小補修は中核都市州 `infrastructure = 2`・地方未設定州 `infrastructure = 1` に留め、本格的な `3–5` 整備は「弾丸列車（新幹線）計画」NFで行う。

---

## 3. 固有変数・ダイナミックモディファイア・GUI ID 仕様

### 3.1 変数（`JPN - Japan.txt` で初期化）
- `JPN_shiga_bubble_strain`: 0..100（初期値 `45`）。40超でインフレ・消費財悪化、80以上で隠し危機解放、20以下で健全金融ボーナス。
- `JPN_power_zaibatsu`: 0..100（初期値 `60`）
- `JPN_power_bureaucracy`: 0..100（初期値 `55`）
- `JPN_power_military`: 0..100（初期値 `55`）
- `JPN_power_public`: 0..100（初期値 `40`）
- `JPN_service_balance`: -100..100（初期値 `0`；負=海軍優勢、正=陸軍優勢、-20..+20=均衡）
- `JPN_diet_window_open`: `0` / `1`
- `JPN_diet_tab`: `1`（帝国議会・四派閥＆滋賀帳簿） / `2`（属国・地方庁＆幕藩台帳）

### 3.2 Dynamic Modifiers（`bakasekai/common/dynamic_modifiers/JPN_dynamic_modifiers.txt`）
※各ステート・変数の変更は `JPN_recalculate_domestic_modifiers` scripted_effect 経由で計算値（例：`JPN_dm_consumer_goods`, `JPN_dm_pp_gain`, `JPN_dm_factory_output`, `JPN_dm_research_speed`, `JPN_dm_army_org`, `JPN_dm_navy_org`）を更新し `force_update_dynamic_modifier = yes` のみ実行（`modifier` に直接未定義変数や国変数を混在させない）。
1. `JPN_shiga_bubble_modifier`
2. `JPN_domestic_balance_modifier`
3. `JPN_service_rivalry_modifier`

### 3.3 Win95 帝国議会＆属国管理 GUI（OE/EA/AS方式厳守）
- ファイル:
  - `bakasekai/interface/bsm_jpn_diet_gui.gui`
  - `bakasekai/common/scripted_guis/bsm_jpn_diet_gui.txt`
- ウィンドウ・スクリプトGUI構造:
  - 入口バナー: `JPN_diet_shiga_category` に `scripted_gui = bsm_jpn_diet_decision_banner` を設定し、「帝国議会・滋賀帳簿ウィンドウを開く」ボタンを配置。
  - 本体ウィンドウ: `_bsm_jpn_imperial_diet_window`（`size = { width = 760 height = 520 }`、`GFX_bsm_ea_window_bg` 等既存Win95スプライト再利用、`bsm_w95_gui__hoi_24header__white` / `bsm_w95_gui__hoi_16mbs__black`）。
  - タブ子ウィンドウ（**必ず `guiTypes` 直下に配置、ネスト禁止**）:
    1. `_bsm_jpn_diet_tab_1`（`parent_window_name = _bsm_jpn_imperial_diet_window`, `ai_enabled = { always = no }`, `visible` 条件: `JPN_diet_window_open = 1` かつ `JPN_diet_tab = 1`）：滋賀バブル歪み度・四派閥数値表示＋4種の議会調整ボタン（財閥調整・官僚監査・軍部予算調整・世論開放、各30日クールダウンフラグ付き）。
    2. `_bsm_jpn_diet_tab_2`（`parent_window_name = _bsm_jpn_imperial_diet_window`, `ai_enabled = { always = no }`, `visible` 条件: `JPN_diet_window_open = 1` かつ `JPN_diet_tab = 2`）：`gridboxType`（`name = "jpn_subject_ledger_grid"`, `add_horizontal = no`, `format = "UPPER_LEFT"`, `verticalScrollbar = "right_vertical_slider"`）＋直下に独立配置したエントリテンプレート `_bsm_jpn_subject_entry`（`JSH`/`SCC`/`CTO` 等の従属国一覧と自治転換ボタン表示）、および近代都道府県制／幕府体制の一括状態表示。
  - `hidden = yes` および `listboxType` は **一切使用禁止**。

---

## 4. 国家方針ツリー完全確定マニフェスト

### 4.1 日本本土ツリー `id = japan`（139 NF・4柱構成）
- `continuous_focus_position = { x = 50 y = 1650 }`
- **ルール**: 同一 `y` 上の全ノードは **`|x1 - x2| >= 4`** を満たすこと。全ノードは `cost` 明記、空 `completion_reward` 禁止。

#### Pillar 1: 政治・体制路線（`x = 0 .. 61`, `y = 0 .. 10`, 64 NF）
- **開幕幹 (4 NF)**:
  1. `JPN_fate_of_japan` `(28, 0)` cost=5 — 帝国の棚卸し（変数/ダイナミックモディファイア初期化・滋賀特需監査開始）
  2. `JPN_audit_shiga_ledgers` `(24, 1)` cost=5 [pre: `JPN_fate_of_japan`] — 滋賀会議帳簿の再精査（歪み度 -5、`jpn_pol.10`）
  3. `JPN_election_1936` `(28, 1)` cost=5 [pre: `JPN_fate_of_japan`] — 1936年総選挙（`jpn_pol.1` 拡張：6大系統解禁フラグ）
  4. `JPN_restore_diet_order` `(32, 1)` cost=5 [pre: `JPN_fate_of_japan`] — 院内秩序と四派閥調整（議会GUI・ディシジョンカテゴリ解放）

- **ルート1：立憲民政・未来人官邸（`x = 0 .. 8`, `y = 2 .. 7`, 10 NF）**:
  - `JPN_vote_civilian_party` `(4, 2)` cost=5 [excl: `JPN_vote_imperial_way_party`, `JPN_rise_of_the_military`, `JPN_vote_divine_party`, `JPN_support_vertical_party`, `JPN_riken_technocracy_mandate`, `JPN_civil_culture_republic`, `JPN_peoples_revolution`] → `jpn_news.5` + `jpn_pol.5`（小泉J/S・田中・近衛選択）
  - `JPN_restore_strong_japan` `(2, 3)` cost=7 [pre: `JPN_vote_civilian_party`]
  - `JPN_policy_conference` `(6, 3)` cost=7 [pre: `JPN_vote_civilian_party`]
  - `JPN_koizumi_deregulation` `(0, 4)` cost=7 [pre: `JPN_restore_strong_japan`]
  - `JPN_tanaka_archipelago_plan` `(4, 4)` cost=7 [pre: `JPN_restore_strong_japan`, `JPN_policy_conference`]
  - `JPN_konoe_new_cabinet_order` `(8, 4)` cost=7 [pre: `JPN_policy_conference`] → 任意で `democratic_ideology` または `philanthropy` へ遷移可能 (`jpn_pol.11`)
  - `JPN_yen_diplomacy_offensive` `(2, 5)` cost=7 [pre: `JPN_koizumi_deregulation`, `JPN_tanaka_archipelago_plan`]
  - `JPN_next_election` `(6, 5)` cost=7 [pre: `JPN_tanaka_archipelago_plan`, `JPN_konoe_new_cabinet_order`] → 1940/44/48/52定期首相選挙ループ開始（`jpn_pol.12`–`15`：幣原・鳩山・片山・杉原）
  - `JPN_welfare_and_civil_rights` `(4, 6)` cost=7 [pre: `JPN_yen_diplomacy_offensive`, `JPN_next_election`] (`OR = { date > 1942.1.1 has_war = yes }`)
  - `JPN_shiga_charter_prosperity` `(4, 7)` cost=10 [pre: `JPN_welfare_and_civil_rights`] (`OR = { date > 1946.1.1 has_global_flag = bsm_fe_crisis_active }`, fires `baka_super.15`)

- **ルート2A：皇道維新・三宮家親政（`x = 10 .. 14`, `y = 2 .. 7`, 7 NF）**:
  - `JPN_vote_imperial_way_party` `(12, 2)` cost=5 [excl: 他7ルート] → `jpn_news.3`
  - `JPN_emperors_true_intent` `(12, 3)` cost=7 [pre: `JPN_vote_imperial_way_party`]
  - `JPN_imperial_way_path` `(12, 4)` cost=7 [pre: `JPN_emperors_true_intent`] → `jpn_pol.20`（三宮家：秩父宮・高松宮・三笠宮から指導者選択、または皇道親政 `rightneutrality`/`Empires`）
  - `JPN_first_policy_conference` `(10, 5)` cost=7 [pre: `JPN_imperial_way_path`]（荒木・北一輝らの国家改造法＋歪み調整）
  - `JPN_second_policy_conference` `(14, 5)` cost=7 [pre: `JPN_imperial_way_path`]（総力戦官制と統合力強化）
  - `JPN_scolding` `(12, 6)` cost=7 [pre: `JPN_first_policy_conference`, `JPN_second_policy_conference`] → 御前会議・汚職粛正イベント `jpn_pol.21`（歪み80超なら崩壊危機、未満なら「昭和維新完成」）
  - `JPN_regency_of_the_princes` `(12, 7)` cost=10 [pre: `JPN_scolding`] (`OR = { date > 1945.1.1 has_war = yes }`, 東久邇宮稔彦王・三宮家摂政会議 `jpn_pol.22`)

- **ルート2B：昭和大幕府・大政奉還（`x = 18 .. 22`, `y = 2 .. 6`, 7 NF）**:
  - `JPN_rise_of_the_military` `(20, 2)` cost=5 [excl: 他7ルート]
  - `JPN_military_supremacy_path` `(20, 3)` cost=7 [pre: `JPN_rise_of_the_military`]
  - `JPN_tokugawa_grand_restoration` `(18, 4)` cost=7 [pre: `JPN_military_supremacy_path`] → `rightneutrality` (`shogunate`), `JAP_tokugawa_iemasa` 指導者化、`set_country_flag = bsm_jpn_bakufu_flag` + `clr_country_flag = bsm_jpn_modern_flag`、既存従属国を幕府自治度へ転換！
  - `JPN_council_of_elders_cabinet` `(22, 4)` cost=7 [pre: `JPN_military_supremacy_path`] → 老中・譜代評議会精神
  - `JPN_edo_bakufu_treasury` `(18, 5)` cost=7 [pre: `JPN_tokugawa_grand_restoration`, `JPN_council_of_elders_cabinet`] → 御用商人特権・円通貨幕府保障
  - `JPN_samurai_and_ashigaru_order` `(22, 5)` cost=7 [pre: `JPN_tokugawa_grand_restoration`, `JPN_council_of_elders_cabinet`] → 武士道徴兵とNUP強化
  - `JPN_shogunate_pax_tokugawa` `(20, 6)` cost=10 [pre: `JPN_edo_bakufu_treasury`, `JPN_samurai_and_ashigaru_order`] (`OR = { date > 1945.1.1 has_war = yes }`, fires `baka_super.13` + 1948+ 大老・老中継承イベント `jpn_pol.23`)

- **ルート3：進神・現人神と高天原（`x = 27 .. 31`, `y = 2 .. 8`, 9 NF）**:
  - `JPN_vote_divine_party` `(29, 2)` cost=5 [excl: 他7ルート] → `jpn_news.2`
  - `JPN_sacred_education` `(29, 3)` cost=7 [pre: `JPN_vote_divine_party`]
  - `JPN_invite_cute_leader` `(29, 4)` cost=7 [pre: `JPN_sacred_education`] → `mythologicalism` (`shinto`), `JPN_Amaterasu` 指導者化
  - `JPN_embrace_pacifism` `(27, 5)` cost=7 [pre: `JPN_invite_cute_leader`, excl: `JPN_embrace_expansionism`] → 平和的布教路線
  - `JPN_embrace_expansionism` `(31, 5)` cost=7 [pre: `JPN_invite_cute_leader`, excl: `JPN_embrace_pacifism`] → 神風現世降臨路線
  - `JPN_syncretic_shinto_buddhism` `(27, 6)` cost=7 [pre: `JPN_embrace_pacifism`] → 神仏習合 (`buddhism` 選択可) & 安定・経済連盟調和
  - `JPN_heavenly_palace_of_takamagahara` `(31, 6)` cost=10 [pre: `JPN_embrace_expansionism`] → `bsm_stellaris_ascension_park_8` + `baka_super.14`
  - `JPN_oracle_radio_network` `(29, 7)` cost=7 [pre: `JPN_syncretic_shinto_buddhism`, `JPN_heavenly_palace_of_takamagahara`]（OR分岐なのでどちらか片方から繋ぐ） → `NHK_com` 電波神託 & 1945+ 両宮評議会イベント `jpn_pol.24`
  - `JPN_divine_guardian_of_asia` `(29, 8)` cost=10 [pre: `JPN_oracle_radio_network`] (`OR = { date > 1945.1.1 has_global_flag = bsm_fe_crisis_active }`, `bsm_jpn_ryoseikoku` 令制国解禁)

- **ルート4：縦長絶対主義・子午線帝国（`x = 37 .. 41`, `y = 2 .. 8`, 9 NF）**:
  - `JPN_support_vertical_party` `(39, 2)` cost=5 [excl: 他7ルート] → `jpn_news.1`, `longitudinalism` (`anti_horizontalism`)
  - `JPN_kuril_garrison` `(37, 3)` cost=7 [pre: `JPN_support_vertical_party`]
  - `JPN_abandon_okinawa` `(41, 3)` cost=7 [pre: `JPN_support_vertical_party`] → `jpn_pol.25`（選択肢A：`ORI` 沖縄分離 or 選択肢B：沖縄を「東経127度前線基地」に改造）
  - `JPN_conceptualize_leadership` `(39, 4)` cost=7 [pre: `JPN_kuril_garrison`, `JPN_abandon_okinawa`] → `JPN_tate` + `JPN_summon_conceptual_leader` 統合強化
  - `JPN_vertical_education` `(37, 5)` cost=7 [pre: `JPN_conceptualize_leadership`]
  - `JPN_vertical_government` `(41, 5)` cost=7 [pre: `JPN_conceptualize_leadership`]（`if { has_idea = sudden_change_of_policy } swap_ideas else add_ideas` で期限切れバグ解消）
  - `JPN_invest_in_tall_cities` `(39, 6)` cost=7 [pre: `JPN_vertical_education`, `JPN_vertical_government`]
  - `JPN_go_vertical` `(39, 7)` cost=7 [pre: `JPN_invest_in_tall_cities`] → `jpn_pol.2` + `bsm_stellaris_ascension_park_5`
  - `JPN_meridian_empire_pole_to_pole` `(39, 8)` cost=10 [pre: `JPN_go_vertical`] (`OR = { date > 1945.1.1 has_global_flag = bsm_fe_crisis_active }`, fires `baka_super.16` + 緯度計測委員会 `jpn_pol.26`)

- **ルート5：理研・革新官僚テクノクラシー（`x = 46 .. 50`, `y = 2 .. 6`, 7 NF）**:
  - `JPN_riken_technocracy_mandate` `(48, 2)` cost=5 [excl: 他7ルート] → `technicalism` (`hightechnicalism`), `nobusuke_kishi` 指導者化（または `JAP_yoshio_nishina` 選択イベント `jpn_pol.27`）
  - `JPN_technocratic_cabinet` `(46, 3)` cost=7 [pre: `JPN_riken_technocracy_mandate`]
  - `JPN_establish_special_research_ministry` `(50, 3)` cost=7 [pre: `JPN_riken_technocracy_mandate`] → `bsm_special_research_establish_bureau_effect = yes` + `bsm_sr_refresh_all_cards = yes`
  - `JPN_knowledge_intensive_grid` `(46, 4)` cost=7 [pre: `JPN_technocratic_cabinet`]（任意 `intellectualism` + `Cultural_Degree +0.04`）
  - `JPN_cybernetic_futurism` `(50, 4)` cost=7 [pre: `JPN_establish_special_research_ministry`]（任意 `futurism` + `bsm_stellaris_ascension_park_1`）
  - `JPN_calculate_the_empire` `(48, 5)` cost=7 [pre: `JPN_knowledge_intensive_grid`, `JPN_cybernetic_futurism`]（`AS_AN_analyze_speed_factor` + `bsm_stellaris_ascension_park_7` + 帳簿完全電算化）
  - `JPN_itokawa_rocket_era` `(48, 6)` cost=10 [pre: `JPN_calculate_the_empire`] (`OR = { date > 1947.1.1 has_war = yes }`, `JAP_hideo_itokawa` 登板 + ロケット・宇宙先導イベント `jpn_pol.28`)

- **ルート6A：文化立国・コミケ市民共和国（`x = 55`, `y = 2 .. 5`, 4 NF）**:
  - `JPN_civil_culture_republic` `(55, 2)` cost=5 [excl: 他7ルート] → `civilism` (`urban_civicism`), `ichizo_kobayashi` 指導者化
  - `JPN_subculture_constitution` `(55, 3)` cost=7 [pre: `JPN_civil_culture_republic`] → `Cultural_Degree +0.04`, 市民生活水準上昇
  - `JPN_world_doujin_capital` `(55, 4)` cost=7 [pre: `JPN_subculture_constitution`] → コミケ首都精神強化・`bsm_stellaris_ascension_park_2`
  - `JPN_citizen_cultural_council` `(55, 5)` cost=10 [pre: `JPN_world_doujin_capital`] (`OR = { date > 1947.1.1 has_war = yes }`, 1948+ 文化市民評議会継承 `jpn_pol.29`)

- **ルート6B：日本人民共和国・労農革命（`x = 61`, `y = 2 .. 5`, 4 NF）**:
  - `JPN_peoples_revolution` `(61, 2)` cost=5 [excl: 他7ルート] → `communism_ideology` (`marxism`), `JAP_kyuichi_tokuda` 指導者化
  - `JPN_dismantle_the_zaibatsu` `(61, 3)` cost=7 [pre: `JPN_peoples_revolution`] → `JAP_zaibatsus` 強制解体＋工場獲得
  - `JPN_peoples_east_asia_council` `(61, 4)` cost=7 [pre: `JPN_dismantle_the_zaibatsu`] → `communism_religion` & 労働法強化
  - `JPN_beloved_party_congress` `(61, 5)` cost=10 [pre: `JPN_peoples_east_asia_council`] (`OR = { date > 1945.1.1 has_war = yes }`, `JAP_sanzo_nosaka` / `JAP_kenji_miyamoto` 継承 `jpn_pol.30`)

- **隠し危機・帳簿崩壊分岐（`x = 22 .. 26`, `y = 9 .. 10`, 3 NF）**:
  - `JPN_collapse` `(24, 9)` cost=5 [`available = { has_country_flag = JPN_shiga_crisis_triggered }`, `allow_branch = { has_country_flag = JPN_shiga_crisis_triggered }`] → 本格危機処理イベント `jpn_pol.7`（`BJPN_senkyo` 参照削除、2択結末へ）
  - `JPN_true_prefectural_federation` `(22, 10)` cost=7 [pre: `JPN_collapse`, excl: `JPN_reboot_japan_question_mark`] → `direct_democracy` (`our_own_gov`), `JAP_tetsu_katayama` / 連邦議会・高安定度新生
  - `JPN_reboot_japan_question_mark` `(26, 10)` cost=7 [pre: `JPN_collapse`, excl: `JPN_true_prefectural_federation`] → `stupidism` (`exclusionism`), 予備タグ `JAP`（`JAP_cosmetic`「日本？」）との短期危機/コスメティック切替イベント `jpn_pol.31` 経由で全帳簿ゼロリセット超出力化！

#### Pillar 2: 共有経済・滋賀清算・資源・従属国・文化（`x = 67 .. 83`, `y = 0 .. 6`, 19 NF）
1. `JPN_launch_three_year_plan` `(75, 0)` cost=5
2. `JPN_zaibatsu_renegotiation` `(69, 1)` cost=7 [pre: `JPN_launch_three_year_plan`]
3. `JPN_bullet_train_shinkansen` `(75, 1)` cost=7 [pre: `JPN_launch_three_year_plan`]（首都圏・京阪神・福岡へインフラ+2＆鉄道＋`Kisyaseizo`/`eidan`）
4. `JPN_promote_cultural_activities` `(81, 1)` cost=5 [pre: `JPN_launch_three_year_plan`]（`JP_culture` / コミケ解禁＋`NHK_com`）
5. `JPN_zaibatsu_financial_hub` `(67, 2)` cost=7 [pre: `JPN_zaibatsu_renegotiation`, excl: `JPN_zaibatsu_antimonopoly_welfare`]（`JAP_zaibatsus` → 金融ハブ協調へ昇華）
6. `JPN_zaibatsu_antimonopoly_welfare` `(71, 2)` cost=7 [pre: `JPN_zaibatsu_renegotiation`, excl: `JPN_zaibatsu_financial_hub`]（`JAP_zaibatsus` → 中産階級＆高生活水準へ昇華）
7. `JPN_industrial_great_leap` `(75, 2)` cost=7 [pre: `JPN_bullet_train_shinkansen`]（`JAP_duplicate_research_efforts` を「統合技術院」へ `swap_ideas`＋軍産転換）
8. `JPN_education_reform` `(79, 2)` cost=5 [pre: `JPN_promote_cultural_activities`]（`JP_education` 解禁＋`Cultural_Degree +0.03`）
9. `JPN_promote_mass_culture` `(83, 2)` cost=7 [pre: `JPN_promote_cultural_activities`]（コミケ一本化推進＆`ERO` 文化貿易土台）
10. `JPN_transjapan_industrial_zone` `(69, 3)` cost=7 [pre: `JPN_zaibatsu_financial_hub` OR `JPN_zaibatsu_antimonopoly_welfare`]
11. `JPN_manufacturing_revolution` `(75, 3)` cost=10 [pre: `JPN_industrial_great_leap`]（研究枠+1・工業出力）
12. `JPN_establish_family_courts` `(81, 3)` cost=5 [pre: `JPN_education_reform`, `JPN_promote_mass_culture`]（`family_court`＋生活安定）
13. `JPN_sado_hishikari_mines` `(69, 4)` cost=7 [pre: `JPN_transjapan_industrial_zone`]（`add_gold_mine_level` 佐渡`899`＆鹿児島`961`＋`MD_gain_factor`）
14. `JPN_okamoto_strategic_synthetics` `(75, 4)` cost=7 [pre: `JPN_manufacturing_revolution`]（合成ゴム工場＋`okamoto` 戦略ゴム備蓄解禁でゴム0解決）
15. `JPN_support_families` `(81, 4)` cost=7 [pre: `JPN_establish_family_courts`]（`famillllllllllly`＋農水産近代化 `HS_Farming_efficiency`＋旧農地6NF集約）
16. `JPN_shikoku_redevelopment_plan` `(69, 5)` cost=7 [pre: `JPN_sado_hishikari_mines`]（**必須ID保持**：`JSH` `853–856` の0-VP要塞バグ修正＋3択イベント `jpn_diplo.1` で `JSH` 要塞化/EA自治/藩再編＋`FRP:997` 第三の四国交渉）
17. `JPN_setouchi_hong_kong_charter` `(75, 5)` cost=7 [pre: `JPN_okamoto_strategic_synthetics`]（`530 香港府` 自由港憲章 vs 内地編入イベント `jpn_diplo.2`）
18. `JPN_continental_concessions_act` `(81, 5)` cost=7 [pre: `JPN_support_families`]（`SCC` 上海・`CTO` 威海衛 インフラ/港湾強化＆米内・東久邇宮の総督人事イベント `jpn_diplo.3`）
19. `JPN_complete_the_plan` `(75, 6)` cost=10 [pre: `JPN_shikoku_redevelopment_plan`, `JPN_setouchi_hong_kong_charter`, `JPN_continental_concessions_act`]（滋賀バブル歪み完全清算＆「東亜経済大国」完成）

#### Pillar 3: 統合防衛軍 `JMNF`（`x = 89 .. 109`, `y = 0 .. 7`, 27 NF — 高密度Option 1）
1. `JMNF_great_disarmament` `(99, 0)` cost=5 — 軍制総点検（実報酬あり：陸海バランス・`JAP_interservice_rivalry_balanced`・ドクトリン軽減）
2. `JMNF_army_renewal` `(91, 1)` cost=7 [pre: `JMNF_great_disarmament`]
3. `JMNF_independent_air_force` `(99, 1)` cost=7 [pre: `JMNF_great_disarmament`]（※海軍前提バグ解消！）
4. `JMNF_naval_treaty_complete` `(107, 1)` cost=7 [pre: `JMNF_great_disarmament`]
5. `JMNF_establish_general_staff` `(89, 2)` cost=7 [pre: `JMNF_army_renewal`]（`new_grand_battleplan`/`new_superior_firepower`＋`osaka`/`tokyo` MIO）
6. `JMNF_fortify_cities` `(93, 2)` cost=5 [pre: `JMNF_army_renewal`]（`JMNF_build_urban_fort` 解禁＋要塞）
7. `JMNF_civil_military_airfield` `(97, 2)` cost=5 [pre: `JMNF_independent_air_force`]（`JMNF_civil_airfield` 解禁）
8. `JMNF_air_officer_school` `(101, 2)` cost=7 [pre: `JMNF_independent_air_force`]（`mitsubishi`/`nakajima` MIO＋空戦精神）
9. `JMNF_naval_general_staff` `(105, 2)` cost=7 [pre: `JMNF_naval_treaty_complete`]（`kure`/`yokosuka` MIO＋海軍参謀精神）
10. `JMNF_fortify_harbors` `(109, 2)` cost=5 [pre: `JMNF_naval_treaty_complete`]（`JMNF_build_harbor_fort` 解禁＋`JMNF_coastal_defense_navy`）
11. `JMNF_mechanized_infantry` `(89, 3)` cost=7 [pre: `JMNF_establish_general_staff`]（`nissan` MIO＋機械化）
12. `JMNF_enhance_tanks` `(93, 3)` cost=7 [pre: `JMNF_fortify_cities`]（NSB チハ改/特二式内火艇/チヌ/四式自走砲/チリ バリアント全継承＋`JMNF_new_tank`）
13. `JMNF_air_support_focus` `(97, 3)` cost=7 [pre: `JMNF_civil_military_airfield`]（`aichi`/`yokosuka` MIO＋艦爆/CAS）
14. `JMNF_strat_bombing_focus` `(101, 3)` cost=7 [pre: `JMNF_air_officer_school`]（重爆/長距離護衛）
15. `JMNF_88_fleet_plan` `(105, 3)` cost=7 [pre: `JMNF_naval_general_staff`]（MtG 金剛改/赤城改/陽炎改 バリアント＋`maizuru`/`sasebo` MIO）
16. `JMNF_sub_fleet_end` `(109, 3)` cost=7 [pre: `JMNF_fortify_harbors`]（MtG 伊号改＋`JMNF_submarine_deployment` 解禁＋海軍陸戦隊）
17. `JMNF_arctic_and_pacific_corps` `(89, 4)` cost=7 [pre: `JMNF_mechanized_infantry`]（寒冷・島嶼特殊戦）
18. `JMNF_officer_academy_reform` `(93, 4)` cost=7 [pre: `JMNF_enhance_tanks`]（`JMNF_army_academy`＋陸軍指揮向上）
19. `JMNF_intel_reorganization` `(97, 4)` cost=7 [pre: `JMNF_air_support_focus`]（LaR 情報本部＋`JMNF_spy_school`）
20. `JMNF_rocket_and_jet_dev` `(101, 4)` cost=7 [pre: `JMNF_strat_bombing_focus`]（ロケット・ジェット推進）
21. `JMNF_escort_hq` `(105, 4)` cost=5 [pre: `JMNF_88_fleet_plan`]（`JMNF_escort_operation` 解禁＋護衛司令部）
22. `JMNF_invest_in_island_ports` `(109, 4)` cost=7 [pre: `JMNF_sub_fleet_end`]（**プロヴィンス指定バグ修正済**: `638`/`646`/`645`/`650`/`526` 軍港整備）
23. `JMNF_national_mobilization` `(91, 5)` cost=7 [pre: `JMNF_arctic_and_pacific_corps`, `JMNF_officer_academy_reform`]
24. `JMNF_ultimate_bomb` `(99, 5)` cost=10 [pre: `JMNF_intel_reorganization`, `JMNF_rocket_and_jet_dev`]（理研核物理・`bsm_special_research` 連携）
25. `JMNF_empire_rules_sea` `(107, 5)` cost=7 [pre: `JMNF_escort_hq`, `JMNF_invest_in_island_ports`]
26. `JMNF_tri_service_coordination` `(99, 6)` cost=7 [pre (OR可・2軍以上統合): ここでは `prerequisite = { focus = JMNF_national_mobilization focus = JMNF_ultimate_bomb focus = JMNF_empire_rules_sea }` ＋ `available = { ... }` で均衡調整推奨]
27. `JMNF_hq_relocation` `(99, 7)` cost=10 [pre: `JMNF_tri_service_coordination`] → `news_event = { id = JMNF.7 }` 正しく発火＆研究枠+1または統合大本営完成。

#### Pillar 4: 5地域外交 ＆ 1946–1956 三没落帝国エンドゲーム（`x = 115 .. 151`, `y = 0 .. 7`, 29 NF）
1. `JPN_east_asia_league_summit` `(133, 0)` cost=5 — 東亜連盟大議会招集（`JSH`/`SCC`/`CTO` 編入確認＋EA目標決議）
- **戦域① 東アジア・ねじれ中華 (`x=115..119`)**:
  2. `JPN_china_crossroads` `(117, 1)` cost=5 [pre: `JPN_east_asia_league_summit`]
  3. `JPN_cooperate_with_asia` `(115, 2)` cost=7 [pre: `JPN_china_crossroads`, excl: `JPN_continental_intervention`]（`CHN` 租界共同管理14日同意 + `CHI`/`KOR`/`CCS` 経済連帯）
  4. `JPN_continental_intervention` `(119, 2)` cost=7 [pre: `JPN_china_crossroads`, excl: `JPN_cooperate_with_asia`]（`CHN` 対峙＋`MME` 満蒙戦時指導解禁＋`NTS` 北田公使連絡）
  5. `JPN_yen_bloc_hegemony` `(117, 3)` cost=7 [pre: `JPN_cooperate_with_asia` OR `JPN_continental_intervention`]（EA Goal03 円通貨同盟推進）
- **戦域② 南太平洋・オセアニア (`x=123..127`)**:
  6. `JPN_south_pacific_horizon` `(125, 1)` cost=5 [pre: `JPN_east_asia_league_summit`]
  7. `JPN_utp_chromium_and_ero_accord` `(123, 2)` cost=7 [pre: `JPN_south_pacific_horizon`, excl: `JPN_invade_paradise`]（`UTP` クロム返礼＆`ERO` 同人誌条約＆第二次エミュー戦争調停）
  8. `JPN_invade_paradise` `(127, 2)` cost=7 [pre: `JPN_south_pacific_horizon`, excl: `JPN_utp_chromium_and_ero_accord`]（**必須ID保持**：`UTP`・`FRP`・`GSM` への南進）
  9. `JPN_southern_seas_dominion` `(125, 3)` cost=7 [pre: `JPN_utp_chromium_and_ero_accord` OR `JPN_invade_paradise`]（珊瑚海・`AST`/`AUS` 最終調整）
- **戦域⑤ インド洋・諸島連合 (`x=131..135`)**:
  10. `JPN_island_union` `(133, 1)` cost=5 [pre: `JPN_east_asia_league_summit`]（**必須ID保持**：EA二重所属バグ解消・東亜連盟拡張型＋誤配 `TWN` イベント）
  11. `JPN_royal_hawaii_and_singapore` `(131, 2)` cost=7 [pre: `JPN_island_union`, excl: `JPN_indonesian_resource_charter`]（`HAW` 東伏見夏仁王室親善＋`DRS` 艦隊協定＋`NSI`/`GMI` 選別寄港）
  12. `JPN_indonesian_resource_charter` `(135, 2)` cost=7 [pre: `JPN_island_union`, excl: `JPN_royal_hawaii_and_singapore`]（`IDN` ゴム/石油交渉or確保＋`BKK`/`SJK` 長名条約外交）
  13. `JPN_revive_old_alliance` `(133, 3)` cost=7 [pre: `JPN_royal_hawaii_and_singapore` OR `JPN_indonesian_resource_charter`]（**ID保持**：日英協商 `GBR` か大東亜共栄圏陣営形成の14日同意選択 `jpn_pol.3`）
- **戦域③ 漂流沖縄(`526`)＆アリューシャン(`Araska`) (`x=139..143`)**:
  14. `JPN_lost_okinawa_and_aleutians` `(141, 1)` cost=5 [pre: `JPN_east_asia_league_summit`]（`650` アッツ島中核化！）
  15. `JPN_bering_and_california_trade` `(139, 2)` cost=7 [pre: `JPN_lost_okinawa_and_aleutians`, excl: `JPN_araska_pacific_campaign`]（`CAN` ベーリング協定＋`526` 沖縄自由港＋`NMX` 猫国・`MAC`・`LVE`・`CLF`・`ECU` 通商）
  16. `JPN_araska_pacific_campaign` `(143, 2)` cost=7 [pre: `JPN_lost_okinawa_and_aleutians`, excl: `JPN_bering_and_california_trade`]（アラスカ陸橋防衛／東太平洋前進拠点化）
  17. `JPN_transpacific_gateway` `(141, 3)` cost=7 [pre: `JPN_bering_and_california_trade` OR `JPN_araska_pacific_campaign`]
- **戦域④ 北方トライアングル (`x=147..151`)**:
  18. `JPN_northern_frontier_diplomacy` `(149, 1)` cost=5 [pre: `JPN_east_asia_league_summit`]
  19. `JPN_sakhalin_purchase_and_rus_pact` `(147, 2)` cost=7 [pre: `JPN_northern_frontier_diplomacy`, excl: `JPN_northern_expedition_and_sbr`]（`SOV` `537`/`555`/`655` 有償返還交渉 or `RUS` オリガ1世協調）
  20. `JPN_northern_expedition_and_sbr` `(151, 2)` cost=7 [pre: `JPN_northern_frontier_diplomacy`, excl: `JPN_sakhalin_purchase_and_rus_pact`]（`SBR` 連動・極東奪還＋`MON` 緩衝警戒）
  21. `JPN_guardian_of_okhotsk` `(149, 3)` cost=7 [pre: `JPN_sakhalin_purchase_and_rus_pact` OR `JPN_northern_expedition_and_sbr`]（千島・オホーツク整備）
- **1946–1956 三没落帝国エンドゲーム (`x=125..141`, `y=4..7`)**:
  22. `JPN_imperial_conference` `(133, 4)` cost=7 [pre (OR): `JPN_yen_bloc_hegemony` / `JPN_southern_seas_dominion` / `JPN_revive_old_alliance` / `JPN_transpacific_gateway` / `JPN_guardian_of_okhotsk`, `available = { OR = { date > 1944.1.1 has_global_flag = bsm_fe_first_awakened has_global_flag = bsm_fe_crisis_active has_war = yes } }`]
  23. `JPN_challenge_the_arctic` `(125, 5)` cost=7 [pre: `JPN_imperial_conference`]（**ID保持**：不在 `USA` 除去 → `NPL`/`POL` しろくま/`NOR`/`CAN` 北極防衛）
  24. `JPN_gandara_containment_doctrine` `(133, 5)` cost=7 [pre: `JPN_imperial_conference`]（`MON` 大ガンダーラ・ハン国対策＋遺物回収）
  25. `JPN_antarctic_shirase_successor` `(141, 5)` cost=7 [pre: `JPN_imperial_conference`]（`SPL` 監視者学術協調 `bsm_fe_scholarly_patronage` or `JPN_SPL` 南極開拓地）
  26. `JPN_non_aligned_pacific_league` `(127, 6)` cost=7 [pre: `JPN_challenge_the_arctic`, `JPN_gandara_containment_doctrine`, excl: `JPN_awakened_tech_accord`]（`bsm_fe_non_aligned_member` 盟主化）
  27. `JPN_awakened_tech_accord` `(133, 6)` cost=7 [pre: `JPN_gandara_containment_doctrine`, excl: `JPN_non_aligned_pacific_league`]（覚醒帝国との条件取引 `bsm_fe_awakened_accord`）
  28. `JPN_postwar_tokyo_renaissance` `(139, 6)` cost=7 [pre: `JPN_antarctic_shirase_successor`]（`OR = { date > 1951.1.1 has_global_flag = bsm_fe_crisis_active }` 非戦東京五輪・万博）
  29. `JPN_1956_eternal_horizon` `(133, 7)` cost=10 [pre (OR): `JPN_non_aligned_pacific_league` / `JPN_awakened_tech_accord` / `JPN_postwar_tokyo_renaissance`, `available = { OR = { date > 1953.1.1 has_global_flag = bsm_fe_war_in_heaven_active } }`]

---

### 4.2 四国県連合 `id = JSH_focus`（`bakasekai/common/national_focus/JSH.txt`, 14 NF）
- `continuous_focus_position = { x = 50 y = 900 }`
- `(6, 0)` `JSH_83_municipal_assembly`（83市町村予算会議開会）
- `y=1`: `(2, 1)` `JSH_sanuki_awa_rail`, `(6, 1)` `JSH_petition_to_tokyo`, `(10, 1)` `JSH_south_pacific_dockyards`
- `y=2`: `(0, 2)` `JSH_udon_export_council`（経済同盟・UC特産輸出）, `(4, 2)` `JSH_iya_iyo_interior_mines`（鉱山・電力）, `(8, 2)` `JSH_emu_frontier_watch`（対 `AUS` エミュー防衛）, `(12, 2)` `JSH_coral_sea_patrol`（対 `ERO`/`AST`/`UTP` 警備）
- `y=3`: `(2, 3)` `JSH_federal_prefectural_charter`（宗主路線：自治拡大）, `(6, 3)` `JSH_southern_fortress_command`（宗主路線：要塞艦隊）, `(10, 3)` `JSH_reconcile_third_shikoku`（`FRP:997` との連携・陳情）
- `y=4`: `(4, 4)` `JSH_oceania_industrial_heartland`, `(8, 4)` `JSH_joint_pacific_fleet`, `(6, 5)` `JSH_shikoku_century`

---

## 5. キャラクター・アイデア・イベント・アイコン・フラグ凍結表

### 5.1 `bakasekai/common/characters/JPN.txt` 整備契約
- **既存壊れ修正**:
  - `JAP_Okada_Keisuke`: `large = "gfx/leaders/JPN/Portrait_Japan_Keisuke_Okada.dds"`（`.tga` → 実在 `.dds`）、`imperial_sanction` を除去またはBSM専用 `JPN_shiga_caretaker_pm` トレイト化。
  - `JAP_kyuichi_tokuda`: `large = "GFX_Portrait_kyuichi_tokuda"`（`BSM_jpn_gfx.gfx` で実在 `gfx/leaders/JPN/portrait_jap_kyuichi_tokuda.dds` に紐付け）。
  - `JAP_sadao_araki`: 既存の `despotism`（BSMでは `futurism`）に加え `constitutional_monarchy` (`constitutional_emperor`) / `rightneutrality` (`Empires`) 用の `country_leader` ロール付与。
- **新規/修復キャラ定義**: `JPN_mitsume`（`gfx/leaders/JPN/mitsume.png`）、`JPN_otoko`（`gfx/leaders/JPN/otoko.png`）。
- **`country_leader` ロール追加（既存17名＋東條）**:
  - `JAP_tokugawa_iemasa` (`rightneutrality` / `shogunate`, `Portrait_SHO_Iemasa_Tokugawa.dds`)
  - `JAP_kijuro_shidehara` (`constitutional_monarchy` / `constitutional_emperor`, `Portrait_JAP_Kijuro_Shidehara.tga`)
  - `JAP_Ichiro_Hatoyama` (`constitutional_monarchy` / `constitutional_emperor`, `Portrait_Japan_Ichiro_Hatoyama.dds`)
  - `JAP_tetsu_katayama` (`democratic_ideology` / `socialism` ＋ `direct_democracy` / `our_own_gov`, `portrait_jap_tetsu_katayama.dds`)
  - `JPN_toyohiko_kagawa` (`philanthropy` / `neutrality_democracy`, `gfx/leaders/JPN/Portrait_JAP_Toyohiko_Kagawa.tga`)
  - `JAP_naruhiko_higashikuni` (`constitutional_monarchy` / `constitutional_emperor`, `Portrait_Japan_Naruhiko_Higashikuni.dds`)
  - `JAP_ikki_kita` (`rightneutrality` / `Empires`, `gfx/leaders/SJP/portrait_SJP_kita_ikki.dds`)
  - `JAP_kanji_ishiwara` (`rightneutrality` / `Empires`, `Portrait_Japan_Kanji_Ishiwara.dds`)
  - `nobusuke_kishi` (`technicalism` / `hightechnicalism`, `Portrait_Japan_Kishi_Nobusuke.dds`)
  - `JAP_koyata_iwasaki` (`technicalism` / `hightechnicalism` ＋ `intellectualism` / `knowledge_intensiveism`, `gfx/leaders/JPN/JPN_koyata_iwasaki.tga`)
  - `JPN_takeo_miki` (`futurism` / `paradise` ＋ `technicalism` / `hightechnicalism`, `gfx/leaders/JPN/Portrait_Japan_Takeo_Miki.dds`)
  - `JPN_ikuo_oyama` (`civilism` / `urban_civicism`, `gfx/leaders/JPN/Portrait_JAP_Ikuo_Oyama.tga`)
  - `JAP_sanzo_nosaka` (`communism_ideology` / `leninism`, `Portrait_JAP_Sanzo_Nosaka.dds`)
  - `JAP_kenji_miyamoto` (`communism_ideology` / `marxism`, `gfx/leaders/JPN/JPN_kenji_miyamoto.tga`)
  - `JAP_minoru_takano` (`communism_ideology` / `anarchist_communism`, `gfx/leaders/JPN/JPN_minoru_takano.tga`)
  - `JAP_hideki_tojo` (`fascism_ideology` / `fascism_ideology`, `Portrait_Japan_Hideki_Tojo.dds`) — `fascism_ideology` 指導者0人バグ解消。
  - SJP既存肖像活用（`gfx/leaders/SJP/`）: `JAP_prince_yasuhito` (`Portrait_PRO_Prince_Chichibu.dds`)、`JPN_akihito_regency_council` (`portrait_SJP_Akihito_Council.dds`, `jpn_pol.22` 選択肢C)、`JPN_princess_kikuko` (`portrait_SJP_Princess_Kikuko.dds` ＋ 顧問カード `GFX_idea_JPN_princess_kikuko`, `jpn_pol.23` 選択肢C)。

### 5.2 スーパーイベント（`BAKA_SuperEvents.txt` `baka_super.13–16`）
- 既存音声のみ使用（`.wav`/`.ogg` 絶対非変更）：
  - `baka_super.13`: 昭和大幕府開府 (`spflag_JPN_Shogunate`, `GFX_sp_event_JPN_Shogunate`, `play_song = "music_east"`)
  - `baka_super.14`: 高天原・現世降臨 (`spflag_JPN_Takamagahara`, `GFX_sp_event_JPN_Takamagahara`, `play_song = "music_rcww"`)
  - `baka_super.15`: 大滋賀憲章・東亜円経済圏 (`spflag_JPN_Shiga_Charter`, `GFX_sp_event_JPN_Shiga_Charter`, `play_song = "music_germandemocracy"`)
  - `baka_super.16`: 子午線縦長帝国宣言 (`spflag_JPN_Meridian_Empire`, `GFX_sp_event_JPN_Meridian_Empire`, `play_song = "music_supernuke"`)

### 5.3 イベント名前空間・ID割り当て
- `bakasekai/events/JPN_pol.txt`:
  - `jpn_pol.1`–`35`（選挙・首相選択・路線分岐・1940–56定期選挙・三宮家/幕府/進神/縦長/理研/市民/共産/滋賀危機 `jpn_pol.7`＆`JAP`再起動）
  - `comic_market.1`–`7`（政府主導コミケ一本化＋東京/大阪/京都分岐）
  - `jpn_news.1`–`10`（全件 `major = yes`、空白desc補完、`GFX_news_event_nomal` / `GFX_news_event_noomal` 両対応）
- `bakasekai/events/JPN_diplomacy.txt`:
  - `jpn_diplo.1`–`45`（`JSH`/`530`/`SCC`/`CTO`/`FRP`、および東亜・南洋`UTP`/`ERO`/`AUS`/`AST`・漂流沖縄`526`/`CAN`/`NMX`・北方`SOV`/`RUS`/`SBR`・諸島連合`HAW`/`DRS`/`NSI`/`IDN`/`BKK`/`TWN`の全双方向イベント。すべての他国提示イベントは14日応答/タイムアウトと option 内での領有/和平再検証を実装）
- `bakasekai/events/JPN_endgame.txt`:
  - `jpn_endgame.1`–`15`（`NPL`/`MON`/`SPL` 覚醒呼応、非同盟太平洋連盟、覚醒帝国協定、南極 `JPN_SPL`、1956東京万博・五輪、`JSH` コンパニオンイベント `jsh_companion.1`–`6`）
- `bakasekai/events/JMNF_military.txt`:
  - `JMNF.1`–`12`（`.6`/`.7` に `major = yes`、`.7` を `news_event` として正しく呼び出し、陸海対立バランスイベント `.9`–`12`）

### 5.4 アイコン・国旗・AIルール
- `tools/generate_bsm_jpn_focus_icons.py`:
  - `japan` 全139 NF ＋ `JSH_focus` 全14 NF ＝ 153 NF すべてに `GFX_goal_bsm_jpn_<focus_id>` / `GFX_goal_bsm_jsh_<focus_id>`（`96x88` 32bpp RGBA `.tga` in `bakasekai/gfx/interface/goals/bsm_jpn/` ＋ `BSM_jpn_goals.gfx` ＋ 1:1 `BSM_jpn_goals_shine.gfx`）を生成・適用（固有率100%）。
  - さらに欠落人物肖像7枚（`156x210` `.tga`）、Super Event 画像4枚（`bakasekai/gfx/sp_events/JPN_*.dds` 相当または `.tga`）、欠落スプライト（`GFX_news_event_noomal`, `GFX_JP_EB`, `GFX_Portrait_kyuichi_tokuda`）、欠落国旗（`GREATERJAPAN_empire.tga`＋主要ルート別 `JPN_<ideology>.tga` 大中小）を生成・登録。
- `bakasekai/common/game_rules/bsm_jpn_ai_rules.txt` & `bakasekai/common/ai_strategy_plans/JPN.txt`:
  - `BSM_JPN_AI_BEHAVIOR`（`DEFAULT`, `CIVIC_FUTURE`, `KODO_PRINCES`, `SHOWA_SHOGUNATE`, `SHINTO_AMATERASU`, `VERTICAL_EMPIRE`, `RIKEN_TECHNOCRACY`, `COMIKET_REPUBLIC`, `PEOPLES_REPUBLIC`, `RANDOM`）。
