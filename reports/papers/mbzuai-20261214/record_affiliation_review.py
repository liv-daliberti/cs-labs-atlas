"""Serialize the worker's direct read of all collected primary title pages.

This is explicitly not an independent acceptance audit. Source versions and
unreadable/access outcomes remain separate; no school absence is inferred.
"""
import collections
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
receipts = json.loads((out / 'affiliation-receipts.json').read_text())
assert len(receipts) == 107 and receipts[-1]['url'].endswith('/2609/2609.04344v1.pdf')
worker = os.environ.get('ATLAS_SESSION', 'codex-brown-stage4-20261214')
notes = {
    3: 'The v1 title differs from the indexed later title. Eric P. Xing has marker 2; the read v1 does not establish his later edition school affiliation. Review the actual published counterpart, not an absence assertion.',
    19: 'The original v1 assigns Ian Reid to Adelaide and CNRS CROSSING. It cannot establish the later native edition affiliation; no absence claim about later versions.',
    20: 'The original v1 assigns Michalis Vazirgiannis to Ecole Polytechnique and KTH. A later indexed edition needs its own primary school proof.',
    31: 'The original v1 assigns Michalis Vazirgiannis to Ecole Polytechnique. A later indexed edition needs its own primary school proof.',
    34: 'The original v1 assigns Michalis Vazirgiannis to Ecole Polytechnique. A later indexed edition needs its own primary school proof.',
    37: 'The literal source prints MBUZAI. Do not silently normalize that acronym or certify an individual school block from a presumed typo.',
    84: 'The title page has one shared institution list without individual author markers. It does not establish which listed institution belongs to Tongliang Liu or Mingming Gong.',
}
source_reviews, by_claim = [], collections.defaultdict(list)
for number, record in enumerate(receipts, 1):
    review = dict(source_number=number, url=record['url'], status=record['status'],
                  sha256=record.get('sha256'), claims=record['claims'], reviewed_by=worker,
                  decision='access_or_format_unresolved', note='No usable original author header was accepted; no absence inferred.')
    if record.get('layout_extraction_status') == 0:
        path = out / 'affiliation-originals' / (record['sha256'] + '.layout.txt')
        flat = ' '.join(path.read_text().split())
        header = re.split(r'\bABSTRACT\b|\bAbstract\b|\bA B S T R A C T\b|\bA BSTRACT\b', flat, 1)[0]
        review.update(decision='individual_school_header_supported',
                      note='The read printed name/marker or individual author column assigns the listed PI to MBZUAI. This is not a complete coauthor map or an edition/date acceptance.',
                      derived_text_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), header_quote=header[:2200])
        school = re.search(r'MBZUAI|[Mm]ohamed|[Aa]rtificial [Ii]ntelligence', flat)
        if school:
            review['school_context_quote'] = flat[max(0, school.start() - 240):school.end() + 260]
        if number in notes:
            review.update(decision='individual_source_or_version_unresolved', note=notes[number])
        if number == 18:
            review['genre_note'] = 'The original labels itself Report from Dagstuhl Seminar 23191. Its research-paper genre requires a separate review.'
        if number == 44:
            review['per_pi'] = {'Hanan Aldarmaki': 'individual_school_header_supported',
                                'Muhammad Abdul-Mageed': 'individual_source_or_version_unresolved'}
            review['note'] = 'Hanan Aldarmaki has xi=MBZUAI. Muhammad Abdul-Mageed has lambda=The University of British Columbia only. The provider combined other authors institutions into his raw authorship. Hold that PI claim pending a legitimate ordinary attribution route.'
        if number == 86:
            # The primary title page explicitly defers affiliations to 4.10.
            # Read that section in the complete original, not just two pages.
            full = subprocess.check_output(['pdftotext', '-layout', record['source_file'], '-'], text=True)
            text = ' '.join(full.split())
            quote = ('21 Division of Computing and Mathematical Sciences, Mohamed bin Zayed University of Artificial Intelligence (MBZUAI), Abu Dhabi, United Arab Emirates.')
            assert quote in text and 'Mohammad Yaqub21' in text
            review['school_context_quote'] = quote
            review['note'] = 'The title page names Mohammad Yaqub with marker 21; the complete original Section 4.10 maps 21 to MBZUAI. The full document, not only the title page, was read for that mapping.'
    source_reviews.append(review)
    for claim in record['claims']:
        decision = review.get('per_pi', {}).get(claim['pi'], review['decision'])
        by_claim[claim['pi'], claim['oa']].append(dict(source_number=number, decision=decision))

inventory = json.loads((out / 'affiliation-inventory.json').read_text())
claim_reviews = []
for item in inventory['candidates']:
    reads = by_claim[item['pi'], item['oa']]
    supported = any(r['decision'] == 'individual_school_header_supported' for r in reads)
    claim_reviews.append(dict(item, source_reads=reads,
                             decision='primary_own_school_supported' if supported else 'hold_pending_individual_primary_mapping',
                             why='At least one read original assigns this PI to the school; edition/date and complete coauthor flags remain separate.' if supported else 'Combined provider affiliations are not accepted as an individual mapping without a usable matching primary version. This is uncertainty, not a no-paper or no-school declaration.'))

result = dict(reviewed_by=worker, independent=False, source_collection_sha256=hashlib.sha256((out / 'affiliation-receipts.json').read_bytes()).hexdigest(),
              source_reviews=source_reviews, claim_reviews=claim_reviews,
              counts=dict(primary_sources=len(source_reviews), claims=len(claim_reviews),
                          claim_decisions=dict(collections.Counter(r['decision'] for r in claim_reviews))))
(out / 'affiliation-class-worker-review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result['counts']), flush=True)
