"""Bring in the vanilla definitions that BSM's copy of the Graveyard of Empires focus tree of India needs.

usage: port.py MOD VANILLA
common/national_focus/india_goe.txt is vanilla's tree with the tag RAJ turned into IND.  BSM replaces the folders with the ideas,
decisions, events and so on that belong to it, so they were missing.  Blocks that BSM already defines are left out; the others are
rewritten: tags (TAGS), ideology groups, and state ids (state_map.json: vanilla state -> BSM states at the same place; effects that
hand over whole states are repeated for every piece, conditions look at the piece that keeps the old id or the biggest one).
Traits come from vanilla's goe_traits.txt and 00_traits.txt, but only the ones that the ported files use.
All files are written anew on every run.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD, VAN = Path(sys.argv[1]), Path(sys.argv[2])
ROOTS = [VAN, *sorted((VAN / 'dlc').glob('*'))]
HEAD = '# tools/port_goe_india/port.py が本体の {} から生成（手で直さず、スクリプトを直して作り直す）\n'
TAGS = {'RAJ': 'IND', 'ENG': 'GBR', 'JAP': 'JPN', 'PER': 'IRN', 'GER': 'DEU', 'SAF': 'ZAF', 'SIN': 'SND', 'INS': 'IDN', 'RJP': 'RAJ', 'MYS': 'MYE',
        'RAS': 'TVC', 'WIS': 'BDA', 'CIP': 'GWL', 'KOL': 'KLH', 'SKK': 'SKM', 'NWF': 'BWP', 'KHL': 'PTL', 'BLC': 'KLT', 'KUM': 'SIK', 'MLD': 'SRL',
        'FSA': 'SND', 'DIP': 'GMI', 'PSH': 'AFG', 'POR': 'PRT'}
SUB = {'despotism': 'centrism', 'conservatism': 'Conservatism'}
GROUPS = 'democratic communism fascism neutrality'.split()
smap = {int(k): v for k, v in json.load(open(HERE / 'state_map.json')).items()}
MINE = {'common/characters': 'RAJ_GOE.txt', 'common/ideas': 'british_raj_goe.txt'}


def src(rel):
    return next(r / rel for r in ROOTS if (r / rel).exists()).read_text(encoding='utf-8-sig', errors='replace').replace('\r', '')


def blocks(t, start=0, end=None):
    """[(key, start, end, body start)] of the blocks directly inside t[start:end]"""
    out, d, i, end = [], 0, start, len(t) if end is None else end
    key = None
    for m in re.compile(r'#[^\n]*|"[^"\n]*"|[{}]|[\w.\-:@]+(?=\s*=\s*\{)').finditer(t, start, end):
        w = m[0]
        if w[0] in '#"':
            continue
        if w == '{':
            d += 1
            if d == 1 and key:
                key = (key[0], key[1], m.end())
        elif w == '}':
            d -= 1
            if d == 0 and key:
                out.append((key[0], key[1], m.end(), key[2]))
                key = None
        elif d == 0:
            key = (w, m.start())
    return out


# ---------------------------------------------------------------- state ids
sys.argv = ['x', str(MOD), 'asia']
code = (HERE.parent / 'state_split/update_refs_europe.py').read_text(encoding='utf-8')
env = {'__file__': str(HERE.parent / 'state_split/update_refs_europe.py'), '__name__': 'refs'}
exec(compile(code[:code.index("for d in ('common', 'events'):")], 'refs', 'exec'), env)
keep, pieces = {}, {}
for i, v in smap.items():
    all_ = sorted(set(v['inside']) | ({v['main']} if v['main'] else set()))
    keep[i] = i if i in all_ else v['main'] or i
    pieces[i] = [f'@{p}@' for p in all_ if p != keep[i]]
env['PIECES'].clear()
env['PIECES'].update({k: v for k, v in pieces.items() if v})
STATE_KEYS = r'state|controls_state|owns_state|has_full_control_of_state|add_state_core|remove_state_core|add_state_claim|remove_state_claim|transfer_state|set_state_owner|set_state_controller|goto_state|highlight_state|state_id|capital|set_capital|is_controlled_by_state|region_state'


def ids(t):
    for pos, s in sorted(env['scan'](t), reverse=True):
        t = t[:pos] + s + t[pos:]
    f = lambda n: str(keep.get(int(n), int(n)))                 # noqa: E731
    t = re.sub(rf'\b((?:{STATE_KEYS})\s*=\s*)(\d+)\b', lambda m: m[1] + f(m[2]), t)
    t = re.sub(r'(?m)(^|[\s{])(\d{1,4})(\s*=\s*\{)(?!\s*(?:set_country_flag|country_event|news_event|modifier|add_manpower_x)\b)', lambda m: m[1] + (f(m[2]) if not RANDOM(t, m.start(2)) else m[2]) + m[3], t)
    t = re.sub(r'(\b(?:states|generator|scope_state)\s*=\s*\{)([^{}]*)', lambda m: m[1] + re.sub(r'(?<!@)\b\d+\b(?!@)', lambda q: f(q[0]), m[2]), t)
    return re.sub(r'@(\d+)@', r'\1', t)


def RANDOM(t, at):
    """is this number the weight of a random_list?"""
    d = 0
    for i in range(at - 1, max(at - 60000, 0), -1):
        if t[i] == '}':
            d += 1
        elif t[i] == '{':
            if d == 0:
                return re.search(r'(\w+)\s*=\s*$', t[max(0, i - 60):i]) is not None and t[max(0, i - 60):i].rstrip(' =\n\t').endswith('random_list')
            d -= 1
    return False


def convert(t, states=True):
    if states:
        t = ids(t)
    t = re.sub(r'(?<![\w.@])([A-Z]{3})(?=[\s.:}=^?]|$)', lambda m: TAGS.get(m[1], m[1]), t)
    t = re.sub(r'(?<=[=<>\s@])([A-Z]{3})(?=[\s.}^])', lambda m: m[1], t)
    t = re.sub(r'"([A-Z]{3})"', lambda m: f'"{TAGS.get(m[1], m[1])}"', t)
    t = re.sub(r'(?<=[\w^]@)([A-Z]{3})\b', lambda m: TAGS.get(m[1], m[1]), t)
    t = re.sub(r'(\bideology\s*=\s*)fascism_ideology\b', r'\1@F', t)
    t = re.sub(rf'(?<![\w.])({"|".join(GROUPS)})(?![\w.])', r'\1_ideology', t)
    t = re.sub(rf'\b({"|".join(GROUPS)})_(drift|acceptance)\b', r'\1_ideology_\2', t)
    t = t.replace('@F', 'fascism_ideology')
    t = re.sub(r'(grand_doctrine = )(?=(mass_assault|grand_battleplan)\b)', r'\1new_', t)  # vanilla's own slip
    for a, b in SUB.items():
        t = re.sub(rf'(\bideology\s*=\s*){a}\b', rf'\g<1>{b}', t)
    return t


def have(folder, pat):
    out = set()
    for f in (MOD / folder).rglob('*.txt'):
        t = f.read_text(encoding='utf-8-sig', errors='replace')
        if t.startswith('# tools/port_goe_india/'):
            continue
        out |= set(re.findall(pat, t))
    return out


def write(rel, text, of):
    p = MOD / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    assert not p.exists() or p.read_text(encoding='utf-8').startswith('# tools/port_goe_india/'), rel
    p.write_text(HEAD.format(of) + text.strip('\n') + '\n', encoding='utf-8')
    done[rel] = text


done = {}
# ---- plain lists of blocks
for rel, folder in (('common/dynamic_modifiers/GoE_dynamic_modifiers.txt', 'common/dynamic_modifiers'),
                    ('common/scripted_effects/RAJ_GOE_scripted_effects.txt', 'common/scripted_effects'),
                    ('common/scripted_triggers/RAJ_GOE_scripted_triggers.txt', 'common/scripted_triggers'),
                    ('common/military_industrial_organization/organizations/RAJ_GOE_organization .txt', 'common/military_industrial_organization/organizations')):
    t, old = src(rel), have(folder, r'(?m)^(\w+)\s*=')
    part = [t[a:b] for k, a, b, _ in blocks(t) if k not in old]
    write(rel.replace('organization .txt', 'companies.txt'), convert('\n\n'.join(part)), rel)
# ---- one level down
for rel, out, folder, wrap in (('common/characters/RAJ.txt', 'common/characters/RAJ_GOE.txt', 'common/characters', 'characters'),
                               ('common/ideas/british_raj_goe.txt', 'common/ideas/british_raj_goe.txt', 'common/ideas', 'ideas')):
    t, old = src(rel), have(folder, r'(?m)^\s*(\w+)\s*=\s*\{')
    top = next(b for b in blocks(t) if b[0] == wrap)
    text = f'{wrap} = {{\n'
    if wrap == 'characters':
        text += '\n'.join('\t' + t[a:b] for k, a, b, _ in blocks(t, top[3], top[2] - 1) if k not in old)
    else:
        for k, a, b, c in blocks(t, top[3], top[2] - 1):
            inner = [t[x:y] for i, x, y, _ in blocks(t, c, b - 1) if i not in old]
            if inner:
                text += f'\t{k} = {{\n' + '\n'.join('\t\t' + z for z in inner) + '\n\t}\n'
    write(out, convert(text + '\n}\n'), rel)
t, old = src('common/ideas/british_raj.txt'), have('common/ideas', r'(?m)^\s*(\w+)\s*=\s*\{')
top = blocks(t)[0]
text = 'ideas = {\n'
for k, a, b, c in blocks(t, top[3], top[2] - 1):
    inner = [t[x:y] for i, x, y, _ in blocks(t, c, b - 1) if i not in old]
    if inner:
        text += f'\t{k} = {{\n' + '\n'.join('\t\t' + z for z in inner) + '\n\t}\n'
write('common/ideas/british_raj_rest.txt', convert(text + '}\n'), 'common/ideas/british_raj.txt')
# ---- decisions: categories and their decisions
for n in ('RAJ', 'RAJ_GOE'):
    t, old = src(f'common/decisions/categories/{n}_decision_categories.txt'), have('common/decisions/categories', r'(?m)^(\w+)\s*=\s*\{')
    write(f'common/decisions/categories/{n}_decision_categories.txt', convert('\n\n'.join(t[a:b] for k, a, b, _ in blocks(t) if k not in old)), f'common/decisions/categories/{n}_decision_categories.txt')
    t, old = src(f'common/decisions/{n}.txt'), have('common/decisions', r'(?m)^\s*(\w+)\s*=\s*\{') - have('common/decisions/categories', r'(?m)^(\w+)\s*=\s*\{')
    text = ''
    for k, a, b, c in blocks(t):
        inner = [t[x:y] for i, x, y, _ in blocks(t, c, b - 1) if i not in old]
        if inner:
            text += f'{k} = {{\n' + '\n\n'.join('\t' + z for z in inner) + '\n}\n\n'
    write(f'common/decisions/{n}.txt', convert(text), f'common/decisions/{n}.txt')
# ---- events
for n in ('GOE_Raj', 'TFV_Raj'):
    write(f'events/{n}.txt' if n == 'GOE_Raj' else f'events/{n}_india.txt', convert(src(f'events/{n}.txt')), f'events/{n}.txt')
old = have('common/scripted_localisation', r'(?m)^\s*name\s*=\s*(\w+)')
t = src('common/scripted_localisation/GOE_RAJ_scripted_loc.txt')
write('common/scripted_localisation/GOE_RAJ_scripted_loc.txt', convert('\n\n'.join(t[a:b] for k, a, b, _ in blocks(t) if re.search(r'name\s*=\s*(\w+)', t[a:b])[1] not in old)), 'common/scripted_localisation/GOE_RAJ_scripted_loc.txt')
# ---- single blocks that india_goe.txt, uk.txt and the events above name: (vanilla file, wrapping block or None, name pattern, BSM file)
EXTRA = [
    ('common/decisions/ENG.txt', 'ENG_concessions_to_the_trade_unions', r'ENG_(request_)?trade_union.*', 'common/decisions/ENG_trade_unions.txt'),
    ('common/decisions/political_decisions.txt', 'political_actions', 'anti_neutrality_raids', 'common/decisions/RAJ_GOE_generic.txt'),
    ('common/decisions/_generic_decisions.txt', 'generic_refit_civilian_ships_category', '.*', 'common/decisions/RAJ_GOE_generic.txt'),
    ('common/decisions/categories/00_decision_categories.txt', None, 'generic_refit_civilian_ships_category', 'common/decisions/categories/RAJ_GOE_generic_categories.txt'),
    ('common/scripted_effects/ENG_scripted_effects.txt', None, r'ENG_viceroy_reduce_autonomy_effect|ENG_request_trade_union.*', 'common/scripted_effects/RAJ_GOE_generic_effects.txt'),
    ('common/scripted_effects/ETH_scripted_effects.txt', None, 'ETH_add_random_mil_factory_effect', 'common/scripted_effects/RAJ_GOE_generic_effects.txt'),
    ('common/ideas/britain.txt', 'ideas/country', 'ENG_prepare_for_the_inevitable_and_wartime_industry_idea', 'common/ideas/ENG_rest.txt'),
    ('common/factions/goals/faction_goals_medium_term.txt', None, 'faction_goal_imperial_glory', 'common/factions/goals/faction_goals_imperial_glory.txt'),
    ('common/military_industrial_organization/policies/_general_policies.txt', None, 'mio_policy_RAJ_general_ordnance_factory_board', 'common/military_industrial_organization/policies/RAJ_GOE_policies.txt'),
    ('common/units/names_divisions/RAJ_names_divisions.txt', None, 'RAJ_SIKH_01', 'common/units/names_divisions/RAJ_SIKH_names_divisions.txt'),
]
out = {}
for rel, wrap, pat, to in EXTRA:
    t = src(rel)
    a0, b0 = 0, len(t)
    for w in (wrap or '').split('/') if wrap else []:
        top = next(b for b in blocks(t, a0, b0) if b[0] == w)
        a0, b0 = top[3], top[2] - 1
    got = [t[a:b] for k, a, b, _ in blocks(t, a0, b0) if re.fullmatch(pat, k)]
    assert got, rel
    ws = wrap.split('/') if wrap else []
    out.setdefault(to, []).append(''.join(w + ' = {\n' for w in ws) + '\n'.join(got) + '\n}' * len(ws))
for to, v in out.items():
    v = [re.sub(r'\n[ \t]*activate_mission = ENG_expected_decolonization', '', x) for x in v]  # leads to a British civil war that BSM does not have
    write(to, convert('\n\n'.join(v)), ', '.join(sorted({e[0] for e in EXTRA if e[3] == to})))
# ---- on actions of India
t = src('common/on_actions/13_goe_on_actions.txt')
top = blocks(t)[0]
text = 'on_actions = {\n'
for k, a, b, c in blocks(t, top[3], top[2] - 1):
    if k.endswith('_RAJ'):
        text += '\t' + t[a:b] + '\n'
    else:
        inner = [t[x:y] for i, x, y, _ in blocks(t, c, b - 1) if i == 'effect' and re.search(r'\bRAJ\b', t[x:y]) and k in ('on_startup', 'on_release_as_puppet')]
        if inner:
            text += f'\t{k} = {{\n' + '\n'.join('\t\t' + z for z in inner) + '\n\t}\n'
write('common/on_actions/_bsm_india_goe_on_actions.txt', re.sub(r'\bon_(weekly|monthly|daily)_RAJ\b', r'on_\1_IND', convert(text + '}\n')), 'common/on_actions/13_goe_on_actions.txt')
# ---- traits in use
known = have('common/country_leader', r'(?m)^\s*(\w+)\s*=\s*\{')
used = set()
for text in [*done.values(), (MOD / 'common/national_focus/india_goe.txt').read_text(encoding='utf-8-sig'), (MOD / 'common/characters/BSM_princes.txt').read_text(encoding='utf-8')]:
    used |= set(re.findall(r'\w+', text))
body = ''
for rel in ('goe_traits', '00_traits'):
    t = src(f'common/country_leader/{rel}.txt')
    for k0, a0, b0, c0 in blocks(t):
        for k, a, b, _ in blocks(t, c0, b0 - 1):
            if k in used and k not in known:
                known.add(k)
                body += '\t' + t[a:b] + '\n'
write('common/country_leader/goe_india_traits.txt', convert('leader_traits = {\n' + body + '}\n', False), 'common/country_leader/goe_traits.txt, 00_traits.txt')
# ---- the tree itself: vanilla ids of states that BSM uses for other places, and Kashmir / Mysore under their BSM tags
f = MOD / 'common/national_focus/india_goe.txt'
t = f.read_bytes().decode('utf-8')
if 'BSM_STATES_DONE' not in t:
    far = {i: keep[i] for i in range(982, 1022) if i in keep}
    t = re.sub(r'(?m)((?:\b(?:%s)\s*=\s*)|^\s*)(\d{3,4})\b(?=\s*(?:=\s*\{|\}|#|$|\n))' % STATE_KEYS, lambda m: m[1] + str(far.get(int(m[2]), int(m[2]))), t)
    t = re.sub(r'(?<![\w.])KSM(?!\w)', 'KAS', t)
    t = re.sub(r'(?<![\w.])([A-Z]{3})(?=[\s.}]|$)', lambda m: {k: v for k, v in TAGS.items() if k in 'MYS RAS WIS CIP KOL SKK NWF KHL BLC KUM MLD FSA DIP PSH'.split()}.get(m[1], m[1]), t)
    t = re.sub(r'(\bideology\s*=\s*)(despotism|conservatism)\b', lambda m: m[1] + SUB[m[2]], t)
    t = re.sub(r'(\bfocus_tree = \{)', '# BSM_STATES_DONE: tools/port_goe_india/port.py\n\\1', t, count=1)
    f.write_bytes(t.encode())
# ---- India's start under the DLC: its characters, the agrarian society and the depression
f = MOD / 'history/countries/IND - British Raj.txt'
t = f.read_bytes().decode('utf-8')
if 'idea_RAJ_great_depression_1' not in t:
    chars = set(re.findall(r'(?m)^\t(\w+)\s*=\s*\{', done['common/characters/RAJ_GOE.txt']))
    v = next((VAN / 'history/countries').glob('RAJ*.txt')).read_text(encoding='utf-8-sig')
    v = v[v.index('recruit_character = RAJ_GOE_jawaharlal_nehru') - 20:]
    who = [c for c in re.findall(r'(?m)^\s*recruit_character\s*=\s*(\w+)', v[:v.index('\n}')]) if c in chars]
    block = '\n# Graveyard of Empires の国家方針（india_goe.txt）が前提にする人物と国民精神: tools/port_goe_india/port.py\nif = {\n\tlimit = { has_dlc = "Graveyard of Empires" }\n'
    block += ''.join(f'\trecruit_character = {c}\n' for c in who)
    block += '''\tremove_ideas = RAJ_agrarian_society
	add_dynamic_modifier = { modifier = idea_RAJ_agrarian_society }
	set_variable = { RAJ_agrarian_society_conscription_factor = -0.72 }
	set_variable = { RAJ_agrarian_society_mobilization_laws_cost_factor = 2.16 }
	set_variable = { RAJ_agrarian_society_mobilization_speed = -0.72 }
	add_ideas = idea_RAJ_great_depression_1
}
'''
    at = t.index('\n# 藩王国: ')
    f.write_bytes((t[:at] + block + t[at:]).encode())
    print('history: recruited', len(who))
tags = set()
for g in (MOD / 'common/country_tags').glob('*.txt'):
    tags |= set(re.findall(r'(?m)^(\w{3})\s*=', g.read_text(encoding='utf-8-sig')))
vt = set()
for g in (VAN / 'common/country_tags').glob('*.txt'):
    vt |= set(re.findall(r'(?m)^(\w{3})\s*=', g.read_text(encoding='utf-8-sig')))
for rel, text in done.items():
    miss = {x for x in re.findall(r'(?<![\w.])([A-Z]{3})(?=[\s.}])', re.sub(r'#.*', '', text)) if x in vt and x not in tags}
    print(rel, text.count('\n'), 'lines', 'unknown tags: ' + ' '.join(sorted(miss)) if miss else '')
