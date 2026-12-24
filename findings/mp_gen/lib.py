"""Helpers for the mp fixtures (repositories that develop actions). MP_NPM: folder with new/ and old/ node_modules (npm i, see build.py)."""
import json, os, shutil, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NPM = os.environ.get('MP_NPM', '')


def write(fx, files, cfg=None):
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.isdir(d):
        shutil.rmtree(d)
    for p, t in files.items():
        q = os.path.join(d, p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, 'wb') as f:
            f.write(t if isinstance(t, bytes) else t.encode())
    if cfg:
        open(os.path.join(d, 'difftest.json'), 'w').write(json.dumps(cfg))
    return d


REQ = "import {createRequire as __cr} from 'node:module'; const require=__cr(import.meta.url);"


def esbuild(src, which='new', fmt='esm', minify=True):
    """Bundle src (text) with the toolkit in <which>/node_modules; returns the bytes."""
    d = os.path.join(NPM, which)
    a = [os.path.join(NPM, 'new/node_modules/.bin/esbuild'), '--bundle', '--platform=node', '--target=node20', '--format=' + fmt,
         '--legal-comments=none', '--loader=ts', '--log-level=error', '--sourcefile=index.ts']
    if minify:
        a.append('--minify')
    if fmt == 'esm':
        a.append('--banner:js=' + REQ)
    return subprocess.run(a, cwd=d, input=src.encode(), check=True, capture_output=True).stdout


def wf(name, jobs, head='on: push'):
    out = [f'name: {name}', head, 'jobs:']
    for k, v in jobs.items():
        out.append(f'  {k}:')
        if 'runs-on:' not in v:
            out += ['    runs-on: ubuntu-latest', '    timeout-minutes: 4']
        out += ['    ' + l if l else l for l in v.strip('\n').split('\n')]
    return '\n'.join(out) + '\n'
