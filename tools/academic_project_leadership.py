"""A dated official article's joint academic-project leadership, with rank other.

This proof supplies research responsibility at one source point. A project is
not an own lab, a sole investigator grant or an employment interval.
"""
import copy
import hashlib
import math
import re
import subprocess
import xml.etree.ElementTree as ET
import zlib

from research_group_leadership import INTERVAL_FIELDS
from role_observations import validate as dated_role

FORMAT = 'tudarmstadt_annual_report_joint_project_leadership_v1'
ROLE = 'joint academic research-project leader'
REPORT_URL = ('https://www.tu-darmstadt.de/media/daa_responsives_design/01_die_universitaet_medien/'
              'aktuelles_6/publikationen_km/fortschrittsbericht/fortschrittsbericht_2018/'
              'Fortschritt_2018_deutsch_doppel.pdf')
UNIT = 'Fachgebiet Ubiquitous Knowledge Processing des Fachbereichs Informatik'
ARTICLE_PAGE = 20
ARTICLE_BOUNDS = (640, 140, 920, 640)
FIELDS = frozenset(('format', 'person_as_printed', 'co_leader_as_printed', 'project',
    'article_title', 'unit_quote', 'research_quote', 'joint_role_quote', 'joint',
    'physical_page', 'article_bounds_points', 'year'))


def flat(text):
    # Join actual printed line-wrap hyphens, retaining within-word punctuation.
    return ' '.join(re.sub(r'(?<=\w)[ \t]*-[ \t]*\n[ \t]*(?=\w)', '', text).split())


def pdf_text(raw, page, bounds=None):
    result = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox', '-', '-'],
                            input=raw, capture_output=True, check=True, timeout=120)
    root = ET.fromstring(result.stdout)
    node = next((item for item in root.iter() if item.tag.rsplit('}', 1)[-1] == 'page'), None)
    if node is None:
        raise ValueError('physical PDF page is absent')
    if bounds is not None:
        x0, y0, x1, y1 = bounds
        if x1 > float(node.attrib['width']) or y1 > float(node.attrib['height']):
            raise ValueError('article bounds exceed original physical page')
    words = []
    previous_y = None
    for word in node.iter():
        if word.tag.rsplit('}', 1)[-1] != 'word':
            continue
        if bounds is None or (float(word.attrib['xMin']) >= x0 and float(word.attrib['xMax']) <= x1
                              and float(word.attrib['yMin']) >= y0 and float(word.attrib['yMax']) <= y1):
            y = float(word.attrib['yMin'])
            if previous_y is not None and abs(y - previous_y) > 1:
                words.append('\n')
            words.append(word.text or '')
            previous_y = y
    return flat(' '.join(words))


