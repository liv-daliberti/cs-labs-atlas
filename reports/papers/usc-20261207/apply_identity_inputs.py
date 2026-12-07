"""Apply source-reviewed USC identities with exact per-work restrictions for weak clusters."""
import collections
import gzip
import hashlib
import json
import os
import re
from pathlib import Path
import atlas_paths as P
from pihier.common import ndoi,norm_title,work_sha
from pihier.names import Name
OUT=Path(os.environ['USC_REPORT'])
SESSION='codex-usc-papers-20261207'
def main():
    targets=json.loads((OUT/'query-targets.json').read_text());decisions=json.loads((OUT/'review-decisions.json').read_text());mapping=json.loads((OUT/'faculty-entry-map.json').read_text())['canonical_for'];people=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons'];xml=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))['profiles'];originals={p['pi']:p for p in json.loads((OUT/'native-before/pis.json').read_text())};candidates={x['pi']:x for x in json.loads((OUT/'identity-evidence.json').read_text())};by_id=collections.defaultdict(dict)
    for fn in ['openalex-source-works.jsonl.gz','author-query-records.jsonl.gz']:
        for line in gzip.open(OUT/fn,'rt'):
            obj=json.loads(line);w=obj.get('record',obj)
            for a in w.get('authorships',[]):
                aid=(a.get('author')or{}).get('id')
                if aid:by_id[aid][w['id']]=(w,a)
    for r in json.load(gzip.open(OUT/'identifier-gap-responses.json.gz','rt')):
        for w in r['response'].get('results',[]):
            for a in w.get('authorships',[]):
                aid=(a.get('author')or{}).get('id')
                if aid:by_id[aid][w['id']]=(w,a)
    groups=collections.defaultdict(list)
    for p in targets:groups[mapping[p['pi']]].append(p)
    index=json.loads((OUT/'primary-source-index.json').read_text())['sources'];bindings={};reviews=[]
    for canonical,group in groups.items():
        ids=sorted({aid for p in group for aid in p['reviewedOpenAlex']});pids=sorted({pid for p in group for pid in p['dblp']});restricted={aid for p in group for aid in p['scope_to_owned_bibliography']};names=list(dict.fromkeys(n for p in group for n in p['names']));matcher=Name(names);ds={ndoi(d)for p in group for d in p['owned_dois']};ts={t for p in group for t in p['owned_titles']};reviewed_ws={w for p in group for w in p.get('reviewed_source_work_ids',[])};evidence=[];scopes={};all_orcids=set();held={a for p in group for a in decisions[p['pi']]['held_source_clusters']};rejected_pids={r['pid']for p in group for r in candidates[p['pi']]['profiles']} - set(pids)
        for p in group:all_orcids.update(originals[p['pi']].get('orcid',[]))
        for pid in pids:all_orcids.update(people[pid].get('orcid',[]))
        for aid in ids:
            pairs=[(w,a)for w,a in by_id[aid].values()if matcher.match(a.get('raw_author_name')or(a.get('author')or{}).get('display_name')or'')];assert pairs,('No original matching author byline',canonical,aid)
            supported=[(w,a)for w,a in pairs if aid not in restricted or w['id']in reviewed_ws or ndoi(w.get('doi'))in ds or norm_title(w.get('title')or'')in ts]
            if restricted:scopes[aid]=sorted({w['id']for w,a in supported})
            w,a=(supported or pairs)[0];evidence.append(dict(url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),sha256=work_sha(w),quote=(a.get('raw_author_name')or'')+' | '+'; '.join(a.get('raw_affiliation_strings')or[]),basis='Individually reviewed proper bibliography DOI/title correlation or named primary role and owned publication source; provider ID does not replace USC date/affiliation/genre checks.',scope='individually-reviewed-work-only'if aid in restricted else'reviewed-author-identity'))
            if restricted:
                for _,a in pairs:
                    if(a.get('author')or{}).get('orcid'):all_orcids.add(a['author']['orcid'].rsplit('/',1)[-1])
        b=dict(openalex=ids,dblp=pids,aliases=[n for n in names if n!=canonical],orcid=[],openalex_evidence=evidence,reviewed_by=SESSION,reviewed_on='2026-12-07',why='Named identity review only. Full bibliography spans all affiliations; native USC affiliation, appointment, independent-PI scope, paper genre and edition guards remain binding. All original faculty labels and collection IDs are conserved.')
        if rejected_pids:b['dblp_drop']=sorted(rejected_pids)
        if held:b['mixed_openalex']=sorted(held-set(ids));b['mixed_openalex_why']='Uncorroborated or conflicting provider split clusters cannot anchor identity; independently owned bibliography matching remains available.'
        if pids:
            proofs=[]
            for pid in pids:
                r=xml[pid];assert hashlib.sha256(r['body'].encode()).hexdigest()==r['sha256'];proofs.append(dict(url=pid,dump=P.DBLP_DUMP_XML.name,sha256=r['sha256'],quote=re.search(r'<author[^>]*>.*?</author>',r['body'],re.S).group(),basis='Individually reviewed original authorships and exact proper-profile DOI matches, or independent owned list title correlation. Unassigned/mixed namesake profiles excluded.'))
            b['dblp_evidence']=proofs
        primary=[s for s in index if any(s['pi']==p['pi']for p in group)and(s['url'].endswith('.pdf')or'/profile/'in s['url']or s['url']in ['https://the-xiaohuichen.github.io/publications/','https://sites.google.com/site/xintonghomepage/','https://angelamzhou.github.io/','https://neilsiegel.usc.edu/contributions-to-the-literature/','http://www.tkskwork.org/bio-and-cv/'])]
        b['primary_sources']=[dict(url=s['url'],sha256=s['sha256'],original_file=s['source_file'])for s in primary]
        owned_review=json.loads((OUT/'owned-publication-review.json').read_text())
        b['owned_bibliography_evidence']=[e for e in owned_review if any(e['pi']==p['pi']for p in group)]
        if restricted:b.update(openalex_work_scope=scopes,openalex_scope_reason='Every ID is explicitly enumerated. Restricted split IDs require exact independently owned publication support or an explicitly enumerated individually reviewed original supported by distinctive primary program ownership and exact faculty byline; unscoped reviewed IDs retain their matching original source works. Empty scope is an intentional hold, including publisher-dated pre2016 Redekopp records.',orcid_drop=sorted(all_orcids))
        bindings[canonical]=b;reviews.append(dict(pi=canonical,source_entries=[p['pi']for p in group],openalex=ids,dblp=pids,restricted_ids=sorted(restricted),scope_sizes={k:len(v)for k,v in scopes.items()},primary_sources=b['primary_sources']))
    path=P.reviewed_path('identity-bindings-school.json','usc',code=OUT.parents[2]);path.write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n');(OUT/'identity-integration-review.json').write_text(json.dumps(reviews,indent=2,ensure_ascii=False)+'\n');print('Reviewed bindings for',len(bindings),'faculty; original entries',len(targets),'work-scoped faculty',sum('openalex_work_scope'in x for x in bindings.values()),flush=True)
if __name__=='__main__':main()
