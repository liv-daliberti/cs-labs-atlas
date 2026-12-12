"""Prepare finite UESTC citation proposals; never mutate scientific inputs.

Original citation text and provider metadata dates remain separate. Ambiguous
initials remain leads, and a successful work-local byline replay grants no
global provider identifier, Latin alias, career interval or absence claim.
"""
import argparse
import collections
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
from types import SimpleNamespace
import unicodedata


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalized(text):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', text).lower())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'),
                   run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    from bs4 import BeautifulSoup
    from pihier import identity

    source = P.SCRATCH / 'first40-stage05-20261203/other-owned-work-preparation/v2/uestc/candidates.json'
    packet = json.loads(source.read_text())
    credits = {'荣智海': 'Zhihai Rong', 'Ke Zhang': 'Ke Zhang', '张瑛': 'Y. Zhang'}
    # These literal identity/role excerpts were read in the complete originals.
    ownership = {
        '荣智海': ['荣智海 教授', '2014.12~2022.02', '电子科技大学', 'Zhihai Rong'],
        'Ke Zhang': ['Ke Zhang (张可)', 'He is currently a Professor',
                     'School of Computer Science and Engineering'],
        '张瑛': ['张瑛', '副教授', '2011年7月至今', '电子科技大学'],
    }
    result = dict(school='uestc', worker='codex-mi-uestc-finish-1211',
        status='draft_pending_independent_source_review', source=dict(path=str(source), sha256=sha(source)),
        canonical_writes=0, global_identity_grants=0, cases=[])
    for person, credit in credits.items():
        rows = packet['candidates'][person]
        original = rows[0]['source']
        body_path = Path(original['raw_path'])
        assert sha(body_path) == original['sha256']
        soup = BeautifulSoup(body_path.read_bytes(), 'html.parser')
        text = ' '.join(soup.get_text(' ', strip=True).split())
        for excerpt in ownership[person]:
            assert excerpt in text, (person, excerpt)
        meta = original['capture_metadata']
        url = meta.get('capture_url') or meta['url']
        source_evidence = dict(url=url, sha256=original['sha256'],
            quote=ownership[person][0], literal_ownership_excerpts=ownership[person],
            original=str(body_path), capture_metadata=meta)
        # For stock replay only; these proposed records are not installed.
        review = dict(source_owned_publication_review=dict(decision='owned_per_work_only',
            reviewed_by=result['worker'], reviewed_on='2026-12-11', evidence=[source_evidence]))
        case = dict(person=person, ownership=source_evidence, proposed_review=review,
                    proposed_credited_works=[], ambiguous_leads=[], complete_visible_citations=[])
        for tag in soup.find_all(['p', 'li']):
            quote = ' '.join(tag.get_text(' ', strip=True).split())
            if credit.replace(' ', '') in quote.replace(' ', '') and re.search(r'20(?:0\d|1\d|2\d)', quote):
                if quote not in case['complete_visible_citations']:
                    case['complete_visible_citations'].append(quote)
        for candidate in rows:
            assert candidate['source']['sha256'] == original['sha256']
            title = normalized(candidate['title'])
            containers = [tag.get_text(' ', strip=True) for tag in soup.find_all(['p', 'li', 'div'])
                          if title in normalized(tag.get_text(' ', strip=True))]
            assert containers, candidate['title']
            quote = ' '.join(min(containers, key=len).split())
            assert len(quote) < 4000
            # Citation year is literal, including issue-year differences from
            # the provider's retained publication_date. Do not override either.
            years = re.findall(r'\b20(?:0\d|1\d|2\d)\b', quote)
            assert years
            year = int(years[0])
            work = copy.deepcopy(candidate['indexed_work'])
            row = dict(title=candidate['title'], year=year, url=url,
                sha256=original['sha256'], quote=quote, credited_name_as_listed=credit)
            ctx = SimpleNamespace(ov={person: review}, pid0={person: dict(pi=person)}, n=collections.Counter())
            ctx.owned_work_credits = identity.owned_work_credit_index(ctx, {person: [row]})
            matches = identity.owned_work_byline_candidates(ctx, work)
            proposal = dict(citation=row, indexed_work_id=work['id'],
                indexed_work_sha256=candidate['indexed_work_sha256'],
                indexed_publication_year=work.get('publication_year'),
                indexed_publication_date=work.get('publication_date'),
                stock_byline_positions=sorted(matches), replay_counts=dict(ctx.n))
            if len(matches) == 1 and next(iter(matches.values())) == {person}:
                position = next(iter(matches))
                proposal['indexed_credited_authorship'] = work['authorships'][position]
                case['proposed_credited_works'].append(proposal)
            else:
                proposal['reason'] = 'Exact literal credited name does not select one compatible indexed authorship.'
                case['ambiguous_leads'].append(proposal)
        case['bibliography_is_exhaustive'] = False
        case['scope_note'] = ('All previously indexed matching leads were replayed; the complete visible citation text is retained '
            'for further matching. Neither the old capped preparation nor this finite proposal certifies an exhaustive bibliography. '
            'Appointment eligibility remains a separate source decision; no dates or intervals are inferred from these works.')
        result['cases'].append(case)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(path=str(args.output), sha256=sha(args.output),
        cases=[dict(person=c['person'], proposed=len(c['proposed_credited_works']),
                    ambiguous=len(c['ambiguous_leads']), visible=len(c['complete_visible_citations'])) for c in result['cases']]),
        ensure_ascii=False))


if __name__ == '__main__':
    main()
