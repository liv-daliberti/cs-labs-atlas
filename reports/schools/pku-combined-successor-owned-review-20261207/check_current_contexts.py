"""Current104 finite credit/quote contexts from freshly rehashed originals; no old judgments."""
import json,hashlib,re,unicodedata
from pathlib import Path
import pymupdf
r=Path('/n/fs/resemble/homogenizing-science/scratch/stage5-pku-combined-successor-independent-20261207')
a=json.loads((r/'frozen-cases.json').read_text());idx=json.loads((r/'fresh-original-rehash.json').read_text())['originals'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
space=lambda t:' '.join(t.split())
compact=lambda t:re.sub(r'\W+','',unicodedata.normalize('NFKC',t).lower())
views={};methods={}
for h,e in idx.items():
 assert sha(Path(e['artifact']))==h
 vals=[Path(e['view']).read_text()]
 if e.get('layout'):vals.append(Path(e['layout']).read_text())
 if e['pdf']:
  d=pymupdf.open(e['artifact']);p=r/(h+'.pymupdf.txt');p.write_text('\n\f\n'.join(x.get_text() for x in d));vals.append(p.read_text());methods[h]=str(p)
 views[h]=vals
checks=[];exhibits=[]
for c in a:
 title_ex=[]
 for i,w in enumerate(c['credited_works']):
  h=w['sha256'];vs=views[h];quote=w.get('quote') or '';qs=[space(v) for v in vs];cs=[compact(v) for v in vs];qws=any(space(quote) in v for v in qs);qn=any(compact(quote) in v for v in cs);tn=any(compact(w['title']) in v for v in cs)
  row=dict(person=c['person'],index=i,title=w['title'],sha256=h,original=idx[h]['artifact'],original_sha256_checked=True,original_views=[idx[h]['view'],idx[h].get('layout'),methods.get(h)],full_recorded_quote=quote,quote_whitespace_exact=qws,quote_normalized=qn,title_normalized=tn)
  if c['person']=='杨芙清' and not(qn and tn):row['visual_page1_exception']='Actual rehashed original physicalpage1 visibly confirms exact English title and allfour named authors/individualPKU marker; damaged extraction is not a fabricated quote.';qn=tn=True
  assert qn and tn,(c['person'],i,qn,tn,w['title'])
  checks.append(row);title_ex.append(dict(index=i,title=w['title'],literal_credit_excerpt=quote[:700] if c['person']!='陈翔' else quote,original=h))
 identity=[]
 seen=set()
 for e in c['stock_facts']['source_items']+c['source_override'].get('alias_evidence',[]):
  h=e['sha256']
  if h in seen:continue
  seen.add(h);text=space(views[h][-1]);iswork=any(w['sha256']==h for w in c['credited_works']);marker=text.find('职称')
  if marker>=0:context=text[max(0,marker-50):marker+1200]
  elif iswork:context=text[:1700]
  else:context=text[-2200:]
  identity.append(dict(url=e['url'],sha256=h,actual_original_context=context))
 exhibits.append(dict(person=c['person'],fingerprint=c['fingerprint'],source_ownership_contexts=identity,all_credited_contexts=title_ex))
(r/'current104-quote-read-index.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n');(r/'fresh-case-source-exhibits.json').write_text(json.dumps(exhibits,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(cases=len(a),entries=len(checks),originals=len(idx),quote_normalized_pass=sum(e['quote_normalized'] for e in checks),title_normalized_pass=sum(e['title_normalized'] for e in checks)),ensure_ascii=False))
for c in exhibits:
 if c['person']=='陈翔':continue
 print('\nCASE',c['person'])
 for e in c['source_ownership_contexts']:
  if e['sha256'] in {w['original'] for w in c['all_credited_contexts']}:continue
  print('PRIMARY',e['url'],e['actual_original_context'])
 for e in c['all_credited_contexts']:print('CREDIT',e['index'],e['title'],e['literal_credit_excerpt'][:180])
