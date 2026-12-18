"""Применить правки к разметке: python3 apply.py civ  (читает civ.orig.md и adds_civ.py -> civ.md)
Операции (n — номер билета):
  (n, 'after',  якорь, строка)   — вставить строку после первой строки билета, содержащей якорь
  (n, 'before', якорь, строка)   — вставить перед
  (n, 'endP',   строка)          — вставить перед блоком терминов в конце (перед N:, выше подряд идущих коротких «P: **Термин** — …»)
  (n, 'beforeN', строка)         — прямо перед N:
  (n, 'sub',    старое, новое)   — заменить подстроку (ровно одно вхождение в билете)
  (n, 'norms',  старое, новое)   — то же, но только в строке N:
"""
import re, sys, importlib

def load(path):
    T = []; head = []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        m = re.match(r'^# (\d+) \| ', line)
        if m:
            T.append([int(m.group(1)), [line]])
        elif T:
            if line.strip(): T[-1][1].append(line)
        else:
            head.append(line)
    return T

def is_term(l):
    # короткое определение термина в конце билета: P: **Термин** — ...
    return bool(re.match(r'^P: \*\*[^*]{2,60}\*\* — ', l)) and len(l) < 260

def main(key):
    T = load(f'{key}.orig.md')
    by = {n: L for n, L in T}
    edits = importlib.import_module(f'adds_{key}').EDITS
    log = []
    for e in edits:
        n, op = e[0], e[1]
        L = by[n]
        if op in ('after', 'before'):
            anchor, new = e[2], e[3]
            idx = [i for i, l in enumerate(L) if anchor in l]
            assert idx, f'{key} {n}: якорь не найден: {anchor}'
            i = idx[0]
            L.insert(i + 1 if op == 'after' else i, new)
        elif op == 'endP':
            new = e[2]
            i = len(L) - 1
            assert L[i].startswith('N: '), f'{key} {n}: нет N:'
            j = i
            while j - 1 > 0 and is_term(L[j - 1]):
                j -= 1
            L.insert(j, new)
        elif op == 'del':
            idx = [i for i, l in enumerate(L) if e[2] in l]
            assert len(idx) == 1, f'{key} {n}: del: найдено {len(idx)}: {e[2]}'
            del L[idx[0]]
        elif op == 'beforeN':
            assert L[-1].startswith('N: ')
            L.insert(len(L) - 1, e[2])
        elif op in ('sub', 'norms'):
            old, new = e[2], e[3]
            idx = [i for i, l in enumerate(L) if old in l and (op == 'sub' or l.startswith('N: '))]
            cnt = sum(l.count(old) for i, l in enumerate(L) if i in idx)
            assert cnt == 1, f'{key} {n}: подстрока встречается {cnt} раз: {old}'
            L[idx[0]] = L[idx[0]].replace(old, new)
        else:
            raise ValueError(op)
        log.append((n, op))
    import os, glob
    for f in sorted(glob.glob(f'rw/{key}/*.md')):   # переписанные целиком билеты (вычитка 18.12)
        num = int(os.path.basename(f)[:2]); txt = [l for l in open(f, encoding='utf-8').read().split('\n') if l.strip()]
        assert txt[0].startswith('# %02d | ' % num) and txt[-1].startswith('N: '), f
        for k, (n, L) in enumerate(T):
            if n == num: T[k][1][:] = txt; log.append((n, 'rw'))
    out = []
    for n, L in T:
        out.append('\n'.join(L)); out.append('')
    open(f'{key}.md', 'w', encoding='utf-8').write('\n'.join(out))
    a = sum(len(l) for l in open(f'{key}.orig.md', encoding='utf-8'))
    b = sum(len(l) for l in open(f'{key}.md', encoding='utf-8'))
    print(key, 'правок', len(log), 'билетов затронуто', len({n for n, _ in log}), f'объём {a} -> {b} (+{(b-a)*100/a:.1f}%)')

if __name__ == '__main__':
    sys.path.insert(0, '.')
    main(sys.argv[1])
