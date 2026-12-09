#!/usr/bin/env python3
"""TQ: replay the real zt-events payloads (out/zt-events/<run>.event.json) with `lci run --event-file` and compare the
DIFF:: markers with the GitHub run (out/zt-events/<run>.json). For #185 / #186.

Usage (from D:\\Coding\\lci-difftest): python findings/tq_zt.py <repo> <out.json> [run-id...]
<repo>: a clone (remote origin = sankalphs/lci-difftest) at 35fa7f0c (zt-events.yml), with local tags/branches
made by this script. LCI = env LCI (main build). Private LCI_STATE_DIR/LCI_ACTIONS_DIR must be set by the caller.
"""
import glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'out', 'zt-events')
LCI = os.environ.get('LCI', 'lci')
MARK = re.compile(r'DIFF::([A-Za-z0-9_.-]+)=(.*?)\s*$', re.M)
KEYS = ['event_name', 'action', 'ref', 'ref_name', 'ref_type', 'sha', 'head_ref', 'base_ref', 'event_ref', 'env_ref',
        'env_sha', 'env_head_ref']


def gh_markers(rid):
    d = json.load(open(os.path.join(EV, rid + '.json'), encoding='utf-8'))
    jobs = d.get('jobs') if isinstance(d.get('jobs'), dict) else {}
    m = {}
    for j in jobs.values():
        m.update(j.get('markers') or {})
    return m or d.get('markers') or {}


def run(repo, rid):
    ev = os.path.join(EV, rid + '.event.json')
    cmd = [LCI, 'run', '--json', '--os-policy', 'all', '--no-cache', '--parallel', '1', '--event-file', ev]
    p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        d = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {'exit': p.returncode, 'raw': (p.stdout + p.stderr)[-400:]}
    out = {'exit': p.returncode, 'ok': d.get('ok')}
    if d.get('error'):
        out['error'] = [d['error'].get('code'), (d['error'].get('message') or '')[:300]]
    r = d.get('result') or {}
    log_dir = r.get('log_dir') or ''
    rj = os.path.join(log_dir, 'result.json')
    full = json.load(open(rj, encoding='utf-8')) if os.path.exists(rj) else r
    marks, jobs = {}, []
    for job in full.get('jobs', []):
        for leg in job.get('legs') or [{'name': '-', 'status': job.get('status'), 'reason': job.get('reason')}]:
            jobs.append((job.get('key'), leg.get('name'), leg.get('status'), leg.get('reason')))
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(MARK.findall(open(lp, encoding='utf-8', errors='replace').read()))
    out['jobs'] = jobs
    out['markers'] = marks
    return out


def main():
    repo, outp = sys.argv[1], sys.argv[2]
    ids = sys.argv[3:] or sorted(os.path.basename(f)[:-11] for f in glob.glob(os.path.join(EV, '*.event.json')))
    res = {}
    for rid in ids:
        g = gh_markers(rid)
        r = run(repo, rid)
        r['gh'] = g
        diff = {k: (g.get(k), r.get('markers', {}).get(k)) for k in KEYS if k in g and g.get(k) != r.get('markers', {}).get(k)}
        r['diff'] = diff
        res[rid] = r
        print(rid, g.get('event_name'), g.get('action'), 'exit', r.get('exit'), r.get('error', ''), 'jobs', r.get('jobs'),
              'DIFF' if diff else 'MATCH', json.dumps(diff)[:400], flush=True)
    json.dump(res, open(outp, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
