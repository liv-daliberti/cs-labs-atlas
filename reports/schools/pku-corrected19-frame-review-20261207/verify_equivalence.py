"""Exact current source-frame comparison; unchanged scientific judgments have explicit provenance."""
import copy
import hashlib
import json
from pathlib import Path

r = Path('/n/fs/resemble/homogenizing-science/scratch/stage5-pku-corrected19-independent-20261207')
prior = Path('/n/fs/resemble/homogenizing-science/scratch/stage5-pku-combined-successor-independent-20261207')
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
expected = {'frozen-draw.json': 'aaae6cd78a947db102a6ce3956f82e1b72463bc876a08e41cbff87a32cdea6c3',
            'frozen-cases.json': '3a886795116fbaf83c57a7e608cd6617a9f0d81ec688632f4e2ecc01ed970954',
            'draw-receipt.json': 'ef2a5fa2a6dbfc8739b33383ab36aa566882397000ab8eb9ed6cd4ad8d509fd1'}
for name, h in expected.items():
    assert sha(r / name) == h
assert (r / 'frozen-cases.json').read_bytes() == (prior / 'frozen-cases.json').read_bytes()
current, old = read(r / 'draw-receipt.json'), read(prior / 'draw-receipt.json')
assert current['source_commit'] == 'afbea4c099e94b8664ba199189141caac30ab545'
assert current['code_review_versions'] == old['code_review_versions']
assert set(current['source_files']) == set(old['source_files'])
changed = [name for name, h in current['source_files'].items() if old['source_files'][name] != h]
assert set(changed) == {'hierarchy/pku/reviewed/audit-identity.json', 'hierarchy/pku/reviewed/lab-coverage-reasons.json'}
for name, h in current['source_files'].items():
    assert sha(r / 'overlay' / name) == h
name = 'hierarchy/pku/reviewed/lab-coverage-reasons.json'
before, after = read(prior / 'overlay' / name), read(r / 'overlay' / name)
normal = copy.deepcopy(before)
for person in ['陈立军', '迟惠生']:
    assert 'sources_checked' not in normal[person]['papers']
    assert len(normal[person]['papers']['sources']) == 4
    normal[person]['papers']['sources_checked'] = copy.deepcopy(normal[person]['papers']['sources'])
assert after == normal, 'Unexpected scientific or application change beyond exact two fields'
cases = read(r / 'frozen-cases.json')
old_draw, draw = read(prior / 'frozen-draw.json'), read(r / 'frozen-draw.json')
for field in ['population', 'sample', 'seed', 'sample_hash']:
    assert draw[field] == old_draw[field]
assert len(cases) == 19 and not {'陈立军', '迟惠生'} & {x['person'] for x in cases}
index = read(prior / 'fresh-original-rehash.json')
assert len(index['originals']) == 60
checked = []
for h, entry in index['originals'].items():
    assert sha(Path(entry['artifact'])) == h
    assert sha(Path(entry['view'])) == entry['view_sha256']
    checked.append(dict(artifact=entry['artifact'], current_sha256=h, prior_original_byte_identical=True))
(r / 'fresh-original-rehash.json').write_bytes((prior / 'fresh-original-rehash.json').read_bytes())
old_quotes = read(prior / 'current104-quote-read-index.json')
assert len(old_quotes) == sum(len(x['credited_works']) for x in cases) == 104
by_person = {x['person']: x for x in cases}
for row in old_quotes:
    w = by_person[row['person']]['credited_works'][row['index']]
    assert [w['quote'], w['title'], w['sha256']] == [row['full_recorded_quote'], row['title'], row['sha256']]
(r / 'prior104-quote-read-index.json').write_bytes((prior / 'current104-quote-read-index.json').read_bytes())
result = dict(source_commit=current['source_commit'], frozen_frame_sha256=expected,
              prior_audit_sha256=sha(prior / 'signed-audit-identity.json'),
              current_case_packet_byte_identical=True, complete_current_population_facts_byte_identical=True,
              all_104_credit_entries_and_full_quotes_identical=True,
              prior104_read_index_sha256=sha(prior / 'current104-quote-read-index.json'),
              all60_originals_freshly_rehashed=checked, source_files_changed=changed,
              exact_application_delta='Only Chen/Chi papers.sources_checked = deepcopy(existing papers.sources); all prior fields preserved.',
              unchanged_judgment_provenance='Scientific judgments from actual19 primary review d86c35d6… are explicitly reused only after complete case/quote/source-byte equivalence. Old signature archived; current frame requires separate stock reproduction and new signature.',
              scientific_and_canonical_writes=[])
(r / 'verified-current-frame-equivalence.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('Verified exact two-field application delta; complete19 cases/facts,104quotes and60original hashes unchanged.')
