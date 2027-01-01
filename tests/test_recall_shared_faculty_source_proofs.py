"""Actual retained HTML structure can establish faculty, never personal advising."""
import hashlib
import zlib

import pytest

import student_recall as R
from test_student_recall import shared_pi_roster, tree  # noqa: F401


def faculty_record(tree, faculty_html=None, extra=''):
    rec, parent, conn = shared_pi_roster(tree)
    pi = parent['pi']
    name = parent['listed'][0]['name']
    card = '<div itemscope itemtype="https://schema.org/Person"><span>{}</span></div>'
    body = faculty_html if faculty_html is not None else (
        '<h3>Faculty</h3>' + card.format(pi) + card.format('Ada Other'))
    raw = ('<html><body><h1>Centre People</h1>' + body +
           '<h3>Students</h3><p>' + name + ' Doctoral Researcher</p>' + extra + '</body></html>').encode()
    sha = hashlib.sha256(raw).hexdigest()
    url = parent['page']['url']
    conn.execute('update live set sha256=?,raw_zlib=? where url=?', (sha, zlib.compress(raw), url))
    parent['page']['sha256'] = sha
    hold = parent['listed'][0]['scope_hold']
    for field in ('source', 'role_source', 'context_source', 'time_source'):
        hold[field]['sha256'] = sha
    hold['faculty'] = [dict(name=pi, quote=pi), dict(name='Ada Other', quote='Ada Other')]
    hold['context_source']['quote'] = R.page_text(raw)
    return rec, parent, conn


def test_actual_faculty_cards_keep_unknown_PI_and_all_conservative_counts(tree):
    rec, parent, conn = faculty_record(tree)
    ev = R.evaluate_record('u', rec, conn=conn)
    assert ev['findings'] == []
    n = ev['numbers']
    assert n['names_listed'] == n['scope_unproven_names'] == n['scope_potential_current_phd'] == 1
    assert n['eligible_names'] == n['recorded_names'] == n['proven_external_school'] == 0
    assert n['names_excluded'] == n['x_counted_exclusions'] == 1
    assert parent['listed'][0]['scope_hold']['reason'] == 'pi_attribution_unproven'


@pytest.mark.parametrize('problem', [
    'no_heading', 'collaborators', 'visitors', 'nav', 'header', 'footer', 'aside',
    'template', 'publication', 'references', 'hidden_heading', 'hidden_heading_text', 'hidden_card', 'hidden_name',
    'aria_hidden', 'display_none', 'visibility_hidden', 'next_students',
    'deeper_visitors', 'nested_student_name', 'no_schema', 'student_role', 'wrong_name', 'fake_quote',
    'wrong_hash', 'duplicate_PI',
])
def test_name_only_card_fails_closed_without_actual_visible_faculty_section(tree, problem):
    # Each fixture gets one genuine draw; its sampled PI is read from the original.
    card = '<div itemscope itemtype="https://schema.org/Person">{}</div>'
    faculty = '<h3>Faculty</h3>' + card.format('PI59') + card.format('Ada Other')
    # Determine the actual sampled PI without consuming a second draw.
    rec, parent, conn = faculty_record(tree)
    pi = parent['pi']
    faculty = faculty.replace('PI59', pi)
    if problem == 'no_heading':
        faculty = faculty.replace('<h3>Faculty</h3>', '')
    elif problem in ('collaborators', 'visitors'):
        faculty = faculty.replace('>Faculty<', '>Faculty ' + problem.title() + '<')
    elif problem in ('nav', 'header', 'footer', 'aside', 'template'):
        faculty = '<' + problem + '>' + faculty + '</' + problem + '>'
    elif problem in ('publication', 'references'):
        faculty = '<section id="' + problem + '">' + faculty + '</section>'
    elif problem == 'hidden_heading_text':
        faculty = faculty.replace('>Faculty<', '><span hidden>Faculty</span><')
    elif problem == 'hidden_name':
        faculty = faculty.replace('>Ada Other<', '><span hidden>Ada Other</span><')
    elif problem == 'hidden_heading':
        faculty = '<section hidden>' + faculty + '</section>'
    elif problem in ('hidden_card', 'aria_hidden', 'display_none', 'visibility_hidden'):
        attr = {'hidden_card': 'hidden', 'aria_hidden': 'aria-hidden="true"',
                'display_none': 'style="display: none"', 'visibility_hidden': 'style="visibility:hidden"'}[problem]
        faculty = faculty.replace(card.format('Ada Other'), '<section ' + attr + '>' + card.format('Ada Other') + '</section>')
    elif problem == 'next_students':
        faculty = faculty.replace(card.format('Ada Other'), '<h3>Students</h3>' + card.format('Ada Other'))
    elif problem == 'deeper_visitors':
        faculty = faculty.replace(card.format('Ada Other'), '<h4>Visitors</h4>' + card.format('Ada Other'))
    elif problem == 'nested_student_name':
        faculty = faculty.replace(card.format('Ada Other'), '<h4>Students</h4><h5>Ada Other</h5>' + card.format('Ada Other'))
    elif problem == 'no_schema':
        faculty = faculty.replace(' itemscope', '')
    elif problem == 'student_role':
        faculty = faculty.replace('>Ada Other<', '>Ada Other Doctoral Student<')
    elif problem == 'wrong_name':
        faculty = faculty.replace('>Ada Other<', '>Ada Someone<')
    raw = ('<html><body><h1>Centre People</h1>' + faculty + '<h3>Students</h3><p>' +
           parent['listed'][0]['name'] + ' Doctoral Researcher</p></body></html>').encode()
    sha = hashlib.sha256(raw).hexdigest()
    conn.execute('update live set sha256=?,raw_zlib=? where url=?',
                 (sha, zlib.compress(raw), parent['page']['url']))
    parent['page']['sha256'] = sha
    hold = parent['listed'][0]['scope_hold']
    for field in ('source', 'role_source', 'context_source', 'time_source'):
        hold[field]['sha256'] = sha
    hold['context_source']['quote'] = R.page_text(raw)
    if problem == 'fake_quote':
        hold['faculty'][1]['quote'] = 'Ada Someone'
    elif problem == 'wrong_hash':
        hold['role_source']['sha256'] = '0' * 64
    elif problem == 'duplicate_PI':
        hold['faculty'][1] = hold['faculty'][0].copy()
    assert any('scope_hold PI attribution' in f for f in R.evaluate_record('u', rec, conn=conn)['findings'])


