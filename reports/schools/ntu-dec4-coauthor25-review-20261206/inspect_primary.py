import pathlib,json,hashlib,re,subprocess,unicodedata
from bs4 import BeautifulSoup
r=pathlib.Path(__file__).parent;x=json.loads((r/'frozen-worker-packet.json').read_text());v=r/'source-views';v.mkdir(exist_ok=True);inventory={}
def norm(s):return re.sub('[^a-z]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
for h,a in x['originals'].items():
 p=pathlib.Path(a['original']);assert hashlib.sha256(p.read_bytes()).hexdigest()==h;body=p.read_bytes();out=v/(h+'.txt');kind='xml' if a['url'].startswith('https://dblp.org/') else 'pdf' if body.startswith(b'%PDF') else 'html'
 if kind=='pdf':subprocess.run(['pdftotext','-layout',str(p),str(out)],check=True)
 else:out.write_text(BeautifulSoup(body,'html.parser').get_text(' ',strip=True))
 inventory[h]={**a,'rehash_verified':True,'source_kind_actual':kind,'view':str(out)}
rows=[]
for c in x['cases']:
 fs=c['original_binding']['dblp_identity_review']['faculty_source'];h=fs['sha256'];a=inventory[h];text=pathlib.Path(a['view']).read_text();body=pathlib.Path(a['original']).read_bytes();soup=BeautifulSoup(body,'html.parser') if a['source_kind_actual']=='html' else None;aliases={norm(n) for p in c['admitted_pi_contexts'] for n in p['names']};cards=[]
 if soup:
  for art in soup.select('article[data-name],div.img-card__body'):
   owner=art.get('data-name') or (art.find('h3').get_text(' ',strip=True) if art.find('h3') else '')
   if norm(owner) in aliases or any(norm(owner).endswith(n) for n in aliases):cards.append({'owner':owner,'text':art.get_text(' ',strip=True),'bio':art.get('data-bio'),'email':art.get('data-email'),'links':[a.get('href') for a in art.find_all('a',href=True)]})
 quote=' '.join(fs['quote'].split());text=' '.join(text.split());at=text.find(quote);at=at if at>=0 else next((text.find(n) for p in c['admitted_pi_contexts'] for n in p['names'] if text.find(n)>=0),0)
 rows.append({'name':c['name'],'selected_pid':c['original_binding']['dblp'][0],'faculty_source':{'url':fs['url'],'sha256':h,'original':a['original'],'view':a['view']},'faculty_source_context':text[max(0,at-400):at+1600],'owner_cards':cards,'cited_research':[{k:e.get(k) for k in ['url','sha256','quote','decided_school_PIs']} for e in c['original_binding']['dblp_evidence'] if e.get('kind')=='distinct_owned_dblp_colleague_publication']})
(r/'fresh-original-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n');(r/'faculty-context-and-cited-records.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print('VERIFIED',len(inventory),'CASE_CONTEXTS',len(rows))
