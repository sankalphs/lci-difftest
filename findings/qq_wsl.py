#!/usr/bin/env python3
"""QQ helper, runs inside WSL: sync ~/qq-w from the Windows scratch repo and run lci.

Usage: qq_wsl.py <src repo (/mnt/c/...)> <branch|-> <sha> <out.json> [lci args...]
The WSL repo has origin = GitHub and the same refs/remotes/origin/*, local branches and tags
as the source repo, so lci sees the same push state (before = refs/remotes/origin/<branch>).
"""
import json
import os
import re
import subprocess
import sys

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
URL = 'https://github.com/sankalphs/lci-difftest.git'


def g(work, *a, check=True):
    return subprocess.run(['git', '-C', work] + list(a), check=check, capture_output=True, text=True)


def main():
    src, branch, sha, out = sys.argv[1:5]
    extra = sys.argv[5:]
    work = os.path.expanduser('~/qq-w')
    if not os.path.isdir(os.path.join(work, '.git')):
        subprocess.run(['git', 'init', '-q', work], check=True)
        g(work, 'config', 'core.autocrlf', 'false')
        g(work, 'remote', 'add', 'origin', URL)
    g(work, 'checkout', '-q', '--detach', check=False)
    g(work, 'fetch', '-q', '--prune', '--update-head-ok', src,
      '+refs/heads/*:refs/heads/*', '+refs/remotes/origin/*:refs/remotes/origin/*', '+refs/tags/*:refs/tags/*')
    if branch == '-':
        g(work, 'checkout', '-q', '-f', '--detach', sha)
    else:
        g(work, 'checkout', '-q', '-f', '-B', branch, sha)
    g(work, 'clean', '-q', '-fdx')
    env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
    cmd = ['lci', 'run', '--json', '--parallel', '1', '--no-cache'] + extra
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    res = {'cmd': cmd, 'exit': p.returncode, 'markers': {}, 'legs': {}, 'warnings': None, 'error': None}
    try:
        envl = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        return
    res['error'] = envl.get('error')
    r = envl.get('result') or {}
    res['warnings'] = r.get('warnings')
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    for job in full.get('jobs', r.get('jobs', [])):
        for leg in job.get('legs') or []:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        m = MARK.match(line.strip('\r'))
                        if m:
                            marks[m.group(1)] = m.group(2)
            res['legs'][leg.get('name', job.get('id'))] = {'status': leg.get('status'), 'n': len(marks)}
            for k, v in marks.items():
                res['markers'].setdefault(k, v)
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
