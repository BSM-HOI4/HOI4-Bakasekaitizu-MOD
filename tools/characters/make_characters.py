"""Heads of state, commanders and politicians of leaders.txt and people.txt.  usage: python3 tools/characters/make_characters.py

Writes common/characters/BSM_people.txt, interface/bsm_people.gfx, the names in Japanese and English, images.md (the
portraits still to be made) and, between two marker lines at the end of history/countries/TAG - *.txt, the recruit lines.
Everything it writes is rebuilt from the tables on every run.  A portrait dropped into bakasekai/gfx/leaders/BSM as
KEY.dds (156x210), and KEY_small.dds (65x67) for an adviser or commander, replaces the stock one on the next run."""
import json, re, unicodedata, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parents[1] / 'bakasekai'
ART = MOD / 'gfx/leaders/BSM'
BEGIN, END = '# >>> tools/characters/make_characters.py', '# <<< tools/characters/make_characters.py'
GROUP = {}   # leader type -> ideology group
for f in (MOD / 'common/ideologies').glob('*.txt'):
    t = re.sub(r'#.*', '', f.read_text(encoding='utf-8-sig'))
    depth, stack = 0, []
    for m in re.finditer(r'([\w]+)\s*=\s*\{|\{|\}', t):
        if m[0] == '}':
            stack.pop()
        else:
            stack.append(m[1] or '')
            if len(stack) == 4 and stack[2] == 'types':
                GROUP[stack[3]] = stack[1]


def table(name):
    return [[c.strip() for c in l.split(' | ')] for l in (HERE / name).read_text(encoding='utf-8').splitlines() if l and l[0] != '#']


def pick(key, n):
    """A number from 1 to n that stays the same for the same person."""
    return zlib.crc32(key.encode()) % n + 1


def slug(s):
    s = s.translate(str.maketrans({'ł': 'l', 'Ł': 'L', 'ø': 'o', 'Ø': 'O', 'đ': 'd', 'Đ': 'D', 'ß': 'ss', 'æ': 'ae', 'Æ': 'Ae', 'ı': 'i', 'ð': 'd', 'þ': 'th', 'Þ': 'Th', 'ə': 'a', 'Ə': 'A'}))
    s = unicodedata.normalize('NFD', s.split(',')[0]).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')[:40].strip('_')


files = {}
for f in sorted((MOD / 'common/country_tags').glob('*.txt')):
    for m in re.finditer(r'^\s*(\w{3})\s*=\s*"([^"]+)"', f.read_text(encoding='utf-8-sig'), re.M):
        files[m[1]] = m[2]
hist = {f.name[:3]: f for f in sorted((MOD / 'history/countries').glob('*.txt'))}
owner = {}
for f in (MOD / 'history/states').glob('*.txt'):
    t = re.sub(r'#.*', '', f.read_text(encoding='utf-8-sig'))
    owner[re.search(r'\bid\s*=\s*(\d+)', t)[1]] = re.search(r'owner\s*=\s*(\w+)', t)[1]
INDIA = {'IND', 'HYD', 'MYE', 'KAS', 'TVC', 'RAJ'}


def region(tag):
    cap = re.search(r'^\s*capital\s*=\s*(\d+)', hist[tag].read_text(encoding='utf-8-sig'), re.M)
    if tag in INDIA or cap and owner.get(cap[1]) in INDIA:
        return 'india'
    f = MOD / 'common' / files.get(tag, '-')
    c = re.search(r'graphical_culture\s*=\s*(\w+?)_gfx', f.read_text(encoding='utf-8-sig')) if f.is_file() else None
    return {'african': 'africa', 'middle_eastern': 'arabia', 'southamerican': 'southamerica', 'asian': 'asia'}.get(c and c[1], 'europe')


CIVIL = dict(europe=16, asia=8, africa=8, arabia=8, southamerica=8, india=6)
ADVISER = dict(europe=('europe', 6), asia=('asia', 3), africa=('african', 3), arabia=('arab', 3), southamerica=('south_america', 3), india=('india', 2))
ARMY = dict(europe=('Europe', 5), asia=('Asia', 5), africa=('Africa', 3), arabia=('Arabia', 3), southamerica=('Europe', 5), india=('Asia', 5))
sprites, used, out, ja, en, recruits, images = [], set(), [], [], [], {}, []


