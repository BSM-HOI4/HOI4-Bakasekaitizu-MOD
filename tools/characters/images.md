# 追加すべき画像の一覧

全2427件の詳細（置く場所、候補の画像、ライセンス、作者）は [images.csv](images.csv)。この2つは `image_list.py` が作る。

| 優先度 | 内容 | 件数 | 候補の画像あり |
|---|---|---|---|
| A | 開始時に地図にある国の国家元首 | 25 | 17 |
| B | 地図にまだない国（独立・分裂で出る国）の国家元首 | 444 | 360 |
| C | 地図にある国の将軍・提督・政治家 | 138 | 107 |
| D | 地図にまだない国の将軍・提督・政治家 | 1534 | 1136 |
| E | 前からいる人物で、自分の画像がないもの | 286 | 0 |

いまは全員に本体の汎用の肖像を当ててあるので、画像がなくてもゲームは動く。

## 画像の入れ方

1. 大きい肖像は 156x210、顧問と指揮官の小さい絵は 65x67 の DDS にする。どちらも4の倍数ではないので、ミップマップは付けない（1.20 ではエラーになる）。
2. 一覧の「置くファイル」の名前で `bakasekai/gfx/leaders/BSM/` に置く。小さい絵は省いてもよい。
3. `python3 tools/characters/make_characters.py` を動かすと、置いた分だけ汎用の肖像と入れ替わる。続けて `image_list.py` を動かすと一覧からも消える。

ライセンスが「作者名の表示が必要」のものは、使うときに作者とライセンスを `bakasekai/gfx/leaders/BSM/CREDITS.txt` などに書く。

## 優先度 A

