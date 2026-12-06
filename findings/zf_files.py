"""Per-file compare for multi-file fixtures (prefix zf; copy of y_files.py plus error.code).

  python findings/y_files.py local <fixture> [plan|run]   lci per workflow file (Windows host)
  python findings/y_files.py gh <fixture>                 GitHub run conclusion + job conclusions per workflow

Each local run copies the fixture, keeps only one workflow file (plus called*.yml), commits it on
branch fx/<fixture>, and runs lci with --os-policy all.
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'


def out(name):
    d = os.path.join(ROOT, 'out', name)
    os.makedirs(d, exist_ok=True)
    return d


def local(name, mode):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows')) if not f.startswith('called'))
    res = {}
    for f in wfs:
        d = tempfile.mkdtemp(prefix='yfile-')
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        for g in os.listdir(wd):
            if g != f and not g.startswith('called'):
                os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        args = ['lci', mode, '--json', '--os-policy', 'all'] + (['--no-cache'] if mode == 'run' else [])
        p = subprocess.run(args, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        err = (j.get('error') or {}).get('message', ''); code = (j.get('error') or {}).get('code', '')
        jobs = {}
        r = j.get('result') or {}
        for jb in r.get('jobs', []) or []:
            jobs[jb.get('key') or jb.get('id')] = jb.get('status')
        res[f] = {'exit': p.returncode, 'ok': j.get('ok'), 'code': code, 'error': err, 'jobs': jobs}
        print(f, p.returncode, code, err[:140], jobs)
        shutil.rmtree(d, ignore_errors=True)
    json.dump(res, open(os.path.join(out(name), f'files-{mode}.json'), 'w'), indent=1)


def gh(name):
    sha = json.load(open(os.path.join(out(name), 'meta.json')))['sha']
    runs = json.loads(subprocess.run(['gh', 'run', 'list', '-R', REPO, '--branch', 'fx/' + name, '-L', '200',
                                      '--json', 'workflowName,conclusion,status,databaseId,headSha'],
                                     capture_output=True, text=True, check=True).stdout)
    res = {}
    for r in runs:
        if r['headSha'] != sha:
            continue
        jobs = json.loads(subprocess.run(['gh', 'run', 'view', str(r['databaseId']), '-R', REPO, '--json', 'jobs'],
                                         capture_output=True, text=True, check=True).stdout)['jobs']
        f = r['workflowName']
        res[f] = {'run': r['databaseId'], 'status': r['status'], 'conclusion': r['conclusion'],
                  'jobs': {j['name']: j['conclusion'] for j in jobs}}
        print(f, r['databaseId'], r['conclusion'], res[f]['jobs'])
    json.dump(res, open(os.path.join(out(name), 'files-gh.json'), 'w'), indent=1)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == 'local':
        local(name, sys.argv[3] if len(sys.argv) > 3 else 'plan')
    elif cmd == 'gh':
        gh(name)