def art(key, large, small):
    """Own portrait if the file is there, else the stock one."""
    for suffix in ('', '_small'):
        if (ART / f'{key}{suffix}.dds').exists():
            sprites.append(f'\tspriteType = {{\n\t\tname = "GFX_portrait_{key}{suffix}"\n\t\ttexturefile = "gfx/leaders/BSM/{key}{suffix}.dds"\n\t}}\n')
            if suffix:
                small = f'GFX_portrait_{key}_small'
            else:
                large = f'GFX_portrait_{key}'
    return large, small


def add(tag, jname, ename, sex, kind, portraits, roles, row):
    key = f'BSM_{tag}_{slug(ename)}'   # the prefix keeps clear of the base game's own keys
    while key in used:   # namesakes in one country
        key += '_2'
    used.add(key)
    out.append(f'\t{key} = {{\n\t\tname = {key}\n' + ('\t\tgender = female\n' if sex == 'f' else '') + f'\t\tportraits = {{\n{portraits(key)}\t\t}}\n{roles(key)}\t}}\n')
    ja.append(f' {key}:0 "{jname}"\n')
    en.append(f' {key}:0 "{ename}"\n')
    recruits.setdefault(tag, []).append(key)
    images.append(dict(key=key, tag=tag, kind=kind, ja=jname, en=ename, **row))


def leader_role(ideology):
    assert ideology in GROUP, ideology
    return f'\t\tcountry_leader = {{\n\t\t\tideology = {ideology}\n\t\t\ttraits = {{ }}\n\t\t\texpire = "1965.1.1.1"\n\t\t\tid = -1\n\t\t}}\n'


ruling, led = {}, set()
for tag, jname, ename, wd, years, ideology, sex, image in table('leaders.txt'):
    r = region(tag)
    ruling[tag] = GROUP[ideology]

    def portraits(key):
        n = pick(key, CIVIL[r])
        large, _ = art(key, f'GFX_portrait_generic_{r}_{"female" if sex == "f" else "male"}_{n:02d}', None)
        return f'\t\t\tcivilian = {{ large = {large} }}\n'
    add(tag, jname, ename, sex, '国家元首', portraits, lambda key: leader_role(ideology), dict(wd=wd, years=years, image=image))

