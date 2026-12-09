"""Retain original person records that match exact declared homepage targets."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

spec = importlib.util.spec_from_file_location('_nanjing_catalog_sources', Path(__file__).with_name('nanjing_sources.py'))
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)
P, ROOT = sources.P, sources.ROOT
from dblp_dump_persons import AUTH, NOTE, URL, records, text  # noqa: E402


def uri(value):
    parsed = urlsplit(value)
    if not parsed.hostname or '.' not in parsed.hostname:
        return None
    return parsed.netloc.lower().removesuffix(':80').removesuffix(':443') + parsed.path.rstrip('/') + ('?' + parsed.query if parsed.query else '')


def main():
    inventory = json.loads((ROOT / 'profile-source-inventory.json').read_text())
    follows = json.loads((ROOT / 'follow-source-proposals.json').read_text())
    targets = [dict(pi=r['pi'], url=r['url'], proof=r['ownership_candidates']) for r in inventory['targets']]
    targets += [dict(pi=r['pi'], url=r['url'], proof=r) for r in follows['proposals'] if r['kind']=='literal_personal_homepage_text']
    wanted = {uri(r['url']) for r in targets} - {None}
    wanted_pids = set()
    names_path = ROOT / 'source-name-candidates.json'
    source_names = json.loads(names_path.read_text())['candidates'] if names_path.exists() else []
    def name_key(value):
        return re.sub(r'[^a-z]', '', re.sub(r'\s+\d{4}$', '', value.casefold()))
    wanted_names = {name_key(row['name']) for row in source_names}
    for page in inventory['pages']:
        for link in page['links']:
            match = re.fullmatch(r'https?://(?:www\.)?dblp\.(?:org|uni-trier\.de)/pid/([\w/-]+?)(?:\.html)?/?', (link['url'] or '').split('#')[0])
            if match:
                wanted_pids.add('https://dblp.org/pid/' + match.group(1).rstrip('/'))
    persons = {}
    note_aff = re.compile(r'<note[^>]*type="affiliation"[^>]*>(.*?)</note>', re.S)
    for typ, key, body in records():
        if typ != 'www' or not key.startswith('homepages/'):
            continue
        urls = [text(u) for u in URL.findall(body)]
        matches = [u for u in urls if uri(u) in wanted]
        pid = 'https://dblp.org/pid/' + key.split('/', 1)[1]
        names = [text(a) for _,a in AUTH.findall(body)]
        if not matches and pid not in wanted_pids and not any(name_key(name) in wanted_names for name in names):
            continue
        persons[pid] = dict(pid=pid, names=[text(a) for _,a in AUTH.findall(body)], urls=urls,
            affiliations=[text(a) for a in note_aff.findall(body)],
            orcid=sorted({m.group(1) for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})',u)] if m}),
            disambiguation=any(t=='disambiguation'for t,_ in NOTE.findall(body)),
            sha256=hashlib.sha256(body.encode()).hexdigest(), xml=body, matching_original_uris=matches)
    suffix = os.environ.get('NJU_SOURCE_ROUND', '')
    assert not suffix or re.fullmatch(r'[a-z0-9-]+', suffix)
    path = ROOT / ('original-person-catalog' + ('-' + suffix if suffix else '') + '.json.gz')
    assert not path.exists(), 'Retain the original catalog on retry; do not overwrite source history'
    with gzip.open(path,'wt') as stream:
        json.dump(dict(status='Unaccepted URI candidate collection; HTTP/HTTPS path variants are query targets, not identity proofs',
                       targets=targets, source_name_candidates=source_names, persons=persons),stream,ensure_ascii=False)
    print(json.dumps(dict(targets=len(targets),distinct_uri_paths=len(wanted),literal_pid_targets=len(wanted_pids),persons=len(persons))))


if __name__=='__main__':
    assert P.CODE.resolve()==(ROOT/'private-nju').resolve()
    main()
