"""Review USC full-window query originals and retain qualified post-snapshot additions."""
import collections
import csv
import gzip
import json
import os
from pathlib import Path

import atlas_paths as P
import school_config as S
from cs_related_candidates import school_test
from pihier.common import NOT_PAPERS, TODAY, ndoi, norm_title, work_sha
from pihier.names import Name
from pihier.papers import not_a_paper
from pihier.periods import contains

OUT=Path(os.environ['USC_REPORT'])


def main():
    targets={p['pi']:p for p in json.loads((OUT/'query-targets.json').read_text())}
    report=json.loads((OUT/'takeover-bibliography-result.json').read_text())
    assert report['author_queries_exhausted']==183, 'Resume incomplete author queries before reconciliation'
    bp=P.reviewed_path('identity-bindings-school.json','usc',code=OUT.parents[2])
    bindings=json.loads(bp.read_text())
    overrides=json.loads(P.reviewed_path('census-overrides-school.json','usc',code=OUT.parents[2]).read_text())
    pp=P.reviewed_path('post-snapshot-works.json','usc',code=OUT.parents[2])
    post=json.loads(pp.read_text()) if pp.exists() else dict(works={})
    mapping=json.loads((OUT/'faculty-entry-map.json').read_text())['canonical_for']
    canonical_targets={}
    for name,p in targets.items():
        canonical=mapping[name];merged=canonical_targets.setdefault(canonical,{k:[]for k in ['names','listings','periods','reviewedOpenAlex','scope_to_owned_bibliography','owned_dois','owned_titles','reviewed_source_work_ids']})
        for k in merged:
            for v in p.get(k,[]):
                if v not in merged[k]:merged[k].append(v)
    at_school=school_test('usc');rows=[];seen=set();added=0;expanded=0;qualified=[]
    for line in gzip.open(OUT/'author-query-records.jsonl.gz','rt'):
        record=json.loads(line);source_pi=record['pi'];pi=mapping[source_pi];w=record['record'];p=canonical_targets[pi];b=bindings[pi]
        if (pi,w['id'])in seen:continue
        seen.add((pi,w['id']))
        year=int(w.get('publication_year')or 0);date=str(w.get('publication_date')or'')
        if not 2016<=year<=2026 or date>TODAY:continue
        matcher=Name(p['names']);restricted=set(p['scope_to_owned_bibliography'])
        owned=w['id']in set(p['reviewed_source_work_ids']) or ndoi(w.get('doi'))in set(p['owned_dois']) or norm_title(w.get('title')or'')in set(p['owned_titles'])
        authors=[a for a in w.get('authorships',[]) if (a.get('author')or{}).get('id')in p['reviewedOpenAlex'] and matcher.match(a.get('raw_author_name')or(a.get('author')or{}).get('display_name')or'') and at_school(a) and ((a.get('author')or{}).get('id')not in restricted or owned)]
        if not authors:continue
        venue=((w.get('primary_location')or{}).get('source')or{}).get('display_name')or''
        why='non_research_type' if w.get('type')in NOT_PAPERS|{'editorial','conference-abstract','study-registration'} else not_a_paper(dict(title=w.get('title')or'',type=w.get('type'),doi=ndoi(w.get('doi')),venue=venue,byline=[a.get('raw_author_name')or(a.get('author')or{}).get('display_name')or''for a in w.get('authorships',[])]))
        if venue.lower().strip()=='the conversation':why='journalistic_commentary'
        if not (w.get('title')or'').strip():why='missing_title'
        years={l['year']for l in p['listings']}|{int(str(r['observed'])[:4])for r in overrides.get(pi,{}).get('year_proofs',[])}
        periods=overrides.get(pi,{}).get('periods',[])+p.get('periods',[])
        dated=year in years or any(contains(q.get('start'),q.get('end'),date,asof=q.get('asof'))=='supported'for q in periods if q.get('start'))
        raw_strings=[s for a in authors for s in a.get('raw_affiliation_strings',[])if S.aff_rx('usc').search(s or'')]
        created_after=str(w.get('created_date')or'')[:10]>'2026-10-14'
        status='held_non_paper' if why else 'held_without_faculty_date' if not dated else 'held_without_literal_school_affiliation' if not raw_strings else 'reviewed_post_snapshot_addition' if created_after else 'existing_snapshot_identity_or_metadata_lead'
        if not why and 'openalex_work_scope'in b:
            for a in authors:
                aid=a['author']['id'];scope=b['openalex_work_scope'].setdefault(aid,[])
                if w['id']not in scope:scope.append(w['id']);expanded+=1
        if status=='existing_snapshot_identity_or_metadata_lead':
            qualified.append(dict(pi=pi,source_sha256=work_sha(w),record=w,eligibility='Reviewed name and author ID, literal USC affiliation, sourced faculty date and research genre; existing native checks will run independently.'))
        if status=='reviewed_post_snapshot_addition':
            a=next(a for a in authors if any(S.aff_rx('usc').search(s or'')for s in a.get('raw_affiliation_strings',[])))
            summary=dict(author_id=a['author']['id'],orcid=a['author'].get('orcid'),raw_author_name=a.get('raw_author_name'),position=a.get('author_position'),raw_affiliation=next(s for s in a.get('raw_affiliation_strings',[])if S.aff_rx('usc').search(s or'')),institutions=[x.get('display_name')for x in a.get('institutions',[])])
            post.setdefault('works',{})[w['id']+'|'+pi]=dict(pi=pi,work=w['id'],doi=w.get('doi'),title=w['title'],publication_date=date,created_date=w.get('created_date'),url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),sha256=work_sha(w),authorships=[summary],record=w,reviewed_by='codex-usc-papers-20261207',reviewed_on='2026-12-07',why='Original exhausted full-window author query: reviewed named identity, literal USC authorship, sourced faculty year/period, research genre and created after the frozen snapshot. Native edition and quality guards remain unchanged.')
            added+=1
        rows.append(dict(pi=pi,year=year,title=w.get('title'),doi=ndoi(w.get('doi')),openalex=w['id'],type=w.get('type'),paper_url='https://doi.org/'+ndoi(w['doi'])if w.get('doi')else w['id'],author_ids='; '.join(a['author']['id']for a in authors),raw_affiliations=json.dumps(raw_strings,ensure_ascii=False),publication_date=date,created_date=w.get('created_date'),faculty_date_supported=dated,source_sha256=work_sha(w),review_status=status,reason=why or''))
    with gzip.open(OUT/'pi-work-originals.jsonl.gz','wt')as f:
        for r in qualified:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    for b in bindings.values():
        for aid,ws in b.get('openalex_work_scope',{}).items():b['openalex_work_scope'][aid]=sorted(set(ws))
    bp.write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n');pp.write_text(json.dumps(post,indent=1,ensure_ascii=False)+'\n')
    with (OUT/'api-school-records.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    result=dict(faculty=179,source_faculty_entries=183,source_school_associations=len(rows),reviewed_post_snapshot_associations=added,source_verified_scope_additions=expanded,statuses=dict(collections.Counter(r['review_status']for r in rows)),qualified_pre_snapshot_associations=len(qualified),qualified_pre_snapshot_works=len({r['record']['id']for r in qualified}),no_frozen_snapshot_replacement=True)
    (OUT/'api-reconciliation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':main()
