#!/usr/bin/env python3
"""TQ copy of zu_cache.py. ZU leg-cache driver: run lci several times on a throwaway clone and show cache hits.

Usage: zu_cache.py <work_dir> <scenario> [phase]
Runs on Windows (python) and in WSL (python3). Never runs `lci push`.
Scenarios:
  attempt     run, plain run, --rerun last (github.run_attempt read inline/composite/script/toJSON)
  pushrange   run with origin/<branch>, run again, delete origin/<branch>, run again
  skipwt      skip-worktree flag.txt=ok, run, restore committed flag.txt, run
  assume      same with --assume-unchanged
  venv        LCI_PYTHON_VENV=0 run, plain run
  remote      phase 1: clone + run + run; phase 2/3: run again (move tags in between)
"""
import json, os, re, shutil, subprocess, sys

URL = 'https://github.com/sankalphs/lci-difftest.git'
FIX = {'attempt': 'zu-cache', 'pushrange': 'zu-cache', 'skipwt': 'zu-cache', 'assume': 'zu-cache',
       'venv': 'zu-cache', 'remote': 'zu-remote2'}
WF = {'attempt': 'attempt.yml', 'pushrange': 'pushrange.yml', 'skipwt': 'content.yml', 'assume': 'content.yml',
      'venv': 'venv.yml', 'remote': 'remote.yml'}
MARK = re.compile(r'^(?:.*?\s)?DIFF::([A-Za-z0-9_.-]+)=(.*?)\s*$', re.M)


def git(repo, *a, check=True):
    p = subprocess.run(['git', '-C', repo] + list(a), capture_output=True, text=True, encoding='utf-8')
    if check and p.returncode:
        raise SystemExit(f'git {a}: {p.stderr}')
    return p.stdout.strip()


def clone(work, scen):
    repo = os.path.join(work, scen)
    if os.path.exists(repo):
        shutil.rmtree(repo, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    br = 'fx/' + FIX[scen]
    subprocess.run(['git', 'clone', '-q', '-c', 'core.autocrlf=false', '-b', br, URL, repo], check=True)
    git(repo, 'config', 'user.name', 'zu')
    git(repo, 'config', 'user.email', 'zu@example.invalid')
    return repo


def lci_run(work, scen, repo, label, args=(), env_extra=None):
    env = dict(os.environ, LCI_ACTIONS_DIR=os.path.join(work, 'actions'))
    env.update(env_extra or {})
    cmd = ['lci', 'run', '--json', '--os-policy', 'strict', '--workflow', WF[scen]] + list(args)
    p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    out = json.loads(p.stdout)
    with open(os.path.join(work, f'{scen}-{label}.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    r = out.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = r
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    print(f'== {scen} {label}: exit={p.returncode} ok={out.get("ok")} cache={json.dumps(r.get("cache"))} '
          f'run_number/attempt={[(w.get("run_number"), w.get("run_attempt")) for w in (full.get("workflow_runs") or [])]}')
    if out.get('error'):
        print('   error:', json.dumps(out['error'])[:400])
    for job in full.get('jobs', []):
        for leg in job.get('legs') or [{'name': '-', 'status': job.get('status'), 'reason': job.get('reason')}]:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(MARK.findall(open(lp, encoding='utf-8', errors='replace').read()))
            print(f'   {job["key"]:40} {leg.get("name", ""):28} {leg.get("status")!s:8} '
                  f'{leg.get("reason") or "":22} cached={leg.get("cached", False)} mode={leg.get("mode", "")} {marks}')
    s = subprocess.run(['lci', 'status', '--json'], cwd=repo, capture_output=True, text=True, encoding='utf-8', env=env)
    try:
        sj = json.loads(s.stdout).get('result') or {}
        loc = sj.get('local') or {}
        print(f'   status: local={json.dumps({k: loc.get(k) for k in ("ok", "status", "conclusion", "state", "clean") if k in loc})} '
              f'keys={sorted(sj.keys())}')
    except Exception:
        print('   status raw:', s.stdout[:300], s.stderr[:300])
    return out


def main():
    work, scen = sys.argv[1], sys.argv[2]
    phase = sys.argv[3] if len(sys.argv) > 3 else '1'
    os.makedirs(work, exist_ok=True)
    repo = os.path.join(work, scen)
    if scen == 'attempt':
        repo = clone(work, scen)
        lci_run(work, scen, repo, 'run1')
        lci_run(work, scen, repo, 'run2')
        lci_run(work, scen, repo, 'rerun', ['--rerun', 'last'])
    elif scen == 'pushrange':
        repo = clone(work, scen)
        lci_run(work, scen, repo, 'run1-existing')
        lci_run(work, scen, repo, 'run2-existing')
        git(repo, 'update-ref', '-d', 'refs/remotes/origin/fx/' + FIX[scen])
        print('   deleted refs/remotes/origin/fx/zu-cache; status:', repr(git(repo, 'status', '--porcelain')))
        lci_run(work, scen, repo, 'run3-newbranch')
        lci_run(work, scen, repo, 'run4-newbranch-nocache', ['--no-cache'])
    elif scen in ('skipwt', 'assume'):
        repo = clone(work, scen)
        flag = '--skip-worktree' if scen == 'skipwt' else '--assume-unchanged'
        git(repo, 'update-index', flag, 'flag.txt')
        with open(os.path.join(repo, 'flag.txt'), 'w', newline='\n') as f:
            f.write('ok\n')
        print('   flag.txt=ok,', flag, 'status:', repr(git(repo, 'status', '--porcelain', '--untracked-files=normal',
                                                         '--ignore-submodules=none')))
        lci_run(work, scen, repo, 'run1-modified')
        git(repo, 'update-index', '--no' + flag[1:], 'flag.txt')
        git(repo, 'checkout', '--', 'flag.txt')
        print('   restored committed flag.txt:', open(os.path.join(repo, 'flag.txt')).read().strip(),
              'status:', repr(git(repo, 'status', '--porcelain')))
        lci_run(work, scen, repo, 'run2-committed')
    elif scen == 'venv':
        repo = clone(work, scen)
        lci_run(work, scen, repo, 'run1-venv0', env_extra={'LCI_PYTHON_VENV': '0'})
        lci_run(work, scen, repo, 'run2-default')
        lci_run(work, scen, repo, 'run3-default-nocache', ['--no-cache'])
    elif scen == 'remote':
        if phase == '1':
            repo = clone(work, scen)
            lci_run(work, scen, repo, 'run1')
            lci_run(work, scen, repo, 'run2')
        else:
            lci_run(work, scen, repo, 'phase' + phase)
    else:
        raise SystemExit('unknown scenario ' + scen)


if __name__ == '__main__':
    main()
