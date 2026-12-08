#!/usr/bin/env python3
"""WB driver: run lci several times on one persistent clone (lci state survives) and print markers.

Usage:
  wb_tool.py lci <work> <fixture> <label> [--fresh] [--ref <git ref to checkout>] -- [lci run args...]
  wb_tool.py gh <run_id> [attempt]        jobs and markers of a GitHub run attempt
  wb_tool.py ghlist <branch> [event]      recent GitHub runs of a branch
Runs on Windows (python) and in WSL (python3). Never runs `lci push`.
"""
import json, os, re, shutil, subprocess, sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass
REPO = 'sankalphs/lci-difftest'
URL = 'https://github.com/' + REPO + '.git'
MARK = re.compile(r'^(?:[^\n]*?[ \t])?DIFF::([A-Za-z0-9_.-]+)=([^\n]*?)[ \t\r]*$', re.M)
GENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}


def git(repo, *a, check=True):
    p = subprocess.run(['git', '-C', repo] + list(a), capture_output=True, text=True, encoding='utf-8',
                       env=dict(os.environ, **GENV))
    if check and p.returncode:
        raise SystemExit(f'git {a}: {p.stderr}')
    return p.stdout.strip()


def clone(work, fx):
    repo = os.path.join(work, fx)
    if os.path.exists(repo):
        shutil.rmtree(repo, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    subprocess.run(['git', 'clone', '-q', '-c', 'core.autocrlf=false', '--no-single-branch', '-b', 'fx/' + fx, URL, repo],
                   check=True, env=dict(os.environ, **GENV))
    git(repo, 'config', 'user.name', 'wb')
    git(repo, 'config', 'user.email', 'wb@example.invalid')
    # an unpushed branch, as the harness does (no upstream)
    git(repo, 'branch', '--unset-upstream', check=False)
    return repo


def show_result(out, p):
    r = out.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = r
    rj = os.path.join(log_dir, 'result.json')
    if log_dir and os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    print(f'   exit={p.returncode} ok={out.get("ok")} full={r.get("full")} event={full.get("event")} run_id={r.get("run_id")} '
          f'runs={[(w.get("workflow"), w.get("run_number"), w.get("run_attempt")) for w in (full.get("workflow_runs") or [])]}')
    if out.get('error'):
        print('   error:', json.dumps(out['error'])[:600])
    for job in full.get('jobs', []):
        legs = job.get('legs') or [{'name': '-', 'status': job.get('status'), 'reason': job.get('reason')}]
        for leg in legs:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(MARK.findall(open(lp, encoding='utf-8', errors='replace').read()))
            print(f'   {job["key"]:34} {leg.get("name", ""):22} {leg.get("status")!s:9} {leg.get("reason") or "":20} '
                  f'cached={leg.get("cached", False)} {marks}')


def cmd_lci(argv):
    work, fx, label = argv[:3]
    rest = argv[3:]
    lci_args = []
    if '--' in rest:
        i = rest.index('--')
        rest, lci_args = rest[:i], rest[i + 1:]
    os.makedirs(work, exist_ok=True)
    repo = os.path.join(work, fx)
    if '--fresh' in rest or not os.path.exists(repo):
        repo = clone(work, fx)
    if '--ref' in rest:
        ref = rest[rest.index('--ref') + 1]
        git(repo, 'checkout', '-q', ref)
    print(f'== {fx} {label}: lci run {" ".join(lci_args)}  (HEAD {git(repo, "rev-parse", "--short", "HEAD")})')
    cmd = ['lci', 'run', '--json', '--parallel', '1'] + lci_args
    p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        out = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        print('   raw:', p.stdout[-800:], p.stderr[-800:])
        return
    with open(os.path.join(work, f'{fx}-{label}.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    show_result(out, p)


def gh(*a):
    return subprocess.run(['gh'] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace').stdout


def cmd_gh(argv):
    rid = argv[0]
    att = argv[1] if len(argv) > 1 else None
    path = f'repos/{REPO}/actions/runs/{rid}' + (f'/attempts/{att}' if att else '')
    run = json.loads(gh('api', path))
    print(f'== gh run {rid} attempt {run.get("run_attempt")} event={run.get("event")} status={run.get("status")} '
          f'conclusion={run.get("conclusion")} run_number={run.get("run_number")} title={run.get("display_title")!r} '
          f'triggering_actor={(run.get("triggering_actor") or {}).get("login")}')
    jobs = json.loads(gh('api', path + '/jobs?per_page=100'))['jobs']
    log = gh('run', 'view', rid, '-R', REPO, '--log') if not att else gh('run', 'view', rid, '-R', REPO, '--attempt', att, '--log')
    bymarks = {}
    for line in log.splitlines():
        parts = line.split('\t', 2)
        if len(parts) < 3:
            continue
        body = re.sub(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ', '', parts[2])
        m = re.match(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$', body)
        if m:
            bymarks.setdefault(parts[0], {})[m.group(1)] = m.group(2)
    for j in sorted(jobs, key=lambda j: j['name']):
        print(f'   {j["name"]:34} {str(j.get("conclusion")):10} job_attempt={j.get("run_attempt")} '
              f'steps={len(j.get("steps") or [])} {bymarks.get(j["name"], {})}')


def cmd_ghlist(argv):
    br = argv[0]
    ev = argv[1] if len(argv) > 1 else ''
    q = f'repos/{REPO}/actions/runs?branch={br}&per_page=20' + (f'&event={ev}' if ev else '')
    for r in json.loads(gh('api', q))['workflow_runs']:
        print(r['id'], r['event'], r['run_attempt'], r['status'], r['conclusion'], r['name'], repr(r['display_title']),
              r['head_sha'][:10])


def gh_marks(rid, att=None):
    log = gh('run', 'view', rid, '-R', REPO, '--log') if not att else gh('run', 'view', rid, '-R', REPO, '--attempt', att, '--log')
    out = {}
    for line in log.splitlines():
        parts = line.split('\t', 2)
        if len(parts) < 3:
            continue
        body = re.sub(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ', '', parts[2])
        m = re.match(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$', body)
        if m:
            out.setdefault(parts[0], {})[m.group(1)] = m.group(2)
    return out


def lci_marks(jpath):
    out = json.load(open(jpath, encoding='utf-8'))
    log_dir = (out.get('result') or {}).get('log_dir') or ''
    full = json.load(open(os.path.join(log_dir, 'result.json'), encoding='utf-8'))
    res = {}
    for job in full.get('jobs', []):
        for leg in job.get('legs') or []:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(MARK.findall(open(lp, encoding='utf-8', errors='replace').read()))
            res[leg.get('name') or job['key']] = marks
    return res


def cmd_cmp(argv):
    """cmp <gh_run_id> <lci json> [job]: markers of GitHub vs lci, per job name."""
    g = gh_marks(argv[0])
    lc = lci_marks(argv[1])
    jobs = [argv[2]] if len(argv) > 2 else sorted(set(g) | set(lc))
    for j in jobs:
        a, b = g.get(j, {}), lc.get(j, {})
        diffs = [(k, a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
        print(f'-- {j}: {"MATCH" if not diffs else str(len(diffs)) + " diffs"} ({len(a)} gh, {len(b)} lci markers)')
        for k, x, y in diffs:
            print(f'   {k}: gh={x!r} lci={y!r}')


if __name__ == '__main__':
    {'lci': cmd_lci, 'gh': cmd_gh, 'ghlist': cmd_ghlist, 'cmp': cmd_cmp}[sys.argv[1]](sys.argv[2:])
