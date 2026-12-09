"""Plan or apply the reviewed NTU native package with exact canonical preimages.

Default is read-only. The coordinator invokes --apply after landing the reviewed
inputs and checking the plan. Backups and receipts preserve every replaced byte.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import atlas_paths as P
import overlay_root as O
import school_closeout as C

ATTEMPT=os.environ.get('NTU_STAGE5_ATTEMPT','native-04')
assert re.fullmatch(r'native-\d{2}',ATTEMPT)
ROOT = P.SCRATCH / 'ntu-stage5-finish-20261208' / ATTEMPT
INSPECTION_TAG = os.environ.get('NTU_STAGE5_INSPECTION_TAG')
if INSPECTION_TAG:
    assert re.fullmatch(r'inspection-\d{2}', INSPECTION_TAG) and int(INSPECTION_TAG[-2:]) >= 2
if int(ATTEMPT[-2:]) >= 6:
    assert INSPECTION_TAG, 'Select the fresh successful inspection explicitly'
RESULTS = ROOT / INSPECTION_TAG if INSPECTION_TAG else ROOT


def read(path):
    path = Path(path)
    if path.name.endswith('.gz'):
        return json.loads(gzip.decompress(path.read_bytes()))
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=1)+'\n')


def strict(gates):
    return set(gates)==set(map(str,range(6))) and all(g['gate']=='pass' and g['open']==0 and not any(g.get(k) for k in ('items','unwaived_items','waived_items','waiver')) for g in gates.values())


def plan():
    validation = read(RESULTS/'validation.json')
    assert all(validation[k] for k in ('conservation_pass','exact_positive_facts_preserved','strict_gates_0_to_5_pass','gong_zero'))
    claims = read(RESULTS/'new-claims-check.json')
    assert claims['pass'] and claims['all_new_target_claims_checked']
    native, seal, raw = (read(ROOT/name) for name in ('output-receipt.json','input-seal.json','raw-preimages.json'))
    raw_seal=read(ROOT/'raw-candidate-seal.json')
    assert native['input_seal_sha256']==sha(ROOT/'input-seal.json')==raw['input_seal_sha256']
    assert raw_seal['input_seal_sha256']==native['input_seal_sha256']
    assert raw_seal['preparation_sha256']==seal['preparation_sha256']==sha(ROOT/'preparation.json')
    assert raw_seal['raw_preimages_sha256']==sha(ROOT/'raw-preimages.json')
    assert validation['native_receipt_sha256']==sha(ROOT/'output-receipt.json')==claims['native_output_receipt_sha256']
    for key,name in (('positive_facts_sha256','positive-facts.json'),('conservation_sha256','conservation.json'),('gates_sha256','gates.json'),('new_claims_check_sha256','new-claims-check.json')):
        assert validation[key]==sha(RESULTS/name)
    assert strict(read(RESULTS/'gates.json'))
    assert not any(x['missing'] for x in read(RESULTS/'positive-facts.json').values())
    conservation=read(RESULTS/'conservation.json')
    assert conservation['all_prior_facts_preserved']
    repository=P.CODE.resolve()
    assert Path(os.environ['CS_ATLAS_TOOLS']).resolve()==repository/'tools', 'Run canonical delivery with canonical tools, after landing'
    assert Path(P.__file__).resolve()==repository/'tools/atlas_paths.py'
    inspection_job=None
    if INSPECTION_TAG:
        assert RESULTS.resolve()==ROOT.resolve()/INSPECTION_TAG
        assert validation['inspection_tag']==INSPECTION_TAG and validation['inspection_directory']==str(RESULTS)
        assert validation['native_producer_commit']==validation['canonical_source_producer']==native['code_commit']
        helper=Path(__file__).with_name('inspect_native.py')
        assert sha(helper)==validation['inspection_helper_sha256']
        source=subprocess.run(['git','-C',str(repository),'show',validation['inspection_snapshot_commit']+':reports/schools/ntu-stage5-finish-20261208/inspect_native.py'],check=True,capture_output=True)
        assert hashlib.sha256(source.stdout).hexdigest()==validation['inspection_helper_sha256']
        inspection_id=validation['inspection_job_id']
        assert inspection_id!=validation['native_job']['job_id']
        inspection_account=subprocess.run(['sacct','-j',inspection_id,'--noheader','--parsable2','--format=JobIDRaw,State,ExitCode'],check=True,capture_output=True,text=True)
        assert [line.split('|')[:3] for line in inspection_account.stdout.splitlines() if line.split('|')[0]==inspection_id]==[[inspection_id,'COMPLETED','0:0']]
        inspection_job=dict(job_id=inspection_id,state='COMPLETED',exit_code='0:0',snapshot_commit=validation['inspection_snapshot_commit'],accounting=inspection_account.stdout)
        student=conservation['exact_student_row_multiset']
        assert student['equal'] and student['before_rows']==student['after_rows']==1951
        assert student['missing_with_multiplicity']==student['added_with_multiplicity']==0
        alias=conservation['approved_additive_aliases']
        assert alias['exact_added_count']==14 and alias['all_prior_aliases_preserved']
        assert not conservation['unapproved_stable_pi_identity_changes']
        here=Path(__file__).parent
        assert sha(here/'native-receipts/native06-additive-aliases-proposal.json')==alias['proposal_sha256']
        assert sha(here/'independent-reviews/native06-additive-aliases.json')==alias['independent_review_sha256']
        finite=validation['finite_alias_approval']
        assert finite['sha256']==alias['independent_review_sha256'] and finite['proposal_sha256']==alias['proposal_sha256'] and finite['exact_added_count']==14
        assert finite['repository_path']=='reports/schools/ntu-stage5-finish-20261208/independent-reviews/native06-additive-aliases.json'
        assert finite['proposal_repository_path']=='reports/schools/ntu-stage5-finish-20261208/native-receipts/native06-additive-aliases-proposal.json'
        mechanical_source=validation['mechanical_claim_check_source']
        assert sha(mechanical_source['path'])==mechanical_source['sha256']==validation['new_claims_check_sha256']
    subprocess.run(['git','-C',str(repository),'diff','--exit-code',native['code_commit'],'--','tools','atlas_cli','vendor','schools/ntu.toml'],check=True,capture_output=True)
    untracked=subprocess.run(['git','-C',str(repository),'ls-files','--others','--exclude-standard','--','tools','atlas_cli','vendor'],check=True,capture_output=True,text=True)
    assert not untracked.stdout.strip(), ('Unexpected runtime files',untracked.stdout)
    job = validation['native_job']['job_id']
    if ATTEMPT=='native-04' and 'job_id' not in native:
        assert job=='32790948'
    else:
        assert native['job_id']==job and native['attempt']==ATTEMPT
    account = subprocess.run(['sacct','-j',job,'--noheader','--parsable2','--format=JobIDRaw,State,ExitCode'],check=True,capture_output=True,text=True)
    assert [line.split('|')[:3] for line in account.stdout.splitlines() if line.split('|')[0]==job]==[[job,'COMPLETED','0:0']]
    reviewed = O.out_part(Path(seal['overlay']),'ntu','reviewed',layout='school')
    for name, expected in seal['reviewed'].items():
        assert sha(reviewed/name)==expected
        assert sha(P.reviewed_path(name,'ntu',P.CODE))==expected, ('Land exact reviewed input first',name)
    canonical_reviewed=P.reviewed_path('','ntu',P.CODE).resolve()
    for name,spec in seal['canonical_inputs'].items():
        path=Path(name)
        if path.resolve().parent==canonical_reviewed and path.name in seal['reviewed']:
            assert sha(path)==seal['reviewed'][path.name]
        else:
            assert C.fingerprint(path,spec['content'])==spec['fingerprint'], ('Unapproved canonical input change',name)
    entries = {}
    for name, ref in native['outputs'].items():
        source, destination = Path(ref['path']), P.data(name,'ntu')
        assert sha(source)==ref['sha256']
        assert sha(destination)==seal['baseline'][name]['sha256'], ('Canonical package changed',name)
        entries[name]=dict(source=str(source),destination=str(destination),sha256=sha(source),prior_sha256=sha(destination))
    private_raw = O.out_part(Path(seal['overlay']),'ntu','raw',layout='school')
    for name, ref in raw['raw_preimages'].items():
        destination, source = P.data(name,'ntu'), private_raw/name
        assert sha(source)==raw_seal['raw'][name]['sha256'], ('Candidate raw changed after exhaustive accepted-set check',name)
        if name in seal['bibliography']:
            assert sha(source)==seal['bibliography'][name]['sha256']
        assert str(destination)==ref['source'] and sha(destination)==ref['prior_sha256']==sha(ref['baseline'])
        entries[name]=dict(source=str(source),destination=str(destination),sha256=sha(source),prior_sha256=ref['prior_sha256'])
        if name.endswith('.sqlite'):
            for suffix in ('-wal','-journal'):
                assert not Path(str(destination)+suffix).exists()
            with sqlite3.connect(Path(ref['baseline']).as_uri()+'?mode=ro',uri=True) as old, sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as new:
                before=dict(old.execute('select id,body from works'))
                after=dict(new.execute('select id,body from works'))
                assert all(after.get(k)==v for k,v in before.items()), 'Every prior compressed original must survive verbatim'
        else:
            old,new=read(ref['baseline']),read(source)
            section='persons' if 'persons' in name else 'pages'
            assert all(new[section].get(k)==v for k,v in old[section].items())
            if section=='persons':
                assert all(set(v)<=set(new['by_name'].get(k,[])) for k,v in old['by_name'].items())
    return dict(school='ntu',status='ready',applied=False,producer_commit=native['code_commit'],native_job=validation['native_job'],inspection_job=inspection_job,finite_alias_approval=validation.get('finite_alias_approval'),native_validation=dict(path=str(RESULTS/'validation.json'),sha256=sha(RESULTS/'validation.json')),new_claims_check=dict(path=str(RESULTS/'new-claims-check.json'),sha256=sha(RESULTS/'new-claims-check.json')),outputs=entries,counts=validation['counts'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    proposal=plan()
    if not args.apply:
        print(json.dumps(proposal,ensure_ascii=False,indent=1))
        return
    delivery=ROOT/'canonical-delivery'
    delivery.mkdir(exist_ok=False)
    write(delivery/'plan.json',proposal)
    # Make every exact prior version durable before replacing any target.
    backups=delivery/'backups'
    backups.mkdir()
    for name,entry in proposal['outputs'].items():
        backup=backups/name
        shutil.copy2(entry['destination'],backup)
        assert sha(backup)==entry['prior_sha256']
        entry['backup']=str(backup)
    applied=[]
    try:
        assert all(sha(e['destination'])==e['prior_sha256'] for e in proposal['outputs'].values())
        for name,entry in proposal['outputs'].items():
            destination=Path(entry['destination'])
            assert sha(destination)==entry['prior_sha256'] and sha(entry['source'])==entry['sha256']
            with tempfile.NamedTemporaryFile(prefix='.ntu-stage5-',dir=destination.parent,delete=False) as stream:
                temp=Path(stream.name)
            shutil.copy2(entry['source'],temp)
            assert sha(temp)==entry['sha256']
            os.replace(temp,destination)
            applied.append(name)
        assert all(sha(e['destination'])==e['sha256'] for e in proposal['outputs'].values())
        facts=runpy.run_path(str(Path(__file__).parent.parent/'seu-stage5-close-20261208/positive_facts.py'))['facts']
        baseline=facts(ROOT/'baseline')
        canonical=facts(P.data('pis.json','ntu').parent)
        conservation={k:dict(before=len(v),after=len(canonical[k]),missing=sorted(v-canonical[k])) for k,v in baseline.items()}
        write(delivery/'positive-facts.json',conservation)
        assert not any(v['missing'] for v in conservation.values())
        code='import runpy,sys,json;from pathlib import Path;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");import stage_gate as G;Path(sys.argv[2]).write_text(json.dumps({str(i):G.evaluate("ntu",str(i))for i in range(6)},ensure_ascii=False,indent=1)+"\\n")'
        subprocess.run([sys.executable,'-I','-u','-c',code,str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py'),str(delivery/'gates.json')],check=True)
        gates=read(delivery/'gates.json')
        assert strict(gates)
        proposal.update(status='complete',applied=True,canonical_verified=True,at=dt.datetime.now(dt.timezone.utc).isoformat(),gates=gates,positive_fact_conservation=dict(pass_=True,path=str(delivery/'positive-facts.json'),sha256=sha(delivery/'positive-facts.json')))
        write(delivery/'receipt.json',proposal)
        print(json.dumps(dict(receipt=str(delivery/'receipt.json'),sha256=sha(delivery/'receipt.json'),status='complete')))
    except BaseException as error:
        # Roll back only exact versions installed by this attempt; never overwrite
        # concurrent external edits. Preserve the failed plan and all backups.
        rolled_back=[]
        for name in reversed(applied):
            entry=proposal['outputs'][name]
            if sha(entry['destination'])==entry['sha256']:
                shutil.copy2(entry['backup'],entry['destination'])
                rolled_back.append(name)
        write(delivery/'failure.json',dict(error=repr(error),applied=applied,rolled_back=rolled_back))
        raise


if __name__=='__main__':
    main()
