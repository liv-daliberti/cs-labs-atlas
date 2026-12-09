"""Freeze exact candidate raw bytes after exhaustive prior-plus-approved row checks."""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import zlib

import atlas_paths as P
import overlay_root as O


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    attempt=os.environ.get('NTU_STAGE5_ATTEMPT','native-04')
    assert re.fullmatch(r'native-\d{2}',attempt)
    folder=P.SCRATCH/'ntu-stage5-finish-20261208'/attempt
    seal=json.loads((folder/'input-seal.json').read_text())
    prior=json.loads((folder/'raw-preimages.json').read_text())
    raw=O.out_part(Path(seal['overlay']),'ntu','raw',layout='school')
    refs={}
    for name,ref in prior['raw_preimages'].items():
        path=raw/name
        if name.endswith('.sqlite'):
            with sqlite3.connect(Path(ref['baseline']).as_uri()+'?mode=ro',uri=True) as old, sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as new:
                before=dict(old.execute('select id,body from works'))
                after=dict(new.execute('select id,body from works'))
                additions={x['work']:x['compressed_sha256'] for x in seal['raw_additions']}
                assert not set(before)&set(additions)
                assert set(after)==set(before)|set(additions)
                assert all(after[k]==v for k,v in before.items())
                assert all(hashlib.sha256(after[k]).hexdigest()==v for k,v in additions.items())
                variants={x['variant_compressed_sha256'] for x in seal['raw_variants_retained_without_overwrite']}
                previous=list(old.execute('select store,id,compressed_sha256,body from source_variants'))
                actual=list(new.execute('select store,id,compressed_sha256,body from source_variants'))
                assert not previous, 'An existing nonempty variant store needs explicit union proof'
                assert {x[2] for x in actual}==variants and len(actual)==len(variants)
                assert all(x[0]=='ntu-stage5-reviewed-variant:'+x[2] and hashlib.sha256(x[3]).hexdigest()==x[2] for x in actual)
                assert {(x[1],x[2]) for x in actual}=={(x['work'],x['variant_compressed_sha256']) for x in seal['raw_variants_retained_without_overwrite']}
                assert all(json.loads(zlib.decompress(x[3]))['id']==x[1] for x in actual)
                oldtables=dict(old.execute("select name,sql from sqlite_master where type='table'"))
                newtables=dict(new.execute("select name,sql from sqlite_master where type='table'"))
                assert newtables==oldtables
                for table in set(oldtables)-{'works','source_variants'}:
                    assert list(old.execute('select * from '+table))==list(new.execute('select * from '+table))
                proof=dict(original_works=len(before),accepted_additions=len(additions),accepted_variants=len(variants),only_approved_row_sets=True,other_tables_unchanged=True)
        else:
            assert sha(path)==seal['bibliography'][name]['sha256']
            proof=dict(matches_sealed_bibliography_sha256=True)
        refs[name]=dict(path=str(path),sha256=sha(path),**proof)
    doc=dict(school='ntu',input_seal_sha256=sha(folder/'input-seal.json'),raw_preimages_sha256=sha(folder/'raw-preimages.json'),preparation_sha256=sha(folder/'preparation.json'),raw=refs)
    if sys.argv[1:]==['--check-existing']:
        assert json.loads((folder/'raw-candidate-seal.json').read_text())==doc
    else:
        assert not sys.argv[1:]
        with (folder/'raw-candidate-seal.json').open('x') as stream:
            stream.write(json.dumps(doc,indent=1)+'\n')
    print(json.dumps(doc,indent=1))


if __name__=='__main__':
    main()
