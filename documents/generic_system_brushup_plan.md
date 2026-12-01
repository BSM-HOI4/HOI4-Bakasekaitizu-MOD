# 汎用システムコンテンツ ブラッシュアップ企画・実装計画（Phase 1〜3）

作成日: 2026-11-23  
対象ブランチ: `feature/utp_prehistory_system_fixes`（他シナリオの未コミット変更を保全しつつ汎用基盤を整備）

---

## 1. 全体方針と合意事項

- **対象範囲**: Phase 1（基盤安定・導線整備）〜 Phase 3（エコシステム統合・汎用コンテンツ刷新）。
- **進め方**: Phase 1 から段階的に実装・静的検証を行う。
- **パフォーマンス優先**: HOI4 の `on_daily` / `on_weekly` / `on_monthly` / `on_yearly` が存在国家ごとに個別発火する仕様を前提に、世界共通処理を 1 周期 1 回へ制限し、国単位処理の $O(N^2)$ 多重ループを排除する。
- **収穫システム（Harvest System）**: ゲーム開始時の **Game Rule（任意有効化）** として Phase 3 で軽量再設計・復活させる（既定は軽量化のため無効または最小構成を想定）。
- **AI の汎用システム参加**: パフォーマンス重視の軽量設計とし、**4ヶ月に1回（年3回：`global.month = 4 / 8 / 12`）** 実行で確定。

---

## 2. Phase 1：基盤安定化・導線整備（実装済み）

### 2-1. 周期 `on_actions` の $O(N^2)$・N倍加速解消
- `bakasekai/common/on_actions/_bsm_system.txt`
  - `on_monthly`: `global.bsm_sys_last_monthly_day` と `global.num_days` の差分（`> 25`）で 1 ヶ月に 1 回のみ発火するようガード。先頭で `global.passed_month`・`global.month`・`calc_gold_demand` を 1 回だけ実行した上で、メイン per-country パス（`bsm_nc_monthly_update` → `bsm_econ_update_gdp` → `ucs_on_monthly`（`t_bsm_reuse_gdp_state_sum = 1` で州走査を再利用） → `bsm_prestige_compute` → Stellaris 月次 → `bsm_AS_monthly_upkeep` → 傭兵維持費 → `bsm_generic_modifiers_monthly_events` → `mine_on_monthly`）、通貨同盟集計パス（`bsm_nc_currency_union_monthly`）、威信世界平均＆ランク判定パス（`bsm_prestige_update_world` → `bsm_prestige_assign_rank`）を順守。
  - `on_daily`: `every_country` ラッパーを撤去し、存在国 ROOT に対して `combined_unified_currency` と `bsm_generic_modifiers_update` を直接実行。
  - `on_weekly`: `every_country` ラッパーを撤去し、存在国 ROOT へ直接実行。旧アノマリー `AN_research_weekly` は `has_variable = AN_researching_list` 時のみ実行、DIS 北米支配判定は `tag = DIS` へ限定。
- `bakasekai/common/on_actions/bsm_economic_alliance_on_actions.txt`
  - `on_weekly`（`global.bsm_ea_last_weekly_day` 差分 `> 6`）、`on_monthly`（`global.bsm_ea_last_monthly_day` 差分 `> 25`）で 1 周期 1 回ガードを導入し、EA 全体ループ・投票進行・AI駆動の N 倍加速を防止。
- `bakasekai/common/on_actions/_bsm_fallen_empire_on_actions.txt`
  - `on_yearly` に `if = { limit = { tag = XXX } ... }` を追加し、年次判定が `XXX` 以外の国数分重複実行されないよう限定（既存の覚醒・贈り物ロジックは完全保全）。
- `bakasekai/common/on_actions/_bsm_quiz_on_actions.txt`
  - `on_yearly` に `global.bsm_quiz_last_yearly_day` 差分（`> 300`）ガードを追加し、年 1 回発火へ限定。
- `bakasekai/common/on_actions/00_on_actions.txt`
  - MYS 欧州支配判定（`on_monthly`）と NOR 帝国形成判定（`on_weekly`）の `limit` 先頭にそれぞれ `tag = MYS` / `tag = NOR` を追加し早期リターン化。

