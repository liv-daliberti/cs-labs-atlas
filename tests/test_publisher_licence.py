"""Owner 2026-12-07: a journal publisher is asked only for a copy with a recorded licence, in the school jobs and the campaign rounds, also after a redirect."""
import collector_wrapper as W
import review_access as R


class Answer:
    def __init__(self, status=200, location=None, body=b'', kind='text/html'):
        self.status_code, self.text, self._body = status, '', body
        self.is_redirect, self.headers = bool(location), {'Location': location, 'Content-Type': kind}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def raise_for_status(self):
        pass

    def iter_content(self, n):
        yield self._body


def run(tmp_path, monkeypatch, locations, pages):
    """The attempts of one work, and every host asked."""
    (tmp_path / 'sources').mkdir(exist_ok=True); (tmp_path / 'objects').mkdir(exist_ok=True)
    asked = []

    class Session:
        def get(self, url, **k):
            asked.append(W.urlsplit(url).hostname)
            return Answer(404) if url.endswith('/robots.txt') else pages[url]

    hosts = {W.urlsplit(u).hostname for u in list(pages) + [x['url'] for x in locations]}
    client = W.c.PublicClient(tmp_path, hosts)
    monkeypatch.setattr(W.c.PublicClient, 'session', lambda self: Session())
    monkeypatch.setattr(client, 'pause', lambda key, delay: None)
    work = dict(id='w1', title='t', doi=None, year=2020, locations=[dict(dict(landing_url=None, version=None, metadata_source='m'), **x) for x in locations])
    out = W.c.process_work(work, client, tmp_path)
    assert isinstance(work['locations'], list) and W._TIER.loc is None
    return out['attempts'], asked


def test_an_unlicensed_publisher_link_is_not_asked_and_the_next_candidate_is(tmp_path, monkeypatch):
    pub, repo = 'https://pubs.acs.org/doi/pdf/10.1021/x', 'https://repo.example.edu/x'
    attempts, asked = run(tmp_path, monkeypatch, [dict(url=pub, license=None), dict(url=repo, license=None)], {repo: Answer(body=b'plain')})
    assert attempts[0][2].startswith('publisher_no_licence: pubs.acs.org ')
    assert 'pubs.acs.org' not in asked and 'repo.example.edu' in asked


def test_a_licensed_publisher_link_is_asked(tmp_path, monkeypatch):
    pub = 'https://pubs.acs.org/doi/pdf/10.1021/x'
    _, asked = run(tmp_path, monkeypatch, [dict(url=pub, license='cc-by')], {pub: Answer(body=b'plain')})
    assert asked.count('pubs.acs.org') == 2   # robots.txt and the file


def test_a_redirect_or_a_landing_page_link_to_an_unlicensed_publisher_stops_there(tmp_path, monkeypatch):
    doi, pub, page = 'https://doi.org/10.1145/1', 'https://dl.acm.org/doi/pdf/10.1145/1', 'https://lab.example.edu/p'
    html = f'<html><meta name="citation_pdf_url" content="{pub}"></html>'.encode()
    attempts, asked = run(tmp_path, monkeypatch, [dict(url=doi, license=''), dict(url=page, license=None)],
                          {doi: Answer(302, pub), page: Answer(body=html), pub: Answer(body=b'%PDF-')})
    assert [a[2].split(' ')[:2] for a in attempts] == [['publisher_no_licence:', 'dl.acm.org']] * 2
    assert 'dl.acm.org' not in asked


def test_the_refusal_is_final_and_reads_as_closed():
    row = dict(url='https://dl.acm.org/doi/pdf/10.1145/1', status='unavailable', detail='publisher_no_licence: dl.acm.org is asked only for a copy with a recorded licence')
    assert R.cause(row) == ('paywall_or_forbidden', False)
