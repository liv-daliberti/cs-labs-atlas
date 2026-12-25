"""The stage 6 view of a school's built PI file: everything in pis.json except what a stage 7 rebuild changes on its own.

Owner 2026-12-25: stage 7 (papers and links) must not reopen stage 6. Gate 6 checks (the student recall record,
tools/student_recall.py, and the native membership acceptance, tools/native_student_acceptance.py) used to bind the raw
sha256 of pis.json. A papers rebuild rewrites that file even when no PI, period or student fact changes. On the
Cambridge and EPFL stage 7 builds of 2026-12-24/25, the only fields that changed were:
  funnel, counts   paper-output measures (works found, lab papers, verified works per PI)
  periods[].asof   the build date stamped on an open period ("still listed as of")
The view drops exactly these. Any other change (a PI added or removed, a renamed PI, a moved period start or end,
identity fields, the lab URL) still changes the view and still invalidates gate 6.
"""
import hashlib
import json
from pathlib import Path

PAPER_FIELDS = ('funnel', 'counts')
PERIOD_VOLATILE = ('asof',)
KEY = 'pis.json#stage6'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def pi_view(pi):
    """One PI record without its paper-output measures and without the as-of stamp of its periods."""
    if not isinstance(pi, dict):
        return pi
    out = {k: v for k, v in pi.items() if k not in PAPER_FIELDS}
    if isinstance(out.get('periods'), list):
        out['periods'] = [{k: v for k, v in q.items() if k not in PERIOD_VOLATILE} if isinstance(q, dict) else q
                          for q in out['periods']]
    return out


def pis_view(pis):
    rows = pis if isinstance(pis, list) else (pis or {}).get('pis', [])
    return [pi_view(p) for p in rows]


def view_sha(path):
    """sha256 of the canonical JSON of the stage 6 view of the PI file at `path`, or None when it does not exist."""
    path = Path(path)
    if not path.exists():
        return None
    return digest(pis_view(json.loads(path.read_bytes())))
