"""Writes handcheck.csv: the 80 papers read by hand (40 used to tune the score rule, 40 fresh), with my label 'own code?' and the rule's choice."""
import csv, json, sqlite3
D = '/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/codedeps/'
S1 = json.load(open(D + 'handcheck_sample.json'))
own1 = {i for i in range(40) if i not in (19, 27, 30, 31, 34)}
S2 = json.load(open(D + 'handcheck_sample2.json'))
N2 = {0, 2, 8, 9, 17, 23, 27}
db = sqlite3.connect(D + 'repos.sqlite')
rows, st = [], {}
for name, ks, is_own in (('tuning', [k for _, k in S1], lambda i: i in own1), ('fresh', S2, lambda i: i not in N2)):
    tp = fp = fn = tn = 0
    for i, k in enumerate(ks):
        c = db.execute('select owner, repo, score from own where k=? order by chosen desc, score desc limit 1', (k,)).fetchone()
        ch = db.execute('select 1 from own where k=? and chosen=1', (k,)).fetchone() is not None
        t = is_own(i)
        tp += ch and t; fp += ch and not t; fn += (not ch) and t; tn += (not ch) and not t
        rows.append(dict(sample=name, k=k, top_candidate=f'{c[0]}/{c[1]}', score=c[2], rule_chosen=int(ch), hand_label_own_code=int(t)))
    st[name] = dict(n=len(ks), tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn), precision=tp / max(tp + fp, 1), recall=tp / max(tp + fn, 1))
with open(D + 'handcheck.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
json.dump(st, open(D + 'handcheck_stats.json', 'w'), indent=1)
print(st)
