"""Prepare complete guarded temporal postimages from reviewed source facts.

Produces a draft until every residual case and source condition has been reviewed.
Never edits the evidence store, native package, audit draw or audit verdicts.
"""
import collections
import copy
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

import atlas_paths as P
from pihier import students
from schema_check import validate

BASE=P.SCRATCH/'epfl-stage06-20261219'
REPORT=Path.cwd()/'reports/schools/epfl-stage06-20261219'
LEGACY={'academic_adviser','source_advising_context','thesis_adviser'}


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def load(name):return json.loads((BASE/name).read_text())


def page_key(url):
    m=re.search(r'/web/\d{4,14}(?:id_)?/(https?://.*)',url)
    parsed=urlsplit(m[1]if m else url)
    return (parsed.hostname,parsed.path.rstrip('/'),parsed.query)


def point(fact):
    source=fact['source'];url=source.get('capture_url')or source['url']
    return dict(type='researched_membership',years=fact['years'],role=fact['role'],
        years_basis='owned_printed_EPFL_doctoral_alumni_year'if fact['role']=='phd_alumnus'else'owned_current_PhD_section_capture',
        programme_span_not_asserted=True,sources=[dict(url=url,sha256=source['sha256'],quote=q)for q in [fact['quote'],fact['host_quote']]])


def reviewed_episode(case,fact):
    obs=case['source_observations'][fact['source_observation_index']];metadata=obs['capture_metadata'];quotes=obs.get('exact_visible_person_context_quotes')
    if quotes is None and fact['role']=='thesis_adviser' and obs.get('original_person_local_metadata'):
        quotes=[metadata['quote']]  # Independently checked person-local JSON doctoral metadata.
    assert quotes and fact['source_sha256']==obs['sha256']
    years=fact['years'];basis=fact['temporal_basis']
    if basis=='printed_interval'and len(years)==2:
        years=[max(2016,min(years)),min(2026,max(years))]
    else:years=[y for y in years if 2016<=y<=2026]
    if not years:return None
    role=fact['role'];kind='thesis_adviser'if role=='thesis_adviser'else'researched_membership'
    return dict(type=kind,role='phd'if role=='thesis_adviser'else role,years=sorted(set(years)),
        years_basis=basis,source_qualification=fact['qualification'],programme_span_not_asserted=basis!='printed_interval',
        sources=[dict(url=metadata.get('capture_url')or metadata['url'],sha256=obs['sha256'],quote=q)for q in quotes])


def add_unique(relations,relation):
    if relation and digest(relation)not in {digest(x)for x in relations}:relations.append(copy.deepcopy(relation))


