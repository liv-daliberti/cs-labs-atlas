"""Replay a reviewed plan privately and retain inputs for worktree board sealing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--plan-sha256', required=True)
    args = parser.parse_args()
    tools = Path(os.environ['CS_ATLAS_TOOLS'])
    source = tools.parent
    runpy.run_path(str(tools / 'school_web.py'), run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    import evidence_store as E
    import overlay_root as O
    helpers = source / 'reports/schools/michigan-stage5-close-20261209'
    sealer = runpy.run_path(str(helpers / 'seal_private_plan.py'))
    assert sha(args.plan) == args.plan_sha256
    plan = json.loads(args.plan.read_text())
    sealer['check_approved'](plan)
    out = P.SCRATCH / 'mi-uestc-delivery-20261211/michigan-title-repair' / ('prepare-' + os.environ['SLURM_JOB_ID'])
    out.mkdir(exist_ok=False)
    stores = out / 'stores'
    target = E.store_path('michigan', stores)
    target.parent.mkdir(parents=True)
    baseline = Path(plan['baseline_store']['path'])
    assert sha(baseline) == plan['baseline_store']['sha256']
    with sqlite3.connect(baseline.resolve().as_uri() + '?mode=ro', uri=True) as original, sqlite3.connect(target) as backup:
        original.backup(backup)
        assert backup.execute('pragma integrity_check').fetchall() == [('ok',)]
    view = out / 'export'
    O.build('michigan', view, worktree=source, private=True)
    folders = {O.out_part(view, 'michigan', 'reviewed', layout=O.layout_of()),
               P.data('census-overrides.json', root=view).parent}
    for folder in folders:
        assert view.resolve() in folder.absolute().parents and not folder.is_symlink()
        frozen = folder.with_name(folder.name + '-frozen')
        shutil.copytree(folder, frozen, symlinks=False)
        shutil.rmtree(folder)
        frozen.rename(folder)
    # Baseline export includes its exact shared slice; never import/replace it.
    E.sync('michigan', view, stores)
    if E.shared_of('michigan') == 'store':
        E.sync_shared('michigan', view, stores)
    applied = out / 'application.json'
    apply = runpy.run_path(str(helpers / 'apply_store_plan.py'))['apply']
    apply(args.plan, args.plan_sha256, stores, view, applied)
    index = P.SCRATCH / 'michigan-stage5-close-20261209/source-index-32795555'
    manifest = out / 'cache-manifest.json'
    sealer['manifest'](argparse.Namespace(plan=args.plan, plan_sha256=args.plan_sha256,
        index_dir=index, finite_only_pid=None, out=manifest))
    prepare = runpy.run_path(str(helpers / 'materialize_dblp.py'))['prepare']
    cache = out / 'cache'
    prepare(manifest, sha(manifest), index, cache, source)
    assert sha(baseline) == plan['baseline_store']['sha256']
    # runtime_pins deliberately enumerates the committed worktree. A git-archive
    # snapshot has no Git index; seal the board from that exact worktree after
    # this job, binding these completed application/cache receipts.
    request = dict(plan=str(args.plan), plan_sha256=args.plan_sha256,
        applied_receipt=str(applied), cache_receipt=str(cache / 'receipt.json'),
        out=str(out / 'repair-board.json'), preparation_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
        private_store=str(target), canonical_scientific_writes=False)
    with (out / 'board-request.json').open('x') as stream:
        stream.write(json.dumps(request, indent=2) + '\n')
    print(json.dumps(request), flush=True)


if __name__ == '__main__':
    main()
