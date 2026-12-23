"""Independently replay a finite metadata-only authorship proof revalidation."""

import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from pihier import student_authorship_reviews as V


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def without_listing_ranks(pi):
    result = copy.deepcopy(pi)
    for listing in result.get('listings', []):
        listing.pop('rank', None)
    result.pop('dblpOrcidReview', None)
    return V.semantic(result, 'pi')


def main():
    packet_path = Path('/n/fs/resemble/homogenizing-science/schools/cambridge/'
                       'work/tmp/stage06-20261223/authorship32-revalidation-diagnostic.json')
    expected = '917b4f7570cd5ec5c6aab667d7366aefbc50d41f101a8799fdc6d58d295f43f8'
    assert file_hash(packet_path) == expected
    packet = json.loads(packet_path.read_text())
    results = []
    sources = {}
    for row in packet['rows']:
        old, current = row['existing_review'], row['diagnostic_review']
        member, paper, pi, source = (row['current_' + key]
                                     for key in ['member', 'paper', 'pi', 'source'])
        assert row['targets_present']
        assert row['old_member'] == member
        assert V.preimages(row['old_member'], row['old_paper'], row['old_pi'], source) == old['preimages']
        assert V.preimages(member, paper, pi, source) == current['preimages']
        assert old['preimages']['source_work'] == current['preimages']['source_work']
        assert old['preimages']['member'] == current['preimages']['member']
        assert old['proof'] == current['proof']
        assert {k: v for k, v in old.items() if k != 'preimages'} == {
            k: v for k, v in current.items() if k != 'preimages'}
        old_paper, new_paper = copy.deepcopy(row['old_paper']), copy.deepcopy(paper)
        for version in [old_paper, new_paper]:
            if 'listing' in version.get('appointment', {}):
                version['appointment']['listing'].pop('rank', None)
        assert V.semantic(old_paper, 'paper') == V.semantic(new_paper, 'paper')
        assert without_listing_ranks(row['old_pi']) == without_listing_ranks(pi)
        old_listings, new_listings = row['old_pi'].get('listings', []), pi.get('listings', [])
        assert len(old_listings) == len(new_listings)
        for before, after in zip(old_listings, new_listings):
            assert {k: v for k, v in before.items() if k != 'rank'} == {
                k: v for k, v in after.items() if k != 'rank'}
            if before.get('rank') != after.get('rank'):
                assert 'rank' not in before and after['rank'] in ['other', 'ladder']
        old_orcid, new_orcid = row['old_pi'].get('dblpOrcidReview'), pi.get('dblpOrcidReview')
        if old_orcid != new_orcid:
            assert old_orcid is None and new_orcid['allowed'] == [] and new_orcid['evidence'] == []
        error = V.proof_error(current, member, paper, pi, 'cambridge', source=source)
        assert error is None, (row['id'], error)
        proof = current['proof']
        for section in ['directory', 'mail_policy', 'thesis', 'pdf']:
            evidence = proof.get(section)
            if evidence and evidence.get('sha256'):
                raw = V.evidence_bytes('cambridge', evidence['sha256'])
                assert raw is not None and hashlib.sha256(raw).hexdigest() == evidence['sha256']
                sources[evidence['sha256']] = dict(section=section, bytes=len(raw))
        text = V.original_pdf_text('cambridge', proof['pdf'])
        assert text is not None
        article = V.article_page_text(proof, text)
        assert article is not None
        result = dict(id=row['id'], pi=row['pi'], member=member['name'],
                      old_preimages=old['preimages'], current_preimages=current['preimages'],
                      changed=old['preimages'] != current['preimages'],
                      original_proof_unchanged=True, original_bytes_replayed=True,
                      proof_validator=None,
                      original_article_header=article.split('\f')[0][:5500])
        results.append(result)
        print(json.dumps({k: v for k, v in result.items() if k not in ['old_preimages', 'current_preimages']}), flush=True)
    report = dict(schema=1, school='cambridge', reviewer='codex-root-first10-stage6-20261222',
                  reviewed_at=datetime.now(timezone.utc).isoformat(),
                  packet=dict(path=str(packet_path), sha256=expected),
                  decision='metadata_delta_and_original_proof_replay_pass',
                  proofs=len(results), stale=sum(r['changed'] for r in results),
                  distinct_originals=sources, rows=results,
                  scientific_writes=0, final_audit_approval=False)
    path = Path(__file__).resolve().parent / 'cambridge32-independent-proof-replay.v1.json'
    with path.open('x') as output:
        json.dump(report, output, indent=2)
        output.write('\n')
    print(json.dumps(dict(report=str(path), sha256=file_hash(path),
                          proofs=report['proofs'], stale=report['stale'])), flush=True)


if __name__ == '__main__':
    main()
