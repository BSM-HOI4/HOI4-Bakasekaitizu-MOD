#!/usr/bin/env python3
"""分けた州を旧来の数え方に直すための重みを書く。使い方: make_state_weights.py MOD_DIR 分割前のGITの版

各州の重みは、引き継いだ旧州のプロビンスの割合の合計（朝鮮は州数の比）。州に bsm_state_excess = 1 - 重み を付ける。
国の「所有州の数」は num_owned_states から所有州の bsm_state_excess の合計を引くと、分割前と同じになる。
"""
import collections, json, pathlib, re, subprocess, sys
mod, rev = pathlib.Path(sys.argv[1]), sys.argv[2]
here = pathlib.Path(__file__).parent
repo = here.parent.parent
names = subprocess.run(['git', '-C', repo, 'ls-tree', '--name-only', rev + ':bakasekai/history/states'],
                       capture_output=True, text=True, check=True).stdout.splitlines()
blob = subprocess.run(['git', '-C', repo, 'cat-file', '--batch'], capture_output=True, check=True,
                      input='\n'.join(f'{rev}:bakasekai/history/states/{n}' for n in names).encode()).stdout.decode('utf-8', 'replace')
old = {}
for m in re.finditer(r'\bid\s*=\s*(\d+)(.*?)(?=\bstate\s*=\s*\{|\Z)', re.sub(r'#.*', '', blob), re.S):
    p = re.search(r'provinces\s*=\s*\{([^}]*)\}', m[2])
    for x in p[1].split() if p else []:
        if x.isdigit(): old[int(x)] = int(m[1])
size = collections.Counter(old.values())
states = json.load(open(here / 'states.json'))
CUT = {15827}                                               # split_north.py が 13532 から切り分けたプロビンス。元の1つとして数える
CUT |= {int(p) for p in json.load(open(here / 'history_provinces.json'))}   # split_history.py が切り分けた分も同じ
weight, fresh, used = {}, [], set()
for s in states:
    s['provs'] = [p for p in s['provs'] if p not in CUT]
    if any(p not in old for p in s['provs']): fresh.append(s); continue   # プロビンスを作り直した朝鮮
    weight[s['id']] = sum(1 / size[old[p]] for p in s['provs'])
    used |= {old[p] for p in s['provs']}
rest = {old[p] for s in fresh for p in s['provs'] if p in old}
if {s['owner'] for s in fresh} - {'KOR'} or rest & used: sys.exit('unexpected new provinces')
for s in states:
    if s['owner'] == 'KOR' and s not in fresh: fresh.append(s); rest |= {old[p] for p in s['provs']}; used -= rest
for s in fresh: weight[s['id']] = len(rest) / len(fresh)
rows = [(i, 1 - w) for i, w in sorted(weight.items()) if abs(1 - w) > 1e-6]
out = ['# tools/state_split/make_state_weights.py が書いたファイル。直接編集しない。',
       '# bsm_state_excess は 1 - 重み（重み = 旧来の何州ぶんか）。分けていない州には無い（0 として読まれる）。',
       'bsm_state_weights_init = {']
out += [f'\t{i} = {{ set_variable = {{ bsm_state_excess = {e:.5f} }} }}' for i, e in rows]
out += ['}', '',
        '# 国のスコープで呼ぶ。',
        '# bsm_full_states: 所有州を分割前の数え方で数えた数。bsm_split_ratio: 分割で増えた分の割合',
        'bsm_count_full_states = {',
        '\tset_temp_variable = { bsm_t_excess = 0 }',
        '\tevery_owned_state = {',
        '\t\tlimit = { has_variable = bsm_state_excess }',
        '\t\tadd_to_temp_variable = { bsm_t_excess = bsm_state_excess }',
        '\t}',
        '\tset_variable = { bsm_full_states = num_owned_states }',
        '\tsubtract_from_variable = { bsm_full_states = bsm_t_excess }',
        '\tround_variable = bsm_full_states',
        '\tset_variable = { bsm_split_ratio = 0 }',
        '\tif = {',
        '\t\tlimit = { check_variable = { num_owned_states > 0 } }',
        '\t\tset_variable = { bsm_split_ratio = bsm_t_excess }',
        '\t\tdivide_variable = { bsm_split_ratio = num_owned_states }',
        '\t}', '}', '']
(mod / 'common/scripted_effects/_bsm_state_weights_effects.txt').write_text('\n'.join(out), encoding='utf-8')
print(len(rows), 'weighted states; total weight', round(sum(weight.values()), 3), '= old states', len(used | rest))
