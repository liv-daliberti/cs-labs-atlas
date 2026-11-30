"""Frozen native build with value-equivalent bounded tokenizer caches and stage logs."""
import functools
import gzip
import hashlib
import importlib
import inspect
import json
import os
from pathlib import Path
import sys
import time
import unicodedata
import faulthandler

import atlas_paths as P
from pihier import names

MAX_TOKEN_CACHE = 65536
MAX_CACHED_STRING = 256
ORIGINALS = {name: getattr(names, name) for name in ('toks', 'name_toks')}
CACHES = {}
WRAPPERS = {}
PATCHED_ALIASES = []
STAGE_TIMINGS = []
OUT = (P.school_part('tsinghua', 'tmp') / 's35-wrap-1130').resolve()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def normalizer_signature():
    return dict(unicode_version=unicodedata.unidata_version,
                letters=sorted(names.LETTERS.items()),
                CJK_pattern=names.CJK.pattern, CJK_flags=names.CJK.flags,
                functions={key: hashlib.sha256(inspect.getsource(fn).encode()).hexdigest()
                           for key, fn in ORIGINALS.items()},
                literal_cjk_name=hashlib.sha256(inspect.getsource(names.literal_cjk_name).encode()).hexdigest())


def make_wrapper(original):
    @functools.lru_cache(maxsize=MAX_TOKEN_CACHE)
    def cached(value):
        return tuple(original(value))

    @functools.wraps(original)
    def wrapped(s):
        if type(s) is str and len(s) <= MAX_CACHED_STRING:
            return list(cached(s))
        return original(s)
    return wrapped, cached


def patch_loaded_aliases():
    for module in list(sys.modules.values()):
        if module is None or not getattr(module, '__name__', '').startswith('pihier'):
            continue
        for key, value in list(vars(module).items()):
            for name, original in ORIGINALS.items():
                if value is original:
                    setattr(module, key, WRAPPERS[name])
                    PATCHED_ALIASES.append(module.__name__ + '.' + key)


def actual_names():
    values = set()
    prior = OUT / 'candidate2-native-bfad18e8'
    for source in (prior / 'lab_papers.jsonl.gz', OUT / 'baseline-native/lab_papers.jsonl.gz'):
        with gzip.open(source, 'rt') as stream:
            for line in stream:
                row = json.loads(line)
                for key in ('byline', 'byline_school'):
                    values.update(v for v in row.get(key, []) if type(v) is str)
    for row in json.loads((prior / 'pis.json').read_text()):
        values.update(v for v in row.get('names', []) if type(v) is str)
    for rows in json.loads((prior / 'students.json').read_text()).values():
        for row in rows:
            values.add(row['name'])
            values.update(v for v in row.get('aliases', []) if type(v) is str)
    values.update(['', '吴建平', 'Jianping Wu', 'Wu, Jianping', 'Wu Jian-ping', 'J.P. Wu',
                   'José Núñez', 'Jean-François O’Neill', 'Yi R. FUNG 馮一人', '𠀀孫',
                   '김철수', '山田 太郎', 'A. B. C. Smith (Tsinghua)', 'A\u0301 Bob',
                   'x' * 256, 'x' * 257])
    return sorted(values)


def preflight():
    started = time.monotonic()
    signature = normalizer_signature()
    values = actual_names()
    expected = {name: [fn(value) for value in values] for name, fn in ORIGINALS.items()}
    for name, fn in ORIGINALS.items():
        WRAPPERS[name], CACHES[name] = make_wrapper(fn)
    patch_loaded_aliases()
    for name, fn in WRAPPERS.items():
        assert fn(s='Jianping Wu') == ORIGINALS[name](s='Jianping Wu')
        assert fn(s=None) == ORIGINALS[name](s=None)
        for original_api in (ORIGINALS[name], fn):
            try:
                original_api(value='wrong_keyword')
            except TypeError:
                pass
            else:
                raise AssertionError('Original keyword API was broadened')
        for value, wanted in zip(values, expected[name]):
            first, second = fn(value), fn(value)
            assert first == second == wanted and first is not second, (name, value)
            first.append('__mutation_isolation_probe__')
            assert fn(value) == wanted, (name, value)
        for value in (None, False, True, 0, 1, [], (), {}, b'A B'):
            assert fn(value) == ORIGINALS[name](value), (name, type(value).__name__)
        class Label(str):
            pass
        assert fn(Label('Jianping Wu')) == ORIGINALS[name](Label('Jianping Wu'))
        before = CACHES[name].cache_info()
        fn('x' * 257)
        assert CACHES[name].cache_info() == before
    assert normalizer_signature() == signature
    result = dict(actual_prior_names_and_edges=len(values), output_values_identical=True,
                  fresh_lists_and_mutation_isolation=True, non_string_and_long_fallback=True,
                  cache_maxsize=MAX_TOKEN_CACHE, cached_input_max_length=MAX_CACHED_STRING,
                  normalizer_signature=signature, patched_aliases=PATCHED_ALIASES,
                  elapsed_seconds=time.monotonic() - started, driver_sha256=digest(__file__))
    (OUT / 'successor-tokenizer-preflight.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')
    print('TOKENIZER PREFLIGHT PASS ' + json.dumps({key: result[key] for key in (
        'actual_prior_names_and_edges', 'elapsed_seconds', 'driver_sha256')}), flush=True)
    return result


