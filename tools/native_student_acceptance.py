"""Independent native-membership acceptance when there are no LP additions.

The work ledger is an audit output. It never admits students, modifies an LP
file, rebuilds source evidence, or replaces the separate final precision audit.
"""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import re
from urllib.parse import urlsplit

import atlas_paths as P

NAME = 'native-student-acceptance.json'
KIND = 'native_membership'
SCHOOLS = frozenset(('epfl', 'cmu', 'princeton', 'stanford', 'berkeley', 'oxford', 'mit', 'uwashington', 'jhu', 'cambridge'))
LIMIT = 20


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def read(path, default=None):
    path = Path(path)
    return json.loads(path.read_text()) if path.exists() else default


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ledger_path(school):
    return Path(P.data(NAME, school))


def no_lp_additions(school):
    doc = read(P.data('labpage-additions.json', school))
    if doc is not None and (not isinstance(doc, dict) or not isinstance(doc.get('students'), list)):
        raise ValueError('Malformed LP additions; native acceptance cannot displace them')
    if doc and doc['students']:
        raise ValueError('Nonempty LP student additions require their own LP acceptance')


def population(school):
    """Read actual native bytes only; never call a source producer."""
    paths = {name: Path(P.data(name, school)) for name in ('students.json', 'pis.json')}
    raw = {name: path.read_bytes() for name, path in paths.items()}
    binds = {name: hashlib.sha256(body).hexdigest() for name, body in raw.items()}
    students, pis = (json.loads(raw[name]) for name in ('students.json', 'pis.json'))
    if not isinstance(students, dict) or not isinstance(pis, list):
        raise ValueError('Native students and PI populations have invalid shapes')
    by_pi = {}
    for pi in pis:
        if not isinstance(pi, dict) or not pi.get('pi') or pi['pi'] in by_pi:
            raise ValueError('Native PI identifiers must be nonempty and unique')
        by_pi[pi['pi']] = pi
    rows = {}
    for pi, members in students.items():
        if pi not in by_pi or not isinstance(members, list):
            raise ValueError('Native membership has an unknown PI or invalid member list')
        for member in members:
            if not isinstance(member, dict) or not member.get('name') or not member.get('person'):
                raise ValueError('Native members require their actual name and person identifier')
            key = pi + ' | ' + member['person']
            if key in rows:
                raise ValueError('Duplicate native student/lab identifier')
            rows[key] = dict(pi=pi, member=member, PI=by_pi[pi])
    if not rows:
        raise ValueError('No native members to accept')
    if any(path.read_bytes() != raw[name] for name, path in paths.items()):
        raise ValueError('Native files changed during the read')
    return binds, rows


def execution_certificate(directory, state):
    """Preserve actual local completion proof or the historical exact Slurm result."""
    import school_closeout as C
    if state.get('producer', {}).get('kind') == 'local':
        completion = C.local_terminal(directory, state, lifecycle=True)
        attempt = Path(state['local_attempt'])
        receipts = {name: C.fingerprint(attempt / name) for name in
                    ('started.json', 'terminal-state.json', 'completed.json')}
        if (completion['returncode'] != 0 or not state.get('ready_for_reviews')
                or state.get('status') not in ('review_ready', 'review_failed', 'ready_for_promotion')
                or state.get('local_completion') != receipts):
            raise ValueError('Native acceptance requires the exact successful certified local worker')
        return dict(local=dict(producer=state['producer'], completion=receipts))
    job = str(state.get('job') or '')
    if not job.isdigit() or state.get('slurm') != [job, 'COMPLETED', '0:0']:
        raise ValueError('Native acceptance requires the exact successful certified Slurm job')
    return dict(job=job, slurm=state['slurm'])


def certified(school, run_dir, binds):
    """Only a normal completed, certified private maintenance producer may draw."""
    import school_closeout as C
    seal = C.validate_seal(school, run_dir)
    state = read(Path(run_dir) / 'state.json')
    if seal.get('through') != 6 or state.get('status') != 'review_ready' or not state.get('ready_for_reviews'):
        raise ValueError('Certify a stages0-6 native producer before acceptance')
    source_prerequisites(state)
    execution = execution_certificate(run_dir, state)
    if C.resume_index(state) != len(state.get('phase_names', C.OUTPUTS)):
        raise ValueError('Certified native outputs changed or are incomplete')
    for name, sha in binds.items():
        artifact = state.get('artifacts', {}).get(name) or {}
        if artifact.get('sha256') != sha or Path(artifact.get('path', '')).resolve() != Path(P.data(name, school)).resolve():
            raise ValueError('Native acceptance does not bind the certified native products')
    return dict(run_dir=str(Path(run_dir).resolve()), inputs_sha256=file_hash(Path(run_dir) / 'inputs.json'),
                code_commit=seal['code_commit'], native=binds, **execution)


