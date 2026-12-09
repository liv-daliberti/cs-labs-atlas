"""Retain two already reviewed finite identities under the current stage-five contract."""
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import census_overrides as CO
from bs4 import BeautifulSoup
import pymupdf

WORKER = 'codex-sjtu-stage5-finish-1208'
NAMES = ('李承璋', '王 东')
branch = Path(__file__).resolve().parents[3]
report = Path(__file__).resolve().parent
out = P.SCRATCH / 'sjtu-stage5-finish-20261208'
out.mkdir(parents=True, exist_ok=True)


def read_original(source):
    path = Path(source['source_file'])
    body = path.read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    assert digest == source['sha256'], path
    if path.suffix == '.pdf':
        document = pymupdf.open(path)
        text = document[0].get_text()
        pages = len(document)
    else:
        text = BeautifulSoup(body, 'html.parser').get_text(' ', strip=True)
        pages = None
    return dict(path=str(path), sha256=digest, url=source['url'], bytes=len(body),
                pages=pages, inspected_physical_pages=[1] if pages else None, text=text)


override_path = P.reviewed_path('census-overrides-school.json', 'sjtu', code=branch)
list_path = P.reviewed_path('pi-publication-lists.json', 'sjtu', code=branch)
overrides = json.loads(override_path.read_text())
lists = json.loads(list_path.read_text())
merged_overrides = CO.section('sjtu')
before = {name: dict(override=merged_overrides[name], local_override=overrides[name],
                    publications=lists[name]) for name in NAMES}
receipts = []
for name in NAMES:
    old = merged_overrides[name]['institutional_publication_identity_review']
    if name == '李承璋':
        originals = [read_original(s) for s in old['alias_evidence']]
        english, chinese = originals
        assert 'Chengzhang Li Associate Professor' in english['text']
        assert 'lichengzhang@sjtu.edu.cn' in english['text']
        assert '李承璋 副教授' in chinese['text']
        assert 'lichengzhang@sjtu.edu.cn' in chinese['text']
        for row in lists[name]:
            assert 'Chengzhang Li' in row['quote']
            assert row['quote'] in chinese['text'], row['title']
        evidence = [dict(url=s['url'], sha256=s['sha256'],
                         quote='Chengzhang Li Associate Professor Email：lichengzhang@sjtu.edu.cn'
                         if s is english else lists[name][0]['quote']) for s in originals]
        why = ('The paired original official faculty cards bind 李承璋 to the literal self-name '
               'Chengzhang Li and the same lichengzhang account. The Chinese card personally '
               'credits all seven existing citations. This formalizes their existing finite '
               'identity review only. Previous non-SJTU employment and the independently '
               'reviewed current-qualifying-work limit remain unchanged; no appointment '
               'interval, new paper, DBLP/ORCID or global OpenAlex identity is inferred.')
    else:
        identity = old['official_identity']
        originals = [read_original(identity[k]) for k in ('english', 'chinese')]
        work = old['primary_publication']
        source_file = (P.SCRATCH / 'sjtu-under5-1119' / 'sources' /
                       (work['sha256'] + '.pdf'))
        primary = read_original(dict(url=work['source'], sha256=work['sha256'],
                                     source_file=str(source_file)))
        originals.append(primary)
        assert 'Dong Wang Associate Professor' in originals[0]['text']
        assert 'wangdong@sjtu.edu.cn' in originals[0]['text']
        assert '王东 副教授' in originals[1]['text']
        assert 'wangdong@sjtu.edu.cn' in originals[1]['text']
        assert 'DONG WANG' in primary['text']
        assert 'wangdong@sjtu.edu.cn' in primary['text']
        assert '10.1145/3351271' in primary['text']
        evidence = [dict(url=originals[0]['url'], sha256=originals[0]['sha256'],
                         quote='Dong Wang Associate Professor Email：wangdong@sjtu.edu.cn'),
                    dict(url=primary['url'], sha256=primary['sha256'],
                         quote=primary['text'][primary['text'].index('∗Dong Wang is the corresponding author.'):
                                               primary['text'].index('Permission to make digital')])]
        why = ('The paired original official faculty cards name 王东 / Dong Wang at the '
               'same wangdong@sjtu.edu.cn account. Physical first page of the original '
               '22-page AdaRF primary PDF names the same corresponding author, exact '
               'email and SJTU affiliation. Only the existing exact 2019 paper is '
               'credited. The known mixed OpenAlex author remains mixed and cannot '
               'anchor other works; no global author identifier or new paper is granted.')
    overrides[name]['source_owned_publication_review'] = dict(
        decision='owned_per_work_only', reviewed_by=WORKER, reviewed_on='2026-12-08',
        why=why, evidence=evidence)
    for row in lists[name]:
        assert not row.get('url') or row['url'] == row['source']
        row['url'] = row['source']
    receipts.append(dict(pi=name, originals=originals, existing_citation_count=len(lists[name]),
                         scope='Existing finite citations only; global identities unchanged'))
override_path.write_text(json.dumps(overrides, indent=1, ensure_ascii=False) + '\n')
list_path.write_text(json.dumps(lists, indent=1, ensure_ascii=False) + '\n')
packet = dict(school='sjtu', worker=WORKER, source_cases=NAMES,
              all_source_cases_researched=True, before=before, originals_read=receipts,
              changed_fields=['source_owned_publication_review', 'existing citations: url=source'],
              canonical_promotion=False, canonical_data_unchanged=True,
              changed_files={str(p.relative_to(branch)): hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in (override_path, list_path)})
(out / 'two-case-source-packet.json').write_text(json.dumps(packet, ensure_ascii=False, indent=2) + '\n')
summary = dict(packet)
summary['originals_read'] = [{**r, 'originals': [{k: v for k, v in s.items() if k != 'text'}
                                              for s in r['originals']]} for r in receipts]
report.mkdir(parents=True, exist_ok=True)
(report / 'two-case-source-receipt.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(changed=list(packet['changed_files']), originals=sum(len(r['originals']) for r in receipts),
                      existing_citations=sum(r['existing_citation_count'] for r in receipts))))