def timed_stage(module, attribute):
    original = getattr(module, attribute)
    label = module.__name__ + '.' + attribute
    @functools.wraps(original)
    def observed(*args, **kwargs):
        started = time.monotonic()
        print('STAGE START ' + label, flush=True)
        state = 'error'
        try:
            result = original(*args, **kwargs)
            state = 'ok'
            return result
        finally:
            elapsed = time.monotonic() - started
            STAGE_TIMINGS.append(dict(stage=label, state=state, elapsed_seconds=elapsed))
            print(f'STAGE END {label} {state} {elapsed:.3f}s', flush=True)
    setattr(module, attribute, observed)


def main():
    preflight_result = preflight()
    build_module = importlib.import_module('pihier.build')
    patch_loaded_aliases()
    if '--preflight-only' in sys.argv:
        return
    import incremental_build as incremental
    from pihier import common
    for module, methods in [
        ('census', ('load', 'reviewed_inputs', 'pi_records', 'index_pis')),
        ('students', ('gather', 'add_corroborated', 'drop_weak')),
        ('identity', ('anchors', 'hits')),
        ('papers', ('lab_papers',)), ('reviewed_claims', ('apply',)),
        ('retained_dates', ('apply',)), ('links', ('link_students',)),
        ('student_authorship_reviews', ('apply',)), ('member_paper_reviews', ('apply',)),
    ]:
        obj = importlib.import_module('pihier.' + module)
        for method in methods:
            timed_stage(obj, method)
    timed_stage(build_module, 'write')
    baseline = json.loads((OUT / 'baseline-native/manifest.json').read_text())
    for name, record in baseline.items():
        assert digest(record['source']) == record['sha256'], ('canonical changed before build', name)
    original_joint = common.joint_appointments
    expected_joint = original_joint('tsinghua')
    common.joint_appointments = functools.lru_cache(maxsize=None)(original_joint)
    assert common.joint_appointments('tsinghua') == expected_joint
    before = incremental.inputs('tsinghua')
    started = time.monotonic()
    faulthandler.enable()
    print("DIAGNOSTIC ONLY: nonterminating traceback every600s; faulthandler 'Timeout' headers do not stop this job", flush=True)
    faulthandler.dump_traceback_later(600, repeat=True, exit=False)
    result = incremental.run_school('tsinghua', build_module.build, force=True)
    faulthandler.cancel_dump_traceback_later()
    assert incremental.inputs('tsinghua') == before
    assert original_joint('tsinghua') == expected_joint == common.joint_appointments('tsinghua')
    assert normalizer_signature() == preflight_result['normalizer_signature']
    for name, record in baseline.items():
        assert digest(record['source']) == record['sha256'], ('canonical changed during build', name)
    code = json.loads(P.data('report.json', 'tsinghua').read_text())['provenance']['code']
    assert code['commit'] == os.environ['CS_ATLAS_SNAPSHOT_COMMIT'] and code.get('snapshot') and not code['dirty'], code
    receipt = dict(school='tsinghua', worker='codex-tsinghua35-wrap-1130', source_commit=code['commit'],
                   actual_snapshot_code_provenance=code, result=result,
                   elapsed_seconds=time.monotonic() - started, input_hashes_unchanged=True,
                   canonical_baseline_unchanged=True, pure_joint_lookup_memoization_equivalent=True,
                   tokenizer_preflight=preflight_result,
                   tokenizer_cache_stats={name: fn.cache_info()._asdict() for name, fn in CACHES.items()},
                   stage_timings=STAGE_TIMINGS, driver_sha256=digest(__file__),
                   inputs=before, outputs=incremental.output_hashes(P.data('pis.json', 'tsinghua').parent))
    (OUT / 'final-native-build-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + '\n')
    print('FINAL NATIVE RECEIPT ' + json.dumps({key: value for key, value in receipt.items()
                                              if key not in ('inputs', 'tokenizer_preflight')}), flush=True)


if __name__ == '__main__':
    main()
