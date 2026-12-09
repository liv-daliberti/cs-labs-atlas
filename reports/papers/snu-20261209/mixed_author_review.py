"""Hold broad propagation from a potentially conflated SNU author cluster."""
import hashlib
import json

import atlas_paths as P
from cs_related_candidates import works

root = P.SCRATCH / 'snu-papers-20261209'
assert P.CODE.resolve() == (root / 'private-snu').resolve()
name, aid = 'Jae-Joon KIM', 'https://openalex.org/A5003219699'
retained = root / 'mixed-author-source.json'
record = (json.loads(retained.read_text()) if retained.exists()
          else next(w for w in works('snu') if w['id'] == 'https://openalex.org/W4378619129'))
assert record['doi'].lower().endswith('10.1002/cncr.34892')
author = next(a for a in record['authorships'] if a['author']['id'] == aid)
assert any('Internal Medicine' in s for s in author['raw_affiliation_strings'])
source_sha = hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
assert source_sha == '0ea0ab23ba7b8009b7bf15ed241a8f2d817940964b65b5cfca9799355acf4a39'
path = P.data_w('identity-bindings-school.json', 'snu')
bindings = json.loads(path.read_text())
entry = bindings[name]
assert entry['dblp'] == ['https://dblp.org/pid/79/6708']
assert entry['orcid'] == ['0000-0001-5175-8258']
reason = ('Pending conflation review: this cluster also credits an unowned clinical drug trial to the same full byline, '
          'with only medical-department affiliations. The owned official profile is an ECE circuit laboratory. '
          'The cluster and its propagated ORCID are held as broad paper anchors; the owned PID and its exact per-work '
          'DOI/title evidence remain usable. This is not a negative judgment about the owned ORCID or the entire cluster.')
review = dict(decision='owned_per_work_only', why=reason, reviewed_by='codex-snu-source-20261209',
              evidence=dict(url=record['id'].replace('https://openalex.org/', 'https://api.openalex.org/works/'),
                            sha256=source_sha, quote=' | '.join(author['raw_affiliation_strings'])),
              official_contact=entry['dblp_evidence'][0]['official_contact'])
entry.update(openalex=[], mixed_openalex=[aid], orcid_drop=list(entry['orcid']),
             why_orcid_drop=reason, why_openalex=reason, source_owned_publication_review=review)
entry['held_openalex_evidence'] = entry.get('held_openalex_evidence') or entry.get('openalex_evidence') or []
entry['openalex_evidence'] = []
path.write_text(json.dumps(bindings, ensure_ascii=False, indent=1) + '\n')
path = P.data_w('openalex-identity-review.json', 'snu')
decisions = json.loads(path.read_text())
held = decisions['decisions'].pop(name, None) or decisions['held'][name]['previous_proposal']
decisions['held'] = {name: dict(previous_proposal=held, review=review)}
path.write_text(json.dumps(decisions, ensure_ascii=False, indent=1) + '\n')
path = root / 'identity-application.json'
audit = json.loads(path.read_text())
audit['openalex'].pop(name, None)
audit['held_openalex_clusters'] = {name: review}
path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
(root / 'mixed-author-source.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
(root / 'mixed-author-review.json').write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(pi=name, held_author=aid, source_sha256=source_sha, attribution='owned_per_work_only')))
