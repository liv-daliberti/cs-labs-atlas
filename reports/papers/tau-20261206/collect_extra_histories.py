"""Retain the additional primary faculty biographies selected during review."""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from bs4 import BeautifulSoup
from staged_fetch import Fetcher
OUT=Path(os.environ['TAU_REPORT'])
SOURCES=[
(['Oded Maimon'],'https://en-cyber.tau.ac.il/icrc/story/Oded_Maimon'),
(['Ofer Amrani'],'https://personal.utdallas.edu/~joseph.friedman/Papers/PeledMSETTED2019.pdf'),
(['Eran Tromer'],'https://www.cs.tau.ac.il/~tromer/'),
(['Eran Tromer'],'https://cs-people.bu.edu/tromer/'),
(['Raja Giryes'],'https://postdocisrael.com/wp-content/uploads/listing-uploads/cv/2023/01/Raja-Giryes-Brief.pdf'),
(['Hayit Greenspan'],'https://int2025.eng.uci.edu/greenspan'),
(['Michael Margaliot','Tamir Tuller'],'https://sontaglab.org/FTPDIR/margaliot_sontag_tuller_automatica2016.pdf'),
(['Roded Sharan'],'https://www.cs.tau.ac.il/~roded/jpars.pdf'),
(['Jonathan Berant'],'https://sites.google.com/view/biu-learning-club/home')]
def main():
    kit=Fetcher(OUT/'history-captures.sqlite',deadline=time.time()+750)
    for names,url in SOURCES:
        r=kit.get(url);item={k:r.get(k) for k in ['url','status','sha256','at','note']}
        if r.get('status')==200:
            assert hashlib.sha256(r['body']).hexdigest()==r['sha256']
            if r['body'].startswith(b'%PDF'):
                text=subprocess.run(['pdftotext','-q','-','-'],input=r['body'],capture_output=True,timeout=90).stdout.decode('utf8','replace')
            else:
                soup=BeautifulSoup(r['body'],'html.parser')
                for tag in soup(['script','style','noscript']):tag.decompose()
                text=soup.get_text(' ',strip=True)
            item['text']=' '.join(text.split())
        with (OUT/'history-extra-results.jsonl').open('a') as f:
            for name in names:f.write(json.dumps(dict(item,pi=name),ensure_ascii=False)+'\n')
        print(names,item.get('status'),len(item.get('text','')),flush=True)
if __name__=='__main__':main()
