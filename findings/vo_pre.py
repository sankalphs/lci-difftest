#!/usr/bin/env python3
"""VO local runner (copy of yw_pre.py, keeps failed step log tails): lci per workflow file (or whole fixture) with --parallel 1.

  python findings/yw_pre.py <fixture_dir> <out.json> [whole|perfile] [glob]
Works on Windows (python) and in WSL (python3, /mnt paths). Writes {file: {exit, error, jobs: {leg: {...}}}}.
"""
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def markers_from(text):
    out = {}
    for line in text.splitlines():
        m = MARK.match(line.rstrip('\r'))
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _rw(func, path, _exc):
    os.chmod(path, 0o700)
    func(path)


def run(src, keep, name):
    base = os.path.join(os.path.expanduser('~'), 'vo-pre') if sys.platform != 'win32' else tempfile.gettempdir()
    os.makedirs(base, exist_ok=True)
    d = tempfile.mkdtemp(prefix='vo-', dir=base)
    try:
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        if keep is not None:
            for g in os.listdir(wd):
                if g not in keep:
                    os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        subprocess.run(git + ['remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'], check=True)
        lci = os.environ.get('LCI', 'lci')
        p = subprocess.run([lci, 'run', '--json', '--no-cache', '--os-policy', 'strict', '--parallel', '1'],
                           cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        res = {'exit': p.returncode, 'error': None, 'jobs': {}}
        try:
            env = json.loads(p.stdout)
        except Exception:
            res['error'] = 'bad json: ' + p.stdout[-600:] + p.stderr[-600:]
            return res
        res['error'] = env.get('error')
        r = env.get('result') or {}
        log_dir = r.get('log_dir') or ''
        full = r
        rj = os.path.join(log_dir, 'result.json')
        if os.path.exists(rj):
            full = json.load(open(rj, encoding='utf-8'))
        for job in full.get('jobs', []):
            for leg in job.get('legs') or [{'name': job.get('name') or job['id'], 'status': job.get('status'),
                                            'steps': []}]:
                steps, marks = [], {}
                for st in leg.get('steps') or []:
                    steps.append([st.get('name'), st.get('outcome') or st.get('status'), st.get('reason', '')])
                    lp = os.path.join(log_dir, st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        txt = open(lp, encoding='utf-8', errors='replace').read()
                        marks.update(markers_from(txt))
                        if (st.get('outcome') or st.get('status')) != 'success':
                            steps[-1].append(txt[-700:])
                    if (st.get('outcome') or st.get('status')) != 'success':
                        steps[-1].append({k: v for k, v in st.items() if k not in ('log',)})
                res['jobs'][job['key'].split('/')[0] + '/' + leg.get('name', '')] = {
                    'status': leg.get('status'), 'error': leg.get('error', ''), 'steps': steps, 'markers': marks}
        return res
    finally:
        shutil.rmtree(d, onexc=_rw) if sys.version_info >= (3, 12) else shutil.rmtree(d, onerror=_rw)


def main():
    src, out = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else 'perfile'
    pat = sys.argv[4] if len(sys.argv) > 4 else '*'
    name = os.path.basename(os.path.normpath(src))
    files = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows')) if fnmatch.fnmatch(f, pat))
    res = {}
    if mode == 'whole':
        res['*'] = run(src, None, name)
    else:
        for f in files:
            res[f] = run(src, {f}, name)
            print(f, res[f]['exit'], (res[f]['error'] or {}).get('code') if isinstance(res[f]['error'], dict)
                  else res[f]['error'], flush=True)
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