### 2-2. 統一通貨・汎用 modifier・鉱山の基盤バグ修正
- `bakasekai/common/scripted_effects/_bsm_Unified_Currency.txt`
  - `ucs_add_Unified_Currency_month`: `t_bsm_reuse_gdp_state_sum = 1` かつ `has_variable = bsm_gdp_state_sum` のときは GDP 側で計算済みの州合計を再利用（起動時・単体呼び出しは従来の `owned_controlled_states` ループでフォールバック）。
  - スカラー配列参照バグ `num_owned_controlled_states^num` → `owned_controlled_states^num` に修正。
  - 未代入変数 `economic_alliance_count` → `bsm_ea_joined_spheres^num` へ正規接続。
  - 毎月の大量 `log` 出力をコメントアウト。
  - `ucs_add_Unified_Currency` のクランプ上限を `±10000` から `±100000` へ統一。
  - `ucs_accumulate_alliance_power` の `add_to_variable = { PREV.temp_power = ... }` を `add_to_temp_variable` へ修正。
- `bakasekai/common/scripted_effects/_bsm_generic_modifiers.txt`
  - `bsm_generic_modifiers_update`: 初回付与または 5 つの `bsm_scaled_*` 変数が変化したときのみ `force_update_dynamic_modifier = yes` を呼ぶよう最適化。
- `bakasekai/common/scripted_effects/_bsm_mine.txt` / `bakasekai/events/_bsm_mine.txt`
  - `calc_mine_total`: 国スコープから呼ばれる実態に合わせ、誤った `owner = { ... }` ラッパーを除去。
  - `mine_on_monthly`: `global.MD_demand` 未設定時のみ `calc_gold_demand` をフォールバック実行。
  - `mine.7`: `state_id = this` → `state_id = FROM` へ修正。

### 2-3. デバッグ／テスト UI の隔離
- `bakasekai/common/decisions/categories/00_decision_categories.txt`（`bsm_ea_test_category`）、`bakasekai/common/decisions/categories/_bsm_mathtest_categories.txt`（`bsm_mathtest_category`）、`bakasekai/common/decisions/_bsm_mine_system.txt`（`debug_log` / `debug_1`）を `is_debug = yes` に限定。

### 2-4. 汎用NFツリー座標整理とオープニング導線整備
- `bakasekai/common/national_focus/generic2.txt`: 54 フォーカスの `x` 座標を調整し、体制転換準備（`x = -4..-14`）、22 イデオロギー枝（`x = 0` 基点）、7 枝内部の重なりを解消して全 22 イデオロギーで重複 0 件化。
- `bakasekai/interface/_bsm_opening_event.gui` / `bakasekai/localisation/japanese/bakasekai/bsm_OE_l_japanese.yml`:
  - 3 ページ目（経済・通貨・威信・経済同盟）と 4 ページ目（文明度・統合力・伝統・探検隊・特殊研究・堕ちた帝国）にシステムガイド本文を追加し、最終更新日を `2026/11/23` へ更新。

---

## 3. Phase 2：既存独自システムの実質化（実装済み・静的検証済み）

> **AI周期確定**: ユーザー指定により **4ヶ月に1回（`global.month = 4 / 8 / 12`）** で確定・実装（`_bsm_system.txt` `on_monthly` 内の既存 `every_country` ループから `is_ai = yes` かつ非 `management_system` 国にのみ `bsm_stellaris_ai_quarterly_step` を呼び出し）。

1. **アノマリー探検隊（AS）のゲーム性強化**
   - `bakasekai/common/scripted_effects/_bsm_AS_expedition.txt`:
     - `bsm_AS_update_exp_max` を追加（基礎 3、探索伝統 Lv5 で +1、Lv7 またはアセンション 1/5 で +1、最大 5）し `bsm_AS_init`・`bsm_AS_weekly_tick`・`bsm_AS_form_team` に接続。
     - `bsm_AS_rebuild_team_display` で維持費を再計算化（稼働・支援時 5/20/50 UC、待機時 2/10/25 UC）しつつ、`status = 2` 解析支援ボーナス `bsm_AS_support_bonus`（+0.10/+0.20/+0.35、上限 1.0）を算出。
     - `bsm_AS_support_team` 追加、`bsm_AS_recall_team` の `status = 1/2` 両対応、`bsm_AS_monthly_upkeep` の UC 不足時自動帰還（`bsm_AS_upkeep_halted`）。
     - 規模別探索速度（小 `12+lv*2` / 中 `18+lv*3` / 大 `26+lv*4` + 探索伝統）、Lv 上限 10、大規模隊の 25% +15 NUP ボーナス、`status = 2` 支援進行。
     - `bsm_AS_discover_anomaly`: ランダム開始 + 32 刻み巡回で隊規模別の難易度帯を探索し、枯渇時は全未所持へフォールバック。
     - `bsm_AS_research_weekly`: 速度倍率を `1 + bsm_stellaris_anomaly_research_bonus + bsm_AS_support_bonus + modifier@AS_AN_analyze_speed_factor`（0.25〜3.0）へ拡張。
   - `bakasekai/common/scripted_effects/_bsm_stellaris_anomaly_integration.txt`:
     - `bsm_stellaris_anomaly_tradition_bonus` を難易度段階（<=25 / <=40 / <=60 / >60）× 7 カテゴリ報酬＋追加特性 10 種の解禁へ全面刷新。
     - `bsm_stellaris_anomaly_research_speed_calc` に `scientific_breakthrough`（+0.12）と `ascension_park_1`（+0.15）を接続し上限 0.75 へ調整。
   - GUI/ディシジョン/Loc: `bsm_AS.gui`、`bsm_AS_window.txt`、`bsm_AS_l_japanese.yml` に「解析支援」「帰還」操作を整備し、旧 `AN_research_decision_1/2` を `visible = { always = no }` で整理。
