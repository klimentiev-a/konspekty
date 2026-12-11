#!/usr/bin/env python3
"""Неотвеченные вопросы Артёма к разделам конспектов.
Берёт ключ `ask` из синхронизации (репозиторий klimentiev-a/konspekty-sync, файлы artem.json/nastya.json — через `gh api`),
сравнивает с asks.json и печатает JSON: [{key, id, note, sec, q, t, text}] — text = текст раздела из src/data.json.
Ответ записывать в asks.json: {"<id>|<sec>": [{"q": ..., "a": markdown, "t": <t вопроса>}]}."""
import json, re, subprocess, base64, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def synced(profile):
    try:
        raw = subprocess.run(['gh', 'api', f'repos/klimentiev-a/konspekty-sync/contents/{profile}.json', '--jq', '.content'],
                             capture_output=True, text=True, timeout=60).stdout
        d = json.loads(base64.b64decode(raw))
        v = d.get('ask')
        return json.loads(v[0]) if v else []
    except Exception as e:
        print(f'# {profile}: не прочитал синхронизацию ({e})', file=sys.stderr)
        return []

def section(md, title):
    lines = md.split('\n'); out = []; lvl = None
    for ln in lines:
        m = re.match(r'^(#{1,6})\s+(.*)$', ln)
        if m:
            t = re.sub(r'[*_`]', '', m.group(2)).strip()
            if lvl is not None and len(m.group(1)) <= lvl:
                break
            if lvl is None and t == title:
                lvl = len(m.group(1)); continue
        if lvl is not None:
            out.append(ln)
    return '\n'.join(out).strip()

asks = json.load(open(os.path.join(ROOT, 'asks.json'), encoding='utf-8'))
done = {(k, a.get('t')) for k, v in asks.items() for a in v} | {(k, a.get('q')) for k, v in asks.items() for a in v}
data = json.load(open(os.path.join(ROOT, 'src/data.json'), encoding='utf-8'))
notes = {n['id']: n for s in data['subjects'] for n in s['notes']}
res = []
for prof in ('artem', 'nastya'):
    for x in synced(prof):
        k = f"{x.get('id')}|{x.get('sec')}"
        if (k, x.get('t')) in done or (k, x.get('q')) in done:
            continue
        n = notes.get(x.get('id'))
        res.append({'key': k, 'profile': prof, **x, 'text': section(n['md'], x.get('sec', '')) if n else ''})
print(json.dumps(res, ensure_ascii=False, indent=1))
