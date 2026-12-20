"""Independent, read-only EPFL frozen temporal-review verification.

Scientific decisions are never recorded. Replay uses a temporary private fixture.
Source stage reads exact captured bytes and metadata; no thesis methods/content.
"""
import argparse,collections,copy,datetime,gzip,hashlib,json,os,re,sqlite3,tempfile,zlib
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
import atlas_paths as P
from pihier import students
from schema_check import validate

BASE=P.SCRATCH/'epfl-stage06-20261219'
REPORT=Path(__file__).resolve().parent
PROPOSAL=REPORT/'proposed-legacy-temporal-repairs.json'
PROPOSAL_SHA='c3ecbc8612c656b888753553776ac0f40a53bfcb7b50197b20e342994ca64ade'
PROBE=BASE/'all-member-preimages-after-18-identities.json'
PROBE_SHA='69b4dbdd1c0405c7c86b9143d37a2fb1abad78e0f310239fc0ba5a25c8931403'

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def file_sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text())
def ws(text):return' '.join(text.split())

def frozen():
    assert file_sha(PROPOSAL)==PROPOSAL_SHA
    assert file_sha(PROBE)==PROBE_SHA
    q=load(PROPOSAL);probe=load(PROBE)
    assert q['preimage_probe_sha256']==PROBE_SHA
    return q,probe

def private_apply(state,decisions):
    with tempfile.TemporaryDirectory(prefix='epfl-independent-temporal-replay-')as tmp:
        root=Path(tmp)
        P.data_w('student-corrections.json',root=root).write_text(json.dumps(decisions,ensure_ascii=False))
        ctx=SimpleNamespace(here=root,school='epfl',n=collections.Counter())
        students.corrections(ctx,state)
        return dict(ctx.n)

