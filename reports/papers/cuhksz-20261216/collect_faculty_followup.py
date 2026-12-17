"""Capture actual CV/profile links from already reviewed primary personal pages."""
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import school_config
import school_web


def main():
    run = Path(os.environ['CUHKSZ_RUN_DIR'])
    target = run / 'identity-sources.sqlite'
    read = sqlite3.connect(target.resolve().as_uri() + '?mode=ro', uri=True)
    parents = ['https://sites.google.com/view/jiaqilu', 'https://liyanxie.github.io/',
               'https://lqycrystal.github.io/qingyuli.github.io/',
               'https://mhayashi.info/about.html', 'https://mingyan08.github.io/']
    selected = {}
    for parent in parents:
        row = read.execute('select raw_zlib from live where url=? and status=200', (parent,)).fetchone()
        if not row:
            raise RuntimeError('Reviewed parent is absent: ' + parent)
        soup = BeautifulSoup(zlib.decompress(row[0]), 'html.parser')
        for link in soup.find_all('a', href=True):
            label = link.get_text(' ', strip=True)
            if re.fullmatch(r'CV|downloaded CV|English profile|publications and teaching list|here', label):
                href = urljoin(parent, link['href'])
                if label == 'here' and 'masahito-hayashi-cv.pdf' not in href:
                    continue
                if school_config.host_use('cuhksz', urlsplit(href).hostname) == 'live':
                    selected[href] = dict(parent=parent, label=label)
    read.close()
    school_web.db_path = lambda key: target
    connection = school_web.con('cuhksz')
    receipt = []
    for url, source in sorted(selected.items()):
        value = school_web.live(connection, url)
        row = dict(url=url, **source, status=value[0] if value else None,
                   sha256=value[1] if value else None)
        receipt.append(row)
        print(json.dumps(row), flush=True)
    (run / 'faculty-followup-captures.json').write_text(json.dumps(receipt, indent=1) + '\n')


if __name__ == '__main__':
    main()
