"""Preserve two existing research-PI bases with precisely bounded new sources."""
import hashlib
import json
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P

source = P.SCRATCH / 'mbzuai-independent-dates-20261214/qualified-research-role-representation-advice.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == '7bc11fc6acf7fa034c82eac2f1b6adae39d115d1ecbbace72f8de74108502f8f'
advice = json.loads(source.read_text())
for name in ['Haonan_Li', 'Guangyi_Chen']:
    evidence = advice[name]['evidence']
    raw = Path(evidence['local_original']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == evidence['sha256']
    text = BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
    assert ' '.join(evidence['quote'].split()) in ' '.join(text.split())

path = P.reviewed_path('faculty-periods.json', 'mbzuai', code=Path.cwd())
periods = json.loads(path.read_text())
assert len(periods) == 20
role = advice['Haonan_Li']
evidence = {k: v for k, v in role['evidence'].items() if k != 'local_original'}
evidence.update(observed=role['source_observed'], kind='explicit_qualified_research_PI_role')
periods.append(dict(id='mbzuai_explicit_haonan_li_research_2025_06', name='Haonan Li',
                    facultyStart='2025-06', facultyEnd=None, ongoingAsOf='2026-11',
                    facultyLastConfirmed='2026-11', asof='2026-11',
                    kind='explicit_source_stated_research_PI_role', appointment_rank='research',
                    source_stated_role='Senior Research Scientist', evidence=[evidence],
                    reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                    constraints=role['scope_limits'],
                    why='New direct CV evidence explicitly dates the team-leading research role. The already accepted own_group basis remains research rank. June handover day is unresolved; the earlier postdoc role supplies no PI continuity. Legacy facultyStart fields express the qualified PI interval, never a professor appointment.'))
path.write_text(json.dumps(periods, ensure_ascii=False, indent=2) + '\n')

path = P.reviewed_path('census-overrides-school.json', 'mbzuai', code=Path.cwd())
overrides = json.loads(path.read_text())
role = advice['Guangyi_Chen']
proof = {k: v for k, v in role['evidence'].items() if k != 'local_original'}
proof.update(observed=role['source_observed'], supported_role_year=2026, proves_years=[2026],
             rank='research', emeritus=False, visiting=False,
             kind='dated_owned_research_role_observation', appointment_witness_priority='reviewed_replacement')
row = overrides.setdefault('Guangyi Chen', {})
assert not row.get('year_proofs')
row['year_proofs'] = [proof]
row['why_research_role_year_proof'] = 'Full named source header supplies only its actual 2026 observation. Existing nameless role source and own_group PI basis are retained; research rank is unchanged and no historical start or continuity is inferred.'
path.write_text(json.dumps(overrides, ensure_ascii=False, indent=1) + '\n')
print('21 explicit PI intervals (20 professor, one qualified research); one observation-only research year proof.')
