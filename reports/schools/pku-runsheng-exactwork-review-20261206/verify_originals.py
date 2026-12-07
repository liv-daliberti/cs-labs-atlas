"""Rehash frozen Runsheng sources and extract original exact-work context, isolated."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from bs4 import BeautifulSoup
spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)
root = web.P.SCRATCH / 'stage5-pku-20261206'
out = web.P.SCRATCH / 'stage5-pku-runsheng-independent-20261206'
packet = root / 'runsheng-fusioncell-exact-work-literal-name-proposal.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(packet) == '8b8c2c2e7493115c33b21b2bccdd4e62869ab3c0adaed9b9fc5d984688b1502c'
data = json.loads(packet.read_text())
sources = data['sources'] + [dict(role='independent_named_Chinese_ownership_bridge',url='https://www.ai.pku.edu.cn/info/1137/1229.htm',path=str(root / 'original-sources/731dd3e1dc4584c4a2176a48224ed9a5e96eaf764a1b50f140db9d401c4536a4.raw'),sha256='731dd3e1dc4584c4a2176a48224ed9a5e96eaf764a1b50f140db9d401c4536a4')]
rows = []
for source in sources:
    path = Path(source['path'])
    assert sha(path) == source['sha256']
    view = out / (source['sha256'] + '.txt')
    if path.suffix == '.pdf':
        subprocess.run(['pdftotext','-layout',str(path),str(view)],check=True)
        text = view.read_text()
    else:
        text = BeautifulSoup(path.read_bytes(),'html.parser').get_text(' ',strip=True)
        view.write_text(text)
    row = {k:v for k,v in source.items() if k != 'complete_visible_original'}
    row.update(view=str(view),view_sha256=sha(view))
    rows.append(row)
    if source['role'] == 'primary_exact_original_preprint':
        flat = ' '.join(text.split())
        assert 'Haoyi Zhang 1 Kairong Guo 1 Bojie Zhang 2 Yibo Lin 1 Runsheng Wang 1' in flat
        assert 'School of Integrated Circuits, Peking University, Beijing,' in flat
        assert 'Correspondence to: Yibo Lin' in flat and '<yibolin@pku.edu.cn>' in flat
        assert 'wrs@pku.edu.cn' not in text
        assert '2605.20287v1 [cs.LG] 19 May 2026' in flat and 'Preprint. May 21, 2026.' in flat
    if source['role'] == 'independent_named_Chinese_ownership_bridge':
        assert '王润声' in text and 'wrs@pku.edu.cn' in text and '集成电路学院设计自动化与计算系统系主任' in text
    if source['role'] == 'individually_named_official_english_profile':
        assert 'Runsheng Wang' in text and 'Department School of Integrated Circuits' in text and 'wrs@pku.edu.cn' in text
receipt = dict(packet_sha256=sha(packet),sources=rows,credited_work=data['credited_work'],scope='Mechanical source integrity and literal context checks only; independent judgments in casewise-verdict.json')
(out / 'exact-original-checks.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print('Verified five original source bodies, exact five-person byline and individual affiliation marker.')
