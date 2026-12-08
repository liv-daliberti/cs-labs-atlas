"""Run unchanged native rules, retaining exact source eligibility and fold traces."""
import copy
import hashlib
import inspect
import json
from pathlib import Path
import sys

from pihier import papers
import incremental_build

out = Path(sys.argv[1])
fold_original = papers.fold_books
fold_traces = []
targets = {
    ('Lu Shijian', 'https://openalex.org/W2613030841'),
    ('Lu Shijian', 'https://openalex.org/W2614453579'),
    ('Cai Jianfei', 'https://openalex.org/W3009499121'),
    # Exact current zero-yield candidates: observe their ordinary disposition,
    # without adding identity evidence, changing genre or injecting papers.
    ('Marouane Kessentini', 'https://openalex.org/W2807515619'),
    ('Jordan Boyd-Graber Ying', 'https://openalex.org/W7220408558'),
}
route_trace = dict(targets=sorted(targets), events=[], stages=[],
                   notice='Observed ordinary native calls only. No work, affiliation, identity, date, appointment, counter or decision is injected or replaced.')


def save_routes():
    (out / 'three-work-native-routes.json').write_text(json.dumps(route_trace, ensure_ascii=False, indent=2) + '\n')


def selected(row):
    return (row.get('pi'), row.get('oa')) in targets


def traced_fold(rows, school):
    before = [copy.deepcopy(row) for row in rows if row.get('pi') == 'Lin Feng'
              and row.get('doi') == '10.1007/978-3-319-47629-2_6']
    result = fold_original(rows, school)
    if before:
        fold_traces.append(dict(school=school, eligible_before_fold=before,
            representatives_after_fold=[copy.deepcopy(row) for row in result[0]
                if row.get('pi') == 'Lin Feng' and '10.1007/978-3-319-47629-2_' in (row.get('doi') or '')],
            rule='Existing R-PAP-15/R-PAP-21 book folding; exact source rows observed, never injected.'))
        (out / 'book-fold-preservation.json').write_text(json.dumps(fold_traces, ensure_ascii=False, indent=2) + '\n')
    return result


rows_original = papers.rows_from_hits
source = inspect.getsource(rows_original)
route_trace['rows_from_hits_source'] = source
route_trace['rows_from_hits_source_sha256'] = hashlib.sha256(source.encode()).hexdigest()
source_lines, first_line = inspect.getsourcelines(rows_original)


def traced_rows(ctx):
    route_trace['matched_hits'] = [dict(pi=pi, work=copy.deepcopy(w), authorship=copy.deepcopy(a),
        collection_work=cw, initial_identity=ident, page1=copy.deepcopy(page1),
        anchored_ids=dict(ctx.anchored[pi]), blocked_ids=sorted(ctx.blocked[pi]),
        pi_record=copy.deepcopy(ctx.pid0[pi]))
        for pi, w, a, cw, ident, page1 in ctx.hits if (pi, w['id']) in targets]
    route_trace['matched_hit_count'] = len(route_trace['matched_hits'])
    keep = ['pi', 'cw', 'ident', 'identity', 'via', 'page1', 'date', 'dated_by', 'per', 'lst', 'aid',
            'school_aff', 'weak', 'unaffiliated', 'elsewhere', 'early', 'page1_check']

    def trace(frame, event, arg):
        if frame.f_code is not rows_original.__code__:
            return None
        if event == 'line':
            values = frame.f_locals
            work = values.get('w') or {}
            if (values.get('pi'), work.get('id')) in targets:
                lineno = frame.f_lineno
                route_trace['events'].append(dict(pi=values['pi'], work=work['id'], line=lineno,
                    statement=source_lines[lineno - first_line].strip(),
                    locals=copy.deepcopy({k: values[k] for k in keep if k in values})))
        return trace

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        result = rows_original(ctx)
    finally:
        sys.settrace(previous)
    route_trace['rows_from_hits_admitted'] = [copy.deepcopy(row) for row in result[0] if selected(row)]
    save_routes()
    return result


def stage_wrapper(name, original, tuple_result=False):
    def wrapper(rows, *args, **kwargs):
        before = [copy.deepcopy(row) for row in rows if selected(row)]
        result = original(rows, *args, **kwargs)
        after = result[0] if tuple_result else result
        route_trace['stages'].append(dict(stage=name, before=before,
                                         after=[copy.deepcopy(row) for row in after if selected(row)]))
        save_routes()
        return result
    return wrapper


papers.fold_books = traced_fold
papers.rows_from_hits = traced_rows
papers.drop_namesakes = stage_wrapper('drop_namesakes', papers.drop_namesakes)
papers.drop_not_papers = stage_wrapper('drop_not_papers', papers.drop_not_papers, True)
papers.collapse_eligible_sources = stage_wrapper('collapse_eligible_sources', papers.collapse_eligible_sources)
papers.merge_editions = stage_wrapper('merge_editions', papers.merge_editions)
raise SystemExit(incremental_build.main(['ntu']))
