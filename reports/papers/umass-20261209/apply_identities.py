"""Apply the reviewed stock automatic identities; preserve unresolved PID proposals.

The source worker inspects automatic reasons and original institutional authorships.
This does not supply an independent accuracy audit or certify stage 5 complete.
"""
import gzip
import hashlib
import json
import re
import zlib
from urllib.parse import urlsplit, parse_qsl

from bs4 import BeautifulSoup
import atlas_paths as P
import census_overrides as CO
import oa_identity_school as OA
import school_web as W
from pi_hierarchy import toks


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def nurl(url):
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
         if not (k.startswith('utm_') or k in ('_gl', '_ga', '_gac'))]
    return p.netloc.lower(), p.path.rstrip('/'), tuple(sorted(q))


def main():
    root = P.SCRATCH / 'umass-papers-20261209'
    assert P.CODE.resolve() == (root / 'private-umass').resolve()
    path = P.data_w('identity-bindings-school.json', 'umass')
    bindings = json.loads(path.read_text())
    baseline = json.loads((root / 'canonical-before/umass/pis.json').read_text())
    ids = json.loads(P.data('dblp-ids.json', 'umass').read_text())
    dump = json.load(gzip.open(P.data('dblp-dump-persons-school.json.gz', 'umass'), 'rt'))
    current = CO.section('umass')
    allowed, held = {}, {}
    for p in baseline:
        name = p['pi']
        assert not any(current.get(name, {}).get(k) for k in ('exclude', 'no_identity', 'no_papers'))
        d = ids.get(name) or {}
        if d.get('pid'):
            assert d['basis'] in ('homepage_url', 'school_affiliation', 'homepage_link', 'orcid')
            rec = dump['persons'][d['pid']]
            assert d.get('quote') and (d['quote'] in rec['affiliations'] or any(u in d['quote'] for u in rec['urls']))
            e = bindings.setdefault(name, {})
            e.update(dblp=list(dict.fromkeys(p['dblp'] + [d['pid']])),
                     why_dblp='Preserved prior reviewed positive' if p['dblp'] else 'Stock strong DBLP rule: ' + d['basis'],
                     dblp_evidence={k: d[k] for k in ('url', 'dump', 'sha256', 'quote')})
            allowed[name] = e['dblp']
    # One additional explicit owned-homepage pair was read by the source worker.
    pairs = json.loads((root / 'homepage-pair-proposals.json').read_text())
    assert len(pairs) == 1 and pairs[0]['name'] == 'Katrin Erk' and pairs[0]['pid'] == 'https://dblp.org/pid/23/556'
    pair = pairs[0]
    db = W.con('umass')
    digest, body = db.execute('select sha256,raw_zlib from live where url=? and status=200', (pair['profile'],)).fetchone()
    raw = zlib.decompress(body)
    assert hashlib.sha256(raw).hexdigest() == digest == pair['profile_sha256']
    soup = BeautifulSoup(raw, 'html.parser')
    assert any(nurl(a['href']) == nurl(pair['homepage']) and re.fullmatch(r'(?i)website|homepage', a.get_text(strip=True))
               for a in soup.find_all('a', href=True))
    assert pair['dblp_homepage'] in dump['persons'][pair['pid']]['urls']
    assert nurl(pair['homepage']) == nurl(pair['dblp_homepage'])
    bindings.setdefault('Katrin Erk', {}).update(dblp=[pair['pid']], why_dblp='Named official CICS faculty profile links the identical personal homepage linked by this DBLP person. Only transport scheme and terminal slash differ.',
                                               dblp_evidence=dict(url=pair['profile'], sha256=digest, quote=pair['homepage'], kind='literal_named_profile_homepage_href'))
    allowed['Katrin Erk'] = [pair['pid']]
    # Prevent the native fallback from silently promoting any withheld candidate.
    # These are pending candidate exclusions, not assertions that the IDs are false.
    for p in baseline:
        name = p['pi']
        candidates = {pid for nm in p['names'] + [name] for pid in dump['by_name'].get(' '.join(toks(nm)), [])}
        pending = sorted(candidates - set(allowed.get(name) or []))
        if pending:
            e = bindings.setdefault(name, {})
            e['dblp_drop'] = sorted(set(current.get(name, {}).get('dblp_drop') or []) | set(pending))
            e['why_dblp_drop'] = 'Withheld candidate PIDs pending owned identity evidence; proposals retained in the original dump and collection report. This is not a negative identity judgment.'
            held[name] = pending
    proposals_path = P.data('openalex-identity-proposals.json', 'umass')
    proposals = json.loads(proposals_path.read_text())
    decisions = proposals['auto']
    assert decisions and all(d.get('auto') is True for d in decisions.values())
    evidence = OA.evidence('umass', {a for d in decisions.values() for a in d['openalex']})
    applied = {}
    for name, d in decisions.items():
        assert not any(current.get(name, {}).get(k) for k in ('exclude', 'no_identity', 'no_papers'))
        assert all(a in evidence for a in d['openalex']), name
        e = bindings.setdefault(name, {})
        prior = list(current.get(name, {}).get('openalex') or [])
        e['openalex'] = list(dict.fromkeys(prior + d['openalex']))
        e['why_openalex'] = 'Stock automatic institution-author rule, source-worker checked 2026-12-09: ' + d['why']
        e['openalex_evidence'] = list(current.get(name, {}).get('openalex_evidence') or []) + [evidence[a] for a in d['openalex']]
        applied[name] = dict(decision=d, evidence=[dict(evidence[a], author_id=a) for a in d['openalex']])
    path.write_text(json.dumps(bindings, ensure_ascii=False, indent=1) + '\n')
    P.data_w('openalex-identity-review.json', 'umass').write_text(json.dumps(dict(school='umass', decisions=decisions), ensure_ascii=False, indent=1) + '\n')
    audit = dict(school='umass', worker='codex-umass-source-20261209', independent=False,
                 proposal_sha256=sha(proposals_path), strong_dblp=allowed, pending_dblp=held,
                 literal_homepage_pair=pair, automatic_openalex=applied,
                 ambiguous_openalex=proposals['ambiguous'], unmatched_openalex=proposals['unmatched'])
    (root / 'identity-application.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(strong_dblp=len(allowed), automatic_openalex=len(applied), unresolved_dblp_people=len(held),
                          ambiguous_openalex=len(proposals['ambiguous']), unmatched_openalex=len(proposals['unmatched']))))


if __name__ == '__main__':
    main()
