"""Collapse the same person's rows from two sibling slots of one department and half-year (UNC catalog undergraduate + graduate pages).

listing_rows.py writes one row per (person, listing capture). A department that is read from two catalog pages that list the same faculty (UNC: the undergraduate and the
graduate department page) therefore has two rows per person and half-year. This keeps one: the key is (dept, year, half, surname, first initial, rank), so a page that
spells 'Stanley Ahalt' where the other prints 'Stan Ahalt' collapses, while a person printed under two different ranks keeps both rows. The first row in slot order stays;
`also_slots` lists the other slots that printed the person. Writes rows.json in place and the before/after counts to rows-dedupe.json next to it; run it after listing_rows.py.

usage: listing_rows_dedupe.py <key>
"""
import collections, json, re, sys

import atlas_paths as P  # noqa: E402


def key_of(r):
    toks = re.sub(r'\([^)]*\)', ' ', r['name']).replace('.', ' ').split()
    suffix = {'jr', 'sr', 'ii', 'iii', 'iv'}
    toks = [t for t in toks if t.lower() not in suffix]
    return (r['dept'], r['year'], r['half'], toks[-1].lower() if toks else '', toks[0][:1].lower() if toks else '', r['rank'])


def dedupe(rows):
    kept, index = [], {}
    for r in rows:
        k = key_of(r)
        if k in index:
            first = kept[index[k]]
            if r['slot'] != first['slot'] and r['slot'] not in first.setdefault('also_slots', []):
                first['also_slots'].append(r['slot'])
            continue
        index[k] = len(kept)
        kept.append(r)
    return kept


def main(key):
    path = P.data('rows.json', key)
    rows = json.loads(path.read_text())
    out = dedupe(rows)
    per = lambda rs: {d: len(v) for d, v in sorted(collections.Counter(r['dept'] for r in rs).items())}  # noqa: E731
    stats = dict(rows_before=len(rows), rows_after=len(out), per_dept_before=per(rows), per_dept_after=per(out))
    path.write_text(json.dumps(out, indent=0, ensure_ascii=False))
    P.data_w('rows-dedupe.json', key).write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats))


if __name__ == '__main__':
    main(sys.argv[1])
