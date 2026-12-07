"""Independent synthetic challenges of the frozen owned-work ingress boundary."""
import ast
import collections
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
P = boot.P
from pihier import census, identity
from pihier.common import norm_title
from stage_gate import per_work_evidence

ROOT = P.SCRATCH / 'stage5-owned-ingress-code-independent-20261206'
ROOT.mkdir(exist_ok=True)
TREE = Path(os.environ['CS_ATLAS_TOOLS']).parent
COMMIT = '091f78b566451bf6b3b83ae3f6be4e2a82b887ae'
code_bytes = (TREE / 'tools/pihier/identity.py').read_bytes()
assert code_bytes == subprocess.check_output(['git', 'show', COMMIT + ':tools/pihier/identity.py'], cwd=TREE)
PI = '李柠'
TITLE = 'Independently reviewed transfer metric learning for imbalanced distribution alignment'
SHA = 'a' * 64
AO = 'https://openalex.org/'

def citation(**changes):
    row = {'title': TITLE, 'year': 2025, 'url': 'https://example.edu/owned', 'sha256': SHA,
           'quote': 'Yan M, Jiang N, Li N. ' + TITLE, 'credited_name_as_listed': 'Li N'}
    row.update(changes)
    return row

def review():
    return {'source_owned_publication_review': {'decision': 'owned_per_work_only',
            'reviewed_by': 'independent-synthetic-fixture', 'reviewed_on': '2026-12-06',
            'evidence': [{'url': 'https://example.edu/owner', 'sha256': SHA, 'quote': 'PI-owned bibliography'}]}}

def author(name='Ning Li', aid=AO + 'A1'):
    return {'author_position': 'middle', 'raw_author_name': name,
            'author': {'id': aid, 'display_name': name},
            'institutions': [{'id': 'https://openalex.org/I20089843', 'display_name': 'Princeton University'}],
            'raw_affiliation_strings': ['Princeton University'], 'is_corresponding': False}

def work(authors=None, **changes):
    value = {'id': AO + 'W999999991', 'title': TITLE, 'publication_year': 2025,
             'publication_date': '2025-05-01', 'type': 'article', 'doi': '10.1234/owned',
             'authorships': authors if authors is not None else [author()]}
    value.update(changes)
    return value

def context(folder, rows=None, ov=None, **pi_changes):
    p = {'pi': PI, 'names': [PI], 'lab': {'unitId': None}, 'reviewedOpenAlex': [], 'orcid': [],
         'notOpenAlex': [], 'mixedOpenAlex': [], 'blockedClusters': []}
    p.update(pi_changes)
    rows = rows if rows is not None else [citation()]
    ctx = SimpleNamespace(here=folder, school='princeton', pis=[p], ov={PI: review() if ov is None else ov},
                          n=collections.Counter(), cwork=lambda w: None)
    census.index_pis(ctx)
    ctx.own_list = collections.defaultdict(dict, {PI: {norm_title(r['title']): r.get('year') for r in rows}})
    for name, factory in [('dblp_doi', set), ('dblp_title', dict), ('verified', set), ('lab_page', list), ('advisee_names', list)]:
        setattr(ctx, name, collections.defaultdict(factory))
    ctx.owned_work_credits = identity.owned_work_credit_index(ctx, {PI: rows})
    return ctx

results = []
def candidate_case(label, expected, row=None, w=None, ov=None, pi_changes=None):
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        ctx = context(Path(folder), [row or citation()], ov, **(pi_changes or {}))
        w = w or work()
        before = copy.deepcopy((ctx.pis, w))
        actual = dict(identity.owned_work_byline_candidates(ctx, w))
        assert actual == expected, (label, actual, expected)
        assert (ctx.pis, w) == before
        results.append({'case': label, 'result': 'PASS', 'candidate_positions': sorted(actual)})

candidate_case('positive unique explicit quoted credit', {0: {PI}})
candidate_case('one changed title token', {}, w=work(title=TITLE + ' altered'))
candidate_case('normalized punctuation/case remains existing title identity', {0: {PI}}, w=work(title=TITLE.upper() + '.'))
for year, expected in [(2024, True), (2026, True), (2023, False), (2027, False), (None, True), ('not-a-year', False)]:
    candidate_case('work year ' + str(year), {0: {PI}} if expected else {}, w=work(publication_year=year))
candidate_case('missing source year retains existing wildcard', {0: {PI}}, row=citation(year=None))
candidate_case('optional DOI exact normalized', {0: {PI}}, row=citation(doi='https://doi.org/10.1234/OWNED'))
candidate_case('provided DOI conflicts', {}, row=citation(doi='10.1234/other'))
candidate_case('provided DOI absent in work', {}, row=citation(doi='10.1234/owned'), w=work(doi=None))
candidate_case('no DOI source retains title-only identity contract', {0: {PI}}, w=work(doi='10.1234/other'))
candidate_case('credit not literally in quote', {}, row=citation(credited_name_as_listed='Ning Li'))
candidate_case('two bare initials', {}, row=citation(credited_name_as_listed='N L', quote='N L ' + TITLE))
candidate_case('no explicit credit field', {}, row=citation(credited_name_as_listed=None))
candidate_case('unreviewed source', {}, ov={})
bad_review = review()
bad_review['source_owned_publication_review'].pop('reviewed_on')
candidate_case('review has no date', {}, ov=bad_review)
candidate_case('citation hash malformed', {}, row=citation(sha256='invalid'))
candidate_case('held PI cannot become scoped candidate', {}, pi_changes={'identityHold': {'status': 'reviewed_no_identity'}})
candidate_case('two different compatible people', {}, w=work([author(), author('Na Li', AO + 'A2')]))
first = author()
second = copy.deepcopy(first)
second.update(author_position='last', is_corresponding=True)
candidate_case('only role annotation conflict collapses without mutation', {0: {PI}}, w=work([first, second]))
candidate_case('duplicate rows without provider ID remain ambiguous', {}, w=work([author(aid=None), author(aid=None)]))
candidate_case('same full name different IDs ambiguous', {}, w=work([author(), author(aid=AO + 'A2')]))
for field, replacement in [('raw_author_name', 'Na Li'), ('raw_affiliation_strings', ['Another University']),
                           ('institutions', []), ('author', {'id': AO + 'A1', 'display_name': 'Na Li'}),
                           ('author', {'id': AO + 'A1', 'display_name': 'Ning Li', 'orcid': '0000-0000-0000-0000'})]:
    other = copy.deepcopy(first)
    other[field] = replacement
    candidate_case('same provider differing attribution ' + field + str(replacement), {}, w=work([first, other]))

