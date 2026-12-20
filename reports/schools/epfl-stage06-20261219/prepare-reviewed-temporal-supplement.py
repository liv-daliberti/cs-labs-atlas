"""Translate signed source findings into explicit proposed episodes and scoped holds."""
import hashlib
import json
from pathlib import Path

import atlas_paths as P

BASE=P.SCRATCH/'epfl-stage06-20261219';REPORT=Path.cwd()/'reports/schools/epfl-stage06-20261219'
residual_file=REPORT/'independent-residual-date-source-review.json';residual=json.loads(residual_file.read_text())
review=json.loads((REPORT/'independent-legacy-inventory-review.json').read_text())
bridge=json.loads((REPORT/'independent-doctoral-doi-bridge-review.json').read_text())
facts=[];holds=[];replace_pages=[];annotations=[]
receipts={r['sha256']:r for r in residual['source_receipts']}


def source(url,sha,quote):return dict(url=url,sha256=sha,quote=quote)


def add(pi,student,relation):facts.append(dict(pi=pi,student=student,relation=relation))


for case in residual['residual_cases']:
    pi,pid=case['pi'],case['student'];event=case.get('institutional_event_metadata')
    for fact in case['supported_distinct_source_observations']:
        sha=fact['source_sha256'];url=event['source_url']if event and event['source_sha256']==sha else receipts[sha]['url']
        sources=[source(url,sha,fact['quote'])]
        if event and event['source_sha256']==sha:
            sources.extend(source(url,sha,f['href'])for f in event['author_and_adviser_anchor_fields']if f.get('href'))
        if fact.get('heading'):sources.append(source(url,sha,fact['heading']))
        if pi=='Ronan Boulic'and fact['type']=='researched_membership':
            # Same-year named thesis director plus actual current enrolment,
            # rather than inferring enrolment from a publication date.
            sources.append(source(event['source_url'],event['source_sha256'],event['exact_entry_quote']))
        add(pi,pid,dict(type=fact['type'],role=fact['role'],years=fact['years'],sources=sources,
            years_basis=fact['year_kind'],degree_conferral_not_asserted=True,programme_span_not_asserted=True))
    if case['name']in ['Sophie Chavigny','Tzu-Sheng Kuo']:
        short='Sophie Chavigny'if case['name']=='Sophie Chavigny'else'Tzu-Sheng Kuo'
        school=next(f for f in residual['holstein_school_scope_source_facts']if f['name']==short)
        holds.append(dict(pi=pi,student=pid,reason=f"The owned current doctoral list labels {short} as {school['school_as_printed']}; no independently bound EPFL episode is present in this record. Hold this active EPFL PI row for school scope, preserve the original advising observation, and do not assert universal absence or affect another supported episode.",
            evidence=[source('https://people.epfl.ch/ken.holstein?lang=en',school['source_sha256'],school['source_person_local_quote']),
                      source('https://people.epfl.ch/ken.holstein?lang=en',school['source_sha256'],school['heading'])]))
    if case['name']=='Mina Aleksandra Konakovic':
        observation=next(o for o in case['original_source_observations']if o['original_recovered']and any('Mina' in a['literal']for a in o['name_anchors']))
        anchor=next(a for a in observation['name_anchors']if'Mina'in a['literal'])
        holds.append(dict(pi=pi,student=pid,reason='Preserve the positive2016 EPFL doctoral-programme observation and unresolved possible Mina name variant as source evidence. No independently bound dated Mark Pauly episode is established for this record without the unresolved identity. Hold this active PI row; do not assert nonmembership or different people, and leave the separately proven Lukovic2019 Pauly episode unchanged. The current404 profile responses are not the basis of this hold.',
            evidence=[source(observation['url'],observation['sha256'],anchor['literal']),
                      source(observation['url'],observation['sha256'],anchor['previous_heading'])]))

# Current group presence can survive a contested doctoral title without
# supplying a student programme date to downstream linking or current-PhD counts.
current_generic=[('Klim Kireev',2026,'05bd4108'),('Jana Tabea Cslovjecsek',2025,'36e7563b'),
    ('Moritz Andreas Venzin',2025,'36e7563b'),('Lie He',2024,'bb46684e'),
    ('Maksym Andriushchenko',2025,'cc462351'),('Weizhe Liu',2022,'438ac2f1'),
    ('Shaobo Cui',2026,'09fdd6e5'),('Ljubomir Rokvic',2026,'09fdd6e5'),('Zeki Doruk Erden',2026,'09fdd6e5')]
