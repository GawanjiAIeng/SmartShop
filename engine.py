"""Deterministic, auditable shopping recommendations with explicit cart consent."""
import json, re, math, unicodedata
from pathlib import Path

PRODUCTS = json.loads((Path(__file__).parent/'data'/'products.json').read_text(encoding='utf-8'))
BY_ID={p['id']:p for p in PRODUCTS}
CATWORDS={
 'Cables':['cable','wire','cord','20 meter','20 metre','кабель','провод','провода','сым','кабел','электрический кабель'],
 'Lighting':['light','led','lamp','bulb','lighting','свет','лампа','светильник','жарық','шам'],
 'Protection':['breaker','fuse','rcd','circuit','автомат','выключатель автомат','узо','ажыратқыш','қорғаныс'],
 'Sockets':['socket','outlet','switch','розетка','выключатель','қосқыш'],
 'Installation':['conduit','junction','ties','pipe','гофра','труба','стяж','коробка','құбыр'],
 'Tools':['tool','meter','screwdriver','tester','инструмент','мультиметр','отвертка','құрал','бұрағыш']
}
STOP={'i','a','the','to','me','need','want','some','please','for','with','my','of','and','is','do','you','have','what','are','can','get','buy','looking','find','show','give','about','in','on','at','how','much','price','stock','available','мне','нужен','нужна','нужно','есть','хочу','покажи','цена','сколько','в','на','для','у','меня','есть','ма','керек','бар','қанша'}
def norm(s):
    s=unicodedata.normalize('NFKC',str(s)).lower().replace('ё','е')
    return re.sub(r'[^\w×.]+',' ',s).strip()
def tokens(s):
    return [w for w in norm(s).split() if len(w)>1 and w not in STOP]
def quantity(text):
    t=norm(text)
    m=re.search(r'\b(\d{1,4})\s*(?:meters?|metres?|m|метров?|метра|метр|м|метрлік)\b',t)
    if m:return min(int(m.group(1)),1000),'m'
    m=re.search(r'\b(\d{1,3})\s*(?:pieces?|pcs|шт|дана|packs?|упаков(?:ка|ки))\b',t)
    if m:return min(int(m.group(1)),100),'pcs'
    return 1,None
def category(text):
    t=norm(text)
    scores={c:sum(2 if ' ' in k else 1 for k in keys if norm(k) in t) for c,keys in CATWORDS.items()}
    return max(scores,key=scores.get) if max(scores.values()) else None
def rank(text, cap=6):
    t=norm(text); ts=set(tokens(t)); cat=category(text)
    scores=[]
    for p in PRODUCTS:
        hay=norm(p['name']+' '+' '.join(p['tags'])+' '+p['category']+' '+p['brand']); pt=set(tokens(hay))
        overlap=sum(3 if len(x)>=4 else 1 for x in ts if x in pt)
        partial=sum(1 for x in ts if len(x)>=4 and x not in pt and any(y.startswith(x) or x.startswith(y) for y in pt))
        sc=overlap*3+partial+ (7 if cat==p['category'] else 0)
        for x in re.findall(r'\b\d+[×x]\d+(?:\.\d+)?\b|\b\d+(?:\.\d+)?\s*mm\b|\b(?:c10|c16|c25|e27|ip44|ip65|cat6)\b',t):
            if norm(x) in hay:sc+=9
            elif x.startswith(('3×','5×')) and p['category']=='Cables':sc-=8
        if sc>0:scores.append((sc+(0.4 if p['stock'] else -2),p))
    scores.sort(key=lambda a:(-a[0],-a[1]['stock'],a[1]['price']))
    return [p for _,p in scores[:cap]]
def alternatives(p):
    return [x for x in PRODUCTS if x['category']==p['category'] and x['id']!=p['id'] and x['stock']>0][:3]
def find_product(text):
    t=norm(text)
    for p in PRODUCTS:
        if norm(p['id']) in t:return p
    return None
def is_cart_request(t):
    t=norm(t)
    return any(x in t for x in ('add','cart','basket','buy','добав','корзин','купить','себет','қосу','алғым','алуға'))
def is_confirmation(t):
    return norm(t) in {'yes','y','confirm','confirmed','ok','okay','sure','yes please','please do','go ahead','да','да добавь','подтверждаю','хорошо','иә','ия','растау','қос','қосыңыз'}
def is_rejection(t):
    return norm(t) in {'no','cancel','no thanks','not now','stop','нет','отмена','не надо','жоқ','болмайды'}
def public(p):
    return dict(p)
def money(v):return f'{v:,.0f} ₸'
