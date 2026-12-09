#!/usr/bin/env python3
"""TK: lci load verdict per workflow file (one file per temp repo, `lci plan --json`).

python findings/tk_plan.py <fixture> [glob]   -> out/<fixture>/tk-plan.json {file: {ok, error}}
Files that start with '_' (callees) stay in every copy. Private LCI_STATE_DIR under %TEMP%/tk-plan-state.
"""
import fnmatch, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
TMP = tempfile.gettempdir()


def rm(p):
    def _rw(func, path, _exc):
        os.chmod(path, 0o700)
        func(path)
    if os.path.exists(p):
        shutil.rmtree(p, onerror=_rw)


def main(fx, pat='*'):
    src = os.path.join(ROOT, 'fixtures', fx)
    wfd = os.path.join(src, '.github', 'workflows')
    files = sorted(f for f in os.listdir(wfd) if fnmatch.fnmatch(f, pat) and not f.startswith('_'))
    env = dict(os.environ, LCI_STATE_DIR=os.path.join(TMP, 'tk-plan-state'),
               LCI_ACTIONS_DIR=os.path.join(TMP, 'tk-plan-actions'),
               GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
    res = {}
    for f in files:
        work = os.path.join(TMP, 'tk-plan', f)
        rm(work)
        shutil.copytree(src, work)
        wd = os.path.join(work, '.github', 'workflows')
        for g in os.listdir(wd):
            if g != f and not g.startswith('_'):
                os.remove(os.path.join(wd, g))
        g = ['git', '-C', work]
        subprocess.run(g + ['-c', 'core.autocrlf=false', 'init', '-q', '-b', 'fx/' + fx], check=True)
        subprocess.run(g + ['-c', 'core.autocrlf=false', 'add', '-A'], check=True)
        subprocess.run(g + ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'x'], check=True)
        p = subprocess.run(['lci', 'plan', '--json', '--os-policy', 'all'], cwd=work, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', env=env)
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'ok': False, 'error': {'message': 'bad json: ' + p.stdout[-300:] + p.stderr[-300:]}}
        err = j.get('error') or {}
        jobs = []
        for wf in (j.get('result') or {}).get('workflows') or []:
            for jb in wf.get('jobs') or []:
                jobs.append([jb.get('id'), [lg.get('name') for lg in jb.get('legs') or []]])
        res[f] = {'ok': j.get('ok'), 'error': err.get('message') or '', 'detail': err.get('details'), 'jobs': jobs}
        print(f, j.get('ok'), (err.get('message') or '')[:200], json.dumps(err.get('details'))[:300] if err else '')
        rm(work)
    rm(os.path.join(TMP, 'tk-plan'))
    os.makedirs(os.path.join(ROOT, 'out', fx), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, 'out', fx, 'tk-plan.json'), 'w', encoding='utf-8'), indent=1,
              ensure_ascii=False)


if __name__ == '__main__':
    main(*sys.argv[1:])
