"""Point existing scripts at the split states.  usage: update_refs.py MOD_DIR  (run once, after split_states.py)

Lists of states get the new pieces next to the old id; lines that mean one city get the state that now holds the city.
Every edit names how many lines it must hit, so a changed file stops the script instead of being half edited.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hre_table import rows  # noqa: E402

MOD = Path(sys.argv[1])
states = json.load(open(Path(__file__).resolve().parent / 'states.json'))
ID = {s['ja']: s['id'] for s in states}
PIECES, last = defaultdict(list), None                       # old id -> new ids (table order: pieces follow their old state)
for r in rows():
    last = r['id'] or last
    if r['id'] is None:
        PIECES[last].append(ID[r['ja']])
SOUTH = [ID[k] for k in ('京畿道', '忠清北道', '忠清南道', '全羅北道', '全羅南道', '慶尚北道', '慶尚南道', '江原道')]
NORTH = [ID[k] for k in ('平安南道', '平安北道', '黄海道', '咸鏡南道', '咸鏡北道')]
KOR = {525: SOUTH, 527: NORTH}


def edit(name, jobs):
    f = MOD / name
    t = f.read_bytes().decode('utf-8')
    for pat, rep, n in jobs:
        t, k = re.subn(pat, rep, t, flags=re.M)
        assert k == n, (name, pat, k, n)
    f.write_bytes(t.encode())


def more(key, old, new, n):
    """after every live line 'key = old' add the same line for each new state"""
    return (rf'^([ \t]*){key} = {old}\b[^\r\n]*(\r?\n)',
            lambda m: m[0] + ''.join(f'{m[1]}{key} = {i}{m[2]}' for i in new), n)


names = lambda *a: [ID[k] for k in a]  # noqa: E731
yalta = (MOD / 'common/peace_conference/ai_peace/yalta.txt').read_text(encoding='utf-8')
edit('common/peace_conference/ai_peace/yalta.txt',
     [more('state', s, PIECES[s], len(re.findall(rf'(?m)^[ \t]*state = {s}\b', yalta))) for s in sorted(PIECES)
      if re.search(rf'(?m)^[ \t]*state = {s}\b', yalta)])
for name, hits in (('SOV', {527: 1, 525: 1}), ('USA', {525: 2, 527: 1})):
    edit(f'common/peace_conference/ai_peace/{name}.txt',
         [(rf'^([ \t]*)state = {s}\b[^\r\n]*(\r?\n)',
           lambda m, s=s: f'{m[1]}OR = {{{m[2]}' + ''.join(f'{m[1]}    state = {i}{m[2]}' for i in KOR[s]) + f'{m[1]}}}{m[2]}', n)
          for s, n in hits.items()])
edit('common/scripted_triggers/00_scripted_triggers.txt', [
    (r'^([ \t]*)state = 58(\r?\n)', lambda m: m[0] + ''.join(f'{m[1]}state = {i}{m[2]}' for i in names('シュレースヴィヒ', 'リューベック')), 1),
    (r'^([ \t]*)state = 58 # Holstein(\r?\n)', lambda m: m[0] + f"{m[1]}state = {ID['シュレースヴィヒ']} # Schleswig{m[2]}", 2),
    more('state', 61, names('ギュストロウ'), 2),
    more('state', 63, names('ケスリン', 'シュトルプ'), 1),
    more('state', 39, names('トリエント'), 1),
    more('state', 151, names('グラウビュンデン', 'ティチーノ', 'ヴァレー'), 1),
    more('state', 153, names('フォアアールベルク'), 1),
    more('state', 152, names('上シュタイアーマルク', 'ケルンテン', 'オーバーケルンテン', 'ザルツブルク'), 1),
    more('state', 4, names('シュタイアーマルク'), 1)])
edit('common/scripted_triggers/SOV_scripted_triggers.txt', [
    (r'state = 55(?=\s+#FRANKFURT)', f"state = {ID['フランクフルト']}", 1),
    (r'state = 58(?=\s+#HAMBURG)', f"state = {ID['ハンブルク']}", 1)])
edit('common/scripted_triggers/SWI_scripted_triggers.txt', [more('state', 3, PIECES[3], 1), more('state', 151, PIECES[151], 1)])
both = SOUTH[1:] + NORTH[1:]
edit('common/decisions/JAP.txt', [more('has_full_control_of_state', 527, both, 1)])
edit('common/national_focus/uk.txt', [more('has_full_control_of_state', 525, both, 1)])
edit('common/national_focus/china_communist.txt', [more('owns_state', 527, both, 2)])
edit('common/national_focus/china_shared.txt', [
    (rf'generator = \{{ {s} \}}', f"generator = {{ {' '.join(map(str, KOR[s]))} }}", 2) for s in KOR])
edit('common/operations/LaR_FRA_operations.txt', [
    (r'states = \{ 42 51 55 50 \}', 'states = { ' + ' '.join(str(i) for s in (42, 51, 55, 50) for i in [s] + PIECES[s]) + ' }', 1)])
edit('common/scripted_effects/POL_scripted_effects.txt', [
    (rf'^([ \t]*){s} = \{{ add_core_of = ROOT \}}(\r?\n)',
     lambda m, s=s: m[0] + ''.join(f'{m[1]}{i} = {{ add_core_of = ROOT }}{m[2]}' for i in PIECES[s]), 1) for s in (66, 67)])
print('updated', len(ID), 'names; pieces of', sorted(PIECES))
