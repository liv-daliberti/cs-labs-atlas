"""Replay authentic NTU unit-history gaps without treating annotations as sources."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import urllib.parse
import zlib

from bs4 import BeautifulSoup
import atlas_paths as P
import unit_history_school as U

EXPECTED = 'de6b0ef9719579867e71f4c86c0b2374662ce801bc199e7e4b669136f36e974c'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(seal, native, people):
    path=Path(__file__).parent/'independent-reviews/authentic-gap-proof-hooks.json'
    assert sha(path)==EXPECTED
    signed=json.loads(path.read_text())
    repo=Path(os.environ.get('SNAPSHOT_REPO') or P.CODE)
    cert={}
    for name,ref in signed['exact_producer_bound_certificates'].items():
        old=subprocess.check_output(['git','-C',str(repo),'show',ref['producer_commit']+':'+ref['tracked_path']])
        current=subprocess.check_output(['git','-C',str(repo),'show',native['code_commit']+':'+ref['tracked_path']])
        physical=P.reviewed_path(name,'ntu',Path(seal['overlay']))
        assert hashlib.sha256(old).hexdigest()==ref['sha256']==sha(physical)
        assert current==old==physical.read_bytes()
        cert[name]=json.loads(old)
    hist,config=cert['unit-history.json'],cert['unit-history-sources.json']
    additions={r['name']:r for r in cert['census-additions.json']}
    dbpath=P.data('school-captures.sqlite','ntu')
    sources=[]
    positives=signed['positive_nonlist_observations_retained']
    def capture(db,h,path):
        assert sha(path)==h
        rows=list(db.execute('select capture_url,http_status,sha256,raw_zlib from captures where sha256=?',(h,)))
        assert rows
        for url,status,checksum,body in rows:
            if status==200 and checksum==h and hashlib.sha256(zlib.decompress(body)).hexdigest()==h:
                assert Path(path).read_bytes()==zlib.decompress(body)
                return url,zlib.decompress(body)
        raise AssertionError('Original successful capture not rehashed: '+h)
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
        for row in signed['rehashed_cdx_responses']:
            actual=db.execute('select status,body from cdx where query=?',(row['query'],)).fetchone()
            assert actual and actual[0]==row['status']==200
            assert hashlib.sha256(actual[1].encode()).hexdigest()==row['body_sha256']
            assert actual[1]==row['body']
            parsed=json.loads(actual[1]); records=[dict(zip(parsed[0],v)) for v in parsed[1:]] if parsed else []
            assert records==row['records']
            assert all(r['statuscode']=='200' for r in records)
            query=urllib.parse.parse_qs(urllib.parse.urlsplit(row['query']).query)
            assert query['url']==[row['configured_source']['url']]
            assert query['from']==query['to']==[str(row['year'])]
            if not row['configured_source'].get('not_list'):
                assert not records
            for record in records:
                matches=[p for p in positives if p['unit']==row['unit'] and p['year']==row['year'] and record['timestamp'] in p['capture_url']]
                assert row['configured_source'].get('not_list') and matches
                for positive in matches:
                    assert positive['config_not_list'] and positive['accepted_as_global_archive_absence'] is False
                    capture(db,positive['sha256'],positive['artifact'])
            sources.append(dict(query=row['query'],sha256=row['body_sha256'],unit=row['unit'],year=row['year'],records=len(records),not_list=bool(row['configured_source'].get('not_list'))))
        checked={}
        for case in signed['results']:
            name,unit,group=case['pi'],case['unit'],case['group']
            rec=hist[unit]['groups'][group]
            expected=U.bridged(rec,name)
            atoms={json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':')) for r in case['exact_native_claim_atoms']}
            for annotation in case['existing_derived_annotations']:
                year=annotation['year']; source=expected[year]
                native_annotation=dict(url=source['url'],sha256=source['sha256'],quote=source['quote'],kind=source['kind'],year=year)
                assert annotation==native_annotation and annotation in people[name]['listings']
                assert source in additions[name]['sources'] and source['sha256']=='0'*64
                assert rec['cdx_captures_by_year'][str(year)]==0
                for configured in config[unit][group]:
                    if int(configured.get('from',2016))<=year<=int(configured.get('to',2025)):
                        assert any(r['unit']==unit and r['year']==year and r['configured_source']==configured for r in signed['rehashed_cdx_responses'])
                years=sorted(int(y) for y in rec['listed'][name])
                bracket_years=[max(y for y in years if y<year),min(y for y in years if y>year)]
                brackets=[]
                for by in bracket_years:
                    evidence=rec['listed'][name][str(by)]
                    ref=signed['original_bracket_bodies'][evidence['sha256']]
                    url,body=capture(db,ref['sha256'],ref['path'])
                    assert url==evidence['url']
                    flat=' '.join(BeautifulSoup(body,'html.parser').stripped_strings)
                    assert ' '.join(evidence['quote'].split()) in flat
                    assert any(r['gap_year']==year and r['bracket_year']==by and r['evidence']==evidence and r['raw_body_sha256']==evidence['sha256'] for r in case['brackets'])
                    brackets.append(dict(year=by,evidence=evidence,original_sha256=evidence['sha256']))
                checked[name,year]=dict(annotation=annotation,atoms=atoms,brackets=brackets,unit=unit,group=group)
    return dict(cases=checked,receipt=dict(path=str(path),sha256=EXPECTED),certificates=signed['exact_producer_bound_certificates'],cdx_responses=sources,positive_nonlist_observations=[{k:r[k] for k in ('capture_url','sha256','artifact','unit','year','config_not_list','accepted_as_global_archive_absence')} for r in positives])


def appointment(row,person,own_school,context,periods):
    listing=row['appointment']['listing']; date=row.get('date'); failures=[]
    proof=context['cases'].get((person['pi'],listing['year']))
    atom=json.dumps({k:row.get(k) for k in ('pi','work','oa','doi','title','year','date')},ensure_ascii=False,sort_keys=True,separators=(',',':'))
    if not proof or proof['annotation']!=listing or atom not in proof['atoms']:
        failures.append('Derived listing is not one of the independently checked exact NTU gap hooks')
    if not periods.datebounds(date) or periods.before_window(date) or not periods.independent_pi_date_supported(person,date):
        failures.append('Publication date is missing/outside reviewed independent PI overlap')
    if listing not in person.get('listings',[]) or periods.same_year(date)!=listing['year'] or periods.not_faculty_row(listing.get('quote')):
        failures.append('Derived admitting listing/year/person mismatch')
    via=(row.get('authorship') or {}).get('school_via') or []
    if via and via[0].startswith('advisee on an unaffiliated byline') and periods.transition_side(person,listing,date)=='outside':
        failures.append('Unaffiliated claim outside dated transition listing')
    return dict(checked=True,pass_=not failures,**{'pass':not failures},publication_date_bounds=periods.datebounds(date),listing=listing,same_year=periods.same_year(date),transition_status=periods.transition_status(person,listing,date),individual_school_affiliated=own_school,source_proofs=[dict(evidence=listing,metadata_complete=True,original_hash_verified=False,accepted_as_primary=False,derived_annotation_verified=not failures,independent_proof_hooks=context['receipt'],brackets=proof['brackets'] if proof else [],certificate_sha256={k:v['sha256'] for k,v in context['certificates'].items()})],failures=failures)
