"""Isolated read-only nextbatch originals and finite title-credit verification."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urljoin
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
q=web.P.SCRATCH/'first40-stage05-20261203';r=web.P.SCRATCH/'stage5-pku-nextbatch-longyufei-independent-20261207'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();space=lambda t:' '.join(t.split())
paths=[('long',q/'pku-long-nextbatch-1207/long-current2026-single-work-proposal.json','8748dad9dfc22555bfde1f37e8f7069c433f0c18cdfe3010f02f7cfaabf5244b'),('yufei',q/'pku-yufei-nextbatch-1207/yufei-two-owned-work-proposal.json','17e58a6b5d27d7300d6fcf4a41d6fb5433971b6976619bc52d82b28343cdb18b')]
packets={};originals={}
def source(e):
 p=Path(e['artifact']);assert sha(p)==e['sha256'];b=p.read_bytes();v=r/(e['sha256']+'.txt')
 if b.startswith(b'%PDF'):subprocess.run(['pdftotext','-layout',str(p),str(v)],check=True);soup=None
 else:soup=BeautifulSoup(b,'html.parser');v.write_text(soup.get_text(' ',strip=True))
 originals[e['sha256']]=dict(url=e['url'],artifact=str(p),sha256=e['sha256'],view=str(v),view_sha256=sha(v));return soup,v.read_text()
for label,p,h in paths:assert sha(p)==h;packets[label]=json.loads(p.read_text())
l=packets['long'];_,paper=source(l['candidate']['source']);_,profile=source(l['named_target_primary']);first=space(paper.split('\f')[0]);assert 'Long Wang1,7,∗' in first and 'longwang@pku.edu.cn' in first and 'arXiv:2605.00758v1 [physics.soc-ph] 1 May 2026' in first
assert space(l['candidate']['title']) in first and l['candidate']['doi'] is None
for n in l['candidate']['all_authors']:assert n in first
assert 'Center for Systems and Control, College of Engineering, Peking University' in first
assert 'Center for Multi-Agent Research, Institute for Artificial Intelligence, Peking University' in first
assert '王龙' in profile and 'longwang@pku.edu.cn' in profile and '北京大学系统与控制研究中心主任' in profile
p=Path(l['capture_receipt']);assert sha(p)==l['capture_receipt_sha256'];capture=json.loads(p.read_text());e=next(e for e in capture['requests'] if e['url']==l['candidate']['source']['url']);assert e['status']==200 and e['sha256']==l['candidate']['source']['sha256']
y=packets['yufei'];official,ot=source(y['primary_ownership_chain'][0]);home,ht=source(y['primary_ownership_chain'][1]);pub,pt=source(y['works'][0]);_,bio=source(y['faculty_chronology_unapplied_lead'])
assert '马宇飞' in ot and 'http://scholar.pku.edu.cn/yufei.ma' in ot and 'yufei.ma@pku.edu.cn' in ot
assert 'Yufei Ma / 马宇飞' in ht and 'yufei.ma@pku.edu.cn' in ht
assert y['works'][0]['url'] in {urljoin(y['primary_ownership_chain'][1]['url'],a['href']) for a in home.find_all('a',href=True)}
assert 'Yufei Ma / 马宇飞' in pt and 'yufei.ma@pku.edu.cn' in pt
works=[]
for w in y['works']:
 assert space(w['quote']) in space(pt) and w['doi'] is None
 candidates=[n for n in pub.find_all(['li','p','div']) if w['title'] in n.get_text(' ',strip=True) and 'Yufei Ma' in n.get_text(' ',strip=True)];n=min(candidates,key=lambda n:len(n.get_text(' ',strip=True)));quote=n.get_text(' ',strip=True);links=[a['href'] for a in n.find_all('a',href=True)];assert links==w['primary_outlinks'];assert ', 2025.' in quote
 works.append(dict(title=w['title'],literal_credited_citation=quote,own_outlinks=links,source_year=2025,indexed_year_unapproved=w['indexed_comparison_secondary_only']['year'],doi_omitted=True))
result=dict(packet_sha256s={k:h for k,p,h in paths},originals=originals,long_actual_page1=first,long_capture_receipt_sha256=l['capture_receipt_sha256'],yufei_exact_owned_citations=works,biography_year_only_unapplied=True,scope='Mechanical original integrity and literal finite credited-source contexts only; independent judgments separate.')
(r/'exact-original-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Verified6primarybodies;Long6authorpage1;Yufei2exactcitationblocks.')
