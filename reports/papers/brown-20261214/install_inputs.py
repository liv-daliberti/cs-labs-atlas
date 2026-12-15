"""Install collected Brown metadata after reviewed decisions have landed.

Every destination must still match its recorded preimage. Scientific packages
are rebuilt by native tools, rather than copied or edited by this installer.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import zlib
from pathlib import Path

import atlas_paths as P

out = Path(os.environ['BROWN_REPORT'])
private = Path(os.environ['BROWN_PRIVATE_ROOT']).resolve()
baseline = json.loads((out / 'baseline-inputs.json').read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


assert P.overlay_main() is None, 'Install only into the canonical data root'
private_tree = private / 'school-data'
private_hierarchy = private / 'hierarchy'
names = ['dblp-ids.json', 'homepage-identity.json', 'dblp-dump-persons-school.json.gz',
         'dblp-dump-pages-school.json.gz', 'pi-works.sqlite']
reviewed_names = ['census-overrides-school.json', 'identity-bindings-school.json', 'cs-related-review.json']
private_env = dict(os.environ, CS_ATLAS_CODE=str(private), CS_ATLAS_HIERARCHY=str(private_hierarchy),
                   CS_ATLAS_SCHOOLS_TREE=str(private_tree))
sources = json.loads(subprocess.check_output(
    [sys.executable, '-c', 'import atlas_paths as P,json,sys; print(json.dumps({n:str(P.data(n,"brown")) for n in sys.argv[1:]}))',
     *names, *reviewed_names, 'school-captures.sqlite'], env=private_env, text=True))
for name in reviewed_names:
    source = Path(sources[name])
    assert source.resolve().is_relative_to(private)
    assert digest(P.data(name, 'brown')) == digest(source), 'Reviewed inputs must land before metadata: ' + name
receipt = out / 'input-installation.json'
if receipt.exists():
    installed = json.loads(receipt.read_text())
    assert set(installed) == set(names)
    for name, entry in installed.items():
        assert digest(P.data(name, 'brown')) == entry['installed_sha256'], 'Installed metadata changed: ' + name
        assert digest(Path(sources[name])) == entry['sha256'], 'Private metadata changed: ' + name
    print('Brown metadata already installed and verified.', flush=True)
    sys.exit(0)
for name in ['pis.json', 'lab_papers.jsonl.gz', 'students.json', 'student_papers.jsonl.gz', 'census-faculty.json']:
    assert digest(P.data(name, 'brown')) == digest(out / ('before-' + name)), 'Canonical Brown package changed: ' + name

# Retain the one newly captured original without replacing any existing source.
decision = json.loads((out / 'jiao-appointment-decision.json').read_text())
spec = decision['period']['evidence'][0]
with sqlite3.connect(Path(sources['school-captures.sqlite']).as_uri() + '?mode=ro', uri=True) as src, \
        sqlite3.connect(P.data('school-captures.sqlite', 'brown')) as dst:
    row = src.execute('select * from live where url=? and sha256=? and status=200', (spec['url'], spec['sha256'])).fetchone()
    assert row and hashlib.sha256(zlib.decompress(row[5])).hexdigest() == spec['sha256']
    old = dst.execute('select sha256 from live where url=?', (spec['url'],)).fetchone()
    assert old is None or old[0] == spec['sha256'], 'Never replace a different canonical source'
    backup = out / 'canonical-captures-before-jiao.sqlite'
    if not backup.exists():
        with sqlite3.connect(backup) as copy:
            dst.backup(copy)
    dst.execute('insert or ignore into live values (?,?,?,?,?,?,?)', row)
    robots = src.execute('select * from robots where host=?', ('events.udel.edu',)).fetchone()
    if robots:
        dst.execute('insert or ignore into robots values (?,?,?,?)', robots)
    dst.commit()
(out / 'jiao-source-retention.json').write_text(json.dumps(dict(url=spec['url'], sha256=spec['sha256'],
                                                              already_present=old is not None), indent=2) + '\n')

entries = {}
for name in names:
    dest = P.data(name, 'brown')
    assert digest(dest) == baseline[name]['sha256'], 'Metadata preimage changed: ' + name
    source = Path(sources[name])
    assert source.resolve().is_relative_to(private) and source.is_file(), str(source)
    entries[name] = dict(source=str(source), sha256=digest(source), destination=str(dest))

for name, entry in entries.items():
    source, dest = Path(entry['source']), Path(entry['destination'])
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_name(dest.name + '.brown-install-' + str(os.getpid()))
    assert not temp.exists()
    if name.endswith('.sqlite'):
        with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(temp) as dst:
            src.backup(dst)
    else:
        shutil.copy2(source, temp)
    temp.replace(dest)
    entry['installed_sha256'] = digest(dest)
receipt.write_text(json.dumps(entries, indent=2) + '\n')
print('Installed collected Brown metadata; native package rebuild follows.', flush=True)
