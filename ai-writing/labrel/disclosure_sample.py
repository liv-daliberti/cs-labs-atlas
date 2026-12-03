"""X1 step 0: fetch ~5 PDFs per ACL-family venue-year (2023-2025), keep the full pdftotext text in a scratch dir, delete the PDF.
Polite: 1 request/s, one worker, identifying UA. usage: disclosure_sample.py OUTDIR"""
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import requests

FIELD = '/n/fs/resemble/homogenizing-science/studies/homogenization/work/entropy32-20261123-field/papers.parquet'
UA = 'HomogenizingScienceResearch/0.2 (academic full-text study; polite, 1 req/s)'
GROUPS = r'(acl-long|acl-short|emnlp-main|naacl-long|naacl-short|eacl-main|eacl-long|eacl-short|ijcnlp-main|ijcnlp-long|findings-[a-z]+|tacl-1|cl-\d)'

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
d = pd.read_parquet(FIELD)
a = d[(d.v == 'acl') & (d.year >= 2023) & (d.year <= 2025)].copy()
a['id'] = a.pdf.str.extract(r'org/([^/]+)\.pdf')[0]
a['grp'] = a.id.str.extract(r'^(\d{4}\.[a-z0-9\-]+?)[\.-]\d+$')[0]
a = a[a.grp.str.contains(r'^\d{4}\.' + GROUPS + '$', na=False)]
s = pd.concat([g.sample(min(5, len(g)), random_state=1) for _, g in a.groupby('grp')])
sess = requests.Session()
sess.headers['User-Agent'] = UA
for r in s.itertuples():
    time.sleep(1.0)
    p = Path(__import__('tempfile').gettempdir()) / f'{r.id}.pdf'
    try:
        x = sess.get(r.pdf, timeout=60)
    except Exception as e:  # noqa: BLE001
        print(r.id, 'ERR', type(e).__name__, flush=True); continue
    if x.status_code != 200:
        print(r.id, 'http', x.status_code, flush=True); continue
    p.write_bytes(x.content)
    t = subprocess.run(['pdftotext', '-layout', '-q', str(p), '-'], capture_output=True, timeout=120).stdout.decode('utf-8', 'ignore')
    (out / f'{r.id}.txt').write_text(t)
    p.unlink()
print('done', len(s))
