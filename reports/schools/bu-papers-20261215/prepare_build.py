"""Retain completed metadata and prior primary captures in the BU candidate."""
import json
import shutil
import sqlite3
from pathlib import Path

import atlas_paths as P

school='bu'
name='dblp-dump-persons-school.json.gz'
src=P.data(name,school,root=P.ROOT)
if not src.exists():
    raise SystemExit('The completed DBLP person cache is missing: '+str(src))
shutil.copy2(src,P.data_w(name,school))
manifest=Path(__file__).resolve().parents[1]/'stage2-new-five-20261213/bu/private-live-source-manifest.json'
prior=json.loads(manifest.read_text())['private_db']
retained=P.school_part(school,'raw')/'stage2-original-sources.sqlite'
with sqlite3.connect(Path(prior).as_uri()+'?mode=ro',uri=True) as a,sqlite3.connect(retained) as b:
    a.backup(b)
# Preserve distinct original responses in the retained DB. Seed previously
# absent exact URLs into the native cache; never replace a newer response.
target=P.data_w('school-captures.sqlite',school)
with sqlite3.connect(target) as db,sqlite3.connect(retained) as old:
    have={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
    counts={}
    for table,sql in old.execute("select name,sql from sqlite_master where type='table'"):
        if table.startswith('sqlite_') or not sql:continue
        if table not in have:db.execute(sql)
        dstcols={r[1] for r in db.execute('pragma table_info("'+table+'")')}
        cols=[r[1] for r in old.execute('pragma table_info("'+table+'")') if r[1] in dstcols]
        if not cols:continue
        fields=','.join('"'+c+'"' for c in cols)
        count=0
        for row in old.execute(f'SELECT {fields} FROM "{table}"'):
            count+=db.execute(f'INSERT OR IGNORE INTO "{table}" ({fields}) VALUES ({",".join("?" for _ in cols)})',row).rowcount
        counts[table]=count
    db.commit()
print(json.dumps({'retained_prior_source_database':str(retained),'seeded_rows':counts}))
