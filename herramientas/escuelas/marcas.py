import json,re,unicodedata,sys
from collections import defaultdict
def norm(s):
    s=unicodedata.normalize('NFD',s.lower()); return ''.join(c for c in s if unicodedata.category(c)!='Mn')
SIZE=re.compile(r'\bx\s*\d+(?:[.,]\d+)?\s*(kg|kilo|k|l|lt|lts|g|gr|grs|ml|cc|un|unid|saq|u)\b\.?|\b\d+(?:[.,]\d+)?\s*(kg|kilo|gr|grs|g|ml|cc|lt|lts|l)\b',re.I)
def kilos(n):
    m=list(re.finditer(r'(\d+(?:[.,]\d+)?)\s*(kg|kilo|k|l|lt|lts|g|gr|grs|ml|cc)\b',norm(n)))
    if not m: return None
    v=float(m[-1].group(1).replace(',','.')); u=m[-1].group(2)
    return v if u in('kg','kilo','k','l','lt','lts') else v/1000
def marca(n):
    q=re.findall(r'"([^"]+)"',n)
    if q: return norm(q[0])
    s=SIZE.sub(' ',n); w=[x for x in re.split(r'\s+',s.strip()) if x and x.lower()!='x']
    return norm(w[-1]) if w else ''
def tipo(n,sub):
    s=re.sub(r'"[^"]*"',' ',n); s=SIZE.sub(' ',s); s=norm(s)
    s=re.sub(r'[^a-z ]',' ',s); w=[x for x in s.split() if x not in('x','de','del','la','el','en','con','sin','y','c','s')]
    return sub+'|'+' '.join(w[:2])
def elegir(mb):
    """mb: lista de dicts con cod, n, p, sub, top. Devuelve set de cods que salen."""
    g=defaultdict(list)
    for r in mb: g[tipo(r['n'],r['sub'] or r['top'])].append(r)
    fuera=set(); info=[]
    for t,lst in g.items():
        marcas=defaultdict(list)
        for r in lst: marcas[marca(r['n'])].append(r)
        if len(marcas)<3 or t.startswith('YERBAS'): continue
        def ppk(r):
            k=kilos(r['n']); return r['p']/k if k else r['p']
        prom={m:min(ppk(r) for r in rs) for m,rs in marcas.items()}
        barata=min(prom,key=prom.get); cara=max(prom,key=prom.get)
        if barata==cara: continue
        for m,rs in marcas.items():
            if m not in(barata,cara): fuera.update(r['cod'] for r in rs)
        info.append((t,len(marcas),barata,cara,len(lst)))
    return fuera,info
if __name__=='__main__':
    mb=json.load(open('herramientas/escuelas/muybarato.json'))
    f,info=elegir(mb)
    print(len(f),'salen')
    for x in sorted(info): print(x)
