import sys
sys.path.insert(0,'tools'); sys.path.insert(0,'listings/scripts')
import school_web as sw
c=sw.con('whu')
for ts,u in [('20210929010939','http://cs.whu.edu.cn/teacherinfo.aspx?id=303'),
             ('20210512172247','http://cs.whu.edu.cn/jiaoshi_list.aspx?category_id=57'),
             ('20210117162226','http://gs.whu.edu.cn/xwgz/dsdw.htm'),
             ('20210128100912','http://cs.whu.edu.cn/rencai_list.aspx?category_id=112')]:
    cap,st,sha,b=sw.capture(c,ts,u,u,'whu-ladder-1217')
    print(st,sha and sha[:10],cap,sw.flat(b)[:300],flush=True)