def structural():
    q,probe=frozen();cases=q['cases'];pre={}
    for row in probe['members']:
        key=(row['pi'],row['student']);assert key not in pre
        assert digest(row['pre_correction_member'])==row['expected_member_sha256'];pre[key]=row
    assert len(pre)==3974
    decisions=[c['correction']for c in cases]
    schema=load(Path.cwd()/'schemas/student-corrections.schema.json')
    assert not validate(decisions,schema)
    target={(d['pi'],d['student'])for d in decisions};assert len(target)==len(cases)==1127
    checks=[]
    for case in cases:
        d=case['correction'];key=d['pi'],d['student']
        assert d['school']=='epfl'and case['case_id']==f'{key[0]}|{key[1]}'
        assert case['pre_correction_member']==pre[key]['pre_correction_member']
        assert d['expected_member_sha256']==digest(case['pre_correction_member'])
        assert d['action']in{'drop','replace_relations'}
        if d['action']=='replace_relations':
            assert d['relations']and d['roles']
            assert all(r['years']and r['sources']for r in d['relations'])
            assert all(type(r.get('student_period_unproven',False))is bool and(not r.get('student_period_unproven')or r['role']=='member')for r in d['relations'])
        checks.append({'case_id':case['case_id'],'preimage_sha256':digest(case['pre_correction_member']),'action':d['action']})
    initial={}
    for key,row in pre.items():initial.setdefault(key[0],{})[key[1]]=copy.deepcopy(row['pre_correction_member'])
    existing=load(P.data('student-corrections.json',root=Path.cwd()))
    baseline=copy.deepcopy(initial);baseline_counts=private_apply(baseline,existing)
    state=copy.deepcopy(initial);counts=private_apply(state,existing+decisions)
    assert counts['student_corrections_replace_relations']==1124 and counts['student_corrections_drop']==3
    assert sum(len(v)for v in state.values())==3971
    for case,check in zip(cases,checks):
        d=case['correction'];pi,sid=d['pi'],d['student']
        if d['action']=='drop':assert sid not in state[pi]
        else:
            actual=state[pi][sid];expected=copy.deepcopy(case['pre_correction_member']);expected['relations']=copy.deepcopy(d['relations']);expected['roles']=list(dict.fromkeys(d['roles']));expected.setdefault('corrections',[]).append(dict(action=d['action'],reason=d['reason'],evidence=d.get('evidence')))
            assert actual==expected
            check['postimage_sha256']=digest(actual)
    for key in pre:
        if key not in target:assert state[key[0]][key[1]]==baseline[key[0]][key[1]]
    # Deterministic rerun from the same pre-correction probe; a rerun on an already
    # corrected state must fail its source guard, not apply/append twice.
    rerun=copy.deepcopy(initial);private_apply(rerun,existing+decisions);assert rerun==state
    already=copy.deepcopy(state)
    try:private_apply(already,existing+decisions)
    except ValueError as exc:already_error=str(exc);assert'preimage changed'in already_error
    else:raise AssertionError('already corrected state unexpectedly re-applied')
    assert already==state
    tampered=copy.deepcopy(initial);first=next(d for d in decisions if d['action']=='replace_relations');tampered[first['pi']][first['student']]['relations'].append({'type':'researched_membership','role':'postdoc','years':[2026],'sources':[]});tampered_before=copy.deepcopy(tampered)
    try:private_apply(tampered,existing+decisions)
    except ValueError as exc:tamper_error=str(exc);assert'preimage changed'in tamper_error
    else:raise AssertionError('changed source preimage unexpectedly admitted')
    assert tampered==tampered_before
    retained=[];after_degree=[]
    for case in cases:
        d=case['correction'];rs=d.get('relations',[]);degree={y for r in rs if r['role']=='phd_alumnus'for y in r['years']}
        for i,r in enumerate(rs):
            if r.get('years_basis')is None:retained.append({'case_id':case['case_id'],'name':case['name'],'relation_index':i,'relation':r})
            if degree and r['role']=='phd'and max(r['years'])>min(degree):after_degree.append({'case_id':case['case_id'],'name':case['name'],'completed_points':sorted(degree),'relation_index':i,'relation':r})
    result={'proposal_sha256':PROPOSAL_SHA,'probe_sha256':PROBE_SHA,'schema_errors':0,'all1127_whole_preimages_match':True,'unique_targets':True,'baseline_existing_correction_counts':baseline_counts,'combined_private_replay_counts':counts,'post_population':3971,'unaffected2847_members_equal_existing_corrections_baseline':True,'fresh_fixture_repeat_exactly_deterministic':True,'already_corrected_state_fails_closed_without_mutation':already_error,'tampered_preimage_fails_closed_before_mutation':tamper_error,'checks':checks,'retained_unclassified_relations':retained,'PhD_relations_after_owned_completed_point':after_degree}
    (BASE/'independent-temporal-structural-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k not in['checks','retained_unclassified_relations','PhD_relations_after_owned_completed_point']}),flush=True)
    print('retained unclassified',len(retained),'PhD-after-owned-degree leads',len(after_degree),flush=True)


def source_check():
    from bs4 import BeautifulSoup
    q,_=frozen();byhash=collections.defaultdict(list)
    for ci,case in enumerate(q['cases']):
        d=case['correction']
        for ri,rel in enumerate(d.get('relations',[])):
            for si,src in enumerate(rel['sources']):byhash[src['sha256']].append((ci,ri,si,'active',src))
        for si,src in enumerate(d.get('evidence',[])):
            if isinstance(src,dict)and src.get('sha256')and src.get('quote'):byhash[src['sha256']].append((ci,None,si,'evidence',src))
    index=collections.defaultdict(list);cons=[]
    for name in ('student-recall-captures.sqlite','school-captures.sqlite','labpage-audit-captures.sqlite','labpage-captures.sqlite','relation-captures.sqlite','cs-related-captures.sqlite','thesis-captures.sqlite','few-students-captures.sqlite','gap-captures.sqlite','listings-captures.sqlite'):
        path=P.data(name,'epfl')
        if not path.exists():continue
        con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True);cons.append(con)
        tabs={z[0]for z in con.execute("select name from sqlite_master where type='table'")}
        for table in ('captures','live'):
            if table not in tabs:continue
            cols={z[1]for z in con.execute('pragma table_info('+table+')')}
            if'sha256'not in cols:continue
            bc='raw_zlib'if'raw_zlib'in cols else'content';uc='url'if'url'in cols else'page_url';keep=[c for c in ['sha256',uc,'capture_url','fetched_at','observed','status','http_status','original_sha256','matches_original']if c in cols]
            hashes=list(byhash)
            for start in range(0,len(hashes),400):
                hs=hashes[start:start+400]
                for row in con.execute('select '+','.join(keep)+' from '+table+' where sha256 in ('+','.join('?'for _ in hs)+')',hs):
                    md=dict(zip(keep,row));index[md['sha256']].append((con,str(path.resolve()),table,bc,md))
    missing=[];quote_failures=[];url_unmatched=[];receipts=[];quote_modes=collections.Counter();person_leads=[]
    def raw_for(h):
        path=BASE/'legacy-source-bytes'/h
        if path.exists():
            raw=path.read_bytes()
            if hashlib.sha256(raw).hexdigest()==h:return raw,str(path)
        for con,p,tb,bc,md in index[h]:
            for(blob,)in con.execute('select '+bc+' from '+tb+' where sha256=?',(h,)):
                if not blob:continue
                raw=blob if isinstance(blob,bytes)else blob.encode();vs=[raw]
                for dec in(zlib.decompress,gzip.decompress):
                    try:vs.append(dec(raw))
                    except Exception:pass
                for raw in vs:
                    if hashlib.sha256(raw).hexdigest()==h:return raw,p
        return None,None
    for hi,(h,uses)in enumerate(sorted(byhash.items())):
        raw,location=raw_for(h)
        if raw is None:missing.append({'sha256':h,'uses':[(x[0],x[1],x[3])for x in uses]});continue
        assert hashlib.sha256(raw).hexdigest()==h
        text=raw.decode('utf8',errors='replace');normraw=ws(text);visible=None;normvisible=None;decoded_json=None
        rows=[md for _,p,tb,bc,md in index[h]];receipt={'sha256':h,'exact_original_bytes_verified':True,'body_location':location,'registered_observations':rows,'uses':len(uses)};receipts.append(receipt)
        for ci,ri,si,kind,src in uses:
            url=src.get('url','');quote=src['quote'];mode=None
            assert urlsplit(url).scheme in{'http','https'}and urlsplit(url).hostname
            if quote in text:mode='literal_raw'
            elif ws(quote)in normraw:mode='whitespace_normalized_raw'
            else:
                if visible is None:
                    soup=BeautifulSoup(text,'html.parser')
                    for n in soup(['script','style','noscript']):n.decompose()
                    visible=' '.join(soup.get_text(' ',strip=True).split());normvisible=ws(visible)
                if quote in visible or ws(quote)in normvisible:mode='literal_or_whitespace_normalized_DOM'
            if mode is None and('…'in quote or'...'in quote):
                parts=[ws(t)for t in re.split(r'…|\.\.\.',quote)if t.strip()]
                for candidate,label in[(normraw,'ordered_literal_raw_excerpts'),(normvisible or'','ordered_literal_DOM_excerpts')]:
                    pos=0;ok=len(parts)>1
                    for part in parts:
                        j=candidate.find(part,pos)
                        if j<0:ok=False;break
                        pos=j+len(part)
                    if ok:mode=label;break
            if mode is None:
                quote_failures.append({'case_index':ci,'case_id':q['cases'][ci]['case_id'],'relation_index':ri,'kind':kind,'source_index':si,'sha256':h,'quote':quote})
            else:quote_modes[mode]+=1
            known={u for md in rows for key in['url','page_url','capture_url']if(u:=md.get(key))}
            if url not in known:
                # Fragment-only changes are retained as a qualified receipt, not
                # silently treated as an exact requested URL match.
                fragment_match=any(urlsplit(u)._replace(fragment='')==urlsplit(url)._replace(fragment='')for u in known)
                url_unmatched.append({'case_index':ci,'case_id':q['cases'][ci]['case_id'],'relation_index':ri,'kind':kind,'sha256':h,'cited_url':url,'known_urls':sorted(known),'fragment_only_match':fragment_match})
        if hi%50==0:print('source_hashes_checked',hi+1,'of',len(byhash),flush=True)
    result={'proposal_sha256':PROPOSAL_SHA,'hashes_requested':len(byhash),'exact_original_hashes_verified':len(receipts),'missing_hashes':missing,'quote_verification_modes':dict(quote_modes),'quote_failures':quote_failures,'citation_URL_receipt_mismatches':url_unmatched,'source_receipts':receipts}
    (BASE/'independent-temporal-source-provenance-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:(len(v)if isinstance(v,list)else v)for k,v in result.items()if k!='source_receipts'}),flush=True)
    for con in cons:con.close()

def metadata_check():
    # Only institutional identity, title, degree type, director, DOI and date fields
    # are parsed. Abstracts, full texts and technical thesis material are omitted.
    from lxml import etree
    import unicodedata
    def norm(v):return' '.join(sorted(re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKD',v).encode('ascii','ignore').decode().lower())))
    q,probe=frozen();collection=load_collection=gzip.open(P.data('collection.json.gz','epfl'),'rt');people=json.load(collection)['people'];collection.close();people={p['id']:p for p in people};pis=load(P.data('pis.json','epfl'));pi_aliases={p['pi']:list(set([p['pi']]+p.get('names',[])+[people[i]['name']for i in p.get('personIds',[])if i in people]))for p in pis};cache={};checks=[];leads=[]
    for case in q['cases']:
        for ri,rel in enumerate(case['correction'].get('relations',[])):
            if rel.get('years_basis')!='explicit_institutional_doctoral_thesis_issue_event':continue
            h=rel['sources'][0]['sha256']
            if h not in cache:
                raw=(BASE/'legacy-source-bytes'/h).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
                
                if b'<datafield'not in raw and b':datafield'not in raw:
                    cache[h]=[];checks.append(dict(case_id=case['case_id'],relation_index=ri,sha256=h,format='institutional_HTML_or_JSON_requires_separate_review'));continue
                root=etree.fromstring(raw,etree.XMLParser(resolve_entities=False,huge_tree=True));records=[]
                for rec in root.xpath("//*[local-name()='record' and *[local-name()='datafield']]"):
                    fields=collections.defaultdict(list)
                    for f in rec.xpath("./*[local-name()='datafield']"):
                        tag=f.get('tag')
                        if tag not in ['024','245','260','502','700','720']:continue
                        sub=collections.defaultdict(list)
                        for s in f:sub[s.get('code')].append(''.join(s.itertext()))
                        fields[tag].append(dict(sub))
                    records.append(dict(fields))
                cache[h]=records
            matches=[r for r in cache[h]if any(norm(' '.join(f.get('a',[])))==norm(rel['title'])for f in r.get('245',[]))]
            result=dict(case_id=case['case_id'],relation_index=ri,sha256=h,title=rel['title'],candidate_records=len(matches))
            if len(matches)!=1:leads.append(result);checks.append(result);continue
            data=matches[0];pre=case['pre_correction_member'];ids=[pre['person']]+pre.get('merged',[]);ps=[people[i]for i in ids if i in people];scipers={re.search(r'/([0-9]{6})(?:[/?#]|$)',p.get('profileUrl')or'').group(1)for p in ps if re.search(r'/([0-9]{6})(?:[/?#]|$)',p.get('profileUrl')or'')};authors=[v for f in data.get('700',[])for v in f.get('a',[])];asc={v for f in data.get('700',[])for v in f.get('g',[])};names=[case['name']]+pre.get('aliases',[])+[p['name']for p in ps];same_sciper=bool(scipers&asc);same_full_name=any(norm(n)==norm(a)for n in names for a in authors)
            years={int(y)for f in data.get('260',[])for v in f.get('c',[])for y in re.findall(r'\b(?:19|20)\d{2}\b',v)};epfl=any('epfl'in v.lower()for f in data.get('260',[])for v in f.get('b',[]));directors=[v for f in data.get('720',[])for v in f.get('a',[])];pi=case['correction']['pi'];director_match=any(norm(a)==norm(n)for a in pi_aliases.get(pi,[pi])for n in directors);roletext=' '.join(v for f in data.get('502',[])for v in f.get('a',[]));basis_ok=rel['type']=='thesis_adviser'and rel['role']=='phd'and rel.get('degree_conferral_not_asserted')and rel.get('programme_span_not_asserted');dates_ok=set(rel['years'])<=years
            result.update(author_names=authors,author_SCIPER=sorted(asc),existing_SCIPER=sorted(scipers),same_existing_SCIPER=same_sciper,exact_existing_full_author_form=same_full_name,printed_issue_years=sorted(years),replacement_years=rel['years'],institution_EPFL=epfl,director_names=directors,PI_exact_token_name_in_directors=director_match,director_role_text=roletext,typed_thesis_event_semantics=bool(basis_ok),dates_match_printed_issue=dates_ok,doi=[v for f in data.get('024',[])if'doi'in f.get('2',[])for v in f.get('a',[])])
            result['automatic_source_checks_pass']=bool((same_sciper or same_full_name)and director_match and epfl and dates_ok and basis_ok)
            if not result['automatic_source_checks_pass']:leads.append(result)
            checks.append(result)
    out=dict(proposal_sha256=PROPOSAL_SHA,metadata_events_checked=len(checks),metadata_only_no_full_thesis_inspection=True,checks=checks,manual_review_leads=leads)
    (BASE/'independent-temporal-metadata-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('metadata events',len(checks),'manual leads',len(leads),flush=True)


def html_metadata_check():
    import os,json,gzip,re,hashlib,unicodedata,collections
    from pathlib import Path
    from urllib.parse import urlsplit,parse_qs
    from bs4 import BeautifulSoup
    import atlas_paths as P
    B=P.SCRATCH/'epfl-stage06-20261219';D=Path('reports/schools/epfl-stage06-20261219');Q=json.loads((D/'proposed-legacy-temporal-repairs.json').read_text());collection=json.load(gzip.open(P.data('collection.json.gz','epfl'),'rt'));people={p['id']:p for p in collection['people']};pis=json.loads(P.data('pis.json','epfl').read_text());pas={p['pi']:set([p['pi']]+p.get('names',[])+[people[i]['name']for i in p.get('personIds',[])if i in people])for p in pis}
    def norm(v):return' '.join(sorted(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',v).encode('ascii','ignore').decode().lower())))
    cache={};out=[]
    for c in Q['cases']:
     for ri,r in enumerate(c['correction'].get('relations',[])):
      if r.get('years_basis')!='explicit_institutional_doctoral_thesis_issue_event':continue
      h=r['sources'][0]['sha256'];raw=(B/'legacy-source-bytes'/h).read_bytes()
      if b'<datafield'in raw or b':datafield'in raw:continue
      assert hashlib.sha256(raw).hexdigest()==h
      if h not in cache:cache[h]=BeautifulSoup(raw.decode('utf8'),'html.parser')
      s=cache[h];titles=[a for a in s.select('.infoscience_title')if norm(a.get_text(' ',strip=True))==norm(r['title'])];x=dict(case_id=c['case_id'],name=c['name'],relation_index=ri,source_sha256=h,title=r['title'],title_entries=len(titles))
      if len(titles)!=1:out.append(x);continue
      p=titles[0].parent;authors=p.select('.infoscience_authors a');queries=[parse_qs(urlsplit(a.get('href','')).query).get('p',[''])[0]for a in authors];texts=[a.get_text(' ',strip=True)for a in authors];ns=[c['name']]+c['pre_correction_member'].get('aliases',[]);ids=[c['pre_correction_member']['person']]+c['pre_correction_member'].get('merged',[]);ns +=[people[i]['name']for i in ids if i in people];directors=queries[1:];author_ok=any(norm(n)==norm(queries[0])for n in ns)if queries else False;director_ok=any(norm(a)==norm(n)for a in pas[c['correction']['pi']]for n in directors);inst=p.select_one('.infoscience_publication_institution');date=p.select_one('.infoscience_publication_date');years=list(map(int,re.findall(r'\b(?:19|20)\d{2}\b',date.get_text())))if date else[];dirprinted='(Dir.)'in p.get_text(' ',strip=True)
      x.update(full_author_query=queries[:1],director_queries=directors,visible_names=texts,identity_existing_names=ns,exact_author_binding=author_ok,exact_native_PI_alias_director_binding=director_ok,printed_institution=inst.get_text(' ',strip=True)if inst else None,printed_years=years,replacement_years=r['years'],printed_Dir=dirprinted,source_quote=p.get_text(' ',strip=True),original_hrefs=[a.get('href')for a in authors]);x['source_checks_pass']=bool(author_ok and director_ok and inst and inst.get_text(strip=True)=='EPFL'and set(r['years'])<=set(years)and dirprinted);out.append(x)
    (B/'independent-temporal-html-metadata-results.json').write_text(json.dumps(dict(proposal_sha256=hashlib.sha256((D/'proposed-legacy-temporal-repairs.json').read_bytes()).hexdigest(),institutional_HTML_events=len(out),checks=out,manual_leads=[x for x in out if not x.get('source_checks_pass')]),ensure_ascii=False,indent=2)+'\n');print('HTML events',len(out),'leads',len([x for x in out if not x.get('source_checks_pass')]))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['structural','sources','metadata','html_metadata']);args=parser.parse_args()
    if args.stage=='structural':structural()
    elif args.stage=='sources':source_check()
    elif args.stage=='metadata':metadata_check()
    elif args.stage=='html_metadata':html_metadata_check()

if __name__=='__main__':main()
