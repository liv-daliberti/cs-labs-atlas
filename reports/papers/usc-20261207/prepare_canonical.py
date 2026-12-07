"""Replay retained official DBLP metadata without changing reviewed decisions."""
import gzip
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P

OUT=Path(os.environ['USC_REPORT'])

def main():
    baseline=json.loads((OUT/'baseline-files.json').read_text())
    assert str(P.data('pis.json','usc'))==baseline['pis.json']['path'],'Canonical routing must match the preserved original package'
    meta=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))
    shutil.copy2(OUT/'dblp-persons.json.gz',P.data_w('dblp-dump-persons-school.json.gz','usc'))
    with gzip.open(P.data_w('dblp-dump-pages-school.json.gz','usc'),'wt')as f:json.dump(dict(dump=P.DBLP_DUMP_XML.name,pages=meta['pages']),f)
    print('Retained official DBLP profiles and page metadata replayed',flush=True)

if __name__=='__main__':main()
