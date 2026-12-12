"""Текст статей из laws/*.json. usage: python3 law.py <uk|gk|konst|...> <ст> [ст...] [-n 1200] [-g regex]
-g regex — показать только абзацы статьи, где есть совпадение."""
import json, sys, re
REPO='/home/claude/konspekty/laws/'
def main():
    a=sys.argv[1:]; code=a[0]; arts=[]; n=1500; g=None; i=1
    while i<len(a):
        if a[i]=='-n': n=int(a[i+1]); i+=2
        elif a[i]=='-g': g=re.compile(a[i+1],re.I); i+=2
        else: arts.append(a[i]); i+=1
    d=json.load(open(REPO+code+'.json',encoding='utf-8'))
    for x in arts:
        v=d.get(x)
        if v is None: print(f'--- {code} {x}: НЕТ В ФАЙЛЕ'); continue
        if isinstance(v,str): t=v
        else:
            ps=v.get('p') or []
            t=(v.get('t') or '')+'\n'+'\n'.join(ps)
        if g:
            ps=[p for p in t.split('\n') if g.search(p)]
            t='\n'.join(ps)
        print(f'--- {code} {x}: '+t[:n].replace('\n\n','\n')+('…' if len(t)>n else ''))
main()
