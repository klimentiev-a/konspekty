"""Краткие билеты ~30% полных: дополняет *_s.md пунктами из полной версии (текст полной, без новых формулировок).
python3 expand_s.py civ  -> civ_s2.md"""
import re, sys
from apply import load
key = sys.argv[1]; RATIO = float(sys.argv[2]) if len(sys.argv) > 2 else .30
full = dict(load(f'{key}.md')); short = load(f'{key}_s.md')
W = lambda s: {w[:5] for w in re.findall(r'[а-яёa-z]{4,}', s.lower())}
def clean(l):
    l = re.sub(r'^(P|L): ', '', l); l = re.sub(r'\[\[[^\]]*\]\]\s*', '', l)
    return l.strip()
ABBR = {'п','ст','ч','гл','абз','т','др','руб','г','им','ред','св','пп','см','вв','тыс','млн','млрд','ок','е','д','н','ш'}
def trim(s, n=240):
    if len(s) <= n: return s
    cuts = []
    for m in re.finditer(r'[.;] ', s[:n]):
        c = m.start(); w = re.findall(r'[А-Яа-яёA-Za-z]+$', s[:c])
        if s[c] == '.' and w and (w[0].lower() in ABBR or len(w[0]) == 1): continue
        if c > 80 and s[:c].count('(') == s[:c].count(')'): cuts.append(c)
    return s[:cuts[-1]].rstrip(';,. ') if cuts else None
def body(L): return sum(len(clean(l)) for l in L[1:] if not l.startswith('N: '))
out = []; stat = []
for n, S in short:
    F = full.get(n, [])
    cands = []; i = 1; head = None; first = True
    for l in F[1:]:
        if l.startswith('N: '): continue
        if l.startswith('L: '): head = clean(l).capitalize(); continue
        if l.startswith('T/'): continue
        if l.startswith('T: '):
            c = [x.strip() for x in l[3:].split('|')]
            if c[0] in ('Основание', 'Вид', 'Признак', 'Критерий') or len(c) < 2: continue
            txt = f'**{c[0]}** — ' + '; '.join(c[1:])
        else:
            txt = clean(re.sub(r'^\d+\. |^- ', '', l))
            if first and l.startswith('P: [['): first = False; continue
        first = False
        txt = txt.rstrip(';, ')
        if len(txt) < 60 or re.match(r'(по|при|если|в том числе|либо|или|а также|кроме|за исключением)\b', txt) or txt.startswith('**Практика'): continue
        bt = re.match(r'\*\*([^*]+)\*\*', txt)
        if bt and bt.group(1).lower().strip(' :') in ' '.join(S).lower(): continue
        t = trim(txt)
        if t: cands.append(t + ('' if t.endswith(('.', ')')) else '.'))
    have = W(' '.join(S)); target = RATIO * body(F); cur = body(S)
    add = []
    scored = sorted(range(len(cands)), key=lambda k: -len(W(cands[k]) - have) / (len(W(cands[k])) or 1))
    for k in scored:
        if cur >= target: break
        c = cands[k]; nw = W(c) - have
        if len(nw) < 3 or len(nw) / (len(W(c)) or 1) < .45: continue
        add.append(k); have |= W(c); cur += len(c)
    S2 = [l for l in S if not l.startswith('N: ')]
    S2 += ['- ' + cands[k] for k in sorted(add)]
    S2 += [l for l in S if l.startswith('N: ')]
    out.append('\n'.join(S2)); stat.append((n, body(S), cur, body(F)))
open(f'{key}_s2.md', 'w').write('\n\n'.join(out) + '\n')
a = sum(s[1] for s in stat); b = sum(s[2] for s in stat); c = sum(s[3] for s in stat)
print(key, 'было', a, 'стало', b, 'полный', c, f'{b/c:.0%}')
