"""Publish the final native integration receipt alongside the discovery snapshot."""
import collections
import csv
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P

OUT = Path(os.environ['TAU_REPORT'])
RECIPE = Path(os.environ['TAU_TABLE_DIR'])


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def main():
    result = json.loads((OUT/'integration-result.json').read_text())
    before = {p['pi']: p for p in json.loads((OUT/'native-before-integration'/'pis.json').read_text())}
    after = json.loads(P.data('pis.json', 'tau').read_text())
    with (OUT/'papers-flagged.csv').open() as f:
        flags = list(csv.DictReader(f))
    by_pi = collections.defaultdict(collections.Counter)
    for r in flags:
        by_pi[r['pi']][r['integration_status']] += 1
    summaries = [dict(pi=p['pi'], native_before=before[p['pi']]['counts']['labPapers'],
                      native_after=p['counts']['labPapers'], admitted_discovery_records=by_pi[p['pi']]['admitted_native'],
                      flagged_discovery_records=by_pi[p['pi']]['flagged_not_admitted']) for p in sorted(after, key=lambda p:p['pi'])]
    for name, data in [('integration-lab-summary.csv', summaries),
                       ('labs-without-admitted-papers.csv',[r for r in summaries if not r['native_after']])]:
        with (OUT/name).open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(summaries[0]))
            w.writeheader()
            w.writerows(data)
    readme = OUT/'README.md'
    text = readme.read_text()
    if '## Native integration' not in text:
        lead, rest = text.split('\n',1)
        section = f'''

## Native integration

The rebuilt Tel Aviv native package contains **{result['pi_paper_links_after']:,} PI–paper links across {result['labs_with_papers_after']} of 108 labs**, up from {result['pi_paper_links_before']} links across {result['labs_with_papers_before']} labs. It contains {result['unique_native_works']:,} distinct native works. All {result['original_links_preserved']} original links, all faculty and all student records were preserved. Publication identities were reviewed against the retained school, name, ORCID and official DBLP XML evidence; conflated author clusters remain explicitly marked.

[Updated progress table](../../schools/easy-wins-20261126/table.md) · [Every discovery record and its current flags](papers-flagged.csv) · [Native counts by lab](integration-lab-summary.csv) · [Labs still without admitted papers](labs-without-admitted-papers.csv) · [Integration receipt](integration-result.json)

Every one of the {sum(result['discovery_flags'].values()):,} discovery associations has an integration status. {result['discovery_flags'].get('admitted_native',0):,} match admitted native records; {result['discovery_flags'].get('flagged_not_admitted',0):,} remain flagged. The native rebuild can also recover initial-only bylines that the original strict-name discovery did not list. Flagged rows retain their original discovery evidence and identify namesake/mixed clusters, unbound identities, affiliation questions, appointment-year proof, possible alternate versions, or other builder filters. These are review leads, not waived attribution rules.

The original discovery snapshot below is retained with its original counts and source hashes.
'''
        text = lead+section+rest
    text = text.replace('The recovery preserves every original native link and leaves canonical reviewed evidence, built packages, catalogs, progress scores and gates unchanged.',
                        'The initial discovery pass preserved every original native link and left canonical reviewed evidence, built packages, catalogs, progress scores and gates unchanged. The native integration documented above subsequently applied reviewed identities and the regular builder.')
    readme.write_text(text)
    paths = {n: P.data(n,'tau') for n in ['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz',
                                                'identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']}
    paths.update({n: OUT/n for n in ['papers-flagged.csv','integration-result.json','integration-lab-summary.csv','labs-without-admitted-papers.csv','native-validation.json','receipt.json','papers.csv','source-paper-records.csv','lab-summary.csv','dblp-persons.json.gz','openalex-source-works.jsonl.gz','identity-proposals.json','review-decisions.json','named-year-source-review.json','late-proposals.json','late-review.json','late-source-works.jsonl.gz','identity-integration-review.json','trial-preservation.json']})
    paths.update({'table/'+n: RECIPE/n for n in ['table.md','table.csv','table.txt','snapshot.json','snapshot-ranked.json','onboarding-snapshot.json']})
    manifest = {n: dict(path=str(path), sha256=digest(path), bytes=path.stat().st_size) for n,path in paths.items()}
    (OUT/'integration-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
