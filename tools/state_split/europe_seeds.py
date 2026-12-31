"""Historic regions of the rest of Europe: one town per new state, placed by real latitude and longitude.

'@id' names the old state that is divided; make_europe_table.py gives each of its provinces to the nearest town, so the
borders between old states, owners and strategic regions stay.  Tag '-' = heartland that stays with the country that
owns it (or a region without a principality of its own).
"""
SEEDS = """
@29 アルトワ|Artois|ART|50.35|2.6; カレー|Calais|ART|50.8|1.9; フランス領フランドル|French Flanders|BEL|50.7|3.1; カンブレー|Cambrai|CBR|50.2|3.4
@785 アミアン|Amiens|PIC|49.9|2.2; ラン|Laon|LDN|49.6|3.7
@15 ルーアン|Rouen|NMD|49.5|1.0; カーン|Caen|NMD|49.1|-0.3; コタンタン|Cotentin|NMD|49.3|-1.4; アランソン|Alençon|NMD|48.6|0.2
@18 ランス|Reims|RMS|49.3|4.0; トロワ|Troyes|CPG|48.4|3.5; シャロン|Châlons|CPG|48.9|4.6; スダン|Sedan|SED|49.6|4.9; ラングル|Langres|LGR|48.2|4.6
@16 パリ|Paris|-|48.85|2.35; ヴェクサン|Vexin|-|49.2|1.5; シャルトル|Chartres|-|48.4|1.2
@14 レンヌ|Rennes|BRI|48.1|-1.7; レオン地方|Léon|BRI|48.6|-4.6; コルヌアイユ|Cornouaille|BRI|48.0|-4.2; ヴァンヌ|Vannes|BRI|47.9|-2.9; サン＝ブリユー|Saint-Brieuc|BRI|48.6|-2.9
@30 ナント|Nantes|BRI|47.3|-1.7; アンジュー|Anjou|ANJ|47.4|-0.5; メーヌ|Maine|ANJ|48.2|-0.2
@24 オルレアン|Orléans|ORL|47.9|2.1; トゥーレーヌ|Touraine|ANJ|47.4|0.7; ブロワ|Blois|ORL|47.7|1.3
@27 ディジョン|Dijon|BGO|47.3|4.8; オセール|Auxerre|BGO|47.7|3.6; ヌヴェール|Nevers|NVR|46.9|3.2; サンス|Sens|CPG|48.2|3.3
@33 ベリー|Berry|BRY|47.0|1.7; マルシュ|Marche|BBN|46.2|1.6
@23 ポワティエ|Poitiers|POU|46.5|0.1; ヴァンデ|Vendée|POU|46.8|-1.4; ラ・ロシェル|La Rochelle|LRO|46.1|-1.1; サントンジュ|Saintonge|AQU|45.6|-0.5
@20 マコン|Mâcon|BGO|46.6|4.5; リヨン|Lyon|LYN|45.75|4.8; ブレス|Bresse|SVY|46.3|5.4; フォレ|Forez|LYN|45.6|4.0; ヴィヴァレ|Vivarais|VVR|44.7|4.5
@26 オーヴェルニュ|Auvergne|AUV|45.7|3.1; ブルボネ|Bourbonnais|BBN|46.5|3.1; オーリヤック|Aurillac|AUV|45.0|2.4; ル・ピュイ|Le Puy|LPY|45.0|3.5
@32 グルノーブル|Grenoble|DAU|45.1|5.6; ヴィエンヌ|Vienne|VIE|45.6|5.1; ヴァランス|Valence|DAU|44.7|5.0
@25 リモージュ|Limoges|LMG|45.8|1.3; ペリゴール|Périgord|LMG|45.1|0.7; アングーモワ|Angoumois|POU|45.8|0.1; カオール|Cahors|CAH|44.6|1.5; アジャン|Agen|AQU|44.3|0.4
@735 サヴォワ|Savoy|SVY|45.6|6.1; ジュネヴォワ|Genevois|SVY|46.1|6.2; タランテーズ|Tarentaise|SVY|45.5|6.8; アンブラン|Embrun|DAU|44.7|6.4; ニース|Nice|SVY|43.9|7.2; ディーニュ|Digne|PRV|44.1|6.1
@19 ボルドー|Bordeaux|AQU|44.9|-0.7; ランド|Landes|AQU|44.4|-0.9
@22 モンペリエ|Montpellier|OCC|43.6|3.6; ニーム|Nîmes|OCC|43.9|4.3; ジェヴォーダン|Gévaudan|GVD|44.5|3.4; ルエルグ|Rouergue|OCC|44.2|2.5
@21 マルセイユ|Marseille|MRS|43.4|5.3; エクス|Aix|PRV|43.7|5.7; アヴィニョン|Avignon|AVI|44.1|4.9; トゥーロン|Toulon|PRV|43.4|6.3
@806 バイヨンヌ|Bayonne|GSC|43.3|-1.3; ダクス|Dax|GSC|43.8|-1.0
@31 トゥールーズ|Toulouse|OCC|43.6|1.4; アルビ|Albi|ABI|43.95|2.2; ベアルン|Béarn|BEA|43.3|-0.3; ビゴール|Bigorre|GSC|43.0|0.3; アルマニャック|Armagnac|GSC|43.8|0.4; フォワ|Foix|BEA|42.9|1.5; カルカソンヌ|Carcassonne|OCC|43.2|2.3; ルシヨン|Roussillon|CAT|42.6|2.6
@1 バスティア|Bastia|COR|42.5|9.3; アジャクシオ|Ajaccio|COR|41.9|8.9
@790 オビエド|Oviedo|ASU|43.3|-6.0; サンタンデール|Santander|CAS|43.3|-4.0
@792 ビスカヤ|Biscay|BSC|43.1|-2.8; ギプスコア|Gipuzkoa|BSC|43.1|-2.2
@171 ア・コルーニャ|A Coruña|GLC|43.3|-8.3; サンティアゴ|Santiago|STG|42.8|-8.7; ルーゴ|Lugo|GLC|43.0|-7.4; オウレンセ|Ourense|GLC|42.3|-7.8
@172 パンプローナ|Pamplona|NAV|42.9|-1.6; トゥデラ|Tudela|NAV|42.4|-1.6
@174 レオン|León|LEO|42.6|-5.6; ビエルソ|El Bierzo|LEO|42.6|-6.6; サモラ|Zamora|LEO|41.7|-5.9
@176 ブルゴス|Burgos|CAS|42.4|-3.6; ラ・リオハ|La Rioja|CAS|42.5|-2.4; ソリア|Soria|CAS|41.7|-2.6
@791 バリャドリッド|Valladolid|CAS|41.6|-4.8; パレンシア|Palencia|CAS|42.6|-4.5; セゴビア|Segovia|CAS|41.2|-4.0
@165 バルセロナ|Barcelona|CAT|41.5|2.1; ジローナ|Girona|CAT|42.2|2.8; リェイダ|Lleida|CAT|41.7|0.8; タラゴナ|Tarragona|TGN|41.1|1.1; ウルジェイ|Urgell|URL|42.4|1.3
@166 サラゴサ|Zaragoza|ARO|41.7|-1.0; ハカ|Jaca|ARO|42.6|-0.8; カラタユー|Calatayud|ARO|41.0|-1.3
@794 ウエスカ|Huesca|ARO|42.2|-0.1; カスペ|Caspe|ARO|41.3|0.0; テルエル|Teruel|ARO|40.5|-0.4
@788 サラマンカ|Salamanca|LEO|41.0|-5.7; シウダ・ロドリゴ|Ciudad Rodrigo|LEO|40.7|-6.5
@793 グアダラハラ|Guadalajara|TOL|40.6|-3.1; シグエンサ|Sigüenza|SGZ|41.0|-2.4; クエンカ|Cuenca|CUE|40.0|-2.1
@41 マドリード|Madrid|CAS|40.4|-3.7; アビラ|Ávila|CAS|40.8|-4.9; タラベラ|Talavera|TOL|40.0|-4.9
@177 マヨルカ|Mallorca|MJC|39.6|2.9; メノルカ|Menorca|MJC|40.0|4.0; イビサ|Ibiza|MJC|39.0|1.4
@167 バレンシア|Valencia|VLC|39.4|-0.6; カステリョン|Castellón|VLC|40.3|0.0; アリカンテ|Alicante|VLC|38.5|-0.5
@170 バダホス|Badajoz|BDJ|38.9|-6.9; メリダ|Mérida|OSA|38.7|-6.0; カセレス|Cáceres|BDJ|39.5|-6.2; プラセンシア|Plasencia|LEO|40.2|-6.0; アルカンタラ|Alcántara|ALK|39.8|-7.0
@175 カラトラバ|Calatrava|CLV|38.9|-3.8; トレド|Toledo|TOL|39.6|-4.0
@168 ムルシア|Murcia|MUR|38.1|-1.4; アルバセテ|Albacete|MUR|39.1|-2.0
@789 コルドバ|Córdoba|CDB|38.0|-4.9; ハエン|Jaén|JEN|38.0|-3.4
@169 セビリア|Seville|ADU|37.5|-5.7; ウエルバ|Huelva|ADU|37.6|-6.8; カディス|Cádiz|ADU|36.7|-6.0
@173 グラナダ|Granada|GDA|37.2|-3.5; マラガ|Málaga|GDA|36.9|-4.7; アルメリア|Almería|GDA|37.1|-2.4
@180 ポルト|Porto|PRT|41.4|-8.2; ブラガ|Braga|BRG|41.8|-8.4; ブラガンサ|Bragança|BGZ|41.7|-7.0
@181 コインブラ|Coimbra|PRT|40.3|-8.0; グアルダ|Guarda|PRT|40.5|-7.3
@112 リスボン|Lisbon|-|39.1|-9.2; レイリア|Leiria|PRT|40.2|-8.7
@795 サンタレン|Santarém|-|39.3|-8.5; エヴォラ|Évora|PRT|38.8|-7.8
@179 ベージャ|Beja|PRT|38.0|-7.9; セトゥーバル|Setúbal|-|38.5|-8.6; アルガルヴェ|Algarve|AGV|37.2|-8.2
@159 ミラノ|Milan|MLA|45.4|9.0; ベルガモ|Bergamo|VNZ|45.9|10.0; ブレシア|Brescia|VNZ|45.4|9.9; マントヴァ|Mantua|MTV|45.0|10.7; ヴァルテッリーナ|Valtellina|GRB|46.3|9.9
@160 ヴェネツィア|Venice|VNZ|45.5|12.2; ヴェローナ|Verona|VNZ|45.4|11.0; ベッルーノ|Belluno|VNZ|46.3|12.2
@1089 ウーディネ|Udine|AQL|46.2|13.1; ゴリツィア|Gorizia|GOR|46.3|13.9; トリエステ|Trieste|TRS|45.85|13.45
@158 トリノ|Turin|PIE|45.1|7.7; サルッツォ|Saluzzo|SLZ|44.5|7.4; モンフェッラート|Montferrat|MFR|44.9|8.4; ノヴァーラ|Novara|PIE|45.6|8.4; アオスタ|Aosta|SVY|45.7|7.3; ジェノヴァ|Genoa|GNV|44.5|8.8; サヴォーナ|Savona|GNV|44.0|8.1
@161 パルマ|Parma|PMA|44.8|9.8; モデナ|Modena|MDN|44.6|10.8; ボローニャ|Bologna|BLG|44.4|11.3; フェラーラ|Ferrara|FRR|44.9|11.8; ラヴェンナ|Ravenna|RVN|44.2|12.1
@162 フィレンツェ|Florence|TOS|43.8|11.3; ピサ|Pisa|PSA|43.5|10.5; ルッカ|Lucca|LCC|44.0|10.4; シエナ|Siena|SNA|43.2|11.4; アレッツォ|Arezzo|TOS|43.5|11.9; グロッセート|Grosseto|SNA|42.8|11.1; マッサ|Massa|MSC|44.3|9.9
@157 ウルビーノ|Urbino|URB|43.6|12.5; アンコーナ|Ancona|ANC|43.4|13.4; ペルージャ|Perugia|VAT|42.9|12.4; アブルッツォ|Abruzzo|RSK|42.1|14.1
@2 ローマ|Rome|-|41.9|12.5; ヴィテルボ|Viterbo|VAT|42.5|12.0; フロジノーネ|Frosinone|VAT|41.6|13.5
@117 ナポリ|Naples|RSK|41.0|14.3; サレルノ|Salerno|SLN|40.5|15.2; ベネヴェント|Benevento|BNV|41.2|14.9; フォッジャ|Foggia|RSK|41.6|15.6; バジリカータ|Basilicata|RSK|40.6|16.0
@156 カラブリア|Calabria|RSK|39.2|16.4; レッジョ・カラブリア|Reggio Calabria|RSK|38.4|16.1; バーリ|Bari|TAA|41.0|16.9; ターラント|Taranto|TAA|40.4|17.8
@115 パレルモ|Palermo|SCL|38.0|13.4; メッシーナ|Messina|SCL|38.0|14.9; シラクーザ|Syracuse|SCL|37.2|14.9; アグリジェント|Agrigento|SCL|37.4|13.5
@114 カリアリ|Cagliari|SRD|39.3|9.1; アルボレア|Arborea|SRD|40.1|8.8; サッサリ|Sassari|SRD|40.8|8.8
@3 ベルン|Bern|-|46.9|7.5; バーゼル|Basel|BSL|47.4|7.7; ジュネーヴ|Geneva|GVA|46.6|6.2; ヴォー|Vaud|-|46.6|6.8; ヌーシャテル|Neuchâtel|NEU|47.0|6.9; ヴァレー|Valais|VLS|46.2|7.6
@151 チューリヒ|Zürich|ZUR|47.4|8.6; ザンクト・ガレン|St. Gallen|SGA|47.4|9.4; ルツェルン|Lucerne|LZN|47.0|8.2; ウーリ|Uri|URI|46.8|8.7; グラウビュンデン|Graubünden|GRB|46.7|9.7; ティチーノ|Ticino|URI|46.2|8.9
@664 ニトラ|Nitra|SLO|48.2|18.2; コシツェ|Košice|SLO|48.6|21.7; ゲメル|Gemer|SLO|48.4|20.0
@43 ブダペスト|Budapest|HUN|47.4|19.3; エゲル|Eger|EGR|47.9|20.2; ミシュコルツ|Miskolc|HUN|48.2|21.0
@155 ジェール|Győr|HUN|47.6|17.4; エステルゴム|Esztergom|EGM|47.6|18.6; ヴェスプレーム|Veszprém|HUN|47.0|17.8; ペーチ|Pécs|PCS|46.1|18.3; ショプロン|Sopron|HUN|47.4|16.7; ショモジ|Somogy|HUN|46.4|17.3
@154 デブレツェン|Debrecen|HUN|47.6|21.6; ソルノク|Szolnok|HUN|47.1|20.2; セゲド|Szeged|HUN|46.4|20.0; ベーケーシュ|Békés|HUN|46.7|21.1; ニーレジハーザ|Nyíregyháza|HUN|48.1|22.0
@45 バチュカ|Bačka|VOJ|45.5|19.3; サバトカ|Subotica|VOJ|45.9|19.5
@764 西バナト|West Banat|BNT|45.4|20.6
@82 テメシュヴァール|Temesvár|BNT|45.8|21.2; カランセベシュ|Caransebeș|BNT|45.2|22.0
@83 アラド|Arad|TRA|46.5|22.0
@76 ナジヴァーラド|Nagyvárad|NVD|47.1|22.0; クルージュ|Cluj|TRA|46.8|23.5; マラムレシュ|Maramureș|MRM|47.7|24.1; サトゥ・マーレ|Satu Mare|TRA|47.7|22.9; ビストリツァ|Bistrița|TRA|47.1|24.6; セーケイ地方|Székely Land|SZK|46.4|25.7
@84 アルバ・ユリア|Alba Iulia|TRA|46.2|23.6; シビウ|Sibiu|SXN|45.8|24.3; ブラショフ|Brașov|SXN|45.8|25.5; フネドアラ|Hunedoara|TRA|45.8|22.9
@79 ヤシ|Iași|RDM|47.2|27.4; スチャヴァ|Suceava|RDM|47.6|26.1; バカウ|Bacău|RDM|46.5|26.7; ガラツィ|Galați|RDM|45.7|27.5
@78 キシナウ|Chișinău|RDM|47.0|28.7; ベルツィ|Bălți|RDM|47.9|27.7; ティギナ|Tighina|RDM|46.4|29.0
@766 ブジャク|Budjak|BJK|45.7|28.9; アッケルマン|Akkerman|BJK|46.1|29.7
@805 トランスニストリア|Transnistria|DPK|47.2|29.4
@77 シリストラ|Silistra|DBJ|44.0|27.1; バルチク|Balchik|DBJ|43.7|28.0
@46 ブカレスト|Bucharest|WLC|44.4|26.0; プロイェシュティ|Ploiești|WLC|45.1|26.0; ブライラ|Brăila|WLC|45.1|27.4; ピテシュティ|Pitești|WLC|44.9|24.9; コンスタンツァ|Constanța|DBJ|44.3|28.5; トゥルチャ|Tulcea|DBJ|45.0|28.8
@81 クラヨーヴァ|Craiova|OLT|44.3|23.7; トゥルグ・ジウ|Târgu Jiu|OLT|45.1|23.4
@103 フィウメ|Fiume|FIU|45.3|14.6; リカ|Lika|CRO|44.7|15.4; スプリト|Split|DLM|43.5|16.6; クニン|Knin|DLM|44.0|16.0
@109 ザグレブ|Zagreb|CRO|45.8|16.1; オシエク|Osijek|SLA|45.5|18.6; ポジェガ|Požega|SLA|45.5|17.4; スレム|Syrmia|VOJ|45.1|19.6
@163 ザダル|Zadar|ZRA|43.9|15.6
@736 イストリア|Istria|VNZ|45.4|14.0
@104 サライェヴォ|Sarajevo|BOS|43.8|18.4; バニャ・ルカ|Banja Luka|BOS|44.9|17.2; トゥズラ|Tuzla|BOS|44.6|18.6; ビハチ|Bihać|BOS|44.7|16.1; トラヴニク|Travnik|BOS|44.1|17.5
@804 モスタル|Mostar|HRZ|43.4|17.9
@1088 ラグーサ|Ragusa|ROR|42.9|17.6
@105 ツェティニェ|Cetinje|MNT|42.5|19.0; サンジャク|Sandžak|MNT|43.2|19.6
@107 ベオグラード|Belgrade|-|44.6|20.5; シュマディヤ|Šumadija|SER|44.0|20.9; マチュヴァ|Mačva|SER|44.4|19.5
@108 ニシュ|Niš|SER|43.2|21.8; ポジャレヴァツ|Požarevac|SER|44.4|21.4; ラシュカ|Raška|SER|43.4|20.3; ティモク|Timok|SER|43.9|22.2
@802 プリシュティナ|Priština|KOS|42.7|21.2; ペヤ|Peć|PEC|42.6|20.6
@803 ヴラニェ|Vranje|SER|42.8|22.1
@801 タルノヴォ|Tarnovo|TRV|43.1|25.6; プレヴェン|Pleven|TRV|43.4|24.6
@48 ソフィア|Sofia|BUL|42.7|23.3; ヴィディン|Vidin|VID|43.9|22.8; ヴラツァ|Vratsa|VID|43.2|23.6
@211 ヴァルナ|Varna|DBJ|43.2|27.6; ブルガス|Burgas|ERU|42.4|27.3; シュメン|Shumen|TRV|43.3|26.6
@212 プロヴディフ|Plovdiv|ERU|42.2|24.7; スタラ・ザゴラ|Stara Zagora|ERU|42.4|25.7; ピリン|Pirin|BUL|41.8|23.4; ロドピ|Rhodope|ERU|41.7|25.0
@184 カヴァラ|Kavala|THS|41.1|24.4; コモティニ|Komotini|ERU|41.2|25.7
@812 レヴァル|Reval|RVL|59.4|24.8; ハリュ|Harju|EST|59.0|24.3
@813 ヴィルマー|Virumaa|EST|59.3|26.9; イェルヴァ|Järva|EST|58.8|26.0
@13 ペルナウ|Pernau|LVN|58.4|24.6; ヴィーク|Wiek|OSL|58.9|23.8; フェリン|Fellin|LVN|58.4|25.4
@811 エーゼル|Ösel|OSL|58.5|22.5
@191 ドルパート|Dorpat|DPT|58.4|26.6; ヴェロ|Werro|DPT|57.8|27.0
@12 ヴェンデン|Wenden|LVN|57.3|25.6; ヴォルマル|Wolmar|LVN|57.8|25.2
@808 リガ|Riga|RGA|57.0|24.5
@190 クールラント|Courland|COU|57.3|22.1; リーバウ|Libau|COU|56.6|21.4
@810 レジッテン|Rositten|LVN|56.6|27.4; デューナブルク|Dünaburg|LVN|56.0|26.6; マリエンブルク|Marienburg|LVN|57.3|26.9
@809 ゼムガレン|Semgallen|COU|56.5|23.6; ヤーコプシュタット|Jakobstadt|COU|56.6|25.6
@189 サモギティア|Samogitia|SMG|55.8|22.1; タウラゲ|Tauragė|SMG|55.4|22.3
@815 パネヴェジース|Panevėžys|LIT|55.7|24.5; ウテナ|Utena|LIT|55.5|25.6; シャウレイ|Šiauliai|SMG|55.9|23.3
@188 メーメル|Memel|MML|55.4|21.6
@11 カウナス|Kaunas|LIT|55.0|24.0
@784 ヴィリニュス|Vilnius|LIT|54.7|25.3
@814 スドヴィア|Sudovia|LIT|54.6|23.4
@207 ヴィテプスク|Vitebsk|PLK|55.3|30.2; ポロツク|Polotsk|PLK|55.5|28.7; オルシャ|Orsha|PLK|54.5|30.2
@96 ヴィレイカ|Vileyka|BLR|54.6|27.0; ブラスラフ|Braslaw|PLK|55.6|27.1; アシミャニ|Ashmyany|LIT|54.6|26.0
@206 ミンスク|Minsk|BLR|53.8|27.5; バリサウ|Barysaw|BLR|54.4|28.5; モギリョフ|Mogilev|MSL|53.8|29.9
@95 ノヴォグルドク|Novogrudok|NVG|53.6|26.0; グロドノ|Grodno|LIT|53.7|24.2; スロニム|Slonim|NVG|52.9|25.2
@241 ムスチスラヴリ|Mstislavl|MSL|54.1|31.6; ゴメリ|Gomel|CHV|52.4|31.0; ロガチョフ|Rogachev|MSL|53.2|30.8; スタロドゥーブ|Starodub|CHV|52.6|32.1
@204 スルツク|Slutsk|SLK|53.0|27.5; ババルイスク|Babruysk|BLR|53.1|29.3
@94 ブレスト＝リトフスク|Brest-Litovsk|PNS|52.1|23.9; ピンスク|Pinsk|PNS|51.9|26.0; ハンツァヴィチ|Hantsavichy|PNS|52.9|26.3
@194 トゥーロフ|Turov|TRO|52.0|28.0; モズイリ|Mazyr|TRO|52.0|29.6
@193 チェルニーヒウ|Chernihiv|CHV|51.6|31.4; ニージン|Nizhyn|CHV|51.1|32.0; プリルーキ|Pryluky|HMN|50.4|32.3
@225 ノーウホロド＝シーヴェルシキー|Novhorod-Siverskyi|CHV|51.8|33.4; スームィ|Sumy|SBD|50.8|34.7; コノトプ|Konotop|HMN|51.1|33.2
@93 ルーツィク|Lutsk|VLH|50.7|25.2; コーヴェリ|Kovel|VLH|51.2|24.7; リウネ|Rivne|VLH|50.7|26.3
@201 ジトーミル|Zhytomyr|UKR|50.2|28.6; オーヴルチ|Ovruch|UKR|51.0|28.7; ズヴャーヘリ|Zviahel|VLH|50.5|27.6
@202 キーウ|Kyiv|-|50.5|30.5; ビーラ・ツェールクヴァ|Bila Tserkva|UKR|49.6|30.2; ペレヤスラウ|Pereiaslav|HMN|50.0|31.4
@91 リヴィウ|Lviv|GLZ|49.8|24.0; テルノーピリ|Ternopil|GLZ|49.5|25.6
@89 ハーリチ|Halych|GLZ|49.1|24.5; プシェミシル|Przemyśl|PMY|49.4|22.9; コロミヤ|Kolomyia|GLZ|48.5|24.9
@259 ポルタヴァ|Poltava|HMN|49.6|34.5; ルブヌィ|Lubny|HMN|49.7|33.1
@199 カームヤネツィ|Kamianets|PDL|49.0|26.7; プロスクーリウ|Proskuriv|PDL|49.8|27.0
@221 ハルキウ|Kharkiv|SBD|49.9|36.2; イジューム|Izium|SBD|49.2|37.2; ロゾヴァ|Lozova|SBD|48.9|35.9
@228 ルハーンシク|Luhansk|SVS|48.5|39.1; スタロビリスク|Starobilsk|SBD|49.3|38.8
@203 チェルカースィ|Cherkasy|HMN|49.3|31.8; ウーマニ|Uman|UKR|48.7|30.5; チヒリン|Chyhyryn|HMN|48.8|32.8
@198 ヴィーンヌィツャ|Vinnytsia|PDL|49.2|28.6; ブラツラウ|Bratslav|PDL|48.6|28.9
@73 ウージュホロド|Uzhhorod|KRP|48.6|22.9; フスト|Khust|KRP|48.2|23.7
@80 ブコヴィナ|Bukovina|BKV|48.2|25.6
@226 ザポリージャ|Zaporizhzhia|ZPR|47.9|35.3; カテリノスラウ|Katerynoslav|ZPR|48.6|34.9; ニーコポリ|Nikopol|ZPR|47.8|33.8
@227 ドネツィク|Donetsk|ZPR|48.0|37.8; マリウポリ|Mariupol|ZPR|47.4|37.4; バフムート|Bakhmut|SVS|48.7|37.9
@197 ミコライウ|Mykolaiv|YDS|47.1|32.0; ノヴォセルビア|New Serbia|NSR|48.1|32.3
@834 バルタ|Balta|YDS|47.6|29.9
@192 オデーサ|Odesa|ODS|46.7|30.8; ヴォズネセンシク|Voznesensk|YDS|47.7|31.2
@200 メリトポリ|Melitopol|NGY|46.8|35.2; ベルジャンシク|Berdiansk|NGY|47.0|36.4
@196 ヘルソン|Kherson|YDS|46.7|32.8; ペレコープ|Perekop|CRI|46.5|34.1
@763 ケーニヒスベルク|Königsberg|DPR|54.7|20.4; ティルジット|Tilsit|DPR|54.9|21.8; グンビンネン|Gumbinnen|DPR|54.3|21.9
@5 エルムラント|Ermland|ERM|54.0|20.4; マズーレン|Masuria|DPR|53.7|21.7; ポメザーニエン|Pomesania|DPR|53.7|19.4
@85 ダンツィヒ|Danzig|DNZ|54.2|19.0
@807 カシュビア|Kashubia|KSH|54.3|18.0; クルム|Kulm|CLM|53.4|18.9; トゥホラ|Tuchola|KSH|53.6|17.6; ブロンベルク|Bromberg|GPL|53.1|17.9
@97 ビャウィストク|Białystok|PDS|53.0|22.9; スヴァウキ|Suwałki|PDS|53.9|22.8
@98 プウォツク|Płock|MAZ|52.5|19.8; チェハヌフ|Ciechanów|MAZ|52.8|20.6; オストロウェンカ|Ostrołęka|MAZ|52.9|21.5; トルン|Thorn|THN|52.9|18.8
@86 ポズナン|Poznań|GPL|52.4|16.7; グニェズノ|Gniezno|GNZ|52.6|17.6; レシュノ|Leszno|GPL|51.7|16.7
@10 ワルシャワ|Warsaw|MAZ|52.2|21.0; ウォヴィチ|Łowicz|GNZ|52.0|20.0; ラドム|Radom|SDM|51.5|21.0; シェドルツェ|Siedlce|MAZ|52.1|21.9
@87 ウッチ|Łódź|SRZ|51.6|19.1; カリシュ|Kalisz|GPL|51.6|18.3; クヤヴィ|Kuyavia|KUY|52.4|18.7
@92 ルブリン|Lublin|LBN|51.2|22.5; ヘウム|Chełm|LBN|51.0|23.5; ポドラシェ|Podlasie|PDS|52.0|23.0
@90 キェルツェ|Kielce|SDM|50.8|20.2; サンドミェシュ|Sandomierz|SDM|50.8|21.2
@762 シェヴィエシュ|Siewierz|SWZ|50.6|19.2; カトヴィツェ|Kattowitz|SIL|50.3|18.9
@88 クラクフ|Kraków|KRK|50.1|19.9; ザトル|Zator|ZTR|49.9|19.2; タルヌフ|Tarnów|LPL|50.0|21.0; ジェシュフ|Rzeszów|LPL|50.1|22.0; サノク|Sanok|GLZ|49.6|22.3
@72 テッシェン|Teschen|TSN|49.8|18.5
@71 プレショウ|Prešov|SLO|49.0|21.5; スピシュ|Spiš|SPS|49.0|20.5; リプトウ|Liptov|SLO|48.9|19.5
@70 プレスブルク|Pressburg|SLO|48.4|17.4; トレンチーン|Trenčín|SLO|49.0|18.2; ズヴォレン|Zvolen|SLO|48.6|19.0
@44 ティラナ|Tirana|ALB|41.4|19.8; シュコダル|Shkodër|ALB|42.2|19.8; コルチャ|Korçë|ALB|40.6|20.5; ヴロラ|Vlorë|ALB|40.5|19.7
@106 スコピエ|Skopje|MCD|41.9|21.4; オフリド|Ohrid|OHR|41.3|20.9; シュティプ|Štip|MCD|41.7|22.3
@731 テッサロニキ|Thessaloniki|THS|40.7|22.9; セレス|Serres|THS|41.1|23.6; ヴェリア|Veria|THS|40.6|22.0
@185 ヨアニナ|Ioannina|EPI|39.7|20.8; コルフ|Corfu|ION|39.5|19.9; カストリア|Kastoria|EPI|40.5|21.3; アイトリア|Aetolia|EPI|38.7|21.4
@47 アテネ|Athens|-|38.1|23.6; テッサリア|Thessaly|TSS|39.6|22.3; エウボイア|Euboea|EUB|38.7|24.0; フティオティダ|Phthiotis|TSS|38.8|22.3
@187 レスボス|Lesbos|NXS|40.0|25.9; ナクソス|Naxos|NXS|37.2|25.4
@186 ミストラ|Mystras|MRE|37.0|22.4; パトラス|Patras|ACH|38.0|21.7; コリントス|Corinth|MRE|37.8|22.8
@164 ロドス|Rhodes|RHO|36.2|27.6; コス|Kos|RHO|37.0|26.9
@182 カンディア|Candia|CND|35.3|25.4; ハニア|Chania|CND|35.4|24.1
@120 インヴァネス|Inverness|ILS|57.3|-4.7; ロス・サザーランド|Ross and Sutherland|SCO|58.1|-4.5; ヘブリディーズ|Hebrides|ILS|57.6|-6.8; アーガイル|Argyll|ILS|56.2|-5.3; オークニー|Orkney|ORK|59.0|-3.1; シェトランド|Shetland|ORK|60.3|-1.4
@136 アバディーン|Aberdeen|SCO|57.0|-2.6; マリ|Moray|SCO|57.5|-3.4
@121 エディンバラ|Edinburgh|SCO|55.9|-3.2; ファイフ|Fife|SCO|56.4|-3.1; ボーダーズ|Scottish Borders|SCO|55.5|-2.7
@133 グラスゴー|Glasgow|SCO|56.0|-4.3; ギャロウェイ|Galloway|GLW|55.0|-4.1; エアシャー|Ayrshire|SCO|55.5|-4.6
@131 ダラム|Durham|DUR|54.7|-1.8; ノーサンバーランド|Northumberland|NTB|55.3|-2.0; カンブリア|Cumbria|NTB|54.6|-3.0
@130 ヨーク|York|YRK|54.1|-1.2; ウェスト・ライディング|West Riding|YRK|53.7|-1.8; ハル|Hull|YRK|53.8|-0.5
@132 ランカシャー|Lancashire|LNC|53.8|-2.7; チェシャー|Cheshire|LNC|53.2|-2.7
@129 ノッティンガム|Nottingham|MRC|53.0|-1.2; リンカン|Lincoln|MRC|53.1|-0.2; ノーサンプトン|Northampton|MRC|52.3|-0.9
@128 バーミンガム|Birmingham|MRC|52.5|-1.9; シュロップシャー|Shropshire|MRC|52.6|-2.8; ウスター|Worcester|MRC|52.1|-2.3
@122 グウィネズ|Gwynedd|WLS|53.0|-4.1; ポウィス|Powys|WLS|52.4|-3.3; グラモーガン|Glamorgan|WLS|51.7|-3.5; ダヴェド|Dyfed|WLS|51.9|-4.5
@125 ノーフォーク|Norfolk|EAG|52.7|1.0; サフォーク|Suffolk|EAG|52.2|1.0; イーリー|Ely|ELY|52.3|0.1
@126 ロンドン|London|-|51.5|-0.3; エセックス|Essex|EAG|51.7|0.5
@338 グロスター|Gloucester|WSX|51.8|-2.2; ブリストル|Bristol|WSX|51.4|-2.7; ウィルトシャー|Wiltshire|WSX|51.2|-1.8
@127 ケント|Kent|KNT|51.2|0.8; サセックス|Sussex|KNT|50.9|-0.1; ハンプシャー|Hampshire|WSX|51.0|-1.2
@123 コーンウォール|Cornwall|CWL|50.5|-4.9; デヴォン|Devon|WSX|50.9|-3.8; サマセット|Somerset|WSX|51.2|-2.9
@119 アントリム|Antrim|NIR|54.8|-6.1; ティロン|Tyrone|NIR|54.7|-7.3; アーマー|Armagh|AMH|54.3|-6.6
@134 ゴールウェイ|Galway|CNN|53.4|-8.9; メイヨー|Mayo|CNN|54.0|-9.5; スライゴ|Sligo|CNN|54.4|-8.4
@113 ダブリン|Dublin|-|53.3|-6.6; ミーズ|Meath|LNS|53.8|-7.2; キルケニー|Kilkenny|LNS|52.7|-7.2
@135 コーク|Cork|MSR|51.9|-8.7; ケリー|Kerry|MSR|52.0|-9.8; リムリック|Limerick|MSR|52.7|-8.8; ウォーターフォード|Waterford|MSR|52.3|-7.8
@195 サンクトペテルブルク|Saint Petersburg|ING|59.9|30.5
@244 ヴォルホフ|Volkhov|NOV|59.5|32.3
@264 チフヴィン|Tikhvin|NOV|59.8|33.7; ポドポロジエ|Podporozhye|BLO|60.0|36.2; ボロヴィチ|Borovichi|NOV|58.7|33.8; チェレポヴェツ|Cherepovets|BLO|59.0|36.3
@208 ルーガ|Luga|NOV|58.9|30.1; グドフ|Gdov|PSK|58.9|28.3; ヤンブルク|Yamburg|ING|59.7|29.2
@263 ノヴゴロド|Novgorod|NOV|58.5|31.2; スターラヤ・ルッサ|Staraya Russa|NOV|57.8|31.3; ヴァルダイ|Valdai|NOV|58.1|32.8
@209 プスコフ|Pskov|PSK|58.1|28.4; オストロフ|Ostrov|PSK|57.4|28.5; ポルホフ|Porkhov|PSK|57.9|29.6
@210 ヴェリーキエ・ルーキ|Velikiye Luki|PSK|56.4|30.8; オポチカ|Opochka|PSK|56.6|29.0
@247 トヴェリ|Tver|TVR|56.9|35.8; カシン|Kashin|TVR|57.3|37.2; ヴィシニー・ヴォロチョーク|Vyshny Volochyok|TVR|57.9|35.4
@246 ルジェフ|Rzhev|TVR|56.4|33.9; トロペツ|Toropets|SML|56.5|32.0; ヴォロコラムスク|Volokolamsk|-|56.1|34.9; オスタシコフ|Ostashkov|TVR|57.3|33.0
@248 ヤロスラヴリ|Yaroslavl|YAR|57.7|39.8; ロストフ・ヴェリーキー|Rostov Veliky|YAR|57.1|39.0; ウグリチ|Uglich|YAR|57.9|38.2; ポシェホニエ|Poshekhonye|BLO|58.6|39.6; コストロマ|Kostroma|YAR|57.9|40.9
@253 ウラジーミル|Vladimir|VSD|55.9|40.0; スーズダリ|Suzdal|VSD|56.6|39.7; イヴァノヴォ|Ivanovo|VSD|57.1|41.2; ニジニ・ノヴゴロド|Nizhny Novgorod|NZN|56.4|42.7; ムーロム|Murom|NZN|55.6|42.0
@219 モスクワ|Moscow|-|55.7|37.6; ドミトロフ|Dmitrov|-|56.4|37.6; コロムナ|Kolomna|-|55.2|38.9; セルプホフ|Serpukhov|-|54.9|37.4; モジャイスク|Mozhaysk|-|55.6|35.9
@242 スモレンスク|Smolensk|SML|54.9|32.0; ヴャジマ|Vyazma|SML|55.3|34.1
@205 カルーガ|Kaluga|VKV|54.6|36.1; コゼリスク|Kozelsk|VKV|53.8|35.6; ユーフノフ|Yukhnov|SML|54.6|34.4
@254 リャザン|Ryazan|RYZ|54.6|39.5; カシモフ|Kasimov|QSM|54.7|41.3; スコピン|Skopin|RYZ|53.8|39.4; モルシャンスク|Morshansk|RYZ|53.8|41.3
@243 ロスラヴリ|Roslavl|SML|54.1|32.5
@223 トゥーラ|Tula|RYZ|54.2|37.3; エフレーモフ|Yefremov|RYZ|53.3|37.5
@224 ブリャンスク|Bryansk|BRK|53.3|34.4; トルブチェフスク|Trubchevsk|BRK|52.4|34.0; クリンツィ|Klintsy|BRK|52.8|32.3
@222 オリョール|Oryol|VKV|52.9|35.7; リヴヌィ|Livny|VKV|52.4|37.0
@257 タンボフ|Tambov|TMB|52.6|41.8; コズロフ|Kozlov|TMB|52.7|40.6
@258 リペツク|Lipetsk|RYZ|52.5|39.6; エレツ|Yelets|VKV|52.5|38.4
@220 クルスク|Kursk|KSK|51.6|36.2; ルィリスク|Rylsk|KSK|51.4|34.9; ティム|Tim|KSK|51.6|37.4
@260 ヴォロネジ|Voronezh|VRZ|51.4|39.2; ボリソグレブスク|Borisoglebsk|VRZ|51.1|41.5; パヴロフスク|Pavlovsk|VRZ|50.2|39.9
@240 ベルゴロド|Belgorod|SBD|50.4|36.4; オスコル|Oskol|KSK|50.7|38.1
@265 ミハイロフカ|Mikhaylovka|DON|49.8|43.1; ホピョル|Khopyor|DON|50.4|41.9; カムイシン|Kamyshin|DON|50.2|44.3
@245 カーメンスク|Kamensk|DON|48.4|40.5; ヴョーシェンスカヤ|Vyoshenskaya|DON|49.2|41.4; モロゾフスク|Morozovsk|DON|48.3|42.4
@217 ツァリーツィン|Tsaritsyn|TSR|48.7|45.0; カラチ|Kalach|DON|48.7|43.4
@218 ロストフ＝ナ＝ドヌ|Rostov-on-Don|DON|47.2|39.6; ノヴォシャフチンスク|Novoshakhtinsk|DON|47.9|39.7
@238 ヴォルゴドンスク|Volgodonsk|DON|47.3|42.0; サリスク|Salsk|DON|46.5|41.6
@237 エリスタ|Elista|KLM|46.3|44.0; ラガニ|Lagan|ATR|46.2|46.9; チョールヌイ・ヤル|Chyorny Yar|ATR|47.6|45.8
@236 アストラハン|Astrakhan|ATR|46.3|48.0
@137 シンフェロポリ|Simferopol|CRI|45.4|34.0; ケルチ|Kerch|CRI|45.3|35.8; テオドロ|Theodoro|THD|44.7|33.9
@234 エカテリノダール|Yekaterinodar|KUB|45.1|39.0; ノヴォロシースク|Novorossiysk|CRK|44.7|37.9; エイスク|Yeysk|KUB|46.3|38.7; アルマヴィル|Armavir|KUB|45.0|40.9
@235 スタヴロポリ|Stavropol|STV|45.1|41.9; ピャチゴルスク|Pyatigorsk|STV|44.2|43.1; ブジョンノフスク|Budyonnovsk|STV|44.9|44.2
@233 チェルケシア|Circassia|CRK|43.8|40.0; カラチャイ|Karachay|CRK|43.6|41.9
@232 キズリャル|Kizlyar|DGS|44.4|46.3; デルベント|Derbent|DGS|42.0|47.9; マハチカラ|Makhachkala|DGS|43.0|47.2; アヴァール|Avaria|AVR|42.4|46.4
@821 チェチェン・イングーシ|Chechnya-Ingushetia|CIN|43.0|45.7
@827 カバルダ・バルカル|Kabardino-Balkaria|KBD|43.0|43.4
@828 北オセチア|North Ossetia|NOA|43.2|44.2
@213 ムルマンスク|Murmansk|SPI|68.8|33.0; ポノイ|Ponoy|SPI|67.2|39.0; カンダラクシャ|Kandalaksha|SPI|67.1|32.5
@722 ペツァモ|Petsamo|SPI|68.9|30.0
@147 サッラ|Salla|SPI|66.7|29.8
@215 ケミ|Kem|KAR|64.9|34.2; レボリ|Reboly|KAR|63.8|31.4; ロウヒ|Loukhi|KAR|66.0|32.0; ベロモルスク|Belomorsk|KAR|63.5|34.6
@216 ペトロザヴォーツク|Petrozavodsk|KAR|61.9|34.0; オロネツ|Olonets|KAR|61.0|33.0; プドシ|Pudozh|KAR|61.9|35.5
@214 アルハンゲリスク|Arkhangelsk|-|64.5|40.5; カルゴポリ|Kargopol|-|61.6|38.5; オネガ|Onega|-|63.6|38.0; シェンクルスク|Shenkursk|-|62.0|42.8; ピネガ|Pinega|-|64.0|43.8
@110 オスロ|Oslo|-|59.9|10.7; テレマルク|Telemark|-|59.4|8.7; ヘードマルク|Hedmark|-|61.2|11.3; オップラン|Oppland|-|61.5|9.2; ブスケルー|Buskerud|-|60.4|9.2
@142 ベルゲン|Bergen|BGN|60.4|5.5; スタヴァンゲル|Stavanger|NOR|59.0|6.1; アグデル|Agder|NOR|58.5|7.9; ソグン|Sogn|NOR|61.3|6.6; ムーレ|Møre|NOR|62.4|7.0
@143 トロンハイム|Trondheim|NID|63.3|10.7; ナムダーレン|Namdalen|NID|64.4|12.0; ヌールムーレ|Nordmøre|NID|63.0|9.0
@144 ボードー|Bodø|HLG|67.2|14.9; ヘルゲラン|Helgeland|HLG|65.8|13.3; ナルヴィク|Narvik|SPI|68.4|16.9; トロムソ|Tromsø|SPI|69.4|19.5; フィンマルク|Finnmark|SPI|69.8|24.0; ヴァランゲル|Varanger|SPI|70.1|28.5
@148 ロヴァニエミ|Rovaniemi|SPI|66.3|25.5; エノンテキエ|Enontekiö|SPI|68.2|23.6; イナリ|Inari|SPI|68.9|27.4; ソダンキュラ|Sodankylä|SPI|67.3|27.6
@666 ルレオ|Luleå|VBN|65.8|22.0; キルナ|Kiruna|SPI|67.9|20.5; ウメオ|Umeå|VBN|64.1|19.9; アルイェプローグ|Arjeplog|SPI|66.0|17.4; ヴィルヘルミナ|Vilhelmina|SPI|64.8|16.2; ヨックモック|Jokkmokk|SPI|66.8|18.9
@149 ヴァーサ|Vaasa|OBT|62.9|22.2; オウル|Oulu|OBT|65.0|25.6; コッコラ|Kokkola|OBT|63.8|23.6; ユヴァスキュラ|Jyväskylä|FIN|62.7|25.4
@150 クオピオ|Kuopio|SVO|63.0|27.6; カヤーニ|Kajaani|SVO|64.2|28.1; ヨエンスー|Joensuu|KAR|62.8|30.0; クーサモ|Kuusamo|OBT|64.9|28.9; ミッケリ|Mikkeli|SVO|61.9|27.5
@111 ヘルシンキ|Helsinki|FIN|60.4|25.0; トゥルク|Turku|TKU|60.6|22.6; タンペレ|Tampere|FIN|61.5|23.9; ヴィープリ|Vyborg|KAR|60.8|28.3; ラハティ|Lahti|FIN|61.1|26.2; サタクンタ|Satakunta|TKU|61.5|22.2
@145 オーランド|Åland|ALD|60.2|20.2
@38 ダーラナ|Dalarna|DLR|61.0|14.3; イェヴレ|Gävle|SWE|60.7|17.0; ヘルシングランド|Hälsingland|SWE|61.7|16.3; イェムトランド|Jämtland|JML|63.4|14.5; メーデルパッド|Medelpad|SWE|62.5|17.0; ヘリエダーレン|Härjedalen|JML|62.3|13.5; オンゲルマンランド|Ångermanland|SWE|63.4|17.4
@141 ストックホルム|Stockholm|SWE|59.4|18.2; ウプサラ|Uppsala|UPS|60.0|17.5; ヴェステロース|Västerås|SWE|59.7|16.3; エレブルー|Örebro|SWE|59.4|15.0; ニューシェーピング|Nyköping|SWE|59.0|16.8
@140 イェーテボリ|Gothenburg|VGO|57.8|12.3; ヴェルムランド|Värmland|VGO|59.9|13.2; スカーラ|Skara|VGO|58.4|13.4; ボーヒュースレーン|Bohuslän|VGO|58.7|11.6
@139 ヨンショーピング|Jönköping|-|57.7|14.3; リンショーピング|Linköping|-|58.5|15.7; カルマル|Kalmar|-|57.0|16.2; ヴェクショー|Växjö|-|56.9|14.7
@138 ルンド|Lund|SKN|55.8|13.4; ブレーキンゲ|Blekinge|SKN|56.2|15.0; ハッランド|Halland|SKN|56.9|12.7
@124 ヴィスビュー|Visby|VBY|57.5|18.5
@99 オーフス|Aarhus|DEN|56.2|10.0; オールボー|Aalborg|DEN|57.1|9.8; リーベ|Ribe|DEN|55.4|8.8; ヴィボー|Viborg|DEN|56.5|9.0
@37 コペンハーゲン|Copenhagen|DEN|55.7|12.3; フュン|Funen|DEN|55.3|10.4; ボーンホルム|Bornholm|DEN|55.1|14.9
"""
