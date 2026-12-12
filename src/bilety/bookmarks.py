"""Закладки (оглавление в панели PDF). usage: python3 bookmarks.py <key> <md> <in.pdf> <out.pdf>"""
import sys, re
import pymupdf as fitz
DIV = {'konst': (44, 124), 'crim': (25, 46), 'civ': None}
def main(key, md, src, dst):
    T = [(int(m.group(1)), m.group(2)) for m in (re.match(r'^# (\d+) \| (.*)', l.rstrip('\n')) for l in open(md, encoding='utf-8')) if m]
    d = fitz.open(src)
    names = d.resolve_names()
    toc = [[1, 'Оглавление', 1]]
    div = DIV[key]
    if div:
        a, b = div
        p1 = names[f't1']['page'] + 1; p2 = names[f't{a+1}']['page'] + 1
    for n, title in T:
        pg = names[f't{n}']['page'] + 1
        if div and n == 1: toc.append([1, f'Зимняя сессия (1–{a})', p1])
        if div and n == a + 1: toc.append([1, f'Весенняя сессия ({a+1}–{b})', p2])
        t = f'{n}. {title}'
        toc.append([2 if div else 1, t if len(t) < 120 else t[:117] + '…', pg])
    d.set_toc(toc)
    d.set_metadata({'title': {'konst': 'Билеты — Конституционное право', 'civ': 'Билеты — Гражданское право', 'crim': 'Билеты — Уголовное право'}[key], 'author': ''})
    d.save(dst, garbage=3, deflate=True)
    links = sum(len([l for l in p.get_links() if l.get('kind') in (fitz.LINK_GOTO, fitz.LINK_NAMED)]) for p in d)
    print(key, 'страниц', d.page_count, 'закладок', len(toc), 'ссылок оглавления', links, 'билетов', len(T))
if __name__ == '__main__':
    main(*sys.argv[1:5])
