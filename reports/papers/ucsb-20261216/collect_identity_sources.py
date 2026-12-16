"""Capture identity research sources; this script admits no people or papers."""
import gzip
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
import school_web
import school_config


def main():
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


if __name__ == '__main__':
    main()
