"""One owned CV's doctoral mentorship at a qualified Korea teaching point."""
import copy
import hashlib
import json
import subprocess
import zlib

from bs4 import BeautifulSoup

FIELD = 'doctoral_research_mentorship'
FORMAT = 'korea_owned_cv_doctoral_mentorship_with_course_appointment_v1'
PERSON = 'Insup Lee'
ORCID = '0000-0002-9822-9860'
ROOT = 'https://insuplee.github.io/'
CV = ROOT + 'files/cv_insuplee.pdf'
CV_SHA = 'd7777ef14df755117ee50d1fb8765312211a1829a27a6f21eff5b88e328975b4'
POINT = '2025-09'
DOCUMENT_DATE = '2026-11'
ROLE_QUOTE = ('Lecturer, Computer Networks (SCS302, Fall 2025), Korea University '
              'Sep 2025 - Feb 2026')
MENTOR_QUOTE = 'Sujin Park (Ph.D. Student at Korea University) Jun 2025 – Present'
ROLE_DATE = dict(date=POINT, date_quote='Sep 2025', precision='month', kind='explicit_role_start')


def fail(message):
    raise SystemExit('Korea doctoral mentorship: ' + message)


def flat(text):
    return ' '.join(text.split())


def document_contexts(pages):
    """Keep the actual cover date, own qualifications and two page-3 sections."""
    if (len(pages) < 3 or any(page.strip() for page in pages[3:])
            or next((line.strip() for line in pages[0].splitlines() if line.strip()), '') != 'Nov 2026'
            or PERSON not in flat(pages[0])
            or 'Ph.D. in Cybersecurity (Advisors: Sangjin Lee and Seokhie Hong)' not in flat(pages[0])
            or 'Sep 2019 - Aug 2026' not in flat(pages[0])
            or 'KAIST AI' not in flat(pages[0])
            or 'Postdoctoral Researcher, LLM Innovation Research Center (Advisor: Dongsu Han)' not in flat(pages[0])):
        fail('needs the complete dated CV, concurrent doctoral education and separate foreign postdoc context')
    page = pages[2]
    headers = ['Teaching Experience', 'Mentoring Experience', 'Reference']
    if any(page.count(header) != 1 for header in headers):
        fail('needs the exact physical page-3 teaching and mentoring sections')
    positions = [page.index(header) for header in headers]
    if positions != sorted(positions):
        fail('teaching, mentoring and reference sections are out of order')
    teaching = page[positions[0]:positions[1]]
    mentoring = page[positions[1]:positions[2]]
    role_rows = [flat(line).removeprefix('• ') for line in teaching.splitlines() if line.strip()]
    mentor_rows = [flat(line).removeprefix('• ') for line in mentoring.splitlines() if line.strip()]
    if role_rows.count(ROLE_QUOTE) != 1:
        fail('needs the same-row named Korea course lecturer and exact stated term')
    if mentor_rows.count(MENTOR_QUOTE) != 1:
        fail('needs the explicitly named same-Korea PhD mentee and literal mentoring dates')
    # Present is bounded by the source document's actual month, never retrieval.
    if not '2025-06' <= POINT <= DOCUMENT_DATE:
        fail('doctoral mentoring does not cover the course appointment point')


def original(connection, receipt):
    if (not isinstance(receipt, dict) or set(receipt) != {'url', 'sha256', 'observed'}
            or not all(isinstance(receipt[k], str) and receipt[k] for k in receipt)):
        fail('needs an exact complete original receipt')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (receipt['url'], receipt['sha256'])).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != receipt['observed']:
        fail('receipt must match the successful original retrieval')
    raw = zlib.decompress(row[1])
    if hashlib.sha256(raw).hexdigest() != receipt['sha256']:
        fail('original byte hash differs')
    return raw


def ownership(connection, proof):
    if (not isinstance(proof, dict) or set(proof) != {'public_record', 'website_index', 'homepage', 'literal_cv_href'}
            or proof['website_index'] != 0 or proof['literal_cv_href'] != 'files/cv_insuplee.pdf'
            or any(not isinstance(proof[k], dict) for k in ('public_record', 'homepage'))
            or proof['public_record'].get('url') != 'https://orcid.org/' + ORCID + '/public-record.json'
            or proof['homepage'].get('url') != ROOT):
        fail('needs the fixed own PUBLIC account, literal homepage and exact CV child')
    document = json.loads(original(connection, proof['public_record']))
    sites = (document.get('website') or {}).get('websites') or []
    if (document.get('displayName') != PERSON or not sites or sites[0].get('source') != ORCID
            or (sites[0].get('visibility') or {}).get('visibility') != 'PUBLIC'
            or (sites[0].get('url') or {}).get('value') != ROOT):
        fail('PUBLIC website must belong to the same named individual self-source')
    soup = BeautifulSoup(original(connection, proof['homepage']), 'html.parser')
    if not any(a.get('href') == proof['literal_cv_href'] and flat(a.get_text(' ', strip=True)) == 'CV'
               for a in soup.find_all('a', href=True)):
        fail('own homepage must literally link the same CV')


def validate(key, entry, connection):
    from research_group_leadership import INTERVAL_FIELDS
    proof = entry.get(FIELD)
    if (key != 'korea' or entry.get('name') != PERSON or entry.get('unit') != key
            or entry.get('appointment_rank') != 'teaching' or entry.get('ladder') is not False
            or entry.get('role') != 'Lecturer' or entry.get('quote') != ROLE_QUOTE
            or not isinstance(entry.get('observed'), str)
            or entry.get('url') != CV or entry.get('sha256') != CV_SHA
            or entry.get('dated_role_observation') != ROLE_DATE
            or entry.get('source_role_observation_point') != POINT
            or entry.get('years_listed') not in (None, []) or entry.get('source_year') is not None
            or any(field in entry for field in INTERVAL_FIELDS)
            or any(entry.get(field) is not None for field in ('structured_role_observation',
                'academic_research_responsibility', 'academic_project_leadership', 'research_group_leadership',
                'qualified_academic_professorship', 'teaching_role_observation', 'research_student_supervision'))
            or entry.get('pi') is not None and (entry['pi'] != PERSON
                or entry.get('kind') != 'advises_phd' or entry.get('stage2_review') is not True)
            or entry.get('kind') not in (None, 'advises_phd')):
        fail('needs only the exact qualified teaching point, without ordinary/current status or employment bounds')
    expected = dict(format=FORMAT, source_orcid=ORCID, role_point=POINT,
                    document_date=DOCUMENT_DATE, role_physical_page=3, mentoring_physical_page=3,
                    mentee='Sujin Park', mentee_role='Ph.D. Student at Korea University',
                    mentoring_start_quote='Jun 2025', mentoring_end_quote='Present')
    if not isinstance(proof, dict) or set(proof) != set(expected) | {'ownership'} or any(proof[k] != v for k, v in expected.items()):
        fail('supports this exact named doctoral mentoring witness only')
    ownership(connection, proof['ownership'])
    raw = original(connection, {k: entry[k] for k in ('url', 'sha256', 'observed')})
    if not raw.startswith(b'%PDF-') or entry['observed'][:7] < DOCUMENT_DATE:
        fail('needs the original PDF retrieved no earlier than its actual document month')
    result = subprocess.run(['pdftotext', '-layout', '-', '-'], input=raw, capture_output=True,
                            check=True, timeout=60)
    document_contexts(result.stdout.decode('utf-8').split('\f'))
    from role_observations import validate as role_point
    role_point(entry)
    return copy.deepcopy(proof)
