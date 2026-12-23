# UTP ユートピア (南太平洋「地上最良の共和国」) シナリオ設計書

## 1. 世界設定と前提
- **国家名 / タグ**: ユートピア (`UTP`)
- **首都・版図**: ニューカレドニア (`635`・クロム 90) を首都とし、南太平洋・中部太平洋の15州 (`270, 633, 634, 635, 636, 639, 641, 642, 643, 647, 684, 725, 727, 734, 998`) を領有する島嶼連邦共和国。
- **前史との接続**: 1910年ハレー彗星騒動時に「滅亡するなら楽しく暮らそう」と国際酸素生成合弁会社への出資を見送り、滋賀会議後の難民や理想主義官僚を受け入れて「憲法で幸福を義務化した国家」として成立。

## 2. 二大国家指標（変数システム）
- `UTP_happiness` (`0–100`, 初期値 `65`): 公表幸福度。高いほど表面的な安定度・政治秩序を維持しやすいが、統計改竄に頼るほど乖離が蓄積する。
- `UTP_reality_gap` (`0–100`, 初期値 `20`): 公表統計と島嶼住民の実感の乖離度。`70` 以上に達すると秘密危機**「幸福OSブルースクリーン危機」**が発火・解放される。

## 3. パラドックス社4作品モチーフの設計路線 + 秘密危機
1. **Stellaris型（電脳共感テクノクラシー / `technicalism`）**: 神経共感リンク・アノマリー局との連動（`bsm_stellaris` / `Cultural_Degree` シナジー）・研究枠拡張。
2. **CK型（南洋封土と宮廷幸福評議会 / `constitutional_monarchy`）**: 各島の指導者を男爵・公爵に見立てた分割相続と外交祝祭・高安定路線。
3. **Victoria型（POP幸福度台帳と社会工学 / `civilism`）**: ニーズ集計台帳・民間インフラ整備・産業効率重視。
4. **EU4型（南海幸福勅許会社・重商帝国 / `futurism`・専制化）**: 造船・船団護衛・オセアニア交易独占と積極的な海外進出。
5. **秘密BSOD危機（`utp_scenario.9`）**:
   - **「不幸せになる権利」 (`democratic_ideology` / `anarchism`)**: 強制幸福法を廃止し、真の市民的自由と高い `weekly_Cultural_Degree` を獲得。
   - **「幸福OS Ver.98 強制再起動」 (`stupidism`)**: 全数値 `100` 固定・高い工業力と降伏限界を得る代わりに `Cultural_Degree` と研究速度を代償にする狂気のディストピア。

## 4. 太平洋外交と既存MOD要素の接続
- **日本 (`JPN`)**: `JPN_invade_paradise` の標的に対し、クロム特恵取引協定 (`utp_scenario.6–8`) で協調するか、対日警戒で珊瑚海要塞化・防衛連盟へ向かうかの緊張軸。
- **エロマンガ島 (`ERO`)**: 「規制からの開放 vs 幸福の義務化」という価値観の対比を巡る観光協定または競合関係 (`utp_scenario.12–13`)。
- **エミュー帝国 (`AUS`)・オーストラリア (`AST`)**: オセアニア連絡協定と南洋防衛構想。

## 5. 主要ファイル一覧
- 歴史・編成: `bakasekai/history/countries/UTP - Utopia.txt`, `bakasekai/history/units/UTP_happiness_guard.txt`
- 人物: `bakasekai/common/characters/UTP.txt`
- スクリプト効果・トリガー: `bakasekai/common/scripted_effects/UTP_scenario_effects.txt`, `bakasekai/common/scripted_triggers/UTP_scenario_triggers.txt`
- 国民精神・企業: `bakasekai/common/ideas/UTP_ideas.txt`
- 国家方針 (48個): `bakasekai/common/national_focus/UTP.txt`
- イベント (14本): `bakasekai/events/UTP.txt`
- ディシジョン (8本): `bakasekai/common/decisions/categories/UTP_decision_categories.txt`, `bakasekai/common/decisions/UTP_decisions.txt`
- 外交・AI: `bakasekai/common/opinion_modifiers/UTP_opinion_modifiers.txt`, `bakasekai/common/ai_strategy/UTP_strategies.txt`
- 日本語ローカライズ: `bakasekai/localisation/japanese/UTP_*_l_japanese.yml`

## 6. 5学派システムとの接続（2026-12-18）
- 4つの設計路線は、共通の学派フラグ `bsm_school_*` も立てる。学派ごとの外交（政略結婚、外交戦、勅許状、観測所）は「学派外交」カテゴリに出る。
- 解禁する方針の一覧と全体の設計は [PARADOX_SCHOOLS_design.md](./PARADOX_SCHOOLS_design.md) を正とする。
- CK路線では当主ルイ＝ヴァロワ＝ヌメアの死で継承危機 (`bsm_school.10`) が一度だけ起きる。後継者7人は `common/characters/UTP.txt` にあり、分割相続ではフィジー、タヒチ、ミクロネシアが従兄弟国になる。
- CK路線の縁組は、オセアニアに実在した5つの王家（トゥポウ家、マオリ王の家、マケア・ヌイ家、リマタラ王家、ウベア王家）と、海の向こうの王朝への求婚使節 (`bsm_school.60`〜`.67`) で進む。ハプスブルク家と東伏見家は題材にしない。
