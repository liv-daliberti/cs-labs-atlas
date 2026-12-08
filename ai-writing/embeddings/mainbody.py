"""Article admission and auditable main-prose pooling, independent of GPU code.

The all-page vector remains a separate historical representation. This module
never labels a supplement or an unbounded proceedings volume as article text.
"""
import hashlib
import re
import unicodedata

RECIPE = 'article-main-body-native-cls-and-fixed4-v2'
ADMISSION_VERSION = 'article-scope-v1'
WINDOW_TOKENS = 510
FIXED_WINDOWS = 4


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def normal(text):
    value = unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode().lower()
    return re.sub('[^a-z0-9]', '', value)


def canonical_doi(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', value or '', flags=re.I).lower().rstrip(' .,;)')


def article_scope(raw, title, doi=''):
    """Return selected layout text plus an explicit admission decision.

    A title on a repository cover sheet is insufficient for a multi-article
    volume. Recover a chapter only when its own title/abstract/DOI page and the
    next chapter boundary are identifiable. Unresolved books remain held.
    """
    pages = raw.split('\f')
    if pages and not pages[-1].strip():
        pages.pop()
    head = '\n'.join(pages[:12])
    first = '\n'.join(pages[:2])
    fingerprint = normal(title)
    identity = len(fingerprint) >= 20 and fingerprint[:80] in normal(first[:14000])
    if 8 <= len(fingerprint) < 20:
        identity = any(normal(line) == fingerprint for line in first[:8000].splitlines())
    doi = canonical_doi(doi)
    doi_head = doi and doi in first.lower()
    if not identity and not doi_head:
        return '', dict(status='title_or_doi_unverified', admitted=False)
    supplement = re.search(r'(?im)^[ \t\-–—]*(?:SUPPLEMENTAL|SUPPLEMENTARY|Supporting)\s+(?:MATERIALS?|INFORMATION|DATA)\b', first[:9000])
    abstract = re.search(r'(?im)^\s*abstract\b', first)
    introduction = re.search(r'(?im)^\s*(?:(?:1|I)[.\s]+)?introduction\s*$', first)
    if supplement and not abstract and not introduction:
        return '', dict(status='supplement_only', admitted=False, pages=len(pages))
    # A book/proceedings front matter is not an article boundary. ISBN in a
    # normal article's copyright footer alone does not trigger this rule.
    book = bool(re.search(r'\bISBN\b', head, re.I) and
                (re.search(r'(?im)^\s*(?:Editors?|Contents|Table of Contents)\s*$', head)
                 or (re.search(r'Lecture Notes in Computer Science', head, re.I)
                     and re.search(r'Proceedings|\(Eds\.\)', head, re.I))
                 or (len(pages) > 60 and not re.search(r'(?im)^\s*abstract\b', head))))
    if book and len(pages) > 30:
        starts = []
        for i, page in enumerate(pages):
            if (len(fingerprint) >= 20 and fingerprint[:80] in normal(page[:2500])
                    and re.search(r'(?im)^\s*abstract\b', page[:6500])
                    and doi and doi in page.lower()
                    and not re.search(r'Citation for published version|IMPORTANT NOTE', page, re.I)):
                starts.append(i)
        if len(starts) != 1:
            return '', dict(status='book_or_proceedings_boundary_unresolved', admitted=False, pages=len(pages))
        start = starts[0]
        root = doi.rsplit('_', 1)[0]
        end = None
        for i in range(start + 1, len(pages)):
            page = pages[i]
            chapter_dois = [canonical_doi(x) for x in re.findall(r'10\.\d{4,9}/[^\s<>]+', page, re.I)]
            if (re.search(r'(?im)^\s*abstract\b', page[:6500])
                    and any(d.startswith(root+'_') and d != doi for d in chapter_dois)):
                end = i
                break
        if end is None:
            return '', dict(status='chapter_end_unresolved', admitted=False, pages=len(pages))
        return '\f'.join(pages[start:end]), dict(status='article_chapter_recovered', admitted=True,
            source_pages=len(pages), first_pdf_page=start+1, last_pdf_page=end,
            chapter_doi=doi, identity='chapter_title_abstract_doi_and_next_chapter')
    if pages and re.search(r'Citation for published version|IMPORTANT NOTE|Document Version|Link to publication in', pages[0], re.I):
        article_identity = any(
            (len(fingerprint) >= 20 and fingerprint[:80] in normal(page[:4000]))
            or (doi and doi in page[:8000].lower()) for page in pages[1:4])
        if not article_identity:
            return '', dict(status='repository_cover_without_matching_article', admitted=False, pages=len(pages))
    return raw, dict(status='article_screen_passed', admitted=True, pages=len(pages),
                     identity='title_in_first_two_pages' if identity else 'doi_in_first_two_pages')


