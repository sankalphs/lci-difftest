#!/usr/bin/env python3
"""Run one fixture branch with lci on this host and write a normalized JSON.

Usage: local.py <repo_url> <branch> <sha> <out.json> [lci args...]
Runs on Windows (python) and in WSL (python3). Needs git and lci on PATH.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def norm_status(s):
    s = (s or '').lower()
    return {'passed': 'success', 'ok': 'success', 'failed': 'failure'}.get(s, s)


def markers_from(text):
    out = {}
    for line in text.splitlines():
        line = line.rstrip('\r')
        m = MARK.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def main():
    url, branch, sha, out = sys.argv[1:5]
    extra = sys.argv[5:]
    base = os.environ.get('DIFFTEST_WORK') or os.path.join(tempfile.gettempdir(), 'lci-difftest-work')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, branch.replace('/', '_') + '-' + sha[:8])
    if os.path.exists(work):
        def _rw(func, path, _exc):  # git pack files are read-only on Windows
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(work, onexc=_rw) if sys.version_info >= (3, 12) else shutil.rmtree(work, onerror=_rw)
    subprocess.run(['git', 'clone', '-q', '--branch', branch, url, work], check=True)
    # Stay on the branch (as a developer does), so github.ref and branch filters apply.
    subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', branch, sha], check=True)
    # GitHub sees a push that creates the branch; lci runs before that push. Make the branch unpushed.
    subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
    subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], check=True)
    lci = os.environ.get('LCI', 'lci')
    cmd = [lci, 'run', '--json', '--os-policy', 'strict', '--no-cache'] + extra
    t0 = time.time()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    res = {'host': sys.platform, 'cmd': cmd, 'exit': p.returncode, 'seconds': round(time.time() - t0, 1),
           'work': work, 'jobs': {}, 'error': None, 'gaps': [], 'skipped_actions': []}
    try:
        env = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        return
    if env.get('error'):
        res['error'] = env['error']
    r = env.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['gaps'] = full.get('gaps', r.get('gaps', []))
    res['skipped_actions'] = full.get('skipped', r.get('skipped', []))
    for job in full.get('jobs', r.get('jobs', [])):
        wf = job['key'].split('/')[0]
        legs = job.get('legs') or []
        if not legs:
            res['jobs'][wf + '/' + (job.get('name') or job['id'])] = {
                'conclusion': norm_status(job.get('status')), 'reason': job.get('reason', ''),
                'steps': [], 'markers': {}, 'exit_codes': []}
            continue
        for leg in legs:
            steps, marks, codes = [], {}, []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), norm_status(st.get('conclusion') or st.get('status')),
                              st.get('reason', '')])
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):  # -1: no process
                    codes.append(st['exit_code'])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            res['jobs'][wf + '/' + leg.get('name', job['id'])] = {
                'conclusion': norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'error': leg.get('error', ''), 'steps': steps, 'markers': marks, 'exit_codes': codes}
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
