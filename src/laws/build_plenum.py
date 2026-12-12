#!/usr/bin/env python3
"""Пункты постановления Пленума ВС РФ от 23.06.2015 № 25 для окошка в «Учёбе»: laws/plenum25.json.
Полный текст берётся с sudact.ru (одна страница). Из песочницы Claude сайт закрыт — работает в GitHub Actions (laws.yml).
Уже имеющиеся пункты не трогает. Новые добавляет, только если разобранный текст совпал с имеющимися пунктами
(они сверены вручную 04.12.2026): иначе ничего не пишет и объясняет причину в логе.
Запуск: python3 src/laws/build_plenum.py"""
import json, re, os, sys, html, time, difflib, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, 'laws', 'plenum25.json')
URLS = ['https://sudact.ru/law/postanovlenie-plenuma-verkhovnogo-suda-rf-ot-23062015/']
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
      'Accept-Language': 'ru,en;q=0.8'}
LAST = 133  # пунктов в постановлении


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            print('  retry', url, e, file=sys.stderr)
            time.sleep(4 + 4 * i)
    return ''


def lines_of(page):
    page = re.sub(r'(?is)<(script|style|noscript)[^>]*>.*?</\1>', ' ', page)
    page = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>|</tr>', '\n', page)
    page = re.sub(r'<[^>]+>', '', page)
    page = html.unescape(page).replace('\xa0', ' ')
    out = []
    for l in page.split('\n'):
        l = re.sub(r'[ \t\r]+', ' ', l).strip()
        if l:
            out.append(l)
    return out


def parse(lines):
    """{номер: текст с абзацами через пустую строку}. Пункт начинается строкой «N. …», номера идут подряд."""
    res = {}; cur = 0; buf = None
    for i, l in enumerate(lines):                   # начало текста постановления (до него — меню сайта)
        if 'дать следующие разъяснения' in l:
            lines = lines[i + 1:]; break
    def flush():
        if cur and buf:
            res[cur] = '\n\n'.join(buf)
    for l in lines:
        if cur >= 1 and re.match(r'^(Председатель Верховного Суда|Секретарь Пленума)', l):
            break
        m2 = re.match(r'^(\d{1,3})\s*[-–—]\s*(\d{1,3})\.\s+(\S.*)$', l)   # «15 - 16. Утратили силу»
        if m2 and int(m2.group(1)) == cur + 1 and int(m2.group(1)) < int(m2.group(2)) <= LAST:
            flush()
            for n in range(int(m2.group(1)), int(m2.group(2)) + 1):
                res[n] = m2.group(3)
            cur = int(m2.group(2)); buf = None      # до следующего пункта ничего не копим
            continue
        m = re.match(r'^(\d{1,3})\.\s+(\S.*)$', l)
        if m and int(m.group(1)) == cur + 1 and cur + 1 <= LAST:
            flush()
            cur = int(m.group(1)); buf = [m.group(2)]
            continue
        if buf is None:
            continue
        if re.fullmatch(r'\(.*\)', l):                      # пометки о редакции
            continue
        if len(l) < 110 and not re.search(r'[.;:,)»…]$', l):  # заголовок раздела между пунктами
            continue
        buf.append(l)
    flush()
    return res


def norm(t):
    return re.sub(r'[^0-9a-zа-яё]+', '', t.lower().replace('ё', 'е'))


def main():
    have = json.load(open(PATH, encoding='utf-8')) if os.path.exists(PATH) else {}
    got = {}
    for u in URLS:
        page = get(u)
        print('страница', u, len(page), file=sys.stderr)
        got = parse(lines_of(page)) if page else {}
        print('разобрано пунктов', len(got), 'последний', max(got) if got else None, file=sys.stderr)
        if len(got) >= 120:
            break
    if len(got) < 120:
        print('ПЛЕНУМ № 25: текст не разобран (пунктов %d), файл не изменён' % len(got)); return
    same = bad = 0; worst = []
    for k, t in have.items():
        if not k.isdigit() or int(k) not in got:
            continue
        r = difflib.SequenceMatcher(None, norm(t), norm(got[int(k)])).ratio()
        if r >= 0.97:
            same += 1
        else:
            bad += 1; worst.append((k, round(r, 3)))
    print('сверка с имеющимися пунктами: совпало', same, 'расходится', bad, worst[:10], file=sys.stderr)
    if same < 25 or bad > max(2, same // 10):
        print('ПЛЕНУМ № 25: разобранный текст не совпал с проверенными пунктами, файл не изменён'); return
    add = 0
    for n in sorted(got):
        k = str(n)
        if k not in have and len(got[n]) > 15:
            have[k] = got[n]; add += 1
    have = {k: have[k] for k in sorted(have, key=lambda x: int(x) if x.isdigit() else 0)}
    json.dump(have, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('ПЛЕНУМ № 25: добавлено пунктов', add, 'всего', len(have))


if __name__ == '__main__':
    main()
