"""Fetch a bounded set of first-party primary records, respecting source robots/holds."""
import base64
import gzip
import hashlib
import json
import os
import time
from pathlib import Path
from bs4 import BeautifulSoup
from staged_fetch import Fetcher
OUT=Path(os.environ['USC_REPORT'])
def main():
    kit=Fetcher(OUT/'primary-record-captures.sqlite',deadline=time.time()+600);results=[]
    for target in json.loads((OUT/'primary-record-targets.json').read_text()):
        r=kit.get(target['url']);doc=dict(target,**{k:r.get(k)for k in ['status','sha256','at','content_type','note']})
        if r.get('status')==200 and 'truncated'not in(r.get('note')or''):
            raw=r['body'];assert hashlib.sha256(raw).hexdigest()==r['sha256'];assert 'pdf'not in(r.get('content_type')or'').lower(),'This bounded collector accepts HTML only';body=r.get('decoded_body',raw);soup=BeautifulSoup(body,'html.parser');text=soup.get_text(' ',strip=True);name='primary-originals/'+r['sha256']+'.json.gz'
            with gzip.open(OUT/name,'wt')as f:json.dump(dict(url=target['url'],sha256=r['sha256'],observed=r.get('at'),content_type=r.get('content_type'),raw_base64=base64.b64encode(raw).decode(),text=text,layout_text=text,pdf_metadata={}),f,ensure_ascii=False)
            doc.update(text=text,source_file=name)
        results.append(doc);print(target['pi'],target['url'],r.get('status'),r.get('note'),flush=True)
    (OUT/'primary-record-captures.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
