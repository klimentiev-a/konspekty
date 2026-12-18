#!/usr/bin/env python3
"""Тексты пунктов других Пленумов для билетов и конспектов по гражданскому праву: laws/plenum_<ключ>.json ({номер: текст}).
Источники — открытые копии текста (rulaws.ru, legalacts.ru, vsrf.ru). Из песочницы Claude закрыты, работает в GitHub Actions (plenums.yml).
Файл пишется, только если пункты идут подряд с 1 и их не меньше MIN. Запуск: python3 src/laws/build_plenums.py"""
import json, os, re, sys, html, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_plenum import get, lines_of

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = 'https://rulaws.ru/vs_rf/'
DOCS = {  # ключ: (название, минимум пунктов, [адреса])
 'vas16': ('Пленум ВАС РФ от 14.03.2014 № 16 «О свободе договора и её пределах»', 10,
           [R + 'Postanovlenie-Plenuma-VAS-RF-ot-14.03.2014-N-16/', 'https://www.vsrf.ru/documents/all/17810/']),
 'vas62': ('Пленум ВАС РФ от 30.07.2013 № 62 «О некоторых вопросах возмещения убытков лицами, входящими в состав органов юридического лица»', 10,
           [R + 'Postanovlenie-Plenuma-VAS-RF-ot-30.07.2013-N-62/', 'https://www.vsrf.ru/documents/all/17926/']),
 'vs27': ('Пленум ВС РФ от 26.06.2018 № 27 «Об оспаривании крупных сделок и сделок, в совершении которых имеется заинтересованность»', 25,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-ot-26.06.2018-N-27/', 'https://legalacts.ru/sud/postanovlenie-plenuma-verkhovnogo-suda-rf-ot-26062018-n-27/']),
 'vs43': ('Пленум ВС РФ от 29.09.2015 № 43 «О некоторых вопросах, связанных с применением норм ГК РФ об исковой давности»', 30,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-ot-29.09.2015-N-43/', 'https://legalacts.ru/doc/postanovlenie-plenuma-verkhovnogo-suda-rf-ot-29092015/', 'https://vsrf.ru/documents/all/8453/']),
 'vs10_22': ('Пленум ВС РФ № 10, Пленум ВАС РФ № 22 от 29.04.2010 «О некоторых вопросах, возникающих в судебной практике при разрешении споров, связанных с защитой права собственности и других вещных прав»', 50,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-N-10-Plenuma-VAS-RF-N-22-ot-29.04.2010/', 'https://legalacts.ru/doc/postanovlenie-plenuma-verkhovnogo-suda-rf-n-10-plenuma/']),
 'vs90_14': ('Пленум ВС РФ № 90, Пленум ВАС РФ № 14 от 09.12.1999 «О некоторых вопросах применения Федерального закона „Об обществах с ограниченной ответственностью“»', 10,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-N-90-Plenuma-VAS-RF-N-14-ot-09.12.1999/', 'https://legalacts.ru/doc/postanovlenie-plenuma-verkhovnogo-suda-rf-n-90-plenuma_1/']),
 'vs49': ('Пленум ВС РФ от 25.12.2018 № 49 «О некоторых вопросах применения общих положений ГК РФ о заключении и толковании договора»', 30,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-ot-25.12.2018-N-49/', 'https://legalacts.ru/sud/postanovlenie-plenuma-verkhovnogo-suda-rf-ot-25122018-n-49/']),
 'vs54': ('Пленум ВС РФ от 22.11.2016 № 54 «О некоторых вопросах применения общих положений ГК РФ об обязательствах и их исполнении»', 40,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-ot-22.11.2016-N-54/', 'https://legalacts.ru/sud/postanovlenie-plenuma-verkhovnogo-suda-rf-ot-22112016-n-54/']),
 'vs6_2020': ('Пленум ВС РФ от 11.06.2020 № 6 «О некоторых вопросах применения положений ГК РФ о прекращении обязательств»', 30,
          [R + 'Postanovlenie-Plenuma-Verhovnogo-Suda-RF-ot-11.06.2020-N-6/', 'https://legalacts.ru/sud/postanovlenie-plenuma-verkhovnogo-suda-rf-ot-11062020-n-6/']),
}
START = ('дать следующие разъяснения', 'постановляет дать', 'следующие разъяснения', 'постановляет:', 'разъяснения.')


def parse(lines):
    for i, l in enumerate(lines):
        if any(s in l.lower() for s in START):
            lines = lines[i + 1:]; break
    res = {}; cur = 0; buf = None
    def flush():
        if cur and buf: res[cur] = '\n\n'.join(buf)
    for l in lines:
        if cur >= 1 and re.match(r'^(Председатель (Верховного|Высшего)|Секретарь Пленума|Председатель$)', l): break
        m2 = re.match(r'^(\d{1,3})\s*[-–—]\s*(\d{1,3})\.\s+(\S.*)$', l)
        if m2 and int(m2.group(1)) == cur + 1 and int(m2.group(1)) < int(m2.group(2)) <= cur + 20:
            flush()
            for n in range(int(m2.group(1)), int(m2.group(2)) + 1): res[n] = m2.group(3)
            cur = int(m2.group(2)); buf = None; continue
        m = re.match(r'^(\d{1,3})\.\s+(\S.*)$', l)
        if m and int(m.group(1)) == cur + 1:
            flush(); cur = int(m.group(1)); buf = [m.group(2)]; continue
        if buf is None: continue
        if re.fullmatch(r'\(.*\)', l): continue
        if len(l) < 110 and not re.search(r'[.;:,)»…]$', l): continue
        buf.append(l)
    flush()
    return res


def main():
    only = set(sys.argv[1:])
    idx = {}
    for key, (title, mn, urls) in DOCS.items():
        if only and key not in only: continue
        path = os.path.join(ROOT, 'laws', 'plenum_%s.json' % key)
        best = {}
        for u in urls:
            page = get(u, tries=3)
            got = parse(lines_of(page)) if page else {}
            print(key, u, 'страница', len(page), 'пунктов', len(got), file=sys.stderr)
            if len(got) > len(best): best = got
            if len(got) >= mn: break
        if len(best) < mn or sorted(best)[:3] != [1, 2, 3]:
            print('%s: не разобран (пунктов %d), файл не тронут' % (key, len(best))); continue
        json.dump({'title': title, 'p': {str(k): best[k] for k in sorted(best)}}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('%s: записано пунктов %d' % (key, len(best)))


if __name__ == '__main__':
    main()
