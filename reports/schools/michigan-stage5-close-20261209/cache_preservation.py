"""Verify a private, explicitly selected DBLP cache extension; never install it.

Run ``python cache_preservation.py --receipt PRIVATE/receipt.json`` after preparing.
Old JSON object keys, list prefixes, values, and unselected persons must survive.
Every new person, metadata item, publication and page value must be source-authorized.
"""
import argparse
import copy
import gzip
import hashlib
import json
import runpy
from pathlib import Path
from types import SimpleNamespace


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def read_cache(path, default):
    path = Path(path)
    return json.loads(gzip.decompress(path.read_bytes())) if path.exists() else copy.deepcopy(default)


def preserve(old, new, where='root'):
    """Check every old scalar, object key order, and complete list-entry prefix."""
    require(type(old) is type(new), f'{where}: type changed')
    if isinstance(old, dict):
        require(list(new)[:len(old)] == list(old), f'{where}: old object key order changed')
        for key, value in old.items():
            require(key in new, f'{where}: key removed: {key}')
            preserve(value, new[key], f'{where}/{key}')
    elif isinstance(old, list):
        require(new[:len(old)] == old, f'{where}: old list entries/order changed')
        for position, value in enumerate(old):
            preserve(value, new[position], f'{where}/{position}')
    else:
        require(old == new, f'{where}: old scalar changed')


def extension_delta(old, new, path=()):
    """Exact added object entries and list tails, with every prior value checked."""
    preserve(old, new, '/'.join(map(str, path)) or 'root')
    rows = []
    if isinstance(old, dict):
        for key, value in new.items():
            if key not in old:
                rows.append(dict(kind='new_object_entry', path=list(path + (key,)), value=value))
            else:
                rows.extend(extension_delta(old[key], value, path + (key,)))
    elif isinstance(old, list) and len(new) > len(old):
        rows.append(dict(kind='list_append', path=list(path), prior_length=len(old), values=new[len(old):]))
    return rows


