"""Prepare private stock DBLP caches from a pinned ROOT-SELECTED global PID manifest.

Never discover/select identities, install data, run native, or grant provider ORCIDs.
Run --describe-inputs to obtain read-only source/parser pins for a final manifest.
Manifest schema: schema_version=1, school=michigan,
selection_kind=root_selected_global_identity_pids, selected_by=<root reviewer>,
provider_orcids_are_identity_grants=false, stock_parser_sha256=<describe-inputs>,
source_index_sha256=<describe-inputs>, selected_global_pids=[{pid:<full https PID>,
global_identity_approved:true, review_reference:<individual accepted source review>}].
Optional finite_only_pids must be disjoint. by_name_additions defaults to EMPTY:
adding global PID metadata does not need new native name-only fallback edges.
Any requested by_name_additions require name_only_additions_reviewed=true and
name_only_review_reference; each edge must use the exact stock base(person name).

Usage: materialize_dblp.py --manifest FINAL.json --manifest-sha256 SHA256
       --index-dir ORIGINAL_INDEX --out UNIQUE_PRIVATE_SCRATCH_DIRECTORY
Use cache_preservation.py --receipt OUT/receipt.json for a separate verification.
"""
import argparse
import ast
import copy
import datetime
import gzip
import hashlib
import html
import json
import re
import runpy
import sqlite3
import zlib
from pathlib import Path

_preservation = runpy.run_path(str(Path(__file__).with_name('cache_preservation.py')))
require, sha256, read_cache, verify_extension, extension_delta, object_sha256 = (
    _preservation[name] for name in ('require', 'sha256', 'read_cache', 'verify_extension', 'extension_delta', 'object_sha256'))

PID = re.compile(r'https://dblp\.org/pid/[A-Za-z0-9_./-]+')
SOURCE_FILES = ('person-discovery.json', 'dblp-originals.sqlite')
PARSER_FILES = ('dblp_dump_persons.py', 'dblp_dump_pages.py', 'pihier/names.py')


def code_tools(code_root):
    tools = Path(code_root).resolve() / 'tools'
    require(tools.is_dir(), 'Missing stock tools directory')
    runpy.run_path(str(tools / 'school_web.py'), run_name='trusted_school_web_bootstrap')
    return tools


def stock_parsers(code_root, expected):
    """Load the actual pinned stock definitions without import-time data_w writes.

    dblp_dump_persons has an import-time OUT=P.data_w(...). Extract only its
    parser constants/text/base AST definitions; toks is the same stock re-export.
    """
    tools = code_tools(code_root)
    require(set(expected) == set(PARSER_FILES), 'Pin all three stock parser/name modules')
    for name, value in expected.items():
        require(sha256(tools / name) == value, f'Stock parser pin mismatch: {name}')
    from pihier.names import toks
    namespace = dict(re=re, html=html, toks=toks)
    for filename, wanted in [
            ('dblp_dump_persons.py', {'AUTH', 'ORC', 'DOI', 'URL', 'NOTE', 'TITLE', 'YEAR', 'text', 'base'}),
            ('dblp_dump_pages.py', {'PAGES', 'page_count'})]:
        tree = ast.parse((tools / filename).read_text(), filename=str(tools / filename))
        nodes = []
        for node in tree.body:
            names = {target.id for target in node.targets if isinstance(target, ast.Name)} if isinstance(node, ast.Assign) else {node.name} if isinstance(node, ast.FunctionDef) else set()
            if names & wanted:
                nodes.append(node)
        found = {n.name if isinstance(n, ast.FunctionDef) else n.targets[0].id for n in nodes}
        require(found == wanted, f'Stock parser definitions changed: {filename}')
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(tools / filename), 'exec'), namespace)
    return namespace


