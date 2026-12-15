"""Capture and record directly stated Jiao appointment evidence, with year precision."""
import hashlib
import json
import os
import sys
import zlib
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import school_config as S
import school_web as W

URL = 'https://events.udel.edu/event/cis-seminar-series-fall-2025-zhicheng-jiao-phd-brown-university'
BIO = 'Dr. Zhicheng Jiao is an Assistant Professor in the Department of Radiology at Brown University since 2021.'
PROFILE = 'https://vivo.brown.edu/display/zjiao3'
PROFILE_SHA = '79891b1814ff56965126da80f74ba9e598f02aeba232c0c94eb086fc11533f2b'
PROFILE_QUOTE = 'Zhicheng Jiao Assistant Professor of Radiology (Research)'

assert P.overlay_main() is not None, 'Use private source collection'
out = Path(os.environ['BROWN_REPORT'])
con = W.con('brown')
if '--capture' in sys.argv:
    assert S.host_use('brown', 'events.udel.edu') == 'live'
    result = W.live(con, URL)
    (out / 'jiao-capture-outcome.json').write_text(json.dumps(dict(url=URL, outcome=result), indent=2) + '\n')
    assert result and result[0] == 200, 'Native source access did not succeed'
row = con.execute('select fetched_at,status,sha256,raw_zlib from live where url=?', (URL,)).fetchone()
assert row and row[1] == 200
raw = zlib.decompress(row[3])
assert hashlib.sha256(raw).hexdigest() == row[2]
text = ' '.join(BeautifulSoup(raw, 'html.parser').stripped_strings)
assert BIO in text and 'September 12, 2025' in text
assert b'2025-09-12' in raw
source = dict(url=URL, sha256=row[2], observed=row[0], quote=BIO,
              source_event_date='2025-09-12', reviewed_by='codex-brown-stage4-20261214', reviewed_on='2026-12-14')
profile = con.execute('select fetched_at,raw_zlib from live where url=? and sha256=? and status=200', (PROFILE, PROFILE_SHA)).fetchone()
assert profile
profile_raw = zlib.decompress(profile[1])
assert hashlib.sha256(profile_raw).hexdigest() == PROFILE_SHA
assert PROFILE_QUOTE in ' '.join(BeautifulSoup(profile_raw, 'html.parser').stripped_strings)
proofs = [dict(source, kind='dated_official_speaker_biography', rank='Assistant Professor', supported_appointment_year=2025,
               proves_years=[2025], qualification='The dated official event names the professor at Brown in 2025; this is not a departure date.'),
          dict(url=PROFILE, sha256=PROFILE_SHA, quote=PROFILE_QUOTE, observed=profile[0],
               kind='named_official_faculty_profile', rank='research', supported_appointment_year=2026, proves_years=[2026],
               reviewed_by='codex-brown-stage4-20261214', reviewed_on='2026-12-14',
               qualification='The actual 2026 capture names the research professor. The prior addition quoted only the title and failed the native name check.')]
period = dict(start='2021', end=None, asof='2025-09-12', datePrecision='year', evidence=[source],
              reviewed_by='codex-brown-stage4-20261214', reviewed_on='2026-12-14',
              note='The official 2025 seminar biography explicitly says Assistant Professor at Brown since 2021. Start month/day is unknown, so the native boundary-year rule remains in force. The event confirms the role through its own date; no departure or later appointment continuity is inferred.')
decision = dict(name='Zhicheng Jiao', period=period, year_proofs=proofs, source_db=str(P.data('school-captures.sqlite', 'brown')))
(out / 'jiao-appointment-decision.json').write_text(json.dumps(decision, indent=2, ensure_ascii=False) + '\n')
if '--record' in sys.argv:
    target = P.reviewed_path('census-overrides-school.json', 'brown', code=Path(os.environ['BROWN_WORKTREE']))
    doc = json.loads(target.read_text())
    entry = doc.setdefault('Zhicheng Jiao', {})
    for field, additions in [('periods', [period]), ('year_proofs', proofs)]:
        entries = entry.setdefault(field, [])
        for item in additions:
            if item not in entries:
                entries.append(item)
    target.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
print(json.dumps(dict(url=URL, sha256=row[2], start='2021 (year precision)', confirmed_through='2025-09-12', direct_years=[2025, 2026])), flush=True)
