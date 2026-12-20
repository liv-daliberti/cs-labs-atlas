"""Recover exact saved source bytes for full inherited-date class review, offline."""
import gzip
import hashlib
import json
import re
import sqlite3
import zlib

import atlas_paths as P
import student_recall as R

BASE=P.SCRATCH/'epfl-stage06-20261219'
NAMES=('student-recall-captures.sqlite','relation-captures.sqlite','labpage-captures.sqlite',
       'labpage-audit-captures.sqlite','school-captures.sqlite','cs-related-captures.sqlite',
       'thesis-captures.sqlite','few-students-captures.sqlite','gap-captures.sqlite','listings-captures.sqlite')


def decode(blob, sha):
    if not blob:return None
    if isinstance(blob,str):blob=blob.encode()
    candidates=[bytes(blob)]
    for fn in (gzip.decompress,zlib.decompress):
        for raw in list(candidates):
            try:candidates.append(fn(raw))
            except (OSError,zlib.error,EOFError):pass
    return next((raw for raw in candidates if hashlib.sha256(raw).hexdigest()==sha),None)


def main():
    inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text())
    sources={}
    for row in inv['rows']:
        for relation in row['legacy_relations']+row['independently_sourced_relations']:
            for source in relation.get('sources',[]):
                sha=source.get('sha256')
                if isinstance(sha,str) and re.fullmatch('[0-9a-f]{64}',sha):
                    sources.setdefault(sha,dict(sha256=sha,claims=[],receipts=[]))['claims'].append(
                        dict(pi=row['pi'],student=row['student'],name=row['name'],type=relation['type'],years=relation['years'],source=source))
    # Re-capture can replace a source hash. The immutable collection retains the
    # original person-local contexts; recover those exact originals separately.
    collection=json.loads(gzip.decompress(P.data('collection.json.gz','epfl').read_bytes()))
    people={p['id']:p for p in collection['people']}
    for row in inv['rows']:
        ids=[row['student']]+list((row.get('preimage')or{}).get('pre_correction_member',{}).get('merged')or[])
        for identity in ids:
            for context in people.get(identity,{}).get('contexts',[]):
                for source in context.get('sources')or[]:
                    sha=source.get('sha256')
                    if isinstance(sha,str)and re.fullmatch('[0-9a-f]{64}',sha):
                        sources.setdefault(sha,dict(sha256=sha,claims=[],receipts=[]))['claims'].append(dict(
                            pi=row['pi'],student=row['student'],name=row['name'],type='original_collection_'+context['type'],
                            years=context.get('years')or([context['year']]if context.get('year')else[]),source=source))
    raw_dir=BASE/'legacy-source-bytes';raw_dir.mkdir(exist_ok=True)
    text_dir=BASE/'legacy-source-text';text_dir.mkdir(exist_ok=True)
    checked=[]
    for name in NAMES:
        path=P.data(name,'epfl')
        if not path.exists():continue
        con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True);con.row_factory=sqlite3.Row
        for table, in con.execute("select name from sqlite_master where type='table'"):
            if not re.fullmatch('[a-zA-Z0-9_]+',table):continue
            cols={r[1]for r in con.execute('pragma table_info('+table+')')}
            blob_col=next((x for x in ['raw_zlib','content','body_zlib','body','raw']if x in cols),None)
            if 'sha256' not in cols or not blob_col:continue
            checked.append(dict(store=str(path.resolve()),table=table,blob=blob_col))
            wanted=sorted(sources)
            for start in range(0,len(wanted),400):
                chunk=wanted[start:start+400]
                for row in con.execute('select * from '+table+' where sha256 in ('+','.join('?'for _ in chunk)+')',chunk):
                    r=dict(row);sha=r['sha256'];raw=decode(r.get(blob_col),sha)
                    if raw is None:continue
                    receipt={k:v for k,v in r.items()if k in ['url','page_url','capture_url','fetched_at','observed','status','content_type','method','original_sha256','matches_original']}
                    receipt.update(store=str(path.resolve()),table=table)
                    if receipt not in sources[sha]['receipts']:sources[sha]['receipts'].append(receipt)
                    dest=raw_dir/sha
                    if dest.exists():assert dest.read_bytes()==raw
                    else:dest.write_bytes(raw)
                    text=text_dir/(sha+'.txt')
                    if not text.exists():text.write_text(R.page_text_lines(raw))
        con.close()
    for sha,record in sources.items():
        record['original_bytes_hash_verified']=bool(record['receipts'])
        if record['receipts']:
            record['raw_file']=str(raw_dir/sha);record['text_file']=str(text_dir/(sha+'.txt'))
    out=BASE/'legacy-episode-source-inventory.json'
    out.write_text(json.dumps(dict(read_only=True,hash_verification_meaning='Exact bytes of the cited saved capture version only. Does not assert equality to an unavailable original collection response; preserve matches_original and original_sha256 separately.',counts=dict(unique_sources=len(sources),recovered=sum(bool(s['receipts'])for s in sources.values())),checked_tables=checked,sources=sources),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),unique_sources=len(sources),recovered=sum(bool(s['receipts'])for s in sources.values()))))


if __name__=='__main__':main()
