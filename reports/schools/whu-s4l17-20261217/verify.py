import json,sqlite3,zlib
W='/n/fs/resemble/homogenizing-science/schools/whu/'
shas={}
for f in ['raw/school-captures.sqlite','listings/raw/captures.sqlite']:
    c=sqlite3.connect(W+f)
    for t,cols in (('captures','text,raw_zlib'),('live','text,raw_zlib')):
        try: rows=list(c.execute(f"select sha256,{cols} from {t}"))
        except Exception: continue
        for r in rows: shas.setdefault(r[0],[]).append(r[1:])
def norm(s): return ' '.join((s or '').split())
def texts(sha):
    for t,raw in shas.get(sha,[]):
        yield norm(__import__("html").unescape(t or ""))
        if raw:
            try:
                b=zlib.decompress(raw)
                for enc in ('utf-8','gb18030'):
                    try: yield norm(__import__('re').sub(r'<[^>]+>',' ',__import__('html').unescape(b.decode(enc)))); break
                    except Exception: pass
            except Exception: pass
d=json.load(open('hierarchy/whu/reviewed/census-overrides-school.json'))
def items(o):
    if isinstance(o,dict):
        if 'quote' in o and 'sha256' in o: yield o
        for v in o.values(): yield from items(v)
    elif isinstance(o,list):
        for v in o: yield from items(v)
bad=[];n=0
for k,v in d.items():
    for i in items(v):
        if i.get('kind') is None and 'proves_years' not in i: continue
        if 'proves_years' not in i: continue
        n+=1
        q=norm(i['quote'])
        if i['sha256'] not in shas: bad.append((k,'NOSHA',i['url'][:80])); continue
        if not any(q in t for t in texts(i['sha256'])): bad.append((k,'NOQUOTE',i['url'][:80],q[:50]))
print(n,len(bad))
for b in bad: print(b)
