"""Retain literal professional spellings read on the named faculty's source pages.

These names authorize bibliography candidate collection only. A matching name is
never an accepted identity, affiliation, appointment interval or paper.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re

spec = importlib.util.spec_from_file_location('_source_name_sources', Path(__file__).with_name('nanjing_sources.py'))
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)
ROOT = sources.ROOT

NAMES = {
    '张建兵': 'JianBing Zhang', '刘峰': 'Liu Feng', '刘嘉': 'Jia Liu',
    '梁红瑾': 'Hongjin Liang', '姚鹏晖': 'Penghui Yao', '吴化尧': 'Huayao Wu',
    '葛存菁': 'Cunjing Ge', '黄棱潇': 'Lingxiao Huang', '王天佐': 'Tian-Zuo Wang',
    '符天凡': 'Tianfan Fu', '宦成颖': 'Chengying Huan', '卓汉逵': 'Hankz Hankui Zhuo',
    '宋宇航': 'Yuhang Song', '张天翼': 'Tianyi Zhang', '刘尚清': 'Shangqing Liu',
    '罗元凯': 'Yuankai Luo', '赖辉源': 'Huiyuan Lai', '赵敏': 'Min Zhao',
    '袁晓彤': 'Xiao-Tong Yuan', '谢晋': 'Jin Xie', '张振宇': 'Zhenyu Zhang',
    '张凯': 'Kai Zhang', '陈硕': 'Shuo Chen', '姚遥': 'Yao Yao', '赵放': 'Fang Zhao',
    '范琦': 'Qi Fan', '徐科': 'Ke Xu', '龙霄潇': 'Xiao-Xiao Long',
    '邴振山': 'Zhenshan Bing', '樊艳波': 'Yanbo Fan', '房钰棋': 'Yuqi FANG',
    '史桀绮': 'Jieqi Shi', '李晓明': 'Xiaoming Li', '廉东泽': 'Dongze Lian',
    '杨林': 'Lin Yang', '傅朝友': 'Chaoyou Fu', '吕月明': 'Yueming Lyu',
    '刘佳恒': 'Jiaheng Liu', '曾哲妮': 'Zheni Zeng', '任宇翔': 'Yuxiang Ren',
    '张震': 'Zhen Zhang', '陈东东': 'Dongdong Chen', '薛浏蒙': 'Liumeng Xue',
    '郭凌冰': 'Lingbing Guo', '安亮': 'Liang An', '俞迪枫': 'Difeng Yu', '白浩然': 'Haoran Bai',
}


def main():
    inventory = json.loads((ROOT / 'profile-source-inventory.json').read_text())
    evidence = []
    for pi, name in NAMES.items():
        matches = []
        pattern = re.compile(re.escape(name), re.I)
        for page in inventory['pages']:
            if page['pi_candidates'] != [pi]:
                continue
            text = Path(page['text_path']).read_text()
            assert hashlib.sha256(text.encode()).hexdigest() == page['text_sha256']
            found = pattern.search(text)
            if not found:
                continue
            # Only the first self-description, not a name buried in a citation.
            if found.start() > 700:
                continue
            matches.append(dict(pi=pi, name=name, literal_name=found.group(),
                source_url=page['url'], sha256=page['sha256'],
                quote=text[max(0,found.start()-40):found.end()+170],
                source_store=page['source'], text_sha256=page['text_sha256']))
        assert matches, ('Manual spelling missing from retained source header', pi, name)
        evidence.extend(matches)
    path = ROOT / 'source-name-candidates.json'
    path.write_text(json.dumps(dict(status='Literal source name query leads; no identity decisions',
        reviewed_by='codex-madison-usc-nanjing-20261209', candidates=evidence),ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(people=len(NAMES), literal_source_headers=len(evidence))))


if __name__ == '__main__':
    main()
