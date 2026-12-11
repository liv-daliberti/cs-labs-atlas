"""Validate independently reviewed website-kind metadata, never website ownership.

The entire existing register and every original positive source stay bound.
Only selected-page kind and its explanatory metadata may change.
"""
import copy
import gzip
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit


FIELDS = {'kind', 'reason_code', 'reason', 'classification_source_review'}
SELECTION_FIELDS = FIELDS | {'url', 'sha256', 'found_via', 'official_link_status', 'official_link_evidence',
                            'verified', 'verified_by', 'verification_reason', 'prior_website_selection',
                            'people_page', 'pubs_page', 'listed_on', 'evidence', 'verification_quote',
                            'students_page_status', 'papers_page_status', 'audited_at', 'checked_at', 'upstream_audit_reason', 'checks'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reference(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def checked(item):
    require(reference(item['path']) == item, 'Website source reference changed')
    return json.loads(Path(item['path']).read_text())


def reviewed_repairs(proposal_path, review_path, baseline_stores, workers, find, prior_operations=None):
    require(bool(proposal_path) == bool(review_path), 'Website repairs require exact independent acceptance')
    if not proposal_path:
        return [], [], []
    proposal = json.loads(Path(proposal_path).read_text())
    review = json.loads(Path(review_path).read_text())
    require(proposal.get('schema_version') == 1 and proposal.get('school') == 'michigan', 'Wrong website proposal')
    require(review.get('verdict') == 'pass' and review.get('accepted_proposal') == reference(proposal_path),
            'Website review must accept the exact proposal')
    require(review.get('reviewer') and review['reviewer'] not in set(workers) | {proposal['source_worker']},
            'Website reviewer authored the source')
    inventory = checked(proposal['inventory'])
    policy = checked(proposal['classification_policy_review'])
    require(policy.get('verdict') == 'pass', 'Website policy interpretation is not accepted')
    rows = find('michigan', 'lab-websites.json', stores_dir=baseline_stores)
    baseline = {record['pi']: dict(id=ident, container=container, entry_key=entry_key, record=record)
                for ident, container, _, entry_key, _, record in rows}
    require(len(baseline) == len(rows) == 381, 'Website correction must bind the complete existing register')
    if prior_operations:
        prior = checked(proposal['prior_approved_plan'])
        applied = checked(proposal['prior_private_application'])
        accepted = checked(proposal['prior_application_independent_review'])
        require(prior['operations'] == prior_operations and applied['plan'] == proposal['prior_approved_plan']
                and applied['canonical_scientific_writes'] is False, 'Website inventory binds another prior scientific replay')
        require(accepted.get('verdict') == 'pass' and accepted.get('plan') == proposal['prior_approved_plan']
                and accepted.get('private_application') == proposal['prior_private_application']
                and accepted.get('private_source_store') == proposal['baseline_store'], 'Prior private replay lacks exact independent acceptance')
        require(reference(proposal['baseline_store']['path']) == proposal['baseline_store'], 'Prior private source store changed')
        require(len(applied['operations']) == len(prior_operations), 'Incomplete prior API replay')
        for op, actual in zip(prior_operations, applied['operations']):
            require((actual['layer'], actual.get('entry_key'), actual.get('superseded_id'))
                    == (op['layer'], op.get('entry_key'), op.get('before_id')), 'Prior API result sequence changed')
            if op['layer'] == 'lab-websites.json':
                person = op['before_record']['pi']
                current = baseline[person]
                require(current['id'] == op['before_id'] and current['record'] == op['before_record']
                        and op['record']['pi'] == person, 'Prior website operation preimage changed')
                baseline[person] = dict(id=actual['evidence_id'], container=current['container'],
                                        entry_key=current['entry_key'], record=copy.deepcopy(op['record']))
    cases = inventory['cases']
    require(len(cases) == len({c['person'] for c in cases}) == 381
            and {c['person'] for c in cases} == set(baseline), 'Website inventory is incomplete')
    require(all(case['before'] == baseline[case['person']] for case in cases), 'Website inventory preimage changed')
    require(review.get('whole_class_inventory') == proposal['inventory'], 'Independent review must bind the entire class')
    by_person = {case['person']: case for case in cases}
    for case in cases:
        if case['before']['record'].get('url'):
            require(case['source_available'] and case.get('source'), 'A positive website source was not reopened')
            require(reference(case['source']['original'])['sha256'] == case['before']['record']['sha256'],
                    'Original website bytes changed')
    operations = proposal['operations']
    people = [op['before_record']['pi'] for op in operations]
    require(people and len(people) == len(set(people)), 'Duplicate or empty website corrections')
    verdicts = review['cases']
    if isinstance(verdicts, list):
        require(len(verdicts) == len({row['person'] for row in verdicts}), 'Duplicate website verdict')
        verdicts = {row['person']: row for row in verdicts}
    require(set(verdicts) == set(people) and all(row.get('verdict') == 'pass' for row in verdicts.values()),
            'Every exact website correction requires an independent verdict')
    result = []
    for op in operations:
        old, new = op['before_record'], op['record']
        person = old['pi']
        current = baseline[person]
        require(not any(p['layer'] == op['layer'] and p.get('before_record', {}).get('pi') == person
                        for p in prior_operations or []), 'Website correction overlaps a prior scientific operation')
        require(op['layer'] == 'lab-websites.json' and op['before_id'] == current['id']
                and op.get('container') == current['container'] and op.get('entry_key') == current['entry_key']
                and not op.get('sub_key') and not op.get('shared'), 'Website API location changed')
        require(old == current['record'], 'Website operation preimage changed')
        changed = {key for key in old.keys() | new.keys()
                   if (key in old, old.get(key)) != (key in new, new.get(key))}
        selection = op.get('selection_correction')
        require(changed and changed <= (SELECTION_FIELDS if selection else FIELDS)
                and (selection or old.get('kind') != new.get('kind')),
                'Website repair changed ownership, URL, source, coverage, member or paper facts')
        kind = new.get('kind')
        require(kind in {'lab_site', 'pi_homepage'}, 'Unsupported website kind')
        require(new.get('reason_code') == ('lab_site' if kind == 'lab_site' else 'pi_homepage_only_no_lab_site'),
                'Website reason differs from accepted kind')
        source_review = new.get('classification_source_review') or {}
        expected_sha, expected_url, expected_title = old.get('sha256'), old.get('url'), by_person[person]['title']
        if selection:
            from bs4 import BeautifulSoup
            require(selection.get('kind') == 'replace_selected_article_with_retained_own_site', 'Unsupported website selection correction')
            replacement, official = selection['replacement_source'], selection['official_link_source']
            require(reference(replacement['original'])['sha256'] == replacement['sha256'] == new.get('sha256')
                    and reference(official['original'])['sha256'] == official['sha256'], 'Website replacement original changed')
            raw = Path(replacement['original']).read_bytes()
            soup = BeautifulSoup(gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw, 'html.parser')
            text = ' '.join(soup.get_text(' ', strip=True).split())
            require(all(selection.get(k) and selection[k] in text for k in ('name_quote', 'tie_quote', 'member_quote')),
                    'Replacement homepage lacks exact person, institution or member evidence')
            evidence = new.get('official_link_evidence') or []
            require(len(evidence) == 1 and evidence[0].get('source') == 'department_listing_link'
                    and (urlsplit(evidence[0].get('on') or '').hostname or '').endswith('.umich.edu')
                    and evidence[0].get('source_sha256') == official['sha256']
                    and evidence[0].get('source_original') == official['original']
                    and evidence[0].get('url') == new.get('url'), 'Replacement site lacks its exact school listing link')
            from lab_websites import official_check
            require(new.get('checks') == list(old.get('checks') or []) + evidence
                    and official_check(evidence[0], new['url']),
                    'Replacement discovery checks must append only the exact verified official link')
            source = BeautifulSoup(Path(official['original']).read_bytes(), 'html.parser')
            require(any(a.get_text(' ', strip=True) == evidence[0].get('anchor')
                        and a['href'] == evidence[0].get('href')
                        and urljoin(evidence[0]['on'], a['href']) == new['url']
                        for a in source.find_all('a', href=True)), 'Replacement official anchor is not literal')
            prior = new.get('prior_website_selection') or {}
            require(prior.get('url') == old.get('url') and prior.get('sha256') == old.get('sha256')
                    and prior.get('kind') == old.get('kind') and prior.get('reason'), 'Prior authored article provenance was lost')
            metadata_fields = ('people_page', 'pubs_page', 'listed_on', 'evidence', 'verification_quote',
                               'audited_at', 'checked_at', 'students_page_status', 'papers_page_status', 'upstream_audit_reason')
            require(prior.get('former_active_metadata') == {key: old.get(key) for key in metadata_fields},
                    'Former article selection metadata was lost')
            require(new.get('people_page') == new['url'] and new.get('pubs_page') == new['url']
                    and new.get('listed_on') == evidence[0]['on']
                    and all(new.get(key) is None for key in ('students_page_status', 'papers_page_status', 'audited_at', 'upstream_audit_reason')),
                    'Replacement source inherited unsupported article audit or section assertions')
            selected_evidence = new.get('evidence') or {}
            require(selected_evidence.get('url') == new['url'] and selected_evidence.get('sha256') == new['sha256']
                    and selected_evidence.get('quote') and selected_evidence['quote'] in text
                    and new.get('verification_quote') and new['verification_quote'] in text,
                    'Active website evidence still names another selected source')
            expected_sha, expected_url = new['sha256'], new['url']
            expected_title = ' '.join(soup.title.get_text(' ', strip=True).split()) if soup.title else ''
        require(source_review.get('reviewed_by') == proposal['source_worker']
                and source_review.get('source_sha256') == expected_sha
                and source_review.get('source_url') == expected_url
                and source_review.get('literal_title') == expected_title
                and source_review.get('why'), 'Website correction lost its source-qualified explanation')
        result.append(dict(copy.deepcopy(op), source=str(Path(proposal_path).resolve()),
                           independent_reviewer=review['reviewer']))
    return result, [reference(proposal_path), reference(review_path)], copy.deepcopy(proposal['source_cases'])
