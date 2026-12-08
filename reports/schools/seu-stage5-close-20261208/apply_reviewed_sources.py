"""Apply the independently reviewed SEU source batch to this private branch only."""
import copy
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path

from bs4 import BeautifulSoup

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import school_closeout as C
import stage_gate as G

SOURCE = Path(__file__).resolve().parents[3]
REPORT = Path(__file__).resolve().parent
SCRATCH = P.SCRATCH / 'seu-stage5-close-20261208'
WORKER = 'codex-stage5-20261208'
DATE = '2026-12-08'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def receipt(path):
    return dict(path=str(path), sha256=sha(path))


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def target(name):
    path = P.data(name, 'seu', root=SOURCE, layout='split')
    assert SOURCE in path.resolve().parents, ('Private reviewed route required', path)
    return path


def source_refs(value):
    if isinstance(value, dict):
        if value.get('url') and value.get('sha256'):
            yield value
        for child in value.values():
            yield from source_refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from source_refs(child)


def append_unique(rows, values):
    for value in values:
        if value not in rows:
            rows.append(copy.deepcopy(value))


def main():
    application = REPORT / 'source-application.json'
    assert not application.exists(), 'Preserve the original application receipt.'
    initial = read(REPORT / 'initial-board.json')
    allowed = set(initial['people'])
    assert len(allowed) == 58 and initial['stage5_findings'] == 104
    names = ('census-overrides-school.json', 'identity-bindings-school.json', 'pi-publication-lists.json', 'lab-coverage-reasons.json')
    before = {name: read(target(name)) if target(name).exists() else {} for name in names}
    state_before = {name: C.fingerprint(target(name)) for name in names}
    data = copy.deepcopy(before)
    overrides, bindings, lists, reasons = (data[name] for name in names)
    review_paths = [REPORT / 'independent-source-review' / name for name in (
        'calendar-review-v1.json', 'identity-review-v1.json', 'source-b-review-v1.json', 'source-c-review-v1.json')]
    reviews = [receipt(path) for path in review_paths]
    for path in review_paths:
        value = read(path)
        assert value['reviewer'] != WORKER and not value.get('audit_drawn')
    identity_review = read(review_paths[1])
    assert len(identity_review['decisions']) == 5 and all(d['decision'].startswith('approve') for d in identity_review['decisions'])
    packets, publications = [], {}
    for filename in ('finite-owned-final-subset-v2.json', 'migrated-three-finite-proposals.json',
                     'shen-finite-owned-proposal.json', 'hongbing-finite-owned-proposal.json',
                     'chenweiwei-finite-and-calendar-proposal.json', 'songze-finite-owned-proposal.json'):
        path = REPORT / 'source-a' / filename
        value = read(path)
        packets.append(path)
        for proposal in value.get('proposals') or [value]:
            publications[proposal['person']] = copy.deepcopy(proposal['publications'])
    qpath = REPORT / 'source-a/qiang-zhou-primary-publisher-proposal.json'
    q = read(qpath)
    packets.append(qpath)
    publications['周强'] = [dict(title=q['primary_article_title'], year=q['year'], url=q['source']['url'], source=q['source']['url'],
                                sha256=q['source']['sha256'], original_source_file=q['source']['local_original'],
                                quote=q['primary_article_title'] + ' ; ' + q['author_affiliation_quote'],
                                quote_kind='separate_primary_title_and_author_affiliation_passages_on_physical_page_1',
                                credited_name='Qiang Zhou', credit_style='printed_personal_name', citation_boundary='primary_JMLR_page1',
                                publication_section='Primary journal article title/byline', raw_collection_limit='Known published paper absent from the complete retained inventory; no raw work or ID invented.')]
    for filename in ('first-seven-finite-proposals-v3.json', 'additional-four-finite-proposals-v2.json',
                     'two-historical-owned-proposals.json', 'final-four-primary-proposals-v2.json'):
        path = REPORT / 'source-b' / filename
        packets.append(path)
        for person, proposal in read(path).items():
            publications[person] = copy.deepcopy(proposal['pi_publication_list_additions'])
    cpath = REPORT / 'source-c/final-three-case-proposals.json'
    packets.append(cpath)
    for proposal in read(cpath)['proposals']:
        publications[proposal['person']] = copy.deepcopy(proposal['publications'])
    assert len(publications) == 43 and sum(map(len, publications.values())) == 107
    assert set(publications) <= allowed
    for person, credits in publications.items():
        evidence = []
        for credit in credits:
            original = Path(credit['original_source_file'])
            assert sha(original) == credit['sha256'], original
            append_unique(evidence, [dict(url=credit['url'], sha256=credit['sha256'], quote=credit['quote'], original_source_file=str(original))])
            # A provider DOI narrows a finite work; it never expands a name or dates.
            if credit.get('indexed_doi') and not credit.get('doi'):
                credit['doi'] = credit['indexed_doi']
            if person == '曹玖新' and credit.get('credited_name') == 'Cao, Jiuxin':
                credit['credited_name_as_listed'] = credit['credited_name']
                credit['credited_name'] = 'Cao Jiuxin'
                credit['credited_name_normalization'] = 'Comma punctuation removed from literal family-first credit only; no new full name, order, alias or identifier inferred.'
        o = overrides.setdefault(person, {})
        assert not o.get('no_identity') and not o.get('no_papers'), ('Do not silently replace a prior hold', person)
        review = dict(decision='owned_per_work_only', reviewed_by=WORKER, reviewed_on=DATE,
                      why=f"Independently read exact primary publication evidence for {person}; literal personal credits are scoped to the {len(credits)} selected works. No global name, identifier, calendar, genre or publication-date grant follows from this list.",
                      evidence=evidence, independent_source_reviews=reviews)
        if o.get('source_owned_publication_review'):
            review['previous_review_preserved'] = o['source_owned_publication_review']
        o['source_owned_publication_review'] = review
        append_unique(lists.setdefault(person, []), credits)
        assert G.per_work_evidence(o, lists[person]), person

    parent_path = SCRATCH / 'root/parent-three-identity-proposals.json'
    parent = read(parent_path)
    assert sha(parent_path) == identity_review['decisions'][0]['proposal']['sha256']
    for proposal in parent['proposals']:
        person = proposal['person']
        b = bindings.setdefault(person, {})
        append_unique(b.setdefault('aliases', []), proposal['aliases'])
        if proposal.get('dblp'):
            append_unique(b.setdefault('dblp', []), proposal['dblp'])
            b['dblp_identity_review'] = dict(decision='matched', reviewed_by=WORKER, reviewed_on=DATE, why=proposal['why'], evidence=proposal['evidence'])
        else:
            append_unique(b.setdefault('openalex', []), proposal['openalex'])
            b.update(why_openalex=proposal['why'], openalex_evidence=proposal['evidence'],
                     openalex_identity_review=dict(route='existing_owner_D0011_Q0354', confidence='medium', reviewed_by=WORKER,
                                                   reviewed_on=DATE, proposal=proposal, independent_source_review=reviews[1]))
        b.update(reviewer=WORKER, reviewed_on=DATE, dblp_orcid_review=dict(allowed=[], why='No inherited ORCID without independent personal primary proof.', evidence=[]))
    for folder, filename, person in [('source-a', 'hongbing-direct-dblp-proposal.json', '王红兵'), ('source-b', '张金霞-direct-dblp-proposal.json', '张金霞')]:
        path = REPORT / folder / filename
        proposal = read(path)
        packets.append(path)
        b = bindings.setdefault(person, {})
        append_unique(b.setdefault('aliases', []), proposal.get('aliases') or proposal['proposed_aliases'])
        append_unique(b.setdefault('dblp', []), proposal.get('dblp') or proposal['proposed_dblp'])
        b['dblp_orcid_review'] = proposal['dblp_orcid_review']
        b['dblp_orcid_review'].setdefault('evidence', [])
        b['reviewer'], b['reviewed_on'] = WORKER, DATE
        b['dblp_identity_review'] = proposal.get('dblp_identity_review') or dict(decision='matched', reviewed_by=WORKER, reviewed_on=DATE, why=proposal['why'], evidence=[proposal['source']])

    # Read only independently approved career boundaries; held entry ranks stay held.
    all_values = [read(path) for path in packets] + [parent, read(REPORT / 'source-c/source-read-receipt.json')]
    for folder, filename in [('source-a', 'calendar-proposals.json'), ('source-a', 'additional-calendar-proposals.json'), ('source-b', 'optional-calendar-proposals-v1.json')]:
        path = REPORT / folder / filename
        packets.append(path)
        all_values.append(read(path))
    refs = {}
    for value in all_values:
        for item in source_refs(value):
            refs.setdefault(item['sha256'], item)
    calendar_rows = read(review_paths[0])['rows']
    calendar_changes = []
    for row in calendar_rows:
        if not row['verdict'].startswith('approve'):
            continue
        assert sha(row['packet']) == row['packet_sha256']
        originals = row.get('originals') or [row['original']]
        evidence = []
        quotes = row.get('quote')
        if isinstance(quotes, list):
            quotes = ' ; '.join(quotes)
        periods = row.get('periods') or [dict(start=row['start'], end=None, asof=row['asof'], datePrecision=row['datePrecision'], quote=quotes)]
        for original in originals:
            assert sha(original['path']) == original['sha256']
            ref = refs[original['sha256']]
            for period in periods:
                quote = period.get('quote') or quotes
                evidence.append(dict(url=ref['url'], sha256=original['sha256'], quote=quote, original_source_file=original['path'],
                                     kind='faculty_end_moved' if row['person'] == '陈巍巍' else 'explicit_faculty_career'))
        for period in periods:
            value = {k: v for k, v in period.items() if k != 'quote'}
            value.update(evidence=evidence, reviewed_by=WORKER, reviewed_on=DATE, independent_source_review=reviews[0], note=row['limitations'])
            append_unique(overrides.setdefault(row['person'], {}).setdefault('periods', []), [value])
        calendar_changes.append(row['person'])
    # Extra factual dates were independently reviewed in the identity/C receipts.
    chau = next(p for p in parent['proposals'] if p['person'] == 'Chau Vincent')
    span = chau['additional_period']
    old = chau['evidence'][1]
    append_unique(overrides.setdefault('Chau Vincent', {}).setdefault('periods', []), [dict(start=span['start'], end=None, asof=span['asof'], datePrecision='year',
                  evidence=[dict(url=old['url'], sha256=old['sha256'], quote='2021 - now Associate Professor, Southeast University, China', original_source_file=old['original'])],
                  reviewed_by=WORKER, reviewed_on=DATE, independent_source_review=reviews[1], note=span['basis'])])
    calendar_changes.append('Chau Vincent')
    li = read(review_paths[3])['additional_calendar_source_review']
    assert li['decision'] == 'approve_source_bounded_courtesy_period'
    li_refs = read(cpath)['proposals'][0]
    for item in source_refs(li_refs):
        refs.setdefault(item['sha256'], item)
    evidence = []
    for original in li['actual_sources']:
        assert sha(original['path']) == original['sha256']
        ref = refs[original['sha256']]
        soup = BeautifulSoup(Path(original['path']).read_bytes(), 'html.parser')
        for tag in soup(['script', 'style']):
            tag.decompose()
        text = soup.get_text(' ', strip=True)
        terms = ['2011年3月', '2011 年 3 月', '兼职教授', '2026年3月25日', '李幼平']
        excerpts = []
        for term in terms:
            position = text.find(term)
            if position >= 0:
                append_unique(excerpts, [text[max(0, position - 70):position + 280]])
        assert excerpts, original['path']
        evidence.append(dict(url=ref['url'], sha256=original['sha256'], quote=' … '.join(excerpts), quote_kind='selected_literal_primary_passages', original_source_file=original['path'],
                             kind='faculty_end_deceased' if 'd3f825' in original['sha256'] else 'explicit_courtesy_faculty'))
    append_unique(overrides.setdefault('李幼平', {}).setdefault('periods', []), [dict(start=li['start'], end=li['end'], startPrecision='month', endPrecision='day',
                  evidence=evidence, reviewed_by=WORKER, reviewed_on=DATE, independent_source_review=reviews[3], note=li['limits'])])
    calendar_changes.append('李幼平')
    assert len(calendar_changes) == 12

    coverage_path = REPORT / 'source-b/twelve-anchored-coverage-proposals-v2.json'
    packets.append(coverage_path)
    for person, value in read(coverage_path).items():
        papers = copy.deepcopy(value['papers'])
        papers.update(reviewed_by=WORKER, reviewed_on=DATE, independent_source_reviews=reviews)
        reasons.setdefault(person, {})['papers'] = papers
    # These are known positive publications / genuine linkage limits, not absences.
    for person, code, why in [
        ('周强', 'known_primary_work_absent_retained_inventory', 'The primary2022 JMLR article explicitly credits Qiang Zhou at SEU and matches his official personal email. The complete706-page/139999-work retained inventory has no exact title. Unqualified DBLP43/3182 is a mixed catch-all and is not inherited. The known paper is preserved as a finite positive source credit; this is a collection/materialization gap, not publication absence.'),
        ('陈从颜', 'known_primary_work_absent_retained_inventory', 'The actual2024 primary GPU article prints Chinese陈从颜 and EnglishCHEN Congyan, individual SEUAutomation affiliation, biography and matching institutional email. Its exact DOI is absent from all139999retained works. The known2026 Wiley lead remains uncredited because its primary source was challenged/unread. Preserve both the positive2024publication and the unresolved2026lead; no global cluster or publication absence is asserted.'),
        ('柴琳', 'literal_cross_script_native_credit_unmaterialized', 'The personally read named official profile prints柴琳 in three exact2025personal citations, with English titles/DOIs. The exact retained works have literal Lin Chai SEU bylines. No global Latin alias/cluster has been granted from this correspondence. The unchanged stock literal credited-name index does not translate the printed Han credit into the Latin authorship; the actual stock preflight returns no byline candidate. These remain finite positive owned publications and an explicit native linkage limitation, not a no-publications claim or an implicit global name grant.')]:
        sources = [dict(url=c['url'], sha256=c['sha256'], source_file=c['original_source_file'], quote=c['quote']) for c in publications[person]]
        sources.append(dict(kind='complete_retained_original_inventory_and_DBLP_search', path=str(SCRATCH / 'source-index/handoff.json'), sha256=sha(SCRATCH / 'source-index/handoff.json'),
                            works=139999, pages=706, complete_dblp_records=12928181))
        reasons.setdefault(person, {})['papers'] = dict(code=code, why=why, sources_checked=sources, reviewed_by=WORKER, reviewed_on=DATE, independent_source_reviews=reviews)

    changed = {}
    for name in names:
        changed[name] = sorted(person for person in set(before[name]) | set(data[name]) if before[name].get(person) != data[name].get(person))
        assert set(changed[name]) <= allowed, (name, changed[name])
        assert C.fingerprint(target(name)) == state_before[name]
    for person, rows in before['pi-publication-lists.json'].items():
        assert all(row in lists[person] for row in rows)
    for name in names:
        write(target(name), data[name])
    app = dict(school='seu', recorded_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), worker=WORKER,
               source_cases=58, original_findings=104, finite_credit_people=len(publications), selected_finite_credits=sum(map(len, publications.values())),
               new_identifier_people=['王红兵', '蒋嶷川', 'Chau Vincent', '邢方圆', '张金霞'], calendar_people=calendar_changes,
               existing_entries_preserved=True, native_or_canonical_writes=False, changed_people=changed,
               private_reviewed_files={name: dict(path=str(target(name)), before=state_before[name], after=C.fingerprint(target(name))) for name in names},
               source_packets=[receipt(path) for path in packets], independent_reviews=reviews,
               notes='All source cases researched before the first private native. Actual native source findings remain diagnostic until measured; no audit draw is authorized by this receipt.')
    write(application, app)
    board = dict(school='seu', all_source_cases_researched=True, allowed_changed_people=sorted(allowed),
                 supplemental_identity_cases=app['new_identifier_people'], original_stage5_findings=104,
                 source_cases=[dict(id='person-' + person, person=person, status='resolved',
                                    original_findings=initial['people'][person]['findings'],
                                    source_disposition='positive_identifier' if person in app['new_identifier_people'] else 'owned_per_work' if person in publications else 'existing_anchor_with_individual_coverage',
                                    receipts=[receipt(application)] + reviews) for person in sorted(allowed)],
                 audit_instruction='Draw only after actual successful native completion, strict preservation and zero non-audit findings; all mandatory owned-work rows must be included.')
    board['cases'] = [dict(id=row['id'], status='resolved', receipt=receipt(application)) for row in board['source_cases']]
    write(REPORT / 'repair-board.json', board)
    print(json.dumps(dict(source_cases=58, finite_credits=app['selected_finite_credits'], calendars=len(calendar_changes), changed_people=changed), ensure_ascii=False))


if __name__ == '__main__':
    main()
