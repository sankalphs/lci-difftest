#!/usr/bin/env python3
"""TQ copy of zw_cache.py (scenario tqtask = task with fixtures/tq-task, no toJSON(github)). ZW leg-cache driver (round 2 of zu_cache.py): local repos, several lci runs with one input changed.

Usage: zw_cache.py <work_dir> <scenario>...   (Windows: python; WSL: python3)
Each scenario makes a fresh repo <work_dir>/<scenario> from fixtures/zw-cache (git init with an explicit path),
runs A, A again (must be a cache hit), changes one input (B), runs B, then B with --no-cache.
A stale result: B shows success:cached while B --no-cache fails. Never runs `lci push`.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXDIR = os.path.join(HERE, '..', 'fixtures')
OSP = ['all']
MARK = re.compile(r'^(?:.*?\s)?DIFF::([A-Za-z0-9_.-]+)=(.*?)\s*$', re.M)


def sh(args, cwd=None, check=True, env=None):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    if check and p.returncode:
        raise SystemExit(f'{args}: {p.stderr}')
    return p.stdout.strip()


def git(repo, *a, check=True):
    return sh(['git', '-C', repo] + list(a), check=check)


def rm(p):
    if os.path.exists(p):
        shutil.rmtree(p, onerror=lambda f, q, e: (os.chmod(q, 0o700), f(q)))


def mkrepo(work, scen, fixture='zw-cache', exclude=('.lci.yml', '.zw-secrets')):
    repo = os.path.join(work, scen)
    rm(repo)
    shutil.copytree(os.path.join(FIXDIR, fixture), repo)
    sh(['git', 'init', '-q', '-b', 'main', repo])
    git(repo, 'config', 'core.autocrlf', 'false')
    git(repo, 'config', 'user.name', 'zw')
    git(repo, 'config', 'user.email', 'zw@example.invalid')
    with open(os.path.join(repo, '.git', 'info', 'exclude'), 'a') as f:
        f.write('\n'.join(exclude) + '\n')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'fixture ' + scen)
    return repo


def write(repo, name, text):
    with open(os.path.join(repo, name), 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def lci(work, repo, label, wf, args=(), env_extra=None):
    env = dict(os.environ, LCI_ACTIONS_DIR=os.path.join(work, 'actions'))
    env.update(env_extra or {})
    cmd = ['lci', 'run', '--json', '--os-policy', OSP[0]]
    if wf:
        cmd += ['--workflow', wf]
    cmd += list(args)
    p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    try:
        out = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        print(f'== {label}: exit={p.returncode} no json: {p.stdout[-300:]} {p.stderr[-300:]}')
        return {}
    r = out.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = r
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    warn = [w for w in (out.get('warnings') or r.get('warnings') or []) if 'task cache' in w]
    print(f'== {label}: exit={p.returncode} ok={out.get("ok")} cache={json.dumps(r.get("cache"))} partial={r.get("partial")}')
    if out.get('error'):
        print('   error:', out['error'].get('code'), str(out['error'].get('message'))[:200])
    for w in warn:
        print('   warn:', w[:300])
    for job in full.get('jobs', []):
        for leg in job.get('legs') or [{'name': '-', 'status': job.get('status'), 'reason': job.get('reason')}]:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(MARK.findall(open(lp, encoding='utf-8', errors='replace').read()))
            print(f'   {job["key"]:28} {leg.get("name", ""):26} {leg.get("status")!s:8} {leg.get("reason") or "":20} '
                  f'cached={leg.get("cached", False)} {marks}')
    s = subprocess.run(['lci', 'status', '--json'], cwd=repo, capture_output=True, text=True, encoding='utf-8', env=env)
    try:
        loc = (json.loads(s.stdout).get('result') or {}).get('local') or {}
        print(f'   status local: ok={loc.get("ok")} {str(loc.get("description") or loc.get("summary") or "")[:120]}')
    except Exception:
        print('   status raw:', s.stdout[:200], s.stderr[:200])
    return out


def abab(work, repo, wf, a_args, b_args, a_env=None, b_env=None, change=None):
    lci(work, repo, 'A1', wf, a_args, a_env)
    lci(work, repo, 'A2', wf, a_args, a_env)
    if change:
        change()
        print('   git status:', repr(git(repo, 'status', '--porcelain')))
    lci(work, repo, 'B1', wf, b_args, b_env)
    lci(work, repo, 'B2-nocache', wf, list(b_args) + ['--no-cache'], b_env)


def pr_payload(title, sha):
    return {'action': 'synchronize', 'number': 7,
            'pull_request': {'number': 7, 'title': title, 'merge_commit_sha': sha, 'head': {'ref': 'feature', 'sha': sha},
                             'base': {'ref': 'main', 'sha': sha}}}


def main():
    work = os.path.abspath(sys.argv[1])
    os.makedirs(work, exist_ok=True)
    for scen in sys.argv[2:]:
        print(f'\n######## {scen}')
        if scen in ('task', 'tqtask'):
            OSP[0] = 'strict'
            repo = mkrepo(work, scen, 'tq-task' if scen == 'tqtask' else 'zw-task', exclude=())
            lci(work, repo, 'run1 commit1', None)
            lci(work, repo, 'run2 commit1 again', None)
            write(repo, 'README.md', 'readme 2\n')
            git(repo, 'commit', '-qam', 'WIP: readme only')
            lci(work, repo, 'run3 commit2 (WIP message, README only)', None)
            lci(work, repo, 'run4 commit2 --no-cache', None, ['--no-cache'])
            OSP[0] = 'all'
            continue
        repo = mkrepo(work, scen)
        if scen == 'evfile':
            for t in ('good', 'bad'):
                json.dump(pr_payload(t, git(repo, 'rev-parse', 'HEAD')), open(os.path.join(work, f'ev-{t}.json'), 'w'))
            abab(work, repo, 'evfile.yml', ['--event-file', os.path.join(work, 'ev-good.json')],
                 ['--event-file', os.path.join(work, 'ev-bad.json')])
        elif scen == 'inputs':
            abab(work, repo, 'inputs.yml', ['--event', 'workflow_dispatch', '--inputs', '{"mode":"good"}'],
                 ['--event', 'workflow_dispatch', '--inputs', '{"mode":"bad"}'])
        elif scen == 'tag':
            git(repo, 'tag', 'zw-good')
            git(repo, 'tag', 'zw-bad')
            abab(work, repo, 'tag.yml', ['--tag', 'zw-good'], ['--tag', 'zw-bad'])
        elif scen == 'event':
            abab(work, repo, 'event.yml', ['--event', 'push'], ['--event', 'workflow_dispatch'])
        elif scen == 'secretfile':
            write(repo, '.lci.yml', 'vars:\n  ZW_V: good\n')
            for v in ('good', 'bad'):
                write(work, f's-{v}.env', f'ZW_S={v}\n')
            abab(work, repo, 'secrets.yml', ['--secret-file', os.path.join(work, 's-good.env')],
                 ['--secret-file', os.path.join(work, 's-bad.env')])
        elif scen == 'secretenv':
            write(repo, '.lci.yml', 'vars:\n  ZW_V: good\n')
            abab(work, repo, 'secrets.yml', ['--secret', 'ZW_S'], ['--secret', 'ZW_S'],
                 {'ZW_S': 'good'}, {'ZW_S': 'bad'})
        elif scen == 'lcisecret':
            write(repo, '.lci.yml', 'secret_file: .zw-secrets\nvars:\n  ZW_V: good\n')
            write(repo, '.zw-secrets', 'ZW_S=good\n')
            abab(work, repo, 'secrets.yml', [], [], change=lambda: write(repo, '.zw-secrets', 'ZW_S=bad\n'))
        elif scen == 'vars':
            write(repo, '.lci.yml', 'secret_file: .zw-secrets\nvars:\n  ZW_V: good\n')
            write(repo, '.zw-secrets', 'ZW_S=good\n')
            abab(work, repo, 'secrets.yml', [], [],
                 change=lambda: write(repo, '.lci.yml', 'secret_file: .zw-secrets\nvars:\n  ZW_V: bad\n'))
        elif scen == 'skip':
            write(repo, '.lci.yml', 'os_policy: all\n')
            abab(work, repo, 'skip.yml', [], [],
                 change=lambda: write(repo, '.lci.yml', 'os_policy: all\nskip_jobs: [skip.yml/up]\n'))
        elif scen in ('crlf', 'crlfattr'):
            def flip():
                if scen == 'crlf':
                    git(repo, 'config', 'core.autocrlf', 'true')
                else:
                    with open(os.path.join(repo, '.git', 'info', 'attributes'), 'w') as f:
                        f.write('*.txt text eol=crlf\n')
                os.remove(os.path.join(repo, 'ci', 'data.txt'))
                git(repo, 'checkout', '--', 'ci/data.txt')
                print('   data.txt has CR:', b'\r' in open(os.path.join(repo, 'ci', 'data.txt'), 'rb').read())
            abab(work, repo, 'crlf.yml', [], [], change=flip)
        elif scen == 'tagref':
            abab(work, repo, 'tagref.yml', [], [], change=lambda: git(repo, 'tag', 'broken'))
        elif scen == 'needsnum':
            lci(work, repo, 'run1', 'needsnum.yml')
            lci(work, repo, 'run2', 'needsnum.yml')
        elif scen in ('hashuntracked', 'hashignored'):
            def add():
                if scen == 'hashignored':
                    with open(os.path.join(repo, '.git', 'info', 'exclude'), 'a') as f:
                        f.write('*.extra\n')
                write(repo, os.path.join('ci', 'new.extra'), 'x\n')
            abab(work, repo, 'hash.yml', [], [], change=add)
        elif scen == 'failed':
            for f in os.listdir(os.path.join(repo, '.github', 'workflows')):
                if f != 'failed.yml':
                    git(repo, 'rm', '-q', os.path.join('.github', 'workflows', f))
            write(repo, 'f.txt', 'bad\n')
            git(repo, 'commit', '-qam', 'f bad')
            lci(work, repo, 'run1 (f fails)', None)
            write(repo, 'f.txt', 'ok\n')
            write(repo, 'p.txt', 'bad\n')
            git(repo, 'commit', '-qam', 'fix f, break p')
            lci(work, repo, 'run2 --failed (new commit)', None, ['--failed'])
            st = json.loads(sh(['lci', 'status', '--json'], cwd=repo, check=False))
            loc = (st.get('result') or {}).get('local') or {}
            print('   status after --failed:', {k: loc.get(k) for k in ('ok', 'full', 'description', 'full_ok', 'full_description', 'full_run_id')})
            lci(work, repo, 'run3 full', None)
        else:
            raise SystemExit('unknown scenario ' + scen)


if __name__ == '__main__':
    main()
