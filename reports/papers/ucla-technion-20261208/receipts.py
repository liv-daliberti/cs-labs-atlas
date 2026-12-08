"""Publish small receipts only after both frozen native frames validate."""
import hashlib
import json
import shutil
import sqlite3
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
        zero_labs = []
        for name, pi in native.items():
            if pi['counts']['labPapers']:
                continue
            funnel = pi.get('funnel') or {}
            outside = sum(value for key, value in funnel.items() if key.startswith('outside_appointment_'))
            action = ('Research dated faculty listing/appointment sources; retain existing time gates'
                      if outside else 'Resolve source person identity and owned bibliography identifiers'
                      if not any(pi.get(key) for key in ('dblp', 'orcid', 'reviewedOpenAlex'))
                      else 'Check full author works, source name forms and per-work affiliation evidence')
            zero_labs.append(dict(pi=name, next_action=action, funnel=funnel,
                                  names=pi['names'], dblp=pi.get('dblp'),
                                  reviewed_openalex=pi.get('reviewedOpenAlex'),
                                  listing_years=sorted({row['year'] for row in pi.get('listings') or [] if row.get('year')})))
        (OUT / 'own-decisions' / f'{school}-zero-paper-followup.json').write_text(json.dumps(
            dict(status='Open source research cases, not no-paper or no-identity conclusions', labs=zero_labs),
            ensure_ascii=False, indent=2) + '\n')
        for suffix in ('summary.json', 'validation.json', 'conservation.json', 'labs.csv'):
            shutil.copy2(ROOT / 'final' / f'{school}-{suffix}', OUT / f'{school}-{suffix}')
            shutil.copy2(ROOT / 'first-build' / f'{school}-{suffix}', OUT / f'{school}-first-{suffix}')
        packet = dict(status='Producer evidence packet; independent source review remains open',
                      selection=read(ROOT / f'{school}-auto-selection.json'),
                      application=read(ROOT / f'{school}-auto-application.json'),
                      native_integration=integration,
                      frozen_manifest=dict(path=str(manifest_path), sha256=sha(manifest_path)),
                      original_inputs=dict(path=str(ROOT / 'INPUTS.json'), sha256=sha(ROOT / 'INPUTS.json')))
        packet['author_works'] = json.loads((ROOT / f'{school}-authorworks-api.log').read_text().splitlines()[-1])
        assert packet['author_works']['status'] == 'complete', packet['author_works']
        packet['reference_update_review'] = read(ROOT / f'{school}-reference-update-review.json')
        gate = read(ROOT / f'{school}-post-snapshot-gate.json')
        packet['post_snapshot_gate'] = {key: value for key, value in gate.items() if key not in ('artifacts', 'prior_runs')}
        packet['post_snapshot_gate']['artifacts'] = [{key: value for key, value in row.items() if key != 'held'} for row in gate['artifacts']]
        packet['post_snapshot_gate']['full_receipt'] = dict(path=str(ROOT / f'{school}-post-snapshot-gate.json'), sha256=sha(ROOT / f'{school}-post-snapshot-gate.json'))
        packet['primary_source_coverage'] = read(ROOT / f'{school}-primary-source-coverage.json')
        assert packet['primary_source_coverage']['discovery']['complete']
        audit_path = ROOT / ('technion-complete-pages-audit.log' if school == 'technion' else 'ucla-pages-audit.log')
        packet['primary_source_audit'] = dict(
            timing='Source audit before the final native frame; unresolved entries remain open, not negative findings',
            summary=read(audit_path)[school], path=str(audit_path), sha256=sha(audit_path))
        dates_path = ROOT / f'{school}-recovery-date-validation.json'
        dates = read(dates_path)
        assert dates['status'] == 'pass' and not dates['unproven']
        packet['recovery_creation_dates'] = {key: value for key, value in dates.items() if key != 'evidence'}
        packet['recovery_creation_dates']['full_receipt'] = dict(path=str(dates_path), sha256=sha(dates_path))
        with sqlite3.connect((ROOT / f'{school}-authorworks-source.sqlite').as_uri() + '?mode=ro', uri=True) as con:
            packet['distinct_author_source_records'] = con.execute('select count(distinct id) from records').fetchone()[0]
        spelling_path = ROOT / f'{school}-hsieh-spelling-review.json'
        if spelling_path.exists():
            spelling = read(spelling_path)
            packet['source_spelling_review'] = spelling
            packet['source_spelling_bibliography'] = read(ROOT / f'{school}-spelling-bibliography-extension.json')
            packet['source_spelling_native'] = {key: native[spelling['pi']].get(key) for key in ('pi', 'names', 'dblp', 'dblpSignal', 'orcid', 'counts')}
            extra = ROOT / f'{school}-spelling-authorworks-api.log'
            if extra.exists():
                packet['additional_source_orcid_queries'] = json.loads(extra.read_text().splitlines()[-1])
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
