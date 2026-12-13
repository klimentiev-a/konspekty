"""markup (.md) -> HTML -> PDF via headless Chrome (playwright).
usage: python3 render.py <konst|civ|crim> <src.md> <out.pdf> [short]
"""
import re, sys, html, asyncio
from playwright.async_api import async_playwright

SUBJ = {
    'konst': ('Конституционное право', '124 билета · кратко и по делу · зимняя сессия — билеты 1–44', 44),
    'civ': ('Гражданское право', '50 билетов · кратко и по делу', None),
    'crim': ('Уголовное право', '46 билетов · кратко и по делу', 25),
}
SUBJ_SHORT = {
    'konst': ('Конституционное право', '124 билета · кратко для повторения · зимняя сессия — билеты 1–44', 44),
    'civ': ('Гражданское право', '50 билетов · кратко для повторения', None),
    'crim': ('Уголовное право', '46 билетов · кратко для повторения · зимняя сессия — билеты 1–25', 25),
}

CSS = r"""
@page { size: A4; margin: 45.75pt 42.42pt 52.5pt 42.75pt; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: 'Inter'; font-size: 9.3pt; line-height: 13.5pt; color: #1c1b1a;
       font-feature-settings: "kern" 1; }
b, strong { font-weight: 700; }
.kick { font-size: 7.99pt; font-weight: 600; color: #b4532a; letter-spacing: .28em; line-height: 10.5pt; }
h1 { font-size: 26pt; font-weight: 700; line-height: 31pt; margin: 9pt 0 0; letter-spacing: -.02em; }
.sub { font-size: 9pt; color: #787878; margin: 6.5pt 0 0; line-height: 12pt; }
.toc { border-top: .75pt solid #ddd; margin-top: 14.5pt; padding-top: 7.75pt; column-count: 2; column-gap: 19.1pt;
       font-size: 8.6pt; line-height: 11.625pt; }
.toc a.ti { color: inherit; text-decoration: none; }
.toc div, .toc a.ti { display: flex; break-inside: avoid; margin: 0 0 3.375pt; }
.toc i { font-style: normal; font-weight: 700; color: #c8402f; flex: 0 0 18.75pt; }
.toc .div { display: block; border-top: .75pt solid #c8402f; margin: 7pt 0 6pt; padding-top: 4.5pt; text-align: center;
            font-size: 7.6pt; font-weight: 700; color: #c8402f; letter-spacing: .22em; line-height: 10pt; }
.title-page { margin-bottom: 20pt; }
h2 { font-size: 13.5pt; line-height: 17.25pt; font-weight: 700; margin: 13.7pt 0 0; padding-bottom: 5.5pt;
     border-bottom: .75pt solid #ddd; break-after: avoid; letter-spacing: -.005em; }
h2 .n { color: #c8402f; margin-right: 1pt; }
.hd { break-inside: avoid; }
.hd > p:last-child { margin-bottom: 3.75pt; }
p { margin: 0 0 3.75pt; }
h2 + p { margin-top: 6.3pt; }
.lab { font-size: 7.39pt; font-weight: 600; color: #b4532a; letter-spacing: .2em; line-height: 10pt;
       margin: 8.45pt 0 2.65pt; break-after: avoid; text-transform: uppercase; }
.c { color: #b4532a; font-weight: 700; }
ol, ul { margin: 0 0 2.25pt; padding: 0 0 0 13.5pt; }
li { margin: 0 0 1.875pt; }
ul { list-style: none; }
ul li { position: relative; }
ul li::before { content: ''; position: absolute; left: -11.25pt; top: 5.25pt; width: 3pt; height: 3pt; border-radius: 50%; background: #1c1b1a; }
ul.nest { margin: 1.875pt 0 0; padding-left: 13.5pt; }
ul.nest li::before { background: none; border: .75pt solid #1c1b1a; width: 3.75pt; height: 3.75pt; top: 4.9pt; }
ol li::marker { font-variant-numeric: normal; }
ol { padding-left: 13.5pt; }
.norms { border-top: .75pt solid #ddd; margin-top: 4.55pt; padding-top: 5.6pt; font-size: 7.99pt; line-height: 11pt; color: #555; }
.norms b { font-size: 7.39pt; font-weight: 700; color: #b4532a; letter-spacing: .2em; margin-right: 4pt; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 6pt; font-size: 8.6pt; line-height: 11.25pt; }
td, th { border: .75pt solid #ddd; padding: 2.9pt 4.5pt 3pt; vertical-align: top; text-align: left; }
th { background: #f6f1ec; font-weight: 900; }
tr { break-inside: avoid; }

.toc i { color: var(--c); }
.kick { color: var(--c); }
.toc .div { color: var(--c); border-top-color: var(--c); }
h1 { color: #1c1b1a; }
h2 { background: var(--t); border-left: 3pt solid var(--c); border-bottom: none; border-radius: 0 4pt 4pt 0;
     padding: 4pt 7pt 4.5pt 8pt; }
h2 .n { color: var(--c); }
.t .lab, .t .c, .t .norms b { color: var(--c); }
.t ul li::before { background: var(--c); }
.t ul.nest li::before { background: none; border-color: var(--c); }
.t ol li::marker { color: var(--c); font-weight: 700; }
.t .norms { border-top-color: var(--b); }
.sess { margin: 15pt 0 2pt; text-align: center; font-size: 8.2pt; line-height: 11pt; font-weight: 700; letter-spacing: .2em;
        color: var(--c); break-inside: avoid; break-after: avoid; }
.sess .ln { height: 1.5pt; background: var(--c); border-radius: 1pt; margin: 4.5pt 0; }
.sess small { font-size: 7.4pt; font-weight: 600; letter-spacing: .12em; opacity: .85; }

.short h2 { font-size: 10.99pt; line-height: 13.75pt; margin: 7.7pt 0 0; padding: 3.4pt 7pt 3.9pt 8pt; }
.short h2 + p { margin-top: 4.8pt; }
.short p { margin: 0 0 3.75pt; }
.short ul { margin: 0; }
.short li { margin: 0 0 .75pt; }
.short .norms { margin-top: 1.8pt; padding-top: 3.6pt; line-height: 10.5pt; }
.short li, .short p, .short .norms { break-inside: avoid; }
.short .norms { break-before: avoid; }
.short .title-page { margin-bottom: 12pt; }
.short .toc { column-count: 1; }
/* краткие: без крупного оформления и строки норм (Артём 13.12: «бесполезное большое оформление, ссылки на нормы… суть повторить быстро») */
.short .norms { display: none; }
.short h2 { font-size: 10pt; line-height: 12.5pt; margin: 7pt 0 0; padding: 0 0 1.5pt; background: none; border: 0; border-bottom: .5pt solid #ddd; border-radius: 0; }
.short h2 + p { margin-top: 2.5pt; }
.short p { margin: 0 0 2pt; }
.short li { margin: 0 0 .5pt; }
.cols .tick { column-count: 2; column-gap: 17.2pt; font-size: 8.7pt; line-height: 12pt; }
.cols h2 { font-size: 9.6pt; line-height: 12pt; margin: 0 0 0; padding: 2.6pt 6pt 3pt 7pt; }
.cols section.t { margin: 0 0 5pt; }
.cols h2 + p { margin-top: 3.1pt; }
.cols p { margin: 0 0 2.8pt; }
.cols ul { padding-left: 10pt; }
.cols ul li::before { left: -8.5pt; top: 4.5pt; }
.cols li { margin: 0 0 .7pt; }
.cols .nin { font-size: 7.39pt; color: #666; white-space: normal; margin-left: 5pt; }
.cols .nin b { font-size: 6.79pt; font-weight: 700; color: var(--c); letter-spacing: .2em; margin-right: 3.5pt; }
.cols .sess { column-span: all; margin: 4pt 0 12pt; }
.t th { background: var(--t); }
.t td, .t th { border-color: var(--b); }
"""