2. **ステラリス要素（伝統・特性・アセンション）の整合と深掘り**
   - `bakasekai/common/ideas/_bsm_stellaris_traits_detailed.txt`: `isolationist` の逆符号バグを修正（`enemy_justify_war_goal_time = 0.25`, `stability_factor = 0.08`, `consumer_goods_factor = -0.03`）し、BSM 独自 modifier（`weekly_Cultural_Degree`, `daily_National_Unity_Power_gain`, `National_Unity_Power_gain_factor`, `Unified_Currency_gain_factor`, `ea_influence_factor`, `bsm_prestige_factor`, `bsm_prestige_flat`, `bsm_gdp_factor`, `MD_gain_factor`, `AS_AN_analyze_speed_factor`）を各伝統・アセンション・特性へ配線。
   - `bakasekai/common/scripted_triggers/_bsm_stellaris_triggers.txt`: 8 つの `bsm_stellaris_prefers_*_ascension` を BSM 全 22 イデオロギー対応へ拡張（各イデオロギー 3 枠）。
   - `bakasekai/common/scripted_effects/_bsm_stellaris_effects.txt` / `_bsm_system.txt`: 7 ツリー個別コスト（適性 0.75 倍丸め）、アセンション取得への思想適性強制、追加特性 10 種の解禁条件・装備/解除ラッパー完全化、軽量 AI 用 `bsm_stellaris_ai_quarterly_step`（年 3 回＝4・8・12 月）を追加。
   - GUI/ディシジョン/Loc: `bsm_stellaris.gui`（860x640、3 タブを `guiTypes` 直下に配置）、`bsm_stellaris_scripted_loc.txt`、`bsm_stellaris.txt`（`parent_window_name = "bsm_stellaris_window"` 連動）、`_bsm_stellaris_traits_decisions.txt`（未配線 9 特性の装備/解除ディシジョン追加）、`_bsm_stellaris_l_japanese.yml` を整備。なお Win95 再生成ツールは Pillow 未導入環境のため既存スプライト・フォントを再利用。
3. **特殊研究・鉱山・傭兵・導線整理**
   - 特殊研究（`_bsm_special_research_effects.txt` / `_bsm_special_research_l_japanese.yml`）: 物理・社会・工学カード提示を最大 3 回上限付き `while_loop_effect`＋条件ガード付き重み抽選へ刷新（戦時・思想・伝統・造船所・経済法連動）し、レア 3 種・統合研究所完了時に追加特性解禁を接続。
   - 鉱山（`_bsm_mine.txt` / `events/_bsm_mine.txt`）: `calc_mine_total` と月次イベントに `jewel_mine`（1.5 倍換算）を組み込み、月次抽選率バランス調整（無風 82%）・`mine.4` 2 択化・デバッグ `log` 削除を実施。
   - 傭兵（`_bsm_mercenary.txt` / `_bsm_mercenary_system.txt` / `events/_bsm_mercenary_events.txt`）: `mercenary_sync_remaining` による残枠厳格判定、3 ヶ月未払い時の契約破棄危機イベント `bsm_mercenary.1`、正規軍編入ディシジョン `mercenary_system_regularize`、および `bsm_system_l_japanese.yml` の重複キー・文字列ズレ修正を実施。
   - 導線（`BSM_topbar.txt` / `_bsm_econ_l_japanese.yml`）: 威信ランクバッジクリックで経済同盟タブ 4（世界威信ランキング）を開閉できるよう接続。

---

## 4. Phase 3：エコシステム統合・汎用国家コンテンツ・任意収穫システム（実装済み・静的検証済み）

