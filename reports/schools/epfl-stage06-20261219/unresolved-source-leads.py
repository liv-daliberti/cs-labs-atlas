"""Offline leads for unresolved date cases; URL ownership and facts still need review."""
import hashlib
import json
import runpy
import sqlite3

import atlas_paths as P

BASE=P.SCRATCH/'epfl-stage06-20261219'
helper=BASE/'recall_evidence.py'
h=runpy.run_path(str(helper))
for name in ('relation-captures.sqlite','few-students-captures.sqlite','thesis-captures.sqlite'):
    path=P.data(name,'epfl')
    if path.exists():
        con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        tables={r[0]for r in con.execute("select name from sqlite_master where type='table'")}
        h['connections'].append((path,con,tables))
rows=json.loads((BASE/'legacy-no-dated-episode-cases.json').read_text())
by={}
for row in rows:by.setdefault(row['pi'],[]).append(row['name'])
out=[]
for pi,names in sorted(by.items()):
    versions=[]
    for v in h['versions'](pi):
        text_path=BASE/'legacy-source-text'/(v['sha256']+'.txt')
        if not text_path.exists():text_path.write_text(v['text'])
        versions.append(dict(h['summary'](v),text_file=str(text_path),original_store=v['store'],original_table=v['table']))
    out.append(dict(pi=pi,names=names,versions=versions))
path=BASE/'unresolved-owned-source-leads.json'
path.write_text(json.dumps(dict(read_only=True,helper_sha256=hashlib.sha256(helper.read_bytes()).hexdigest(),cases=out),indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(output=str(path),pis=len(by),source_versions=sum(len(p['versions'])for p in out))))
