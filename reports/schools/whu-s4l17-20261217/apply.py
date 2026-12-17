import json,sqlite3
p='hierarchy/whu/reviewed/census-overrides-school.json'
d=json.load(open(p))
c=sqlite3.connect('/n/fs/resemble/homogenizing-science/schools/whu/raw/school-captures.sqlite')
open49={}
for l in open('scratch-whu/open49.txt'):
    n,ys=l.split(None,1); open49[n]=json.loads(ys)
# 刘华俊 2021 closure (D-0149, gap_year_evidence; his 2019 item already there)
sha,cap=c.execute("select sha256,capture_url from captures where capture_url like '%20210929010939id_%id=303'").fetchone()
g=d['刘华俊']
g['gap_year_evidence'].append({"url":cap,"sha256":sha,"quote":"姓名： 刘华俊 主页： 性别： 男 职称： 副教授 (硕导)","observed":"20210929010939","kind":"profile_capture","proves_years":[2021],"note":"Own faculty page on the school host (teacherinfo.aspx?id=303), archived 2021-09-29, names him 副教授 in 武汉大学计算机学院 计算机科学系; found by the round-2 CDX enumeration of cs.whu.edu.cn 2021 captures (ladder step 1/5, D-0151)."})
g.setdefault('gap_ladder',{})['2021']="closed 2021-12-17: own faculty page teacherinfo.aspx?id=303 archived 2021-09-29 names him 副教授 (kind profile_capture)"
R1_21=("round 1 (Codex 2026-12-11; hierarchy/whu/reports/STAGE-4.md and reports/schools/whu-s4l-resume-20261211/source-attempts.md): "
 "step 1 teacher.aspx prefix CDX for 2021 (job 32838207) returned only the Jan/Apr/Sep 2021 professor-category copies, no 副教授 or all-rank 2021 copy (jobtitle 副教授 CDX 2018-2022 holds only the 2022-03-08 copy); "
 "step 2 2021 college directory discovery (jssy.jsp 教师索引 = AJAX template, zero rows; ID 2076 is the 医学职业技术学院 list, no CS rows), exact 2021 database-course team and official CS news pointer queries zero hits; "
 "step 3 all 145 retained target-year PDFs hash-checked and read, no dated 2021 faculty list naming this person; step 4 jssy.jsp archived JSON/AJAX holds no records; "
 "per-person: deep step plus retained biography pages carry no career span covering 2021; Common Crawl not requested (halted marker).")
R2_21=("round 2 (claude-whu-s4l-1217 2026-12-17): step 1 Wayback CDX prefix cs.whu.edu.cn/ 2021 (303 captured URLs): no roster or 师资 list beyond the three professor copies; teacherinfo.aspx has 20 captures in 2021, none for this person; "
 "step 2 jiaoshi_list.aspx?category_id=57 (2021-05-12) is the 兼职教授 list, rencai_list.aspx?category_id=112 (2021-01-28) is a news-style list, neither names this person; gs.whu.edu.cn 2021 CDX (428 URLs): 导师队伍 index dsdw.htm (2021-01-17) holds three policy documents and no name list; yz.whu.edu.cn 2021 CDX returned 0 rows; "
 "step 3 no dated catalog or annual report found in the CS or graduate-school 2021 CDX listings; step 4 no JSON endpoint captured in 2021; "
 "own pages: scan of 319 stored pages finds no career span covering 2021 for this person; live cs.whu.edu.cn robots answer is 403, so no live fetch; "
 "enumerated but not read: 121 cs.whu.edu.cn news_show.aspx captures of 2021 and 70 gs.whu.edu.cn attachment downloads (Wayback slot ~2 min per capture).")
R1_19=("round 1 (Codex 2026-12-11): step 1 teacher.aspx copies of 2019: Mar/May professor tables, Dec 2019 CS department table (read), default Dec 2019 template (zero rows), jobtitle 副教授/讲师/助教 CDX held no 2019 copy; "
 "step 2 plus/list.php?tid=36 legacy list and jiaoshi_list category 56 (302, empty); step 3 retained PDFs read, none a 2019 faculty list naming this person; step 4 no archived JSON; per-person: deep plus retained biographies, no span covering 2019.")
R2_19=("round 2 (claude-whu-s4l-1217 2026-12-17): step 1 Wayback CDX prefix cs.whu.edu.cn/ 2019 (369 URLs): teacherinfo.aspx has 4 captures in 2019 (ids 194, 206, 226, 303), none for this person; no other roster page; "
 "step 2 jiaoshi_list 57 is the adjunct-professor list; step 3 no 2019 catalog or annual report listed in the CDX; step 4 none; own pages: no stored page carries a span covering 2019; "
 "enumerated but not read: 116 cs.whu.edu.cn news_show.aspx captures of 2019.")
sns=[]
for n,ys in open49.items():
    if n=='刘华俊': continue
    g=d[n]; gl=g.setdefault('gap_ladder',{})
    for y in ys:
        gl[str(y)]=[R1_19,R2_19] if y==2019 else ([R1_21,R2_21] if y==2021 else ["year "+str(y)+": listed-year gap, round 1 only (Codex phase lists); not searched in round 2"])
    sy=[y for y in ys if y in (2019,2021)]
    if sy:
        g['searched_no_source']={"years":sy,"rounds":2,"decision":"D-0191","note":"Two ladder rounds (Codex 2026-12-11; claude-whu-s4l-1217 2026-12-17) found no dated source naming this person with a professor rank for these years; each round's steps are in gap_ladder. Papers of these years are not admitted. Enumerated-but-unread kinds (2019/2021 cs.whu.edu.cn news_show captures, gs.whu.edu.cn attachments) are listed in gap_ladder: owner may reverse."}
        sns.append(n)
json.dump(d,open(p,'w'),ensure_ascii=False,indent=1); open(p,'a').write('\n')
print(len(sns),[n for n in open49 if n not in sns])
