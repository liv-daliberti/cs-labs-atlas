"""Exact reviewed observations that do not prove a current faculty appointment.

The observed source remains in the census. This only prevents the same invalid
observation from re-entering through a dated census source or yearly listing.
It never excludes a person, grants an identity or fabricates a career interval.
"""
import re


def reviewed_observations(override):
    review = override.get('source_role_corrections')
    if review is None:
        return {}
    if (not isinstance(review, dict) or not review.get('why') or not review.get('reviewed_by')
            or not review.get('independently_reviewed_by')
            or review['reviewed_by'] == review['independently_reviewed_by']
            or not isinstance(review.get('observations'), list) or not review['observations']):
        raise ValueError('Source-role corrections require exact observations and independent review')
    observations = {}
    for observation in review['observations']:
        if (not isinstance(observation, dict) or not observation.get('quote') or not observation.get('why')
                or not observation.get('observed') or not re.match(r'https?://', observation.get('url') or '')
                or not re.fullmatch(r'[0-9a-f]{64}', observation.get('sha256') or '')
                or observation.get('disposition') not in {'not_appointment_proof', 'qualified_role'}):
            raise ValueError('Source-role correction needs a source URL, hash, full quote, date and disposition')
        key = (observation['url'], observation['sha256'])
        if key in observations:
            raise ValueError('Duplicate exact source-role observation')
        if observation['disposition'] == 'qualified_role' and (
                observation.get('rank') not in {'ladder', 'emeritus', 'research', 'adjunct', 'courtesy', 'visiting', 'teaching', 'other'}
                or not observation.get('title')):
            raise ValueError('Qualified role needs its literal title and source-stated rank')
        observations[key] = observation
    return observations


def rejected_observations(override):
    return {key for key, observation in reviewed_observations(override).items()
            if observation['disposition'] == 'not_appointment_proof'}


def qualified(source, observations):
    observation = observations.get((source.get('url') or source.get('capture_url'), source.get('sha256')))
    if not observation or observation['disposition'] != 'qualified_role':
        return source
    result = dict(source, quote=observation['quote'], rank=observation['rank'])
    for field in ('titles', 'dept_title'):
        if field in result:
            result[field] = [observation['title']]
    if 'rank_as_listed' in result:
        result['rank_as_listed'] = observation['title']
    return result


def rejected(source, observations):
    return (source.get('url') or source.get('capture_url'), source.get('sha256')) in observations


def active_periods(periods):
    """Keep source history while withdrawing an exact independently retired inference."""
    active = []
    for period in periods:
        review = period.get('retired_by_source_review')
        if review is None:
            active.append(period)
            continue
        if (not isinstance(review, dict) or not review.get('why') or not review.get('reviewed_by')
                or not review.get('independently_reviewed_by')
                or review['reviewed_by'] == review['independently_reviewed_by']
                or review.get('disposition') != 'replace_inferred_continuity_with_year_points'
                or not isinstance(review.get('replacement_year_proofs'), list) or not review['replacement_year_proofs']):
            raise ValueError('Retiring a faculty period needs independent review and exact replacement year proofs')
        for proof in review['replacement_year_proofs']:
            if (not isinstance(proof, dict) or not proof.get('url') or not proof.get('quote')
                    or not re.fullmatch(r'[0-9a-f]{64}', proof.get('sha256') or '')
                    or type(proof.get('supported_role_year')) is not int):
                raise ValueError('Retired faculty period has an incomplete replacement source point')
    return active
