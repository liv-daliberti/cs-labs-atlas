import sys,json
sys.path.insert(0,'tools'); sys.path.insert(0,'listings/scripts')
import school_web as sw
c=sw.con('whu')
out={}
for host,yr in [('cs.whu.edu.cn/','2021'),('cs.whu.edu.cn/','2019'),('cs.whu.edu.cn/','2020'),('gs.whu.edu.cn/','2021'),('yz.whu.edu.cn/','2021'),('cs.whu.edu.cn/','2022')]:
    rows=sw.cdx_rows(c,host,exact=False,frm=yr,to=yr,collapse='urlkey')
    out[f'{host}{yr}']=rows
    print(host,yr,len(rows),flush=True)
json.dump(out,open('scratch-whu/cdx_round2.json','w'),ensure_ascii=False)
