"""Country files of the princely states of India (princes.txt).  usage: make_princes.py MOD VANILLA

Writes tags, colours, history, armies, leaders, first names and Japanese / English names, and hands the states with the
core of a starting prince to that prince; Nepal and Bhutan get their own states.  A second run changes nothing.
Flags: fetch_flags.py (flags.tsv) and draw_flags.py.
"""
import colorsys
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD, VAN = Path(sys.argv[1]), Path(sys.argv[2])
P = {}
for z in (HERE / 'princes.txt').read_text(encoding='utf-8').splitlines():
    if z[0] != '#':
        tag, *v = (x.strip() for x in z.split('|'))
        P[tag] = v                                            # Japanese, English, capital, leader, S, flag
START = {t: v for t, v in P.items() if v[4] == 'S'} | {'RAJ': ['ラージプーターナー諸藩王国', 'Rajputana Agency', 'ジャイプル', 'RAJ_umed_singh', 'S', None]}
KEEP = {'ベラール'}                                            # claimed by a prince, but run by British India
states = {s['ja']: s for s in json.load(open(HERE / 'states.json')) if s.get('old')}


def file_of(i):
    return next(f for f in (MOD / 'history/states').glob(f'{i}-*.txt'))


def capital(i):
    """province of the best victory point"""
    t = file_of(i).read_text(encoding='utf-8')
    return max(re.findall(r'victory_points = \{\s*(\d+)\s+([\d.]+)', t), key=lambda q: float(q[1]))[0]


# ---- owners
owner = {'ネパール中部': 'NEP', 'コシ': 'NEP', 'カルナリ': 'NEP'}
owner |= {ja: s['tag'] for ja, s in states.items() if s['tag'] in START and s['owner'] in ('IND', s['tag']) and ja not in KEEP}
ids = {states[ja]['id']: t for ja, t in owner.items()} | {324: 'BHU'}
for i, t in ids.items():
    f = file_of(i)
    a = f.read_text(encoding='utf-8')
    b = re.sub(r'(\bowner\s*=\s*)\w+', rf'\g<1>{t}', a, count=1)
    if f'add_core_of = {t}\n' not in b:
        b = re.sub(r'([ \t]*add_core_of = )', rf'\t\tadd_core_of = {t}\n\1', b, count=1)
    if a != b:
        f.write_text(b, encoding='utf-8')
js = json.load(open(HERE / 'states.json'))
for s in js:
    s['owner'] = ids.get(s['id'], s['owner'])
json.dump(js, open(HERE / 'states.json', 'w'), ensure_ascii=False, indent=0)

# ---- tags and colours
(MOD / 'common/country_tags/bsm_princely_countries.txt').write_text(
    '# インドの藩王国（tools/state_split/make_princes.py が生成）\n' + ''.join(f'{t} = "countries/Asia.txt"\t#{v[0]}\n' for t, v in P.items()), encoding='utf-8')
f = MOD / 'common/countries/colors.txt'
t = f.read_text(encoding='utf-8').split('\n#インドの藩王国')[0].rstrip('\n') + '\n\n#インドの藩王国\n'
paint = {}
for i, tag in enumerate(P):
    paint[tag] = [round(255 * q) for q in colorsys.hls_to_rgb(i * 0.618034 % 1, (.42, .55, .66)[i % 3], (.45, .6)[i % 2])]
    t += '{} = {{\t#{}\n\tcolor = rgb {{ {} {} {} }}\n\tcolor_ui = rgb {{ {} {} {} }}\n}}\n'.format(tag, P[tag][0], *paint[tag], *paint[tag])
t = re.sub(r'(?s)(\nRAJ = \{[^\n]*\n).*?\n\}', r'\1\tcolor = rgb { 178 62 92 }\n\tcolor_ui = rgb { 178 62 92 }\n}', t, count=1)
f.write_text(t, encoding='utf-8')

# ---- armies: infantry and cavalry of the state forces
TEMPLATE = '''division_template = {
	name = "藩王国歩兵"
	regiments = {
		infantry = { x = 0 y = 0 }
		infantry = { x = 0 y = 1 }
		infantry = { x = 0 y = 2 }
		infantry = { x = 1 y = 0 }
		infantry = { x = 1 y = 1 }
	}
}
division_template = {
	name = "藩王国騎兵"
	regiments = {
		cavalry = { x = 0 y = 0 }
		cavalry = { x = 0 y = 1 }
		cavalry = { x = 1 y = 0 }
	}
}
'''
ARMY = {'HYD': (3, 1), 'MYE': (1, 1), 'KAS': (2, 0), 'TVC': (1, 0), 'RAJ': (2, 2), 'NEP': (4, 0), 'BHU': (1, 0)}
at = {t: capital(states[v[2]]['id']) for t, v in START.items()} | {'NEP': capital(states['ネパール中部']['id']), 'BHU': capital(324)}
NAME = {'HYD': 'ハイデラバード', 'MYE': 'マイソール', 'KAS': 'カシミール', 'TVC': 'トラヴァンコール', 'RAJ': 'ラージプート', 'NEP': 'グルカ', 'BHU': 'ブータン'}
for tag, (foot, horse) in ARMY.items():
    u = ''.join(f'\tdivision = {{\n\t\tname = "{NAME[tag]}第{k + 1}{"歩兵" if k < foot else "騎兵"}旅団"\n\t\tlocation = {at[tag]}\n\t\tdivision_template = "藩王国{"歩兵" if k < foot else "騎兵"}"\n'
                f'\t\tstart_experience_factor = {0.4 if tag == "NEP" else 0.1}\n\t\tstart_equipment_factor = 0.6\n\t}}\n' for k in range(foot + horse))
    head = TEMPLATE if tag not in ('NEP', 'BHU') else TEMPLATE.replace('藩王国', '王国')
    (MOD / f'history/units/{tag}_1936.txt').write_text(head + 'units = {\n' + (u if tag not in ('NEP', 'BHU') else u.replace('藩王国', '王国')) + '}\n', encoding='utf-8')