def load_manifest(path, expected_sha256):
    require(sha256(path) == expected_sha256, 'Final manifest SHA mismatch')
    manifest = json.loads(Path(path).read_text())
    require(manifest.get('schema_version') == 1 and manifest.get('school') == 'michigan', 'Wrong manifest schema/school')
    require(manifest.get('selection_kind') == 'root_selected_global_identity_pids', 'No explicit root global selection')
    require(isinstance(manifest.get('selected_by'), str) and bool(manifest['selected_by'].strip()), 'Missing selecting reviewer')
    require(manifest.get('provider_orcids_are_identity_grants') is False, 'Provider metadata cannot grant ORCIDs')
    rows = manifest.get('selected_global_pids')
    require(isinstance(rows, list) and bool(rows), 'An explicit nonempty final selected_global_pids list is required')
    seen = set()
    for row in rows:
        require(isinstance(row, dict), 'Each PID needs an individual reviewed selection object')
        pid = row.get('pid')
        require(isinstance(pid, str) and PID.fullmatch(pid) and not pid.endswith('/'), 'Use exact full canonical PID URLs')
        require(pid not in seen, f'Duplicate selected PID: {pid}')
        require(row.get('global_identity_approved') is True, f'Finite/unapproved PID cannot be globally materialized: {pid}')
        require(isinstance(row.get('review_reference'), str) and bool(row['review_reference'].strip()), f'Missing individual source review: {pid}')
        seen.add(pid)
    require(not seen.intersection(manifest.get('finite_only_pids', [])), 'Finite-only PID in global selection')
    edges = manifest.get('by_name_additions', {})
    require(isinstance(edges, dict), 'by_name_additions must be an explicit map')
    if edges:
        require(manifest.get('name_only_additions_reviewed') is True and bool(manifest.get('name_only_review_reference')), 'Unreviewed name-only fallback additions are forbidden')
    for name, pids in edges.items():
        require(isinstance(name, str) and isinstance(pids, list) and len(pids) == len(set(pids)), 'Invalid/duplicate by_name edges')
        require(set(pids) <= seen, 'by_name cannot expose an unselected/finite-only PID')
    require(set(manifest.get('source_index_sha256', {})) == set(SOURCE_FILES), 'Pin original person discovery and SQLite source')
    require(set(manifest.get('stock_parser_sha256', {})) == set(PARSER_FILES), 'Pin stock parser modules')
    return manifest


def original_body(sha, compressed, label):
    raw = zlib.decompress(compressed)
    require(hashlib.sha256(raw).hexdigest() == sha, f'Original XML SHA mismatch: {label}')
    return raw.decode('utf-8')


def parse_person(body, stock):
    text = stock['text']
    names = [text(value) for _, value in stock['AUTH'].findall(body)]
    urls = [text(value) for value in stock['URL'].findall(body)]
    notes = stock['NOTE'].findall(body)
    return dict(names=names, urls=urls,
                orcid=sorted({m.group(1) for url in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})', url)] if m}),
                affiliations=[text(value) for kind, value in notes if kind == 'affiliation'],
                disambiguation=any(kind == 'disambiguation' for kind, _ in notes), pubs=[])


def parse_publication(key, typ, body, stock):
    require(typ in {'article', 'inproceedings', 'proceedings', 'book', 'incollection', 'phdthesis', 'mastersthesis'}, f'Unexpected publication type: {typ}')
    text = stock['text']
    title, year = stock['TITLE'].search(body), stock['YEAR'].search(body)
    authors = [[text(value), (stock['ORC'].search(attributes) or [None, None])[1]] for attributes, value in stock['AUTH'].findall(body)]
    return dict(key=key, type=typ, title=text(title.group(1)) if title else '',
                year=int(year.group(1)) if year else None,
                dois=sorted({html.unescape(value).strip().lower() for value in stock['DOI'].findall(body)}), authors=authors)


