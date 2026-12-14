"""Worker decisions on historical faculty identities; independent review required.

The original named card, stated academic home, original DBLP institution,
homepage path and subject concordance resolve these exact records. This is
global identity evidence, never an appointment interval or school-paper claim.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
from bs4 import BeautifulSoup

out = Path(os.environ['CISPA_REPORT'])
inventory = out / 'first-inventory'
persons = json.load(gzip.open(inventory / 'dblp-persons.json.gz', 'rt'))['persons']
xml = json.load(gzip.open(inventory / 'integration-dblp-xml.json.gz', 'rt'))['profiles']
sha = '5caa57b3173e39bbde31869176413e48cbf6d343ed9d3ea8ea4138d8e0bdae9d'
raw = (out.parent.parent / 'cispa-independent-dates-20261214' / (sha + '.http-body')).read_bytes()
assert hashlib.sha256(raw).hexdigest() == sha
soup = BeautifulSoup(raw, 'html.parser')
# Each selected institutional record was compared with its named original
# faculty card. Alternate Hammer/Hein/Wolf/Paul records have different academic
# homes or research contexts; their source names and identifiers remain distinct.
decisions = {
    'Georg Borges': ('Borges, Georg', '27/11332', 'Saarland law professor; borges institutional personal path; legal informatics'),
    'Jens Dittrich': ('Dittrich, Jens', 'd/JensPeterDittrich', 'Saarland CS professor; Information Systems Group and infosys personal path; databases'),
    'Paul Francis': ('Francis, Paul', 'f/PaulFrancis', 'MPI-SWS professor; MPI Software Systems and francis personal path; privacy/networks'),
    'Christian Hammer': ('Hammer, Christian', 'h/ChristianHammer1', 'Saarland CS tenure-track professor; Saarland CS in DBLP; software security, unlike Copenhagen/Genentech namesakes'),
    'Matthias Hein': ('Hein, Matthias', '97/1213-1', 'Saarland professor; Saarland faculty and ml personal path; machine learning, unlike Wuppertal physics/Ilmenau engineering namesakes'),
    'Holger Hermanns': ('Hermanns, Holger', 'h/HolgerHermanns', 'Saarland CS professor; Saarland and depend personal path; dependability/model checking'),
    'Antonio Krüger': ('Krüger, Antonio', 'k/AntonioKruger', 'Saarland CS professor/DFKI director; DFKI Saarbrücken and krueger personal path; HCI'),
    'Rupak Majumdar': ('Majumdar, Rupak', '71/1981', 'MPI-SWS professor; MPI Software Systems and rupak personal path; verification'),
    'Kurt Mehlhorn': ('Mehlhorn, Kurt', 'm/KurtMehlhorn', 'MPI-INF professor; MPI Informatics Saarbrücken and mehlhorn personal path; algorithms'),
    'Wolfgang Paul': ('Paul, Wolfgang', '15/1572', 'Saarland CS professor; DBLP Wolfgang J. Paul, Saarland and wjp institutional personal-page path, unlike physics/Dortmund namesakes'),
    'Bernt Schiele': ('Schiele, Bernt', 's/BerntSchiele', 'MPI-INF professor; MPI Informatics Saarbrücken and schiele personal path; vision'),
    'Philipp Slusallek': ('Slusallek, Philipp', 's/PhilippSlusallek', 'Saarland CS professor/DFKI director; Saarland and graphics/slusallek personal path; graphics'),
    'Verena Wolf': ('Wolf, Verena', '04/6065', 'Saarland CS professor; Saarland and mosi personal path; systems, unlike Paderborn/unsupported namesakes'),
}
p = out / 'identity-bindings-worker-candidate.json'
bindings = json.loads(p.read_text())
for name, (listed, suffix, why) in decisions.items():
    heading = next(e for e in soup.select('strong.cispa') if ' '.join(e.get_text(' ', strip=True).split()) == listed)
    card = heading.parent
    pid = 'https://dblp.org/pid/' + suffix
    person, original = persons[pid], xml[pid]
    assert hashlib.sha256(original['body'].encode()).hexdigest() == original['sha256']
    evidence = [dict(url='https://web.archive.org/web/20160310013431id_/http://cispa.saarland:80/about_cispa/faculty/',
                     sha256=sha, quote=' '.join(card.get_text(' ', strip=True).split()),
                     source_owned_homepage_links=[a['href'] for a in card.select('a[href]')]),
                dict(url=pid, sha256=original['sha256'], name_quote_parts=person['names'],
                     affiliation_quote_parts=person['affiliations'], source_owned_homepage_links=person['urls'])]
    bindings[name] = dict(dblp=[pid], orcid=person['orcid'], reviewed_by='codex-cispa-1214', reviewed_on='2026-12-14',
                          dblp_identity_review=dict(decision='manual_named_academic_home_and_research_concordance', evidence=evidence,
                                                    why=why + '. Global identity only; historical CISPA years remain separately evidenced.'))
p.write_text(json.dumps(bindings, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(added=len(decisions), bound=len(bindings))), flush=True)
