"""Prepare four finite, unapplied primary-source amendments with exact preimages."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

from bs4 import BeautifulSoup
import pymupdf

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import stage_gate

q = W.P.SCRATCH / 'stage5-whu-source-20261207'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
space = lambda s: ' '.join(s.split())
before = json.loads((q / 'four-exact-scientific-preimages.json').read_text())
proposals, original_index = [], {}


def source(url, digest, artifact, role, quote=None):
    p = Path(artifact)
    assert sha(p) == digest
    if p.read_bytes().startswith(b'%PDF'):
        d = pymupdf.open(p)
        text = space(d[0].get_text())
        representation = 'original_PDF_physical_page1_PyMuPDF_whitespace_normalized_text'
    else:
        text = space(BeautifulSoup(p.read_bytes(), 'html.parser').get_text(' ', strip=True))
        representation = 'original_HTML_title_and_visible_text_whitespace_normalized'
    quote = quote if quote is not None else text[:min(len(text), 1600)]
    assert space(quote) in text
    original_index[digest] = dict(artifact=str(p), sha256=digest, extraction=representation)
    return dict(url=url, sha256=digest, source_file=str(p), quote=quote, kind=role, representation=representation)


for name in ['刘峰', '应时', '陈珉']:
    old_o = before['census-overrides-school.json']['people'][name]
    old_b = before['identity-bindings-school.json']['people'][name]
    works = before['pi-publication-lists.json']['people'][name]
    evidence = []
    if name != '陈珉':
        alias = old_o['alias_evidence'][0]
        evidence.append(source(alias['url'], alias['sha256'], alias['source_file'], 'primary_named_individual_official_profile'))
        e = works[0]
        evidence.append(source(e['url'], e['sha256'], e['source_file'], 'primary_owned_individual_bibliography'))
    else:
        for e in old_o['alias_evidence'][0]['sources']:
            quote = None
            if e['format'] == 'pdf':
                d = pymupdf.open(e['source_file'])
                t = space(d[0].get_text())
                quote = t[t.index('SHUAIHAO LI*'):t.index('Submitted 19.03.2019')].strip()
            evidence.append(source(e['url'], e['sha256'], e['source_file'],
                                   'primary_individual_paper_author_header' if e['format'] == 'pdf' else 'primary_named_individual_profile', quote))
    for entry in works:
        p = Path(entry['source_file'])
        assert sha(p) == entry['sha256']
        text = space(BeautifulSoup(p.read_bytes(), 'html.parser').get_text(' ', strip=True))
        assert space(entry['quote']) in text
    new_o = copy.deepcopy(old_o)
    review = new_o['source_owned_publication_review']
    new_o.setdefault('source_owned_publication_review_history', []).append(copy.deepcopy(review))
    review.update(reviewed_by='codex-whu-stage5-source-20261207', reviewed_on='2026-12-07', evidence=evidence,
                  primary_read_note='Fresh proposal-author reading of every selected citation and actual source ownership chain. Independent root approval is required before application. All old scholarly metadata and work/date/genre limits retained.')
    assert not stage_gate.per_work_evidence(old_o, works)
    assert stage_gate.per_work_evidence(new_o, works)
    proposals.append(dict(person=name, status='UNAPPLIED_REQUIRES_INDEPENDENT_ROOT_PRIMARY_REVIEW',
                          change='Complete the missing finite per-work source evidence and source-review field; no global identifier.',
                          exact_preimages=dict(census_override=old_o, identity_binding=old_b, credited_works=works),
                          proposed_postimages=dict(census_override=new_o, identity_binding=old_b, credited_works=works),
                          complete_selected_credit_count=len(works), primary_evidence=evidence,
                          stock_form_check_only=dict(before=False, proposed_after=True, school_gate_run=False),
                          limits=['All existing names/aliases, calendar/periods, native papers, students and other fields preserved; no new PID/ORCID/AID.',
                                  'Existing DOI/edition metadata retained, not newly certified from an unrelated catalogue. Full original printed credit retained, including source transcription quirks.',
                                  'No new year or affiliation admission. Liu2019 credits retain missing-year holds; Ying source2024 versus native2023 BatchJobs dates remain distinct; Chen original/English translation counted once under existing mapping.']))

name = '田天'
old_o = before['census-overrides-school.json']['people'][name]
old_b = before['identity-bindings-school.json']['people'][name]
works = before['pi-publication-lists.json']['people'][name]
capture = json.loads((q / 'tian-primary-recovery-receipt.json').read_text())
assert capture['status'] == 200 and not capture['followed_redirect'] and not capture['endpoint_retries']
raw = Path(capture['artifact'])
text = space(BeautifulSoup(raw.read_bytes(), 'html.parser').get_text(' ', strip=True))
assert 'Wuhan University Tian Tian--Home--Home' in text and '田天 Personal Homepage' in text
owner_quote = text[:text.index('Selected publications')].strip()
owned_quote = text[text.index('[5]'):text.index('[6]')].strip()
assert works[0]['title'] in owned_quote and 'T. Tian' in owned_quote
evidence = source('https://jszy.whu.edu.cn/tiantian123/en/index.htm', capture['sha256'], capture['artifact'],
                  'primary_named_individual_profile_and_owned_bibliography', owner_quote)
new_b, new_works = copy.deepcopy(old_b), copy.deepcopy(works)
new_b.setdefault('source_owned_publication_review_history', []).append(copy.deepcopy(new_b['source_owned_publication_review']))
new_b['source_owned_publication_review'].update(evidence=[evidence], reviewed_by='codex-whu-stage5-source-20261207', reviewed_on='2026-12-07')
new_works[0].update(sha256=capture['sha256'], source_file=capture['artifact'], quote=owned_quote,
                    observed=capture['fetched_at'], representation='original_HTML_selected_citation_whitespace_normalized')
new_b['primary_source_repair_note'] = 'Old678fbb extraction and its tool wrapper retained in proposal preimages/history; actual198e7d original supplies current literal proof. No new appointment/date/unit/DOI/global-ID approval.'
proposals.append(dict(person=name, status='UNAPPLIED_REQUIRES_INDEPENDENT_ROOT_PRIMARY_REVIEW',
                      change='Repair wrapped profile/citation proof from exact normal HTTP200 original; finite work unchanged.',
                      exact_preimages=dict(census_override=old_o, identity_binding=old_b, credited_works=works),
                      proposed_postimages=dict(census_override=old_o, identity_binding=new_b, credited_works=new_works),
                      complete_selected_credit_count=1, primary_evidence=[evidence],
                      source_recovery=capture, limits=['One existing2024 owned work only; T.Tian credit confined to this exact declared individual bibliography.',
                          'Actual source biography says2024-now CS professor; current personal field also names AI school. No home-department/rank/day/period change proposed.',
                          'Source publication DOI already present is retained, not newly proven by the faculty citation; all raw individual-school/window/genre/edition guards remain.',
                          'Existing aliasTianTian unchanged; no new global identifiers, extra titles or class/audit/native approval.']))

assert len(proposals) == 4 and sum(x['complete_selected_credit_count'] for x in proposals) == 17
packet = dict(status='UNAPPLIED_FOUR_FINITE_PRIMARY_PROPOSALS_INDEPENDENT_ROOT_REVIEW_REQUIRED',
              proposed_by='codex-whu-stage5-source-20261207', proposal_recipe_sha256=sha(Path(__file__)),
              exact_preimages_sha256=sha(q / 'four-exact-scientific-preimages.json'),
              cases=proposals, originals=list(original_index.values()),
              actual_current_native_contexts=dict(artifact=str(q / 'current-four-native-lab-paper-contexts.json'),
                  sha256=sha(q / 'current-four-native-lab-paper-contexts.json'), work_count=15,
                  scope='Existing individual targetWHU/date contexts only; no new native result or faculty-year approval.'),
              canonical_application_performed=False, native_or_gate_run=False, no_identity_or_no_papers_decisions=False,
              independent_root_review_required=True)
(q / 'four-finite-primary-amendment-proposals.json').write_text(json.dumps(packet, ensure_ascii=False, indent=2) + '\n')
print('Prepared4UNAPPLIED finite proposals/17existing credits/8actual originals;3missing source-evidence forms and1literal-original repair. No gate/native run.')