def source_prerequisites(state):
    for number in range(6):
        gate = (state.get('gates') or {}).get(str(number)) or {}
        if (gate.get('gate') != 'pass' or type(gate.get('open')) is not int or gate['open'] != 0
                or gate.get('items') != [] or gate.get('unwaived_items') != []
                or gate.get('waived_items') or gate.get('waiver')):
            raise ValueError('Certified native stages0-5 must pass without waivers')


def verify_certificate(school, certificate, binds):
    directory = Path(certificate['run_dir'])
    seal, state = read(directory / 'inputs.json'), read(directory / 'state.json')
    if not seal or not state or file_hash(directory / 'inputs.json') != certificate['inputs_sha256']:
        raise ValueError('Preserved native certificate is missing or changed')
    source_prerequisites(state)
    execution = execution_certificate(directory, state)
    if (seal.get('school') != school or seal.get('through') != 6 or seal.get('code_commit') != certificate['code_commit']
            or any(certificate.get(key) != value for key, value in execution.items())
            or set(certificate) & {'local', 'job', 'slurm'} != set(execution)
            or certificate.get('native') != binds):
        raise ValueError('Native certificate school, job, code or population differs')
    if any((state.get('artifacts', {}).get(name) or {}).get('sha256') != sha for name, sha in binds.items()):
        raise ValueError('Certified native output hashes differ')


def load(school):
    doc = read(ledger_path(school), dict(schema=1, school=school, kind=KIND, events=[]))
    if not isinstance(doc, dict) or type(doc.get('schema')) is not int or (doc.get('schema'), doc.get('school'), doc.get('kind')) != (1, school, KIND):
        raise ValueError('Invalid native acceptance ledger')
    if not isinstance(doc.get('events'), list):
        raise ValueError('Native acceptance events must be a list')
    previous, pending, seen, judged, events_by_sha = None, None, set(), set(), {}
    for event in doc['events']:
        if not isinstance(event, dict) or event.get('event') not in ('draw', 'review', 'rebind'):
            raise ValueError('Invalid native acceptance event')
        number = event.get('round')
        if type(number) is not int or not 1 <= number <= LIMIT or event.get('kind') != KIND:
            raise ValueError('Invalid native acceptance round or kind')
        if event['event'] == 'rebind':
            drawn, judgment = events_by_sha.get(event.get('draw_sha256')), events_by_sha.get(event.get('review_sha256'))
            if (pending is not None or number not in judged or number != max(seen) or not drawn or drawn.get('event') != 'draw'
                    or drawn.get('round') != number or not judgment or judgment.get('event') != 'review' or judgment.get('round') != number
                    or not isinstance(event.get('native_stage6'), dict) or not isinstance(event.get('population_stage6'), dict)):
                raise ValueError('Native rebind must follow the judged latest draw and carry its stage 6 view')
        elif event['event'] == 'draw':
            if pending is not None or number in seen or (seen and number <= max(seen)):
                raise ValueError('Native draw history is repeated or skips an unjudged draw')
            seen.add(number)
            pending = event
        else:
            if pending is None or pending['round'] != number or number in judged:
                raise ValueError('Native judgment history is repeated or has no fixed draw')
            expected = review_result(pending, event['spec'], check_originals=False)
            if event.get('draw_sha256') != pending.get('event_sha256') or any(event.get(k) != v for k, v in expected.items()):
                raise ValueError('Historical native judgment scores or provenance differ')
            judged.add(number)
            pending = None
        payload = {k: v for k, v in event.items() if k != 'event_sha256'}
        if event.get('previous_sha256') != previous or event.get('event_sha256') != digest(payload):
            raise ValueError('Native acceptance history changed')
        previous = event['event_sha256']
        events_by_sha[previous] = event
    return doc


