#!/usr/bin/env python3
"""所有国ごとの州名の上書きを止める。使い方: make_owner_names.py MOD_DIR HOI4のフォルダ

ゲーム本体は TAG_STATE_番号 があると、その国が持つ間は州名をそれに差し替える。分割した州では元の地方の名前が、
BSMが足した番号の州では無関係な土地の名前が出るので、どちらも基本の州名（$STATE_番号$）を指すように上書きする。
それ以外の州の別名（樺太など）は同じ場所を指しているので残す。本体の更新で州名が増えたら実行し直す。
"""
import json, pathlib, re, sys
mod, game = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
FIRST_BSM = 835                                             # これ以降は本体と番号が衝突している
split = {s['id'] for s in json.load(open(pathlib.Path(__file__).parent / 'states.json', encoding='utf-8'))}
have = {int(m[1]) for f in (mod / 'history/states').glob('*.txt')
        for m in [re.search(r'\bid\s*=\s*(\d+)', f.read_text(encoding='utf-8-sig', errors='replace'))] if m}
for lang in ('japanese', 'english'):
    keys = {(int(n), k) for f in (game / 'localisation' / lang).rglob('*.yml')
            for k, n in re.findall(r'(?m)^\s*([A-Z][A-Z0-9]{2}_STATE_(\d+)(?:_ALT)?):', f.read_text(encoding='utf-8-sig'))}
    rows = [f'{k}: "$STATE_{n}$"\n' for n, k in sorted(keys) if n in have and (n in split or n >= FIRST_BSM)]
    out = mod / f'localisation/{lang}/replace/bakasekai/BSM_owner_state_l_{lang}.yml'
    out.write_text(f'\ufeffl_{lang}:\n' + ''.join(rows), encoding='utf-8')
    print(lang, len(rows), 'of', len(keys))
