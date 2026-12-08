"""Per-file load compare for WO load fixtures (based on xd_files.py).

  python findings/wo_files.py local <fixture>   lci plan per case file (Windows host), keeps only the callees it uses
  python findings/wo_files.py run <fixture> <file>...  lci run --json --parallel 1 on chosen case files (Windows host)
  python findings/wo_files.py gh <fixture>      GitHub result per workflow file path (after the harness pushed fx/<fixture>)
  python findings/wo_files.py cmp <fixture>     table: case | GitHub | lci
"""
import json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'
USES = re.compile(r'uses:\s*\./\.github/workflows/(called-[\w.-]+\.yml)')


def out(name):
    d = os.path.join(ROOT, 'out', name)
    os.makedirs(d, exist_ok=True)
    return d


def cases(src):
    wd = os.path.join(src, '.github', 'workflows')
    return sorted(f for f in os.listdir(wd) if not f.startswith('called-'))


def local(name, only=None, mode='plan'):
    src = os.path.join(ROOT, 'fixtures', name)
    res = {}
    for f in (only or cases(src)):
        d = tempfile.mkdtemp(prefix='wo-')
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        keep = {f} | set(USES.findall(open(os.path.join(wd, f), encoding='utf-8').read()))
        for g in os.listdir(wd):
            if g not in keep:
                os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        args = ['lci', mode, '--json', '--os-policy', 'all'] + (['--parallel', '1', '--no-cache'] if mode == 'run' else [])
        p = subprocess.run(args, cwd=d, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-400:] + p.stderr[-400:]}
        e = j.get('error') or {}
        r = j.get('result') or {}
        if mode == 'run':
            print(json.dumps([(jb.get('key'), jb.get('status'), jb.get('reason'), jb.get('error')) for jb in r.get('jobs', [])])[:600])
        res[f] = {'exit': p.returncode, 'ok': j.get('ok'), 'code': e.get('code', ''), 'error': e.get('message', ''),
                  'gaps': json.dumps(r.get('gaps', ''))[:300], 'raw': j.get('raw', '')}
        print(f, p.returncode, e.get('code', ''), (e.get('message', '') or j.get('raw', ''))[:160])
        shutil.rmtree(d, ignore_errors=True)
    json.dump(res, open(os.path.join(out(name), f'files-{"local" if mode == "plan" else "run"}.json'), 'w'), indent=1)


def gh(name):
    sha = json.load(open(os.path.join(out(name), 'meta.json')))['sha']
    runs = json.loads(subprocess.run(['gh', 'api', f'repos/{REPO}/actions/runs?head_sha={sha}&per_page=100'],
                                     capture_output=True, text=True, check=True).stdout)['workflow_runs']
    res = {}
    for r in runs:
        f = os.path.basename(r['path'])
        pr = subprocess.run(['gh', 'api', f'repos/{REPO}/actions/runs/{r["id"]}/jobs'], capture_output=True, text=True)
        jobs = {j['name']: j['conclusion'] for j in json.loads(pr.stdout).get('jobs', [])} if pr.returncode == 0 else {}
        res[f] = {'run': r['id'], 'status': r['status'], 'conclusion': r['conclusion'], 'jobs': jobs}
        print(f, r['id'], r['status'], r['conclusion'], jobs)
    json.dump(res, open(os.path.join(out(name), 'files-gh.json'), 'w'), indent=1)


def cmp(name):
    loc = json.load(open(os.path.join(out(name), 'files-local.json')))
    g = json.load(open(os.path.join(out(name), 'files-gh.json')))
    for f in sorted(loc):
        gr = g.get(f, {})
        gs = 'refused' if gr.get('conclusion') == 'failure' and not gr.get('jobs') else (
            'NO RUN' if not gr else 'ran:' + ','.join(f'{k}={v}' for k, v in gr['jobs'].items()))
        ls = 'refused' if loc[f]['exit'] != 0 else 'ok'
        flag = '' if (gs == 'refused') == (ls == 'refused') else '  <-- DIFF'
        print(f'{f:28} gh={gs:40} lci={ls}{flag}  {loc[f]["error"][:110]}')


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        local(sys.argv[2], sys.argv[3:], 'run')
    else:
        {'local': local, 'gh': gh, 'cmp': cmp}[sys.argv[1]](sys.argv[2])
