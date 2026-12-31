"""South America: which real first-level divisions make up each state, and where the cities are.

STATES  id | Japanese | English | owner | strategic region | ISO codes [@ lat,lon]
        lines with the same ISO codes share that land: each starts from its point, and the borders between them follow rivers.
        id "+" = new state, numbered in this order from FIRST_NEW.
CITIES  provinces that stay on a real place (victory points, ports, straits): province | lat | lon | "port" if it must touch the sea
"""
FIRST_NEW = 1719
STATES = """
688 | グラン・チャコ | Gran Chaco | ARG | 35 | PY-16 PY-19 PY-15
301 | アスンシオン | Asunción | ARG | 35 | PY-1 PY-2 PY-3 PY-4 PY-5 PY-6 PY-7 PY-8 PY-9 PY-10 PY-11 PY-12 PY-13 PY-14 PY-ASU
508 | トゥクマン | Tucumán | ARG | 229 | AR-Y AR-A AR-T
+ | カタマルカ | Catamarca | ARG | 229 | AR-K AR-F
509 | サンティアゴ・デル・エステロ | Santiago del Estero | ARG | 35 | AR-G
+ | チャコ | Chaco | ARG | 35 | AR-H AR-P
510 | コリエンテス | Corrientes | ARG | 35 | AR-W AR-N
+ | サンタフェ | Santa Fe | ARG | 35 | AR-S AR-E
987 | コルドバ（アルゼンチン） | Córdoba (Argentina) | ARG | 35 | AR-X
+ | サンフアン | San Juan | ARG | 229 | AR-J
511 | メンドーサ | Mendoza | ARG | 229 | AR-M AR-D
965 | ラ・パンパ | La Pampa | ARG | 229 | AR-L
278 | ブエノスアイレス | Buenos Aires | ARG | 35 | AR-B AR-C @ -35.6,-58.6
966 | バイアブランカ | Bahía Blanca | ARG | 35 | AR-B AR-C @ -37.3,-61.8
963 | ネウケン | Neuquén | ARG | 228 | AR-Q
964 | リオ・ネグロ | Río Negro | ARG | 228 | AR-R
512 | エスケル | Esquel | ARG | 228 | AR-U @ -43.8,-70.6
905 | チュブ | Chubut | ARG | 228 | AR-U @ -44.0,-66.8
869 | プエルト・デセアド | Puerto Deseado | ARG | 228 | AR-Z @ -47.3,-68.3
892 | サンタクルス（アルゼンチン） | Santa Cruz (Argentina) | ARG | 228 | AR-Z @ -50.0,-71.3
+ | ティエラ・デル・フエゴ | Tierra del Fuego | ARG | 228 | AR-V
967 | タラパカ | Tarapacá | CHL | 229 | CL-AP CL-TA
506 | アントファガスタ | Antofagasta | CHL | 229 | CL-AN
867 | アタカマ | Atacama | CHL | 229 | CL-AT
904 | コキンボ | Coquimbo | CHL | 229 | CL-CO
903 | サンティアゴ首都圏 | Santiago Metropolitan | CHL | 229 | CL-RM
279 | チリ中部 | Central Chile | CHL | 229 | CL-VS CL-LI CL-ML CL-NB CL-BI CL-AR
+ | ロス・ラゴス | Los Lagos | CHL | 228 | CL-LR CL-LL
868 | アイセン | Aysén | CHL | 228 | CL-AI
507 | マガリャーネス | Magallanes | CHL | 228 | CL-MA
495 | マナウス | Manaus | BRA | 230 | BR-AM @ -1.6,-60.0
+ | リオ・ネグロ上流 | Upper Rio Negro | BRA | 230 | BR-AM @ -0.6,-66.0
980 | ソリモンエス | Solimões | BRA | 163 | BR-AM @ -5.0,-67.5
+ | マデイラ川 | Madeira River | BRA | 163 | BR-AM @ -6.3,-61.5
+ | オビドス | Óbidos | BRA | 230 | BR-PA @ 0.3,-55.5
912 | タパジョス | Tapajós | BRA | 163 | BR-PA @ -5.7,-56.0
+ | シングー | Xingu | BRA | 250 | BR-PA @ -6.8,-51.2
497 | ベレン | Belém | BRA | 125 | BR-PA @ -2.4,-48.8
913 | アマパー | Amapá | BRA | 230 | BR-AP
981 | ロライマ | Roraima | BRA | 230 | BR-RR
911 | アクレ | Acre | BRA | 163 | BR-AC
280 | ロンドニア | Rondônia | BRA | 163 | BR-RO
983 | マラニョン | Maranhão | BRA | 125 | BR-MA
978 | ピアウイ | Piauí | BRA | 125 | BR-PI
+ | セアラー | Ceará | BRA | 125 | BR-CE BR-RN
498 | ペルナンブーコ | Pernambuco | BRA | 125 | BR-PE BR-PB BR-AL
496 | バイーア | Bahia | BRA | 125 | BR-BA BR-SE @ -13.5,-39.3
499 | バレイラス | Barreiras | BRA | 125 | BR-BA BR-SE @ -12.0,-43.8
977 | ミナスジェライス | Minas Gerais | BRA | 125 | BR-MG @ -19.6,-42.8
+ | パラカトゥ | Paracatu | BRA | 125 | BR-MG @ -17.6,-46.2
500 | リオデジャネイロ | Rio de Janeiro | BRA | 125 | BR-RJ BR-ES
501 | サンパウロ | São Paulo | BRA | 249 | BR-SP @ -23.3,-46.8
976 | リベイラン・プレト | Ribeirão Preto | BRA | 249 | BR-SP @ -21.5,-49.8
975 | パラナ | Paraná | BRA | 249 | BR-PR
503 | サンタ・カタリーナ | Santa Catarina | BRA | 249 | BR-SC
502 | ポルト・アレグレ | Porto Alegre | BRA | 249 | BR-RS @ -30.3,-51.6
974 | ミソンイス | Missões | BRA | 249 | BR-RS @ -28.2,-53.6
973 | ウルグアイアナ | Uruguaiana | BRA | 249 | BR-RS @ -30.2,-55.6
300 | モンテビデオ | Montevideo | BRA | 249 | UY-AR UY-CA UY-CL UY-CO UY-DU UY-FD UY-FS UY-LA UY-MA UY-MO UY-PA UY-RN UY-RO UY-RV UY-SA UY-SJ UY-SO UY-TA UY-TT
505 | ゴイアス | Goiás | BRA | 250 | BR-GO BR-DF
979 | トカンティンス | Tocantins | BRA | 250 | BR-TO
986 | アルタ・フロレスタ | Alta Floresta | BRA | 250 | BR-MT @ -10.3,-57.6
+ | アラグアイア | Araguaia | BRA | 250 | BR-MT @ -12.6,-52.8
504 | クイアバ | Cuiabá | BRA | 250 | BR-MT @ -15.6,-57.0
+ | カンポ・グランデ | Campo Grande | BRA | 250 | BR-MS
984 | ベニ | Beni | BRA | 163 | BO-B BO-N
302 | ラパス | La Paz | BRA | 229 | BO-L BO-O BO-C
+ | ポトシ | Potosí | BRA | 229 | BO-P BO-H BO-T
487 | サンタクルス | Santa Cruz | XIC | 163 | BO-S
303 | ピウラ | Piura | INK | 201 | PE-TUM PE-PIU PE-LAM PE-CAJ PE-LAL
982 | リマ | Lima | INK | 201 | PE-ANC PE-LIM PE-CAL PE-HUC PE-PAS PE-JUN
492 | アレキパ | Arequipa | INK | 201 | PE-ICA PE-ARE PE-MOQ PE-TAC
891 | クスコ | Cuzco | INK | 201 | PE-CUS PE-APU PE-AYA PE-HUV PE-PUN
494 | ウカヤリ | Ucayali | INK | 201 | PE-UCA PE-MDD
490 | チャチャポヤス | Chachapoyas | INK | 201 | PE-AMA PE-SAM
968 | イキートス | Iquitos | INK | 201 | PE-LOR
305 | キト | Quito | INK | 124 | EC-A EC-B EC-C EC-E EC-F EC-G EC-H EC-I EC-L EC-M EC-O EC-P EC-R EC-SD EC-SE EC-T EC-X
+ | オリエンテ | Oriente | INK | 201 | EC-D EC-N EC-S EC-U EC-Y EC-Z
969 | プトゥマヨ | Putumayo | INK | 201 | CO-CAQ CO-PUT
491 | レティシア | Leticia | INK | 201 | CO-AMA
306 | クンディナマルカ | Cundinamarca | INK | 124 | CO-CUN CO-BOY CO-SAN CO-NSA CO-TOL CO-CAL CO-QUI CO-RIS CO-HUI
+ | ポパヤン | Popayán | INK | 124 | CO-CAU CO-NAR CO-VAC
493 | カルタヘナ | Cartagena | INK | 124 | CO-LAG CO-ATL CO-MAG CO-CES CO-SUC CO-BOL CO-COR
+ | アンティオキア | Antioquia | INK | 124 | CO-ANT CO-CHO
486 | メタ | Meta | INK | 124 | CO-MET CO-GUV
970 | カサナレ | Casanare | INK | 124 | CO-CAS CO-ARA CO-VID
985 | グアイニア | Guainía | INK | 124 | CO-GUA CO-VAU
489 | マラカイボ | Maracaibo | ESP | 124 | VE-V VE-I VE-K VE-L VE-S VE-T VE-U VE-P
+ | アプレ | Apure | ESP | 124 | VE-C VE-E
307 | カラカス | Caracas | ESP | 124 | VE-A VE-B VE-D VE-G VE-H VE-J VE-M VE-N VE-O VE-R VE-W VE-X VE-Y
488 | アンゴストゥーラ | Angostura | ESP | 124 | VE-F
971 | プエルト・アヤクーチョ | Puerto Ayacucho | ESP | 124 | VE-Z
687 | デメララ | Demerara | PRT | 230 | GY-BA GY-CU GY-DE GY-EB GY-ES GY-MA GY-PM GY-PT GY-UD GY-UT @ 6.6,-58.8
972 | ルプヌニ | Rupununi | PRT | 230 | GY-BA GY-CU GY-DE GY-EB GY-ES GY-MA GY-PM GY-PT GY-UD GY-UT @ 3.3,-59.0
310 | スリナム | Suriname | PRT | 230 | SR-BR SR-CM SR-CR SR-MA SR-NI SR-PM SR-PR SR-SA SR-SI SR-WA
309 | カイエンヌ | Cayenne | PRT | 230 | FR-GF
"""
CITIES = """
650 | -33.45 | -70.65
1639 | -38.8 | -62.2 | port
2152 | -25.4 | -57.4
2210 | -16.4 | -71.6
5112 | -23.95 | -46.3 | port
5121 | -38.7 | -73.0 | port
5131 | -18.5 | -70.2
5168 | -8.05 | -35.0 | port
5228 | -27.1 | -70.8 | port
5230 | -16.5 | -68.1
7476 | -19.9 | -44.0
7500 | -32.9 | -60.8
7621 | -38.0 | -57.6 | port
8113 | 10.5 | -66.9 | port
8181 | -25.4 | -49.2
8216 | -26.8 | -65.2
8222 | -33.0 | -71.5 | port
8252 | -2.2 | -79.9 | port
10362 | -34.8 | -56.1 | port
10447 | -30.1 | -51.1 | port
10513 | -23.4 | -46.8
10747 | 4.7 | -74.1
10946 | -12.9 | -38.5 | port
10980 | -22.8 | -43.3 | port
10999 | -20.2 | -40.4 | port
12364 | -34.7 | -58.5 | port
12798 | -0.2 | -78.5
12930 | -19.0 | -65.2
12942 | -31.4 | -64.2
12994 | -23.6 | -70.3 | port
12997 | -12.0 | -76.9 | port
13086 | -18.0 | -70.3
4982 | 6.7 | -58.2 | port
12885 | 4.8 | -52.4 | port
10906 | 5.7 | -55.2
12828 | 5.8 | -56.9 | port
10879 | 8.2 | -62.7
1944 | 10.9 | -71.8 | port
2023 | 6.3 | -75.5
12790 | 10.3 | -75.4 | port
8056 | 11.1 | -74.1 | port
10912 | 10.4 | -64.1 | port
12853 | -1.4 | -48.4 | port
5107 | -3.8 | -38.6 | port
10953 | -43.3 | -65.2 | port
2160 | -17.8 | -63.2
4969 | 7.6 | -77.1
"""
