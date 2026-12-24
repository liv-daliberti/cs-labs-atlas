import csv,json,os
import copy as _copy
import paper_code as PC
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
D=Path(os.environ.get('ATLAS_PROGRESS_OUT_DIR', str(Path(__file__).parent)))
x=json.loads((D/'snapshot.json').read_text())
rows=x['rows']
assert len(rows)==40
visible_schools=set()
website_path=Path(__file__).with_name('website-publication.json')
if website_path.exists():
 website=json.loads(website_path.read_text())
 assert set(website['schools'])=={r['school'] for r in rows}
 visible_schools=set(website.get('visible_schools',website['schools']))
 x['website_publication']=website
 for r in rows:r['published']=r['school'] in visible_schools
 (D/'snapshot.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
onboarding_path=D/'onboarding-snapshot.json'
onboarding=json.loads(onboarding_path.read_text()) if onboarding_path.exists() else None
original_schools={r['school'] for r in rows}
refresh_scope=x.get('refresh_scope') or {}
partial_native=x.get('partial_native_refresh') or {}
refreshed_schools=set(partial_native.get('schools',refresh_scope.get('remeasured_schools',[])))
stage01_only=bool(refresh_scope.get('stage01_rechecked_schools')) and not partial_native
retained_code={}
if refresh_scope.get('all_configured_schools'):
 for row in rows+(onboarding or {}).get('rows',[]):
  if 'paper_code' in row:retained_code[row['school']]=row['paper_code']
if partial_native.get('retain_stage11_observations'):
 prior=json.loads((D/'snapshot-ranked.json').read_text())
 for row in prior['rows']+(prior.get('onboarding') or {}).get('rows',[]):
  if 'paper_code' in row:retained_code[row['school']]=row['paper_code']

def code_progress(school):
 if partial_native.get('retain_stage11_observations'):
  assert school in retained_code,('missing retained stage11 observation',school)
  return _copy.deepcopy(retained_code[school])
 if refresh_scope.get('all_configured_schools') and school in retained_code:
  return _copy.deepcopy(retained_code[school])
 return PC.progress(school)
if onboarding:
 cohort=[r['school'] for r in onboarding['rows']]
 assert len(cohort)==len(set(cohort)) and not original_schools.intersection(cohort)
 assert refreshed_schools.issubset(original_schools | set(cohort)), 'Unknown partial refresh school'
 for r in onboarding['rows']:
  native=r.get('native') or {}
  if native.get('status')=='measured':
   # Historical rows retain their recorded observation and source hashes.
   # A full refresh validates all sources; a partial refresh validates its named schools.
   if not stage01_only and (not refreshed_schools or r['school'] in refreshed_schools):
    for name, signature in native['source_signatures'].items():
     path=Path(native['sources'][name])
     now=[path.stat().st_mtime_ns,path.stat().st_size] if path.is_file() else None
     assert now==signature,(r['school'],'stale native measurement',name)
   rows.append(dict(native,school=r['school'],label=r['label'],gates=r['gates'],published=r['school'] in visible_schools,formal_release_included=False,
                    source_co_reference_unresolved=bool(r.get('scientific_denominator_note'))))
weights={'students':30,'papers':20,'homes_websites':20,'gates':20,'copies':10}

def ranges(nums):
 if not nums:return '—'
 out=[];first=last=nums[0]
 for n in nums[1:]+[None]:
  if n is not None and n==last+1:last=n;continue
  out.append(str(first) if first==last else f'{first}–{last}')
  first=last=n
 return ', '.join(out)

for r in rows:
 score_gates=[g for s,g in r['gates'].items() if 0<=int(s)<10]
 cp=r['copies'];home=None if not r['stage3_total'] else r['stage3_done']/r['stage3_total']
 copy=None if r.get('copy_inventory_status')=='stale' or not cp or cp.get('local_share') is None else cp.get('local',0)/cp['lab_papers'] if cp['lab_papers'] else 0
 components=dict(students=r['student_percent']/100,papers=r['paper_percent']/100,homes_websites=home,gates=sum(g['gate'] in ('pass','waived') for g in score_gates)/10,copies=copy)
 missing=[k for k,v in components.items() if v is None]
 if any(g['gate']=='error' for g in score_gates):missing.append('gate_errors')
 if r['school'] not in original_schools:
  if r['gates'].get('2',{}).get('gate') not in ('pass','waived'):missing.append('census_review')
  if not r.get('native_build_receipt_present'):missing.append('native_build_receipt')
  if r.get('source_co_reference_unresolved'):missing.append('record_co_reference')
 r['score_components']=components
 r['completion_score']=sum(weights[k]*v for k,v in components.items() if v is not None)
 r['unmeasured_components']=missing
 r['score_provisional']=bool(missing)
 r['completion_score_max']=r['completion_score']+sum(weights[k] for k,v in components.items() if v is None)+2*sum(g['gate']=='error' for g in score_gates)
 if any(k in missing for k in ('census_review','native_build_receipt','record_co_reference')):
  r['completion_score_max']=max(r['completion_score_max'],80+20*components['gates']+2*sum(g['gate']=='error' for g in score_gates))
 assert 0<=r['completion_score']<=r['completion_score_max']<=100.0000001
rows.sort(key=lambda r:(-r['completion_score'],-r['score_components']['gates'],-r['student_percent'],-(r['score_components']['homes_websites'] or 0),r['label']))
table=[]
for i,r in enumerate(rows,1):
 r['rank']=i
 gs={s:g for s,g in r['gates'].items() if 0<=int(s)<10};done,total=r['stage3_done'],r['stage3_total'];cp=r['copies']
 passed=ranges([int(s) for s,g in gs.items() if g['gate']=='pass'])
 failing=', '.join(f"{s} ({len(g.get('unwaived_items',g.get('items',[]))):,})" for s,g in gs.items() if g['gate']=='fail') or '—'
 errors=[s for s,g in gs.items() if g['gate']=='error']
 if errors:failing+='; errors: '+ranges(list(map(int,errors)))
 waived=[s for s,g in gs.items() if g['gate']=='waived']
 if waived:failing+='; waived: '+','.join(waived)
 table.append({'#':i,'School':r['label'],'Score':f"{r['completion_score']:.1f}"+('*' if r['score_provisional'] else ''),'PIs':r['pis'],'PIs w/ students':f"{r['student_percent']:.1f}%",'PIs w/ papers':f"{r['paper_percent']:.1f}%",'Lab homes & websites (PIs done)':f'{round(100*done/total)}% ({done}/{total})' if total else 'Error','Copies':f"{round(cp['local_share']*100)}%" if cp and cp.get('local_share') is not None else 'unmeasured','Live':'✅' if r['published'] else '—','Gates passed':passed,'Gates failing (open items)':failing})
 if r.get('copy_inventory_status')=='stale' and table[-1]['Copies']!='unmeasured':table[-1]['Copies']+=' (stale)'
 r['paper_code']=code_progress(r['school'])
 table[-1].update(PC.cells(r['paper_code']))
# Schools without a usable native package retain unknown denominators. Their
# provisional score credits only gates actually passed, using the same weights.
if onboarding:
 measured={r['school'] for r in rows}
 for r in onboarding['rows']:
  if r['school'] in measured:continue
  gs={s:g for s,g in r['gates'].items() if 0<=int(s)<10}
  passed=ranges(sorted(int(stage) for stage,g in gs.items() if g['gate']=='pass'))
  failed=', '.join(f"{stage} ({len(g.get('unwaived_items',g.get('items',[]))):,})" for stage,g in gs.items() if g['gate']=='fail')
  missing_stages=[stage for stage in range(10) if str(stage) not in gs]
  unrun=(ranges(missing_stages)+' not run') if missing_stages else ''
  errors=[stage for stage,g in gs.items() if g['gate']=='error']
  if errors:failed+=('; ' if failed else '')+'errors: '+', '.join(errors)
  gate_share=sum(g['gate'] in ('pass','waived') for g in gs.values())/10
  r['completion_score']=weights['gates']*gate_share
  r['completion_score_max']=r['completion_score']+80+2*(len(missing_stages)+len(errors))
  r['score_provisional']=True
  r['unmeasured_components']=['students','papers','homes_websites','copies']
  r['score_components']=dict(students=None,papers=None,homes_websites=None,gates=gate_share,copies=None)
  table.append({'#':'—','School':r['label'],'Score':f"{r['completion_score']:.1f}*",'PIs':'—','PIs w/ students':'—','PIs w/ papers':'—','Lab homes & websites (PIs done)':'—','Copies':'—','Live':'✅' if r['school'] in visible_schools else '—','Gates passed':passed,'Gates failing (open items)':'; '.join(value for value in [failed,unrun] if value) or '—'})
  r['paper_code']=code_progress(r['school'])
  table[-1].update(PC.cells(r['paper_code']))
 x['onboarding']=onboarding
# Expose source presence and historical completeness independently for every row.
by_label={r['label']:r for r in rows}
if onboarding:
 by_label.update({r['label']:r for r in onboarding['rows']})
for cell in table:
 r=by_label[cell['School']]
 coverage=r.get('roster_coverage') or r['gates'].get('1',{})
 cell['Stage 0']=r['gates'].get('0',{}).get('gate','not run')
 cell['Stage 1']=r['gates'].get('1',{}).get('gate','not run')
 cell['Roster years open / partial']=(f"{coverage['roster_years_open']} / {coverage['roster_years_partial']}"
                                      if 'roster_years_open' in coverage else 'unmeasured')
x['rows']=rows
x['ranking_formula']={'weights_percent':weights,'formula':'30*student_fraction +20*paper_fraction +20*home_website_fraction +20*(resolved_gates_0_to_9/10) +10*local_copy_fraction','gates_resolved':'pass or valid owner-approved waiver','missing_policy':'Unavailable components receive no verified completion credit. Their factual columns remain Error/unmeasured. Provisional scores are marked with an asterisk; upper bound is retained per row.','tie_break':'Unrounded score, then resolved-gate share, student share, home/website share, school label.'}
x.pop('score_note',None)
(D/'snapshot-ranked.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
with (D/'table.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n');w.writeheader();w.writerows(table)
lines=['| '+' | '.join(table[0])+' |','| '+' | '.join(['---']*len(table[0]))+' |']+['| '+' | '.join(map(str,r.values()))+' |' for r in table]
(D/'table.txt').write_text('\n'.join(lines)+'\n')
live_note=(f"Live means provisionally visible on {website['public_url']} (verified baseline `{website['publication']}`; all schools retained in this refresh). Formal research-release inclusion is recorded separately in snapshot-ranked.json." if x.get('website_publication') else f"Live indicates formal research release inclusion in `{x['release']}`.")
scope=x.get('refresh_scope') or {}
if partial_native:
 measurement_note=(f"Partial native refresh {partial_native['at_utc']}: {', '.join(partial_native['schools'])}. "
                   f"{partial_native['note']} Measurement code: `{partial_native['code_commit']}`. {live_note}")
 if x.get('stage01_checkpoint'):
  measurement_note+=f" The all-school Stage 0/1 checkpoint remains dated {x['stage01_checkpoint']['at_utc']}."
elif stage01_only:
 checkpoint=x['stage01_checkpoint']
 measurement_note=(f"Stages 0 and 1 and historical roster coverage rechecked for all {len(scope['stage01_rechecked_schools'])} schools "
                   f"at {checkpoint['at_utc']}, using code `{checkpoint['code_commit']}`. "
                   "Scientific counts and stages 2–9 retain their individual earlier measurement times and source snapshots. "
                   f"{live_note}")
elif scope.get('remeasured_schools'):
 measurement_note=(f"Partial update {x['generated_at_eastern']}. Newly measured: {', '.join(scope['remeasured_schools'])}. "
                   f"Other rows retain their earlier individual measurement times and source snapshots. Updated-row code: `{x['main_commit']}`. {live_note}")
elif x.get('measurement_runs') and x.get('final_gates_code_commit'):
 started_eastern=datetime.fromisoformat(x['started_at_utc']).astimezone(ZoneInfo('America/New_York')).isoformat(timespec='seconds')
 measurement_note=(f"All 40 schools remeasured {started_eastern} through {x['generated_at_eastern']}. "
                   f"Final gate checks use `{x['final_gates_code_commit']}`; individual measurement times and code pins are retained in snapshot-ranked.json. {live_note}")
else:
 measurement_note=f"Measured {x['started_at_utc']} through {x['generated_at_eastern']}. Code: `{x['main_commit']}`. {live_note}"
if onboarding:
 measurement_note+=f" Tracking also includes {len(onboarding['rows'])} additional schools, checked {onboarding['generated_at_eastern']}; available native packages use the same measurements and ranking as the original 40; schools awaiting a usable package follow them with unknown denominators."
intro=['# All-school progress refresh','',measurement_note,'']
if x.get('stage01_summary'):
 summary=x['stage01_summary']['first100']
 intro += [f"Original first 100 schools: **stage 0 {summary['stage0_pass']}/100; stage 1 {summary['stage1_pass']}/100; full historical roster coverage {summary['historical_complete']}/100 schools**. "
           f"There are **{summary['incomplete_department_years']:,} incomplete department-years**. Stage 1 tests roster-source presence; its pass does not certify complete historical coverage. "
           "Open and partial years remain visible separately for each school. This refresh includes every configured school; additional schools are outside the original-100 subtotal.",'']
 labels={r['school']:r['label'] for r in rows}
 if onboarding:labels.update({r['school']:r['label'] for r in onboarding['rows']})
 intro += ['Remaining stage 0 failures (original 100): '+(', '.join(labels[key] for key in summary['stage0_failing']) or 'none')+'. '
           'Remaining stage 1 failures (original 100): '+(', '.join(labels[key] for key in summary['stage1_failing']) or 'none')+'.','']
 all_summary=x['stage01_summary'].get('all_configured')
 if all_summary:
  intro += [f"Across **all {all_summary['schools']} configured schools**: **stage 0 {all_summary['stage0_pass']}/{all_summary['schools']}; "
            f"stage 1 {all_summary['stage1_pass']}/{all_summary['schools']}; {all_summary['incomplete_department_years']:,} incomplete department-years**. "
            "Historical totals include both open and partial years.",'']
intro+=['Stage 11 tracks code discovery for every unique paper, with per-lab detail in each school’s `reports/STAGE-11.md`. Code searched counts evidenced found, not-found and not-applicable outcomes; blocked searches and unreviewed candidate links remain open. Code found counts papers with a confirmed repository or code archive on GitHub or another host. These columns have their own measurement times in snapshot-ranked.json and do not change the stages 0–9 score. Unmeasured/stale means refresh with `atlas paper-code status SCHOOL --write`. See [the collection process](../../../docs/PAPER-CODE.md).','']
intro += ['## Stage 12 — AI disclosure review (required; backfill in progress)', '', "For every unique paper for which we hold full text, record the paper's AI disclosure statement or an explicit **no AI disclosure statement found in the reviewed full text**. This includes statements declaring no AI use. A missing statement does not establish that AI was not used. This step is required for existing copies and every newly acquired full paper; the full-corpus backfill is **in progress**. [Per-paper results and coverage](../../../../reports/papers/ai-disclosure-20261213/INDEX.md) retain measured counts and unresolved reviews.", '', '- [ ] **Backfill every existing full paper.** Review the entire paper, including acknowledgments, declarations, footnotes and appendices. Search for AI-use wording (for example, generative AI, ChatGPT, GPT, LLM, artificial intelligence, writing assistance and named tools), then inspect the surrounding text and declaration sections. Mentions of AI as the research subject or in references do not by themselves constitute disclosure.', '- [ ] **Save one result per paper and reviewed full-text version.** Record the stable paper ID, source URL/local file, file hash/version, review date and reviewer. Use `statement_found` with the complete verbatim statement(s) and page/section location; use `no_statement_found` only after reviewing readable, complete full text. Keep explicit non-use declarations verbatim. Preserve separate results when held versions differ.', '- [ ] **Keep unresolved papers open.** Use `pending` for unchecked papers and `blocked` with a reason for unreadable, incomplete or ambiguous material. OCR or inspect the original pages when extraction is inadequate; a failed keyword search or abstract-only record cannot establish absence.', '- [ ] **Reconcile coverage for every school and lab.** Report reviewed / unique papers with full text, plus statement-found, no-statement-found, pending and blocked counts. Count a paper as reviewed only when every held full-text version has a supported terminal result. Completion requires 100% reviewed and zero pending/blocked papers; deduplicate shared papers by stable ID while retaining their lab associations.', '- [ ] **Continue on every full-text update.** Check new papers and new/replaced versions as part of full-text ingestion, retain earlier version-specific evidence, and refresh disclosure coverage whenever this table is refreshed. Missing or stale evidence reopens the affected review. Implement the per-paper record and coverage reporting before marking this step done.', '']
copy_note=('Copy observations retain their recorded inventories and dates; a stale inventory earns no current-copy score credit. ' if partial_native else
           'Copy counts retain their individual measurement times; newly measured rows use a fresh native recount of the current unique-paper inventory. ' if scope.get('remeasured_schools') else
           'Copy counts use the native quality and identity checks for each current unique-paper inventory and retain their actual measurement times. ')
notes=['','Score = 30 × student share + 20 × paper share + 20 × resolved home/website share + 20 × resolved gate share + 10 × local-copy share. Shares are fractions from zero to one; gates are stages 0–9.','','Student coverage counts explicit student-role memberships under R-STU-34. Lab homes and websites use the stage-3 process inventory, which can differ from the native PI census; resolved outcomes do not necessarily mean a working lab website. Open school-wide audit findings remain in the gates column.','',copy_note+'Recounting leaves shared catalogs and copy-counter files untouched. Measurement times and source paths are recorded per school in snapshot-ranked.json. A local copy is not by itself a publicly hosted website reader.','','An asterisk marks a provisional score because a measurement or census denominator is unresolved. Missing measurements receive no completion credit.']
if onboarding:
 notes+=['','Onboarding schools with native packages are measured and ranked using the same formula. Their scores remain provisional while census review or a stable native build receipt is missing; counts refer to the current admitted package and can change as the census is resolved. Remaining schools are unranked; their provisional scores credit only verified gates. A dash in scientific coverage means unmeasured; roster observations are not admitted PI counts. Stages without a recorded evaluation remain not run; historical roster gaps remain open even when stage 1 passes. Exact gate results and source receipts are retained in onboarding-snapshot.json.']
 for note in onboarding.get('scientific_denominator_notes',[]):
  notes+=['',note]
if partial_native:
 notes+=['',partial_native['downstream_note']]
(D/'table.md').write_text('\n'.join(intro+lines+notes)+'\n')
validation=dict(rows=len(rows),ranked_by_current_score=True,prior_scores_and_ranks_unused=True,all_pis_counted=True,all_student_percentages_recounted=True,all_rows_stable_during_read=not any(r['inputs_changed_during_read'] for r in rows),package_student_count_disagreements=[r['school'] for r in rows if not r['pis_student_count_agrees']],provisional_scores={r['school']:{'score':r['completion_score'],'maximum':r['completion_score_max'],'unknown':r['unmeasured_components']} for r in rows if r['score_provisional']},gate_errors={r['school']:{s:g['error'] for s,g in r['gates'].items() if g['gate']=='error'} for r in rows if any(g['gate']=='error' for g in r['gates'].values())})
if partial_native:
 validation.update(all_student_percentages_recounted=False,live_native_freshness_scope=sorted(refreshed_schools),
                   newly_measured_schools=sorted(refreshed_schools),other_school_measurements_retained=True,
                   copy_recounted_schools=[],stage11_observations_retained=True,
                   stage01_checkpoint_retained=x.get('stage01_checkpoint'),
                   measurement_note=partial_native['note']+' '+partial_native['downstream_note'])
elif stage01_only:
 validation.update(all_student_percentages_recounted=False,live_native_freshness_scope=[],newly_measured_schools=[],
                   stage01_rechecked_schools=scope['stage01_rechecked_schools'],other_school_measurements_retained=True,
                   measurement_note='Only stages 0 and 1 and historical roster coverage were rechecked; scientific measurements retain their recorded observation times and source receipts.')
elif scope.get('remeasured_schools'):
 validation.update(all_student_percentages_recounted=False,live_native_freshness_scope=sorted(refreshed_schools),newly_measured_schools=scope['remeasured_schools'],other_school_measurements_retained=True,measurement_note='Stable-read flags refer to each row\'s own recorded measurement. Only the named schools were recounted in this partial update.')
if onboarding:
 validation.update(tracked_rows=len(table),measured_rows=len(rows),onboarding_rows=len(onboarding['rows']),onboarding_measured_rows=len(rows)-len(original_schools),onboarding_unknown_denominators=[r['school'] for r in onboarding['rows'] if (r.get('native') or {}).get('status')!='measured'],all_tracked_schools_have_native_packages=len(rows)==len(table))
assert validation['all_rows_stable_during_read']
(D/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n')
print('DONE',json.dumps(validation),flush=True)
