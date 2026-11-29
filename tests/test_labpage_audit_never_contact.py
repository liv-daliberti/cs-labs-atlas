"""Lab-page discover never requests orcid.org while R-HOST-01 lists it as a never-contact host (2026-11-29; PKU gate 8 had waited on this)."""
import re
from pathlib import Path

import labpage_audit as LA
import school_hosts as H

SRC = Path(LA.__file__).read_text()


def test_orcid_is_never_contact_so_the_step_is_not_allowed():
    assert {'orcid.org', 'pub.orcid.org'} <= set(H.NEVER_CONTACT)
    assert LA.orcid_fetch_allowed() is False


def test_orcid_step_records_and_returns_before_any_fetch():
    body = SRC[SRC.index('def orcid_step():'):]
    body = body[:body.index('\n    prior = ')]
    guard = body.index('if not orcid_fetch_allowed():')
    fetch = body.index('kit.fetch(')
    assert guard < fetch
    gated = body[guard:fetch]
    assert "'never_contact_host'" in gated and re.search(r'\n\s+return\n', gated)


def test_lifting_the_rule_restores_the_step(monkeypatch):
    monkeypatch.setattr(H, 'NEVER_CONTACT', frozenset(set(H.NEVER_CONTACT) - {'orcid.org', 'pub.orcid.org'}))
    assert LA.orcid_fetch_allowed() is True
