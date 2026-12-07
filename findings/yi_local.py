#!/usr/bin/env python3
"""YI: run lci for a closed pull request replay (Windows: python, WSL: python3).
Usage: yi_local.py <repo_url> <head_branch> <sha> <pr_number> <out.json> <mode> [extra lci args...]
mode: ef    -> detach at <sha>, lci run --event-file <file> (file = first extra arg)
      pr    -> detach at <sha>, lci run --pr <n>
      efiso -> stay on the head branch, lci run --event-file <file> --isolate
      plan* -> same as the mode after 'plan', but lci plan --json (whole envelope saved)
Fetches refs/pull/<n>/merge, refs/pull/<n>/head and <sha> (failures are recorded, not fatal).
The raw lci envelope goes to <out>.env.json."""
import json, os, shutil, stat, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
from local import markers_from, norm_status  # noqa: E402


def rmtree(p):
    def onerr(f, path, _):
        os.chmod(path, stat.S_IWRITE)
        f(path)
    shutil.rmtree(p, onerror=onerr)


def main():
    url, branch, sha, n, out, mode = sys.argv[1:7]
    extra = sys.argv[7:]
    base = os.environ.get('DIFFTEST_WORK') or os.path.join(tempfile.gettempdir(), 'lci-difftest-work')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, 'yi-' + branch.replace('/', '_') + '-' + mode)
    if os.path.exists(work):
        rmtree(work)
    g = ['git', '-C', work]
    for attempt in range(3):
        if subprocess.run(['git', '-c', 'http.postBuffer=1048576', 'clone', '-q', '--branch', branch, url, work]).returncode == 0:
            break
        if os.path.exists(work):
            rmtree(work)
        time.sleep(10)
    notes = []
    for spec in ([f'refs/pull/{n}/merge', f'refs/pull/{n}/head'], [sha]):
        p = subprocess.run(['git', '-c', 'http.postBuffer=1048576', '-C', work, 'fetch', '-q', 'origin'] + spec, capture_output=True, text=True)
        notes.append(f'fetch {spec}: {p.returncode} {p.stderr.strip()[:200]}')
    plan = mode.startswith('plan')
    m = mode[4:] if plan else mode
    if m in ('ef', 'pr'):
        subprocess.run(g + ['checkout', '-q', '--detach', sha], check=True)
    lci = os.environ.get('LCI', 'lci')
    cmd = [lci, 'plan', '--json'] if plan else [lci, 'run', '--json', '--os-policy', 'strict', '--no-cache']
    if m == 'pr':
        cmd += ['--pr', n]
    elif m in ('ef', 'efiso'):
        cmd += ['--event-file', extra.pop(0)]
        if m == 'efiso':
            cmd.append('--isolate')
    cmd += extra
    t0 = time.time()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    open(out + '.env.json', 'w', encoding='utf-8').write(p.stdout + '\n' + p.stderr)
    res = {'host': sys.platform, 'cmd': cmd, 'exit': p.returncode, 'seconds': round(time.time() - t0, 1),
           'work': work, 'notes': notes, 'jobs': {}, 'error': None, 'gaps': [], 'replay': None}
    try:
        env = json.loads(p.stdout)
    except Exception:
        res['error'] = {'code': 'bad json', 'message': p.stdout[-800:] + p.stderr[-800:]}
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        return
    if env.get('error'):
        res['error'] = env['error']
    r = env.get('result') or {}
    res['replay'] = r.get('replay')
    if plan:
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        return
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['gaps'] = full.get('gaps', r.get('gaps', []))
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
                steps.append([st.get('name'), norm_status(st.get('conclusion') or st.get('status')), st.get('reason', '')])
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
