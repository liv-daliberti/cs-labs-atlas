"""Apply source-worker reviewed owned identities in a private SNU overlay."""
import collections
import gzip
import hashlib
import json
import sqlite3
import zlib

import atlas_paths as P
import census_overrides as CO
import oa_identity_school as OA
from title_only_binding import name_compatible


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    root = P.SCRATCH / 'snu-papers-20261209'
    assert P.CODE.resolve() == (root / 'private-snu').resolve()
    baseline = {p['pi']: p for p in json.loads((root / 'canonical-before/snu/pis.json').read_text())}
    current = CO.section('snu')
    persons_path = P.data('dblp-dump-persons-school.json.gz', 'snu')
    persons = json.load(gzip.open(persons_path, 'rt'))['persons']
    verdict = json.loads((root / 'reviewed-identities.json').read_text())
    bindings, accepted = {}, collections.defaultdict(list)
    ids = json.loads(P.data('dblp-ids.json', 'snu').read_text())
    homes = json.loads((root / 'homepage-identifier-proposals.json').read_text())
    assert homes['source_persons_sha256'] == sha(persons_path)
    db = sqlite3.connect(P.data('school-captures.sqlite', 'snu'))

    def admit(name, pid, why, evidence, aliases=()):
        assert name in baseline and pid in persons
        assert not any(current.get(name, {}).get(k) for k in ('exclude', 'no_identity', 'no_papers'))
        assert not any(pid in p.get('dblp', []) for n, p in baseline.items() if n != name), (name, pid)
        rec = persons[pid]
        assert hashlib.sha256(rec['xml'].encode()).hexdigest() == rec['sha256']
        e = bindings.setdefault(name, {})
        e['dblp'] = list(dict.fromkeys(baseline[name]['dblp'] + e.get('dblp', []) + [pid]))
        e['orcid'] = list(dict.fromkeys(baseline[name].get('orcid', []) + e.get('orcid', []) + rec.get('orcid', [])))
        if aliases:
            e['aliases'] = list(dict.fromkeys(list(current.get(name, {}).get('aliases', [])) + e.get('aliases', []) + list(aliases)))
        e['why_dblp'] = '2026-12-09 source-worker review under SNU D-0064: ' + why
        e.setdefault('dblp_evidence', []).append(dict(evidence, person_url=pid, person_sha256=rec['sha256']))
        accepted[name].append(dict(pid=pid, why=why, evidence=evidence))

    for name, row in ids.items():
        if row.get('pid'):
            rec = persons[row['pid']]
            assert row['sha256'] == rec['sha256']
            assert row['quote'] in rec['xml'] or row['quote'] in rec['affiliations']
            admit(name, row['pid'], 'Preserved prior positive or charter-allowed stock ' + row['basis'],
                  {k: row[k] for k in ('url', 'sha256', 'quote', 'dump')})
    spellings = json.loads((root / 'self-spellings-review.json').read_text())
    for row in homes['proposals']:
        if [row['pi'], row['pid']] not in verdict['owned']:
            continue
        page = row['page']
        digest, body = db.execute('select sha256,raw_zlib from live where url=? and status=200', (page['url'],)).fetchone()
        assert hashlib.sha256(zlib.decompress(body)).hexdigest() == digest == page['sha256']
        assert name_compatible(persons[row['pid']]['names'], row['named_aliases'])
        evidence = dict(url=page['url'], sha256=digest, quote='; '.join(e.get('quote', '') or e['kind'] for e in row['evidence']),
                        proofs=row['evidence'], title_keys=[p['key'] for p in row['title_review'] or []])
        admit(row['pi'], row['pid'], 'Named owned page: ' + ', '.join(e['kind'] for e in row['evidence']), evidence,
              (spellings.get(row['pi']) or {}).get('aliases', []))
    primary = json.loads((root / 'primary-email-proposals.json').read_text())
    for row in primary['proposals']:
        if [row['pi'], row['pid'], row['publication']['key']] not in verdict['primary']:
            continue
        evidence = row['primary']
        arxiv = row['publication']['key'].split('abs-')[1].replace('-', '.')
        assert sha(root / 'primary-email-papers' / (arxiv + 'v1.pdf')) == evidence['sha256']
        assert hashlib.sha256(row['page1_text'].encode()).hexdigest() == evidence['text_sha256']
        contact = row['contact']
        digest, body = db.execute('select sha256,raw_zlib from live where url=? and status=200', (contact['evidence']['url'],)).fetchone()
        assert hashlib.sha256(zlib.decompress(body)).hexdigest() == digest == contact['evidence']['sha256']
        assert name_compatible(persons[row['pid']]['names'], contact['aliases'])
        admit(row['pi'], row['pid'], 'Official named faculty email appears on the primary paper author page; full title, byline and unique candidate publication checked.',
              dict(url=evidence['url'], sha256=evidence['sha256'], quote=contact['email'],
                   primary=evidence, official_contact=contact['evidence'], publication_key=row['publication']['key']),
              [contact['printed_name']] if contact['printed_name'] else [])
    # A PID must have one reviewed native owner, never a generic shared-lab transfer.
    owner = collections.defaultdict(set)
    for name, row in bindings.items():
        for pid in row['dblp']:
            owner[pid].add(name)
    assert all(len(names) == 1 for names in owner.values())
    # Exact reviewed ORCID + strict full byline + retained institutional authorship.
    stats_path = P.data('oa-author-stats.json.gz', 'snu')
    stats = json.load(gzip.open(stats_path, 'rt'))['authors']
    decisions = {}
    for name, entry in bindings.items():
        aliases = baseline[name]['names'] + entry.get('aliases', [])
        matches = {aid: a for aid, a in stats.items() if set(entry.get('orcid', [])) & set(a.get('orcids', {}))
                   and name_compatible(list(a.get('raw', {})), aliases)}
        if len(matches) == 1:
            aid, a = next(iter(matches.items()))
            decisions[name] = dict(openalex=[aid], why='Exact reviewed ORCID and full byline on a school-affiliated author; source-worker checked original institutional authorship.',
                                   reviewed_orcid=sorted(set(entry['orcid']) & set(a['orcids'])), school_works=a['n'])
    evidence = OA.evidence('snu', {a for d in decisions.values() for a in d['openalex']})
    for name, decision in decisions.items():
        entry = bindings[name]
        assert all(a in evidence for a in decision['openalex'])
        entry['openalex'] = list(dict.fromkeys(baseline[name].get('reviewedOpenAlex', []) + list(current.get(name, {}).get('openalex', [])) + decision['openalex']))
        entry['why_openalex'] = decision['why']
        entry['openalex_evidence'] = list(current.get(name, {}).get('openalex_evidence', [])) + [evidence[a] for a in decision['openalex']]
    P.data_w('identity-bindings-school.json', 'snu').write_text(json.dumps(bindings, ensure_ascii=False, indent=1) + '\n')
    P.data_w('openalex-identity-review.json', 'snu').write_text(json.dumps(dict(school='snu', decisions=decisions), ensure_ascii=False, indent=1) + '\n')
    audit = dict(school='snu', worker='codex-snu-source-20261209', independent=False, verdict=verdict,
                 source_persons_sha256=sha(persons_path), strong_dblp=dict(accepted), openalex=decisions,
                 openalex_evidence=evidence, stats_sha256=sha(stats_path), canonical_writes=False)
    (root / 'identity-application.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
    (root / 'appointment-review.json').write_text(json.dumps(dict(school='snu', accepted=[],
        why='Preserve all existing source-dated appointment observations; no interpolation, new period or physical-person merge in this paper recovery.'), indent=2) + '\n')
    print(json.dumps(dict(people_with_reviewed_pid=len(bindings), openalex=len(decisions))))


if __name__ == '__main__':
    main()