def validate_article(entry, article, cover):
    """Semantic checks on the exact bounded article, separately from byte receipt."""
    proof = entry.get('academic_project_leadership')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit('academic project leadership: ' + reason)

    if (not isinstance(proof, dict) or set(proof) != FIELDS or proof.get('format') != FORMAT
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'other'
            or entry.get('role') != ROLE or entry.get('unit') != 'tudarmstadt'
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('years_listed') not in (None, []) or entry.get('source_year') is not None
            or any(entry.get(k) is not None for k in ('qualified_academic_professorship',
                'research_group_leadership', 'structured_role_observation', 'teaching_role_observation',
                'source_asserted_grant_period', 'appointment_overlap_supported_years',
                'current_project_evidence', 'grant_start', 'grant_end'))):
        fail('requires distinct joint-project proof, original rank other and a point without bounds')
    person, other = proof.get('person_as_printed'), proof.get('co_leader_as_printed')
    if (not all(isinstance(value, str) and len(value.split()) >= 2 for value in (person, other))
            or person != entry.get('name') or person == other
            or entry.get('pi') is not None and (entry['pi'] != person
                or entry.get('kind') != 'academic_project_leadership' or entry.get('stage2_review') is not True)):
        fail('needs the same full subject and a distinct named joint leader')
    bounds = proof.get('article_bounds_points')
    if (not isinstance(bounds, list) or len(bounds) != 4
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in bounds)
            or not 0 <= bounds[0] < bounds[2] or not 0 <= bounds[1] < bounds[3]
            or type(proof.get('physical_page')) is not int or proof['physical_page'] < 1
            or proof['physical_page'] != ARTICLE_PAGE or tuple(bounds) != ARTICLE_BOUNDS
            or entry.get('physical_page') != proof['physical_page']
            or entry.get('pdf_x_bounds_points') != [bounds[0], bounds[2]]
            or entry.get('pdf_y_bounds_points') != [bounds[1], bounds[3]]):
        fail('needs matching physical article page and bounded source rectangle')
    if (proof.get('joint') is not True or proof.get('year') != '2018'
            or entry.get('source_role_observation_point') != '2018'
            or entry.get('dated_role_observation') != dict(date='2018', date_quote='2018',
                precision='year', kind='publication', date_evidence_quote='Fortschrittsbericht 2018',
                date_evidence_page=1)
            or 'Fortschrittsbericht 2018' not in cover):
        fail('needs the actual annual-report2018 role point, separately from retrieval')
    article = flat(article)
    required = ('article_title', 'unit_quote', 'research_quote', 'joint_role_quote')
    if any(not isinstance(proof.get(k), str) or not proof[k].strip()
           or flat(proof[k]) not in article for k in required):
        fail('all named role/unit/research assertions must share this original article block')
    project = proof.get('project')
    if (not isinstance(project, str) or not project.strip() or proof['unit_quote'] != UNIT
            or proof['article_title'] != 'Pro und Kontra aus dem Rauschen'
            or not re.search(r'Das Projekt [„“"]' + re.escape(project) + r'[“"] am ' + re.escape(UNIT), article)
            or flat(proof['research_quote']) != 'Die dafür nötigen Algorithmen entwickelt das Team des Fachgebiets.'
            or flat(proof['joint_role_quote']) not in {
                f'Dr. {person}, der das Projekt zusammen mit Dr. {other} leitet.',
                f'Dr. {other}, der das Projekt zusammen mit Dr. {person} leitet.'}
            or flat(entry.get('quote', '')) not in {f'Dr. {person},', person}
            or flat(entry['quote']) not in article):
        fail('needs literal named academic project, same research team and explicit joint leadership')
    dated_role(entry, original_texts=[cover])
    return copy.deepcopy(proof)


def validate(key, entry, connection):
    proof = entry.get('academic_project_leadership')
    if proof is None:
        return None
    if key != 'tudarmstadt' or entry.get('url') != REPORT_URL:
        raise SystemExit('academic project leadership: needs its exact official university annual report')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (entry.get('url'), entry.get('sha256'))).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != entry.get('observed'):
        raise SystemExit('academic project leadership: exact successful original receipt required')
    try:
        raw = zlib.decompress(row[1])
        if not raw.startswith(b'%PDF') or hashlib.sha256(raw).hexdigest() != entry.get('sha256'):
            raise ValueError('original PDF hash differs')
        if (not isinstance(proof, dict) or set(proof) != FIELDS
                or type(proof.get('physical_page')) is not int or proof['physical_page'] < 1
                or not isinstance(proof.get('article_bounds_points'), list)
                or len(proof['article_bounds_points']) != 4
                or any(type(v) not in (int, float) or not math.isfinite(v)
                       for v in proof['article_bounds_points'])):
            raise ValueError('invalid page/bounds operands')
        article = pdf_text(raw, proof['physical_page'], proof['article_bounds_points'])
        cover = pdf_text(raw, 1)
    except (ValueError, KeyError, TypeError, zlib.error, subprocess.SubprocessError, ET.ParseError) as exc:
        raise SystemExit('academic project leadership: invalid actual original PDF/page/bounds') from exc
    return validate_article(entry, article, cover)
