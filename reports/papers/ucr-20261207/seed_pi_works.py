"""Replay source-qualified works through the existing per-PI recovery input."""
import gzip
import json
import os
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
from pihier.common import work_sha

OUT=Path(os.environ['UCR_REPORT'])

def main():
    path=P.data_w('pi-works.sqlite','ucr')
    con=sqlite3.connect(path,timeout=60)
    con.execute('create table if not exists queries (batch text primary key, done int)')
    con.execute('create table if not exists works (id text primary key, body blob)')
    con.execute('create table if not exists pages (work text primary key, arxiv text, url text, status text, pdf_sha256 text, page1 blob, school_named int, quote text, fetched_at text)')
    added=0;seen=set();conflicts=[]
    for line in gzip.open(OUT/'pi-work-originals.jsonl.gz','rt'):
        r=json.loads(line);w=r['record']
        assert work_sha(w)==r['source_sha256']
        assert str(w.get('created_date')or'')[:10]<='2026-10-14'
        if w['id']in seen:continue
        seen.add(w['id'])
        old=con.execute('select body from works where id=?',(w['id'],)).fetchone()
        if old:
            if work_sha(json.loads(zlib.decompress(old[0])))!=r['source_sha256']:conflicts.append(w['id'])
            continue
        con.execute('insert into works values (?,?)',(w['id'],zlib.compress(json.dumps(w,ensure_ascii=False).encode())))
        added+=1
    con.commit();con.close()
    result=dict(source_works=len(seen),inserted=added,held_existing_metadata_conflicts=conflicts,input_path=str(path),no_pdf_affiliation_claims_added=True)
    (OUT/('canonical-pi-works-replay.json'if os.environ.get('UCR_CANONICAL')=='1'else'trial-pi-works-replay.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':main()