def object_sha256(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def exact_old_object(old, expected, where):
    """Old publication objects may have extra fields; each stock field must agree."""
    require(isinstance(old, dict), f'{where}: publication is not an object')
    for key, value in expected.items():
        require(key in old and old[key] == value, f'{where}: conflicting or missing source field {key}')


def expected_selected_person(old, source, where):
    """Independently describe the only permitted additions to a selected person."""
    if old is None:
        return copy.deepcopy(source)
    result = copy.deepcopy(old)
    for key, value in source.items():
        if key not in old:
            result[key] = copy.deepcopy(value)
        elif key == 'pubs':
            require(isinstance(old[key], list), f'{where}/pubs: not a list')
            source_by_key = {pub['key']: pub for pub in value}
            require(len(source_by_key) == len(value), f'{where}: duplicate source publication key')
            existing_keys = set()
            for pub in old[key]:
                require(isinstance(pub, dict) and isinstance(pub.get('key'), str), f'{where}: invalid old publication')
                existing_keys.add(pub['key'])
                if pub['key'] in source_by_key:
                    exact_old_object(pub, source_by_key[pub['key']], f"{where}/pubs/{pub['key']}")
            result[key].extend(copy.deepcopy(pub) for pub in value if pub['key'] not in existing_keys)
        elif isinstance(value, list):
            require(isinstance(old[key], list), f'{where}/{key}: list type conflict')
            result[key].extend(copy.deepcopy(item) for item in value if item not in old[key])
        else:
            require(old[key] == value, f'{where}/{key}: conflicting source metadata')
    return result


def verify_extension(old_persons, new_persons, old_pages, new_pages, allowed_persons, allowed_pages,
                     by_name_additions, base, dump, shared_persons=None, shared_pages=None):
    """Check exact source-authorized delta independently of materializer mutation code."""
    preserve(old_persons, new_persons, 'persons-cache')
    preserve(old_pages, new_pages, 'pages-cache')
    for old, new, expected_keys, label in [
            (old_persons, new_persons, ('dump', 'persons', 'by_name'), 'persons-cache'),
            (old_pages, new_pages, ('dump', 'pages'), 'pages-cache')]:
        require(set(new) == set(old) | set(expected_keys), f'{label}: unauthorized top-level fields')
        require(new['dump'] == dump, f'{label}: dump version conflict')
        for key in old:
            if key not in expected_keys:
                require(old[key] == new[key], f'{label}: unrelated metadata changed')
    shared_persons = (shared_persons or {}).get('persons', {})
    shared_pages = (shared_pages or {}).get('pages', {})
    for key, value in allowed_pages.items():
        require(key not in shared_pages or shared_pages[key] == value, f'{key}: conflicting shared page value')
    previous = old_persons.get('persons', {})
    current = new_persons['persons']
    require(list(current)[:len(previous)] == list(previous), 'Old person order changed')
    require(set(current) == set(previous) | set(allowed_persons), 'Unselected person added/removed')
    for pid, person in current.items():
        if pid in allowed_persons:
            prior = previous.get(pid, shared_persons.get(pid))
            expected = expected_selected_person(prior, allowed_persons[pid], pid)
            if prior is not None:
                preserve(prior, person, pid + '/effective-prior-person')
            require(person == expected and list(person) == list(expected), f'{pid}: unauthorized person delta')
        else:
            require(person == previous[pid], f'{pid}: unselected person changed')
    old_index = old_persons.get('by_name', {})
    new_index = new_persons['by_name']
    require(set(new_index) == set(old_index) | set(by_name_additions), 'Unauthorized by_name key')
    for name in new_index:
        old_values = old_index.get(name, [])
        expected = old_values + [pid for pid in by_name_additions.get(name, []) if pid not in old_values]
        require(new_index[name] == expected, f'{name}: unauthorized by_name edge/order')
        for pid in by_name_additions.get(name, []):
            require(pid in allowed_persons, f'{name}: by_name edge to unselected PID')
            require(name in {base(n) for n in allowed_persons[pid]['names']}, f'{name}: not stock base(name)')
    previous_pages = old_pages.get('pages', {})
    require(set(new_pages['pages']) == set(previous_pages) | set(allowed_pages), 'Unauthorized page key')
    for key, value in new_pages['pages'].items():
        if key in previous_pages:
            require(value == previous_pages[key], f'{key}: old page value changed')
        if key in allowed_pages:
            require(value == allowed_pages[key], f'{key}: conflicting original page value')
    return dict(old_persons=len(previous), new_persons=len(current), added_persons=len(set(current) - set(previous)),
                old_pages=len(previous_pages), new_pages=len(new_pages['pages']),
                added_pages=len(set(new_pages['pages']) - set(previous_pages)),
                added_by_name_edges=sum(len(new_index[k]) - len(old_index.get(k, [])) for k in new_index),
                old_values_and_order_preserved=True, exact_allowed_delta=True)


def verify_receipt(receipt_path):
    """Re-read original inputs and XML, then separately check the prepared JSON delta."""
    materialize = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('materialize_dblp.py'))))
    receipt_path = Path(receipt_path)
    receipt = json.loads(receipt_path.read_text())
    for item in receipt['immutable_inputs']:
        path = Path(item['path'])
        require((sha256(path) if path.exists() else None) == item['sha256'], f'Input changed: {path}')
    manifest_path = Path(receipt['manifest']['path'])
    manifest = materialize.load_manifest(manifest_path, receipt['manifest']['sha256'])
    stock = materialize.stock_parsers(Path(receipt['code_root']), manifest['stock_parser_sha256'])
    selected, pages, source_receipts = materialize.read_selected_sources(Path(receipt['index_dir']), manifest, stock)
    require(source_receipts == receipt['source_originals'], 'Source XML receipt changed')
    paths = receipt['input_cache_paths']
    old_persons = read_cache(paths['persons'], dict(dump=receipt['dump'], persons={}, by_name={}))
    old_pages = read_cache(paths['pages'], dict(dump=receipt['dump'], pages={}))
    shared_persons = read_cache(paths['shared_persons'], dict(dump=receipt['dump'], persons={}, by_name={}))
    shared_pages = read_cache(paths['shared_pages'], dict(dump=receipt['dump'], pages={}))
    outputs = receipt['prepared_outputs']
    for item in outputs.values():
        require(sha256(item['path']) == item['sha256'], f"Prepared output changed: {item['path']}")
    new_persons = read_cache(outputs['persons']['path'], {})
    new_pages = read_cache(outputs['pages']['path'], {})
    delta = json.loads(Path(outputs['delta']['path']).read_text())
    expected_delta = dict(persons=extension_delta(old_persons, new_persons), pages=extension_delta(old_pages, new_pages))
    require(delta == expected_delta, 'Recorded delta differs from independently computed exact extension')
    for label, old, new in [('persons', old_persons, new_persons), ('pages', old_pages, new_pages)]:
        require(receipt['logical_json_sha256'][label] == dict(old=object_sha256(old), new=object_sha256(new)), 'Logical old/new JSON SHA differs')
    return verify_extension(old_persons, new_persons, old_pages, new_pages, selected, pages,
                            manifest.get('by_name_additions', {}), stock['base'], receipt['dump'], shared_persons, shared_pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify_receipt(args.receipt), indent=2))


if __name__ == '__main__':
    main()
