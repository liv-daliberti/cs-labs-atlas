"""Independent original authority and professional email bridge verification."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location("school_web",Path(os.environ["CS_ATLAS_TOOLS"])/"school_web.py")
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
P=W.P
import dblp_dump_persons as D
q=P.SCRATCH/"stage5-pku-20261206";r=P.SCRATCH/"stage5-pku-qitao-independent-20261206"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();packet=q/"qi-tao-primary-email-positive-proposals.json";assert sha(packet)=="259ceb510e49f22759444e71c1d6890682ad462aae72149b8121845e1f409ade"
a=json.loads(packet.read_text());loaded={};out=[];norm=lambda x:" ".join(x.split())
for c in a["cases"]:
 fa=c["full_authority"];dp=Path(fa["path"]);op=Path(fa["original_xml_path"]);assert sha(dp)==fa["sha256"] and sha(op)==fa["original_xml_sha256"]
 if str(dp) not in loaded:
  data=json.loads(gzip.decompress(dp.read_bytes()));original=json.loads(gzip.decompress(op.read_bytes()))
  for category,bodykey in [("persons","raw_person_xml"),("publications","raw_record_xml")]:
   for x in original[category].values():assert hashlib.sha256(x[bodykey].encode()).hexdigest()==x["sha256"]
  loaded[str(dp)]=(data,original)
 data,original=loaded[str(dp)];pid=c["proposed_dblp"];p=data["persons"][pid];assert p==c["selected_complete_person"];xml=original["persons"][pid]["raw_person_xml"];assert [D.text(x) for _,x in D.AUTH.findall(xml)]==p["names"] and [D.text(x) for t,x in D.NOTE.findall(xml) if t=="affiliation"]==p["affiliations"]
 for w in p["pubs"]:
  xml=original["publications"][w["key"]]["raw_record_xml"];t=D.TITLE.search(xml);y=D.YEAR.search(xml);assert w["title"]==(D.text(t.group(1)) if t else "") and w["year"]==(int(y.group(1)) if y else None);assert w["authors"]==[[D.text(x),(D.ORC.search(attr) or [None,None])[1]] for attr,x in D.AUTH.findall(xml)];assert w["dois"]==sorted({D.html.unescape(x).strip().lower() for x in D.DOI.findall(xml)})
 sources=[]
 for e in c["sources"]:
  path=Path(e["path"]);assert sha(path)==e["sha256"];b=path.read_bytes();v=r/(e["sha256"]+".txt")
  if b.startswith(b"%PDF"):
   subprocess.run(["pdftotext","-layout",str(path),str(v)],check=True);text=v.read_text().split("\f")[0];assert c["literal_latin_name"] in text and c["professional_email_primary_form"] in text
  else:text=BeautifulSoup(b,"html.parser").get_text(" ",strip=True);assert c["person"] in text and c["professional_email"] in text
  sources.append(dict(url=e["url"],artifact=str(path),sha256=e["sha256"],view=text))
 for cc in c["all_candidates"]:
  pp=data["persons"][cc["pid"]];assert pp["names"]==cc["names"] and len(pp["pubs"])==cc["pubs"]
 witness=c["exact_original_record_owners"][0]["record"];assert any(w==witness for w in p["pubs"]);owners=[u for u,pp in data["persons"].items() if any(D.base(n)==D.base(c["literal_latin_name"]) for n in pp["names"]) and any(w["key"]==witness["key"] for w in pp["pubs"])];assert owners==[pid]
 grouped=None
 if c["person"]=="陶耀宇":
  group=re.search(r"\{([^}]+)\}@pku\.edu\.cn",sources[1]["view"]);assert group and "taoyaoyutyy" in group.group(1).split(",");grouped=dict(literal=group.group(0),declared_localparts=group.group(1).split(","),target_localpart="taoyaoyutyy",domain="pku.edu.cn",individual_email_is_syntax_expansion_not_contiguous_quote=True)
 out.append(dict(person=c["person"],pid=pid,selected_records=len(p["pubs"]),selected_key_original_hashes={w["key"]:original["publications"][w["key"]]["sha256"] for w in p["pubs"]},selected_metadata={k:v for k,v in p.items() if k!="pubs"},sources=sources,witness=witness,witness_original_sha256=original["publications"][witness["key"]]["sha256"],witness_target_candidate_owners=owners,retained_candidates=c["all_candidates"],grouped_email=grouped))
result=dict(packet_sha256=sha(packet),cases=out,authority_checks=[dict(artifact=k,original_persons=len(v[1]["persons"]),original_publications=len(v[1]["publications"]),all_original_innerhashes_verified=True) for k,v in loaded.items()],selected_record_incidences=sum(c["selected_records"] for c in out),scope="Original integrity and exact professional email bridge only; person-scope verdicts are separate reviewer judgments.")
(r/"exact-primary-checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n");print(json.dumps(dict(result="PASS_ORIGINAL_INTEGRITY",selected_records=result["selected_record_incidences"],primary_originals=4)))