for tag, role, jname, ename, wd, years, work, sex, links, image in table('people.txt'):
    r = region(tag)
    born, links = int(years[:4]), int(links)
    if role == 'pol':
        past = re.sub(r'[^,]*(?:persecut|victim|resist|anti-Nazi|survivor)[^,]*', '', work, flags=re.I)
        party = ('fascism_ideology' if re.search(r'Nazi|National Socialist|NSDAP|Schutzstaffel|\bSS\b|Sturmabteilung|Gestapo|Ustaš|Iron Guard|Arrow Cross', past)
                 else 'leninism' if re.search('Communist|Bolshevik', work) else 'fascism_ideology' if re.search('Fascist|Falange|Action Française', work)
                 else 'socialism' if re.search('Social|Labour', work) else 'liberalism')
        g = GROUP[party]
        trait = ('communist_revolutionary' if g == 'communism_ideology' else 'fascist_demagogue' if g == 'fascism_ideology' else 'financial_expert' if re.search('economist|banker', work)
                 else 'smooth_talking_charmer' if 'diplomat' in work else 'captain_of_industry' if re.search('business|entrepreneur|industrial', work)
                 else 'popular_figurehead' if links >= 40 else 'silent_workhorse')

        def portraits(key):
            n = pick(key, CIVIL[r])
            a, m = ADVISER[r]
            f = {'africa': 'africa', 'arabia': 'arab', 'southamerica': 'south_america', 'india': 'asia'}.get(r, r)
            large, small = art(key, f'GFX_portrait_generic_{r}_{"female" if sex == "f" else "male"}_{n:02d}',
                               f'GFX_idea_generic_political_advisor_female_{f}' if sex == 'f' else f'GFX_idea_generic_political_advisor_{a}_{pick(key, m)}')
            return f'\t\t\tcivilian = {{ large = {large} }}\n\t\t\tarmy = {{ small = {small} }}\n'

        def roles(key):
            # one leader for each group: a second one for the ruling group would compete with the head of state
            lead = ''
            if tag in ruling and g != ruling[tag] and (tag, g) not in led:
                led.add((tag, g))
                lead = leader_role(party)
            return (lead + f'\t\tadvisor = {{\n\t\t\tslot = political_advisor\n\t\t\tidea_token = {key}\n\t\t\tallowed = {{ original_tag = {tag} }}\n'
                    f'\t\t\ttraits = {{ {trait} }}\n\t\t\tcost = 100\n\t\t\tai_will_do = {{ factor = 1 }}\n\t\t}}\n')
        add(tag, jname, ename, sex, '政治家・顧問', portraits, roles, dict(wd=wd, years=years, image=image))
        continue
    navy = role == 'navy'

    def portraits(key):
        a, m = ARMY[r]
        g = f'GFX_Portrait_{a}_Generic_{"navy" if navy else "land"}_{pick(key, 3 if navy else m)}'
        large, small = art(key, g, g + '_small')
        return f'\t\t\t{"navy" if navy else "army"} = {{ large = {large} small = {small} }}\n'

    def roles(key):
        # skill from how widely the person is known (number of Wikipedia editions), the split from the name
        skill = 3 if links >= 45 else 2 if links >= 20 else 1
        if re.search(r'Schutzstaffel|\bSS\b|Gestapo|police|war criminal', work) and not re.search('general|marshal', work):
            skill = 1   # known for other things than leading troops
        stats = [skill] * 4
        stats[pick(key, 4) - 1] += 1
        names = ('attack_skill', 'defense_skill', 'maneuvering_skill', 'coordination_skill') if navy else ('attack_skill', 'defense_skill', 'planning_skill', 'logistics_skill')
        trait = ('old_guard_navy' if navy else 'old_guard') if born < 1878 else 'navy_career_officer' if navy else 'career_officer'
        return (f'\t\t{"navy_leader" if navy else "corps_commander"} = {{\n\t\t\ttraits = {{ {trait} }}\n\t\t\tskill = {skill}\n'
                + ''.join(f'\t\t\t{n} = {s}\n' for n, s in zip(names, stats)) + '\t\t}\n')
    add(tag, jname, ename, sex, '提督' if navy else '将軍', portraits, roles, dict(wd=wd, years=years, image=image))

(MOD / 'common/characters/BSM_people.txt').write_text('# 国家元首・将軍・提督・政治家（tools/characters/make_characters.py が生成。直接編集しない）\ncharacters = {\n' + ''.join(out) + '}\n', encoding='utf-8')
gfx = MOD / 'interface/bsm_people.gfx'
if sprites:
    gfx.write_text('# tools/characters/make_characters.py が生成\nspriteTypes = {\n' + ''.join(sprites) + '}\n', encoding='utf-8')
elif gfx.exists():
    gfx.unlink()
for lang, rows in (('japanese', ja), ('english', en)):
    (MOD / f'localisation/{lang}/bakasekai/bsm_people_l_{lang}.yml').write_text(f'l_{lang}:\n # tools/characters/make_characters.py が生成\n' + ''.join(rows), encoding='utf-8-sig')
for tag, f in hist.items():
    raw = f.read_bytes()
    text = raw.decode('utf-8-sig')
    new = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n?', '', text, flags=re.S)
    if tag in recruits:
        nl = '\r\n' if '\r\n' in new else '\n'
        new = new.rstrip('\r\n') + nl + nl + nl.join([BEGIN] + [f'recruit_character = {k}' for k in recruits[tag]] + [END]) + nl
    if new != text:
        f.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + new.encode())
json.dump(images, open(HERE / 'images.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'characters,', len(recruits), 'countries,', len(sprites), 'own portraits')
