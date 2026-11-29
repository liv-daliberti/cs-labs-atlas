"""Apply five primary-source document exclusions under existing paper policy."""
import copy
import gzip
import hashlib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import atlas_paths as P

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
proposal_path = base / 'new-identity-review/nonresearch-class-prep/ready-existing-policy-nonpaper-proposals.json'
proposal = json.loads(proposal_path.read_text())
native_path = P.data('lab_papers.jsonl.gz', 'cambridge')
assert hashlib.sha256(native_path.read_bytes()).hexdigest() == proposal['native_sha256']
native = [json.loads(line) for line in gzip.decompress(native_path.read_bytes()).splitlines()]
normal = lambda s: ' '.join(s.split())
proofs = []
for decision in proposal['decisions']:
    entry = decision['entry']
    affected = {r['pi'] for r in native if r.get('oa') == entry['oa'] or (r.get('doi') or '').lower() == entry['doi'].lower()}
    assert affected == {decision['pi']}, (entry['doi'], affected)
    for evidence in entry['evidence']:
        path = Path(evidence['source_file'])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == evidence['sha256']
        if path.suffix == '.pdf':
            result = subprocess.run(['pdftotext', '-layout', str(path), '-'], capture_output=True, check=True)
            text = result.stdout.decode('utf-8', 'replace')
        elif path.suffix == '.json':
            text = json.dumps(json.loads(path.read_text()), ensure_ascii=False)
        else:
            text = html.unescape(re.sub('<[^>]+>', ' ', path.read_text()))
        assert normal(evidence['quote']) in normal(text), (decision['pi'], evidence['quote'])
        proofs.append(dict(path=str(path), sha256=evidence['sha256']))
reasons = {
    'Ian H. White': 'The original publisher PDF labels this journal anniversary item EDITORIAL and names White as Executive Editor-in-Chief. It reports journal and editorial-board statistics and thanks readers and reviewers. Exclude this exact work as editorial paratext under R-PAP-18/39.',
    'Jon Crowcroft': 'The original Data & Policy PDF labels this item EDITORIAL, and its Policy Significance Statement calls it an editorial. The named editors discuss the journal and peer-review process. Exclude this exact editorial under R-PAP-18/39; the title word alone is not the evidence.',
    'Sara Hennessy': 'The complete BJET anniversary manuscript is written by the journal editors, opens by introducing the fiftieth-anniversary volume, and explicitly calls itself an editorial. Exclude this exact issue editorial under R-PAP-39.',
    'Vassilios S. Vassiliadis': 'The complete author manuscript is explicitly an erratum correcting an earlier article. Its DOI is the same as official DBLP record journals/cce/AdloorIWV18. Exclude this exact document under R-PAP-17/18. Its positively named own-ORCID evidence remains valid for identity and does not admit it as research.',
    'Roberto Cipolla': 'The original publisher-deposited Crossref citation explicitly titles this exact ASCE record Errata for the earlier image-mosaicing article and names its authors. Exclude this exact erratum under R-PAP-17/18; this is affirmative document-genre evidence rather than a DOI-only inference.'}
path = P.reviewed_path('census-overrides-school.json', 'cambridge', code=Path.cwd())
doc = json.loads(path.read_text())
for decision in proposal['decisions']:
    row = doc.setdefault(decision['pi'], {})
    row['before_reviewed_document_class_repair'] = copy.deepcopy(row.get('not_papers') or [])
    entry = copy.deepcopy(decision['entry'])
    entry['why'] = reasons[decision['pi']]
    assert not any(r.get('doi') == entry['doi'] for r in row.get('not_papers') or [])
    row.setdefault('not_papers', []).append(entry)
path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
shutil.copyfile(path, P.data('census-overrides-school.json', 'cambridge'))
receipt = base / 'reviewed-nonpapers-applied.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(cases=[d['pi'] for d in proposal['decisions']], excluded_works=5,
    target_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_proposal_sha256=hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
    primary_proofs=proofs, policy='Existing R-PAP-17/18/39 only; generic commentaries and empirical editor studies remain eligible.'), indent=2) + '\n')
print(receipt)