def main():
    inv=load('legacy-date-class-inventory.json');probe=load('all-member-preimages-final-repair-inputs-r2.json')
    native=json.loads(P.data('students.json','epfl').read_text())
    synthetic={pi:{r['person']:copy.deepcopy(r)for r in group}for pi,group in native.items()}
    assert students.identity_review(SimpleNamespace(here=Path(P.CODE),school='epfl'),synthetic)==18
    pre={(r['pi'],r['student']):r for r in probe['members']};resolve={}
    for (pi,pid),row in pre.items():
        for identity in [pid,row['pre_correction_member']['person']]+list(row['pre_correction_member'].get('merged')or[]):resolve[pi,identity]=(pi,pid)
    affected={resolve[r['pi'],r['student']]for r in inv['rows']}
    original=collections.defaultdict(list)
    for row in inv['rows']:original[resolve[row['pi'],row['student']]].append(row)
    owned=collections.defaultdict(list)
    for row in inv['rows']:
        target=resolve[row['pi'],row['student']]
        for fact in row['matched_facts']:
            if fact['years']and all(2016<=y<=2026 for y in fact['years']):owned[target].append(fact)
    bridges=json.loads((REPORT/'independent-doctoral-doi-bridge-review.json').read_text())
    for case in bridges['cases']:
        target=resolve[case['pi'],case['student']]
        for chain in case['chains']:
            anchor=next(a for a in chain['verified_original_owned_anchors']if a['kind']=='dated_owned_same_thesis_anchor')
            owned[target].append(dict(name=case['name'],role='phd_alumnus',years=anchor['years'],quote=anchor['quote'],host_quote=anchor['heading'],
                source=dict(url=anchor['source_url'],capture_url=anchor['capture_url'],sha256=anchor['sha256'])))
    reviewed=json.loads((REPORT/'independent-legacy-inventory-review.json').read_text())['later_episode_review']['cases']
    specials=collections.defaultdict(list)
    for case in reviewed:specials[resolve[case['pi'],case['student']]].append(case)
    metadata=collections.defaultdict(list)
    for name in ['proposed-doctoral-thesis-event-facts.json','proposed-marc-thesis-event-facts.json']:
        for fact in load(name)['facts']:
            target=resolve[fact['pi'],fact['student']]
            metadata[target].append({k:v for k,v in fact.items()if k not in ['pi','student','name','author_names','author_SCIPER','capture_receipt']})
    roster=collections.defaultdict(list)
    for fact in load('proposed-reified-roster-facts.json')['facts']:
        roster[resolve[fact['pi'],fact['student']]].extend(fact['episodes'])
    # Extra reviewed facts and explicit scope holds are added only after source review.
    extra_path=BASE/'reviewed-temporal-supplement.json';extra=json.loads(extra_path.read_text())if extra_path.exists()else dict(facts=[],holds=[],replace_pages=[])
    for name in ['lamp-cohort-temporal-supplement.json','mathis-cohort-temporal-supplement.json','candea-cohort-temporal-supplement.json','provenance-cohort-temporal-supplement.json','reviewed-retained-cohort-supplement.json','additional-current-role-supplement.json','brbic-cohort-temporal-supplement.json','degree-label-conflict-supplement.json','v2-exception-edit-supplement.json']:
        rework_path=BASE/name
        if rework_path.exists():
            rework=json.loads(rework_path.read_text())
            for key in ['facts','holds','replace_pages','annotations','remove_source_hashes','remove_relation_hashes','flag_prepared_relation_hashes','edit_prepared_relations']:extra.setdefault(key,[]).extend(rework.get(key,[]))
    for key in ['facts','holds','replace_pages','annotations']:
        affected.update(resolve[item['pi'],item['student']]for item in extra.get(key,[]))
    removed_hashes=collections.defaultdict(set)
    for item in extra.get('remove_source_hashes',[]):removed_hashes[resolve[item['pi'],item['student']]].add(item['sha256'])
    removed_relations=collections.defaultdict(set)
    for item in extra.get('remove_relation_hashes',[]):removed_relations[resolve[item['pi'],item['student']]].add(item['relation_sha256'])
    prepared_flags=collections.defaultdict(set)
    for item in extra.get('flag_prepared_relation_hashes',[]):prepared_flags[resolve[item['pi'],item['student']]].add(item['relation_sha256'])
    prepared_edits=collections.defaultdict(dict)
    for item in extra.get('edit_prepared_relations',[]):
        target=resolve[item['pi'],item['student']]
        assert item['relation_sha256']not in prepared_edits[target]
        prepared_edits[target][item['relation_sha256']]=item['replacement']
    additions=collections.defaultdict(list);holds={};extra_pages=collections.defaultdict(set);annotations=collections.defaultdict(list)
    for fact in extra['facts']:additions[resolve[fact['pi'],fact['student']]].append(fact['relation'])
    for hold in extra['holds']:holds[resolve[hold['pi'],hold['student']]]=hold
    for annotation in extra.get('annotations',[]):annotations[resolve[annotation['pi'],annotation['student']]].append(annotation)
    for item in extra['replace_pages']:extra_pages[resolve[item['pi'],item['student']]].update(page_key(u)for u in item['urls'])
    cases=[];pending=[];withheld=[]
    for target in sorted(affected):
        pi,pid=target;before=pre[target]['pre_correction_member'];native_member=synthetic[pi][pid]
        expected=pre[target]['expected_member_sha256'];assert digest(before)==expected
        facts=owned[target];degree_years={f['years'][0]for f in facts if f['role']=='phd_alumnus'}
        if len(degree_years)>1:
            pending.append(dict(pi=pi,student=pid,name=before['name'],reason='Conflicting owned doctoral anchor years require explicit resolution',years=sorted(degree_years)));continue
        degree_year=next(iter(degree_years))if degree_years else None
        blocked=set(extra_pages[target]);case_holds=[]
        for case in specials[target]:
            blocked.update(page_key(s.get('capture_url')or s['url'])for r in case['before_native_later_episodes']for s in r['sources'])
            case_holds.extend(case['held_or_rejected_claims'])
        relations=[]
        matched_removals=set()
        for relation in native_member['relations']:
            if digest(relation)in removed_relations[target]:
                matched_removals.add(digest(relation));continue
            if relation['type']in LEGACY or not relation['years']:continue
            if any(s['sha256']in removed_hashes[target]for s in relation['sources']):continue
            if any(page_key(s.get('capture_url')or s['url'])in blocked for s in relation['sources']):continue
            add_unique(relations,relation)
        assert matched_removals==removed_relations[target],(target,removed_relations[target]-matched_removals)
        for fact in facts:add_unique(relations,point(fact))
        # Prefer the richest explicit named-author event deterministically, retaining
        # issue year as metadata when an owned doctoral year dates the adviser fact.
        events=collections.defaultdict(list)
        for relation in metadata[target]:events[tuple(relation['years'])].append(relation)
        for candidates in events.values():
            candidates.sort(key=lambda r:(r.get('identity_basis')=='literal_same_SCIPER_author',len(r['sources']),digest(r)),reverse=True)
            relation=copy.deepcopy(candidates[0]);event_year=relation['years'][0]
            if degree_year is not None and event_year>degree_year:
                relation['thesis_issue_year']=event_year;relation['years']=[degree_year]
                relation['years_basis']='owned_printed_doctoral_year_with_explicit_same_thesis_director'
                for fact in facts:
                    if fact['role']=='phd_alumnus':
                        for source in point(fact)['sources']:
                            if source not in relation['sources']:relation['sources'].append(source)
            add_unique(relations,relation)
        for relation in roster[target]:
            if degree_year is not None and relation['role']=='phd'and max(relation['years'])>degree_year:
                withheld.append(dict(pi=pi,student=pid,name=before['name'],relation=relation,reason='Postdegree doctoral label needs source/departure review; do not silently assert continuing PhD'))
                continue
            add_unique(relations,relation)
        for case in specials[target]:
            for fact in case['supported_distinct_observations']:add_unique(relations,reviewed_episode(case,fact))
        for relation in additions[target]:add_unique(relations,relation)
        matched_flags=set()
        for relation in relations:
            fingerprint=digest(relation)
            if fingerprint in prepared_flags[target]:
                matched_flags.add(fingerprint)
                assert relation['role']=='member'
                relation['student_period_unproven']=True
                relation['programme_span_not_asserted']=True
        assert matched_flags==prepared_flags[target],(target,prepared_flags[target]-matched_flags)
        edited=[];matched_edits=set()
        for relation in relations:
            fingerprint=digest(relation)
            if fingerprint in prepared_edits[target]:
                matched_edits.add(fingerprint)
                replacement=prepared_edits[target][fingerprint]
                if replacement is not None:add_unique(edited,replacement)
            else:add_unique(edited,relation)
        assert matched_edits==set(prepared_edits[target]),(target,set(prepared_edits[target])-matched_edits)
        relations=edited
        # Original unplaced observations remain fully conserved in the frozen before
        # package and immutable collection; none becomes unrestricted active years=[].
        if target in holds:
            hold=holds[target]
            if relations:
                pending.append(dict(pi=pi,student=pid,name=before['name'],reason='Proposed hold intersects dated positive episodes; review explicitly',hold=hold));continue
            correction=dict(school='epfl',pi=pi,student=pid,action='drop',expected_member_sha256=expected,reason=hold['reason'],evidence=hold['evidence'])
        elif not relations:
            pending.append(dict(pi=pi,student=pid,name=before['name'],reason='No reviewed dated same-PI episode yet; no automatic exclusion proposed'));continue
        else:
            roles=sorted({r['role']for r in relations if isinstance(r.get('role'),str)and r['role'].strip()})
            assert roles
            correction=dict(school='epfl',pi=pi,student=pid,action='replace_relations',expected_member_sha256=expected,roles=roles,relations=relations,
                reason='Replace inherited capture/aggregate observation dates with source-bound doctoral and lab episodes. Preserve supported historical/later memberships, typed adviser facts and explicit unresolved source claims. Original collection and frozen full before-member remain provenance.',
                evidence=[s for r in relations for s in r['sources']][:4])
        if case_holds:
            correction['reason']+=' Held source claims: '+' '.join(case_holds)
            for reviewed_case in specials[target]:
                for observation in reviewed_case['source_observations']:
                    source=observation['capture_metadata']
                    for quote in observation.get('exact_visible_person_context_quotes')or[source.get('quote','')]:
                        if quote:
                            evidence=dict(url=source.get('capture_url')or source['url'],sha256=observation['sha256'],quote=quote)
                            if evidence not in correction['evidence']:correction['evidence'].append(evidence)
        for annotation in annotations[target]:
            correction['reason']+=' '+annotation['reason_append']
            correction.setdefault('evidence',[]).extend(annotation['evidence'])
            case_holds.append(annotation['reason_append'])
        held_source_events=[event for annotation in annotations[target]for event in annotation.get('held_source_events',[])]
        cases.append(dict(case_id=f'{pi}|{pid}',name=before['name'],correction=correction,pre_correction_member=before,held_source_events=held_source_events,
            previous_native_member=native_member,source_claims_held=case_holds,
            removed_legacy_observations_preserved_in_before=True))
    decisions=[c['correction']for c in cases]
    errors=validate(decisions,json.loads(Path('schemas/student-corrections.schema.json').read_text()));assert not errors,errors[:5]
    assert len({(c['pi'],c['student'])for c in decisions})==len(decisions)
    fixture=BASE/'temporal-proposal-validation';path=P.data_w('student-corrections.json',root=fixture);assert path.resolve().is_relative_to(fixture.resolve())
    existing=json.loads(P.data('student-corrections.json',root=Path.cwd()).read_text());path.write_text(json.dumps(existing+decisions,ensure_ascii=False))
    state=collections.defaultdict(dict)
    for (pi,pid),record in pre.items():state[pi][pid]=copy.deepcopy(record['pre_correction_member'])
    context=SimpleNamespace(here=fixture,school='epfl',n=collections.Counter());students.corrections(context,state)
    assert context.n['student_corrections_replace_relations']==sum(d['action']=='replace_relations'for d in decisions)
    out=REPORT/'proposed-legacy-temporal-repairs.draft.json'
    out.write_text(json.dumps(dict(school='epfl',author='codex-epfl-stage06-20261219',status='draft_source_review_pending_no_scientific_application',
        preimage_probe_sha256=hashlib.sha256((BASE/'all-member-preimages-final-repair-inputs-r2.json').read_bytes()).hexdigest(),
        cases=cases,pending_cases=pending,withheld_postdegree_role_claims=withheld,
        validation=dict(schema_errors=0,unique_targets=True,in_memory_guarded_replacements=context.n['student_corrections_replace_relations'],
                        in_memory_guarded_drops=context.n['student_corrections_drop'],affected_members=len(affected))),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),prepared=len(cases),pending=len(pending),withheld_postdegree_roles=len(withheld),affected_members=len(affected))))


if __name__=='__main__':main()
