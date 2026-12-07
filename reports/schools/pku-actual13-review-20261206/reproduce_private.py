"""Pinned-code actual population reproduction and optional private reviewer record."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
spec=importlib.util.spec_from_file_location("school_web",Path(os.environ["CS_ATLAS_TOOLS"])/"school_web.py")
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
P=W.P
import stage_audit as A
s=Path(os.environ["PKU_REVIEW_SCRATCH"]);read=lambda p:json.loads(p.read_text());draw=read(s/"frozen-draw.json");cases={c["person"]:c for c in read(s/"frozen-cases.json")}
audit=P.data("audit-identity.json","pku");expected=s/"overlay/hierarchy/pku/reviewed/audit-identity.json"
assert audit.resolve()==expected.resolve() and str(audit.resolve()).startswith(str(s.resolve())+"/")
audit=audit.resolve()
assert not audit.is_symlink() and not audit.parent.is_symlink()
pop=A.population("pku","identity");assert set(pop)==set(cases)==set(draw["population"])
for name,(fingerprint,facts) in pop.items():assert [fingerprint,facts]==[cases[name]["fingerprint"],cases[name]["stock_facts"]];assert fingerprint==draw["population"][name]
assert len(pop)==len(draw["sample"])==13 and draw["worker"]=="codex-pku-stage5-20261206"
assert draw["seed"]=="44552ec6b85c" and draw["sample_hash"]=="27376760bef3e636"
assert A.drawn_sample("pku","identity",draw["population"],50,draw["seed"])==draw["sample"]
assert A.sample_hash(draw["sample"],draw["population"])==draw["sample_hash"]
out=dict(population=pop,audit_route=str(audit.resolve()),sample=draw["sample"],sample_hash=draw["sample_hash"],worker=draw["worker"],code_commit=read(s/"draw-receipt.json")["source_commit"])
(s/"reproduced-actual-population.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
if "--record" in sys.argv:
 rows=read(s/"manual-verdicts.json");assert {r["name"] for r in rows}==set(draw["sample"]) and len(rows)==13
 for row in rows:assert row["verdict"]=="pass" and row["fixed"] is False and row["fingerprint"]==draw["population"][row["name"]]
 audit.write_text(json.dumps(draw,ensure_ascii=False,indent=2)+"\n")
 A.record("pku","identity","codex-ucsd-review-20261206",rows)
 signed=read(audit);assert signed["reviewer"]=="codex-ucsd-review-20261206" and len(signed["verdicts"])==13
 assert all(r["reviewed_by"]==signed["reviewer"] for r in signed["verdicts"])
 items,counts=A.findings("pku","identity");assert not items,(items,counts)
 signed.update(source_commit=out["code_commit"],source_draw_sha256=hashlib.sha256((s/"frozen-draw.json").read_bytes()).hexdigest(),audit_record_facilitated_by="codex-ucsd-review-20261206",scientific_source_authored_by_reviewer=False,independence_scope="Actual13per-work source ownership audit only, including exact Hou BMCownedcitation. No calendar/globalID/otherproposal/native/delivery approval. Signed12 remains historical; withdrawn initial12 remains UNJUDGED.")
 audit.write_text(json.dumps(signed,ensure_ascii=False,indent=2)+"\n");(s/"signed-audit-identity.json").write_text(audit.read_text());(s/"stock-findings-after-record.json").write_text(json.dumps(dict(items=items,counts=counts),indent=2)+"\n")
print(json.dumps(dict(population=len(pop),reproduced=True,recorded="--record" in sys.argv,private_audit=str(audit))))
