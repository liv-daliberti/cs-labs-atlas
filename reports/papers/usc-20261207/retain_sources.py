"""Retain exact cached faculty-source bytes and PDF metadata for individual review."""
import base64
import gzip
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
import school_web as W

OUT=Path(os.environ['USC_REPORT'])


def main():
    raw_records=(OUT/'history-results.jsonl').read_bytes();raw_records=raw_records[:raw_records.rfind(b'\n')+1]
    records=[json.loads(line)for line in raw_records.splitlines()if line];latest={r['pi']:r for r in records};seen_instances=set()
    local=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    school=sqlite3.connect(P.data('school-captures.sqlite','usc').as_uri()+'?mode=ro',uri=True)
    archive=OUT/'primary-originals';archive.mkdir(exist_ok=True);index=[];saved=set();missing=[]
    for record in records:
        pi=record['pi']
        for page in record['pages']:
            key=(pi,page['url'],page.get('sha256'))
            if key in seen_instances:continue
            seen_instances.add(key)
            url=page['url']
            if page.get('status')!=200 or not page.get('sha256')or'truncated'in(page.get('note')or''):continue
            if re.search(r'/about/|/academic-programs/|/student-resources/|/admission/|/research/centers',url,re.I):continue
            row=local.execute('select body,sha256 from pages where url=? and status=200',(url,)).fetchone()
            if not row:row=local.execute('select body,sha256 from pages where sha256=? and status=200',(page['sha256'],)).fetchone()
            if not row:row=school.execute('select raw_zlib,sha256 from live where url=? and status=200',(url,)).fetchone()
            if not row:row=school.execute('select raw_zlib,sha256 from captures where capture_url=? and http_status=200',(url,)).fetchone()
            if not row:missing.append(dict(pi=pi,url=url,sha256=page['sha256']));continue
            if row and row[1]!=page['sha256']:
                row=local.execute('select body,sha256 from pages where sha256=? and status=200',(page['sha256'],)).fetchone()
            if not row:
                preserved=archive/(page['sha256']+'.json.gz')
                if preserved.exists():
                    previous=json.load(gzip.open(preserved,'rt'));raw=base64.b64decode(previous['raw_base64']);assert hashlib.sha256(raw).hexdigest()==page['sha256'];row=(zlib.compress(raw),page['sha256'])
            if not row:missing.append(dict(pi=pi,url=url,sha256=page['sha256'],reason='Earlier capture version superseded in operational cache; no preserved original located'));continue
            raw=zlib.decompress(row[0]);sha=hashlib.sha256(raw).hexdigest();assert sha==row[1]==page['sha256'],url
            body=W.body(row[0]);metadata={};text=page.get('text')or'';layout=text
            if body.startswith(b'%PDF')or'pdf'in(page.get('content_type')or''):
                info=subprocess.run(['pdfinfo','-isodates','-'],input=body,capture_output=True,timeout=90)
                metadata=dict(line.split(':',1)for line in info.stdout.decode('utf8','replace').splitlines()if':'in line)
                metadata={k.strip():v.strip()for k,v in metadata.items()}
                run=subprocess.run(['pdftotext','-layout','-enc','UTF-8','-','-'],input=body,capture_output=True,timeout=90)
                if run.returncode==0:layout=run.stdout.decode('utf8','replace')
            else:
                soup=BeautifulSoup(body,'html.parser')
                for tag in soup(['script','style','noscript']):tag.decompose()
                layout=soup.get_text('\n',strip=True)
            target=archive/(sha+'.json.gz')
            if sha not in saved:
                with gzip.open(target,'wt')as f:json.dump(dict(url=url,sha256=sha,observed=page.get('at'),content_type=page.get('content_type'),raw_base64=base64.b64encode(raw).decode(),text=text,layout_text=layout,pdf_metadata=metadata),f,ensure_ascii=False)
                saved.add(sha)
            snippets=[]
            flat=' '.join(layout.split())
            for m in re.finditer(r'(?i)academic appointments|professional experience|employment|joined|since|(?:19|20)\d\d.{0,100}(?:professor|lecturer)|professor.{0,100}(?:19|20)\d\d',flat):
                s=flat[max(0,m.start()-100):m.end()+240]
                if re.search(r'(?i)professor|faculty|lecturer|university of southern california|\busc\b',s):snippets.append(s)
            index.append(dict(pi=pi,url=url,sha256=sha,source_file=str(target.relative_to(OUT)),pdf_metadata=metadata,role_date_contexts=snippets[:25],text_chars=len(flat)))
    print('Retained original source instances',len(index),'unique bytes',len(saved),flush=True)
    result=dict(faculty=len(latest),source_instances=len(index),unique_originals=len(saved),missing_originals=missing)
    (OUT/'primary-source-index.json').write_text(json.dumps(dict(summary=result,sources=index),indent=2,ensure_ascii=False)+'\n');print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':main()