FOOT = """<div style="width:100%;text-align:center;font-family:Inter;font-size:7px;color:#444;letter-spacing:.25em;
margin-bottom:14.5px">{name} · <span class="pageNumber"></span></div>"""

SUBJ_COL = {
    'konst': ('#b4532a', 45),
    'civ':   ('oklch(0.53 0.12 150)', 150),
    'crim':  ('oklch(0.50 0.12 255)', 255),
}
CUR = ['konst']

def tcol(n=None):
    c, h = SUBJ_COL[CUR[0]]
    return f'--c: {c}; --t: oklch(0.975 0.015 {h}); --b: oklch(0.89 0.035 {h});'

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\[\[(.+?)\]\]', r'<span class="c">\1</span>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return t

def parse(path):
    tickets = []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('==='):
            continue
        m = re.match(r'^# (\d+) \| (.*)$', line)
        if m:
            tickets.append({'n': m.group(1), 'title': m.group(2), 'b': []})
            continue
        tickets[-1]['b'].append(line)
    return tickets

def body_html(blocks, nin=False):
    out = []
    lst = None
    tab = None
    def close():
        nonlocal lst
        if lst:
            out.append(f'</{lst}>'); lst = None
    for b in blocks:
        if b.startswith('T:'):
            close()
            cells = [c.strip() for c in b[2:].split(' | ')]
            if tab is None:
                tab = []
            tab.append(cells); continue
        if b.startswith('T/'):
            ncol = max(len(r) for r in tab)
            h = ['<table>']
            for i, r in enumerate(tab):
                tag = 'th' if i == 0 else 'td'
                h.append('<tr>' + ''.join(f'<{tag}>{inline(c)}</{tag}>' for c in r + [''] * (ncol - len(r))) + '</tr>')
            h.append('</table>'); out.append(''.join(h)); tab = None; continue
        if b.startswith('  - '):
            item = f'<li>{inline(b[4:])}</li>'
            if out[-1].endswith('</ul></li>'):
                out[-1] = out[-1][:-len('</ul></li>')] + item + '</ul></li>'
            else:
                out[-1] = out[-1][:-len('</li>')] + '<ul class="nest">' + item + '</ul></li>'
            continue
        if b.startswith('- '):
            if lst != 'ul': close(); out.append('<ul>'); lst = 'ul'
            out.append(f'<li>{inline(b[2:])}</li>'); continue
        m = re.match(r'^(\d+)\. (.*)$', b)
        if m:
            if lst != 'ol':
                close(); out.append(f'<ol start="{m.group(1)}">' if m.group(1) != '1' else '<ol>'); lst = 'ol'
            out.append(f'<li>{inline(m.group(2))}</li>'); continue
        close()
        if b.startswith('P: '):
            out.append(f'<p>{inline(b[3:])}</p>')
        elif b.startswith('L: '):
            out.append(f'<div class="lab">{inline(b[3:])}</div>')
        elif b.startswith('N: '):
            if nin:
                span = f' <span class="nin"><b>НОРМЫ</b>{inline(b[3:])}</span>'
                tail = '</li>\n</ul>' if out and out[-1] == '</ul>' else None
                if out and out[-1] == '</ul>':
                    out[-2] = out[-2][:-len('</li>')] + span + '</li>'
                elif out and out[-1].endswith('</p>'):
                    out[-1] = out[-1][:-len('</p>')] + span + '</p>'
                else:
                    out.append(f'<p>{span}</p>')
            else:
                out.append(f'<div class="norms"><b>НОРМЫ</b>{inline(b[3:])}</div>')
        else:
            raise ValueError('bad line: ' + b)
    close()
    return '\n'.join(out)

