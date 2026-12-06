import pathlib,json,hashlib,gzip,subprocess
s=pathlib.Path(__file__).parent;wt=pathlib.Path('/n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206');prior=wt/'reports/schools/ucsd-stage5-review-20261206/final-identity-audit';x=json.loads((s/'frozen-carlos-proposal.json').read_text());items=[]
def verify(path,h,kind,url=None):
 p=pathlib.Path(path);assert hashlib.sha256(p.read_bytes()).hexdigest()==h;items.append({'path':str(p),'sha256':h,'fresh_rehash':True,'kind':kind,'url':url})
for path,h in json.loads((prior/'glenn-fresh-source-check.json').read_text())['source_files'].items():verify(path,h,'Unchanged original Glenn primary source; previous independent full reading carried')
for a in json.loads((prior/'khosla-source-inspection.json').read_text()):verify(a['artifact'],a['sha256'],a['kind'],a['url'])
oldpacket=json.loads((prior/'frozen-root-audit-packet.json').read_text());a=oldpacket['ingolf']['no_papers_evidence'][0];verify(a['raw_path'],a['sha256'],'Original full official Ingolf profile; earlier full reading carried',a['url'])
for a in x['proposed_binding']['dblp_evidence']:verify(a['raw_path'],a['sha256'],'Original institutional-to-owned-page full-person/title chain',a['url'])
for a in x['source_captures']:
 if a.get('raw_path') and a.get('sha256'):
  verify(a['raw_path'],a['sha256'],'Actual original design PDF or publisher-deposited exact-author metadata',a['url'])
  if a['name']=='jensen-design-original':subprocess.run(['pdftotext','-layout',a['raw_path'],str(s/'jensen-design-original-fresh-layout.txt')],check=True)
bi=x['proposed_binding']['dblp_identity_review'];verify(bi['official_bibliography_artifact'],bi['official_bibliography_artifact_sha256'],'Complete official DBLP person+bibliography extracted from pinned September2026 dump')
dump=json.load(gzip.open(bi['official_bibliography_artifact']));p=dump['persons']['https://dblp.org/pid/45/339'];assert p==x['complete_official_person'];assert len(p['pubs'])==len({z['key'] for z in p['pubs']})==64;assert all(any(a[0]=='Carlos Jensen' for a in z['authors']) for z in p['pubs']);current=[z for z in p['pubs'] if 2020<=z['year']<=2025];assert len(current)==3 and all(z['year']==2020 for z in current)
ingolf=dump['persons']['https://dblp.org/pid/k/IngolfKruger'];assert len(ingolf['pubs'])==84 and max(z['year'] for z in ingolf['pubs'])==2014;assert ingolf==json.loads((prior/'ingolf-complete-bibliography.json').read_text())
(s/'fresh-original-rehash.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n');(s/'carlos-three-in-window-records.json').write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n');print('Fresh original bodies',len({a['sha256'] for a in items}),'64 distinct Carlos records,3 inwindow,Ingolf84 unchanged')
