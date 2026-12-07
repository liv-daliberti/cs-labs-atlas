"""Refresh official DBLP metadata while preserving every reviewed identity decision."""
import gzip
import json
import os
import shutil
from pathlib import Path
import atlas_paths as P

OUT=Path(os.environ['STONYBROOK_REPORT'])
def main():
    private=Path(os.environ['STONYBROOK_PRIVATE_ROOT']);code=OUT.parents[2]
    for name in ['identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json','paper-claim-review.json']:
        src=P.reviewed_path(name,'stonybrook',code=code);dst=P.data(name,'stonybrook')
        assert dst.is_relative_to(private) and dst.parent.resolve().is_relative_to(private)
        if dst.is_symlink():dst.unlink()
        if src.exists():shutil.copy2(src,P.data_w(name,'stonybrook'))
    meta=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))
    shutil.copy2(OUT/'dblp-persons.json.gz',P.data_w('dblp-dump-persons-school.json.gz','stonybrook'))
    with gzip.open(P.data_w('dblp-dump-pages-school.json.gz','stonybrook'),'wt') as f:json.dump(dict(dump=P.DBLP_DUMP_XML.name,pages=meta['pages']),f)
    print('Existing reviewed identity bindings preserved; refreshed bulk-dump metadata',len(meta['profiles']),len(meta['pages']))
if __name__=='__main__':main()