1. **マクロ循環の接続**
   - `bakasekai/common/ideas/_bsm_econ_laws.txt`：`bsm_finance_law`（`bsm_command_finance` / `bsm_state_finance` / `bsm_mixed_finance` [既定] / `bsm_free_finance` / `bsm_financial_hub`）と `bsm_labor_law`（`bsm_penal_labor` / `bsm_forced_labor` / `bsm_standard_labor` [既定] / `bsm_worker_protection` / `bsm_welfare_labor`）を各 5 段階へ拡張。`bsm_gdp_factor`、`Unified_Currency_gain_factor`、`bsm_prestige_factor`、`ea_influence_factor`、汎用スケーリング modifier（`bsm_domestic_strike_chance`、`bsm_domestic_riot_chance`、`bsm_monthly_worker_death_chance`、`bsm_population_growth_factor_per_living_standard`）、および `on_add` NCS ツールチップ（`bsm_econ_law_ncs_*_tt`）で経済成長と国内安定のトレードオフを接続。
   - `bakasekai/common/scripted_effects/_bsm_national_currency.txt`：`bsm_nc_monthly_update` へ金融法・労働法・`bsm_gdp_growth_pct`・`bsm_prestige_rank` を接続（`bsm_living_standard` は未設定時のフォールバックに限定）し、`bsm_nc_calc_uc_modifier`（`-0.35..0.40` クランプ）および `bsm_nc_currency_union_monthly`（盟主威信ランク・金融法連動）を更新。
   - `bakasekai/common/scripted_effects/bsm_economic_alliance_calculations.txt`・`bsm_ea_metrics_effects.txt`・`bsm_ea_recruit_effects.txt`：`bsm_ea_calc_sphere_influence`（`bsm_gdp_real / 100`・`bsm_prestige_rank`・`bsm_prestige`）、`bsm_update_economic_alliance_power_share`（`bsm_ea_integration_score` シナジー係数 `global.bsm_ea_g_integ_mult` `0.75..1.25`・陣営上限 `0.06`）、`bsm_ea_total_gdp` / `bsm_ea_avg_gdp` / `bsm_ea_avg_prestige`、危機圧力・統合度スコア・`bsm_ea_attractiveness`・投資必要度スコア（`bsm_ea_preferred_action` 含む）・通貨バスケット重み/収斂、`bsm_ea_apply_join_bias`、`bsm_ea_evaluate_acceptance`（`bsm_ea_recruit_acceptance_score` 0〜100）、月次 `bsm_ea_sync_leader_passive_pull`（`bsm_ea_attract_synced_month` 25 日クールダウン・隣接/従属国のみ）を実装。既存の `min`/`max` クランプ逆転および `PREV.temp` スコープ跨ぎ参照を修正。
   - `bakasekai/localisation/japanese/_bsm_econ_l_japanese.yml`：39 キーを更新・追加（UTF-8 with BOM）。
2. **汎用NF・汎用ディシジョン／イベント刷新**
   - `bakasekai/common/national_focus/hre_industry.txt`・`hre_resource.txt`・`hre_army.txt`・`generic2.txt`：Phase 1 の `x`/`y` 座標を維持したまま、`Cultural_Degree`・`National_Unity_Power`・`Unified_Currency`・特殊研究局/カード更新・首都金山レベル（`add_gold_mine_level`、首都 scope `PREV` 修正済み）・傭兵枠（`MS_max`）・Stellaris 特性/エッセンス/アノマリー在庫・汎用フレーバー解禁フラグ（`bsm_generic_flavor_unlocked`）への導線を接続。
   - `bakasekai/common/decisions/categories/_bsm_generic_flavor_categories.txt`・`bakasekai/common/decisions/_bsm_generic_flavor_decisions.txt`・`bakasekai/events/_bsm_generic_flavor_events.txt`：BSM 世界観に沿った新規汎用ディシジョン 7 件（`bsm_gf_currency_stabilization_ops`、`bsm_gf_international_exposition`、`bsm_gf_shiga_legacy_audit` [`fire_only_once = yes` と `remove_effect` 側フラグ付与へ修正済み]、`bsm_gf_academic_cultural_patronage`、`bsm_gf_mercenary_border_charter`、`bsm_gf_mining_guild_expedition`、`bsm_gf_civic_tradition_symposium`）と連動イベント `bsm_generic_flavor.1`〜`7` を新設。
   - `bakasekai/localisation/japanese/bakasekai/_bsm_generic_flavor_l_japanese.yml`：128 ユニークキーを追加（欠落していた `generic_hinnulism_*` 11 キー補完含む、UTF-8 with BOM）。
