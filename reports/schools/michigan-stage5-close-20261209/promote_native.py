"""Freeze/apply a fully reviewed Michigan delivery through evidence-store APIs.

This helper cannot approve a candidate. A separate source-independent final
review, exact old-fact reconciliation and current seeded audits are required.
Partial applications retain journals and backups and are never retried here.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys

if not __debug__:
    raise RuntimeError('Delivery guards require assertions enabled')

SOURCE = Path(__file__).resolve().parents[3]
runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'),
               run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import evidence_store as E
import school_closeout as C
import stage_audit as SA
import stage_gate as G
import work_queue as Q

HERE = Path(__file__).resolve().parent
KEY = 'michigan'
CLASSES = ('excluded', 'homes', 'identity', 'websites')
RECEIPTS = {'mechanical', 'retained_appointments', 'retained_identity_routes', 'finite_windows',
            'source_plan_composition', 'source_readiness', 'conservation', 'audit_seed_plan'}
OUTPUTS = {'pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
           'report.json', 'census-faculty.json', 'deep-gap-evidence.json', 'report.md',
           'home-departments-school.json', 'collection.json.gz', 'listings.json',
           'census-report.md', 'dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz'}


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def ref(path):
    return dict(path=str(Path(path).resolve()), sha256=sha(path))


def checked(item):
    path = Path(item['path'])
    assert path.is_absolute() and path.is_file() and sha(path) == item['sha256'], item
    return path


def write(path, value):
    with Path(path).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def audit_document(cls, doc, population):
    assert doc['school'] == KEY and doc['population'] == population, ('Stale audit population', cls)
    assert doc['n'] == 50 and doc['seed'], ('Not the stock 50-row audit', cls)
    assert doc['reviewer'] and doc['reviewer'] not in set(doc.get('workers') or []) | {doc['worker']}, cls
    verdicts = doc['verdicts']
    names = [v.get('row', v.get('name')) for v in verdicts]
    assert len(names) == len(set(names)) == len(doc['sample']) and set(names) == set(doc['sample']), cls
    assert all(v['verdict'] == 'pass' for v in verdicts), cls


def json_child(code, document, env):
    """Stream complete audit documents without the operating system argv limit."""
    return subprocess.check_output([sys.executable, '-I', '-c', code],
        input=json.dumps(document, ensure_ascii=False), env=env, text=True)


def checkpoint_source(candidate, board):
    """Reverify the native checkpoint against its retained exact producer."""
    source = candidate.parent / ('job-code-' + candidate.name.removeprefix('native-'))
    assert source.is_dir() and not source.is_symlink(), 'Missing retained native producer'
    sealer = runpy.run_path(str(HERE / 'seal_private_plan.py'))
    sealer['verify_runtime'](board['runtime_sha256'], source)
    return source


def excluded_slots(rows, original, replacement):
    """Freeze actual list slots; legacy audit rows may share the same seq."""
    assert len(rows) == len(replacement['verdicts']) == 50
    assert len({row[0] for row in rows}) == 50
    assert all(row[1] == 0 and isinstance(row[2], int) and row[2] >= 0
               and row[3] is None and row[4] is None for row in rows)
    assert [row[5] for row in rows] == original['verdicts'], 'Audit slots differ from actual rendered verdict order'


def private_populations(overlay, review):
    """Recompute stock populations and seeded samples without opening audit tables."""
    env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
               CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'),
               CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
               CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
               CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
               CS_ATLAS_TOOLS=str(SOURCE / 'tools'), CS_ATLAS_SCHOOL_CONFIGS=str(SOURCE / 'schools'))
    code = """
import os,runpy,json,sys
from pathlib import Path
runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py'),run_name='trusted_school_web_bootstrap')
import stage_audit as SA,excluded_audit as EA,stage_gate as G
docs=json.load(sys.stdin);result={}
original_read=EA._read
audit_path=EA.audit_path('michigan')
def prospective_read(path,*args,**kwargs):
 if Path(path)==audit_path:return docs.get('excluded')
 return original_read(path,*args,**kwargs)
