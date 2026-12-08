"""Propose finite identity evidence from already-admitted, individually credited primary publications."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
from bs4 import BeautifulSoup

out = P.SCRATCH / 'whu-stage5-close-20261208'
out.mkdir(exist_ok=True)
source = Path(__file__).resolve().parents[3]
prior = {n: json.loads(P.data(n, 'whu', root=source, layout='split').read_text()) for n in ('census-overrides-school.json', 'pi-publication-lists.json')}
proposed = copy.deepcopy(prior)
pubs = json.loads(P.data('publisher-publications.json', 'whu').read_text())['publications']
names = {'伍春香', '喻丹丹', '安杨', '康卓', '李春葆', '贺莲', '高建华'}
cases = []
for name in sorted(names):
    selected = [p for p in pubs if p['pi'] == name]
    assert selected
    evidence, credits = [], []
    for p in selected:
        pub = p['publication']
        for layer, quote_key in (('publication', 'byline_quote'), ('ownership', 'quote'), ('school_authorship', 'quote')):
            item = p[layer]
            s = item['source']
            raw = Path(s['source_file']).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == s['sha256']
            soup = BeautifulSoup(raw, 'html.parser')
            for tag in soup(['script', 'style', 'noscript']):
                tag.decompose()
            text = ' '.join(soup.get_text(' ', strip=True).split())
            quote = ' '.join(item[quote_key].split())
            assert quote in text, (name, layer, quote)
            e = dict(s, quote=quote, kind='previously_admitted_primary_publisher_' + layer)
            if e not in evidence:
                evidence.append(e)
        s = pub['source']
        quote = pub['title_quote'] + ' | ' + pub['byline_quote']
        # A publication-credit quote must be a literal source span rather than
        # a synthetic join of the separately verified title and byline fields.
        raw = Path(s['source_file']).read_bytes()
        soup = BeautifulSoup(raw, 'html.parser')
        for tag in soup(['script', 'style', 'noscript']):
            tag.decompose()
        text = ' '.join(soup.get_text(' ', strip=True).split())
        start = text.find(pub['title_quote'])
        assert start >= 0
        end = text.find(pub['byline_quote'], start)
        assert end >= start
        quote = text[start:end + len(pub['byline_quote'])]
        credits.append(dict(title=pub['title'], year=pub['year'], url=s['url'], sha256=s['sha256'],
                            source_file=s['source_file'], quote=quote, credited_name_form=name,
                            full_credit=pub['byline'], primary_publication_id=p['id'],
                            primary_reviewed_by=p['reviewed_by'], primary_reviewed_on=p['reviewed_on'],
                            basis='Existing admitted exact primary-publication credit only; no global identifier or new publication admission.'))
    entry = proposed['census-overrides-school.json'].setdefault(name, {})
    assert not entry.get('no_identity')
    assert not entry.get('source_owned_publication_review')
    entry['source_owned_publication_review'] = dict(
        decision='owned_per_work_only', reviewed_by='codex-stage5-20261208', reviewed_on='2026-12-08',
        why='Only the exact already-admitted primary-publication credits whose author block or individual chapter credit names this Wuhan faculty member. Original title, complete byline and individual-school evidence re-read and rehashed. No global author ID, new alias, faculty interval, extra work or changed publication date is granted.',
        evidence=evidence, citations=credits, approval_scope='Existing individually credited work only; independent current identity audit required before completion.')
    assert not proposed['pi-publication-lists.json'].get(name)
    proposed['pi-publication-lists.json'][name] = credits
    cases.append(dict(person=name, existing_primary_publication_ids=[p['id'] for p in selected],
                      exact_preimage=prior['census-overrides-school.json'].get(name),
                      proposed_postimage=entry, proposed_credited_works=credits,
                      no_new_paper_or_global_identifier=True, status='PROPOSAL_NOT_APPLIED'))
for name, doc in proposed.items():
    (out / ('proposed-' + name)).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
receipt = dict(school='whu', cases=cases, case_count=len(cases), credited_entries=sum(len(c['proposed_credited_works']) for c in cases),
               status='Exact individually credited primary publisher identity proposals; not applied or independently audited.',
               source_preimages={n: hashlib.sha256(P.data(n, 'whu', root=source, layout='split').read_bytes()).hexdigest() for n in prior},
               source_originals_rehashed=True, all_required_literal_credit_and_identity_quotes_verified=True,
               no_canonical_or_branch_scientific_write=True)
(out / 'publisher-seven-proposals.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('PUBLISHER_IDENTITY_PROPOSALS', len(cases), receipt['credited_entries'], flush=True)
