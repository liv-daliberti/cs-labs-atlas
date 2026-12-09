"""Apply the explicitly reviewed appointment clauses from retained official profiles.

This is a source-worker review, not an independent accuracy or stage-4 closeout.
Only the named passages below are accepted; extractor suggestions are not inputs.
"""
import hashlib
import json
import re
import zlib

import atlas_paths as P
import census_overrides as CO
import school_web as W

ACCEPT = {
    'James Allan': ('james-allan', '1994', 'Professor Allan joined the Computer Science Department of the University of Massachusetts Amherst in 1994'),
    'David A. Mix Barrington': ('david-mix-barrington', '1986', 'Professor Barrington has been on the faculty of the University of Massachusetts Amherst since 1986'),
    'Yuriy Brun': ('yuriy-brun', '2012', 'Yuriy Brun joined the Manning College of Information and Computer Sciences (CICS) at the University of Massachusetts Amherst as an assistant professor in 2012'),
    'Brian Levine': ('brian-levine', '1999', 'Levine joined the Manning College of Information and Computer Sciences (CICS) at the University of Massachusetts Amherst as an assistant professor in 1999'),
    'Andrew McGregor': ('andrew-mcgregor', '2009', 'McGregor joined the Manning College of Information and Computer Sciences (CICS) at the University of Massachusetts Amherst in Spring 2009 as an assistant professor'),
    'Alexandra Meliou': ('alexandra-meliou', '2012', 'Meliou joined the Manning College of Information and Computer Sciences (CICS) at the University of Massachusetts Amherst as an assistant professor in Fall 2012'),
    'Prashant Shenoy': ('prashant-shenoy', '1998', 'Shenoy has been on the faculty of the University of Massachusetts Amherst since 1998'),
    'Arun Venkataramani': ('arun-venkataramani', '2005', 'Arun Venkataramani joined the faculty of the Manning College of Information and Computer Sciences (CICS) at the University of Massachusetts Amherst in 2005 as an assistant professor'),
    'Chip Weems': ('chip-weems', '1984', 'Weems has been on the faculty of the University of Massachusetts Amherst since 1984'),
    'Jack Wileden': ('jack-wileden', '1978', 'Jack Wileden has been on the faculty of the University of Massachusetts Amherst since 1978'),
    'Hamed Zamani': ('hamed-zamani', '2020', 'Zamani joined the Manning College of Information and Computer Sciences (CICS) at UMass Amherst as an assistant professor in 2020'),
    'Shlomo Zilberstein': ('shlomo-zilberstein', '1993', 'Zilberstein joined the Manning College of Information and Computer Sciences at UMass Amherst as assistant professor in 1993'),
    'Bruno Castro da Silva': ('bruno-castro-da-silva', '2021', 'Da Silva joined the faculty of the Manning College of Information and Computer Sciences (CICS) as an assistant professor in 2021'),
    'Subhransu Maji': ('subhransu-maji', '2014', 'In Fall 2014, he joined the Manning College of Information and Computer Sciences at the University of Massachusetts, Amherst as an assistant professor'),
    'Neha Makhija': ('neha-makhija', '2025', 'Neha joined the Manning College of Information and Computer Sciences (CICS) as an Assistant Professor in Fall 2025'),
    'Andrew McCallum': ('andrew-mccallum', '2002', 'McCallum joined the faculty of the Manning College of Information and Computer Sciences (CICS) as a research associate professor in 2002 and became an associate professor in 2003'),
    'Laura Haas': ('laura-haas', '2017', 'Laura Haas is a Professor in the Manning College of Information and Computer Sciences at the University of Massachusetts Amherst, joining the university in 2017'),
    'Dan Sheldon': ('dan-sheldon', '2012', 'Sheldon joined the College of Information and Computer Sciences at the University of Massachusetts as an assistant professor in 2012. His appointment is a Five College joint faculty position shared by UMass Amherst and Mount Holyoke College.'),
    'Don Towsley': ('don-towsley', '1976', 'Towsley joined the faculty at the University of Massachusetts in the Department of Electrical and Computer Engineering in 1976, and moved to the Manning College of Information and Computer Sciences in 1986.'),
    'Grant Van Horn': ('grant-van-horn', '2023', 'In the fall of 2023 he joined the College of Information and Computer Sciences at the University of Massachusetts, Amherst as an Assistant Professor.'),
}


def main():
    root = P.SCRATCH / 'umass-papers-20261209'
    assert P.CODE.resolve() == (root / 'private-umass').resolve()
    path = P.data_w('identity-bindings-school.json', 'umass')
    bindings = json.loads(path.read_text()) if path.exists() else {}
    current = CO.section('umass')
    db = W.con('umass')
    audit = []
    for name, (slug, year, quote) in ACCEPT.items():
        assert not any(current.get(name, {}).get(k) for k in ('exclude', 'no_identity', 'no_papers'))
        url = 'https://www.cics.umass.edu/about/directory/' + slug
        sha, raw_z, ct, at = db.execute('select sha256,raw_zlib,content_type,fetched_at from live where url=? and status=200', (url,)).fetchone()
        raw = zlib.decompress(raw_z)
        assert hashlib.sha256(raw).hexdigest() == sha
        text = ' '.join(W.flat(W.extract.blocks(raw, ct, url)).split())
        assert quote in text, (name, quote)
        # The source is the named CICS profile, not a system-level UMass page.
        assert 'University of Massachusetts Amherst' in text
        assert re.search(r'(?i)professor|faculty', quote)
        evidence = dict(url=url, sha256=sha, quote=quote, observed=at[:10], kind='official_faculty_appointment_statement')
        period = dict(start=year, end=None, asof=at[:10], datePrecision='year',
                      evidence=[evidence], reviewed='codex-umass-source-20261209',
                      note='Explicit same-campus faculty start on the named official CICS profile; current listing retained. Year precision preserves boundary-year uncertainty. No listing interpolation.')
        entry = bindings.setdefault(name, {})
        assert not entry.get('periods') or entry['periods'] == [period]
        entry['periods'] = [period]
        audit.append(dict(name=name, period=period, raw_bytes=len(raw), source_verified=True,
                          source_store=str(W.db_path('umass'))))
    path.write_text(json.dumps(bindings, ensure_ascii=False, indent=1) + '\n')
    (root / 'appointment-review.json').write_text(json.dumps(dict(school='umass', reviewer='codex-umass-source-20261209', independent=False,
                                                                  accepted=audit, held=['Ina Fiterau Brostean: joining clause lacks faculty rank', 'Cameron Musco: joining clause lacks faculty rank']), indent=2) + '\n')
    print(json.dumps(dict(reviewed_appointment_starts=len(audit))))


if __name__ == '__main__':
    main()
