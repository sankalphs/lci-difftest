#!/usr/bin/env python3
"""Clone a published fixture and run lci on it. Usage: ak_run.py <fixture> <mode> [job-id...]
mode full = one `lci run --json` of all jobs; jobs = one run per job (--job); text = as jobs, without --json.
Env: LCI (binary), AK_OUT (folder for the answers), DIFFTEST_WORK (folder for the clones)."""
import json, os, re, shutil, signal, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/sankalphs/lci-difftest.git'
BAD = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^AWS_|^GIT_(AUTHOR|COMMITTER|EDITOR)', re.I)


def env():
    return {k: v for k, v in os.environ.items() if not BAD.search(k)}


def clone(fx, tag=''):
    base = os.path.realpath(os.environ['DIFFTEST_WORK'])
    w = os.path.join(base, 'ak-by', fx + tag)
    if os.path.exists(w):
        assert os.path.realpath(w).startswith(base + os.sep)
        shutil.rmtree(w)
    b = 'fx/' + fx
    subprocess.run(['git', 'clone', '-q', '--single-branch', '--branch', b, URL, w], check=True, env=env())
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], check=True, env=env())
    subprocess.run(['git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/' + b], check=True, env=env())
    return w


def lci(w, args, limit=600):
    p = subprocess.Popen([os.environ['LCI']] + args, cwd=w, env=env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, start_new_session=True)
    try:
        o, e = p.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGINT)
        try:
            o, e = p.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            o, e = p.communicate()
    return p.returncode, o.decode('utf-8', 'surrogateescape'), e.decode('utf-8', 'surrogateescape')


if __name__ == '__main__':
    fx, mode, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
    out = os.path.join(os.environ['AK_OUT'], fx)
    os.makedirs(out, exist_ok=True)
    w = clone(fx, '-' + mode)
    if not ids:
        ids = [c['id'] for c in json.load(open(os.path.join(ROOT, 'findings', 'ak_cases.json'))) if 'ak-' + c['group'] == fx]
    if mode == 'full':
        c, o, e = lci(w, ['run', '--json', '--no-cache'], 3000)
        open(out + '/full.json', 'w', errors='surrogateescape').write(o)
        print(fx, c, len(o), e[-300:])
    else:
        for i in ids:
            a = ['run', '--no-cache', '--job', 'ci.yml/' + i] + (['--json'] if mode == 'jobs' else [])
            c, o, e = lci(w, a)
            open(f'{out}/{i}.{"json" if mode == "jobs" else "txt"}', 'w', errors='surrogateescape').write(o + ('' if mode == 'jobs' else '\n--stderr--\n' + e))
            print(fx, i, c, len(o), e[-200:].replace('\n', ' '), flush=True)
