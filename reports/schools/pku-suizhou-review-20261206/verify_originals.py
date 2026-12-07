"""Read-only original authority and full credited owned-title verification."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unicodedata
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location("school_web",Path(os.environ["CS_ATLAS_TOOLS"])/"school_web.py")
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
P=W.P
import dblp_dump_persons as D
q=P.SCRATCH/"stage5-pku-20261206";r=P.SCRATCH/"stage5-pku-suizhou-independent-20261206";packet=q/"yaosui-zhouhuang-owned-two-title-primary-proposals.json";sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(packet)=="7274cb5f10de8b4d3406ec568b555b93439d6955c137fd034bde545c6cfed84f";a=json.loads(packet.read_text())
def norm(t):return "".join(c for c in unicodedata.normalize("NFKD",t).lower() if c.isalnum())
space=lambda t:" ".join(t.split());rows=[];authorities=[]
for c in a["cases"]:
 fa=c["full_authority"];dp=Path(fa["path"]);op=Path(fa["original_xml_path"]);assert sha(dp)==fa["sha256"] and sha(op)==fa["original_xml_sha256"];data=json.loads(gzip.decompress(dp.read_bytes()));raw=json.loads(gzip.decompress(op.read_bytes()))
 for category,bodykey in [("persons","raw_person_xml"),("publications","raw_record_xml")]:
  for e in raw[category].values():assert hashlib.sha256(e[bodykey].encode()).hexdigest()==e["sha256"]
 pid=c["proposed_dblp"];p=data["persons"][pid];assert p==c["complete_selected_person"];xml=raw["persons"][pid]["raw_person_xml"];assert [D.text(x) for _,x in D.AUTH.findall(xml)]==p["names"]
 for w in p["pubs"]:
  xml=raw["publications"][w["key"]]["raw_record_xml"];t=D.TITLE.search(xml);y=D.YEAR.search(xml);assert w["title"]==(D.text(t.group(1)) if t else "") and w["year"]==(int(y.group(1)) if y else None);assert w["authors"]==[[D.text(x),(D.ORC.search(attr) or [None,None])[1]] for attr,x in D.AUTH.findall(xml)];assert w["dois"]==sorted({D.html.unescape(x).strip().lower() for x in D.DOI.findall(xml)})
 sources=[]
 for e in c["sources"]:
  path=Path(e["path"]);assert sha(path)==e["sha256"];soup=BeautifulSoup(path.read_bytes(),"html.parser");text=soup.get_text(" ",strip=True);sources.append(dict(role=e["role"],url=e["url"],artifact=str(path),sha256=e["sha256"],text=text))
 email="suiyao@hsc.pku.edu.cn" if c["person"]=="隋尧" else "huangzhou@pku.edu.cn"
 assert all(email in e["text"] for e in sources);assert c["literal_latin_name"] in sources[0]["text"];assert c["person"] in sources[1]["text"]
 text=sources[1 if c["person"]=="隋尧" else 0]["text"];witnesses=[]
 for w in c["credited_two_original_research_title_witnesses"]:
  assert any(x==w for x in p["pubs"]) and norm(w["title"]) in norm(text)
  soup=BeautifulSoup(Path(sources[1 if c["person"]=="隋尧" else 0]["artifact"]).read_bytes(),"html.parser")
  # SESS's original numbered citations are separated by br, not p/li.
  for br in soup.find_all("br"):br.replace_with("\n")
  blocks=[x.get_text(" ",strip=True) for x in soup.find_all(["p","li"])]+soup.get_text(" ",strip=False).split("\n")
  candidates=[space(x) for x in blocks if norm(w["title"]) in norm(x) and c["literal_latin_name"] in x];assert candidates
  quote=min(candidates,key=len);assert c["literal_latin_name"] in quote
  owners=[u for u,pp in data["persons"].items() if any(D.base(n)==D.base(c["literal_latin_name"]) for n in pp["names"]) and any(x["key"]==w["key"] for x in pp["pubs"])];assert owners==[pid]
  witnesses.append(dict(work=w,literal_credited_citation=quote,original_XML_sha256=raw["publications"][w["key"]]["sha256"],target_candidate_owners=owners))
 for cc in c["all_same_name_candidates"]:
  pp=data["persons"][cc["pid"]];assert len(pp["pubs"])==cc["pubs"] and pp["names"]==cc["names"]
 rows.append(dict(person=c["person"],pid=pid,literal_name=c["literal_latin_name"],shared_professional_email=email,selected_records=len(p["pubs"]),selected_metadata={k:v for k,v in p.items() if k!="pubs"},selected_key_original_hashes={w["key"]:raw["publications"][w["key"]]["sha256"] for w in p["pubs"]},sources=sources,witnesses=witnesses,candidates=c["all_same_name_candidates"]))
 authorities.append(dict(derived=fa["path"],derived_sha256=fa["sha256"],original=fa["original_xml_path"],original_sha256=fa["original_xml_sha256"],original_persons=len(raw["persons"]),original_publications=len(raw["publications"]),all_innerhashes_verified=True))
result=dict(packet_sha256=sha(packet),cases=rows,authorities=authorities,selected_record_incidences=sum(x["selected_records"] for x in rows),scope="Original integrity and four exact credited-title witnesses only; person verdicts separately authored by independent reviewer.")
(r/"exact-original-checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n");print(json.dumps(dict(selected_records=result["selected_record_incidences"],primary_originals=4,witnesses=4)))
