"""Replay a recovered DBLP claim separately from OpenAlex-only diagnostics.

This read-only diagnostic preserves the failed receipt. It never certifies the
whole native package or changes its sources, audits, or canonical outputs.
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import zlib


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    seal = json.loads((candidate / 'input-seal.json').read_text())
    manifest = json.loads((candidate / 'native-output-manifest.json').read_text())
    tools = Path(os.environ['CS_ATLAS_TOOLS']).resolve()
    repo = Path(os.environ['SNAPSHOT_REPO']).resolve()
    overlay = Path(seal['overlay'])
    os.environ.update(CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
                      CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'),
                      CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
                      CS_ATLAS_CENSUS=str(overlay / 'census'),
                      CS_ATLAS_LISTINGS=str(overlay / 'listings'),
                      CS_ATLAS_PERIODS=str(overlay / 'periods'),
                      CS_ATLAS_CAPTURES=str(overlay / 'captures'))
    controls = {}
    for relative in ('pihier/papers.py', 'pihier/common.py', 'pihier/recovered_dates.py',
                     'pi_fulltext_affiliation.py', 'pihier/periods.py'):
        raw = subprocess.check_output(['git', '-C', str(repo), 'show', seal['code_commit'] + ':tools/' + relative])
        controls[relative] = sha(tools / relative)
        if controls[relative] != hashlib.sha256(raw).hexdigest():
            raise ValueError('Pinned native helper changed: ' + relative)
    spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    import atlas_paths as P
    from pihier import common, papers
    from pihier.names import given, toks
    from pi_fulltext_affiliation import tie

    with gzip.open(manifest['lab_papers.jsonl.gz']['path'], 'rt') as stream:
        native_rows = [json.loads(line) for line in stream if line.strip()]
    native = [row for row in native_rows if row['oa'] == 'https://dblp.org/rec/conf/bmvc/SethuramanS23'
              and row['pi'] == 'Katherine A. Skinner']
    if len(native) != 1:
        raise ValueError('Expected exactly one diagnosed native claim')
    row = native[0]
    person = next(p for p in common.read(Path(manifest['pis.json']['path'])) if p['pi'] == row['pi'])
    path = P.data('dblp-recovered.jsonl.gz', 'michigan', root=overlay)
    original_path = P.data('dblp-recovered.jsonl.gz', 'michigan', root=P.ROOT)
    if sha(path) != seal['canonical_inputs'][str(original_path)]['sha256']:
        raise ValueError('Recovered source differs from the consumed native source')
    recovered = [x for x in papers.recovered_source(common.Ctx('michigan', here=overlay), 'dblp')
                 if x['pi'] == row['pi'] and x['dblp_key'] == 'conf/bmvc/SethuramanS23']
    if len(recovered) != 1:
        raise ValueError('Expected one exact retained recovery')
    source = recovered[0]
    ctx = common.Ctx('michigan', here=overlay)
    ctx.pis, ctx.pid0 = [person], {person['pi']: person}
    collection = common.read(P.data('collection.json.gz', 'michigan', root=overlay))
    ctx.cwork = common.collection_work_matcher(collection['works'])
    ctx.dblp_persons = {'persons': {}}
    dump_refs = []
    for school in (None, 'michigan'):
        dump = P.data('dblp-dump-persons-school.json.gz', school, root=overlay) if school else P.data('dblp-dump-persons.json.gz', root=overlay)
        if dump.exists():
            ctx.dblp_persons['persons'].update(common.read(dump).get('persons', {}))
            dump_refs.append({'path': str(dump), 'sha256': sha(dump)})
    binding = papers.recovered_publication_binding(ctx, person, source, source['evidence'], 'dblp')
    if not binding['compatible'] or len(binding['compatible']) != len(binding['publications']):
        raise ValueError('Owned DBLP publication metadata is missing or conflicting')
    replayed = []
    papers.recovered_rows(ctx, replayed, set())
    matches = [r for r in replayed if r['oa'] == row['oa']]
    fields = ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date', 'type', 'venue',
              'landing', 'byline', 'byline_school', 'authorship', 'identity', 'appointment', 'source')
    if len(matches) != 1 or any(matches[0].get(k) != row.get(k) for k in fields):
        raise ValueError('Native recovery replay differs from the actual claim')
    cache = P.data('dblp-recover.sqlite', 'michigan', root=P.ROOT)
    with sqlite3.connect(cache.resolve().as_uri() + '?mode=ro', uri=True) as connection:
        records = connection.execute(
            'select url,status,pdf_sha256,page1,accepted,evidence,at from tries where pi=? and dblp_key=?',
            (row['pi'], source['dblp_key'])).fetchall()
    evidence = source['evidence']
    records = [r for r in records if r[0] == evidence['url'] and r[1] == 'ok' and r[2] == evidence['pdf_sha256']
               and r[4] == 1 and json.loads(r[5]) == evidence and r[6] == evidence['fetched_at']]
    if len(records) != 1 or not records[0][3]:
        raise ValueError('Exact accepted original page-one observation is unavailable')
    text = zlib.decompress(records[0][3]).decode()
    names = []
    for name in person['names']:
        tokens = toks(name)
        if len(tokens) > 1:
            names.append((given(tokens[0]), tokens[-1]))
    how, quotes = tie(re.sub(r'\s+', ' ', text), names, re.compile(common.AFF['michigan'], re.I))
    if how != evidence['how'] or quotes != evidence['quotes']:
        raise ValueError('Original page-one text does not reproduce the school tie')
    receipt = dict(candidate=str(candidate), native_producer=seal['code_commit'],
                   native_input_seal_sha256=sha(candidate / 'input-seal.json'),
                   native_output_manifest_sha256=sha(candidate / 'native-output-manifest.json'),
                   diagnosed_claim=row, recovered_source=source, recovered_source_sha256=sha(path),
                   owned_publications=binding['compatible'], dump_sources=dump_refs,
                   page_one_text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                   page_one_cache=str(cache), source_pdf_sha256=evidence['pdf_sha256'],
                   stock_helpers=controls, native_recovery_fields_equal=list(fields),
                   verdict='pass', scope='One retained DBLP route only; not whole-package acceptance.',
                   limitation='Original extracted page-one text replayed; PDF digest is retained provenance, not a fresh PDF-byte rehash.',
                   canonical_writes=0, audits_drawn=0)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        json.dump(receipt, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps({'receipt': str(args.output), 'sha256': sha(args.output), 'verdict': 'pass'}))


if __name__ == '__main__':
    main()