for name,year,prefix in current_generic:
    case=next(c for c in review['later_episode_review']['cases']if c['name']==name)
    observation=next(o for o in case['source_observations']if o['sha256'].startswith(prefix))
    metadata=observation['capture_metadata'];quotes=observation['exact_visible_person_context_quotes']
    add(case['pi'],case['student'],dict(type='researched_membership',role='member',years=[year],student_period_unproven=True,
        years_basis='source_specific_current_group_observation',source_role_label_held=True,
        qualification='The original doctoral label is retained in the verbatim source but does not establish continued enrolment after the separately printed doctoral year. Generic current-group observation only; subject to exact independent stale/departure review.',
        sources=[source(metadata.get('capture_url')or metadata['url'],observation['sha256'],q)for q in quotes]))

# Correctly retain the additional current DCL observation found during source review.
z=bridge['zablotchi_card_review'];print('ZABLOTCHI_FIELDS',list(z))
# The exact person row is separately verified in the signed bridge review.
sha='6f5d9d115a9d1f90db6f35763fe75077a01b4485cda51bf3c102e02eb48aad40'
inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text());row=next(r for r in inv['rows']if r['pi']=='Rachid Guerraoui'and r['name']=='Mihail Igor Zablotchi')
add(row['pi'],row['student'],dict(type='researched_membership',role='member',years=[2021],student_period_unproven=True,
    years_basis='source_specific_current_group_observation',source_role_label_held=True,
    sources=[source('https://web.archive.org/web/20210120042756id_/https://dcl.epfl.ch/site/people',sha,'Zablotchi Mihail Igor Doctoral Assistant +41 21 69 35271 INR326')]))

old_deltas=json.loads((BASE/'postidentity-later-episode-delta.json').read_text())
for delta in residual['postidentity_later_episode_delta']:
    pi,pid=delta['pi'],delta['student'];old=next(d for d in old_deltas if d['pi']==pi and d['student']==pid)
    replace_pages.append(dict(pi=pi,student=pid,urls=[s.get('capture_url')or s['url']for rel in old['later_episodes']for s in rel['sources']]))
    if delta['name']=='Shuqing Teresa Yeo':
        for observation in delta['positive_observations']:
            year=observation['year'];capture=observation['registered_capture'];disputed=year>2023
            relation=dict(type='researched_membership',role='member'if disputed else'phd',years=[year],
                years_basis='source_specific_current_group_observation',sources=[source(capture.get('capture_url')or capture['url'],observation['sha256'],observation['exact_visible_context'])])
            if disputed:relation['student_period_unproven']=True
            add(pi,pid,relation)
    elif delta['name']=='Mahmut Sami Arpa':
        add(pi,pid,dict(type='researched_membership',role='research_staff',years=[2020],years_basis='explicit_staff_end_year',
            source_qualification='The source combines PhD student and postdoc/scientist until November2020; no exact postdoc/scientist transition or2019 staff start is inferred.',
            sources=[source('https://www.epfl.ch/labs/ivrl/people/former-members/',delta['source_sha256'],delta['exact_person_local_quote'])]))
    else:
        conflict=bridge['preserved_manolis_manos_source_conflict'];obs=next(o for o in conflict['original_source_observations']if o['sha256'].startswith('1df755'))
        annotations.append(dict(pi=pi,student=pid,reason_append='Exact institutional/owned doctoral sources print2017 while the lab graduation entry prints2018. Preserve both source-specific events and hold a unique graduation-year resolution; no continuous PhD2017–2018 or later staff2018 is asserted.',
            evidence=[source('https://www.epfl.ch/labs/dias/people/',obs['sha256'],q)for q in obs['exact_visible_person_context_quotes']],
            held_source_events=[dict(kind='lab_graduation_year_as_printed',year=2018,sha256=obs['sha256'])]))

out=BASE/'reviewed-temporal-supplement.json'
out.write_text(json.dumps(dict(status='proposed_exact_postimages_require_review',source_review_sha256=hashlib.sha256(residual_file.read_bytes()).hexdigest(),
    facts=facts,holds=holds,replace_pages=replace_pages,annotations=annotations),indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(output=str(out),proposed_episode_facts=len(facts),proposed_source_scope_holds=len(holds),replaced_source_families=len(replace_pages))))