def read_selected_sources(index_dir, manifest, stock):
    """Reparse only exact manifest persons and their exact numbered author links."""
    index_dir = Path(index_dir)
    for name, expected in manifest['source_index_sha256'].items():
        require(sha256(index_dir / name) == expected, f'Original source index pin mismatch: {name}')
    discovered = json.loads((index_dir / 'person-discovery.json').read_text())['persons']
    database = index_dir / 'dblp-originals.sqlite'
    persons, pages, person_receipts, publication_receipts = {}, {}, [], {}
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as db:
        for row in manifest['selected_global_pids']:
            pid = row['pid']
            require(pid in discovered, f'Selected PID absent from completed source index: {pid}')
            originals = db.execute('SELECT sha256,body FROM persons WHERE pid=?', (pid,)).fetchall()
            require(len(originals) == 1, f'Missing/duplicate exact person original: {pid}')
            digest, compressed = originals[0]
            body = original_body(digest, compressed, pid)
            person = parse_person(body, stock)
            require(person['names'], f'Person has no exact author names: {pid}')
            require(not person['disambiguation'], f'Disambiguation person cannot be globally materialized: {pid}')
            require(discovered[pid]['record_sha256'] == digest, f'Person discovery SHA differs: {pid}')
            for field in ('names', 'urls', 'orcid', 'affiliations', 'disambiguation'):
                require(discovered[pid][field] == person[field], f'Person discovery differs from original XML: {pid}/{field}')
            placeholders = ','.join('?' for _ in person['names'])
            rows = db.execute('SELECT DISTINCT p.rowid,p.key,p.sha256,p.body,p.metadata FROM publications p JOIN links l ON l.key=p.key WHERE l.author IN (' + placeholders + ') ORDER BY p.rowid', person['names'])
            pub_keys = []
            for _, key, pub_sha, pub_compressed, metadata in rows:
                pub_body = original_body(pub_sha, pub_compressed, key)
                metadata = json.loads(metadata)
                pub = parse_publication(key, metadata['type'], pub_body, stock)
                require(metadata.get('record_sha256') == pub_sha, f'Publication source SHA metadata differs: {key}')
                require({k: v for k, v in metadata.items() if k != 'record_sha256'} == pub, f'Publication source metadata differs from reparsed XML: {key}')
                exact_names = {name for name, _ in pub['authors']}
                require(bool(exact_names.intersection(person['names'])), f'Indexed link lacks the exact numbered author: {pid}/{key}')
                person['pubs'].append(pub)
                pub_keys.append(key)
                matched_pages = stock['PAGES'].search(pub_body)
                page_value = html.unescape(matched_pages.group(1)).strip() if matched_pages else None
                if matched_pages:
                    require(key not in pages or pages[key] == page_value, f'Conflicting source pages: {key}')
                    pages[key] = page_value
                entry = dict(key=key, type=pub['type'], xml_sha256=pub_sha,
                             compressed_xml_sha256=hashlib.sha256(pub_compressed).hexdigest(),
                             source_table='publications', exact_pages=page_value,
                             stock_page_count=stock['page_count'](page_value),
                             stock_record_sha256=hashlib.sha256(json.dumps(pub, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest())
                require(key not in publication_receipts or publication_receipts[key] == entry, f'Conflicting source publication: {key}')
                publication_receipts[key] = entry
            persons[pid] = person
            person_receipts.append(dict(pid=pid, xml_sha256=digest, compressed_xml_sha256=hashlib.sha256(compressed).hexdigest(),
                                        source_table='persons', exact_numbered_names=person['names'], publication_keys=pub_keys,
                                        review_reference=row['review_reference']))
    for name, expected in manifest['source_index_sha256'].items():
        require(sha256(index_dir / name) == expected, f'Source index changed during read: {name}')
    return persons, pages, dict(persons=person_receipts, publications=list(publication_receipts.values()))


def merge_person(old, source, label):
    if old is None:
        return copy.deepcopy(source)
    merged = copy.deepcopy(old)
    for name, value in source.items():
        if name not in merged:
            merged[name] = copy.deepcopy(value)
        elif name == 'pubs':
            require(isinstance(merged[name], list), f'{label}: old pubs is not a list')
            keyed = {}
            for pub in merged[name]:
                require(isinstance(pub, dict) and isinstance(pub.get('key'), str), f'{label}: invalid prior publication')
                keyed.setdefault(pub['key'], []).append(pub)
            for pub in value:
                if pub['key'] in keyed:
                    for prior in keyed[pub['key']]:
                        require(all(k in prior and prior[k] == v for k, v in pub.items()), f"{label}: existing publication conflicts with original XML: {pub['key']}")
                else:
                    merged[name].append(copy.deepcopy(pub))
        elif isinstance(value, list):
            require(isinstance(merged[name], list), f'{label}: source list conflicts: {name}')
            for item in value:
                if item not in merged[name]:
                    merged[name].append(copy.deepcopy(item))
        else:
            require(merged[name] == value, f'{label}: scalar source conflict: {name}')
    return merged


def prepare_objects(old_persons, old_pages, selected, source_pages, manifest, stock, dump, shared_persons=None, shared_pages=None):
    persons = copy.deepcopy(old_persons)
    pages = copy.deepcopy(old_pages)
    for key, default in [('dump', dump), ('persons', {}), ('by_name', {})]:
        persons.setdefault(key, copy.deepcopy(default))
    for key, default in [('dump', dump), ('pages', {})]:
        pages.setdefault(key, copy.deepcopy(default))
    require(persons['dump'] == dump and pages['dump'] == dump, 'Existing cache uses a different pinned dump')
    shared_persons = (shared_persons or {}).get('persons', {})
    shared_pages = (shared_pages or {}).get('pages', {})
    for pid, source in selected.items():
        previous = persons['persons'].get(pid, shared_persons.get(pid))
        persons['persons'][pid] = merge_person(previous, source, pid)
    for name, pids in manifest.get('by_name_additions', {}).items():
        for pid in pids:
            require(name in {stock['base'](n) for n in selected[pid]['names']}, f'Incorrect stock base(name): {name}/{pid}')
            values = persons['by_name'].setdefault(name, [])
            if pid not in values:
                values.append(pid)
    for key, value in source_pages.items():
        require(key not in shared_pages or shared_pages[key] == value, f'Conflicting shared <pages>: {key}')
        require(key not in pages['pages'] or pages['pages'][key] == value, f'Conflicting existing <pages>: {key}')
        pages['pages'].setdefault(key, value)
    return persons, pages


def pins(code_root, index_dir):
    tools = code_tools(code_root)
    return dict(stock_parser_sha256={name: sha256(tools / name) for name in PARSER_FILES},
                source_index_sha256={name: sha256(index_dir / name) for name in SOURCE_FILES})


def write_exclusive(path, value, compressed=False):
    body = (json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
    if compressed:
        body = gzip.compress(body, mtime=0)
    with Path(path).open('xb') as stream:
        stream.write(body)
    return dict(path=str(Path(path).resolve()), sha256=hashlib.sha256(body).hexdigest(), bytes=len(body))


def prepare(manifest_path, manifest_sha, index_dir, output, code_root, data_root=None):
    tools = code_tools(code_root)
    import atlas_paths as P
    manifest = load_manifest(manifest_path, manifest_sha)
    stock = stock_parsers(code_root, manifest['stock_parser_sha256'])
    selected, source_pages, originals = read_selected_sources(index_dir, manifest, stock)
    paths = dict(persons=P.data('dblp-dump-persons-school.json.gz', 'michigan', root=data_root),
                 pages=P.data('dblp-dump-pages-school.json.gz', 'michigan', root=data_root),
                 shared_persons=P.data('dblp-dump-persons.json.gz', root=data_root),
                 shared_pages=P.data('dblp-dump-pages.json.gz', root=data_root))
    dump = P.DBLP_DUMP_XML.name
    immutable = [dict(path=str(Path(manifest_path).resolve()), sha256=manifest_sha)]
    immutable += [dict(path=str((Path(index_dir) / name).resolve()), sha256=digest) for name, digest in manifest['source_index_sha256'].items()]
    immutable += [dict(path=str((tools / name).resolve()), sha256=digest) for name, digest in manifest['stock_parser_sha256'].items()]
    immutable += [dict(path=str(path.resolve()), sha256=sha256(path) if path.exists() else None) for path in paths.values()]
    old_persons = read_cache(paths['persons'], dict(dump=dump, persons={}, by_name={}))
    old_pages = read_cache(paths['pages'], dict(dump=dump, pages={}))
    shared_persons = read_cache(paths['shared_persons'], dict(dump=dump, persons={}, by_name={}))
    shared_pages = read_cache(paths['shared_pages'], dict(dump=dump, pages={}))
    persons, pages = prepare_objects(old_persons, old_pages, selected, source_pages, manifest, stock, dump, shared_persons, shared_pages)
    verification = verify_extension(old_persons, persons, old_pages, pages, selected, source_pages,
                                    manifest.get('by_name_additions', {}), stock['base'], dump, shared_persons, shared_pages)
    output = Path(output).absolute()
    require(output.resolve().is_relative_to(P.SCRATCH.resolve()), 'Output must be a unique directory under atlas_paths.SCRATCH')
    require(not output.exists(), 'Output directory already exists; use a unique private directory')
    require(not output.is_symlink(), 'Output must not be a symlink')
    for item in immutable:
        path = Path(item['path'])
        require((sha256(path) if path.exists() else None) == item['sha256'], f'Immutable input changed: {path}')
    output.mkdir(parents=False)
    outputs = dict(persons=write_exclusive(output / 'dblp-dump-persons-school.json.gz', persons, True),
                   pages=write_exclusive(output / 'dblp-dump-pages-school.json.gz', pages, True),
                   delta=write_exclusive(output / 'delta.json', dict(persons=extension_delta(old_persons, persons), pages=extension_delta(old_pages, pages))))
    for item in immutable:
        path = Path(item['path'])
        require((sha256(path) if path.exists() else None) == item['sha256'], f'Immutable input changed during output: {path}')
    old_pub_count = sum(len(x.get('pubs', [])) for x in old_persons.get('persons', {}).values())
    new_pub_count = sum(len(x.get('pubs', [])) for x in persons['persons'].values())
    receipt = dict(schema_version=1, created_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   school='michigan', code_root=str(Path(code_root).resolve()), index_dir=str(Path(index_dir).resolve()),
                   dump=dump, manifest=dict(path=str(Path(manifest_path).resolve()), sha256=manifest_sha),
                   logical_json_sha256=dict(persons=dict(old=object_sha256(old_persons), new=object_sha256(persons)), pages=dict(old=object_sha256(old_pages), new=object_sha256(pages))),
                   input_cache_paths={key: str(value.resolve()) for key, value in paths.items()}, immutable_inputs=immutable,
                   selected_global_pids=list(selected), source_originals=originals, prepared_outputs=outputs,
                   prior_shared_person_objects_preserved=[pid for pid in selected if pid not in old_persons.get('persons', {}) and pid in shared_persons.get('persons', {})],
                   delta=dict(verification, old_publication_entries=old_pub_count, new_publication_entries=new_pub_count,
                              appended_publication_entries=new_pub_count-old_pub_count),
                   provider_orcids_are_identity_grants=False, by_name_additions=manifest.get('by_name_additions', {}),
                   scientific_scope='Private cache materialization only. Explicit identity/ORCID source reviews, finite decisions, native whole-claim review and final independent audit are separate; no canonical install.')
    write_exclusive(output / 'receipt.json', receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--code-root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--index-dir', required=True, type=Path)
    parser.add_argument('--describe-inputs', action='store_true')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--manifest-sha256')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--data-root', type=Path, help='Optional routed private input-root fixture/overlay; never written')
    args = parser.parse_args()
    if args.describe_inputs:
        require(not any((args.manifest, args.manifest_sha256, args.out)), 'describe-inputs is read-only; omit prepare arguments')
        print(json.dumps(pins(args.code_root, args.index_dir), indent=2))
    else:
        require(all((args.manifest, args.manifest_sha256, args.out)), 'Manifest, exact SHA and unique private out directory are required')
        result = prepare(args.manifest, args.manifest_sha256, args.index_dir, args.out, args.code_root, args.data_root)
        print(json.dumps(dict(prepared_outputs=result['prepared_outputs'], delta=result['delta']), indent=2))


if __name__ == '__main__':
    main()
