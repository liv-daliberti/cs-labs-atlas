"""Read-only primary ownership and literal name checks for one exact work."""
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location("school_web",Path(os.environ["CS_ATLAS_TOOLS"])/"school_web.py")
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
P=W.P;q=P.SCRATCH/"stage5-pku-20261206";r=P.SCRATCH/"stage5-pku-hou-owned-independent-20261206"
p=q/"hou-owned-bmc-exact-work-and-literal-name-proposal.json";sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(p)=="771aaa6009e751b853e5811d7e9dda7eac760816e03ae56a2be7cb79de6fbc9e"
a=json.loads(p.read_text());norm=lambda s:" ".join(s.split());sources={};texts={};soups={}
for e in a["sources"]:
 path=Path(e["path"]);assert sha(path)==e["sha256"];soup=BeautifulSoup(path.read_bytes(),"html.parser");text=soup.get_text(" ",strip=True);assert norm(text)==norm(e["visible_original"])
 sources[e["role"]]=dict(url=e["url"],artifact=str(path),sha256=e["sha256"],bytes=path.stat().st_size);texts[e["role"]]=text;soups[e["role"]]=soup
ai=texts["official_AI_declaration"];owned=texts["declared_owned_SPH_profile"]
assert "侯艳" in ai and "电子邮件：houyan@bjmu.edu.cn" in ai and "https://sph.pku.edu.cn/info/1776/5682.htm" in ai
assert "侯艳 长聘副教授，研究员 houyan@bjmu.edu.cn" in norm(owned)
assert a["owned_citation_quote"] in norm(owned)
bmc=soups["primary_owned_BMC_article"];text=texts["primary_owned_BMC_article"];meta={}
for tag in bmc.find_all("meta"):
 if (tag.get("name") or "").startswith("citation"):meta.setdefault(tag["name"],[]).append(tag.get("content"))
w=a["proposed_work"];assert meta["citation_title"]==[w["title"]] and meta["citation_author"]==w["complete_credited_byline"]==["Jiali Song","Zhiwei Rong","Yan Hou"]
assert meta["citation_doi"]==[w["doi"]]==["10.1186/s12874-026-02827-y"] and meta["citation_publication_date"]==["2026 Mar 23"]
assert w["date"]=="2026-03-23" and w["year"]==2026 and meta["citation_journal_title"]==["BMC Medical Research Methodology"] and meta["citation_volume"]==["26"] and meta["citation_firstpage"]==["97"]
assert bmc.find("p",string="Yan Hou, Email: houyan@bjmu.edu.cn.")
node=bmc.find("span",class_="name western",string="Yan Hou");anchor=node.find_parent("a");card=bmc.find(id=anchor["aria-describedby"]);assert card.find("h3").get_text(" ",strip=True)=="Yan Hou"
unit=w["primary_direct_university_affiliation"];assert unit in card.get_text(" ",strip=True)
assert "✉ Corresponding author." in text and "Yan Hou 1, 3, 4, ✉" in text
assert not bmc.find_all("a",href=lambda x:x and "orcid.org" in x)
raw=w["original_captured_OA_work"];assert raw["title"]==w["title"] and raw["doi"].lower()=="https://doi.org/"+w["doi"] and raw["publication_date"]==w["date"] and [x["author"]["display_name"] for x in raw["authorships"]]==meta["citation_author"]
g=soups["primary_owned_GAMMI_corroboration_only"];gt=texts["primary_owned_GAMMI_corroboration_only"];gm={}
for tag in g.find_all("meta"):
 if (tag.get("name") or "").startswith("citation"):gm.setdefault(tag["name"],[]).append(tag.get("content"))
assert gm["citation_author"]==a["complete_second_primary_byline"] and gm["citation_doi"]==["10.1093/bib/bbag218"] and gm["citation_publication_date"]==["2026 May 11"]
for row in a["actual_literal_primary_contacts"]:
 source=next(e for e in a["sources"] if e["sha256"]==row["source_sha256"]);assert norm(row["quote"]) in norm(texts[source["role"]])
assert "GAMMI:" in owned and "Hou Y *" in owned
out=dict(checked_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),proposal_sha256=sha(p),sources=sources,official_declared_owned_url="https://sph.pku.edu.cn/info/1776/5682.htm",url_declaration_qualification="Printed URL in official original; no clickable href asserted.",owned_exact_citation_quote=a["owned_citation_quote"],primary_author_card=card.get_text(" ",strip=True),literal_primary_contact="Yan Hou, Email: houyan@bjmu.edu.cn.",bmc_metadata=meta,GAMMI_corroboration_metadata=gm,all_four_source_bodies_rehashed=True,no_secondary_ids_approved=True,OA_work_metadata_comparison="Exact title/DOI/date/full3author order only; provider author IDs and observed ORCID explicitly not inherited.")
(r/"exact-primary-checks.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n");print(json.dumps(dict(result="PASS_EXACT_PRIMARY_OWNERSHIP_INTEGRITY",sources=4,article_authors=3,corroboration_authors=8)))
