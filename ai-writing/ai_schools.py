"""Which schools the AI-writing pipelines cover (owner 2026-11-30: every AI page over all 40 schools).

Unset CS_ATLAS_AI_SCHOOLS keeps each pipeline's own default (the nine of the 11-05 pages), so the canonical stores and the sealed study are
untouched. CS_ATLAS_AI_SCHOOLS=all gives ALL40; a comma list gives exactly those. Order matters: a paper's home school (where its vectors are
stored) is the first school in this order that has it, so the original nine stay first and their existing containers stay valid.
"""
import os

FIRST9 = ['princeton', 'cmu', 'epfl', 'mit', 'berkeley', 'stanford', 'michigan', 'uchicago', 'gatech']
NAMES = {
    'princeton': 'Princeton', 'cmu': 'Carnegie Mellon', 'epfl': 'EPFL', 'mit': 'MIT', 'berkeley': 'UC Berkeley', 'stanford': 'Stanford',
    'michigan': 'Michigan', 'uchicago': 'UChicago', 'gatech': 'Georgia Tech',
    'cambridge': 'Cambridge', 'cornell': 'Cornell', 'cuhk': 'CUHK', 'ethz': 'ETH Zurich', 'harvard': 'Harvard', 'hit': 'Harbin Inst. of Technology',
    'hkust': 'HKUST', 'jhu': 'Johns Hopkins', 'kaist': 'KAIST', 'northeastern': 'Northeastern', 'ntu': 'NTU Singapore', 'nus': 'NUS', 'nyu': 'NYU',
    'oxford': 'Oxford', 'pku': 'Peking University', 'purdue': 'Purdue', 'seu': 'Southeast University', 'sjtu': 'Shanghai Jiao Tong', 'toronto': 'Toronto',
    'tsinghua': 'Tsinghua', 'ucsd': 'UC San Diego', 'uestc': 'UESTC', 'uiuc': 'UIUC', 'umd': 'Maryland', 'ustc': 'USTC', 'utaustin': 'UT Austin',
    'uwashington': 'U. Washington', 'vt': 'Virginia Tech', 'washu': 'WashU', 'whu': 'Wuhan University', 'zju': 'Zhejiang University',
}
ALL40 = FIRST9 + sorted((s for s in NAMES if s not in FIRST9), key=lambda s: NAMES[s].lower())


def schools(default):
    v = os.environ.get('CS_ATLAS_AI_SCHOOLS', '').strip()
    if not v:
        return list(default)
    if v == 'all':
        return list(ALL40)
    out = [s.strip() for s in v.split(',') if s.strip()]
    bad = [s for s in out if s not in NAMES]
    if bad:
        raise SystemExit(f'CS_ATLAS_AI_SCHOOLS: unknown {bad}')
    return out


def site_meta(ids):
    """meta.schools for a site JSON: [{id, name}] in page order."""
    return [dict(id=s, name=NAMES[s]) for s in ids]
