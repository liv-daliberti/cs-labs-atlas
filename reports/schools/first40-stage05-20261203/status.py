"""Assemble the original forty schools' stage 0–5 completion evidence.

Run with the project interpreter. Inputs are isolated audit artifacts, never
the older score table. A school is complete only when all six gates pass.
"""

import argparse
import collections
import csv
import datetime as dt
import json
from pathlib import Path


def assemble(source, baseline, output, proposals_source=None):
    schools = baseline['school_order']
    assert len(schools) == len(set(schools)) == 40
    results = []
    table = []
    for school in schools:
        receipt = json.loads((source / school / 'gates.json').read_text())
        assert receipt['school'] == school
        assert receipt['stable_inputs'], (school, receipt['changed_inputs'])
        gates = receipt['gates']
        assert set(gates) == set(map(str, range(6))), school
        assert all(gate['gate'] in {'pass', 'fail', 'waived'} for gate in gates.values()), school
        complete = all(gate['gate'] == 'pass' for gate in gates.values())
        assert complete == receipt['all_0_to_5_pass'], school
        findings = [dict(stage=int(stage), finding=item)
                    for stage, gate in gates.items()
                    for item in gate.get('unwaived_items', gate.get('items', []))]
        categories = collections.Counter()
        for item in findings:
            text = item['finding']
            category = ('missing_anchor' if ': no DBLP id' in text else
                        'zero_yield' if ': anchors yield 0 papers' in text else
                        'identity_audit' if 'identity audit' in text else 'other')
            categories[category] += 1
        proposal_path = (proposals_source or source) / school / 'identity-proposals.json'
        proposals = json.loads(proposal_path.read_text()) if proposal_path.exists() else {}
        unanchored = {row['finding'].split(': no DBLP id')[0] for row in findings
                      if ': no DBLP id' in row['finding']}
        result = dict(receipt, open_findings=findings, finding_counts=dict(categories),
                      openalex_candidates=len(set(proposals.get('auto', {})) & unanchored),
                      openalex_ambiguous=len(set(proposals.get('ambiguous', {})) & unanchored))
        results.append(result)
        table.append(dict(school=school, through_stage_5='PASS' if complete else 'OPEN',
                          **{f'stage_{stage}': gate['gate'] for stage, gate in gates.items()},
                          open_findings=len(findings), missing_anchor=categories['missing_anchor'],
                          zero_yield=categories['zero_yield'], identity_audit=categories['identity_audit'],
                          openalex_candidates=result['openalex_candidates'],
                          measured_at_utc=receipt['measured_at_utc']))
    summary = dict(generated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   target='All original 40 schools pass every gate 0 through 5, without waivers.',
                   schools=40, through_stage_5=sum(row['all_0_to_5_pass'] for row in results),
                   all_through_stage_4=all(all(row['gates'][str(s)]['gate'] == 'pass' for s in range(5))
                                           for row in results),
                   outstanding_schools=[row['school'] for row in results if not row['all_0_to_5_pass']],
                   finding_counts=dict(sum((collections.Counter(row['finding_counts']) for row in results),
                                           collections.Counter())),
                   openalex_candidates=sum(row['openalex_candidates'] for row in results),
                   caveat='Identity proposals and refreshed bibliography artifacts do not count as completed gates.',
                   identity_proposals_source=str(proposals_source or source),
                   source_directory=str(source), rows=results)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'status.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    with (output / 'status.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)
    print(json.dumps({key: value for key, value in summary.items() if key != 'rows'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent)
    parser.add_argument('--proposals-source', type=Path,
                        help='Original proposal artifacts; count only PIs still unanchored in the current audit.')
    args = parser.parse_args()
    assemble(args.source, json.loads(args.baseline.read_text()), args.output, args.proposals_source)
