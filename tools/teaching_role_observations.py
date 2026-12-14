"""A source-owned course year observes teaching, never a professorial rank or interval."""
import copy
import hashlib
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import school_config as S


def validate(entry, school, *, raw_html, receipt):
    proof = entry.get('teaching_role_observation')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit(f"{entry.get('name', 'faculty')}: teaching responsibility observation {reason}")

    fields = {'format', 'date', 'precision', 'date_quote', 'person_name_quote',
              'person_header_quote', 'school_label_quote', 'teaching_heading_quote',
              'course_record_quote', 'observes'}
    if (not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != 'owned_primary_teaching_history_short_year'
            or proof.get('observes') != 'teaching_responsibility_only_not_appointment_rank'
            or any(k in entry for k in ('historical_appointment', 'dated_listing', 'dated_roster',
                                       'dated_role_observation', 'structured_role_observation',
                                       'start', 'end', 'valid_from', 'valid_to', 'periods',
                                       'employment_start', 'employment_end', 'start_date', 'end_date',
                                       'faculty_period', 'faculty_periods', 'appointment_start', 'appointment_end'))):
        fail('needs one supported responsibility point, without another date mode or bounds')
    if (entry.get('ladder') is not False or entry.get('appointment_rank') != 'other'
            or entry.get('role') != 'Teaching responsibility; appointment rank unassigned'):
        fail('cannot assign a professor rank or faculty stream to the course year')
    if (not isinstance(receipt, dict) or receipt.get('status') != 200
            or receipt.get('url') != entry.get('url') or receipt.get('sha256') != entry.get('sha256')
            or receipt.get('fetched_at') != entry.get('observed')
            or not isinstance(raw_html, bytes) or hashlib.sha256(raw_html).hexdigest() != entry.get('sha256')):
        fail('needs its exact successful original URL, bytes, hash and retrieval receipt')
    url = urlsplit(entry['url'])
    if url.scheme not in {'http', 'https'} or not url.netloc or url.username or url.password:
        fail('needs an original public primary URL')
    year, literal = proof.get('date'), proof.get('date_quote')
    if (not isinstance(year, str) or not re.fullmatch(r'20\d{2}', year)
            or proof.get('precision') != 'year' or literal != "'" + year[2:]
            or not 2016 <= int(year) <= 2026
            or entry.get('source_role_observation_point', year) != year):
        fail('needs the exact apostrophe study-year spelling at year precision')
    observed = re.sub(r'\D', '', entry.get('observed') or '')
    if len(observed) < 4 or year > observed[:4]:
        fail('must not be later than its original retrieval year')
    strings = ['person_name_quote', 'person_header_quote', 'school_label_quote',
               'teaching_heading_quote', 'course_record_quote']
    if any(not isinstance(proof[k], str) or not proof[k].strip() for k in strings):
        fail('needs its literal own-person, section, school and course witnesses')
    name, person = proof['person_name_quote'], proof['person_header_quote']
    if (name != entry.get('name') or len(person) > 180
            or not re.fullmatch(re.escape(name) + r'(?:\s+\([^)]*\))?', person)):
        fail('needs the same full person in its own short primary profile header')
    school_label = proof['school_label_quote']
    if school_label != S.get(school)['short'] or proof['teaching_heading_quote'] != 'Teaching':
        fail('needs the charter school label and literal Teaching section')
    normalize = lambda s: ' '.join(s.split())
    course = normalize(proof['course_record_quote'])
    quote = normalize(entry.get('quote') or '')
    year_token = r"(?<![\w'/])" + re.escape(literal) + r"(?![\w'/]|\s*\.\s*\d)"
    if (not quote or quote not in course or literal not in quote or school_label not in quote
            or not re.search(year_token, course) or not re.search(year_token, quote)
            or not re.search(r'\b(?:Spring|Fall|Autumn|Summer|Winter)\b', course)
            or not re.search(r'(?<!\w)' + re.escape(school_label) + r'(?!\w)', course)):
        fail('year and school must remain in the same literal course record')
    soup = BeautifulSoup(raw_html, 'html.parser')
    text = lambda n: normalize(n.get_text(' ', strip=True))
    headers = [n for n in soup.select('h1,h2,h3,h4,h5,h6,p') if text(n) == normalize(person)]
    sections = [n for n in soup.select('h1,h2,h3,h4,h5,h6') if text(n) == 'Teaching']
    courses = [n for n in soup.find_all('li') if text(n) == course]
    if len(headers) != 1 or len(sections) != 1 or len(courses) != 1:
        fail('needs unique actual own-person, Teaching-heading and course-list elements')
    elements = list(soup.find_all(True))
    if not elements.index(headers[0]) < elements.index(sections[0]) < elements.index(courses[0]):
        fail('own profile header must precede its Teaching section and course')
    previous = courses[0].find_previous(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
    if previous is not sections[0]:
        fail('course must belong to the actual Teaching section, not another person or section')
    return copy.deepcopy(proof)
