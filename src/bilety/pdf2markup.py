"""Восстановить разметку (формат render.py) из PDF, собранного render.py.
usage: python3 pdf2markup.py src/civ_full.pdf civ.md
"""
import sys, re
import pymupdf as fitz

FL = fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_INHIBIT_SPACES | fitz.TEXT_PRESERVE_LIGATURES
RIGHT = 553.5

def weights(d):
    W = {}
    for x in range(1, d.xref_length()):
        o = d.xref_object(x, compressed=True)
        if '/Subtype/Type3' in o:
            m = re.search(r'/FontDescriptor (\d+) 0 R', o)
            w = re.search(r'/FontWeight (\d+)', d.xref_object(int(m.group(1)), compressed=True))
            W[x] = int(w.group(1))
    return W

def page_lines(p, W):
    out = []
    for bl in p.get_text('rawdict', flags=FL)['blocks']:
        for l in bl.get('lines', []):
            segs = []
            chars = []
            for s in l['spans']:
                mm = re.search(r'\((\d+) 0 R', s['font'])
                wt = W[int(mm.group(1))] if mm else (700 if 'Bold' in s['font'] else 400)
                k = (wt, round(s['size'], 2), s['color'])
                t = ''.join(c['c'] for c in s['chars'])
                chars += [(c['c'], c['bbox'][0], c['bbox'][2]) for c in s['chars']]
                if segs and segs[-1][0] == k:
                    segs[-1][1] += t
                else:
                    segs.append([k, t])
            if not ''.join(t for _, t in segs).strip():
                continue
            b = l['bbox']
            out.append({'x0': b[0], 'y0': b[1], 'x1': b[2], 'y1': b[3], 'segs': segs, 'chars': chars})
    out.sort(key=lambda l: (round(l['y0'], 0), l['x0']))
    return out

def first_word_w(line):
    cs = line['chars']
    i = 0
    while i < len(cs) and cs[i][0] == ' ':
        i += 1
    j = i
    while j < len(cs) and cs[j][0] != ' ':
        j += 1
    if j == i:
        return 0
    return cs[j - 1][2] - cs[i][1]

def fmt(segs, col):
    """segs: [(weight,size,color), text] -> markup inline"""
    res = []
    for (w, sz, c), t in segs:
        style = 'c' if (w == 700 and c == col) else ('b' if w == 700 else 'n')
        if res and res[-1][0] == style:
            res[-1][1] += t
        else:
            res.append([style, t])
    s = ''
    for style, t in res:
        if style == 'n':
            s += t
            continue
        lead = len(t) - len(t.lstrip(' '))
        trail = len(t) - len(t.rstrip(' '))
        core = t.strip(' ')
        if not core:
            s += t
            continue
        s += ' ' * lead + ('[[' + core + ']]' if style == 'c' else '**' + core + '**') + ' ' * trail
    return s

def join_lines(lines):
    segs = []
    for i, l in enumerate(lines):
        ls = [[k, t] for k, t in l['segs']]
        if i > 0 and segs:
            prev_k = segs[-1][0]
            nxt_k = ls[0][0]
            if segs[-1][1].endswith(' ') or ls[0][1].startswith(' ') or re.search(r'[^\s][-–]$', segs[-1][1]):
                pass
            elif prev_k == nxt_k:
                segs[-1][1] += ' '
            else:
                # пробел обычным начертанием
                base = (400, nxt_k[1], 0x1c1b1a)
                segs.append([base, ' '])
        for k, t in ls:
            if segs and segs[-1][0] == k:
                segs[-1][1] += t
            else:
                segs.append([k, t])
    return segs