for f in (MOD / 'history/countries').glob('*.txt'):
    if f.name[:3] in ('NEP', 'BHU'):
        t = f.read_text(encoding='utf-8-sig')
        f.write_text(t.replace('oob = "Default_oob"', f'oob = "{f.name[:3]}_1936"'), encoding='utf-8-sig')

# ---- history
for tag, v in (P | START).items():
    s = states[v[2]]
    assert s['tag'] == tag, tag
    if tag == 'RAJ':
        f = MOD / 'history/countries/RAJ - Rajputana.txt'
    else:
        f = MOD / 'history/countries' / f'{tag} - {v[1]}.txt'
    who = f'\nrecruit_character = {v[3]}\n' if v[3] == 'KAS_council_of_regency' else (
        f'\nif = {{\n\tlimit = {{ has_dlc = "Graveyard of Empires" }}\n\trecruit_character = {v[3]}\n}}\n' if v[3] != '-' else '')
    oob = f'{tag}_1936' if tag in ARMY else 'Default_oob'
    f.write_text(f'capital = {s["id"]}\noob = "{oob}"\nset_country_flag = monarchy_state_flag\n\n# Starting tech\nland_tech_level_0 = yes\nsupport_tech_level_m = yes\n'
                 f'set_stability = 0.6\nset_war_support = 0.2\n{who}\npolitical_set_n = yes\npopularities_set_N = yes\n', encoding='utf-8-sig')

# ---- leaders (vanilla's, Graveyard of Empires)
src = (VAN / 'common/characters/RAJ.txt').read_text(encoding='utf-8-sig')
out = '# インドの藩王（tools/state_split/make_princes.py が本体の RAJ.txt から生成）\ncharacters = {\n'
for v in (P | START).values():
    if v[3] in ('-', 'KAS_council_of_regency'):
        continue
    a = re.search(rf'(?m)^\s*{v[3]}\s*=\s*\{{', src)
    i, d = a.end(), 1
    while d:
        d += {'{': 1, '}': -1}.get(src[i], 0)
        i += 1
    b = src[a.start():i].strip('\n')
    for x, y in (('despotism', 'centrism'), ('RJP', '@'), ('RAJ', 'IND'), ('@', 'RAJ'), ('MYS', 'MYE'), ('RAS', 'TVC'), ('WIS', 'BDA')):
        b = re.sub(rf'(?<!\w){x}(?!\w)', y, b)
    out += re.sub(r'(?m)^\t', '', b) + '\n'
out += '''	KAS_council_of_regency = {
		name = KAS_council_of_regency
		portraits = {
			civilian = { large = "gfx/leaders/Asia/Portrait_Asia_Generic_land_1.dds" }
		}
		country_leader = {
			ideology = oligarchism
			expire = "1965.1.1.1"
			id = -1
		}
	}
}
'''
(MOD / 'common/characters/BSM_princes.txt').write_text(out, encoding='utf-8')

# ---- names
MALE = 'Bhupinder Chandra Fateh Ganga Gopal Hari Ibrahim Jagat Kishan Krishna Madho Mahmud Man Mir Mohan Narayan Partab Raghubir Rajendra Ram Ranjit Sadiq Sawai Umaid Vijay Yeshwant'
LAST = 'Ali Bahadur Deb Gaekwad Holkar Jadeja Khan Nair Pillai Rana Rao Rathore Scindia Singh Sisodia Varma Wadiyar Yar'
(MOD / 'common/names/bsm_princely_names.txt').write_text('# generated by tools/state_split/make_princes.py\n' + ''.join(
    f'{t} = {{\n\tmale = {{\n\t\tnames = {{ {MALE} }}\n\t}}\n\tfemale = {{\n\t\tnames = {{ Gayatri Indira Lakshmi Sultan Tara Vijaya }}\n\t}}\n\tsurnames = {{ {LAST} }}\n\tcallsigns = {{ "Sher" "Baaz" "Garud" "Toofan" }}\n}}\n'
    for t in P), encoding='utf-8')
extra = {'japanese': 'ジャンムー・カシミール摂政評議会', 'english': 'Council of Regency of Jammu and Kashmir'}
for lang, k in (('japanese', 0), ('english', 1)):
    (MOD / f'localisation/{lang}/replace/bakasekai/BSM_princely_countries_l_{lang}.yml').write_text(f'l_{lang}:\n' + ''.join(
        f' {t}: "{v[k]}"\n {t}_DEF: "{v[k]}"\n {t}_ADJ: "{v[k]}"\n' for t, v in P.items()) + f' KAS_council_of_regency: "{extra[lang]}"\n', encoding='utf-8-sig')
print(len(P), 'countries;', {t: sum(o == t for o in ids.values()) for t in set(ids.values())}, at)
