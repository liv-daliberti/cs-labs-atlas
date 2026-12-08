"""Freeze seven individually read owned-publication identity proposals; no source decisions are applied."""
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
definitions = [
    ('高辉', '8e15f7edced4b6371cc7c4e90f8302046d50bd257c94362ca07d1dbc01dee146',
     '基于以太网的大批量实时数据采集系统', 2001, '1、高辉：基于以太网的大批量实时数据采集系统，《微机发展》2001-1',
     'The individually named 2016 faculty biography credits this exact 2001 work and seven other papers dated 2000–2006, plus 2003/2006 books. The 22 retained Latin-name work leads include medical and biological authors and have no established individual bridge to this hardware-teaching faculty member born in 1955. The seven DBLP name-query records are discovery candidates, not an owned current bibliography. This bounded evidence supplies an older per-work identity, not an eligible 2016–2026 raw record or a universal absence claim.'),
    ('夏启明', 'a465b9342a708bd7a76811a162520879009f8bd05d1afe532871a85952e9fbae',
     'XML API-Based Test Framework of Extension Interface Using Software Mutation Analysis for Component', 2009,
     'XML API-Based Test Framework of Extension Interface Using Software Mutation Analysis for Component',
     'The named faculty page records this 2009 first-author paper and other 2009/2010 papers. It also lists contributions to two 2016 national software-quality standards; those standards are acknowledged, not silently dated as new research papers. The three retained Qiming Xia work leads are 2025 LiDAR papers whose identity is not tied to this 1965-born software-testing faculty member. Retain the owned older work and standards as evidence while holding unproved current bylines; the native zero does not establish no publications worldwide.'),
    ('郑鹏', 'a2914bad703d090caad962231a8993243313a0a07398aa2f19f7e67b13a120ef',
     'A Fast Shot Transition Detecting Algorithm on MPEG Sequences', 2003,
     'A Fast Shot Transition Detecting Algorithm on MPEG Sequences，Wuhan University Journal of Natural Science，2003年第2期。',
     'The named computing faculty page owns this 2003 paper and other 2000–2005 work. The dated Donghu institutional biography additionally credits his 2021 operating-systems textbook; its existence is explicitly retained and not described as absent. Native raw Peng Zheng candidates with WHU affiliations include pharmacology and environment authors, with no individual bridge to the 1965-born operating-systems/video researcher. Current owned textbook metadata and appointment eligibility require exact per-work materialization; this coverage reason neither suppresses that work nor globally binds a common-name cluster.'),
    ('黄文斌', '6894e1ee4219ca20d01fe579a5221ffa9cdd665b5a37737f82200eb0498f26b1',
     '中间类在MIS开发中的应用', 2001,
     '黄文斌 中间类在MIS开发中的应用. 武汉大学学报. 工学版. 34 (1671-8844). 2001.',
     'His official individual publication page credits one 2001 MIS paper; the English faculty profile independently identifies the retired computing associate professor born in October 1964. A retained 2017 WLAN paper with WHU Computer School affiliation is a genuine unresolved positive lead. Its provider author ID also has a later Nanjing affiliation, so it cannot be globally assigned on Wenbin Huang alone. Keep that paper pending individual primary authorship corroboration, with no no_identity/no_papers filtering hold and no assertion that the PI lacks current publications.'),
    ('刘英', 'c34e9de674232bd4a3261f3316d2089f032f79da5df7f0ad1d51c6df3e2a8cef',
     '多媒体技术与虚拟现实', 2021, '刘英，武汉大学计算机学院副教授，博士学位。',
     'The publisher explicitly owns a 2021-04 book, ISBN9787307221062, and individually identifies Liu Ying as a WHU Computing associate professor. The 2024 printing and URL path do not change that publication year. The existing reviewed 2021 appointment gap is retained, not filled from the publication; that gap and absent native per-work materialization leave zero eligible native works. Hundreds of Latin-name records cannot be inherited from this finite Han-name book credit. Known publication is preserved, with no global absence or no_identity claim.'),
    ('李宗福', '5d3884d672f555ab33c82cc9b60cb1bc773e4cee0bc23dc46ef51f72eb3adf1f',
     '基于Hadoop与机器学习的舆情分析与应用', 2020,
     '1、基于Hadoop与机器学习的舆情分析与应用，计算机应用研究，2020，第一；',
     'The dated 2020-05-19 institutional biography explicitly identifies WHU computing teacher Li Zongfu and individually credits this 2020 first-author paper plus the 2019 IDC paper. These are known publications, not an absence. The retained native sweep has no Zongfu Li record, while the two DBLP Zong-Fu Li candidates are 2019 antenna/filter works without an identity bridge. Keep the owned 2020 credit and recover exact primary metadata rather than assign the namesake bibliography; no appointment period or native paper is invented.'),
    ('蒋晶珏', '6ccdf5923bf0b0ae8d8127365c18e83c54060b7ea3d30fc758cd618cb28827c6',
     'Data Segmentation for Geometric Feature Extraction from Lidar Point Clouds', 2005,
     'Jingjue Jiang, Zuxun Zhang, Ying Ming.Data Segmentation for Geometric Feature Extraction from Lidar Point Clouds.',
     'The named official faculty page credits eight 2002–2008 papers with full Jingjue Jiang bylines. Two exact long titles and complete bylines match pinned DBLP91/5718, whose complete three-record bibliography has no 2016–2026 authored paper (its 2012 record is edited workshop proceedings). The 2022 data-structures study-guide byline also names 蒋晶珏, but its retained individual WHU author biography identifies another coauthor; no school appointment is borrowed. Preserve that positive book lead and older owned identity, with current exact-work school/appointment admission pending, not a claim of no research worldwide.'),
]

