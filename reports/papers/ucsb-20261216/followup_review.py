"""Explicitly reviewed appointment sources; stage before applying to frozen data."""
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import zlib
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
from pihier.periods import _override_period_id


def main():
    run = Path(os.environ['UCSB_RUN_DIR'])
    captures = sqlite3.connect(run / 'followup-sources.sqlite')
    sec = json.loads(P.data('census-overrides-school.json', 'ucsb').read_text())
    review = json.loads(P.data('openalex-identity-review.json', 'ucsb').read_text())
    source_text = run / 'source-text'
    source_text.mkdir(exist_ok=True)

    def evidence(url, quote, *, archive=False, pdf=False):
        table, column = ('captures', 'capture_url') if archive else ('live', 'url')
        sha, compressed = captures.execute(
            f'select sha256,raw_zlib from {table} where {column}=?', (url,)).fetchone()
        raw = zlib.decompress(compressed)
        assert hashlib.sha256(raw).hexdigest() == sha
        if pdf:
            assert raw.startswith(b'%PDF')
            target = source_text / (sha + '.pdf')
            target.write_bytes(raw)
            text = subprocess.check_output(['pdftotext', '-raw', str(target), '-'], text=True)
        else:
            text = BeautifulSoup(raw.decode('utf-8', errors='replace'), 'html.parser').get_text(' ', strip=True)
        assert quote in ' '.join(text.split()) or quote in raw.decode('utf-8', errors='replace'), (url, quote)
        return dict(url=url, sha256=sha, quote=quote,
                    **({'extraction': 'pdftotext -raw'} if pdf else {}))

    def period(name, start, sources, asof='2026-12-16', note=None):
        sec.setdefault(name, {})['periods'] = [dict(
            start=start, end=None, asof=asof,
            datePrecision='month' if len(start) == 7 else 'year',
            evidence=[dict(e, kind='faculty_start_explicit_reviewed') for e in sources],
            note=note or 'Explicit faculty-start statement and current faculty context; no dates inferred from repeated roster appearances.')]

    period('Forrest Brewer', '1988', [evidence('https://iee.ucsb.edu/people/faculty/forrest-brewer',
                                             'Forrest Brewer joined the UCSB faculty in 1988')])
    period('Igor Mezic', '1995', [evidence('https://iee.ucsb.edu/people/faculty/igor-mezic',
                                        'Before coming to UC Santa Barbara in 1995, he was a Postdoctoral Research Fellow at the University of Warwick, UK.')],
           note='Official current UCSB faculty biography explicitly dates arrival to 1995 and separately records a Harvard appointment in 2000–2001, before this study window. It does not date UCSB lab leadership.')
    period('Xu Yang', '2012-07', [evidence('https://sites.google.com/site/xuyangmath/',
                                         'Assistant Professor, Department of Mathematics , University of California, Santa Barbara , 7/2012--6/2016;'),
                                 evidence('https://sites.google.com/site/xuyangmath/',
                                          'Professor, Department of Mathematics , University of California, Santa Barbara , since 7/2020;')])
    period('Alan Murray', '2015', [evidence('https://www.geog.ucsb.edu/people/faculty/alan-murray',
                                          'prior to his return to UC Santa Barbara at the end of 2015.')],
           note='His current official faculty biography explicitly dates his return to the end of 2015. A campus awards article says 2016; the discrepancy is retained here and affects no pre-2016 paper admission. No month or day inferred.')
    norah_pdf = 'https://ap.ucsb.edu/news.and.announcements/newsletters/2014.fall.pdf'
    period('Norah E. Dunbar', '2014', [
        evidence(norah_pdf, 'New Faculty 2014 Thirty two new Senate faculty members will join UCSB during the upcoming year.', pdf=True),
        evidence(norah_pdf, 'Norah Dunbar, Professor, Communication', pdf=True),
        evidence('https://www.comm.ucsb.edu/people/norah-dunbar', 'Dr. Dunbar is a Professor of Communication at UCSB')],
        note='The named Professor of Communication row is in the explicit New Faculty 2014 arrival announcement, not an ordinary roster. The current official profile corroborates the same faculty role. No grant date or teaching date supplies the start.')
    period('James B. Rawlings', '2018', [
        evidence('https://chemengr.ucsb.edu/news/jim-rawlings-joins-ucsb-chemical-engineering-fall-2018',
                 'Professor Jim Rawlings Joins UCSB Chemical Engineering Fall 2018'),
        evidence('https://chemengr.ucsb.edu/people/james-b-rawlings',
                 '2018 Mellichamp Process Control Chair, University of California, Santa Barbara')],
        note='The original departmental arrival announcement and the current individual profile both date the UCSB chair to 2018. The separate 2016 National Academy election is not a UCSB start date.')
    period('Bassam Bamieh', '1998', [
        evidence('https://ewh.ieee.org/r7/montreal/cis/mtlcismeetmini.html',
                 'He joined the UCSB College of Engineering faculty in 1998'),
        evidence('https://orcid.org/0000-0001-9237-4613/public-record.json',
                 'Professor of Mechanical Engineering at the University of California, Santa Barbara')],
        note='The named Bassam Bamieh speaker biography explicitly supplies the 1998 faculty start; the same named public record corroborates his current UCSB faculty role. Neither PhD nor postdoc dates are used.')
    period('Behrooz Parhami', '1988', [
        evidence('https://web.ece.ucsb.edu/~parhami/cv.htm',
                 '1988-2023 Professor, Dept. Electrical & Computer Engineering, Univ. of California, Santa Barbara (UCSB).'),
        evidence('https://web.ece.ucsb.edu/~parhami/cv.htm',
                 '2023- Now Distinguished Professor, Dept. Electrical & Computer Engineering, UCSB.')],
        asof='2024-09-22',
        note='The owned CV is explicitly last updated 2024 September 22. Current ECE calls him Professor Emeritus. Preserve the last confirmed ordinary appointment; do not extend the CV through 2025–2026 or invent a retirement date.')
    qian_archive = 'https://web.archive.org/web/20240606041849id_/https://www.engineering.ucsb.edu/sites/default/files/Meet_Our_New_Faculty.pdf'
    period('Qian Yu', '2023-07', [evidence(qian_archive,
        'Joining the faculty of UCSB’s Electrical and Computer Engineer- ing Department in July 2023 felt like a homecoming of sorts to new assistant professor Qian Yu.',
        archive=True, pdf=True)],
        note='The original archived College of Engineering introduction explicitly dates Qian Yu’s faculty arrival to July 2023 and identifies his USC PhD, MIT degrees, Princeton postdoc and information-theory research. The current ECE/CS faculty observations separately confirm his current role.')
    original = json.loads((run / 'original-dblp-identities.json').read_text())['16/3790-1']
    assert '0000-0002-2034-5941' in original['xml'] and 'University of Southern California' in original['xml']
    qian = sec['Qian Yu']
    qian.update(dblp=['https://dblp.org/pid/16/3790-1'], orcid=['0000-0002-2034-5941'],
                why_dblp='Reviewed person-specific information-theory identity: the primary UCSB faculty introduction identifies the USC PhD, Princeton postdoc and exact research context; the compatible-name dump person lists USC and the same ORCID as the exact 2023 UCSB/Princeton information-theory authorship. The first CS roster date 2026 was not his faculty start. No global OpenAlex cluster is adopted.',
                identity_evidence=[dict(url=original['url'], sha256=original['sha256'],
                                        quote='https://orcid.org/0000-0002-2034-5941', source=original['dump'])])
    # This positive low-volume proposal carried a different person's ORCID.
    # Keep the provider cluster mixed and demand per-work proof.
    mismatch = evidence('https://orcid.org/0009-0009-8211-4135/public-record.json', 'Tomas Francisco Acuña Gonzalez')
    gonzalez = sec.setdefault('Teofilo F. Gonzalez', {})
    gonzalez['mixed_openalex'] = ['https://openalex.org/A5075781836']
    gonzalez['why_mixed_openalex'] = 'The provider labels the authorship Teofilo F. Gonzalez but assigns an ORCID whose own public record names Tomas Francisco Acuña Gonzalez. Do not inherit that ORCID or bind the global cluster. Books and editorial roles still need their ordinary work-level and genre checks.'
    gonzalez['identity_evidence'] = [mismatch]
    review['held']['Teofilo F. Gonzalez'] = gonzalez['why_mixed_openalex']
    for name, entry in sec.items():
        for appointment in entry.get('periods') or []:
            appointment.setdefault('id', _override_period_id(name, appointment))
    for name, value in [('census-overrides-school.json', sec), ('openalex-identity-review.json', review)]:
        if '--stage-only' in sys.argv:
            target = P.data(name, 'ucsb', root=Path.cwd(), layout='split')
        else:
            target = P.data_w(name, 'ucsb')
        target.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')
    if '--stage-only' not in sys.argv:
        target = sqlite3.connect(P.data_w('school-captures.sqlite', 'ucsb'))
        # The research copy began at the same frozen captures. Refuse to lose
        # any subsequently added or changed original scientific capture.
        for table, column in [('live', 'url'), ('captures', 'capture_url')]:
            for url, sha in target.execute(f'select {column},sha256 from {table}'):
                row = captures.execute(f'select sha256 from {table} where {column}=?', (url,)).fetchone()
                assert row and row[0] == sha, ('concurrent source change', url)
        captures.backup(target)
        target.close()
    print(json.dumps(dict(appointment_reviews=9, reviewed_dblp_bindings=1,
                          conflicting_orcid_hold=1, staged_only='--stage-only' in sys.argv)))


if __name__ == '__main__':
    main()
