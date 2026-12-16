"""Capture identity research sources; this script admits no people or papers."""
import gzip
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
import school_web
import school_config
from dblp_dump_persons import records


def main():
    # Further research can run beside a frozen build without changing its inputs.
    research_db = os.environ.get('UCSB_SOURCE_DB')
    if research_db:
        target = Path(research_db)
        if not target.exists():
            with sqlite3.connect(f"file:{P.data('school-captures.sqlite', 'ucsb')}?mode=ro", uri=True) as original:
                with sqlite3.connect(target) as private:
                    original.backup(private)
        school_web.db_path = lambda key: target
    connection = school_web.con('ucsb')
    proposals = json.loads(P.data('openalex-identity-proposals.json', 'ucsb').read_text())
    stats = json.loads(gzip.decompress(P.data('oa-author-stats.json.gz', 'ucsb').read_bytes()))['authors']
    targets = {}
    for name, decision in proposals['auto'].items():
        for author in decision['openalex']:
            for oid in (stats.get(author) or {}).get('orcids') or {}:
                targets.setdefault('https://orcid.org/' + oid + '/public-record.json', set()).add(name)
    # The two current Simon Todd candidates carry this same literal ORCID;
    # the low-volume Krishnagopal proposal supplies the other exact identifier.
    for name, oid in [('Simon Todd', '0000-0003-2665-5737'),
                      ('Sanjukta Krishnagopal', '0000-0002-1556-404X')]:
        targets.setdefault('https://orcid.org/' + oid + '/public-record.json', set()).add(name)
    # Exact canonical redirects and person-specific links read from originals.
    for name, url in [
        ('Yu-Xiang Wang', 'https://sites.cs.ucsb.edu/~yuxiangw/'),
        ('Michael Ludkovski', 'https://ludkovski.pstat.ucsb.edu/'),
        ('George Legrady', 'https://www.mat.ucsb.edu/legrady/'),
        ('Nina Miolane', 'https://www.ninamiolane.com/'),
        ('Kerem Çamasarı', 'https://opus.ece.ucsb.edu/people/kerem-camsari'),
        ('Nina Miolane', 'https://www.ninamiolane.com/pagecv'),
        ('Michael Ludkovski', 'https://ludkovski.pstat.ucsb.edu/media/file/cv2026'),
        ('George Legrady', 'https://www.mat.ucsb.edu/legrady/glWeb/vitae.html'),
        ('Yon Visell', 'http://www.re-touch-lab.com/visell'),
        ('Yu-Xiang Wang', 'https://cseweb.ucsd.edu/~yuxiangw/'),
        ('Qian Yu', 'https://www.ece.ucsb.edu/sites/default/files/2024-01/ece-newsletter-2023-24.pdf'),
        ('Qian Yu', 'https://orcid.org/0000-0002-2034-5941/public-record.json'),
        ('Bassam Bamieh', 'https://sites.engineering.ucsb.edu/~bamieh/publications/pubs/bampagdah02tac.pdf'),
        ('Enoch Yeung', 'https://bioengineering.ucsb.edu/events/all/2020/characterizing-emergent-behavior-synthetic-biological-circuits-using-data-driven'),
        ('Michael Ludkovski', 'https://ludkovski.pstat.ucsb.edu/sites/default/files/2026-08/Ludkovski-longCV-Nov2025.pdf'),
        ('Qian Yu', 'https://www.ece.ucsb.edu/news/newsletters'),
        ('Yon Visell', 'http://www.re-touch-lab.com/publications'),
        ('Forrest Brewer', 'https://iee.ucsb.edu/people/faculty/forrest-brewer'),
        ('Igor Mezic', 'https://iee.ucsb.edu/people/faculty/igor-mezic'),
        ('Xu Yang', 'https://ml.ucsb.edu/index.php/people/faculty/xu-yang'),
        ('Alan Murray', 'https://msi.ucsb.edu/news/distinguished-efforts-advance-science'),
        ('Norah E. Dunbar', 'https://www.comm.ucsb.edu/people/norah-dunbar'),
        ('Bassam Bamieh', 'https://escholarship.org/content/qt5sb85255/qt5sb85255.pdf'),
        ('Behrooz Parhami', 'https://web.ece.ucsb.edu/~parhami/cv.htm'),
        ('Teofilo F. Gonzalez', 'https://orcid.org/0009-0009-8211-4135/public-record.json'),
        ('Xu Yang', 'https://sites.google.com/site/xuyangmath/'),
        ('Alan Murray', 'https://news.ucsb.edu/print/pdf/node/19717'),
        ('Alan Murray', 'https://www.geog.ucsb.edu/people/faculty/alan-murray'),
        ('Norah E. Dunbar', 'https://ap.ucsb.edu/news.and.announcements/newsletters/2014.fall.pdf'),
        ('James B. Rawlings', 'https://chemengr.ucsb.edu/news/80?page=10'),
        ('James B. Rawlings', 'https://chemengr.ucsb.edu/people/faculty/james-b-rawlings'),
        ('James B. Rawlings', 'https://chemengr.ucsb.edu/people/james-b-rawlings'),
        ('James B. Rawlings', 'https://chemengr.ucsb.edu/news/jim-rawlings-joins-ucsb-chemical-engineering-fall-2018'),
        ('Bassam Bamieh', 'https://ewh.ieee.org/r7/montreal/cis/mtlcismeetmini.html'),
    ]:
        targets.setdefault(url, set()).add(name)
    result = []
    for url, names in targets.items():
        captured = (school_web.live(connection, url)
                    if school_config.host_use('ucsb', urlsplit(url).netloc) == 'live' else None)
        row = dict(names=sorted(names), url=url, status=captured[0] if captured else 'policy_or_host_unavailable',
                   sha256=captured[1] if captured else None)
        result.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    path = Path(os.environ['UCSB_RUN_DIR']) / 'identity-source-captures.json'
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')
    if research_db:
        archived = []
        for name, url in [
            ('Qian Yu', 'https://www.ece.ucsb.edu/sites/default/files/2024-01/ece-newsletter-2023-24.pdf'),
            ('Qian Yu', 'https://engineering.ucsb.edu/sites/default/files/Meet_Our_New_Faculty.pdf'),
        ]:
            rows = school_web.cdx_rows(connection, url, frm='2023', to='2026')
            for row in rows[-1:]:
                cap, status, sha, _blocks = school_web.capture(
                    connection, row['timestamp'], row['original'], url, 'ECE')
                archived.append(dict(name=name, url=url, capture=cap, status=status, sha256=sha))
                print(json.dumps(archived[-1]), flush=True)
        (Path(os.environ['UCSB_RUN_DIR']) / 'followup-archive-sources.json').write_text(
            json.dumps(archived, indent=1) + '\n')
        return
    wanted = {'62/1637-3', '16/3790-1', '43/4261', 'c/FTChong'}
    originals = {}
    for kind, key, body in records():
        if kind == 'www' and key.startswith('homepages/') and key.split('/', 1)[1] in wanted:
            pid = key.split('/', 1)[1]
            originals[pid] = dict(url='https://dblp.org/pid/' + pid,
                                  sha256=hashlib.sha256(body.encode()).hexdigest(),
                                  xml=body, dump=P.DBLP_DUMP_FILE)
            if len(originals) == len(wanted):
                break
    if set(originals) != wanted:
        raise RuntimeError('Missing original DBLP identity records')
    (Path(os.environ['UCSB_RUN_DIR']) / 'original-dblp-identities.json').write_text(
        json.dumps(originals, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
