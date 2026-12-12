"""Правка md конспекта в src/data.json и зеркале src/index.src.html.
Использование из python: from hubedit import edit; edit('crim-3', [(old,new),...])  — каждая замена ровно 1 вхождение."""
import json,re
R='/home/claude/konspekty/'
def edit(nid, subs, count=1):
    d=json.load(open(R+'src/data.json',encoding='utf-8'))
    note=[n for s in d['subjects'] for n in s['notes'] if n['id']==nid][0]
    md=note['md']
    for old,new in subs:
        c=md.count(old)
        assert c==count, f'{nid}: найдено {c}: {old[:70]}'
        md=md.replace(old,new)
    note['md']=md
    raw=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    open(R+'src/data.json','w',encoding='utf-8').write(raw)
    s=open(R+'src/index.src.html',encoding='utf-8').read()
    m=re.search(r'(<script type="application/json" id="data">)(.*?)(</script>)',s,re.S)
    s=s[:m.start(2)]+raw.replace('</','<\\/')+s[m.end(2):]
    open(R+'src/index.src.html','w',encoding='utf-8').write(s)
    print(nid,'ok',len(subs))
