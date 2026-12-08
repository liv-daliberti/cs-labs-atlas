"""Check the exact approved SEU DBLP cache materialization without changing it."""
import gzip
import json

CACHE_NAME = 'dblp-dump-persons-school.json.gz'
APPROVED = {'https://dblp.org/pid/62/2365', 'https://dblp.org/pid/10/3757',
            'https://dblp.org/pid/85/11145', 'https://dblp.org/pid/89/1778'}


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.name.endswith('.gz') else raw)


def retained(old, new):
    if isinstance(old, dict):
        assert isinstance(new, dict) and set(old) <= set(new)
        for key, value in old.items():
            retained(value, new[key])
    elif isinstance(old, list):
        assert isinstance(new, list) and new[:len(old)] == old, 'Prior list entries/order changed'
    else:
        assert old == new, 'Prior scalar cache fact changed'


def verify(before_path, after_path, delta_path):
    before, after, delta = map(read, (before_path, after_path, delta_path))
    assert set(delta['persons']) == APPROVED, 'Only the four already approved people may be materialized'
    assert APPROVED.isdisjoint(before['persons']), 'This repair is for the four confirmed missing records'
    retained(before, after)
    assert set(after['persons']) - set(before['persons']) == APPROVED
    for pid in set(before['persons']) - APPROVED:
        assert before['persons'][pid] == after['persons'][pid], ('Unrelated person changed', pid)
    for pid in APPROVED:
        assert delta['persons'][pid]['names'] and delta['persons'][pid]['pubs']
        assert delta['persons'][pid] == after['persons'][pid], ('Materialized record differs from its exact source delta', pid)
    for name, values in after['by_name'].items():
        assert set(values) - set(before['by_name'].get(name, [])) <= APPROVED
    return dict(all_prior_cache_facts_preserved=True, approved_pids=sorted(APPROVED),
                before_people=len(before['persons']), after_people=len(after['persons']),
                approved_publications={pid: len(after['persons'][pid]['pubs']) for pid in sorted(APPROVED)})
