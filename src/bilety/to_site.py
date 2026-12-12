"""Разметка билетов (civ.md, crim.md, konst.md) -> формат сайта (src/tickets.json и JSON #tickets в src/index.src.html)."""
import re, json, sys
REPO = '/home/claude/konspekty/'
MAP = {'konst': ('konst', 'const'), 'crim': ('ugol', 'crim'), 'civ': ('grazh', 'civil')}

def inl(t):
    t = re.sub(r'\[\[(.+?)\]\]', r'**\1**', t)
    return t

def conv(lines):
    out = []; tab = None; prev = None
    def sep(kind):
        nonlocal prev
        if out and not (kind == prev and kind in ('ul', 'ol', 'nest') or (kind == 'nest' and prev in ('ul', 'nest')) or (kind == 'ul' and prev == 'nest')):
            out.append('')
        prev = kind
    for b in lines:
        if b.startswith('T:'):
            cells = [inl(c.strip()) for c in b[2:].split(' | ')]
            if tab is None:
                sep('tab'); tab = True
                out.append('| ' + ' | '.join(('**' + c + '**') if c else ' ' for c in cells) + ' |')
                out.append('|' + '---|' * len(cells))
            else:
                out.append('| ' + ' | '.join(c.replace('|', '\\|') if c else ' ' for c in cells) + ' |')
            continue
        if b.startswith('T/'):
            tab = None; continue
        if b.startswith('  - '):
            sep('nest'); out.append('  - ' + inl(b[4:])); continue
        if b.startswith('- '):
            sep('ul'); out.append('- ' + inl(b[2:])); continue
        m = re.match(r'^(\d+)\. (.*)$', b)
        if m:
            sep('ol'); out.append(f'{m.group(1)}. ' + inl(m.group(2))); continue
        if b.startswith('P: '):
            sep('p'); out.append(inl(b[3:]))
        elif b.startswith('L: '):
            sep('h'); out.append('### ' + inl(b[3:]))
        elif b.startswith('N: '):
            sep('n'); out.append('**Нормы:** ' + inl(b[3:]))
        else:
            raise ValueError(b)
    return '\n'.join(out)

def load(key):
    T = []
    for l in open(f'/home/claude/bil3/{key}.md', encoding='utf-8'):
        l = l.rstrip('\n')
        m = re.match(r'^# (\d+) \| (.*)$', l)
        if m: T.append([int(m.group(1)), m.group(2), []])
        elif l.strip(): T[-1][2].append(l)
    return [[n, q, conv(b)] for n, q, b in T]

def main():
    tj = json.load(open(REPO + 'src/tickets.json', encoding='utf-8'))
    src = open(REPO + 'src/index.src.html', encoding='utf-8').read()
    m = re.search(r'(<script type="application/json" id="tickets">)(.*?)(</script>)', src, re.S)
    emb = json.loads(m.group(2).replace('<\\/', '</'))
    for key, (jk, ek) in MAP.items():
        T = load(key)
        old = {x['n']: x['q'] for x in tj[jk]}
        diff = [n for n, q, a in T if old.get(n) != q]
        assert len(T) == len(tj[jk]), (key, len(T), len(tj[jk]))
        print(key, 'билетов', len(T), 'заголовки отличаются:', diff[:8], 'объём было', sum(len(x['a']) for x in tj[jk]), 'стало', sum(len(a) for _, _, a in T))
        tj[jk] = [{'n': n, 'q': old.get(n, q), 'a': a} for n, q, a in T]
        emb[ek] = [[n, old.get(n, q), a] for n, q, a in T]
    json.dump(tj, open(REPO + 'src/tickets.json', 'w', encoding='utf-8'), ensure_ascii=False)
    new = json.dumps(emb, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    src = src[:m.start(2)] + new + src[m.end(2):]
    open(REPO + 'src/index.src.html', 'w', encoding='utf-8').write(src)
    print('записано')

if __name__ == '__main__':
    main()
