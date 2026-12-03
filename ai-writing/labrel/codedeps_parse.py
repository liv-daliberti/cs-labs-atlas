"""Dependency manifests -> normalised package names (PEP 503; import names mapped to distributions; npm/cargo/R/CMake kept with a prefix)."""
import json
import re

MANIFEST_RX = re.compile(r'(^|/)(requirements[^/]*\.txt|setup\.py|setup\.cfg|pyproject\.toml|environment[^/]*\.ya?ml|conda[^/]*\.ya?ml|Pipfile|package\.json|Cargo\.toml|go\.mod|CMakeLists\.txt|DESCRIPTION)$')
IMPORT_TO_DIST = {'sklearn': 'scikit-learn', 'cv2': 'opencv-python', 'pil': 'pillow', 'yaml': 'pyyaml', 'bs4': 'beautifulsoup4', 'skimage': 'scikit-image',
                  'dateutil': 'python-dateutil', 'attr': 'attrs', 'google-protobuf': 'protobuf', 'opencv-python-headless': 'opencv-python', 'torch': 'torch',
                  'pytorch': 'torch', 'tensorflow-gpu': 'tensorflow', 'tensorflow-cpu': 'tensorflow', 'faiss-gpu': 'faiss', 'faiss-cpu': 'faiss',
                  'hydra': 'hydra-core', 'tf-nightly': 'tensorflow', 'lightning': 'pytorch-lightning', 'jax-cuda12-plugin': 'jax'}
SKIP = {'python', 'pip', 'setuptools', 'wheel', 'conda', 'nodejs', 'r-base', 'cmake', 'make', 'git'}
REQ = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._\-]*)\s*(\[[^\]]*\])?\s*([<>=!~;@ ].*)?$')


def pep503(n):
    n = re.sub(r'[-_.]+', '-', n.strip().lower())
    return IMPORT_TO_DIST.get(n, n)


def _req_lines(lines, kind='py'):
    out = []
    for ln in lines:
        ln = ln.split('#')[0].strip()
        if not ln or ln.startswith(('-', 'git+', 'http', '.', '/')):
            m = re.search(r'#egg=([A-Za-z0-9._\-]+)', ln)
            if m:
                out.append((kind, ln, pep503(m.group(1))))
            continue
        m = REQ.match(ln)
        if m and m.group(1).lower() not in SKIP:
            out.append((kind, ln, pep503(m.group(1))))
    return out


def parse_manifest(path, txt):
    base = path.rsplit('/', 1)[-1]
    low = base.lower()
    out = []
    if low.startswith('requirements') and low.endswith('.txt'):
        out = _req_lines(txt.splitlines())
    elif low == 'setup.py':
        for blk in re.findall(r'(?:install_requires|extras_require|setup_requires|tests_require)\s*=\s*(\[[^\]]*\]|\{.*?\})', txt, re.S):
            out += _req_lines(re.findall(r'[\'"]([^\'"]+)[\'"]', re.sub(r'[\'"][^\'"]*[\'"]\s*:', '', blk)))
    elif low == 'setup.cfg':
        m = re.search(r'install_requires\s*=\s*\n?((?:[ \t]+.*\n?)+)', txt)
        if m:
            out = _req_lines(m.group(1).splitlines())
    elif low == 'pyproject.toml':
        for blk in re.findall(r'(?:^|\n)\s*(?:dependencies|requires)\s*=\s*\[(.*?)\]', txt, re.S):
            out += _req_lines(re.findall(r'[\'"]([^\'"]+)[\'"]', blk))
        m = re.search(r'\[(?:tool\.poetry\.dependencies|tool\.poetry\.dev-dependencies)\]\n(.*?)(?:\n\[|\Z)', txt, re.S)
        if m:
            out += _req_lines(re.findall(r'^([A-Za-z0-9._\-]+)\s*=', m.group(1), re.M))
    elif low.endswith(('.yml', '.yaml')):
        in_pip = False
        for ln in txt.splitlines():
            s = ln.strip()
            if s.startswith('- pip:'):
                in_pip = True; continue
            if s.startswith('- '):
                s = s[2:].strip()
                s = re.sub(r'^[\w\-]+::', '', s)
                if ':' in s:
                    continue
                m = re.match(r'([A-Za-z0-9._\-]+)\s*([=<>!].*)?$', s)
                if m and m.group(1).lower() not in SKIP:
                    out.append(('py', s, pep503(m.group(1))))
    elif low == 'pipfile':
        m = re.search(r'\[packages\]\n(.*?)(?:\n\[|\Z)', txt, re.S)
        if m:
            out = _req_lines(re.findall(r'^([A-Za-z0-9._\-]+)\s*=', m.group(1), re.M))
    elif low == 'package.json':
        try:
            j = json.loads(txt)
            for sec in ('dependencies', 'devDependencies'):
                out += [('npm', k, 'npm:' + k.lower()) for k in (j.get(sec) or {})]
        except Exception:
            pass
    elif low == 'cargo.toml':
        m = re.search(r'\[dependencies\]\n(.*?)(?:\n\[|\Z)', txt, re.S)
        if m:
            out = [('cargo', k, 'cargo:' + k.lower()) for k in re.findall(r'^([A-Za-z0-9_\-]+)\s*=', m.group(1), re.M)]
    elif low == 'go.mod':
        out = [('go', k, 'go:' + k.lower()) for k in re.findall(r'^\s*(?:require\s+)?([a-z0-9.\-]+\.[a-z]+/[^\s]+)\s+v', txt, re.M | re.I)]
    elif low == 'cmakelists.txt':
        out = [('cmake', k, 'cmake:' + k.lower()) for k in re.findall(r'find_package\(\s*([A-Za-z0-9_]+)', txt, re.I) if k.lower() not in ('threads',)]
    elif low == 'description':
        for fld in ('Depends', 'Imports'):
            m = re.search(rf'^{fld}:\s*((?:.+\n?)(?:[ \t].*\n?)*)', txt, re.M)
            if m:
                out += [('r', k, 'r:' + k.lower()) for k in re.findall(r'([A-Za-z][A-Za-z0-9.]+)', re.sub(r'\([^)]*\)', '', m.group(1))) if k not in ('R',)]
    return out