EA._read=prospective_read
SA.load=lambda key,cls:docs.get(cls)
for cls in ('excluded','homes','identity','websites'):
 pop={k:v[0] for k,v in SA.population('michigan',cls).items()}
 doc=docs.get(cls)
 sample=(EA.pick(pop,doc['n'],doc['seed'],'michigan') if cls=='excluded' else
         SA.drawn_sample('michigan',cls,pop,doc['n'],doc['seed'])) if doc else []
 findings,counts=SA.findings('michigan',cls)
 result[cls]=dict(population=pop,expected_sample=sample,findings=findings,counts=counts)
result['gates']={str(i):G.evaluate('michigan',str(i)) for i in range(6)}
print(json.dumps(result,ensure_ascii=False))
"""
    docs = {cls: read(checked(item)) for cls, item in review['audit_docs'].items()}
    seeds = read(checked(review['receipts']['audit_seed_plan']))
    assert seeds['candidate'] == review['candidate'] and seeds['native_producer_commit'] == review['native_producer_commit']
    result = json_child(code, docs, env)
    result = json.loads(result)
    assert all(g['gate'] == 'pass' and g.get('open', 0) == 0 and not g.get('items')
               and not g.get('waived_items') for g in result['gates'].values()), ('Prospective gates fail', result['gates'])
    for cls in CLASSES:
        pop = result[cls]['population']
        assert review['audit_population_counts'][cls] == len(pop), cls
        digest = hashlib.sha256(json.dumps(pop, sort_keys=True).encode()).hexdigest()
        assert review['audit_population_sha256'][cls] == digest, cls
        assert review['audit_findings'][cls] == [], cls
        assert result[cls]['findings'] == [], ('Prospective stock audit findings', cls, result[cls]['findings'])
        if pop:
            audit_document(cls, docs[cls], pop)
            assert docs[cls]['sample'] == result[cls]['expected_sample'], ('Wrong seeded sample', cls)
            if cls in seeds['seeds']:
                assert docs[cls]['seed'] == seeds['seeds'][cls], ('Not the precommitted fresh seed', cls)
        else:
            assert cls not in docs or docs[cls]['population'] == {}, cls
    return docs


def unique_rows(rows):
    unique = {}
    for row in rows:
        name = str(Path(row['destination']).resolve())
        if name in unique:
            assert all(row[k] == unique[name][k] for k in ('source', 'before', 'after')), name
        else:
            unique[name] = row
    return list(unique.values())


def stage_rows(rows, out, suffix):
    """Check the entire batch before making even the first temporary output."""
    for row in rows:
        src, dst = Path(row['source']), Path(row['destination'])
        assert C.fingerprint(src) == row['after'], ('Source changed', src)
        assert C.fingerprint(dst) == row['before'], ('Destination changed', dst)
        assert not dst.is_symlink() and not dst.with_name(dst.name + suffix).exists(), dst
        assert not (out / 'before' / row['name']).exists(), row['name']
    for row in rows:
        src, dst = Path(row['source']), Path(row['destination'])
        if row['before'] is not None:
            backup = out / 'before' / row['name']
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dst, backup)
            assert C.fingerprint(backup) == row['before']
        temporary = dst.with_name(dst.name + suffix)
        with temporary.open('xb') as stream, src.open('rb') as original:
            shutil.copyfileobj(original, stream)
            stream.flush()
            os.fsync(stream.fileno())
        assert C.fingerprint(temporary) == row['after']


def materialize_for_install(row, suffix):
    """Copy verified bytes after SCI sync; preserve scientific content provenance."""
    source, destination = Path(row['source']), Path(row['destination'])
    temporary = destination.with_name(destination.name + suffix)
    assert C.fingerprint(source) == row['after'], ('Source changed before install', source)
    assert C.fingerprint(temporary) == row['after'], ('Staged bytes changed', temporary)
    with temporary.open('wb') as stream, source.open('rb') as original:
        shutil.copyfileobj(original, stream)
        stream.flush()
        os.fsync(stream.fileno())
    assert C.fingerprint(temporary) == row['after']
    return temporary.stat().st_mtime_ns


def claimed_export(view):
    """A handoff follows the live writer claim, preserving its exact branch."""
    session = os.environ.get('ATLAS_SESSION')
    assert session, 'A delivery session is required'
    task = Q.find(Q.load(), 'MICHIGAN-STAGE5-CLOSE-1209')
    assert Q.live(task) and task['session'] == session, 'Another session owns the Michigan writer claim'
    branch = subprocess.check_output(['git', '-C', str(view), 'branch', '--show-current'], text=True).strip()
    assert branch and branch == task['branch'], 'Export worktree differs from the claimed Michigan branch'
    return dict(session=session, branch=branch, task=task['id'])


def delivery_runtime(expected, producer, review, source, view):
    """Runtime changes need exact independent acceptance; science stays pinned."""
    current = {name: sha(source / name) if (source / name).is_file() else None for name in expected}
    differences = {name: dict(before=value, after=current[name]) for name, value in expected.items()
                   if current[name] != value}
    if differences:
        assert 'delivery_runtime' in review.get('receipts', {}), 'Runtime changes lack exact independent approval'
        approval = read(checked(review['receipts']['delivery_runtime']))
        assert approval['verdict'] == 'pass' and approval['reviewer'] == review['reviewer']
        assert approval['native_producer_commit'] == producer
        assert approval['approved_runtime_differences'] == differences, 'Runtime review covers another exact delta'
    sealer = runpy.run_path(str(HERE / 'seal_private_plan.py'))
    sealer['verify_runtime'](current, source)
    sealer['verify_runtime'](current, view)
    return differences


def preflight(candidate, review_path, review_sha, view):
    assert P.overlay_main() is None, 'Use canonical data routes'
    assert not os.environ.get('CS_ATLAS_EVIDENCE_DIR'), 'Do not redirect the canonical evidence store'
    assert all(Path(module.__file__).resolve().parent == SOURCE / 'tools' for module in (E, C, G, SA))
    assert sha(review_path) == review_sha
    review = read(review_path)
    assert review['school'] == KEY and review['verdict'] == 'pass', 'Final independent review is not accepted'
    assert review['canonical_promotion_approved'] is True and review['all_valid_prior_facts_preserved'] is True, 'Canonical promotion is not approved'
    task = (P.SCRATCH / 'michigan-stage5-close-20261209').resolve()
    assert task in candidate.parents and re.fullmatch(r'native-\d+', candidate.name)
    assert review['candidate'] == str(candidate)
    native_refs = dict(input_seal='input-seal.json', output_receipt='output-receipt.json',
                       output_manifest='native-output-manifest.json', repair_board='repair-board.json',
                       preservation='preservation.json', admitted_positive_facts='admitted-positive-facts.json',
                       consumed_raw_inputs='consumed-raw-inputs.json')
    for key, name in native_refs.items():
        assert review['native_refs'][key] == ref(candidate / name), key
    assert RECEIPTS <= set(review['receipts']), 'Missing required independent checks'
    for item in review['receipts'].values():
        checked(item)
    comparison = read(checked(review['native_refs']['comparison']))
    seal, native = read(candidate / 'input-seal.json'), read(candidate / 'output-receipt.json')
    board, preservation = read(candidate / 'repair-board.json'), read(candidate / 'preservation.json')
    manifest = read(candidate / 'native-output-manifest.json')
    assert seal['code_commit'] == native['code_commit'] == review['native_producer_commit']
    assert comparison['native_producer_commit'] == seal['code_commit']
    assert comparison['candidate'] == str(candidate)
    assert comparison['native_job'] == dict(job=candidate.name.removeprefix('native-'),
                                           state='COMPLETED', exit_code='0:0')
    for key, name in (('input_seal_sha256', 'input_seal'), ('output_receipt_sha256', 'output_receipt'),
                      ('native_output_manifest_sha256', 'output_manifest'), ('repair_board_sha256', 'repair_board')):
        assert comparison[key] == review['native_refs'][name]['sha256'], key
    assert native['canonical_unchanged'] and native['changed_inputs'] == []
    assert manifest == native['complete_native_outputs'] and set(manifest) == OUTPUTS
    plan_path = checked(board['source_plan'])
    assert review['accepted_source_plan'] == ref(plan_path)
    plan = read(plan_path)
    assert review['reviewer'] not in plan['source_workers'] + [plan['decided_by']]
    assert review['scientific_operations_sha256'] == plan['scientific_operations_sha256']
    composition = read(checked(review['receipts']['source_plan_composition']))
    readiness = read(checked(review['receipts']['source_readiness']))
    assert composition['verdict'] == readiness['verdict'] == 'pass'
    assert composition['plan'] == review['accepted_source_plan']
    assert composition['scientific_operations_sha256'] == plan['scientific_operations_sha256']
    assert readiness['accepted_proposal'] == plan['supplemental_role_repairs']['proposal']
    sealer = runpy.run_path(str(HERE / 'seal_private_plan.py'))
    sealer['check_approved'](plan)
    if 'website_metadata_checkpoint' in seal:
        checkpoint_ref = seal['website_metadata_checkpoint']
        assert checkpoint_ref == ref(candidate / 'website-metadata-checkpoint.json')
        assert review['native_refs']['website_metadata_checkpoint'] == checkpoint_ref
        checkpoint = read(checked(checkpoint_ref))
        producer_source = checkpoint_source(candidate, board)
        helper = runpy.run_path(str(producer_source / 'reports/schools/michigan-stage5-close-20261209/website_checkpoint.py'))
        verified = helper['verify'](checkpoint['approval'], board, read(candidate / 'consumed-raw-inputs.json'), producer_source)
        assert checkpoint == verified, 'Metadata checkpoint verification changed'
        assert {n: item['fingerprint'] for n, item in manifest.items()} == checkpoint['scientific_output_fingerprints']
    runtime_differences = delivery_runtime(board['runtime_sha256'], seal['code_commit'], review, SOURCE, view)
    driver = runpy.run_path(str(HERE / 'apply_store_plan.py'))
    assert driver['scientific_preimage'](None) == plan['scientific_preimage_sha256']
    assert sha(checked(board['private_store'])) == board['private_store']['sha256']
    runpy.run_path(str(HERE / 'cache_preservation.py'))['verify_receipt'](checked(board['private_cache_receipt']))
    assert not E.check_view(KEY, root=view) and not E.check_view(KEY, root=P.CODE)
    store = E.store_path(KEY).resolve()
    for filename, expected in seal['canonical_inputs'].items():
        path = Path(filename)
        if path.resolve() == store:
            continue  # SCI logical preimage above excludes unrelated audit_run appends.
        if path.name == 'michigan.toml' and 'job-code-' in str(path):
            path = SOURCE / 'schools/michigan.toml'
        assert C.fingerprint(path, expected is None or 'sha256' in expected) == expected, path
    overlay = Path(seal['overlay']).resolve()
    assert candidate in overlay.parents
    facts = runpy.run_path(str(SOURCE / 'reports/schools/seu-stage5-close-20261208/positive_facts.py'))['facts']
    baseline, actual = facts(candidate / 'admitted'), facts(Path(manifest['pis.json']['path']).parent)
    assert read(candidate / 'admitted-positive-facts.json') == {k: sorted(v) for k, v in baseline.items()}
    missing = {k: sorted(v - actual[k]) for k, v in baseline.items() if v - actual[k]}
    assert missing == preservation['missing'] == review['accepted_missing_facts'], 'Unreviewed prior-fact change'
    assert preservation['before'] == {k: len(v) for k, v in baseline.items()}
    assert preservation['after'] == {k: len(v) for k, v in actual.items()}
    mechanical = read(checked(review['receipts']['mechanical']))
    assert mechanical['verdict'] == 'pass' and mechanical['native_producer_commit'] == seal['code_commit']
    assert mechanical['candidate'] == str(candidate) and mechanical['raw_sweep']['source_unchanged'] is True
    assert set(mechanical['identity_source_people']) == set(board['allowed_changed_people'])
    for case in mechanical['per_person'].values():
        assert case['verdict'] == 'pass' and case['failures'] == []
        assert case['checked_claim_count'] == case['new_claim_count']
        assert all(case[k] is True for k in ('all_new_claims_checked', 'all_dates_checked', 'all_raw_author_positions_checked'))
    for key in ('retained_appointments', 'retained_identity_routes', 'finite_windows', 'conservation'):
        receipt = read(checked(review['receipts'][key]))
        assert receipt['verdict'] == 'pass' and receipt['candidate'] == str(candidate), key
        assert receipt['native_producer_commit'] == seal['code_commit'], key
    for key in ('input_seal_sha256', 'output_receipt_sha256', 'native_output_manifest_sha256'):
        expected = {'input_seal_sha256': 'input_seal', 'output_receipt_sha256': 'output_receipt',
                    'native_output_manifest_sha256': 'output_manifest'}[key]
        assert mechanical[key] == review['native_refs'][expected]['sha256'], key
    rows = []
    for name, item in manifest.items():
        dst = P.school_part(KEY, 'derived') / name if name == 'report.md' else P.data(name, KEY)
        before, src = seal['canonical_output_preimages'][name], Path(item['path'])
        assert before['path'] == str(dst) and not src.is_symlink() and overlay in src.resolve().parents
        expected = (sealer['private_data'](name, KEY, overlay) if name != 'report.md'
                    else sealer['private_data']('pis.json', KEY, overlay).parent / name)
        assert src.resolve() == expected.resolve(), name
        assert C.fingerprint(src) == item['fingerprint'] and C.fingerprint(dst) == before['fingerprint'], name
        if item['fingerprint'] is None:
            assert before['fingerprint'] is None, ('Unexpected deletion', name)
        else:
            rows.append(dict(name=name, source=str(src.resolve()), destination=str(dst),
                             before=before['fingerprint'], after=item['fingerprint']))
    docs = private_populations(overlay, review)
    excluded_rows = [list(row) for row in E.find(KEY, 'excluded-unresolved-audit.json')] if 'excluded' in docs else []
    if 'excluded' in docs:
        excluded_slots(excluded_rows, json.loads(E.rendered(KEY)['excluded-unresolved-audit.json']), docs['excluded'])
    view_helper = view / 'reports/schools/michigan-stage5-close-20261209/promote_native.py'
    assert sha(view_helper) == sha(__file__), 'Worktree delivery helper differs from its submitted snapshot'
    return dict(candidate=str(candidate), source_plan=ref(plan_path), final_review=ref(review_path),
                helper=ref(view_helper), view=str(view), runtime_differences=runtime_differences, rows=unique_rows(rows),
                excluded_rows=excluded_rows), plan, docs


def transfer_excluded(doc, prior_rows, review_ref, emit):
    writer = os.environ['ATLAS_SESSION']
    layer = 'excluded-unresolved-audit.json'
    excluded_slots(prior_rows, json.loads(E.rendered(KEY)[layer]), doc)
    for key, value in doc.items():
        if key == 'verdicts':
            continue
        emit('audit_metadata_intent', key=key)
        E.set_meta(KEY, layer, key, value, source=review_ref,
                   decided_by=writer, reviewed_by=doc['reviewer'])
    for old, verdict in zip(prior_rows, doc['verdicts'], strict=True):
        emit('audit_verdict_intent', evidence_id=old[0])
        E.record(KEY, layer, verdict, source=review_ref,
                 decided_by=writer, reviewed_by=doc['reviewer'],
                 supersede=old[0], container=old[1], entry_key=old[3], sub_key=old[4])
    assert json.loads(E.rendered(KEY)[layer]) == doc


def transfer_audits(docs, prior_rows, view, review_ref, emit):
    if 'excluded' in docs:
        transfer_excluded(docs['excluded'], prior_rows, review_ref, emit)
    for cls in CLASSES:
        if cls != 'excluded' and cls in docs:
            emit('audit_run_intent', cls=cls)
            SA.save(KEY, cls, docs[cls])
    for root in (view, P.CODE):
        E.sync(KEY, root)
        E.sync_shared(KEY, root)
        assert not E.check_view(KEY, root=root)


def canonical_readback():
    gates = {str(i): G.evaluate(KEY, str(i)) for i in range(6)}
    assert all(g['gate'] == 'pass' and not g.get('items') and not g.get('waived_items')
               for g in gates.values()), gates
    audits = {cls: SA.findings(KEY, cls) for cls in CLASSES}
    assert all(items == [] for items, counts in audits.values()), audits
    return dict(gates=gates, audit_findings={cls: items for cls, (items, counts) in audits.items()},
                audit_counts={cls: counts for cls, (items, counts) in audits.items()})


def promote(candidate, review_path, review_sha, view, out, apply=False):
    candidate, view, out = candidate.resolve(), view.resolve(), out.resolve()
    task = (P.SCRATCH / 'michigan-stage5-close-20261209').resolve()
    assert task in out.parents and view != P.CODE.resolve()
    claimed_export(view)
    checks, base_plan, docs = preflight(candidate, review_path, review_sha, view)
    if not apply:
        out.mkdir()
        promotion_plan = dict(base_plan, final_native_review=ref(review_path))
        write(out / 'promotion-source-plan.json', promotion_plan)
        write(out / 'plan.json', checks)
        return checks
    assert read(out / 'plan.json') == checks, 'Frozen delivery changed'
    promotion_plan = read(out / 'promotion-source-plan.json')
    assert promotion_plan == dict(base_plan, final_native_review=ref(review_path))
    assert not (out / 'applied.json').exists() and not (out / 'journal.jsonl').exists(), 'Inspect prior partial delivery'
    suffix = '.michigan-stage5-' + candidate.name
    with (out / 'journal.jsonl').open('x') as journal:
        def emit(event, **fields):
            journal.write(json.dumps(dict(event=event, **fields), ensure_ascii=False) + '\n')
            journal.flush()
            os.fsync(journal.fileno())
        try:
            stage_rows(checks['rows'], out, suffix)
            emit('native_files_staged')
            driver = runpy.run_path(str(HERE / 'apply_store_plan.py'))
            source_plan = out / 'promotion-source-plan.json'
            applied = driver['apply'](source_plan, sha(source_plan), None, view,
                                      out / 'canonical-store-application.json', canonical=True)
            private = read(checked(read(candidate / 'repair-board.json')['receipts'][-2]))
            assert private['canonical_scientific_writes'] is False
            assert private['plan'] == checks['source_plan']
            assert applied['reviewed_sha256'] == private['reviewed_sha256'], 'Canonical SCI export differs from private replay'
            emit('scientific_replay_complete', operations=len(applied['operations']))
            transfer_audits(docs, checks['excluded_rows'], view, str(review_path), emit)
            for row in checks['rows']:
                dst = Path(row['destination'])
                assert C.fingerprint(dst) == row['before'], dst
                temporary = dst.with_name(dst.name + suffix)
                assert C.fingerprint(temporary) == row['after'], temporary
                materialized_ns = materialize_for_install(row, suffix)
                emit('native_materialized_for_install', name=row['name'], modified_ns=materialized_ns,
                     scientific_content_unchanged=True)
                emit('native_install_intent', name=row['name'])
                temporary.replace(dst)
                assert C.fingerprint(dst) == row['after']
                emit('native_installed', name=row['name'])
            readback = canonical_readback()
            write(out / 'applied.json', dict(checks=checks, canonical_readback=readback,
                                           native_installed=True, scientific_operations=len(applied['operations'])))
            emit('complete')
        except BaseException as error:
            emit('failed', error_type=type(error).__name__)
            raise
    return read(out / 'applied.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('candidate', 'final-review', 'view', 'out'):
        parser.add_argument('--' + field, type=Path, required=True)
    parser.add_argument('--final-review-sha256', required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--plan', action='store_true')
    mode.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    promote(args.candidate, args.final_review, args.final_review_sha256,
            args.view, args.out, args.apply)
