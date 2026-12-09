#!/usr/bin/env python3
"""Run lci for a pull request replay in a clone of the PR head branch (prefix k).

Usage: pr_local.py <repo_url> <head_branch> <head_sha> <merge_sha> <pr_number> <out.json> <mode> [lci args...]
mode: pr    -> detach at the merge commit, lci run --pr <n>
      ef    -> detach at the merge commit, lci run --event-file <file> (file = first lci arg)
      plain -> stay on the head branch, lci run --event pull_request
Runs on Windows (python) and in WSL (python3). Normalizes like local.py.
"""
import json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
from local import markers_from, norm_status  # noqa: E402


def rmtree(p):
    def _rw(func, path, _exc):
        os.chmod(path, 0o700)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=_rw)
    else:
        shutil.rmtree(p, onerror=_rw)


def main():
    url, branch, head, merge, n, out, mode = sys.argv[1:8]
    extra = sys.argv[8:]
    base = os.environ.get('DIFFTEST_WORK') or os.path.join(tempfile.gettempdir(), 'lci-difftest-work')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, 'pr-' + branch.replace('/', '_') + '-' + mode)
    if os.path.exists(work):
        rmtree(work)
    g = ['git', '-C', work]
    # tp: the PR branches are deleted; build the clone from the pull head ref and the merge sha.
    subprocess.run(['git', 'init', '-q', work], check=True)
    subprocess.run(g + ['remote', 'add', 'origin', url], check=True)
    subprocess.run(g + ['fetch', '-q', 'origin', f'refs/pull/{n}/head:refs/remotes/origin/{branch}', merge], check=True)
    subprocess.run(g + ['checkout', '-q', '-B', branch, head], check=True)
    subprocess.run(g + ['branch', '-q', '--set-upstream-to', f'origin/{branch}'], check=True)
    # headpr / iso: stay on the head branch, no prefetch (lci fetches the pull refs itself).
    if mode not in ('headpr', 'iso'):
        subprocess.run(g + ['fetch', '-q', 'origin', f'refs/pull/{n}/head'], check=True)
    if mode in ('pr', 'ef'):
        subprocess.run(g + ['checkout', '-q', '--detach', merge], check=True)
    lci = os.environ.get('LCI', 'lci')
    cmd = [lci, 'run', '--json', '--os-policy', 'strict', '--no-cache']
    if mode in ('pr', 'headpr'):
        cmd += ['--pr', n]
    elif mode == 'iso':
        cmd += ['--pr', n, '--isolate']
    elif mode == 'ef':
        cmd += ['--event-file', extra.pop(0)]
    else:
        cmd += ['--event', 'pull_request']
    cmd += extra
    t0 = time.time()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    res = {'host': sys.platform, 'cmd': cmd, 'exit': p.returncode, 'seconds': round(time.time() - t0, 1),
           'work': work, 'jobs': {}, 'error': None, 'gaps': [], 'skipped_actions': [], 'replay': None}
    try:
        env = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        return
    if env.get('error'):
        res['error'] = env['error']
    r = env.get('result') or {}
    res['replay'] = r.get('replay')
    log_dir = r.get('log_dir') or ''
    res['log_dir'] = log_dir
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
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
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