@pytest.mark.parametrize('binding', [
    '{student} Doctoral Student supervised by Professor {pi}',
    'Professor {pi} is the sole principal investigator',
])
def test_structural_faculty_proof_cannot_hide_personal_binding(tree, binding):
    rec, parent, conn = faculty_record(tree)
    raw = zlib.decompress(conn.execute('select raw_zlib from live where url=?', (parent['page']['url'],)).fetchone()[0])
    extra = binding.format(student=parent['listed'][0]['name'], pi=parent['pi'])
    raw = raw.replace(b'</body>', ('<p>' + extra + '</p></body>').encode())
    sha = hashlib.sha256(raw).hexdigest()
    conn.execute('update live set sha256=?,raw_zlib=? where url=?', (sha, zlib.compress(raw), parent['page']['url']))
    parent['page']['sha256'] = sha
    for field in ('source', 'role_source', 'context_source', 'time_source'):
        parent['listed'][0]['scope_hold'][field]['sha256'] = sha
    assert any('contradicts explicit individual advising or sole-PI' in f
               for f in R.evaluate_record('u', rec, conn=conn)['findings'])


@pytest.mark.parametrize(('quote', 'want'), [
    ('Dr. Ada Other, PhD. Group co-Investigator and Associate Member of Faculty', True),
    ('Ada Other co-Investigator and Member of Faculty', True),
    ('Ada Other Associate Professor', True),
    ('Dr. Ada Other, PhD.', False),
    ('Ada Other Faculty Collaborator', False),
    ('Ada Other Research Associate; Professor Someone Else', False),
    ('Ada Other Doctoral Student; co-Investigator and Associate Member of Faculty Someone Else', False),
])
def test_local_member_of_faculty_title_never_borrows_neighbor_or_credential(quote, want):
    assert R._faculty_quote_names('Ada Other', quote) is want


def test_non_html_cannot_supply_structural_faculty_role():
    for raw in (b'%PDF- Faculty Ada Other', b'Faculty Ada Other'):
        assert not R._faculty_quote_names('Ada Other', 'Ada Other', raw)


def _card_grid(label, names, students_label='Graduate Students', student=None):
    card = '<div class="column"><div class="box"><p class="title is-5">{}</p><p class="subtitle is-6">Personal Website</p></div></div>'
    section = '<div class="column is-12"><p class="title is-3 has-text-centered"><span>{}</span></p><div class="columns">{}</div></div>'
    body = section.format(label, ''.join(card.format(n) for n in names))
    if student:
        body += section.format(students_label, card.format(student))
    return '<html><body><h1 class="title is-3">Team</h1><div class="columns">' + body + '</div></body></html>'


@pytest.mark.parametrize(('label', 'name', 'want'), [
    ('Professors', 'Ada Other', True),
    ('Faculty', 'Ada Other', True),
    ('Collaborators', 'Ada Other', False),
    ('Professors', 'Bo Student', False),     # a card in the next (students) section
    ('Professors', 'Ada', False),            # partial names never match
])
def test_card_grid_professors_section_supplies_structural_faculty_role(label, name, want):
    raw = _card_grid(label, ['PI Someone', 'Ada Other'], student='Bo Student').encode()
    assert R._faculty_quote_names(name, name, raw) is want


def test_card_grid_needs_a_title_class_label_and_title_cards():
    raw = _card_grid('Professors', ['Ada Other']).replace('class="title is-3 has-text-centered"', 'class="lead"').encode()
    assert not R._faculty_quote_names('Ada Other', 'Ada Other', raw)
    raw = _card_grid('Professors', ['Ada Other']).replace('class="title is-5"', 'class="name"').encode()
    assert not R._faculty_quote_names('Ada Other', 'Ada Other', raw)
    raw = _card_grid('Professors', ['Ada Other']).replace('<body>', '<body><nav>').replace('</body>', '</nav></body>').encode()
    assert not R._faculty_quote_names('Ada Other', 'Ada Other', raw)
