"""Восстановить краткую разметку из краткого PDF (07.12). usage: python3 short2markup.py <civ|crim|konst>"""
import sys, re
import pymupdf as fitz
from pdf2markup import weights, page_lines, fmt, join_lines

def titles(key):
    T = {}
    for l in open(f'{key}.orig.md', encoding='utf-8'):
        m = re.match(r'^# (\d+) \| (.*)', l.rstrip('\n'))
        if m: T[int(m.group(1))] = m.group(2)
    return T

def main(key):
    two = key == 'konst'
    H2, BODY = (9.6, 8.7) if two else (10.99, 9.3)
    d = fitz.open(f'src/{key}_short.pdf'); W = weights(d)
    col = None
    tickets = []          # [n, [blocks]]  block = [kind, [lines]]
    cur = None; norms = None; NB = [0]; TB = [0]
    def newblock(kind):
        cur[1].append([kind, []]); return cur[1][-1]
    for p in d:
        L = [l for l in page_lines(p, W) if l['y0'] < 790]
        dr = p.get_drawings()
        bul = [g['rect'] for g in dr if g['rect'].width < 6 and g['rect'].height < 6]
        if cur is not None or True: TB[0] += len(bul)
        cols = [[l for l in L if l['x0'] < 300], [l for l in L if l['x0'] >= 300]] if two else [L]
        for ci, CL in enumerate(cols):
            CL.sort(key=lambda l: l['y0'])
            for l in CL:
                (w, sz, c) = l['segs'][0][0]
                if abs(sz - H2) < 0.06 and w == 700:
                    num = l['segs'][0][1].strip()
                    if re.fullmatch(r'\d{2,3}', num):
                        if col is None: col = c
                        cur = [int(num), []]; tickets.append(cur); norms = None
                    continue
                if cur is None: continue
                segs = l['segs']
                ni = next((i for i, (k, t) in enumerate(segs) if t.strip() == 'НОРМЫ'), None)
                if ni is None and norms is not None and sz < BODY - 0.5:
                    norms[1].append({'segs': segs}); continue
                body = segs if ni is None else segs[:ni]
                if ''.join(t for _, t in body).strip():
                    if abs(body[0][0][1] - BODY) > 0.06:
                        continue
                    x0 = l['x0'] - (0 if l['x0'] < 300 else 263.8 if two else 0)
                    if x0 <= 48:
                        first = body[0]
                        if first[0][0] == 700 and first[0][2] == col and first[1].strip().startswith('Суть'):
                            blk = newblock('P')
                        else:
                            blk = cur[1][-1]
                    else:
                        has = any(abs(b.y0 - (l['y0'] + 4)) < 5 and abs(b.x0 - (l['x0'] - 9.6)) < 6 for b in bul)
                        if has: NB[0] += 1
                        blk = newblock('U') if has else cur[1][-1]
                    blk[1].append({'segs': body})
                if ni is not None:
                    norms = newblock('N')
                    norms[1].append({'segs': segs[ni+1:]})
    T = titles(key)
    out = []
    for n, blocks in tickets:
        out.append(f'# {n:02d} | {T[n]}')
        for kind, lines in blocks:
            segs = join_lines(lines)
            txt = fmt(segs, col).strip()
            txt = re.sub(r'\s{2,}', ' ', txt)
            out.append({'P': 'P: ', 'U': '- ', 'N': 'N: '}[kind] + txt)
        out.append('')
    open(f'{key}_s.orig.md', 'w', encoding='utf-8').write('\n'.join(out))
    print(key, 'билетов', len(tickets), 'строк', len(out), 'пунктов', NB[0], 'кружков в PDF', TB[0])

if __name__ == '__main__':
    main(sys.argv[1])
