"""Actual-data diagnostic; no global name changes, admission, or build output writes."""
import collections,json,pathlib,types,os,importlib.util
_bootstrap_spec=importlib.util.spec_from_file_location('school_web',pathlib.Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
_bootstrap=importlib.util.module_from_spec(_bootstrap_spec)
_bootstrap_spec.loader.exec_module(_bootstrap)
from pihier import census as C,identity as I
from pihier.common import norm_title
from pihier.periods import contains
fixture=json.loads(pathlib.Path(__file__).with_name('minimal-actual-data-fixture.json').read_text());pis=[dict(pi=n,names=p['names'],lab={'unitId':None},blockedClusters=[]) for n,p in fixture['pis'].items()];ctx=types.SimpleNamespace(pis=pis,n=collections.Counter(),ov={n:{'source_owned_publication_review':{'decision':'owned_per_work_only'}} for n in fixture['pis']});C.index_pis(ctx);ctx.own_list=collections.defaultdict(dict)
for pi,p in fixture['pis'].items():
 for w in p['owned']:ctx.own_list[pi][norm_title(w['title'])]=w['year']
for attr,factory in [('blocked',set),('reviewed_oa',set),('orcids',set),('verified',set),('dblp_doi',set),('dblp_title',dict),('lab_page',list),('advisee_names',list)]:setattr(ctx,attr,collections.defaultdict(factory))
out=[]
for f in fixture['works']:
 pi=f['pi'];w={k:v for k,v in f.items() if k not in ['pi','raw_author_names']};w['authorships']=[{'raw_author_name':name,'author':{}} for name in f['raw_author_names']];assert norm_title(w['title']) in ctx.own_list[pi];checks=[]
 for a in w['authorships']:
  raw=a['raw_author_name'];candidate=pi in I.candidate_pis(ctx,raw);matched=ctx.nm[pi].match(raw);conditional=I._authorship_identity(ctx,pi,w,a,None);assert not candidate and not matched;assert conditional=='pi_institutional_publication_list';checks.append({'raw_name':raw,'target_candidate':candidate,'target_Name_match':matched,'conditional_identity_if_name_gate_entered':conditional})
 periods=[contains(p['start'],p.get('end'),w['publication_date'],p.get('asof')) for p in fixture['pis'][pi]['periods']];out.append({'pi':pi,'id':w['id'],'date':w['publication_date'],'period_results':periods,'byline_checks':checks})
assert len(out)==4;assert all('supported' in x['period_results'] for x in out if x['pi'] in ['李柠','郭为忠']);assert all(all(v=='outside' for v in x['period_results']) for x in out if x['pi']=='任明俊');print(json.dumps({'diagnostic_pass':True,'scope':'First ingress block plus date constraints only; no work author/admission chosen. Conditional title identity is deliberately shown for every coauthor to expose why blind name bypass is unsafe.','works':out},ensure_ascii=False,indent=2))
