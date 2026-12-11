"""An owner robots exception for faculty lists must not open profile pages."""
import pytest
import school_web as W


STUB = '<html><head><title>Request Error</title></head><body>error id 1</body></html>'
FACULTY = 'https://www3.ntu.edu.sg/SCSE/moss_staffac.asp'


@pytest.fixture
def finite_ruling(monkeypatch):
    monkeypatch.setattr(W, '_robots_no_rules_rulings', lambda: {
        'www3.ntu.edu.sg': {'allowed_paths': ['/SCE/moss_staffac.asp', '/SCSE/moss_staffac.asp']},
        'personal.ntu.edu.sg': {},
    })


def test_finite_exception_authorizes_only_listed_paths(finite_ruling):
    assert W.robots_decision(200, STUB, FACULTY)[:2] == (True, True)
    assert W.robots_decision(200, STUB, FACULTY.replace('/SCSE/', '/scse/'))[:2] == (True, True)
    for url in [
        'https://www3.ntu.edu.sg/home/person/',
        'https://www3.ntu.edu.sg/SCSE/moss_staffsearch2014.asp',
        FACULTY + '?profile=1',
        FACULTY + '#profile',
        'https://other.example/SCSE/moss_staffac.asp',
    ]:
        assert W.robots_decision(200, STUB, url)[:2] == (False, False)


def test_scoped_ruling_is_not_exported_to_host_wide_callers(finite_ruling):
    assert W.robots_ruled_hosts() == frozenset({'personal.ntu.edu.sg'})
    assert W.robots_decision(200, STUB, 'https://personal.ntu.edu.sg/person/')[:2] == (True, True)


@pytest.mark.parametrize('status', [-1, 401, 403, 405, 429, 500, 503])
def test_finite_exception_does_not_override_new_access_failures(finite_ruling, status):
    assert W.robots_decision(status, '', FACULTY)[:2] == (False, False)


def test_real_rules_and_challenges_still_close_finite_path(finite_ruling):
    assert W.robots_decision(200, 'User-agent: *\nDisallow: /SCSE/\n', FACULTY)[:2] == (False, False)
    challenge = '<html><title>Just a moment...</title><div class="cf-chl"></div></html>'
    assert W.robots_decision(200, challenge, FACULTY)[:2] == (False, False)


CDN_PDF = 'https://bpb-us-w2.wpmucdn.com/wordpress.ucsc.edu/dist/e/242/files/2025/08/2019-20-General-Catalog.pdf'
DENIED = '<?xml version="1.0" encoding="UTF-8"?><Error><Code>AccessDenied</Code><Message>Access Denied</Message></Error>'


@pytest.fixture
def cdn_ruling(monkeypatch):
    monkeypatch.setattr(W, '_robots_no_rules_rulings', lambda: {
        'bpb-us-w2.wpmucdn.com': {'allowed_path_regex': r'/wordpress\.ucsc\.edu/dist/e/242/files/.+\.pdf', 'robots': {'statuses': [301, 403]}},
    })


def test_ruled_refusal_status_opens_only_the_registrar_pdfs(cdn_ruling):
    assert W.robots_decision(403, DENIED, CDN_PDF)[:2] == (True, True)
    assert W.robots_decision(301, DENIED, CDN_PDF)[:2] == (True, True)
    for url in [CDN_PDF.replace('/242/', '/243/'), CDN_PDF[:-4] + '.html', CDN_PDF + '?v=1',
                'https://bpb-us-w2.wpmucdn.com/x/wordpress.ucsc.edu/dist/e/242/files/a.pdf']:
        assert W.robots_decision(403, DENIED, url)[:2] == (False, False)
    assert W.robots_ruled_hosts() == frozenset()


@pytest.mark.parametrize('status', [-1, 302, 401, 405, 429, 500, 503])
def test_ruled_status_does_not_extend_to_other_failures(cdn_ruling, status):
    assert W.robots_decision(status, '', CDN_PDF)[:2] == (False, False)


def test_a_real_robots_file_on_the_ruled_host_still_decides(cdn_ruling):
    assert W.robots_decision(200, 'User-agent: *\nDisallow: /\n', CDN_PDF)[:2] == (False, False)
    assert W.robots_decision(200, 'User-agent: ClaudeBot\nDisallow: /\n', CDN_PDF)[1] is False
    challenge = '<html><title>Just a moment...</title><div class="cf-chl"></div></html>'
    assert W.robots_decision(403, challenge, CDN_PDF)[:2] == (False, False)
