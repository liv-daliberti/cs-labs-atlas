"""Bind whole remaining plain roster blocks; no source verdict transfers."""
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))

SPECS = [
    ('Florent Krzakala', '59001eb2', 'Meet the Team', 'Recent classes', 'All6 current doctoral names match R9. Undated former destination jobs do not type or date an EPFL role; historical source episodes remain independently bound.'),
    ('Ola Svensson', '8399dd7f', 'Current PhD Students', 'Publications', 'All6 current and9 dated past doctoral names match R9. Since dates remain start statements plus actual current observation; no graduation inferred. Explicit coadvisers preserved; no automatic reassignment to another lab.'),
    ('Bernard M. E. Moret', 'b8bdb1ab', 'Past Postdocs', 'Links', 'The page explicitly says it is an unmaintained snapshot at departure from UNM in2006, last updatedApril20,2006. Its Current labels are UNM-career snapshot status, not2026 EPFL. All dated past entries here are before2016. No new EPFL admission or absence inference.'),
    ('Maria Brbic', 'cb20cb07', 'Postdoctoral Researchers', 'BRBIC LAB | EPFL, IC school, INJ building, 1015 Lausanne, Switzerland', 'All5 current doctoral,7masters and5intern names match R9. Current staff/admin remain separate. All undated alumni retain unknown dates; foreign home institutions do not negate positive historical lab hosting or confer EPFL degrees.'),
    ('Ali H. Sayed', '205ba0bc', 'Post-docs & Research staff', 'Copyright © 2026 ASL - Adaptive Systems Laboratory .', 'Complete current, dated doctoral/postdoctoral alumni and Visitors blocks read. Current3doctoral names match R9. Pre-EPFL/UCLA periods are not promoted into EPFL; visitor professors/scientists and bare visitors are not automatically students. Prior separately reviewed ASL episodes/source qualifications remain bound.'),
    ('Wenzel Jakob', 'd6c336ba', 'PhD Students', None, 'Both current doctoral and all3EDIC Fellow names are represented in R9; EDIC fellowship/project labels do not independently establish completed degree or programme span. Full dated alumni roles retained without borrowing research-engineer years into PhD timing.'),
    ('Philippe Schwaller', '1de3ca67', 'Postdoctoral Researchers', None, 'Full current, dated-alumni, thesis/semester-project academic cohorts and aggregate visiting-project blocks read. Current named students and dated thesis/project names already represented in R9.2022–26(20projects) is an aggregate former-project cohort, not each personal visit span; undated visiting/postdoc/intern names stay qualified.2026/27 is the literal academic cohort, not conferral. Explicit foreign-home thesis hosting at EPFL remains positive; no campus relocation inferred for Singapore/industrial cohosts.'),
    ('Haitham Al Hassanieh', '31861578', 'PhD Students', 'Contact', 'All7currentdoctoral,1visitingdoctoral,6masters and complete individually dated alumni/projects/interns read. Reuse unchanged whole R8 SENS source research and admissions, not its recall verdict. Own UIUC/GeorgiaTech degrees and jobs remain distinct from explicit EPFL episodes.'),
    ('Andrés Cristi', '67dda9e5', 'Doctoral Students and Postdocs', 'Google Sites', 'All current and dated doctoral/postdoctoral/masters/intern/visiting/semester project rows read. Prior R8 class repairs preserve actual EPFL hosting separately from future MIT/ETH/Cambridge/ENS destinations and unproved SamuelBoite EPFL scope.'),
    ('Antoine Bosselut', '5927666e', 'Our team', None, 'All11currentdoctoral and1currentresearchintern names represented. Current postdoc/admin remain distinct. All undated alumni, including visiting doctoral and research interns, retain unknown former dates; no capture-year history inferred. Separate direct-unit role audit reconciles Gail/Syrielle institutional slots.'),
    ('Martin Vetterli', '1d7d881a', 'Head of Laboratory', 'About', 'The saved primary visible body has role headings but no named student cards. This is an incomplete visible roster, not a verified zero-person lab or negative evidence. Existing dated/profile/metadata sources remain authoritative in their own scope.'),
    ('Anne-Marie Kermarrec', '7b22ae8a', 'Post-docs', 'About', 'Full65literal dated alumni/project observations parsed in separate frozen SaCS proposal;48new people and2possible-name-variant observations held,15 existing observations protected. No capture-year alumni dating or guessed identity merge.'),
    ('Auke Ijspeert', '77d7dbce', 'BioRob Members', 'About', 'All11currentPhD names represented. CurrentStudents heading has no named entries; undated PastMembers/Visitors are not assigned capture years. Separate current institutional profile SaraMariaSilvaMonteiro proposal remains source-dated. Link to complete past projects is a source lead requiring cached-navigation inventory, not a zero or completeness claim.'),
]


def main():
    inventory_path = BASE / 'plain-student-heading-inventory.r9.v2.json'
    inventory = json.loads(inventory_path.read_text())
    native = R._students('epfl')
    root = BASE / 'remaining-plain-roster-originals-r9'
    root.mkdir(exist_ok=True)
    entries = []
    for pi, prefix, start, stop, qualification in SPECS:
        item = next(x for x in inventory['source_pages'] if pi in x['bound_pis'] and x['source']['sha256'].startswith(prefix))
        source = item['source']
        v = H['original'](source['source_url'], source['sha256'])
        assert v and hashlib.sha256(v['raw']).hexdigest() == source['sha256']
        lines = v['text'].splitlines()
        a = lines.index(start)
        z = lines.index(stop, a + 1) if stop else len(lines)
        block = '\n'.join(lines[a:z])
        assert R.norm_text(block) in R.page_text(v['raw'])
        raw_path = root / (source['sha256'] + '.html')
        if raw_path.exists():
            assert raw_path.read_bytes() == v['raw']
        else:
            raw_path.write_bytes(v['raw'])
        entries.append(dict(pi=pi, source=H['summary'](v), original_path=str(raw_path), original_sha256_verified=True, complete_relevant_block_quote=block, whole_current_and_dated_alumni_blocks_read=True, native_member_count=len(native.get(pi, [])), scope_role_date_and_identity_qualification=qualification, source_research_only=True, no_recall_precision_or_mutation_approval=True))
    output = REPORT / 'r9-remaining-plain-layout-source-sweep.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='source_facts_pending_independent_review_not_an_admission_or_signoff', native_bindings=R.bindings('epfl'), inventory_binding=dict(path=str(inventory_path), sha256=hashlib.sha256(inventory_path.read_bytes()).hexdigest()), complete_source_reads=entries, counts=dict(source_originals=len(entries)), remaining_navigation_lead='BioRob complete past projects link: inspect registered cached navigation before any new capture; preserve refusal/missing originals and do not infer absence.', scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(source_originals=len(entries), sha256=hashlib.sha256(output.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main()