SESS = {'konst': (44, 124), 'crim': (25, 46)}

def sess_html(key):
    a, b = SESS[key]
    return (f'<div class="sess" style="{tcol()}"><div>↑ ЗИМНЯЯ СЕССИЯ <small>· билеты 1–{a}</small></div><div class="ln"></div>'
            f'<div>ВЕСЕННЯЯ СЕССИЯ <small>· билеты {a+1}–{b}</small> ↓</div></div>')

def build(key, src, short=False):
    name, sub, div = (SUBJ_SHORT if short else SUBJ)[key]
    CUR[0] = key
    cols = False  # Артём 13.12: никаких двух столбцов
    T = parse(src)
    toc = []
    for t in T:
        toc.append(f'<a class="ti" style="{tcol(t["n"])}" href="#t{int(t["n"])}"><i>{int(t["n"])}</i><span>{inline(t["title"])}</span></a>')
        if div and int(t['n']) == div:
            toc.append('<div class="div">↑ ЗИМНЯЯ СЕССИЯ · ВЕСЕННЯЯ СЕССИЯ ↓</div>')
    cls = ('short cols' if cols else 'short') if short else ''
    parts = [f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{CSS}</style></head><body class="{cls}" style="{tcol()}">',
             f'<div class="title-page"><div class="kick">БИЛЕТЫ К ЭКЗАМЕНУ</div><h1>{name}</h1><div class="sub">{sub}</div>',
             '<div class="toc">' + ''.join(toc) + '</div></div>']
    if cols: parts.append('<div class="tick">')
    for t in T:
        bh = body_html(t["b"], nin=cols)
        first, _, rest = bh.partition('\n')
        parts.append(f'<section class="t" id="t{int(t["n"])}" style="{tcol(t["n"])}"><div class="hd"><h2><span class="n">{t["n"]}</span> {inline(t["title"])}</h2>\n{first}</div>\n{rest}</section>')
        if div and int(t['n']) == div:
            if cols: parts.append('</div>' + sess_html(key).replace('class="sess"', 'class="sess" data-x="1"') + '<div class="tick">')
            else: parts.append(sess_html(key))
    if cols: parts.append('</div>')
    parts.append('</body></html>')
    return ''.join(parts), name + (' · кратко' if short else '')

async def to_pdf(htmlstr, name, out):
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        pg = await br.new_page()
        await pg.set_content(htmlstr, wait_until='networkidle')
        await pg.pdf(path=out, format='A4', print_background=True, prefer_css_page_size=True,
                     display_header_footer=True, header_template='<span></span>',
                     footer_template=FOOT.format(name=name))
        await br.close()

if __name__ == '__main__':
    key, src, out = sys.argv[1:4]
    h, name = build(key, src, short=len(sys.argv) > 4 and sys.argv[4] == 'short')
    open(out.replace('.pdf', '.html'), 'w').write(h)
    asyncio.run(to_pdf(h, name, out))
    print('ok', out)
