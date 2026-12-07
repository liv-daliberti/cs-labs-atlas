"""Prepare original byline and bibliography correlation evidence for human/model review."""
import collections
import gzip
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
from cs_related_candidates import school_test
from oa_identity_candidates import name_match
from pihier.common import ndoi

OUT = Path(os.environ['UCR_REPORT'])


def main():
    pis = json.loads(P.data('pis.json', 'ucr').read_text())
    aliases = json.loads((OUT / 'name-aliases.json').read_text())
    people = json.load(gzip.open(OUT / 'dblp-persons.json.gz', 'rt'))['persons']
    props = json.loads((OUT / 'identity-proposals.json').read_text())
    stats = json.load(gzip.open(P.data('oa-author-stats.json.gz', 'ucr'), 'rt'))['authors']
    by_id = collections.defaultdict(list)
    by_pi = collections.defaultdict(set)
    source = []
    at_school = school_test('ucr')
    for line in gzip.open(OUT / 'openalex-source-works.jsonl.gz', 'rt'):
        w = json.loads(line)
        source.append(w)
        for a in w.get('authorships', []):
            aid = (a.get('author') or {}).get('id')
            if aid and at_school(a):
                by_id[aid].append((w,a))
    db_dois = {pid:{ndoi(d) for pub in per['pubs'] for d in pub.get('dois', [])} for pid,per in people.items()}
    report = []
    for p in pis:
        n = p['pi']
        names = p['names'] + aliases.get(n, {}).get('aliases', [])
        profiles = []
        for pid, per in people.items():
            if per.get('disambiguation') or not any(name_match(a,re.sub(r'\s+\d{4}$','',b),strict=True) for a in names for b in per['names']):
                continue
            school_urls = [u for u in per.get('urls', []) if (urlsplit(u).hostname or '').endswith('.ucr.edu')]
            profiles.append(dict(pid=pid,names=per['names'],orcid=per.get('orcid'),urls=per.get('urls'),affiliations=per.get('affiliations'),school_urls=school_urls,papers_2016_2026=sum(2016<=int(pub.get('year') or 0)<=2026 for pub in per['pubs'])))
        ids = set(props['auto'].get(n, {}).get('openalex', [])) | {r['id'] for r in props['ambiguous'].get(n, [])}
        # Include 1–2-work source clusters, but never treat discovery as acceptance.
        for aid, pairs in by_id.items():
            if any(name_match(a,(b.get('raw_author_name') or (b.get('author') or {}).get('display_name') or ''),strict=True) for a in names for _,b in pairs):
                ids.add(aid)
        clusters = []
        for aid in sorted(ids):
            pairs = [(w,a) for w,a in by_id[aid] if any(name_match(nm,a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '',strict=True) for nm in names)]
            ds = {ndoi(w.get('doi')) for w,a in pairs if w.get('doi')}
            matches = [dict(pid=q['pid'],exact_dois=sorted(ds & db_dois[q['pid']])) for q in profiles if ds & db_dois[q['pid']]]
            ix=sorted(set([0,len(pairs)//2,len(pairs)-1])) if pairs else []
            examples=[dict(work=pairs[i][0]['id'],title=pairs[i][0].get('title'),date=pairs[i][0].get('publication_date'),doi=pairs[i][0].get('doi'),raw_name=pairs[i][1].get('raw_author_name'),affiliations=pairs[i][1].get('raw_affiliation_strings'),orcid=(pairs[i][1].get('author') or {}).get('orcid'),byline=[a.get('raw_author_name') for a in pairs[i][0].get('authorships', [])][:15]) for i in ix]
            clusters.append(dict(id=aid,source_school_works=len(pairs),stats=stats.get(aid),dblp_matches=matches,examples=examples))
        report.append(dict(pi=n,profiles=profiles,clusters=clusters))
        print(n,'profiles',[(q['pid'].split('/pid/')[1],bool(q['school_urls'])) for q in profiles], 'clusters',[(q['id'].split('/')[-1],q['source_school_works'],[(m['pid'].split('/pid/')[1],len(m['exact_dois'])) for m in q['dblp_matches']]) for q in clusters],flush=True)
    (OUT/'identity-evidence.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('Review evidence prepared for',len(report),'faculty; no identities accepted',flush=True)


if __name__=='__main__':
    main()
