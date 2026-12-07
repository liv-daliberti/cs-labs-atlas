"""Verify reviewed Rutgers author anchors and correlate official bibliographies by exact DOI/ORCID."""
import collections
import gzip
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import atlas_paths as P
from cs_related_candidates import school_test
from oa_identity_candidates import name_match
from pihier.common import ndoi
from pihier.names import Name

OUT=Path(os.environ['RUTGERS_REPORT'])
REVIEWER='codex-rutgers-papers-20261207'
def read(p):return json.loads(Path(p).read_text())
def jhash(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def main():
    private=Path(os.environ['RUTGERS_PRIVATE_ROOT']);code=OUT.parents[2]
    assert P.data('pis.json','rutgers').is_relative_to(private)
    baseline=read(OUT/'receipt.json')['inputs']['pis.json'];assert hashlib.sha256(Path(baseline['path']).read_bytes()).hexdigest()==baseline['sha256']
    pis=read(baseline['path']);assert len(pis)>0
    aliases=read(OUT/'name-aliases.json')
    for p in pis:p['names']=list(dict.fromkeys(p['names']+aliases.get(p['pi'],{}).get('aliases',[])))
    proposals=read(OUT/'identity-proposals.json');decisions=read(OUT/'review-decisions.json');assert decisions['automatic_proposals_reviewed']
    accepted={n:v['openalex'] for n,v in proposals['auto'].items() if n not in decisions.get('held',[])};accepted.update(decisions['accepted'])
    source=list(map(json.loads,gzip.open(OUT/'openalex-source-works.jsonl.gz','rt')))
    owned_records=OUT/'owned-doi-identity-records.json.gz'
    if owned_records.exists():
        source += [r['record'] for r in json.load(gzip.open(owned_records,'rt'))['records']]
    at_school=school_test('rutgers');by_aid=collections.defaultdict(list);all_by_aid=collections.defaultdict(list)
    for w in source:
        for a in w.get('authorships',[]):
            all_by_aid[(a.get('author') or {}).get('id')].append((w,a))
            if at_school(a):by_aid[(a.get('author') or {}).get('id')].append((w,a))
    persons=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons'];xml=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))
    path=P.reviewed_path('identity-bindings-school.json','rutgers',code=code);bindings=read(path) if path.exists() else {};review=[];alias_leads=[]
    owners={pid:p['pi'] for p in pis for pid in p.get('dblp',[])}
    for p in pis:
        name=p['pi'];ids=accepted.get(name,[]);matcher=Name(p['names']);proofs=[];dois=set();orcids=set()
        for aid in ids:
            assert aid.startswith('https://openalex.org/A'),aid
            assert aid not in p.get('notOpenAlex',[])+p.get('mixedOpenAlex',[]), ('Existing identity hold must remain effective',name,aid)
            works=[(w,a) for w,a in by_aid[aid] if matcher.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
            if not works and name in decisions.get('owned_bibliographies',{}):
                owned_dois={ndoi(d) for pid,proof in decisions['owned_bibliographies'][name].items() for pub in persons[pid]['pubs'] if not proof.get('publication_keys') or pub['key'] in proof['publication_keys'] for d in pub.get('dois',[])}
                works=[(w,a) for w,a in all_by_aid[aid] if ndoi(w.get('doi')) in owned_dois and matcher.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
            assert works,('No compatible original in-scope byline',name,aid)
            w,a=max(works,key=lambda pair:len(pair[1].get('raw_author_name') or ''))
            basis='Reviewed full byline, school ownership, field and bibliographic context; chartered Rutgers scope only' if at_school(a) else 'Owned named primary bibliography correlated by exact DOI with this compatible original author byline. Identity evidence only; this foreign affiliation does not prove a domestic appointment or paper affiliation.'
            proofs.append(dict(url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),sha256=jhash(w),quote=(a.get('raw_author_name') or '')+' | '+'; '.join(a.get('raw_affiliation_strings') or []),basis=basis))
            for w,a in works:
                if w.get('doi'):dois.add(ndoi(w['doi']))
                o=(a.get('author') or {}).get('orcid')
                if o:orcids.add(o.rsplit('/',1)[-1])
        b=bindings.setdefault(name,{}) if ids or name in bindings else None;chosen=[]
        if ids:
            b['openalex']=list(dict.fromkeys(b.get('openalex',[])+p.get('reviewedOpenAlex',[])+ids));b['openalex_evidence']=list({(e['url'],e['sha256']):e for e in b.get('openalex_evidence',[])+proofs}.values())
            if name in aliases:
                b['aliases']=list(dict.fromkeys(b.get('aliases',[])+aliases[name]['aliases']));b['publication_name_alias_source']=aliases[name]
            if name in decisions.get('primary_identity_review',{}):
                primary=decisions['primary_identity_review'][name];b['openalex_primary_evidence']=primary
                if primary.get('orcid'):b['orcid']=list(dict.fromkeys(b.get('orcid',[])+[primary['orcid']]))
            b.update(reviewed_by=REVIEWER,reviewed_on='2026-12-07',why='Source-reviewed author identity only; Rutgers institutional authorship, leadership dates, publication type and edition checks remain mandatory. No faculty date inferred from publication dates.')
            candidates=[]
            for pid,person in persons.items():
                if person.get('disambiguation') or not any(name_match(n,re.sub(r'\s+\d{4}$','',m),strict=True) for n in p['names'] for m in person['names']):continue
                overlap=sorted(dois & {ndoi(d) for pub in person['pubs'] for d in pub.get('dois',[])})
                common=sorted(orcids & set(person.get('orcid',[])))
                if (overlap or common) and (pid not in owners or owners[pid]==name):candidates.append((pid,person,overlap,common))
            preferred=decisions.get('preferred_dblp',{}).get(name)
            if preferred:candidates=[c for c in candidates if c[0]==preferred]
            if len(candidates)==1 and name not in decisions.get('hold_new_dblp',[]):
                pid,person,overlap,common=candidates[0];x=xml['profiles'][pid];assert hashlib.sha256(x['body'].encode()).hexdigest()==x['sha256']
                b['dblp']=list(dict.fromkeys(b.get('dblp',[])+p.get('dblp',[])+[pid]));owners[pid]=name;chosen=[pid]
                b['dblp_evidence']=dict(url=pid,dump=P.DBLP_DUMP_XML.name,sha256=x['sha256'],quote=re.search(r'<author[^>]*>.*?</author>',x['body'],re.S).group(),basis='Reviewed in-scope authorship correlated by exact DOI or matching independent bibliography ORCID',exact_dois=overlap,matching_orcids=common)
                # Only independently matching ORCIDs become trusted query targets.
                trusted=person.get('orcid',[]) if overlap else common
                if name in decisions.get('scoped_authors',{}):trusted=[]
                b['orcid']=list(dict.fromkeys(b.get('orcid',[])+p.get('orcid',[])+trusted))
                b['dblp_orcid_review']=dict(allowed=trusted,why='Identifier ownership is correlated through the exact named official bibliography and matching publications. Mixed provider clusters cannot use an unscoped ORCID shortcut.',evidence=[dict(orcid=o,url=pid,sha256=x['sha256'],quote='https://orcid.org/'+o) for o in trusted])
                if name in decisions.get('scoped_authors',{}):
                    scope={aid:sorted({w['id'] for w,a in by_aid[aid] if matcher.match(a.get('raw_author_name') or '') and ndoi(w.get('doi')) in {ndoi(d) for pub in person['pubs'] for d in pub.get('dois',[])}}) for aid in ids}
                    assert all(scope.values()),('Empty work scope',name)
                    b['openalex_work_scope']={**b.get('openalex_work_scope',{}),**{aid:sorted(set(ws)|set(b.get('openalex_work_scope',{}).get(aid,[]))) for aid,ws in scope.items()}}
                    b['openalex_scope_reason']=decisions['scoped_authors'][name]
                    b['orcid_drop']=list(dict.fromkeys(b.get('orcid_drop',[])+p.get('orcid',[])+[o for _w,_a in all_by_aid[aid] for o in [str((_a.get('author') or {}).get('orcid') or '').rsplit('/',1)[-1]] if o]))
                    b['orcid']=[]
                new_names=[re.sub(r'\s+\d{4}$','',n) for n in person['names'] if re.sub(r'\s+\d{4}$','',n) not in p['names']]
                if new_names:alias_leads.append(dict(pi=name,dblp=pid,aliases=new_names,source=b['dblp_evidence']))
        direct=decisions.get('owned_bibliographies',{}).get(name)
        if direct:
            b=bindings.setdefault(name,{})
            for pid,proof in direct.items():
                assert pid not in owners or owners[pid]==name,(name,pid,owners.get(pid))
                if proof.get('scope_only'):
                    b.setdefault('owned_bibliography_evidence',{})[pid]=proof
                    continue
                person=persons[pid];x=xml['profiles'][pid]
                assert hashlib.sha256(x['body'].encode()).hexdigest()==x['sha256']
                b['dblp']=list(dict.fromkeys(b.get('dblp',[])+[pid]));owners[pid]=name
                b.setdefault('owned_bibliography_evidence',{})[pid]=dict(proof,profile_sha256=x['sha256'])
                b['orcid']=list(dict.fromkeys(b.get('orcid',[])+person.get('orcid',[])))
                chosen.append(pid)
            if name in aliases:
                b['aliases']=list(dict.fromkeys(b.get('aliases',[])+aliases[name]['aliases']));b['publication_name_alias_source']=aliases[name]
            b.update(reviewed_by=REVIEWER,reviewed_on='2026-12-07',why='Owned named publication list correlated by multiple exact titles with the official bulk bibliography. Institutional affiliation and faculty dates remain independently required.')
        if b is not None and not b:bindings.pop(name,None)
        review.append(dict(pi=name,openalex=ids,dblp_added=chosen,status='reviewed_identity' if ids else 'held_source_identity',held_reason=decisions.get('hold_reasons',{}).get(name)))
    path.write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n')
    dst=P.data('identity-bindings-school.json','rutgers');assert dst.is_relative_to(private) and dst.parent.resolve().is_relative_to(private)
    if dst.is_symlink():dst.unlink()
    shutil.copy2(path,P.data_w('identity-bindings-school.json','rutgers'))
    (OUT/'identity-integration-review.json').write_text(json.dumps(review,indent=2,ensure_ascii=False)+'\n');(OUT/'publication-alias-leads.json').write_text(json.dumps(alias_leads,indent=2,ensure_ascii=False)+'\n')
    print('Source-verified author identities',sum(bool(r['openalex']) for r in review),'exact DOI/ORCID bibliography links',sum(bool(r['dblp_added']) for r in review),'held',sum(not r['openalex'] for r in review))
if __name__=='__main__':main()