def hit_case(label, setup, works, expected_positive):
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        ctx = context(Path(folder))
        setup(ctx)
        before = copy.deepcopy((ctx.pis, works))
        with patch.object(identity, 'sweep_works', lambda *args: iter(works)):
            identity.hits(ctx)
        positive = [(h[1]['id'], h[2]['raw_author_name']) for h in ctx.hits if h[4]]
        assert positive == expected_positive, (label, positive)
        assert not ctx.anchored[PI]
        assert (ctx.pis, works) == before
        results.append({'case': label, 'result': 'PASS', 'positive_hits': positive, 'global_anchors': []})

hit_case('blocked provider remains blocked', lambda c: c.pis[0].update(notOpenAlex=[AO + 'A1']), [work()], [])
hit_case('identity hold remains blocked in hits', lambda c: c.pis[0].update(identityHold={'status': 'reviewed_no_identity'}), [work()], [])
hit_case('blocked coauthor cluster remains blocked', lambda c: c.pis[0].update(blockedClusters=[{'coauthors': ['Ning Li', 'Mi Yan'], 'min_coauthors': 2}]),
         [work([author(), author('Mi Yan', AO + 'A2')])], [])
hit_case('dataset remains filtered before ingress', lambda c: None, [work(type='dataset')], [])
def held_claim(ctx):
    ctx._paper_claim_reviews = [{'id': 'fixture-hold', 'pi': PI, 'decision': 'hold', 'match': {'oa': AO + 'W999999991'}}]
    ctx._paper_claim_review_hits = collections.defaultdict(dict)
    ctx._paper_claim_blocked_hits = set()
hit_case('exact reviewed work hold remains active', held_claim, [work()], [])
def second_owned(ctx):
    second_row = citation(title=TITLE + ' second study', quote='Li N. ' + TITLE + ' second study')
    ctx.own_list[PI][norm_title(second_row['title'])] = 2025
    ctx.owned_work_credits = identity.owned_work_credit_index(ctx, {PI: [citation(), second_row]})
hit_case('two accepted scoped works do not anchor a third under same provider ID', second_owned,
         [work(), work(id=AO + 'W999999992', title=TITLE + ' second study'), work(id=AO + 'W999999993', title='Never reviewed third publication')],
         [(AO + 'W999999991', 'Ning Li'), (AO + 'W999999992', 'Ning Li')])

# Recheck the author-owned guard against all malformed field shapes independently.
malformed = citation(quote=['Li N', TITLE])
for label, bad_row in [('split quote list', citation(quote=['Li', 'N', TITLE])),
                       ('quote object', citation(quote={'credit': 'Li N', 'title': TITLE})),
                       ('title list', citation(title=[TITLE])),
                       ('title object', citation(title={'text': TITLE})),
                       ('row nonmapping', ['Li N', TITLE])]:
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        ctx = context(Path(folder))
        actual = identity.owned_work_credit_index(ctx, {PI: [bad_row]})
        assert not actual, (label, actual)
        results.append({'case': 'hardened malformed ' + label, 'result': 'PASS', 'credit_index': {}})
malformed_behavior = 'All five malformed shapes rejected before indexing; no exception or candidate.'

parent = subprocess.check_output(['git', 'show', '28275885b^:tools/pihier/identity.py'], cwd=TREE).decode()
def function_dump(source, name):
    return ast.dump(next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == name), include_attributes=False)
assert function_dump(parent, '_authorship_identity') == function_dump(code_bytes.decode(), '_authorship_identity')
assert function_dump(parent, 'authorship_identity') == function_dump(code_bytes.decode(), 'authorship_identity')
output = {'source_commit': COMMIT, 'identity_sha256': hashlib.sha256(code_bytes).hexdigest(),
          'independent_cases': results, 'passed': len(results),
          'existing_year_contract': 'Exact normalized title; source/work year absent wildcard, otherwise difference<=1. Same unchanged _authorship_identity contract. Optional DOI, if supplied, must normalize equal.',
          'existing_identity_wrapper_and_predicate_AST_unchanged': True,
          'malformed_quote_probe': {'existing_per_work_evidence_accepts_list_quote': per_work_evidence(review(), [malformed]),
                                    'new_index_behavior': malformed_behavior,
                                    'scope': 'Separate malformed-source robustness observation, not an observed canonical source or a false-positive admission.'},
          'synthetic_fixtures_only': True, 'scientific_core_or_canonical_edits': False}
(ROOT / 'adversarial-results.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
print('INDEPENDENT_ADVERSARIAL_CASES_PASS', len(results))
print('MALFORMED_QUOTE', malformed_behavior)
