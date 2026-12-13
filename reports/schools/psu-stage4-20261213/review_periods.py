"""Verify original sources and apply only reviewed spans covering every PI gap."""
import collections
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path

import pymupdf
import atlas_paths as P
import periods_school as PS
import school_web as W
import stage_gate as G


def source(dbs, spec):
    found = []
    for kind, db in dbs:
        if kind == 'live':
            found += [(u, sha, raw, ct, at) for u, sha, raw, ct, at in db.execute('select url,sha256,raw_zlib,content_type,fetched_at from live where status=200 and sha256=?', (spec['sha256'],))]
            found += [(u, sha, raw, ct, at) for u, sha, raw, ct, at in db.execute('select capture_url,sha256,raw_zlib,content_type,wayback_timestamp from captures where http_status=200 and sha256=?', (spec['sha256'],))]
        else:
            found += [(cap or u, sha, raw, ct, at) for u, cap, sha, raw, ct, at in db.execute('select url,capture_url,sha256,content,content_type,fetched_at from captures where status=200 and sha256=?', (spec['sha256'],))]
    if spec.get('url'):
        found = [row for row in found if row[0] == spec['url']]
    assert found, f'Original bytes missing: {spec["name"]}'
    url, sha, compressed, ct, captured = found[0]
    raw = zlib.decompress(compressed)
    assert hashlib.sha256(raw).hexdigest() == sha
    if raw.startswith(b'%PDF'):
        with pymupdf.open(stream=raw, filetype='pdf') as doc:
            texts = [' '.join(' '.join(p.get_text(sort=sort) for p in doc).split()) for sort in (False, True)]
    else:
        texts = [W.flat(W.extract.blocks(raw, ct, url))]
    assert any(spec['quote'] in text for text in texts), f'Quote missing: {spec["name"]}'
    for field in ('date_quote', 'move_quote'):
        if spec.get(field):
            assert any(spec[field] in text for text in texts), f'Source qualification missing ({field}): {spec["name"]}'
    observed = f'{captured[:4]}-{captured[4:6]}-{captured[6:8]}' if re.fullmatch(r'\d{14}', captured) else captured[:10]
    if spec.get('kind') == 'dated_official_document' and not spec.get('date_quote'):
        assert observed[:4] == spec['start'][:4], 'Archive year must be the original capture year'
    return dict(url=url, sha256=sha, quote=spec['quote'], observedAt=spec.get('asof') or observed,
                capturedAt=observed, kind=spec.get('kind', 'source_stated_professor_career_span'),
                **({'move_quote': spec['move_quote']} if spec.get('move_quote') else {}))


def main():
    report = Path(__file__).resolve().parent
    specs = json.loads((report / 'appointment-decisions.json').read_text())
    dbs = [('live', sqlite3.connect(P.data('school-captures.sqlite','psu').as_uri()+'?mode=ro',uri=True)),
           ('lab', sqlite3.connect(P.data('labpage-audit-captures.sqlite','psu').as_uri()+'?mode=ro',uri=True))]
    targets = {x['name']: x for x in PS.targets('psu')}
    census = {x['name']: x for x in G.pis_of('psu')}
    groups = collections.defaultdict(list)
    for spec in specs:
        evidence = source(dbs, spec)
        stop = int((spec['end'] or evidence['observedAt'])[:4])
        years = set(range(int(spec['start'][:4]), stop+1))
        groups[spec['name']].append((spec, evidence, years))
    periods, receipts = [], []
    for name, items in groups.items():
        gaps = G.span_gaps(census[name])
        covered = set().union(*(years for _, _, years in items))
        accepted = set(gaps) <= covered
        for i, (spec, evidence, years) in enumerate(items):
            receipts.append(dict(spec, source=evidence, gap_years_proven=sorted(set(gaps) & years),
                                 remaining_gap_years=sorted(set(gaps)-covered), accepted=accepted,
                                 original_bytes_sha256_verified=True, quote_verified_in_source=True))
            if not accepted:
                continue
            periods.append(dict(id='psu_s4_' + re.sub(r'[^a-z0-9]+','_',name.lower()).strip('_') + '_' + str(i),
                                personId=targets[name]['person'], name=name, school='psu', unitIds=[],
                                facultyStart=spec['start'], facultyEnd=spec['end'], facultyLastConfirmed=evidence['observedAt'],
                                ongoingAsOf=evidence['observedAt'] if spec['end'] is None else None,
                                labStart=None, labEnd=None, datePrecision=spec.get('precision','year'),
                                endDatePrecision=spec.get('precision','year') if spec['end'] else None,
                                evidence=[evidence], facultyPeriodStatus='supported_year' if spec.get('kind') in {'dated_official_news', 'dated_official_document'} else 'supported_span',
                                labPeriodStatus='unresolved', boundaryYearUncertain=True, boundaryMonthUncertain=True,
                                addedBy='codex-psu-s34-20261213', reviewed_on='2026-12-13', qualification=spec['why']))
    P.data_w('faculty-periods.json','psu').write_text(json.dumps(periods,indent=1,ensure_ascii=False)+'\n')
    (report/'source-review.json').write_text(json.dumps(receipts,indent=2,ensure_ascii=False)+'\n')
    bad, counts = G.g4('psu')
    (report/'period-gate-review.json').write_text(json.dumps(dict(open=len(bad),counts=counts,items=bad),indent=2)+'\n')
    print(json.dumps(dict(accepted_periods=len(periods),closed_pis=len({p['name'] for p in periods}),remaining_open=len(bad))))


if __name__ == '__main__':
    main()
