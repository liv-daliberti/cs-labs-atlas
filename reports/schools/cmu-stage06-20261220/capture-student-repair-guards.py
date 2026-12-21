"""Capture exact before-correction members, without scientific or native writes."""
import copy
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import patch
import atlas_paths as P
from pihier import census, students as S
from pihier.common import Ctx


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


out=Path(os.environ['CMU_REPAIR_GUARDS_OUT'])
assert out.resolve().is_relative_to(P.SCRATCH.resolve()) and not out.exists()
path=P.data('students.json','cmu');native=json.loads(path.read_text()); wanted={(pi,r['person']):r for pi,rows in native.items()for r in rows}
ctx=Ctx('cmu',out=path.parent)
for step in [census.load,census.reviewed_inputs,census.pi_records,census.index_pis]:step(ctx)
original=S.corrections
captured={}
after_prior_hook={}


def before_corrections(context,members):
    for pi,group in members.items():
        for person,row in group.items():
            if (pi,person) in wanted:
                captured[(pi,person)]=copy.deepcopy(row)
    result=original(context,members)
    for pi,group in members.items():
        for person,row in group.items():
            if (pi,person) in wanted:
                after_prior_hook[(pi,person)]=copy.deepcopy(row)
    return result


with patch.object(S,'corrections',before_corrections),patch('requests.sessions.Session.send',side_effect=RuntimeError('Read-only source repair guard capture')):
    S.gather(ctx)
rows=[];missing=[];changes=[]
for (pi,person),native_row in wanted.items():
    raw=captured.get((pi,person));gathered=ctx.stu.get(pi,{}).get(person)
    if raw is None:missing.append(dict(pi=pi,person=person,name=native_row['name']))
    if gathered!=native_row:changes.append(dict(pi=pi,person=person,before_native=native_row,actual_gather=gathered))
    after_hook=after_prior_hook.get((pi,person))
    rows.append(dict(pi=pi,person=person,name=native_row['name'],before_corrections=raw,
                     before_corrections_sha256=digest(raw) if raw is not None else None,
                     after_existing_hook_before_source_resolution=after_hook,
                     after_existing_hook_before_source_resolution_sha256=digest(after_hook) if after_hook is not None else None,
                     after_existing_corrections_and_source_resolution_sha256=digest(gathered) if gathered is not None else None,
                     before_native_sha256=digest(native_row)))
r=dict(school='cmu',native_students_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scientific_inputs_changed=False,native_written=False,
       rows=rows,missing_before_correction_keys=missing,gather_differs_from_native=changes,
       qualification='These are the actual validation-time preimages; source recapture and weak/program annotations happen after the correction hook. No postimage is approved.')
out.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n');print(json.dumps(dict(captured=len(captured),wanted=len(wanted),missing=len(missing),gather_differences=len(changes))))
