#!/usr/bin/env python3
"""VX: probe one repository state with lci (Windows python or WSL python3).

Usage: vx_probe.py <repo-dir> <out.json> [--norun] [lci args...]
Runs `lci plan --json [args]` and (unless --norun) `lci run --json --parallel 1 --no-cache [args]` in <repo-dir>.
Writes: plan workflows (file, filter, status, reason, notes), plan git facts, run jobs with DIFF:: markers.
"""
import json, os, re, subprocess, sys

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def lci(repo, *args):
    p = subprocess.run([os.environ.get('LCI', 'lci'), *args], cwd=repo, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    try:
        return json.loads(p.stdout)
    except Exception:
        return {'raw': p.stdout[-1500:], 'stderr': p.stderr[-1500:], 'exit': p.returncode}


def main():
    repo, out = sys.argv[1:3]
    rest = sys.argv[3:]
    norun = '--norun' in rest
    extra = [a for a in rest if a != '--norun']
    res = {'host': sys.platform}
    head = subprocess.run(['git', '-C', repo, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    res['head'] = head
    pj = lci(repo, 'plan', '--json', *extra)
    r = pj.get('result') or {}
    res['plan_error'] = pj.get('error') or pj.get('raw')
    res['plan_git'] = {k: v for k, v in r.items() if k in ('git', 'event', 'branch', 'diff_base', 'changed_files', 'filter_branch', 'replay')}
    res['wf'] = {w.get('file'): {'filter': w.get('filter'), 'status': w.get('status'), 'reason': w.get('reason'),
                                 'notes': w.get('filter_notes')} for w in r.get('workflows', [])}
    if not norun:
        rj = lci(repo, 'run', '--json', '--parallel', '1', '--no-cache', *extra)
        rr = rj.get('result') or {}
        res['run_error'] = rj.get('error') or rj.get('raw')
        log_dir = rr.get('log_dir') or ''
        full = {}
        p = os.path.join(log_dir, 'result.json')
        if os.path.exists(p):
            full = json.load(open(p, encoding='utf-8'))
        jobs = {}
        for job in full.get('jobs', rr.get('jobs', [])):
            marks = {}
            for leg in job.get('legs') or []:
                for st in leg.get('steps') or []:
                    lp = os.path.join(log_dir, st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                            m = MARK.match(line.rstrip('\r'))
                            if m:
                                marks[m.group(1)] = m.group(2)
            jobs[job['key']] = {'status': job.get('status'), 'reason': job.get('reason', ''), 'markers': marks}
        res['jobs'] = jobs
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('probe', head[:8], len(res['wf']), 'workflows', 'plan_error' if res['plan_error'] else '', flush=True)


if __name__ == '__main__':
    main()
