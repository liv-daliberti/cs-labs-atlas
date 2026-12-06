from pathlib import Path
import json,gzip,sys,re,hashlib
import importlib.util, os, pathlib
_tool_spec = importlib.util.spec_from_file_location('school_web', pathlib.Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
_tool_bootstrap = importlib.util.module_from_spec(_tool_spec)
_tool_spec.loader.exec_module(_tool_bootstrap)
from pihier.papers import not_a_paper,doi_year_conflict
from pi_hierarchy import norm_title
from dblp_dump_pages import page_count
from pihier.common import NOT_PAPERS,ndoi
r=Path('/n/fs/resemble/homogenizing-science/scratch/stage5-ucsd-preservation26-independent-20261206');seal=json.loads((r/'frozen-input-seal.json').read_text());packet=json.loads((r/'frozen-preservation.json').read_text());o=Path(seal['overlay']);raw=json.loads((r/'frozen-prior-and-candidate-claims.json').read_text())['prior'];pri={(x['pi'],x['oa']):x for x in raw};persons=json.loads(gzip.decompress(Path(seal['bibliography_sources']['dblp-dump-persons-school.json.gz']['path']).read_bytes()))['persons'];pages=json.loads(gzip.decompress(Path(seal['bibliography_sources']['dblp-dump-pages-school.json.gz']['path']).read_bytes()))['pages'];pis={x['pi']:x for x in json.loads((o/'school-data/ucsd/derived/pis.json').read_text())};samples=json.loads((r/'candidate-exact-exclusion-samples.json').read_text());out=[]
for x in packet['missing_paper_relationships']:
 old=pri[(x['pi'],x['oa'])];ds=[];ts=[]
 for pid in pis[x['pi']]['dblp']:
  for w in persons.get(pid,{}).get('pubs',[]):
   if w['key'] not in pages:continue
   v={'pid':pid,'key':w['key'],'title':w['title'],'dois':w.get('dois',[]),'pages_literal':pages[w['key']],'count':page_count(pages[w['key']]),'bare':not bool(re.search(r'[-\u2013]',str(pages[w['key']]))) }
   if ndoi(x['doi']) in {ndoi(a) for a in w.get('dois',[])}:ds.append(v)
   if norm_title(x['title'])==norm_title(w['title']):ts.append(v)
 chosen=ds or ts;maxv=max(chosen,key=lambda x:(x['count'] or 0,x['bare'])) if chosen else None;pg=maxv['count'] if maxv else None;bare=maxv['bare'] if maxv else False
 why=('source_type:'+old['type'] if old.get('type') in NOT_PAPERS else None) or not_a_paper(old,pg,bare) or ('doi_year_conflict' if doi_year_conflict(old) else None)
 row={'relationship':x,'prior_type':old['type'],'prior_venue':old['venue'],'prior_byline':old['byline'],'new_exact_doi_page_records':ds,'new_same_title_page_records':ts,'selected_page_record':maxv,'direct_filter_reproduced_reason':why,'actual_candidate_report_samples':samples.get(x['oa'],[]),'reason_provenance':'Exact actual candidate report per-work sample' if samples.get(x['oa']) else 'Deterministic filter reproduction on exact prior row and sealed candidate page inputs; not an instrumented per-row native replay.'};out.append(row);print(x['pi'],x['doi'],'PG',pg,'BARE',bare,'TYPE',old['type'],'REPRO',why,'ACTUAL_SAMPLE',[z['tag'] for z in samples.get(x['oa'],[])])
(r/'native-filter-reproduction.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
