import sys,json,re
sys.path.insert(0,'tools'); sys.path.insert(0,'listings/scripts')
import school_web as sw
d=json.load(open('hierarchy/whu/reviewed/census-overrides-school.json'))
def items(o):
    if isinstance(o,dict):
        if 'quote' in o and 'sha256' in o: yield o
        for v in o.values(): yield from items(v)
    elif isinstance(o,list):
        for v in o: yield from items(v)
b=json.load(open('/tmp/claude-363432/s/800373082996/scratchpad/base.json'))
seen={(k,i['sha256'],i['quote']) for k,v in b.items() for i in items(v)}
c=sw.con('whu')
have=set()
for t in ('captures','live'):
    have|={r[0] for r in c.execute(f'select sha256 from {t}')}
urls={}
for k,v in d.items():
    for i in items(v):
        if i['sha256'] not in have and (k,i['sha256'],i['quote']) not in seen: urls[i['sha256']]=(i['url'],i.get('original_url'))
for sha,(u,orig) in urls.items():
    m=re.match(r'https://web\.archive\.org/web/(\d+)id_/(.*)',u)
    if m:
        cap,st,s,b=sw.capture(c,m.group(1),m.group(2),m.group(2),'whu-ladder-1217')
        print('WB',st,s==sha,s[:10],u[:90],flush=True)
    else:
        r=sw.live(c,u)
        print('LIVE',r and r[0], r and r[1]==sha, sha[:10],u,flush=True)