cases = []
for name, sha, title, year, quote, why in definitions:
    entry = next(x for x in index[name] if x['sha256'] == sha)
    raw = Path(entry['source_file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha
    soup = BeautifulSoup(raw, 'html.parser')
    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()
    text = ' '.join(soup.get_text(' ', strip=True).split())
    assert quote in text, (name, quote)
    assert title.lower() in text.lower()
    evidence = dict(url=entry['url'], sha256=sha, source_file=entry['source_file'], quote=quote,
                    original_bytes_rehashed=True, result='Individually read named primary faculty publication list or individual primary-publisher author biography.')
    # Keep current source uncertainty visible rather than asserting a filtered
    # no-identity/no-publications hold for a person with an owned publication.
    credit = dict(title=title, year=year, **{k: evidence[k] for k in ('url', 'sha256', 'source_file', 'quote')},
                  credited_name_form=name, basis='Exact individually owned publication credit only; no global author identifier or work admission.')
    cases.append(dict(person=name, proposed_identity=dict(decision='owned_per_work_only', reviewed_by='codex-stage5-20261208',
                      reviewed_on='2026-12-08', evidence=[evidence], why='Named individual primary source owns the exact credited work; this identity grants no additional work, author ID, alias or faculty interval.'),
                      proposed_credited_works=[credit], proposed_nonfiltering_coverage_reason=dict(code='owned_work_native_metadata_or_identity_scope_limited',
                      why=why, sources_checked=[evidence], reviewed_by='codex-stage5-20261208', reviewed_on='2026-12-08'),
                      status='SOURCE_PROPOSAL_PENDING_INDEPENDENT_REVIEW_NOT_APPLIED'))
receipt = dict(school='whu', worker='codex-stage5-20261208', cases=cases,
               native_papers_added=0, global_ids_added=0, scientific_inputs_changed=False,
               limitations='Coverage reasons require their second independently read source and current work-lead assessment before application; proposals are not gate results.')
(out / 'owned-seven-proposals.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('OWNED_SEVEN_PROPOSALS_WRITTEN', len(cases), flush=True)