def main(src, dst, flips=frozenset()):
    spots = []
    d = fitz.open(src)
    W = weights(d)
    md = []
    col = None
    started = False
    cur = None          # текущий блок: dict(kind, lines, page)
    table = None        # накопитель таблицы: list of rows (list of cells(list of lines))
    ncols_hint = None

    def flush():
        nonlocal cur
        if not cur:
            return
        k = cur['kind']
        segs = join_lines(cur['lines'])
        if k == 'h2':
            num = segs[0][1].strip()
            rest = ''.join(t for _, t in segs[1:]).strip()
            md.append('')
            md.append(f'# {num} | {rest}')
        elif k == 'lab':
            md.append('L: ' + ''.join(t for _, t in segs).strip())
        elif k == 'norms':
            txt = fmt([s for s in segs if not (s[0][1] == 7.39)], col).strip()
            md.append('N: ' + txt)
        elif k == 'p':
            md.append('P: ' + fmt(segs, col).strip())
        elif k == 'ol':
            m = re.match(r'^\s*(\d+)\.\s*$', segs[0][1])
            md.append(f'{m.group(1)}. ' + fmt(segs[1:], col).strip())
        elif k == 'ul':
            md.append('- ' + fmt(segs, col).strip())
        elif k == 'nest':
            md.append('  - ' + fmt(segs, col).strip())
        cur = None

    def flush_table():
        nonlocal table
        if table is None:
            return
        for row in table:
            cells = []
            for cell in row:
                cells.append(fmt(join_lines(cell), col).strip() if cell else '')
            md.append('T: ' + ' | '.join(cells))
        md.append('T/')
        table = None

    prev_line = None
    for pi, p in enumerate(d):
        lines = page_lines(p, W)
        dr = p.get_drawings()
        bullets = [g['rect'] for g in dr if g['rect'].width < 6 and g['rect'].height < 6]
        hthin = [g['rect'] for g in dr if g['rect'].height <= 1.2 and g['rect'].width > 10]
        vthin = [g['rect'] for g in dr if g['rect'].width <= 1.2 and g['rect'].height > 6]
        first_on_page = True
        i = 0
        while i < len(lines):
            l = lines[i]
            (w, sz, c) = l['segs'][0][0]
            if sz < 7 or l['y0'] > 790:      # колонтитул
                i += 1
                continue
            if not started:
                if abs(sz - 13.5) < 0.1:
                    started = True
                    col = c
                else:
                    i += 1
                    continue
            # ---- таблица
            if abs(sz - 8.6) < 0.05:
                flush()
                j = i
                while j < len(lines) and abs(lines[j]['segs'][0][0][1] - 8.6) < 0.05:
                    j += 1
                tl = lines[i:j]
                y0 = min(t['y0'] for t in tl) - 4
                y1 = max(t['y1'] for t in tl) + 4
                xs = sorted({round(r.x0, 0) for r in vthin if r.y1 > y0 and r.y0 < y1})
                # границы колонок: левый край каждой вертикальной линии
                bounds = []
                for x in xs:
                    if not bounds or x - bounds[-1] > 3:
                        bounds.append(x)
                ys = sorted({round(r.y0, 1) for r in hthin if y0 - 2 <= r.y0 <= y1 + 2 and r.width < 520 or (y0 - 2 <= r.y0 <= y1 + 2)})
                ncol = len(bounds) - 1
                rows = {}
                for t in tl:
                    ri = sum(1 for y in ys if y <= t['y0'] + 1)
                    ci = max(0, sum(1 for b in bounds if b <= t['x0'] + 0.5) - 1)
                    rows.setdefault(ri, [[] for _ in range(ncol)])
                    rows[ri][min(ci, ncol - 1)].append(t)
                part = [rows[k] for k in sorted(rows)]
                if table is None:
                    table = part
                elif first_on_page:
                    table += part
                else:
                    flush_table()
                    table = part
                prev_line = None
                first_on_page = False
                i = j
                continue
            if table is not None:
                flush_table()
            # ---- прочее
            kind = None
            if abs(sz - 13.5) < 0.1:
                kind = 'h2'
            elif abs(sz - 7.39) < 0.05 and w == 600:
                kind = 'lab'
            elif (abs(sz - 7.39) < 0.05 and w == 700) or abs(sz - 7.99) < 0.05:
                kind = 'norms'
            else:
                marker = (w >= 700 and c == col and re.match(r'^\s*\d+\.\s*$', l['segs'][0][1]) and len(l['segs']) > 1)
                if marker:
                    kind = 'ol'
                elif l['x0'] < 50:
                    kind = 'p'
                elif l['x0'] < 63:
                    kind = 'ul'
                else:
                    kind = 'nest'
            new = True
            if cur and prev_line is not None:
                gap = l['y0'] - prev_line['y0']
                same_kind = (cur['kind'] == kind) or (cur['kind'] == 'ol' and kind == 'ul' and not first_on_page)
                if kind in ('h2', 'lab', 'norms') and cur['kind'] == kind and not first_on_page and gap < 18.5 and kind != 'lab':
                    new = False
                elif kind == 'lab' and cur['kind'] == 'lab' and not first_on_page and gap < 11:
                    new = False
                elif kind in ('p', 'ul', 'nest') and not first_on_page:
                    if cur['kind'] in ('p', 'ul', 'nest', 'ol') and abs(gap - 13.5) < 0.6:
                        # продолжение блока, если отступ совпадает с отступом текста блока
                        if cur['kind'] == kind or (cur['kind'] == 'ol' and kind == 'ul'):
                            new = False
                elif kind in ('p', 'ul', 'nest') and first_on_page:
                    ck = cur['kind']
                    if (ck == kind or (ck == 'ol' and kind == 'ul')):
                        has_bullet = any(abs((b.y0 + b.y1) / 2 - (l['y0'] + 6.5)) < 4 and b.x1 < l['x0'] for b in bullets)
                        if not has_bullet:
                            need = prev_line['x1'] + 2.4 + first_word_w(l)
                            if need > RIGHT + 0.3:
                                ptxt = ''.join(t for _, t in prev_line['segs']).rstrip()
                                starts_bold = l['segs'][0][0][0] == 700
                                dec_new = bool(ptxt[-1:] in '.;:!?' and starts_bold)
                                spots.append(pi)
                                if pi in flips:
                                    dec_new = not dec_new
                                new = dec_new
            if kind in ('ul', 'nest') and not new and False:
                pass
            if new:
                flush()
                cur = {'kind': kind, 'lines': [l]}
            else:
                cur['lines'].append(l)
            prev_line = l
            first_on_page = False
            i += 1
    flush()
    flush_table()
    open(dst, 'w', encoding='utf-8').write('\n'.join(md).lstrip('\n') + '\n')
    return spots

if __name__ == '__main__':
    print(main(sys.argv[1], sys.argv[2]))
