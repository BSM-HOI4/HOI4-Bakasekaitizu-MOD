"""Add the new pieces of the European states wherever a script lists or hands over whole states.  usage: ... MOD_DIR [asia [FIRST_ID]]

Run once after split_states.py. Only these forms change; conditions on one state (controls_state = N and so on) still
mean the piece that keeps the old id, which holds the chief town:
  N = { add_core_of / add_claim_by / remove_... = X }      the same block for every piece
  add_state_core / add_state_claim / transfer_state ... = N   the same line for every piece
  state = N in an OR with other states                        the same line for every piece
  states = { .. N .. }, generator = { .. N .. }               the pieces join the list
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MOD = Path(sys.argv[1])
states = json.load(open(HERE / 'states.json'))
PIECES, last = {}, None
FROM = int(sys.argv[3]) if len(sys.argv) > 3 else 0         # 2085: only the pieces of split_history.py
if 'asia' in sys.argv[2:]:                                    # split_asia.py notes the old state of every piece
    for s in states:
        if s.get('old') and s['new'] and s['id'] >= FROM:
            PIECES.setdefault(s['old'], []).append(s['id'])
else:
    new = {s['ja']: s['id'] for s in states}
    for line in (HERE / 'europe_table.txt').read_text(encoding='utf-8').splitlines():
        i, ja = line.split(' | ')[:2]
        if i == '+':
            PIECES[last].append(new[ja])
        else:
            last = int(i)
            PIECES[last] = []
PIECES = {k: v for k, v in PIECES.items() if v}
SCOPED = {'add_core_of', 'remove_core_of', 'add_claim_by', 'remove_claim_by', 'transfer_state_to', 'set_state_owner_to',
          'set_state_controller_to', 'set_state_flag'}
LINES = {'add_state_core', 'remove_state_core', 'add_state_claim', 'remove_state_claim', 'set_state_owner',
         'set_state_controller', 'transfer_state'}
done, files = Counter(), []


def scan(t):
    """insertions [(position, text)] for one file"""
    tok = [(m[0], m.start(), m.end()) for m in re.finditer(r'#[^\n]*|"[^"\n]*"|[{}=<>]|[^\s{}=<>"#]+', t) if m[0][0] != '#']
    close, stack = {}, []
    for i, (w, _, _) in enumerate(tok):
        if w == '{':
            stack.append(i)
        elif w == '}' and stack:
            close[stack.pop()] = i
    out = []

    def again(a, b, num_at, sid, kind, have=()):
        """repeat text a..b once per piece, on lines of its own"""
        start = t.rfind('\n', 0, a) + 1
        pad = t[start:a]
        sep = ('\r\n' if '\r\n' in t else '\n') + pad if not pad.strip() else ' '
        s = t[a:b]
        assert '#' not in s, s
        k = num_at - a
        out.append((b, ''.join(sep + s[:k] + str(q) + s[k + len(str(sid)):] for q in PIECES[sid] if str(q) not in have)))
        done[kind] += 1

    ctx = []
    for i, (w, a, b) in enumerate(tok):
        if w == '{':
            ctx.append((tok[i - 2][0] if i > 1 and tok[i - 1][0] == '=' else '', i))
        elif w == '}' and ctx:
            ctx.pop()
        if not w.isdigit() or int(w) not in PIECES:
            continue
        n, nxt = int(w), tok[i + 1][0] if i + 1 < len(tok) else ''
        if nxt == '=' and i + 2 < len(tok) and tok[i + 2][0] == '{' and i + 2 in close:
            body = tok[i + 3:close[i + 2]]
            keys = {body[j][0] for j in range(len(body) - 1) if body[j + 1][0] == '='}
            if keys and keys <= SCOPED and keys != {'set_state_flag'} and len(body) == 3 * len([x for x in body if x[0] == '=']):
                end = tok[close[i + 2]][2]
                if '#' not in t[a:end]:
                    again(a, end, a, n, 'scope')
        elif i > 1 and tok[i - 1][0] == '=':
            key = tok[i - 2][0]
            if key in LINES:
                again(tok[i - 2][1], b, a, n, key)
            elif key == 'state' and ctx and ctx[-1][0].upper() in ('OR', 'NOT'):
                o = ctx[-1][1]
                inside = [tok[j][0] for j in range(o, close.get(o, o))]
                if sum(x == 'state' and inside[k + 1:k + 2] == ['='] for k, x in enumerate(inside)) > 1:
                    again(tok[i - 2][1], b, a, n, 'state in a list', inside)
        elif ctx and ctx[-1][0] in ('states', 'generator'):
            out.append((b, ''.join(f' {q}' for q in PIECES[n])))
            done[ctx[-1][0]] += 1
    return out


for d in ('common', 'events'):
    for f in sorted((MOD / d).rglob('*.txt')):
        if 'names' in f.parts:
            continue
        raw = f.read_bytes()
        try:
            t = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        ins = scan(t)
        if ins:
            for pos, s in sorted(ins, reverse=True):
                t = t[:pos] + s + t[pos:]
            f.write_bytes(t.encode())
            files.append((f.name, len(ins)))
print(dict(done))
print(len(files), 'files:', files)
