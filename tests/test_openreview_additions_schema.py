"""The existing approved OpenReview writer uses the reviewed-additions schema."""
import json
from pathlib import Path

import pytest

import openreview_students as O
import schema_check as S


SCHEMA = json.loads((Path(__file__).resolve().parents[1] / 'schemas' /
                     'labpage-additions.schema.json').read_text())
ROW_SCHEMA = dict(SCHEMA['$defs']['student'], **{'$defs': SCHEMA['$defs']})


def writer_row(end):
    result = dict(profile=dict(id='~Student_Example1', content=dict(names=[dict(fullname='Student Example')])),
                  history=dict(institution=dict(name='Example University', domain='example.edu'),
                               position='PhD student', start=2019, end=end),
                  relation=dict(relation='advisor', name='Professor Example'), role='phd', flags=[])
    candidate = dict(pi='Professor Example', name='Student Example', window=[2016, 2026])
    return O.build_row(result, candidate, 'a' * 64, '2026-11-30T12:00:00Z')


@pytest.mark.parametrize('end', [2023, None])
def test_actual_openreview_writer_rows_conform(end):
    assert S.validate(writer_row(end), ROW_SCHEMA) == []


@pytest.mark.parametrize('field,value', [('rule', 'R-STU-99'), ('years_basis', 'guessed_dates')])
def test_unknown_admission_rule_and_date_basis_still_fail(field, value):
    row = writer_row(None)
    row[field] = value
    assert any(field in path for path, _ in S.validate(row, ROW_SCHEMA))
