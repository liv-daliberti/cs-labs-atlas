"""Prepare nonfiltering, individually researched native-coverage reasons and one finite identity."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path

from bs4 import BeautifulSoup

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P

out = P.SCRATCH / 'whu-stage5-close-20261208'
index = json.loads((out / 'prior-profile-index.json').read_text())
complete = out / 'complete-dblp-32782934'
receipt = json.loads((complete / 'receipt.json').read_text())


def original(name, prefix, quote=None):
    s = next(x for x in index[name] if x['sha256'].startswith(prefix))
    raw = Path(s['source_file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == s['sha256']
    soup = BeautifulSoup(raw, 'html.parser')
    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()
    text = ' '.join(soup.get_text(' ', strip=True).split())
    assert quote is None or quote in text, (name, quote)
    return dict(url=s['url'], sha256=s['sha256'], source_file=s['source_file'],
                quote=quote or text, kind='retained_original_primary_page', original_bytes_rehashed=True)


def pinned(name):
    r = receipt['cases'][name]
    assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest() == r['sha256']
    return dict(kind='complete_pinned_dblp_name_query', path=r['path'], sha256=r['sha256'],
                dump=receipt['dump'], complete_stream_records=receipt['complete_stream_records'],
                candidate_count=r['candidates'], result='All name-query candidates retained, including unrelated heteronym variants and numbered homonyms; none globally inherited by this coverage reason.')


seven = json.loads((out / 'owned-seven-proposals.json').read_text())
reasons = {}
for c in seven['cases']:
    name = c['person']
    reason = c['proposed_nonfiltering_coverage_reason']
    reason['sources_checked'].append(pinned(name))
    reasons[name] = reason
for name, sha in [('郑鹏', '1276b5e19'), ('黄文斌', '6b87d972'), ('刘英', 'b2de11c9'), ('李宗福', '13b40abd')]:
    reasons[name]['sources_checked'].append(original(name, sha))

defs = [
    ('李飞', '31bfd50a4',
     'The named official faculty page identifies this WHU associate professor by kevin.lifei@gmail.com and mobile-network/natural-language interests, but has no owned current publication list or linked CV. His existing reviewed DBLP Fei Li0007 bibliography has two window DOI leads: the 2016 query-reply paper and a 2019 blockchain survey. Neither DOI occurs among the475 retained Fei Li work rows from the complete136646-work school sweep. Those475 rows include other WHU disciplines and are not this individual merely because of their name. The current native package therefore has no materialized eligible work from this bounded source scope. Preserve the source-bound identity and both known DOI leads; do not assert no publications, bind another Fei Li cluster, or change appointment dates.'),
    ('徐佑军', 'a72d1cf8',
     'His actual official individual publication list explicitly owns 时空数据的组织与应用研究 in2017, appearing twice among five entries; the other named publications are2004,2007and2010. His actual Chinese/English homepage identifies Xu Youjun, WHU Computing associate professor. The complete retained school sweep contains no Youjun Xu work row. The full current DBLP84/8577 page also contains chemistry, tunneling and other uncorroborated titles; those cannot replace the finite institution-owned list or make its2017paper absent. Keep the known2017positive and recover its complete native work metadata before admission; this nonfiltering coverage reason does not grant additional identifiers, remove existing bindings, invent a paper or fill appointment gaps.'),
    ('黄竞伟', 'be5231c2',
     'The retained2016 individual faculty source identifies the WHU computing professor, and his existing bilingual2003JOS proof remains the source of the reviewed Jingwei Huang identity. The full pinned base DBLP86/2589 bibliography now contains37window records spanning many uncorroborated topics. Its only DOI overlap with the12 retained Jingwei Huang work rows is2023 Guided Local Feature Matching with Transformer; the target author affiliation there is Huawei Technologies,Wuhan, not WHU. The other name matches do not establish individual ownership for this professor. Retain the existing school-scoped bibliography and identity, and hold unproved cluster additions for exact primary review. This native-coverage limit is not a global publication-absence finding and does not reinterpret a2016printing of an older textbook as a new paper.'),
    ('伍前红', 'cb1da688',
     'Qianhong Wu is a prolific cryptography author, not a no-publications case: the complete pinned source-bound54/7015 record has202window entries. All four retained exact-name/DBLP-DOI work rows identify the target authorship with Beihang University (one also lists CAS laboratories), rather than WHU; their DOIs are10.1109/tc.2016.2560812,10.1007/s10207-016-0339-8,10.1016/j.cose.2021.102558,and10.1109/tdsc.2023.3313799. A WHU institution elsewhere in their coauthor list cannot be lent to this PI. The retained2016WHU profile names him but uses qhwu@xidian.edu.cn; no appointment interval is changed from this mismatch. Preserve the faculty row, reviewed DBLP/ORCID and all existing positive facts, and treat zero currently eligible WHU native works as an individual-affiliation coverage limit only.'),
]
for name, sha, why in defs:
    reasons[name] = dict(code='known_author_native_affiliation_or_metadata_scope_limited', why=why,
                         sources_checked=[original(name, sha), pinned(name)],
                         reviewed_by='codex-stage5-20261208', reviewed_on='2026-12-08')
    overlap = out / (name + '-bound-dblp-native-overlap.json')
    assert overlap.exists()
    reasons[name]['retained_native_overlap'] = dict(path=str(overlap), sha256=hashlib.sha256(overlap.read_bytes()).hexdigest())

name = '王汉飞'
pub = original(name, '29d3a539')
text = pub['quote']
start = text.index('基于LLVM的编译实验课程设计', text.index('No.290'))
end = text.index('基金项目', start)
pub['quote'] = text[start:end].strip()
assert '王汉飞' in pub['quote'] and '1.武汉大学计算机学院' in pub['quote']
faculty = original(name, '8ab601c5')
credit = dict(title='基于LLVM的编译实验课程设计', year=2019, doi='10.16512/j.cnki.jsjjy.2019.02.004',
              **{k: pub[k] for k in ('url', 'sha256', 'source_file', 'quote')}, credited_name_form=name,
              full_credit=['李清安', '袁梦霆', '王汉飞', '吴黎兵', '何炎祥'],
              basis='Finite exact Han-name individual-school primary article credit only; no cluster, alias, appointment or additional native work granted.')
identity = dict(decision='owned_per_work_only', reviewed_by='codex-stage5-20261208', reviewed_on='2026-12-08',
                why='Exact2019primary journal complete byline and sole author institution identify 王汉飞 at WHU Computing; official individual faculty page corroborates that named associate professor. Independent source approval is retained separately. Mixed Hanfei Wang DBLP cluster is not bound.',
                evidence=[pub, faculty])
reasons[name] = dict(code='known_primary_paper_native_metadata_or_appointment_pending',
                     why='The journal primary source explicitly credits 王汉飞 in the2019LLVM curriculum paper with all five authors at WHUComputing. That work is a known positive, not an absence. The2020native Hanfei Wang compilers-teaching paper is an additional positive lead, but its Latin-name provider cluster also mixes other people and is not inherited wholesale. The2019work is not materialized in the retained raw package, and a paper institution is not alone a dated faculty appointment. Retain the finite exact Han-name credit and existing faculty windows; recover exact eligible native metadata and faculty-year proof separately. The2015Nanjing author 王寒非 is a distinct Han spelling and cannot be silently merged.',
                     sources_checked=[pub, faculty, pinned(name)], reviewed_by='codex-stage5-20261208', reviewed_on='2026-12-08')
result = dict(school='whu', proposed_papers_reasons=reasons,
              wang_hanfei_proposed_identity=identity, wang_hanfei_proposed_credited_works=[credit],
              status='REVIEWABLE_PROPOSALS_NOT_APPLIED',
              raw_corpus_scope='Complete retained136646-work school sweep and exact-numbered pinnedDBLP export; unlocated sources may exist.',
              no_global_absence_claim=True, no_filtering_hold_added=True, scientific_inputs_changed=False)
(out / 'coverage-twelve-proposals.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('COVERAGE_TWELVE_PROPOSALS', len(reasons), flush=True)
