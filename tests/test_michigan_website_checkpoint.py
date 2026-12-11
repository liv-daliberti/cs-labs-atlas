"""A discovery-only checkpoint must reject any change to scientific facts."""
import copy
from pathlib import Path
import runpy

import pytest


@pytest.fixture
def checkpoint():
    return runpy.run_path(str(Path(__file__).resolve().parents[1] /
        'reports/schools/michigan-stage5-close-20261209/website_checkpoint.py'))


@pytest.fixture
def plans():
    witness = dict(source='department_listing_link', url='http://www.cond.org/',
                   on='https://www.eecs.umich.edu/eecs/faculty/csefaculty.html',
                   source_sha256='a' * 64, at='2026-10-31', href='http://www.cond.org/', anchor='Adar, Eytan')
    record = dict(pi='Eytan Adar', url='http://www.cond.org/', kind='lab_site',
                  checks=[dict(source='prior', result='retained')], official_link_evidence=[witness])
    old = dict(scientific_preimage_sha256='unchanged', source_cases=[dict(person='A')], new_layers=[],
        supplemental_website_repairs=dict(proposal=dict(path='/old-proposal')),
        operations=[dict(layer='identity-bindings-school.json', source='/original-source',
                         record=dict(person='A', openalex=['A1'])),
                    dict(layer='lab-websites.json', source='/old-proposal', record=record)])
    new = copy.deepcopy(old)
    new['supplemental_website_repairs']['proposal']['path'] = '/new-proposal'
    new['operations'][1]['source'] = '/new-proposal'
    new['operations'][1]['record']['checks'].append(copy.deepcopy(witness))
    return old, new


def test_only_existing_verified_link_append_can_reuse_science(checkpoint, plans):
    assert checkpoint['exact_plan_delta'](*plans) == ['Eytan Adar']


@pytest.mark.parametrize('mutation', ['identity', 'url', 'kind', 'old_check', 'extra_check', 'witness', 'scope', 'layers', 'baseline'])
def test_checkpoint_rejects_unrelated_changes(checkpoint, plans, mutation):
    old, new = plans
    record = new['operations'][1]['record']
    if mutation == 'identity':
        new['operations'][0]['record']['openalex'] = ['A2']
    elif mutation in {'url', 'kind'}:
        record[mutation] = 'unreviewed replacement'
    elif mutation == 'old_check':
        record['checks'][0]['result'] = 'changed'
    elif mutation == 'extra_check':
        record['checks'].append(dict(source='web_search_reviewed'))
    elif mutation == 'witness':
        record['official_link_evidence'][0]['href'] = 'https://other.example/'
    elif mutation == 'scope':
        new['source_cases'][0]['person'] = 'Different PI'
    elif mutation == 'layers':
        new['new_layers'].append('unreviewed-layer.json')
    else:
        new['scientific_preimage_sha256'] = 'different baseline'
    with pytest.raises(ValueError):
        checkpoint['exact_plan_delta'](old, new)


def test_checkpoint_runtime_approval_must_include_new_and_removed_paths(checkpoint):
    delta = checkpoint['runtime_delta']({'old.py': '1', 'same.py': 'x'}, {'new.py': '2', 'same.py': 'x'})
    assert delta == {'new.py': dict(before=None, after='2'), 'old.py': dict(before='1', after=None)}