| タグ | 国 | 人物 | 生没年 | 候補 | 備考 |
|---|---|---|---|---|---|
| AMA | アマゾン | カンディド・ロンドン | 1865-1958 | [Public domain](https://commons.wikimedia.org/wiki/File:C%C3%A2ndido_Mariano_da_Silva_Rondon%2C_General.tif) |  |
| CAN | カナダ | トゥイーズミュア男爵ジョン・バカン | 1875-1940 | [Public domain](https://commons.wikimedia.org/wiki/File:Lord_tweedsmuiir.jpg) |  |
| CCS | 南西諸島 | 漢那憲和 | 1877-1950 | [Public domain](https://commons.wikimedia.org/wiki/File:Kenwa_Kanna_1937.jpg) |  |
| CEU | セウタ | アントニオ・ロペス・サンチェス＝プラド | 1888-1936 | [CC BY-SA 3.0](https://commons.wikimedia.org/wiki/File:Sanchez_Prado_%28Ceuta%29.jpg) | 作者名の表示が必要 |
| DRS | シンガポール | 陳嘉庚 | 1874-1961 | [CC BY-SA 3.0](https://commons.wikimedia.org/wiki/File:Chenjiageng.JPG) | 作者名の表示が必要 |
| ECU | エクアドル | フアン・テパノ | 1867-1947 | [Public domain](https://commons.wikimedia.org/wiki/File:Juan_Tepano_%28full%29.jpg) |  |
| ERO | エロマンガ | 大首長ノボ・マトゥア |  | なし | BSM独自の人物。絵を描き起こす |
| EUR | ヨーロッパ | リヒャルト・クーデンホーフ＝カレルギー | 1894-1972 | [Public domain](https://commons.wikimedia.org/wiki/File:Graf_Richard_Nikolaus_von_Coudenhove-Kalergi_%281894%E2%80%931972%29_~1930.jpg) |  |
| FRP | 太平洋 | 賀川豊彦 | 1888-1960 | [Public domain](https://commons.wikimedia.org/wiki/File:Toyohiko_Kagawa_close-up_%28cropped%29.jpg) |  |
| GMI | グアム | ベンジャミン・ヴォーン・マキャンディッシュ | 1886-1975 | なし | 候補なし。別に探すか描き起こす |
| GRL | グリーンランド | エスケ・ブルン | 1904-1987 | なし | 候補なし。別に探すか描き起こす |
| GSM | ドイツ領サモア | オラフ・フレデリック・ネルソン | 1883-1944 | [Public domain](https://commons.wikimedia.org/wiki/File:Ta%E2%80%99isi_O.F._Nelson_%28cropped%29.png) |  |
| HBC | ハドソン湾会社 | パトリック・アシュリー・クーパー | 1887-1961 | なし | 候補なし。別に探すか描き起こす |
| IRN | イラン | モハンマド・モサッデク | 1882-1967 | [Public domain](https://commons.wikimedia.org/wiki/File:Dr_Mohammad_Mosaddeq.jpg) |  |
| ISL | アイスランド | ヘルマン・ヨーナソン | 1896-1976 | [Public domain](https://commons.wikimedia.org/wiki/File:Herman_Jonass%C3%B3n.jpg) |  |
| JSH | 四国連邦 | 三木武夫 | 1907-1988 | [CC BY 4.0](https://commons.wikimedia.org/wiki/File:Takeo_Miki_19741209.jpg) | 作者名の表示が必要 |
| MDV | モルディブ | ハサン・ヌーラッディーン2世 | 1887-1967 | なし | 候補なし。別に探すか描き起こす |
| NMR | モレネ | ヴィルヘルム・モリー | 1838-1919 | [Public domain](https://commons.wikimedia.org/wiki/File:Wilhelm_Molly.jpg) |  |
| NXM | ナヒチェヴァン | ジャムシッド・ナヒチェヴァンスキー | 1895-1938 | [Public domain](https://commons.wikimedia.org/wiki/File:Jamshid_Nakhchivanski_in_1931.jpg) |  |
| PML | メリリャ | エリセオ・アルバレス＝アレナス | 1882-1966 | [Public domain](https://commons.wikimedia.org/wiki/File:Eliseo_%C3%81lvarez-Arenas_Romero_Barcelona_1939_bis.jpg) |  |
| SAM | 南アメリカ | ビクトル・ラウル・アヤ・デ・ラ・トーレ | 1895-1979 | [Public domain](https://commons.wikimedia.org/wiki/File:V%C3%ADctor_Ra%C3%BAl_Haya_de_la_Torre.jpg) |  |
| SJK | スリジャヤワルダナプラコッテ | ドン・バロン・ジャヤティラカ | 1868-1944 | [Public domain](https://commons.wikimedia.org/wiki/File:Don_Baron_Jayatilaka_%281868-1944%29.jpg) |  |
| UTP | ユートピア | ユートパス王 |  | なし | BSM独自の人物。絵を描き起こす |
| XIC | 未確認先住民連合 | 未確認の長老 |  | なし | BSM独自の人物。絵を描き起こす |
| XXX | 管理システム | 管理者 root |  | なし | BSM独自の人物。絵を描き起こす |

## 優先度 E

| タグ | 人物 | いまの指定 | 状態 |
|---|---|---|---|
| ABK | Kirill Bechvaya | `GFX_portrait_Kirill_Bechvaya` | 汎用の肖像 |
| AFG | Akram Sattari | `GFX_portrait_Akram_Sattari` | 汎用の肖像 |
| AFG | Yaqub Khan | `GFX_portrait_Yaqub_Khan` | 汎用の肖像 |
| AFG | Mihrdil Shahnawaz | `GFX_portrait_Mihrdil_Shahnawaz` | 汎用の肖像 |
| AFG | Sardar Shah Wali Khan | `GFX_portrait_Sardar_Shah_Wali_Khan` | 汎用の肖像 |
| ALB | Enver Hoxha | `GFX_portrait_Enver_Hoxha` | 汎用の肖像 |
| ALB | Eqrem Belishi | `GFX_portrait_Eqrem_Belishi` | 汎用の肖像 |
| ALB | Xhemal Aranitasi | `GFX_portrait_Xhemal_Aranitasi` | 汎用の肖像 |
| ALT | Grigory Gurkin | `GFX_portrait_Grigory_Gurkin` | 汎用の肖像 |
| ALT | Samuil Yufit | `GFX_portrait_Samuil_Yufit` | 汎用の肖像 |
| AOI | ルッジェロ・サンティーニ | `GFX_Portrait_Italy_Generic_land_7` | 汎用の肖像 |
| AOI | ヴィンチェンゾ・デ・フェオ | `GFX_Portrait_Italy_Generic_navy_3` | 汎用の肖像 |
| ARG | Nimo de Anquín | `GFX_portrait_Nimo_de_Anquin` | 汎用の肖像 |
| ARG | Marcelo T. de Alvear | `GFX_portrait_Marcelo_T_de_Alvear` | 汎用の肖像 |
| ARG | Roberto María Ortiz | `GFX_portrait_Roberto_Maria_Ortiz` | 汎用の肖像 |
| ARG | セニョール・イルテル | `GFX_portrait_south_america_generic_leader_1` | 汎用の肖像 |
| ARG | Arturo Rawson | `GFX_portrait_Arturo_Rawson` | 汎用の肖像 |
| ARG | Juan Pistarini | `GFX_portrait_Juan_Pistarini` | 汎用の肖像 |
| ARG | Alberto Teisaire | `GFX_portrait_Alberto_Teisaire` | 汎用の肖像 |
| AUS | アルトゥル・ザイス＝インクヴァルト | `GFX_portrait_AUS_arthur_seyss-inquart` | 汎用の肖像 |
| BEL | ジョゼフ・ジャックモット | `GFX_portrait_BEL_joseph_jacquemotte` | 汎用の肖像 |
| BEL | M・C・L・カイェルツ | `GFX_portrait_BEL_mcl_keyaerts` | 汎用の肖像 |
| BEL | ジル・ウィヴェケンス | `GFX_portrait_BEL_gilles_wyvekens` | 汎用の肖像 |
| BHU | Tsarong Wangyal | `GFX_portrait_Tsarong_Wangyal` | 汎用の肖像 |
| BHU | Gendün Rinpoche | `GFX_portrait_Gendun_Rinpoche` | 汎用の肖像 |
| BHU | Andruk Tashi | `GFX_portrait_Andruk_Tashi` | 汎用の肖像 |
| BOL | Óscar Únzaga de la Vega | `GFX_portrait_Oscar_Unzaga_de_la_Vega` | 汎用の肖像 |
| BOL | Jorge Blanco | `GFX_portrait_Jorge_Blanco` | 汎用の肖像 |
| BOL | Severino Ruíz-Tagle | `GFX_portrait_Severino_Ruiz-Tagle` | 汎用の肖像 |
| BRA | アルマンド・サレス | `GFX_portrait_BRA_armando_sales` | 汎用の肖像 |
| BRA | エウリコ・ガスパール・ドゥトラ | `GFX_portrait_BRA_eurico_gaspar_dutra` | 汎用の肖像 |
| BRA | マスカレニャス・デ・モライス | `GFX_portrait_BRA_mascarenhas_de_morais` | 汎用の肖像 |
| BSK | Yakov Borisovich Bykin | `GFX_portrait_Yakov_Borisovich_Bykin` | 汎用の肖像 |
| BUK | Polat Usmon Khodzhayev | `GFX_portrait_Polat_Usmon_Khodzhayev` | 汎用の肖像 |
| BUL | ゲオルギ・ポポフ | `GFX_portrait_BUL_georgi_popov` | 汎用の肖像 |
| BUL | ニコラ・ナコフ | `GFX_portrait_BUL_nikola_nakov` | 汎用の肖像 |
| BUL | ヴァシル・ボイデフ | `GFX_portrait_BUL_vasil_boydev` | 汎用の肖像 |
| BUL | ニコラ・ペトコフ | `GFX_portrait_BUL_nikola_petkov` | 汎用の肖像 |
| BYA | Seymon Ignatyev | `GFX_portrait_Seymon_Ignatyev` | 汎用の肖像 |
| BYA | Chakravartin Bidia Dandarovitch Dandaron | `GFX_portrait_Chakravartin_Bidia_Dandarovitch_Dandaron` | 汎用の肖像 |
| CAN | トーマス・ヴィクター・アンダーソン | `GFX_portrait_CAN_thomas_victor_anderson` | 汎用の肖像 |
| CAN | パーシバル・ジョン・モンタギュー | `GFX_portrait_CAN_percival_john_montague` | 汎用の肖像 |
| CHI | 張国燾 | `GFX_portrait_CHI_zhang_guotao` | 汎用の肖像 |
| CHL | ホルヘ・ゴンサレス・フォン・マレース | `GFX_portrait_Jorge_Gonzalez_von_Marees` | 汎用の肖像 |
| CHL | カルロス・コントレラス・ラバルカ | `GFX_portrait_Carlos_Contreras_Labarca` | 汎用の肖像 |
| CHL | アウグスト・ピノチェト | `gfx/leaders/South America/Portrait_South_America_Generic_3.dds` | 汎用の肖像 |
| CHL | ペドロ・アギーレ・セルダ | `GFX_portrait_Pedro_Aguirre_Cerda` | 汎用の肖像 |
| CHL | オスカル・エスクデロ・オタローラ | `gfx/leaders/South America/Portrait_South_America_Generic_land_1.dds` | 汎用の肖像 |
| CHL | ドミンゴ・ブランコ | `GFX_portrait_Domingo_Blanco` | 汎用の肖像 |
| CHL | CHL_pioneer_god | `GFX_CHL_idea_pioneer_god` | 画像の名前が定義されていない |
| CHL | CHL_pioneer_reimu | `GFX_CHL_idea_pioneer_reimu` | 画像の名前が定義されていない |
| CHL | CHL_pioneer_marisa | `GFX_CHL_idea_pioneer_marisa` | 画像の名前が定義されていない |
| CHU | Gerasim Ivanovich Ivanov | `GFX_portrait_Gerasim_Ivanovich_Ivanov` | 汎用の肖像 |
| CIN | Hasan Israilov | `GFX_portrait_Hasan_Israilov` | 汎用の肖像 |
| CIN | Yusup Tambiev | `GFX_portrait_Yusup_Tambiev` | 汎用の肖像 |
| COL | Mariano Ospina Pérez | `GFX_portrait_Mariano_Ospina_Perez` | 汎用の肖像 |
| COL | Eduardo Santo | `GFX_portrait_Eduardo_Santo` | 汎用の肖像 |
| COL | Gustavo Rojas Pinilla | `GFX_portrait_Gustavo_Rojas_Pinilla` | 汎用の肖像 |
| COL | David de Vidal | `GFX_portrait_David_de_Vidal` | 汎用の肖像 |
| COL | Isidoro Sotomayor | `GFX_portrait_Isidoro_Sotomayor` | 汎用の肖像 |
| COS | José María Barahona | `GFX_portrait_Jose_Maria_Barahona` | 汎用の肖像 |
| COS | Lisandro Barillas | `GFX_portrait_Lisandro_Barillas` | 汎用の肖像 |
| COS | Jorge Peralta | `GFX_portrait_Jorge_Peralta` | 汎用の肖像 |
| COS | León Cortés Castro | `GFX_portrait_Leon_Cortes_Castro` | 汎用の肖像 |
| CRI | Ilyas Tarkhan | `GFX_portrait_Ilyas_Tarkhan` | 汎用の肖像 |
| CUB | Guillermo Cabral | `GFX_portrait_Guillermo_Cabral` | 汎用の肖像 |
| CUB | Wenceslao Carmona | `GFX_portrait_Wenceslao_Carmona` | 汎用の肖像 |
| CUB | Gregorio Morales | `GFX_portrait_Gregorio_Morales` | 汎用の肖像 |
| CUB | Federico Laredo Brú | `GFX_portrait_Federico_Laredo_Bru` | 汎用の肖像 |
| CZE | フランティシェク・ハヴリーク | `GFX_portrait_CZE_frantishek_havlik` | 汎用の肖像 |
| DAG | Adil-Girey Takhtarov | `GFX_portrait_Adil-Girey_Takhtarov` | 汎用の肖像 |
| DAG | Khair Hajji Uzunsky | `GFX_portrait_Khair_Hajji_Uzunsky` | 汎用の肖像 |
| DEN | Frits Clausen | `GFX_portrait_Frits_Clausen` | 汎用の肖像 |
| DEN | Aksel Larsen | `GFX_portrait_Aksel_Larsen` | 汎用の肖像 |
| DEN | Peter Rochegune Munch | `GFX_portrait_Peter_Rochegune_Munch` | 汎用の肖像 |
| DEN | Wilhelm Wain Prior | `GFX_portrait_Wilhelm_Wain_Prior` | 汎用の肖像 |
| DOM | Jacinto Gonzáles | `GFX_portrait_Jacinto_Gonzales` | 汎用の肖像 |
| DOM | Fernando Bayo | `GFX_portrait_Fernando_Bayo` | 汎用の肖像 |
| DOM | Horacio Cabral | `GFX_portrait_Horacio_Cabral` | 汎用の肖像 |
| DOM | Jacinto Peynado | `GFX_portrait_Jacinto_Peynado` | 汎用の肖像 |
| ECU | Juan Toro | `GFX_portrait_Juan_Toro` | 汎用の肖像 |
| ECU | Andrés Guilarte | `GFX_portrait_Andres_Guilarte` | 汎用の肖像 |
| ECU | José La Mar | `GFX_portrait_Jose_La_Mar` | 汎用の肖像 |
| ECU | Aurelio Mosquera | `GFX_portrait_Aurelio_Mosquera` | 汎用の肖像 |
| ELS | Victoriano Ubico | `GFX_portrait_Victoriano_Ubico` | 汎用の肖像 |
| ELS | Benito Ubico | `GFX_portrait_Benito_Ubico` | 汎用の肖像 |
| ELS | Bartolomé Vasconcelos | `GFX_portrait_Bartolome_Vasconcelos` | 汎用の肖像 |
| ENG | ホレーショ・ダンダス | `GFX_portrait_ENG_horatio_dundas` | 汎用の肖像 |
| ESP | マヌエル・アサーニャ | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | インダレシオ・プリエト | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | アルフォンソ十三世 | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | フアン・デ・ボルボン | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | マヌエル・ファル・コンデ | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | ドローレス・イバルリ | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | ホセ・ディアス | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | ホセ・ミアハ | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | ビセンテ・ロホ | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ESP | ミゲル・ブイサ | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| ETH | フィタウラリ・イエビオ・ウォルダイ | `GFX_portrait_ETH_fitawrari_yeebio_woldai` | 汎用の肖像 |
| ETH | アマレ・マコンネン | `GFX_portrait_ETH_amare_makonnen` | 汎用の肖像 |
| ETH | ハイレ・マリヤム | `GFX_portrait_ETH_haile_mariam` | 汎用の肖像 |
| FRA | ドニ・ギヨーマ | `GFX_portrait_FRA_denis_guillaumat` | 汎用の肖像 |
| FRA | アントワーヌ＝マリー＝ブノワ・べソン | `GFX_portrait_FRA_antoinemariebenoit_besson` | 汎用の肖像 |
| FRA | ガストン＝アンリ・ビヨット | `GFX_portrait_FRA_gastonhenri_billotte` | 汎用の肖像 |
| FRA | アンリ・フロイデンベルク | `GFX_portrait_FRA_henry_freydenberg` | 汎用の肖像 |
| FRA | ルネ・オルリー | `GFX_portrait_FRA_rene_olry` | 汎用の肖像 |
| GER | ヴィルヘルム3世 | `GFX_portrait_ger_wilhelm_iii` | 汎用の肖像 |
| GRE | コンスタンティノス・ツァルダリス | `GFX_portrait_GRE_konstantinos_tsaldaris` | 汎用の肖像 |
| GRE | マルコス・ドラコス | `GFX_portrait_GRE_markos_drakos` | 汎用の肖像 |
| GRE | アレクサンドロス・サケラリオウ | `GFX_portrait_GRE_alexandros_sakellariou` | 汎用の肖像 |
| GUA | Justo Arbenz | `GFX_portrait_Justo_Arbenz` | 汎用の肖像 |
| GUA | Máximo Arbenz | `GFX_portrait_Maximo_Arbenz` | 汎用の肖像 |
| GUA | Diego Barahona | `GFX_portrait_Diego_Barahona` | 汎用の肖像 |
| GXC | 陳済棠 | `GFX_portrait_GXC_chen_jitang` | 汎用の肖像 |
| GXC | 劉鵬 | `GFX_portrait_GXC_liu_peng` | 汎用の肖像 |
| GXC | 張閭 | `GFX_portrait_GXC_zhang_lu` | 汎用の肖像 |
| GXC | 李荊 | `GFX_portrait_GXC_li_ting` | 汎用の肖像 |
| HAI | Jacques Roumain | `GFX_portrait_Jacques_Roumain` | 汎用の肖像 |
| HAI | Vilbrum Soulouque | `GFX_portrait_Vilbrum_Soulouque` | 汎用の肖像 |
| HAI | Jacques Soulouque | `GFX_portrait_Jacques_Soulouque` | 汎用の肖像 |
| HON | Lorenzo Ferrera | `GFX_portrait_Lorenzo_Ferrera` | 汎用の肖像 |
| HON | Pedro Figueroa | `GFX_portrait_Pedro_Figueroa` | 汎用の肖像 |
| HON | Lisandro Machado | `GFX_portrait_Lisandro_Machado` | 汎用の肖像 |
| HUN | セーチェーニ・イシュトヴァーン | `GFX_Portrait_hungary_istvan_szechenyi` | 汎用の肖像 |
| INS | アミル・シャリフディン | `GFX_portrait_INS_amir_sjarifuddin_harahap` | 汎用の肖像 |
| INS | スハルト | `GFX_portrait_INS_suharto` | 汎用の肖像 |
| IRE | Eoin O'Duffy | `GFX_portrait_Eoin_ODuffy` | 汎用の肖像 |
| IRE | James Larkin | `GFX_portrait_James_Larkin` | 汎用の肖像 |
| IRE | William Norton | `GFX_portrait_William_Norton` | 汎用の肖像 |
| IRE | Michael Costello | `GFX_portrait_Michael_Costello` | 汎用の肖像 |
| IRQ | Yusuf Salman Yusuf | `GFX_portrait_Yusuf_Salman_Yusuf` | 汎用の肖像 |
| IRQ | Abd al-Malik ibn Hisham | `GFX_portrait_Abd_al-Malik_ibn_Hisham` | 汎用の肖像 |
| IRQ | Faisal II | `GFX_portrait_Faisal_II` | 汎用の肖像 |
| KAL | I.M Badmayev | `GFX_portrait_IM_Badmayev` | 汎用の肖像 |
| KAL | Khagan Nikolai Tundutov | `GFX_portrait_Khagan_Nikolai_Tundutov` | 汎用の肖像 |
| KAR | Pēteris Irklis | `GFX_portrait_Peteris_Irklis` | 汎用の肖像 |
| KAS | ジャンムー・カシミール摂政評議会 | `gfx/leaders/Asia/Portrait_Asia_Generic_land_1.dds` | 汎用の肖像 |
| KBK | Betal Kalmykov | `GFX_portrait_Betal_Kalmykov` | 汎用の肖像 |
| KHI | Nedirbay Aytakov | `GFX_portrait_Nedirbay_Aytakov` | 汎用の肖像 |
| KHI | Junaid Khan (Muhammet-Kurban Serdar) | `GFX_portrait_Junaid_Khan_Muhammet-Kurban_Serdar` | 汎用の肖像 |
| KKP | Islam Sadyk-ogly Aliyev | `GFX_portrait_Islam_Sadyk-ogly_Aliyev` | 汎用の肖像 |
| KOM | Pavel Murashev | `GFX_portrait_Pavel_Murashev` | 汎用の肖像 |
| LIT | ペトラス・シャッツ | `GFX_portrait_LIT_petras_schatz` | 汎用の肖像 |
| LUX | Gustave Lebeau | `GFX_portrait_Gustave_Lebeau` | 画像の名前が定義されていない |
| LUX | Frédéric Nagelmackers | `GFX_portrait_Frederic_Nagelmackers` | 画像の名前が定義されていない |
| LUX | Jean Pirson | `GFX_portrait_Jean_Pirson` | 画像の名前が定義されていない |
| LUX | Pierre Dupong | `GFX_portrait_Pierre_Dupong` | 汎用の肖像 |
| MAL | Onn Jaafar | `GFX_portrait_Onn_Jaafar` | 汎用の肖像 |
| MAL | Lai Teck | `GFX_portrait_Lai_Teck` | 汎用の肖像 |
| MAL | Ibrahim Hj Yaacob | `GFX_portrait_Ibrahim_Hj_Yaacob` | 汎用の肖像 |
| MAL | Winston Tyron | `GFX_portrait_Winston_Tyron` | 汎用の肖像 |
| MAN | 昌林·林格 | `GFX_portrait_MAN_changlin_linge` | 汎用の肖像 |
| MEL | Zinovy Zhadinov | `GFX_portrait_Zinovy_Zhadinov` | 汎用の肖像 |
| MEN | Sonin Xiangying | `GFX_portrait_Sonin_Xiangying` | 汎用の肖像 |
| MEN | Zhao Zhanshan | `GFX_portrait_Zhao_Zhanshan` | 汎用の肖像 |
| MEN | Songgotu Shangzhi | `GFX_portrait_Songgotu_Shangzhi` | 汎用の肖像 |
| MEX | バレンティン・カンパ | `GFX_portrait_MEX_valentin_campa` | 汎用の肖像 |
| MEX | フアン・アンドレウ | `GFX_portrait_MEX_juan_andreu` | 汎用の肖像 |
| MEX | エリオドロ・チャリス | `GFX_portrait_MEX_heliodoro_charis` | 汎用の肖像 |
| MEX | マヌエル・ペレス・トレビーニョ | `GFX_portrait_MEX_manuel_perez_trevino` | 汎用の肖像 |
| MEX | マヌエル・サンチェス | `GFX_Portrait_South_America_Generic_land_2` | 汎用の肖像 |
| MEX | アルベルト・ゴロスティエタ・ヴェガ | `GFX_portrait_MEX_alberto_gorostieta_vega` | 汎用の肖像 |
| MEX | ディオニシオ・ナヴァロ・アンギアーノ | `GFX_portrait_MEX_dionisio_navarro_anguiano` | 汎用の肖像 |
| MEX | パブロ・ゴンサレス・ガルサ | `GFX_portrait_MEX_pablo_gonzalez` | 汎用の肖像 |
| MNT | Krsto Popović | `GFX_portrait_europe_generic_land_19` | 汎用の肖像 |
| MNT | Blažo Jovanović | `GFX_portrait_Blazo_Jovanovic` | 汎用の肖像 |
| MON | Mingzhu Zhanshan | `GFX_portrait_Mingzhu_Zhanshan` | 汎用の肖像 |
| MON | Fu Shangzhi | `GFX_portrait_Fu_Shangzhi` | 汎用の肖像 |
| MON | Songgotu Kang'an | `GFX_portrait_Songgotu_Kangan` | 汎用の肖像 |
| MON | Khorloogiin Choibalsan | `GFX_portrait_Khorloogiin_Choibalsan` | 汎用の肖像 |
| NEP | Bhakti Thapa | `GFX_portrait_Bhakti_Thapa` | 汎用の肖像 |
| NEP | Bir Shamsher Singh Thapa | `GFX_portrait_Bir_Shamsher_Singh_Thapa` | 汎用の肖像 |
| NEP | Amar Thapa | `GFX_portrait_Amar_Thapa` | 汎用の肖像 |
| NIC | Juan Bautista Sacasa | `GFX_portrait_Juan_Bautista_Sacasa` | 汎用の肖像 |
| NIC | Francisco Leiva | `GFX_portrait_Francisco_Leiva` | 汎用の肖像 |
| NIC | José Francisco Leiva | `GFX_portrait_Jose_Francisco_Leiva` | 汎用の肖像 |
| NOA | Vasily Lemayev | `GFX_portrait_Vasily_Lemayev` | 汎用の肖像 |
| NOR | Johan Ludwig Mowinckel | `GFX_portrait_johan_ludwig_mowinckel` | 汎用の肖像 |
| NTS | Levon Mirzoyan | `GFX_portrait_generic_asia_male_01` | 汎用の肖像 |
| NTS | Saken Seifullin | `GFX_Portrait_Asia_Generic_1` | 汎用の肖像 |
| NTS | Akmal Ikramov | `GFX_portrait_asia_generic_4` | 汎用の肖像 |
| NTS | Fayzulla Khodjaev | `GFX_Portrait_Asia_Generic_land_1` | 汎用の肖像 |
| NTS | Yuldash Akhunbabaev | `GFX_Portrait_Asia_Generic_land_2` | 汎用の肖像 |
| NTS | Yakov Popok | `GFX_Portrait_Asia_Generic_2` | 汎用の肖像 |
| NTS | Kaikhaziz Atabayev | `GFX_Portrait_Asia_Generic_land_3` | 汎用の肖像 |
| NTS | Nedirbay Aytakov | `GFX_Portrait_Asia_Generic_land_4` | 汎用の肖像 |
| NTS | Moris Belotsky | `GFX_Portrait_Asia_Generic_3` | 汎用の肖像 |
| NTS | Bayaly Isakeyev | `GFX_Portrait_Asia_Generic_land_5` | 汎用の肖像 |
| NTS | Abdukadyr Urazbekov | `GFX_Portrait_Asia_Generic_land_1` | 汎用の肖像 |
| NTS | Suren Shadunts | `GFX_portrait_generic_asia_male_03` | 汎用の肖像 |
| NTS | Shah Mahmud Khan | `GFX_portrait_generic_asia_male_05` | 汎用の肖像 |
| NTS | Fazl-i-Husain | `GFX_portrait_generic_asia_male_03` | 汎用の肖像 |
| NTS | Sikandar Hayat Khan | `GFX_Portrait_Asia_Generic_1` | 汎用の肖像 |
| NTS | Khan Abdul Ghaffar Khan | `GFX_Portrait_Asia_Generic_2` | 汎用の肖像 |
| NTS | Mirza Ali Khan | `GFX_portrait_generic_asia_male_05` | 汎用の肖像 |
| NTS | Hari Singh | `GFX_Portrait_Asia_Generic_3` | 汎用の肖像 |
| NTS | Sheikh Abdullah | `GFX_portrait_asia_generic_4` | 汎用の肖像 |
| NTS | Muhammad Iqbal | `GFX_portrait_generic_asia_male_01` | 汎用の肖像 |
| NTS | Ahmad Yar Khan | `GFX_Portrait_Asia_Generic_land_2` | 汎用の肖像 |
| OMA | Ahmad ibn Ja'far | `GFX_portrait_Ahmad_ibn_Jafar` | 汎用の肖像 |
| OMA | Halil ibn Halil | `GFX_portrait_Halil_ibn_Halil` | 汎用の肖像 |
| OMA | Iskandar ibn Ali | `GFX_portrait_Iskandar_ibn_Ali` | 汎用の肖像 |
| PAN | Bartolomé Sinibaldi | `GFX_portrait_Bartolome_Sinibaldi` | 汎用の肖像 |
| PAN | Tiburcio Andino | `GFX_portrait_Tiburcio_Andino` | 汎用の肖像 |
| PAN | Aniceto Andino | `GFX_portrait_Aniceto_Andino` | 汎用の肖像 |
| PAN | Juan Demóstenes Arosemena | `GFX_portrait_Juan_Demostenes_Arosemena` | 汎用の肖像 |
| PAN | July Portocarrero | `GFX_portrait_July_Portocarrero` | 汎用の肖像 |
| PAR | Emilio Melgarejo | `GFX_portrait_Emilio_Melgarejo` | 汎用の肖像 |
| PAR | Francisco Daza | `GFX_portrait_Francisco_Daza` | 汎用の肖像 |
| PAR | Manuel de la Cruz | `GFX_portrait_Manuel_de_la_Cruz` | 汎用の肖像 |
| PAR | Higinio Morinigo | `GFX_portrait_Higinio_Morinigo` | 汎用の肖像 |
| PER | Soleyman Mirza Eskandari | `GFX_portrait_Soleyman_Mirza_Eskandari` | 汎用の肖像 |
| PER | Hasan Arfa | `GFX_portrait_Hasan_Arfa` | 汎用の肖像 |
| PER | Dalir Pesyan | `GFX_portrait_Dalir_Pesyan` | 汎用の肖像 |
| PER | Sohrab Tahmasebi | `GFX_portrait_Sohrab_Tahmasebi` | 汎用の肖像 |
| PHI | Pedro P. Baguisa | `GFX_portrait_Pedro_P_Baguisa` | 汎用の肖像 |
| PHI | Deodato Jacinto | `GFX_portrait_Deodato_Jacinto` | 汎用の肖像 |
| PHI | Hermano Jacinto | `GFX_portrait_Hermano_Jacinto` | 汎用の肖像 |
| POL | ヴワディスワフ・コルチツ | `GFX_portrait_POL_vladislav_korchits` | 汎用の肖像 |
| POR | ラウル・アウグスト・エステヴェス | `GFX_portrait_POR_raul_augusto_esteves` | 汎用の肖像 |
| PRC | 孔護 | `GFX_portrait_PRC_kwong_hu` | 汎用の肖像 |
| PRC | 羅昭 | `GFX_portrait_PRC_luo_zhao` | 汎用の肖像 |
| PRC | 梁馬 | `GFX_portrait_PRC_liang_ma` | 汎用の肖像 |
| PRU | Sebastián Lynch | `GFX_portrait_Sebastian_Lynch` | 汎用の肖像 |
| PRU | Hilarión Lynch | `GFX_portrait_Hilarion_Lynch` | 汎用の肖像 |
| PRU | Santiago Ruíz-Tagle | `GFX_portrait_Santiago_Ruiz-Tagle` | 汎用の肖像 |
| PRU | Manuel Prado Ugarteche | `GFX_portrait_Manuel_Prado_Ugarteche` | 汎用の肖像 |
| RAJ | サラト・ボース | `GFX_portrait_RAJ_sarat_bose` | 画像の名前が定義されていない |
| SAF | ピクスリー・カ・イサカ・セメ | `GFX_portrait_SAF_pixley_ka_isaka_seme` | 汎用の肖像 |
| SHX | ジャン・シェン | `GFX_portrait_asia_generic_land_8` | 汎用の肖像 |
| SHX | 羅昭 | `GFX_portrait_SHX_luo_zhao` | 汎用の肖像 |
| SHX | 廖丁 | `GFX_portrait_SHX_liao_ting` | 汎用の肖像 |
| SIA | Nangklao Chichalerm | `GFX_portrait_Nangklao_Chichalerm` | 汎用の肖像 |
| SIA | Chao Phonphayuhasena | `GFX_portrait_Chao_Phonphayuhasena` | 汎用の肖像 |
| SIA | Nangklao Suriyawongse | `GFX_portrait_Nangklao_Suriyawongse` | 汎用の肖像 |
| SIA | Plaek Phibunsongkhram | `GFX_portrait_Plaek_Phibunsongkhram` | 汎用の肖像 |
| SIK | 蒋有芬 | `GFX_portrait_SIK_chiang_yufen` | 汎用の肖像 |
| SIK | 孔進 | `GFX_portrait_SIK_kwong_jin` | 汎用の肖像 |
| SIK | 羅巍 | `GFX_portrait_SIK_luo_wei` | 汎用の肖像 |
| SIK | 梁江 | `GFX_portrait_SIK_liang_jiang` | 汎用の肖像 |
| SOV | アレクサンドル・ケレンスキー | `GFX_portrait_SOV_aleksandr_kerensky` | 汎用の肖像 |
| SPR | アレハンドロ・レルー | `GFX_portrait_SPR_alejandro_lerroux` | 汎用の肖像 |
| SPR | ホセ・ロビラ | `GFX_portrait_SPR_jose_rovira` | 汎用の肖像 |
| SWE | スヴェン・オロフ・リンドホルム | `GFX_portrait_SWE_sven_olov_lindholm` | 汎用の肖像 |
| SWE | スヴェン・リンデロート | `GFX_portrait_SWE_sven_linderot` | 画像ファイルがない |
| SWE | アクセル・ペーション・ブラムストルプ | `GFX_portrait_SWE_axel_pehrssonbramstorp` | 汎用の肖像 |
| SWE | フォルケ・ヘーグベリ | `GFX_portrait_SWE_folke_hogberg` | 画像ファイルがない |
| SWE | エリク・アフ・エドホルム | `GFX_portrait_SWE_erik_af_edholm` | 画像ファイルがない |
| SWE | クラエス・リンドストレーム | `GFX_portrait_SWE_claes_lindstrom` | 汎用の肖像 |
| SWI | エルネスト・ブアン | `GFX_portrait_SWI_ernest_beuin` | 汎用の肖像 |
| SWI | ハンス・オーラー | `GFX_Portrait_Europe_Generic_navy_2` | 汎用の肖像 |
| SWI | クリスティアン・ギャッサー | `GFX_portrait_europe_generic_5` | 汎用の肖像 |
| Sis | シソワット・モニヴォン王 | `GFX_portrait_Sisowath_Youtevong` | 汎用の肖像 |
| TAT | Aleksandr Mikhaylovich Alemasov | `GFX_portrait_Aleksandr_Mikhaylovich_Alemasov` | 汎用の肖像 |
| TIB | Namgang Rinpoche | `GFX_portrait_Namgang_Rinpoche` | 汎用の肖像 |
| TIB | Penor Tashi | `GFX_portrait_Penor_Tashi` | 汎用の肖像 |
| TIB | Tsepon Shatra | `GFX_portrait_Tsepon_Shatra` | 汎用の肖像 |
| TUR | サリーフ・オムルタク | `GFX_portrait_TUR_mehmet_salih_omurtak` | 汎用の肖像 |
| TUR | ジェミル・ジャヒト・トイデミル | `GFX_portrait_TUR_cemil_cahit_toydemir` | 汎用の肖像 |
| TUR | ラウフ・オルバイ | `GFX_portrait_TUR_rauf_orbay` | 汎用の肖像 |
| TUR | ナズミー・ソロク | `GFX_portrait_TUR_nazmi_solok` | 汎用の肖像 |
| UDM | Boris Berman | `GFX_portrait_Boris_Berman` | 汎用の肖像 |
| URG | Venancio Flores | `GFX_portrait_Venancio_Flores` | 汎用の肖像 |
| URG | Bernardo González | `GFX_portrait_Bernardo_Gonzalez` | 汎用の肖像 |
| URG | Juan Manuel Aguirre | `GFX_portrait_Juan_Manuel_Aguirre` | 汎用の肖像 |
| URG | Alfredo Baldomir Ferrari | `GFX_portrait_Alfredo_Baldomir_Ferrari` | 汎用の肖像 |
| USA | カーノット・ホイーラー | `GFX_portrait_USA_carnot_wheeler` | 汎用の肖像 |
| VEN | Juan Bautista Fuenmayor | `GFX_portrait_Juan_Bautista_Fuenmayor` | 汎用の肖像 |
| VEN | Luis Figueroa | `GFX_portrait_Luis_Figueroa` | 汎用の肖像 |
| VEN | Patricio Franco | `GFX_portrait_Patricio_Franco` | 汎用の肖像 |
| VGE | Heinrich Lüft | `GFX_portrait_Heinrich_Luft` | 汎用の肖像 |
| VGE | Alexander Heckman | `GFX_portrait_Alexander_Heckman` | 汎用の肖像 |
| WES | El Ouali Mustapha Sayed | `gfx/leaders/WES/Portrait_Arabia_Generic_1.dds` | 汎用の肖像 |
| WES | 不在の大統領 | `gfx/leaders/operative_unknown.dds` | 汎用の肖像 |
| XSM | 馬鴻賓 | `GFX_portrait_XSM_ma_hongbin` | 汎用の肖像 |
| XSM | 毛隼 | `GFX_portrait_XSM_mao_sun` | 汎用の肖像 |
| XSM | 夏遜 | `GFX_portrait_XSM_hsia_sun` | 汎用の肖像 |
| XSM | 夏進 | `GFX_portrait_XSM_hsia_jin` | 汎用の肖像 |
| YAK | Pavel Pevznyak | `GFX_portrait_Pavel_Pevznyak` | 汎用の肖像 |
| YAK | Anatoly Pepelyayev | `GFX_portrait_Anatoly_Pepelyayev` | 汎用の肖像 |
| YEM | Chandler ibn Khalid | `GFX_portrait_Chandler_ibn_Khalid` | 汎用の肖像 |
| YEM | Mustafa ibn Umar | `GFX_portrait_Mustafa_ibn_Umar` | 汎用の肖像 |
| YEM | Fuad ibn Yusuf | `GFX_portrait_Fuad_ibn_Yusuf` | 汎用の肖像 |
| YUN | 毛冬 | `GFX_portrait_YUN_mao_dong` | 汎用の肖像 |
| YUN | 夏武 | `GFX_portrait_YUN_cheng_peng` | 汎用の肖像 |
| YUN | 夏武 | `GFX_portrait_YUN_hsia_wu` | 汎用の肖像 |
