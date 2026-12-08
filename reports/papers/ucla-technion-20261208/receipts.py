"""Publish small receipts only after both frozen native frames validate."""
import hashlib
import json
import shutil
from pathlib import Path

import atlas_paths as P

ROOT = P.SCRATCH / 'ucla-technion-papers-20261208'
OUT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish():
    schools = {}
    for school in ('ucla', 'technion'):
        manifest_path = ROOT / 'final-frames' / school / 'MANIFEST.json'
        manifest = read(manifest_path)
        for row in manifest['files']:
            assert sha(Path(row['frozen'])) == row['sha256'], row
        summary = read(ROOT / 'final' / f'{school}-summary.json')
        manifest_hashes = {row['source']: row['sha256'] for row in manifest['files']}
        assert all(manifest_hashes.get(path) == digest for path, digest in summary['source_sha256'].items())
        conservation = read(ROOT / 'final' / f'{school}-conservation.json')
        assert conservation['unexplained_original_link_losses'] == 0, conservation
        validation = read(ROOT / 'final' / f'{school}-validation.json')
        assert validation['violations'] == 0 and validation['files_checked'] >= 6, validation
        native_path = next(Path(row['frozen']) for row in manifest['files'] if Path(row['source']).name == 'pis.json')
        native = {row['pi']: row for row in read(native_path)}
        integration_path = ROOT / f'{school}-native-identity-integration.json'
        integration = read(integration_path)
        for name, row in integration['applied'].items():
            assert set(row['openalex']) <= set(native[name]['reviewedOpenAlex']), name
        for binding in integration['aliases']:
            assert binding['pid'] in native[binding['pi']]['dblp'], binding
        for suffix in ('summary.json', 'validation.json', 'conservation.json', 'labs.csv'):
            shutil.copy2(ROOT / 'final' / f'{school}-{suffix}', OUT / f'{school}-{suffix}')
            shutil.copy2(ROOT / 'first-build' / f'{school}-{suffix}', OUT / f'{school}-first-{suffix}')
        packet = dict(status='Producer evidence packet; independent source review remains open',
                      selection=read(ROOT / f'{school}-auto-selection.json'),
                      application=read(ROOT / f'{school}-auto-application.json'),
                      native_integration=integration,
                      frozen_manifest=dict(path=str(manifest_path), sha256=sha(manifest_path)),
                      original_inputs=dict(path=str(ROOT / 'INPUTS.json'), sha256=sha(ROOT / 'INPUTS.json')))
        (OUT / 'own-decisions' / f'{school}-identity-packet.json').write_text(json.dumps(packet, ensure_ascii=False, indent=2) + '\n')
        schools[school] = dict(summary=summary, frozen_manifest=packet['frozen_manifest'],
                              original_links_retained=conservation['original_links_retained'])
    state = dict(status='Provisional private native inventories; no independent source certification or canonical promotion',
                 predecessor_dev='0a9d8aa59ec580420d74a1a012105a8541a54cdc',
                 pipeline=read(ROOT / 'PIPELINE.json'), schools=schools,
                 independent_review_task='UCLA-TECHNION-IDENTITY-REVIEW-1208')
    (OUT / 'campaign-state.json').write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({school: {key: value['summary'][key] for key in ('labs', 'labs_with_papers', 'lab_paper_links', 'unique_papers')} for school, value in schools.items()}))


if __name__ == '__main__':
    publish()
