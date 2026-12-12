"""Автопроверка ссылок на части/пункты статей: python3 refchk.py <crim|civ|konst>[_s]
Печатает ссылки, где статьи нет в laws/*.json или в статье нет такой части/пункта."""
import re, sys, json
REPO='/home/claude/konspekty/laws/'
L={c:json.load(open(REPO+c+'.json',encoding='utf-8')) for c in ('uk','gk','konst')}
DEF={'crim':'uk','civ':'gk','konst':'konst'}
OTHER=r'(Конституци|УПК|УИК|ГПК|АПК|КоАП|НК|ТК|СК|ЗК|ЖК|ГК|УК|[Зз]акон|ФКЗ|ФЗ|№|Регламент|Пленум|Указ|Конвенц|Устав|ГГУ|Протокол|Декларац|Хартии)'
def code_after(tail, default):
    m=re.match(r'^[\d\s,–\-и.«»а-я()]{0,40}?'+OTHER, tail)
    if not m: return default
    w=m.group(1)
    return {'Конституци':'konst','УК':'uk','ГК':'gk'}.get(w,'other')
def parts(art):
    ps=art.get('p',[]); nums=set(); letters={}; cur=None
    for p in ps:
        m=re.match(r'^(\d+(?:\.\d+)?)\. ',p)
        if m: cur=m.group(1); nums.add(cur)
        m2=re.match(r'^([а-яё](?:\.\d+)?)\) ',p)
        if m2: letters.setdefault(cur,set()).add(m2.group(1))
        m3=re.match(r'^(\d+)\) ',p)
        if m3: letters.setdefault(cur,set()).add(m3.group(1)+')')
    return nums,letters,len(ps)
def main(key):
    base=key.split('_')[0]; default=DEF[base]
    cur=None; bad=[]; n=0
    for line in open(key+'.md',encoding='utf-8'):
        m=re.match(r'^# (\d+) \|',line)
        if m: cur=int(m.group(1)); continue
        for m in re.finditer(r'(?:(п|ч)\. ([\d.,–\- и«»а-яё]+?) )?(?:(ч|п)\. ([\d.,–\- и]+?) )?ст\. (\d+(?:\.\d+)?)',line):
            tail=line[m.end():m.end()+60]
            code=code_after(tail,default)
            if code=='other': continue
            art=L[code].get(m.group(5)); n+=1
            if art is None: bad.append((cur,m.group(0),code,'нет статьи в файле')); continue
            nums,letters,np=parts(art)
            # собрать (тип, значение)
            items=[]
            for typ,val in ((m.group(1),m.group(2)),(m.group(3),m.group(4))):
                if typ and val: items.append((typ,val.strip()))
            for typ,val in items:
                vals=re.findall(r'«(.)»|(\d+(?:\.\d+)?)',val)
                for let,num in vals:
                    if num:
                        if nums and num not in nums:
                            # в Конституции и УК «ч.», в ГК «п.» — номера абзацев-частей
                            bad.append((cur,m.group(0),code,f'нет части/пункта {num} (есть: {sorted(nums,key=float)[:12]})'))
                        elif not nums and num!='1':
                            bad.append((cur,m.group(0),code,f'статья без нумерованных частей, а ссылка на {num}'))
                    elif let:
                        allL=set().union(*letters.values()) if letters else set()
                        if let not in allL: bad.append((cur,m.group(0),code,f'нет пункта «{let}»'))
    print(key,'ссылок проверено',n,'сомнительных',len(bad))
    for b in bad: print('  ',b)
main(sys.argv[1])
