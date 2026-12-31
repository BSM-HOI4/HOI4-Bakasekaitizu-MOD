"""Territories of the former Empire: which provinces make which state, and which principality has the core.

One line per state: old state id ('+' = a new state) | Japanese | English | principality tag ('-' = none) | provinces.
A state may only take provinces of one owner and one strategic region; split_states.py checks this.
"""
from pathlib import Path

TABLE = """
42 | トリーア | Trier | TRE | 9575 11435 11470 11494 13901 3423
+ | ツヴァイブリュッケン | Zweibrücken | ZWB | 11531 11547 13236
+ | プファルツ | Electoral Palatinate | PFZ | 563 3558 6542 6568
50 | ヴュルテンベルク | Württemberg | WUR | 9517 11499 6555 9545
+ | シュヴァルツヴァルト | Black Forest | WUR | 519 11486
+ | バーデン | Baden | BDN | 3530 694 3692 3679
+ | コンスタンツ | Konstanz | KNZ | 6934 9655 13126 3690
+ | ヴュルツブルク | Würzburg | WZB | 6581 9557
+ | フルダ | Fulda | FUD | 11417 11445
+ | マインツ | Mainz | MNZ | 11560
+ | アシャッフェンブルク | Aschaffenburg | MNZ | 6594
55 | ダルムシュタット | Darmstadt | HDA | 589 3574
+ | 上ヘッセン | Upper Hesse | HDA | 3397
+ | フランクフルト | Frankfurt | FRF | 6488
+ | ナッサウ | Nassau | NSU | 6444 9486 3524 9547
+ | カッセル | Kassel | HKS | 564 6549 9524
+ | ヴァルデック | Waldeck | WLD | 11533
51 | ケルン | Cologne | KLN | 587 3547
+ | ユーリヒ | Jülich | JUB | 9522 13891
+ | ベルク | Berg | JUB | 529 6570 9482
+ | クレーフェ | Cleves | KLV | 3444 3512 6469
52 | オーバーバイエルン | Upper Bavaria | BAY | 692 6693 3705 11653
+ | アルプスフォアラント | Alpine Foreland | BAY | 9652 11620 707 3688
+ | アウクスブルク | Augsburg | AUG | 708 9666 11638
53 | ニーダーバイエルン | Lower Bavaria | BAY | 6725 9681
+ | オーバープファルツ | Upper Palatinate | BAY | 571 3571 586 3541 3299
+ | レーゲンスブルク | Regensburg | RGS | 9515
+ | パッサウ | Passau | PSU | 532 11497
54 | ニュルンベルク | Nuremberg | NUR | 11544
+ | アンスバッハ | Ansbach | ANB | 561 11529 6540
+ | バイロイト | Bayreuth | BYR | 9416 11404
+ | バンベルク | Bamberg | BMB | 9572
+ | コーブルク | Coburg | COB | 6421 13116 3474
56 | オルデンブルク | Oldenburg | OLD | 241 309
+ | オストフリースラント | East Frisia | OFR | 11360 336 11264
+ | オスナブリュック | Osnabrück | OSN | 11388 247 11233 9281
57 | ミュンスター | Münster | MST | 6622 6535 13423
+ | シュタインフルト | Steinfurt | MST | 13422 11346
+ | マルク | Mark | KLV | 495 3398
+ | パーダーボルン | Paderborn | PDB | 11431 3355
+ | ザウアーラント | Sauerland | KLN | 9443
+ | リッペ | Lippe | LIP | 405 9509
59 | カレンベルク | Calenberg | HAN | 6377 11493
+ | ホーヤ | Hoya | HAN | 3395 3234
+ | ゲッティンゲン | Göttingen | HAN | 6513
+ | リューネブルク | Lüneburg | LUN | 3271 6263 6298
+ | ツェレ | Celle | LUN | 6218 9264
+ | ブレーメン | Bremen | HBR | 3326
+ | フェルデン | Verden | BRV | 374 6349 6325
+ | ヴォルフェンビュッテル | Wolfenbüttel | BRW | 526 9375 11468
+ | ヒルデスハイム | Hildesheim | HLD | 11402
+ | アルトマルク | Altmark | DEU | 9238
58 | ホルシュタイン | Holstein | SHL | 6389 3368 6257
+ | シュレースヴィヒ | Schleswig | SHL | 317 3231 11366 13774
+ | ハンブルク | Hamburg | HMB | 9347
+ | リューベック | Lübeck | LUB | 11331 9320
60 | ヴァイマル | Weimar | WEI | 538 6524
+ | ゴータ | Gotha | GTH | 3500 482
+ | アンハルト | Anhalt | ANH | 425 6582 11545
+ | グルーベンハーゲン | Grubenhagen | BRW | 3561
+ | ロイス | Reuss | RSS | 9497
61 | シュヴェリーン | Schwerin | MEK | 9294 11305 11276
+ | ギュストロウ | Güstrow | MKG | 268 293 321 3258
62 | フォアポンメルン | Western Pomerania | POM | 3340 9388 3312 349
+ | ウッカーマルク | Uckermark | DEU | 3207 11505
64 | ミッテルマルク | Mittelmark | DEU | 6521 13292 9428 9456 3499 11444
+ | プリグニッツ | Prignitz | DEU | 3367 11219 375
+ | レブス | Lebus | DEU | 9496 11415
+ | マクデブルク | Magdeburg | MGB | 3522 6487 11359 9560
65 | マイセン | Meissen | SAX | 514 6559 11481
+ | フォークトラント | Vogtland | SAX | 9441 9471
+ | ライプツィヒ | Leipzig | SAX | 3535 6501
+ | ヴィッテンベルク | Wittenberg | SAX | 6441
+ | 上ラウジッツ | Upper Lusatia | SAX | 573 3514
+ | 下ラウジッツ | Lower Lusatia | SAX | 478 9535
4 | 下オーストリア | Lower Austria | - | 11666 13514 13868 3718 6739 9527 704
+ | ブルゲンラント | Burgenland | - | 3700 9661 11630 13287 13882 6690
+ | シュタイアーマルク | Styria | STY | 653 9646 9648 9679
152 | 上オーストリア | Upper Austria | - | 732 9665 3684 3703 9650
+ | ヴァルトフィアテル | Waldviertel | - | 6552 6723 11651
+ | 上シュタイアーマルク | Upper Styria | STY | 6687 6691
+ | ケルンテン | Carinthia | KRN | 3673 3674 11612
+ | オーバーケルンテン | Upper Carinthia | KRN | 668 6673 671
+ | ザルツブルク | Salzburg | SLB | 688 6708 3675 11634
153 | チロル | Tyrol | TIR | 673 9633 9636 11618
+ | フォアアールベルク | Vorarlberg | TIR | 6680 6678
9 | 中央ボヘミア | Central Bohemia | BOE | 11542 6440 9569 9421
+ | 西ボヘミア | Western Bohemia | BOE | 6418 6592
+ | 南ボヘミア | Southern Bohemia | BOE | 9541 13301 5283 7857
+ | 東ボヘミア | Eastern Bohemia | BOE | 3462 9414 9429 11556 494 583
69 | エーガーラント | Egerland | BOE | 424 6470 3585 3418 9555
+ | ライトメリッツ | Leitmeritz | BOE | 469 11432 11401 11414
75 | ブリュン | Brno | MRV | 3569 11511 569 6576
+ | ズナイム | Znaim | MRV | 543 11525 557
+ | オルミュッツ | Olomouc | MRV | 3553 6562 445 421
74 | トロッパウ | Troppau | SIL | 3414 3583 6485 6590
66 | ブレスラウ | Breslau | SIL | 3510 3283 6462 9570 3545 3485
+ | リーグニッツ | Liegnitz | SIL | 552 6534 11517 6595
+ | グローガウ | Glogau | SIL | 3438 9470
67 | オッペルン | Oppeln | SIL | 479 6512 9511 11467
+ | ラティボル | Ratibor | SIL | 9457 13266
68 | ノイマルク | Neumark | DEU | 537 6236 9387
+ | シュテルンベルク | Sternberg | DEU | 444 3473 3572
63 | シュテッティン | Stettin | POM | 6282 6334 6390 6309 9334
+ | ケスリン | Köslin | POM | 9361 11372 9277 9306
+ | シュトルプ | Stolp | POM | 11316 11343 13299 11288
+ | ドラムブルク | Dramburg | DEU | 9252 11260
17 | ロレーヌ | Lorraine | LRN | 11516 678 13431 1346 521 6529
+ | バロワ | Barrois | LRN | 11488 11642 9658
+ | フランシュ＝コンテ | Franche-Comté | FRC | 9642 698 3646 3666 6698 13367
28 | アルザス | Alsace | RAL | 9503 6712 11640 549
+ | メス | Metz | LRN | 9559 13886 13887 3629 13888
34 | ナミュール | Namur | BEL | 11519 9444 13421
+ | エノー | Hainaut | BEL | 3516 9536 9472 13081
+ | リエージュ | Liège | LGE | 6537 3959 3488 13237 9574 11562
+ | アルデンヌ | Ardennes | LUX | 9418 11407 11502
6 | ブラバント | Brabant | BEL | 516 13068 6598 11419
+ | フランドル | Flanders | BEL | 3576 6446 6560 13883
35 | 北ブラバント | North Brabant | HOL | 3262 6496 11456 6500
+ | ゼーラント | Zeeland | HOL | 480 9431
36 | フリースラント | Friesland | HOL | 6336 9335
+ | フローニンゲン | Groningen | HOL | 11318 9309
+ | ヘルダーラント | Gelderland | HOL | 6241 9363 8622
+ | オーファーアイセル | Overijssel | HOL | 9403 6286
7 | 南ホラント | South Holland | HOL | 391 3211 9498
+ | 北ホラント | North Holland | HOL | 3314 68
39 | 南チロル | South Tyrol | TIR | 9630 11598 6675 11615 656
+ | トリエント | Trento | TIR | 9598 6631
102 | クライン | Carniola | - | 9596 9627 6650 3654
+ | ウンターシュタイアーマルク | Lower Styria | STY | 596 665 6672
"""


def rows():
    """the Empire (above) and the rest of Europe (europe_table.txt, written by make_europe_table.py)"""
    out = []
    europe = (Path(__file__).resolve().parent / 'europe_table.txt').read_text(encoding='utf-8')
    for line in (TABLE.strip() + '\n' + europe.strip()).splitlines():
        i, ja, en, tag, ps = (x.strip() for x in line.split('|'))
        out.append(dict(id=None if i == '+' else int(i), ja=ja, en=en, tag=None if tag == '-' else tag,
                        provs=[int(p) for p in ps.split()]))
    return out
