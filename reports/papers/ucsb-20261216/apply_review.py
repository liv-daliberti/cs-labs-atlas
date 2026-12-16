"""Replay the named source reviews for the UCSB paper collection.

Run against the private overlay, after source collection. This records identity
and explicit appointment evidence, not an independent stage audit.
"""
import gzip
import hashlib
import json
import os
import sqlite3
import subprocess
import zlib
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
from pihier.periods import _override_period_id


def main():
    captures = sqlite3.connect(P.data('school-captures.sqlite', 'ucsb'))
    sec_path = P.data_w('census-overrides-school.json', 'ucsb')
    sec = json.loads(sec_path.read_text())
    proposals = json.loads(P.data('openalex-identity-proposals.json', 'ucsb').read_text())
    stats = json.loads(gzip.decompress(P.data('oa-author-stats.json.gz', 'ucsb').read_bytes()))['authors']
    decisions = {}

    def source(url, quote):
        status, sha, raw, fetched = captures.execute(
            'select status,sha256,raw_zlib,fetched_at from live where url=?', (url,)).fetchone()
        assert status == 200, (url, status)
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        text = ' '.join(BeautifulSoup(body.decode('utf-8'), 'html.parser').get_text(' ', strip=True).split())
        assert quote in text or quote in body.decode(errors='replace'), (url, quote)
        return dict(url=url, sha256=sha, quote=quote, observed=fetched[:10])

    # Read the raw byline names, venues and school-work counts in every proposal.
    # Murphy's cluster demonstrably mixes unrelated people. The single Gonzalez
    # work has no separately captured own-record corroboration yet.
    for name, decision in proposals['auto'].items():
        if name in {'Murphy Niu', 'Teofilo F. Gonzalez'}:
            continue
        d = dict(decision)
        d.update(reviewed_by='codex-ucsb-papers-20261216', reviewed_on='2026-12-16')
        d['why'] = ('Reviewed unique school-author match, including the reported raw full names and venues. '
                    'This binds an identity only; each work still needs its own type, appointment and UCSB-affiliation checks. '
                    + d['why'])
        evidence = []
        for aid in d['openalex']:
            for oid in (stats.get(aid) or {}).get('orcids') or {}:
                url = 'https://orcid.org/' + oid + '/public-record.json'
                row = captures.execute('select status,sha256,raw_zlib from live where url=?', (url,)).fetchone()
                if not row or row[0] != 200:
                    continue
                record = json.loads(zlib.decompress(row[2]))
                display = record.get('displayName') or ''
                if 'Deactivated' not in display:
                    evidence.append(dict(url=url, sha256=row[1], quote=display,
                                         note='Public record name corroboration; no employment interval inferred.'))
        if name == 'Yon Visell':
            d['why'] += (' The reported ORCID account is deactivated and supplies no positive own-record proof. '
                         'The decision rests on the unique full-name UCSB author and the owned lab biography, not that ORCID.')
            evidence.append(source('http://www.re-touch-lab.com/visell',
                                   'Yon Visell, Ph.D. Associate Professor – UC Santa Barbara'))
        d['review_evidence'] = evidence
        decisions[name] = d

    # Both split Simon Todd clusters carry the same public ORCID. Its website
    # is exactly the website linked from his own official UCSB profile.
    simon_official = source('https://www.linguistics.ucsb.edu/people/simon-todd', 'Simon Todd')
    simon_record = source('https://orcid.org/0000-0003-2665-5737/public-record.json', 'Simon Todd')
    assert b'https://sjtodd.github.io' in zlib.decompress(captures.execute(
        'select raw_zlib from live where url=?', (simon_official['url'],)).fetchone()[0])
    assert b'https://sjtodd.github.io' in zlib.decompress(captures.execute(
        'select raw_zlib from live where url=?', (simon_record['url'],)).fetchone()[0])
    decisions['Simon Todd'] = dict(
        openalex=['https://openalex.org/A5052995732', 'https://openalex.org/A5124201319'],
        why='Both full-name UCSB authors carry ORCID 0000-0003-2665-5737. The named public record and official UCSB Linguistics profile independently link the exact same personal website https://sjtodd.github.io. Bind both split clusters without asserting a provider-side merge or appointment interval.',
        reviewed_by='codex-ucsb-papers-20261216', reviewed_on='2026-12-16',
        review_evidence=[simon_official, simon_record])

    def period(name, start, url, quote):
        evidence = source(url, quote)
        evidence['kind'] = 'faculty_start_explicit_current_biography'
        sec.setdefault(name, {})['periods'] = [dict(
            start=start, end=None, asof='2026-12-16', datePrecision='year',
            evidence=[evidence],
            note='Explicit faculty appointment start and current faculty role in the owned source. No month or day inferred.')]

    period('Kerem Çamasarı', '2020', 'https://opus.ece.ucsb.edu/people/kerem-camsari',
           '2020-2024 - Assistant Professor, University of California, Santa Barbara')
    period('Nina Miolane', '2021', 'https://www.ninamiolane.com/pagecv',
           'Assistant Professor, UC Santa Barbara (UCSB) — 2021 - present')
    period('Murphy Niu', '2024', 'https://www.cs.ucsb.edu/people/faculty/murphy-niu',
           'Murphy Yuezhen Niu is an Assistant Professor and Stansbury Chair in Computer Science at the University of California, Santa Barbara since 2024.')
    period('George Legrady', '2000', 'https://www.mat.ucsb.edu/legrady/glWeb/vitae.html',
           'My appointment at the University of California, Santa Barbara, began in 2000 with a shared appointment in the Art Department, and the Media Arts & Technology program.')
    period('Keith C. Clarke', '1996', 'https://orcid.org/0000-0001-5805-6056/public-record.json',
           'He joined the faculty at the University of California, Santa Barbara in 1996')
    cv_url = 'https://ludkovski.pstat.ucsb.edu/sites/default/files/2026-08/Ludkovski-longCV-Nov2025.pdf'
    cv_status, cv_sha, cv_compressed = captures.execute(
        'select status,sha256,raw_zlib from live where url=?', (cv_url,)).fetchone()
    cv_bytes = zlib.decompress(cv_compressed)
    assert cv_status == 200 and cv_bytes.startswith(b'%PDF')
    assert hashlib.sha256(cv_bytes).hexdigest() == cv_sha
    tmp = P.school_part('ucsb', 'tmp')
    tmp.mkdir(parents=True, exist_ok=True)
    cv_pdf, cv_txt = tmp / 'ludkovski-cv.pdf', tmp / 'ludkovski-cv.txt'
    cv_pdf.write_bytes(cv_bytes)
    subprocess.run(['pdftotext', '-layout', str(cv_pdf), str(cv_txt)], check=True)
    cv_text = ' '.join(cv_txt.read_text().split())
    cv_quote = ('University of California, Santa Barbara, CA Department of Statistics and Applied Probability '
                'Assistant Professor 2008—2012 Associate Professor 2012—2016 Professor 2016—present')
    assert cv_quote in cv_text
    sec.setdefault('Michael Ludkovski', {})['periods'] = [dict(
        start='2008', end=None, asof='2025-11', datePrecision='year',
        evidence=[dict(url=cv_url, sha256=cv_sha, quote=cv_quote, kind='faculty_start_cv',
                       text_sha256=hashlib.sha256(cv_txt.read_bytes()).hexdigest())],
        note='Owned CV lists the complete UCSB faculty ladder from 2008; open appointment confirmed only through its printed November 2025 update.')]

    murphy = sec.setdefault('Murphy Niu', {})
    murphy['aliases'] = ['Murphy Yuezhen Niu']
    murphy['orcid'] = ['0000-0002-0013-416X']
    murphy['mixed_openalex'] = ['https://openalex.org/A5112853502']
    murphy['why_mixed_openalex'] = ('The school sweep cluster includes both Murphy Yuezhen Niu and unrelated Chia-Hung Ni. '
                                   'Do not bind the cluster globally. Every work needs separate identity evidence.')
    murphy['identity_evidence'] = [source('https://www.cs.ucsb.edu/people/faculty/murphy-niu',
                                         'Murphy Yuezhen Niu'),
                                   source('https://orcid.org/0000-0002-0013-416X/public-record.json',
                                          'Murphy Yuezhen Niu')]

    originals = json.loads((Path(os.environ['UCSB_RUN_DIR']) / 'original-dblp-identities.json').read_text())
    for name, pid, alias in [('Heather Zheng', '43/4261', 'Haitao Zheng'),
                              ('Fred Chong', 'c/FTChong', 'Frederic T. Chong')]:
        original = originals[pid]
        assert alias in original['xml']
        entry = sec.setdefault(name, {})
        entry['aliases'] = list(dict.fromkeys(entry.get('aliases', []) + [alias]))
        entry['name_evidence'] = [dict(url=original['url'], sha256=original['sha256'], quote=alias,
                                      source=original['dump'])]
        entry['why_aliases'] = 'The already source-bound official DBLP person record explicitly names both forms. This adds no appointment years.'

    # The exact UCSD homepage in the dump is the literal destination of the
    # captured UCSB personal page, itself reached through the roster's CMU link.
    yu = originals['62/1637-3']
    assert 'https://cseweb.ucsd.edu/~yuxiangw/' in yu['xml']
    bridge = source('https://sites.cs.ucsb.edu/~yuxiangw/', 'https://cseweb.ucsd.edu/~yuxiangw/')
    cmu = source('http://www.cs.cmu.edu/~yuxiangw/', 'https://www.cs.ucsb.edu/~yuxiangw/')
    sec['Yu-Xiang Wang'] = dict(
        dblp=['https://dblp.org/pid/62/1637-3'], orcid=['0000-0002-6403-212X'],
        why_dblp='Exact homepage identity: the official roster points to the CMU personal page, which explicitly forwards to the captured UCSB personal page. That page explicitly forwards to the exact UCSD personal URL in one compatible-name DBLP record. The dump record also explicitly lists UCSB. The UCSD host was not fetched.',
        identity_evidence=[cmu, bridge, dict(url=yu['url'], sha256=yu['sha256'],
                                            quote='https://cseweb.ucsd.edu/~yuxiangw/', source=yu['dump'])])

    review = dict(school='ucsb', decisions=decisions,
                  held={'Murphy Niu': murphy['why_mixed_openalex'],
                        'Teofilo F. Gonzalez': 'Single-work proposal awaits independent own-record corroboration.'})
    for name, entry in sec.items():
        for appointment in entry.get('periods') or []:
            appointment.setdefault('id', _override_period_id(name, appointment))
    P.data_w('openalex-identity-review.json', 'ucsb').write_text(json.dumps(review, ensure_ascii=False, indent=1) + '\n')
    sec_path.write_text(json.dumps(sec, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(reviewed_openalex_people=len(decisions), explicit_periods=6,
                          mixed_clusters=1, own_homepage_dblp_bindings=1)))


if __name__ == '__main__':
    main()