def eligible_prose(main, passages, quality, normalize, operating_point):
    """Exactly the non-abstained v3 passages, used by BOTH score and vector.

    Pass normalize=None to retain native scientific text for SPECTER2. Detector
    normalization is model specific and must not be imposed on its encoder.
    """
    selected = []
    abstained = 0
    candidates = passages(main)
    for passage in candidates:
        if (len(passage.split()) < operating_point['abstain_words'] or
                quality(passage)['midcap'] > operating_point['midcap_cut']):
            abstained += 1
        else:
            selected.append(normalize(passage) if normalize is not None else passage)
    return selected, dict(candidate_passages=len(candidates), abstained=abstained,
                           scored_passages=len(selected), passage_cap=100)


def abstract_end_offset(layout, abstract):
    """Locate a unique supplied abstract ending without assuming a header.

    A normalized suffix tolerates PDF line breaks, ligatures and hyphenation.
    The returned offset addresses the original layout, not normalized text.
    Ambiguous matches stay unresolved rather than slicing arbitrary prose.
    """
    fingerprint = normal(abstract)
    if len(fingerprint) < 100:
        return None
    prefix = layout[:60000]
    compact = normal(prefix)
    anchor = next((value for value in [fingerprint, fingerprint[-120:]] if compact.count(value) == 1), None)
    if anchor is None:
        return None
    target = compact.index(anchor)+len(anchor)
    low, high = 0, len(prefix)
    while low < high:
        middle = (low+high)//2
        if len(normal(prefix[:middle])) < target:
            low = middle+1
        else:
            high = middle
    return low


def numbered_bibliography_start(layout):
    """Find an unheaded bibliography from sequential, dated citation entries.

    A lone [1] in scientific prose is not enough. Require entries 1-4 in order,
    multiple publication years, and author-like text following the first label.
    """
    labels=list(re.finditer(r'(?m)^[ \t]*\[(\d{1,3})\][ \t]*',layout))
    for at,match in enumerate(labels):
        if match.group(1)!='1' or match.start()<1500:continue
        run=labels[at:at+4]
        if [m.group(1) for m in run]!=['1','2','3','4']:continue
        if run[-1].start()-match.start()>12000:continue
        first=layout[match.end():match.end()+180]
        author=bool(re.match(r'(?:[A-Z]\.\s*)+[A-ZÀ-Ý]|[A-ZÀ-Ý][A-Za-zÀ-ÿ\-\x27]+(?:\s+[A-Z]\.?)?[, ]',first))
        segment=layout[match.end():min(len(layout),run[-1].end()+900)]
        if author and len(re.findall(r'\b(?:19|20)\d\d\b',segment))>=4:
            return match.start()
    return None


