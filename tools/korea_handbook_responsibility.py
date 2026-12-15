"""Exact 2022 departmental handbook lab-adviser responsibility, with rank other."""
import copy
import hashlib
import json
import re
import subprocess
import zlib

import atlas_paths as P


FORMAT = 'korea_2022_department_handbook_named_lab_adviser_v1'
URL = ('https://cs.korea.ac.kr/cs/board/notice_grad.do?articleNo=301272&attachNo=203423'
       '&mode=download&totalBoardNo=&totalNoticeYn=')
SHA = '7be5b7fa48e0fde56c04a2d0772d0870e1090b02f3a27e6c8aac0f3f378e78a4'
SUBJECTS = {'김창헌': ('그래픽스', 'chkim@korea.ac.kr'),
            '이원규': ('정보.컴퓨팅', 'lee@inc.korea.ac.kr'),
            '차성덕': ('고신뢰소프트웨어', 'scha@korea.ac.kr'),
            '김승룡': ('컴퓨터 비전 연구실', 'seungryong_kim@korea.ac.kr'),
            '유혁': ('운영체제', 'hxy@os.korea.ac.kr')}


def flat(text):
    return ' '.join(text.split())


def document_row(pages, source_name, lab, email):
    """Keep the cover date, physical page and column-heading scope together."""
    if (len(pages) < 5 or '2022학년도 후기' not in pages[0]
            or '2022. 8.' not in flat(pages[0])):
        raise SystemExit('Korea handbook: needs the original 2022 cover date')
    page = pages[4]
    if (not re.search(r'Ⅱ\.\s*교수진 및 연구실', page)
            or '정보대학 대학원 컴퓨터학과' not in flat(page)
            or not re.search(r'연구실명\s+지도교수\s+구내번호\s+메일주소\s+교수연구실\s+학생연구실', page)):
        raise SystemExit('Korea handbook: wrong physical page, department or lab-adviser columns')
    matches = [flat(match[1]) for line in page.splitlines()
               if (match := re.fullmatch('(' + re.escape(lab) + r'\s+' + re.escape(source_name)
                               + r'\s+\d+\s+' + re.escape(email) + r')(?:\s+.*)?', line.strip()))]
    if len(matches) != 1:
        raise SystemExit('Korea handbook: needs one same-row named lab, adviser and contact')
    return matches[0]


def validate(key, entry, connection, proof):
    from research_group_leadership import INTERVAL_FIELDS

    def fail(reason):
        raise SystemExit('Korea handbook responsibility: ' + reason)
    if (key != 'korea' or not isinstance(proof, dict)
            or set(proof) != {'format', 'source_name', 'lab', 'email', 'physical_page', 'year'}
            or proof.get('format') != FORMAT or proof.get('source_name') not in SUBJECTS
            or SUBJECTS[proof['source_name']] != (proof.get('lab'), proof.get('email'))
            or proof.get('physical_page') != 5 or proof.get('year') != '2022'
            or entry.get('url') != URL or entry.get('sha256') != SHA or entry.get('unit') != 'CSE'
            or entry.get('appointment_rank') != 'other' or entry.get('ladder') is not False
            or any(k in entry for k in INTERVAL_FIELDS)
            or any(entry.get(k) is not None for k in ('structured_role_observation', 'qualified_academic_professorship'))
            or entry.get('years_listed') not in (None, []) or entry.get('source_year') is not None
            or entry.get('source_role_observation_point') != '2022'
            or entry.get('dated_role_observation') != dict(date='2022', date_quote='2022',
                precision='year', kind='institutional_snapshot',
                date_evidence_quote='2022. 8.', date_evidence_page=1)
            or entry.get('pi') is not None and (entry['pi'] != entry.get('name')
                or entry.get('kind') != 'own_group' or entry.get('stage2_review') is not True)):
        fail('needs the exact named 2022 other-rank responsibility point, without employment bounds')
    saved = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                               (URL, SHA)).fetchone()
    if (not saved or saved[0] != 200 or not saved[1]
            or saved[2] != entry.get('retrieved_at', entry.get('observed'))):
        fail('needs its exact successful original retrieval receipt')
    raw = zlib.decompress(saved[1])
    if hashlib.sha256(raw).hexdigest() != SHA or not raw.startswith(b'%PDF-'):
        fail('original PDF bytes differ')
    result = subprocess.run(['pdftotext', '-layout', '-', '-'], input=raw, capture_output=True,
                            check=True, timeout=60)
    pages = result.stdout.decode('utf-8').split('\f')
    quote = document_row(pages, proof['source_name'], proof['lab'], proof['email'])
    if entry.get('quote') != quote or entry.get('role') != quote:
        fail('the role quote must be this same-row literal lab, adviser and contact')
    # This binds the exact source row; it grants no school-wide spelling alias.
    if entry.get('name') != proof['source_name']:
        path = P.data('census-name-aliases.json', key)
        bindings = json.loads(path.read_text()).get('source_names') or []
        matches = [ev for group in bindings if group.get('canonical_name') == entry.get('name')
                   and group.get('identity_status') == 'resolved'
                   for ev in group.get('evidence') or []
                   if ev.get('receipt_kind') == 'dated_evidence' and ev.get('url') == URL
                   and ev.get('sha256') == SHA and ev.get('profile') is None
                   and ev.get('name_listed') == proof['source_name']]
        if len(matches) != 1:
            fail('needs its independently reviewed exact source-name binding')
    from role_observations import validate as role_point
    role_point(entry, original_texts=['\f'.join(pages)])
    return copy.deepcopy(proof)
