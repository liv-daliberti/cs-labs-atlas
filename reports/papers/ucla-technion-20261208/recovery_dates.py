"""Capture missing recovery creation dates without changing native source inputs."""
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

# Bootstrap through the existing isolated entry point, which exposes only its
# trusted snapshot tool directory. Keep -I and introduce no sys.path edits.
module_path = Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_fulltext_affiliation.py'
spec = importlib.util.spec_from_file_location('_recovery_date_bootstrap', module_path)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
import atlas_paths as P  # noqa: E402
import oa_api  # noqa: E402

school = sys.argv[1]
assert school in ('ucla', 'technion')
root = P.SCRATCH / 'ucla-technion-papers-20261208'
coverage = json.loads((root / f'{school}-recovery-creation-coverage.json').read_text())
out = root / f'{school}-recovery-date-source.json'
previous = json.loads(out.read_text()) if out.exists() else {'records': {}}
records = previous['records']
need = [wid for wid in coverage['unknown'] if wid not in records]
assert all(re.fullmatch(r'https://openalex.org/W\d+', wid) for wid in need)
client = oa_api.Client(cap=20, kind='bibliography-recovery-dates', floor=6000)
stopped = None
try:
    for start in range(0, len(need), 50):
        batch = need[start:start + 50]
        response, _headers = client.get('works', {'filter': 'openalex_id:' + '|'.join(batch), 'per-page': 200})
        if not response or not isinstance(response.get('results'), list):
            raise oa_api.OAError('Recovery date lookup returned no result list')
        for work in response['results']:
            raw = json.dumps(work, sort_keys=True, ensure_ascii=False).encode()
            records.setdefault(work['id'], dict(url=work['id'].replace('https://openalex.org/', 'https://api.openalex.org/'),
                                               sha256=hashlib.sha256(raw).hexdigest(), record=work))
        missing = [wid for wid in coverage['unknown'] if wid not in records]
        receipt = dict(school=school, fetched_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       status='Source date facts only; grants no identity or paper admission', records=records, missing=missing)
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + '\n')
    # A work returned by a DOI singleton can be absent from default list queries.
    # Ask its exact endpoint; never infer a creation date from its identifier.
    for wid in need:
        if wid in records:
            continue
        work, _headers = client.get('works/' + wid.rsplit('/', 1)[-1], tries=2)
        if work and work.get('id') == wid:
            raw = json.dumps(work, sort_keys=True, ensure_ascii=False).encode()
            records.setdefault(wid, dict(url=wid.replace('https://openalex.org/', 'https://api.openalex.org/'),
                                         sha256=hashlib.sha256(raw).hexdigest(), record=work))
        receipt = dict(school=school, fetched_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       status='Source date facts only; grants no identity or paper admission', records=records,
                       missing=[value for value in coverage['unknown'] if value not in records])
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + '\n')
except (oa_api.Spent, oa_api.OAError) as error:
    stopped = oa_api.redact(str(error))
missing = [wid for wid in coverage['unknown'] if wid not in records]
summary = dict(school=school, requests=client.requests, credits=client.used, remaining=client.remaining,
               unknown_at_start=len(coverage['unknown']), fetched=len(records), missing=missing, stopped=stopped,
               after_cutoff=[wid for wid, entry in records.items() if str(entry['record'].get('created_date') or '')[:10] > '2026-10-14'],
               unproven_creation_dates=[wid for wid, entry in records.items() if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(entry['record'].get('created_date') or '')[:10])])
(root / f'{school}-recovery-date-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary), flush=True)
