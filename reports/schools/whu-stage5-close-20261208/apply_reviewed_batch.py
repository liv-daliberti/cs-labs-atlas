"""Apply the finite source batch to this private branch, preserving every unrelated field."""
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

source = Path(__file__).resolve().parents[3]
assert source.name == 'whu-stage5-source-20261207', 'Private worktree only'
out = P.SCRATCH / 'whu-stage5-close-20261208'
files = ('census-overrides-school.json', 'pi-publication-lists.json', 'lab-coverage-reasons.json')
paths = {f: P.data(f, 'whu', root=source, layout='split') for f in files}
before = {f: json.loads(p.read_text()) if p.exists() else {} for f, p in paths.items()}
after = copy.deepcopy(before)
decisions = []


def identity(name, review, works):
    o = after['census-overrides-school.json'].setdefault(name, {})
    assert not o.get('no_identity') and not o.get('source_owned_publication_review'), name
    assert not after['pi-publication-lists.json'].get(name), name
    o['source_owned_publication_review'] = copy.deepcopy(review)
    after['pi-publication-lists.json'][name] = copy.deepcopy(works)
    decisions.append(dict(person=name, kind='finite_owned_work_identity', preimage=before['census-overrides-school.json'].get(name),
                          identity_postimage=o, exact_credited_works=works))


owned = json.loads((out / 'owned-seven-proposals.json').read_text())
review = json.loads((out / 'independent-eleven-review/owned-seven-source-review.json').read_text())
assert review['identity_passes'] == 7 and review['identity_failures'] == 0
assert review['proposal_sha256'] == hashlib.sha256((out / 'owned-seven-proposals.json').read_bytes()).hexdigest()
for c in owned['cases']:
    identity(c['person'], c['proposed_identity'], c['proposed_credited_works'])

coverage = json.loads((out / 'coverage-twelve-proposals.json').read_text())
wang_review = json.loads((out / 'independent-eleven-review/wang-hanfei-source-review.json').read_text())
assert wang_review['decision'] == 'approved_exact_per_work_identity_only'
identity('王汉飞', coverage['wang_hanfei_proposed_identity'], coverage['wang_hanfei_proposed_credited_works'])

two = json.loads((out / 'gap-source-agent/first-two-owned-proposals.json').read_text())
for c in two['cases']:
    identity(c['person'], c['proposed_override_patch']['source_owned_publication_review'], c['proposed_pi_publication_list'])
    # Parent independently rehashed/read the original named publication sections
    # and exact title/year credits, not merely this proposal's quotes.
    after['lab-coverage-reasons.json'].setdefault(c['person'], {})['papers'] = c['proposed_papers_reason']

nine = json.loads((out / 'gap-source-agent/nine-bounded-identity-proposals.json').read_text())
for c in nine['cases']:
    name, patch = c['person'], c['proposed_override_patch']
    o = after['census-overrides-school.json'].setdefault(name, {})
    assert not any(o.get(k) for k in ('dblp', 'orcid', 'openalex', 'source_owned_publication_review', 'no_identity'))
    assert not after['pi-publication-lists.json'].get(name)
    assert set(patch) <= {'no_identity', 'why_no_identity', 'no_identity_sources', 'no_identity_reviewed_by', 'no_identity_reviewed_on'}
    o.update(copy.deepcopy(patch))
    decisions.append(dict(person=name, kind='bounded_unresolved_identity', exact_patch=patch,
                          independent_parent_source_read=True, no_global_publication_absence_conclusion=True))

changes = {}
for f in files:
    changed = sorted(n for n in set(before[f]) | set(after[f]) if before[f].get(n) != after[f].get(n))
    changes[f] = changed
    for n in changed:
        # Every old field remains byte-for-byte equivalent; additions alone.
        for k, v in (before[f].get(n) or {}).items():
            assert after[f][n].get(k) == v, (f, n, k)
    paths[f].write_text(json.dumps(after[f], ensure_ascii=False, indent=1) + '\n')
receipt = dict(school='whu', worker='codex-stage5-20261208', private_worktree=str(source),
               changed_people=changes, decisions=decisions, all_existing_fields_preserved=True,
               no_alias_or_global_id_or_period_change=True, no_publisher_or_native_work_admission=True,
               coverage_twelve_not_yet_applied=True, final_independent_current_identity_audit='pending', canonical_changed=False)
(out / 'batch-application.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('PRIVATE_BATCH_APPLIED', changes, flush=True)