3. **Game Rule 任意有効化版「収穫システム」**
   - `bakasekai/common/game_rules/bsm_harvest_rules.txt`：`bsm_harvest_system_rule`（`RULE_GROUP_GAMEPLAY`、既定 `BSM_HARVEST_DISABLED`、有効化 `BSM_HARVEST_ENABLED`）を新設。
   - `bakasekai/common/on_actions/_bsm_harvest_on_actions.txt`・`bakasekai/common/scripted_effects/_bsm_Harvest_System.txt`：`on_startup` と `on_monthly`（`global.month = 4 / 8 / 12`＋`global.bsm_harvest_last_cycle_day > 100` ガード）を `BSM_HARVEST_ENABLED` で厳格ゲート（既定 OFF 時は無負荷）。配列ログと `every_state` 走査を廃止し、O(1) 集約評価（`bsm_harvest_startup` / `bsm_harvest_init_country` / `bsm_harvest_recalculate_forecasts` / `bsm_harvest_periodic_batch` / `bsm_harvest_evaluate_country`）へ軽量化し、豊作/平作/不作/飢饉を UC・4 段階 idea・汎用スケーリング modifier へ接続。
   - `bakasekai/common/ideas/_bsm_Harvest_System.txt`・`common/decisions/categories/_bsm_Harvest_System.txt`・`common/decisions/_bsm_Harvest_System.txt`・`common/scripted_guis/_bsm_Harvest_System.txt`・`common/scripted_localisation/_bsm_Harvest_System.txt`・`events/_bsm_HarvestSystem.txt`・`bakasekai/localisation/japanese/bakasekai/Harvest_System_l_japanese.yml`：カテゴリ 2・ディシジョン 14（`bsm_Harvest_develop`・`bsm_food_reform`）・GUI 2（`ai_enabled = { always = no }`）・イベント 4（`bsm_HS.0/1/4/5`）すべてを `BSM_HARVEST_ENABLED` でゲートし、163 キーのローカライズを更新（`[ROOT.GetName]` 構文修正含む、UTF-8 with BOM）。`interface/_bsm_Harvest_System.gui` と `modifier_definitions/_bsm_HarvestSystem.txt` は未変更。

---

## 5. 検証方針・Phase 3 静的検証結果

- **静的検証方針（各 Phase 完了時）**: `python3 -B tools/validate_mod.py bakasekai`（0 errors、新規 warning 増加なし）、GUI ブレース釣り合い、座標重複チェッカ、UTF-8 with BOM 確認。
- **Phase 3 統合静的検証（完了・PASS）**:
  - `python3 -B tools/validate_mod.py bakasekai`: `Validation PASSED: 0 errors, 138 warning(s)`（ベースライン 138 件から新規 warning 0）。
  - スクリプト検証（対象 `.txt` 21/21 ファイル）: 全ファイル `depth=0, min_depth=0`、バニラ ideology key 混入 0、`clamp_*` 全件 `var =` 明記、時限フラグ全件 `flag =` 明記、`PREV.id` 残存 0、`hidden = yes` / `listboxType` 追加なし。
  - NF 座標検証: `generic2.txt`（274 フォーカス）・`hre_industry.txt`（40）・`hre_resource.txt`（20）・`hre_army.txt`（61）の座標維持、全 22 イデオロギー＋共有 NF（102 個）で座標重複 0。
  - ローカライズ検証（対象 `.yml` 3 ファイル）: 単一 UTF-8 with BOM・`l_japanese:`・ファイル内外重複 0・禁止書式 0・欠落キー 0（`generic2.txt` 274 件含む）。
  - 収穫システムルール監査: 既定 `BSM_HARVEST_DISABLED`、全 on_action / カテゴリ 2 / ディシジョン 14 / GUI 2 / イベント 4 / 効果 5 が `BSM_HARVEST_ENABLED` ゲート済み。既存未コミット/未追跡 409 ファイルの意図しない変更なし。
- **実機確認（Windows / HOI4 実環境側で実施・未確認）**:
  - `error.log` 確認および `on_actions` 発火回数のログ確認（`global.passed_month` 等。なお収穫システムの周期バッチは `_bsm_system.txt` pass `(5)` の `global.month` 更新直後へ統合済みのため、実ゲーム上も 4 月 / 8 月 / 12 月に発火）。
  - `imgui show profiler` による `daily` / `weekly` / `monthly` 負荷計測。
  - OE 3・4 ページのスクロール／文字収まり確認、Generic ツリーの見た目確認、Win95 テーマ生成物の `--check`（Pillow 環境）。
  - Phase 3 実ゲーム挙動確認（EA 統合度・加盟誘致・投資計算、NCS と金融/労働法のトレードオフ、汎用 NF 首都 `add_gold_mine_level` 適用、収穫ルール ON/OFF 切替）。
