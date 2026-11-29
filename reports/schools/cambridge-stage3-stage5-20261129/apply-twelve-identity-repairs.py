"""Apply the complete source-verified existing-PI identity repair batch."""
import copy
import hashlib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
prep = base / 'new-identity-review/regression-prep'
proposal_path = prep / 'ready-twelve-bindings.json'
proposal = json.loads(proposal_path.read_text())
records = json.loads((prep / 'original-dblp-records/receipt.json').read_text())['records']
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
normal = lambda s: ' '.join(s.split())
proofs = []
for name, binding in proposal['bindings'].items():
    assert len(binding['dblp']) == 1
    assert binding['orcid'] == binding['dblp_orcid_review']['allowed']
    for evidence in binding['identity_evidence']:
        if evidence.get('original_record_key'):
            record = records[evidence['original_record_key']]
            path = Path(record['body_path'])
            assert sha(path) == record['body_sha256'] == evidence['sha256']
            raw_xml = path.read_text()
            text = raw_xml if normal(evidence['quote']) in normal(raw_xml) else html.unescape(re.sub('<[^>]+>', ' ', raw_xml))
        else:
            path = Path(evidence['source_file'])
            assert sha(path) == evidence['sha256']
            if path.suffix == '.pdf':
                result = subprocess.run(['pdftotext', '-f', '1', '-l', '3', '-layout', str(path), '-'], capture_output=True, check=True)
                text = result.stdout.decode('utf-8', 'replace')
            else:
                soup = BeautifulSoup(path.read_bytes(), 'html.parser')
                for tag in soup(['script', 'style', 'noscript']):
                    tag.decompose()
                text = soup.get_text(' ', strip=True)
        assert normal(evidence['quote']) in normal(text), (name, evidence['quote'], str(path))
        proofs.append(dict(name=name, path=str(path), sha256=evidence['sha256']))
path = P.reviewed_path('identity-bindings-school.json', 'cambridge', code=Path.cwd())
doc = json.loads(path.read_text())
for name, binding in proposal['bindings'].items():
    replacement = copy.deepcopy(binding)
    if name in doc:
        replacement['before_existing_identity_regression_repair'] = doc[name]
    doc[name] = replacement
assert len(proposal['bindings']) == 12
path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
shutil.copyfile(path, P.data('identity-bindings-school.json', 'cambridge'))
receipt = base / 'twelve-identity-repairs-applied.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(cases=list(proposal['bindings']), target_sha256=sha(path),
    source_proposal_sha256=sha(proposal_path), verified_proof_instances=len(proofs), proofs=proofs), indent=2, ensure_ascii=False) + '\n')
print(receipt)