@contextlib.contextmanager
def locked(school):
    path = ledger_path(school)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix('.lock').open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def append(school, doc, event):
    event = dict(event, previous_sha256=doc['events'][-1]['event_sha256'] if doc['events'] else None,
                 written_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    event['event_sha256'] = digest(event)
    doc['events'].append(event)
    path = ledger_path(school)
    temporary = path.with_name(path.name + f'.{os.getpid()}.part')
    with temporary.open('x') as handle:
        json.dump(doc, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    temporary.replace(path)
    return event


def lp_history(school):
    history = read(P.data('labpage-handcheck.json', school), {})
    if not isinstance(history, dict) or not isinstance(history.get('rounds', []), list):
        raise ValueError('Existing LP history has an invalid shape')
    return [r for r in history.get('rounds', []) if r.get('students') is not None]


def lp_rounds(school):
    rounds = [r['round'] for r in lp_history(school)]
    if any(type(n) is not int or n < 1 for n in rounds) or len(set(rounds)) != len(rounds):
        raise ValueError('Existing student round history needs explicit reconciliation')
    return rounds


def total_history(school, pending_lp=None):
    numbers = lp_rounds(school) + [e['round'] for e in load(school)['events'] if e['event'] == 'draw']
    if pending_lp is not None:
        if type(pending_lp) is not int or pending_lp != max(numbers, default=0) + 1:
            raise ValueError('Preserve every student round; LP must use the next unused total round')
        numbers.append(pending_lp)
    if len(set(numbers)) != len(numbers) or len(numbers) > LIMIT or max(numbers, default=0) > LIMIT:
        raise ValueError('Student rounds overlap or exceed the total owner limit')
    return numbers


def draw(school, run_dir, worker):
    if school not in SCHOOLS or not isinstance(worker, str) or not worker.strip():
        raise ValueError('Native acceptance needs an authorized school and named worker')
    import school_closeout as C
    C.private_stage06_outputs(school)
    no_lp_additions(school)
    binds, rows = population(school)
    certificate = certified(school, run_dir, binds)
    with locked(school):
        doc = load(school)
        draws = [e for e in doc['events'] if e['event'] == 'draw']
        reviews = {e['round']: e for e in doc['events'] if e['event'] == 'review'}
        if draws and draws[-1]['round'] not in reviews:
            if draws[-1]['native'] != binds:
                raise ValueError('Preserve the unjudged draw; reconcile its changed native first')
            validate_draw(school, draws[-1], binds, rows)
            return draws[-1]
        pop = {key: digest(value) for key, value in rows.items()}
        if draws and draws[-1]['population'] == pop:
            raise ValueError('A repeat round requires a genuinely changed native population')
        old = lp_rounds(school) + [e['round'] for e in draws]
        if len(set(old)) != len(old) or len(old) >= LIMIT or max(old, default=0) >= LIMIT:
            raise ValueError('Student round history overlaps or has consumed its owner limit')
        number = max(old, default=0) + 1
        seed = digest([school, KIND, number, pop])
        sample = random.Random(seed).sample(sorted(pop), min(30, len(pop)))
        event = dict(event='draw', kind=KIND, round=number, worker=worker.strip(), native=binds,
                     certified_native=certificate, population=pop, seed=seed, sample=sample,
                     prior_lp_history_sha256=digest(lp_history(school)),
                     sample_hash=digest([[key, pop[key]] for key in sample]),
                     facts=[dict(id=key, fingerprint=pop[key], **rows[key]) for key in sample])
        return append(school, doc, event)


def validate_draw(school, drawn, binds, rows):
    if drawn.get('kind') != KIND or drawn.get('native') != binds:
        raise ValueError('Native membership acceptance is stale')
    verify_certificate(school, drawn['certified_native'], binds)
    if drawn.get('prior_lp_history_sha256') != digest(lp_history(school)):
        raise ValueError('Prior student acceptance history changed')
    pop = {key: digest(value) for key, value in rows.items()}
    if drawn.get('population') != pop:
        raise ValueError('Native acceptance population changed')
    seed = digest([school, KIND, drawn['round'], pop])
    sample = random.Random(seed).sample(sorted(pop), min(30, len(pop)))
    expected = [dict(id=key, fingerprint=pop[key], **rows[key]) for key in sample]
    if (drawn.get('seed') != seed or drawn.get('sample') != sample or drawn.get('facts') != expected
            or drawn.get('sample_hash') != digest([[key, pop[key]] for key in sample])):
        raise ValueError('Native acceptance fixed sample or full facts changed')


def stage6_state(school, rows=None):
    """(binds, population) of the stage 6 view (tools/stage6_view.py; owner 2026-12-25: stage 7 must not reopen stage 6): the exact
    students.json, the PI file without its paper-output measures and as-of stamps, and one fingerprint per member row with its PI
    record projected the same way."""
    import stage6_view as V
    if rows is None:
        _, rows = population(school)
    binds = {'students.json': file_hash(P.data('students.json', school)), V.KEY: V.view_sha(P.data('pis.json', school))}
    pop = {key: digest(dict(pi=row['pi'], member=row['member'], PI=V.pi_view(row['PI']))) for key, row in rows.items()}
    return binds, pop


def latest_judged(doc):
    draws = [e for e in doc['events'] if e['event'] == 'draw']
    reviews = [e for e in doc['events'] if e['event'] == 'review']
    if not draws or not reviews or reviews[-1]['round'] != draws[-1]['round']:
        raise ValueError('Native membership acceptance fixed30 has not been independently judged')
    drawn, reviewed = draws[-1], reviews[-1]
    rebinds = [e for e in doc['events'] if e['event'] == 'rebind'
               and e.get('draw_sha256') == drawn['event_sha256'] and e.get('review_sha256') == reviewed['event_sha256']]
    return drawn, reviewed, (rebinds[-1] if rebinds else None)


def validate_rebound(school, drawn, rebound, rows):
    """A judged draw moved to the stage 6 binding: the certificate and history still verify against what was drawn, and the
    current build must equal the stage 6 view recorded when the raw-byte binding last held."""
    if drawn.get('kind') != KIND:
        raise ValueError('Native membership acceptance is stale')
    verify_certificate(school, drawn['certified_native'], drawn['native'])
    if drawn.get('prior_lp_history_sha256') != digest(lp_history(school)):
        raise ValueError('Prior student acceptance history changed')
    binds, pop = stage6_state(school, rows)
    if rebound.get('native_stage6') != binds or rebound.get('population_stage6') != pop:
        raise ValueError('Native acceptance stage 6 view changed (students, PI identities or periods differ from the accepted build)')


def rebind(school, worker):
    """Record the stage 6 view of the accepted build. Allowed only while the judged draw still verifies byte for byte."""
    if school not in SCHOOLS or not isinstance(worker, str) or not worker.strip():
        raise ValueError('Native rebind needs an authorized school and named worker')
    with locked(school):
        doc = load(school)
        drawn, reviewed, rebound = latest_judged(doc)
        binds, rows = population(school)
        if rebound is not None:
            validate_rebound(school, drawn, rebound, rows)
            return rebound, False
        validate_draw(school, drawn, binds, rows)
        expected = review_result(drawn, reviewed['spec'])
        if reviewed.get('draw_sha256') != drawn['event_sha256'] or any(reviewed.get(k) != v for k, v in expected.items()):
            raise ValueError('Native membership acceptance scores or provenance changed')
        if not expected['accepted']:
            raise ValueError('Only an accepted judgment can be rebound')
        binds6, pop6 = stage6_state(school, rows)
        event = append(school, doc, dict(event='rebind', kind=KIND, round=drawn['round'], worker=worker.strip(),
                                         draw_sha256=drawn['event_sha256'], review_sha256=reviewed['event_sha256'],
                                         native_raw=binds, native_stage6=binds6, population_stage6=pop6))
        return event, True


def source_url(value):
    if not isinstance(value, str) or any(ch.isspace() or ord(ch) < 32 for ch in value):
        return False
    try:
        parsed = urlsplit(value)
        return parsed.scheme in ('http', 'https') and bool(parsed.hostname)
    except ValueError:
        return False


def review_result(drawn, spec, *, check_originals=True):
    reviewer, filler = spec.get('reviewer'), spec.get('filled_by')
    if not all(isinstance(x, str) and x.strip() for x in (reviewer, filler)):
        raise ValueError('Actual reviewer and source filler identities are required')
    def norm(value):
        return value.strip().casefold()
    if norm(reviewer) in {norm(drawn['worker']), norm(filler)}:
        raise ValueError('Native membership reviewer must differ from drawer and filler')
    if spec.get('draw_sha256') != drawn['event_sha256'] or spec.get('round') != drawn['round']:
        raise ValueError('Review does not bind the exact original draw and round')
    verdicts, holds = spec.get('verdicts'), spec.get('source_holds')
    if not isinstance(verdicts, list) or [v.get('id') for v in verdicts] != drawn['sample']:
        raise ValueError('Judge every fixed sampled row exactly once in its original order')
    if not isinstance(holds, list) or any(not isinstance(h, str) or not h.strip() for h in holds):
        raise ValueError('Explicit source-hold disposition is required')
    scores = dict(membership=0.0, role_year=0.0)
    weights = dict(pass_=0.0, fail=1.0, doubtful=0.5, hold=0.5)
    row_hold = False
    source_errors = []
    for verdict in verdicts:
        if not isinstance(verdict.get('evidence'), str) or not verdict['evidence'].strip():
            raise ValueError('Each actual source judgment needs its evidence and context')
        for dimension in scores:
            decision = verdict.get(dimension)
            if decision not in ('pass', 'fail', 'doubtful', 'hold'):
                raise ValueError('Use explicit pass, fail, doubtful or hold judgments')
            scores[dimension] += weights['pass_' if decision == 'pass' else decision]
            row_hold |= decision == 'hold'
            if decision == 'fail':
                source_errors.append(dict(id=verdict['id'], dimension=dimension))
        if verdict.get('fixed') not in (None, False):
            raise ValueError('Judge the exact native claim; a repaired claim needs a new certified native')
        originals = verdict.get('originals')
        if not isinstance(originals, list) or (not originals and 'hold' not in (verdict['membership'], verdict['role_year'])):
            raise ValueError('Readable original bindings are required; unavailable sources remain held')
        for original in originals:
            if (not isinstance(original, dict) or not source_url(original.get('url'))
                    or not isinstance(original.get('sha256'), str) or not re.fullmatch('[0-9a-f]{64}', original['sha256'])
                    or not isinstance(original.get('path'), str) or not original['path']):
                raise ValueError('Original source URL, path and SHA256 are required')
            if check_originals and file_hash(original['path']) != original['sha256']:
                raise ValueError('Actual original source bytes are missing or changed')
    count = len(drawn['sample'])
    numeric = scores['membership'] <= count / 20 and scores['role_year'] <= count / 10
    # A numerical pass never certifies an observed incorrect native claim.
    source_pass = not holds and not row_hold and not source_errors
    return dict(reviewer=reviewer.strip(), filled_by=filler.strip(), membership_score=scores['membership'],
                role_year_errors=scores['role_year'], sampled=count, numerical_pass=numeric,
                source_application_approved=source_pass, observed_source_errors=source_errors,
                accepted=numeric and source_pass, result='pass' if numeric and source_pass else ('hold' if numeric else 'fail'))


def record(spec):
    """Normal acceptance recorder's native kind: append, never replace history."""
    school = spec['school']
    if school not in SCHOOLS or spec.get('kind') != KIND:
        raise ValueError('Unsupported native membership acceptance school or kind')
    import school_closeout as C
    C.private_stage06_outputs(school)
    no_lp_additions(school)
    binds, rows = population(school)
    with locked(school):
        doc = load(school)
        draws = [e for e in doc['events'] if e['event'] == 'draw']
        if not draws:
            raise ValueError('Draw the certified native sample before recording it')
        drawn = draws[-1]
        validate_draw(school, drawn, binds, rows)
        C.validate_seal(school, drawn['certified_native']['run_dir'])
        result = review_result(drawn, spec)
        previous = [e for e in doc['events'] if e['event'] == 'review' and e['round'] == drawn['round']]
        if previous:
            if previous[-1].get('spec') != spec:
                raise ValueError('A recorded judgment is immutable; preserve it and repair the source class')
            return previous[-1]
        return append(school, doc, dict(event='review', kind=KIND, round=drawn['round'],
                                       draw_sha256=drawn['event_sha256'], spec=spec, **result))


def findings(school):
    """Read-only gate checks; neither source gathering nor acceptance writes."""
    try:
        if school not in SCHOOLS:
            raise ValueError('Native membership acceptance is not authorized for this school')
        no_lp_additions(school)
        binds, rows = population(school)
        doc = load(school)
        drawn, reviewed, rebound = latest_judged(doc)
        total_history(school)
        if rebound is not None:
            validate_rebound(school, drawn, rebound, rows)
        else:
            validate_draw(school, drawn, binds, rows)
        expected = review_result(drawn, reviewed['spec'])
        if reviewed.get('draw_sha256') != drawn['event_sha256'] or any(reviewed.get(k) != v for k, v in expected.items()):
            raise ValueError('Native membership acceptance scores or provenance changed')
        if not expected['accepted']:
            raise ValueError('Native membership acceptance failed its error bars or retains source-correctness holds')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return ['native-membership students acceptance: ' + str(exc)]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('draw', 'record', 'check', 'rebind'))
    parser.add_argument('school')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--worker')
    parser.add_argument('--spec', type=Path)
    args = parser.parse_args()
    if args.command == 'draw':
        if not args.run_dir or not args.worker:
            parser.error('draw requires the certified --run-dir and actual --worker')
        result = draw(args.school, args.run_dir, args.worker)
    elif args.command == 'record':
        if not args.spec:
            parser.error('record requires the complete independent --spec')
        spec = read(args.spec)
        if spec.get('school') != args.school:
            parser.error('school differs from the review spec')
        result = record(spec)
    elif args.command == 'rebind':
        if not args.worker:
            parser.error('rebind requires the actual --worker')
        event, changed = rebind(args.school, args.worker)
        result = dict(rebound=changed, round=event['round'], native_stage6=event['native_stage6'])
    else:
        result = findings(args.school)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
