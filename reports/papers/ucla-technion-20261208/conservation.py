"""Compare each original PI-paper link by exact work identifiers, including editions."""
import argparse
import collections
import gzip
import json
from pathlib import Path

import atlas_paths as P
from pi_hierarchy import ndoi


def rows(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


def identifiers(paper):
    result = set()
    for row in [paper] + paper.get('editions', []):
        if row.get('doi'):
            result.add(('doi', ndoi(row['doi'])))
        for field in ('oa', 'work'):
            if row.get(field):
                result.add((field, str(row[field])))
    return result


def compare(school, out):
    root = P.SCRATCH / 'ucla-technion-papers-20261208'
    old = rows(root / 'baseline' / f'{school}-lab_papers.jsonl.gz')
    current = rows(P.data('lab_papers.jsonl.gz', school))
    by_pi = collections.defaultdict(set)
    for paper in current:
        by_pi[paper['pi']].update(identifiers(paper))
    missing = [paper for paper in old if not identifiers(paper).intersection(by_pi[paper['pi']])]
    result = dict(school=school, original_links=len(old), trial_links=len(current),
                  original_links_retained=len(old) - len(missing), unmatched_original_links=missing,
                  unexplained_original_link_losses=len(missing),
                  interpretation='Exact identifiers include retained editions. Unmatched links require source review; no loss is automatically explained or approved.')
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{school}-conservation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'unmatched_original_links'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['ucla', 'technion'])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    compare(args.school, args.out)
