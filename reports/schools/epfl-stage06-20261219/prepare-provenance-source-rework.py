"""Quarantine unrecovered old thesis text while retaining proven adviser events."""
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'


def main():
    report = Path.cwd() / 'reports/schools/epfl-stage06-20261219'
    proposal = json.loads((report / 'proposed-legacy-temporal-repairs.json').read_text())
    audit_path = BASE / 'independent-temporal-source-provenance-results.json'
    audit = json.loads(audit_path.read_text())
    assert hashlib.sha256((report / 'proposed-legacy-temporal-repairs.json').read_bytes()).hexdigest() == audit['proposal_sha256']
    removals = []; annotations = []; facts = []
    helpers=runpy.run_path(str(BASE/'recall_evidence.py'))
    for missing in audit['missing_hashes']:
        for index in sorted({use[0] for use in missing['uses']}):
            case = proposal['cases'][index]
            correction = case['correction']; pi, sid = correction['pi'], correction['student']
            sha = missing['sha256']
            old = [r for r in correction['relations'] if any(s['sha256'] == sha for s in r['sources'])]
            assert len(old) == 1
            alternatives = [r for r in correction['relations'] if r['type'] == 'thesis_adviser'
                            and set(old[0]['years']).issubset(r['years'])]
            if not alternatives:
                assert case['name'] == 'Nicolas Voirol' and pi == 'Viktor Kuncak'
                point = next(r for r in correction['relations'] if r['role'] == 'phd_alumnus' and r['years'] == [2019])
                assert point['sources'][0]['quote'] == 'Nicolas Voirol (2019)'
                assert point['sources'][1]['quote'] == 'Past EPFL PhD Students'
                relation = dict(type='researched_advising', role='phd', years=[2019],
                                years_basis='owned_personal_PI_doctoral_list_printed_completion_year',
                                programme_span_not_asserted=True, sources=point['sources'])
                facts.append(dict(pi=pi, student=sid, relation=relation)); alternatives = [relation]
            evidence = alternatives[0]['sources']
            for source in evidence:
                raw_path=BASE/'legacy-source-bytes'/source['sha256']
                if not raw_path.exists():
                    capture=helpers['original'](source['url'],source['sha256']);assert capture is not None,source
                    raw_path.write_bytes(capture['raw'])
                raw = raw_path.read_bytes()
                assert hashlib.sha256(raw).hexdigest() == source['sha256']
                # XML metadata preserves exact structural field quotes, whereas
                # the literal institutional profile uses its visible text.
                assert source['quote'] in raw.decode('utf-8', 'replace') or R.norm_text(source['quote']) in R.page_text(raw)
            removals.append(dict(pi=pi, student=sid, sha256=sha))
            annotations.append(dict(pi=pi, student=sid,
                                    reason_append=f'Old thesis-text citation {sha} was not recovered and is not asserted verified. Preserve its full original lineage in the frozen before-member; the separately hash-verified named-adviser metadata or owned personal doctoral-list event preserves the supported advising fact without fetching or interpreting the thesis text.',
                                    evidence=evidence))
    assert len(removals) == 11
    path = BASE / 'provenance-cohort-temporal-supplement.json'
    path.write_text(json.dumps(dict(status='proposed_exact_rework_requires_independent_review', facts=facts,
                                   holds=[], replace_pages=[], annotations=annotations, remove_source_hashes=removals,
                                   independent_provenance_findings_sha256=hashlib.sha256(audit_path.read_bytes()).hexdigest()),
                               indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(path), removed_unrecovered_observations=len(removals), explicit_owned_adviser_points=len(facts))))


if __name__ == '__main__':
    main()