def strip_running_page_matter(layout):
    """Remove repeated page-edge headers/footers; preserve section boundaries."""
    from collections import Counter
    pages=[p.splitlines() for p in layout.split('\f')]
    counts=Counter()
    for lines in pages:
        nonempty=[i for i,line in enumerate(lines) if line.strip()]
        edges=set(nonempty[:3]+nonempty[-3:])
        for value in {lines[i].strip() for i in edges if 8<=len(lines[i].strip())<=180}:
            counts[value]+=1
    protected=re.compile(r'(?i)\b(?:references|bibliography|appendix|appendices|supplementary|supplemental|introduction)\b')
    repeated={v for v,n in counts.items() if n>=3 and not protected.search(v)}
    removed=0;output=[]
    for lines in pages:
        nonempty=[i for i,line in enumerate(lines) if line.strip()]
        edges=set(nonempty[:3]+nonempty[-3:]);keep=[]
        for i,line in enumerate(lines):
            value=line.strip()
            number=bool(re.fullmatch(r'(?:\d{1,8}[-–])?\d{1,5}',value))
            if i in edges and (value in repeated or number):removed+=1
            else:keep.append(line)
        output.append('\n'.join(keep))
    return '\f'.join(output),dict(page_edge_lines_removed=removed,repeated_page_edge_patterns=len(repeated))


def windows(token_ids, size=WINDOW_TOKENS):
    return [token_ids[i:i+size] for i in range(0, len(token_ids), size)]


def fixed_indices(lengths, k=FIXED_WINDOWS):
    """Exactly k complete windows, evenly spaced; never repeat or pad text."""
    import numpy as np
    complete = np.flatnonzero(np.asarray(lengths) == WINDOW_TOKENS)
    if len(complete) < k:
        return None
    chosen = complete[np.linspace(0, len(complete)-1, k).round().astype(int)]
    assert len(set(chosen)) == k
    return chosen


def pool(window_vectors, lengths):
    """Retain window spread as well as the document centroid.

    Token weights prevent a 1-token tail having the weight of 510 tokens.
    Window-distribution moments permit cross-paper comparisons without the
    implicit loss of within-document variation caused by centroid averaging.
    """
    import numpy as np
    x = np.asarray(window_vectors, dtype=np.float64)
    lengths = np.asarray(lengths, dtype=float)
    if x.ndim != 2 or len(x) != len(lengths) or not len(x) or not np.isfinite(x).all():
        raise ValueError('Invalid window vectors')
    if (lengths <= 0).any() or (lengths > WINDOW_TOKENS).any():
        raise ValueError('Invalid token lengths')
    w = lengths/lengths.sum()
    norms = np.linalg.norm(x, axis=1)
    if not (norms > 0).all():
        raise ValueError('Zero window vector')
    z = x/norms[:, None]
    mean = w@x
    return dict(mean=mean, second_moment=float(w@np.sum(x*x, axis=1)),
                unit_mean=w@z, within_window_variance=float(w@np.sum((x-mean)**2, axis=1)))


def pairwise_metrics(means, second_moments, unit_means):
    """Exact equal-paper-pair metrics, with and without within-paper spread."""
    import numpy as np
    x = np.asarray(means, dtype=np.float64)
    u = np.asarray(unit_means, dtype=np.float64)
    n = len(x)
    if n < 2:
        raise ValueError('At least two distinct documents required')
    half = float(np.sum((x-x.mean(0))**2)/(n-1))
    within = np.asarray(second_moments)-np.sum(x*x, axis=1)
    if within.min() < -1e-7:
        raise ValueError('Invalid document second moments')
    z = x/np.linalg.norm(x, axis=1)[:, None]
    centroid_cosine = float(n/(n-1)*(1-np.sum(z.mean(0)**2)))
    squared = np.sum(x*x, axis=1)
    distance_sq = squared[:, None]+squared[None, :]-2*x@x.T
    raw_pair_euclidean = float(np.sqrt(np.maximum(0., distance_sq[np.triu_indices(n, 1)])).mean())
    cross_unit_dot = (np.sum(u.sum(0)**2)-np.sum(u*u))/(n*(n-1))
    return dict(centroid_pair_half_squared=half,
                centroid_pair_euclidean=raw_pair_euclidean,
                centroid_pair_cosine=centroid_cosine,
                cross_window_pair_half_squared=half+float(within.mean()),
                cross_window_pair_cosine=float(1-cross_unit_dot),
                mean_within_document_variance=float(within.mean()))
