#!/usr/bin/env python3
"""bench_small.py <rounds> [case...] : bench-steps200 (200 echo steps) and bench-jobs60 (60 jobs of one step) on GitHub.
Writes out/bench-small/github.json: times in seconds, of the API, which gives whole seconds."""
import json, os, statistics as st, sys, time
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D, linux_host  # noqa: E402,F401
T = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
res = []
for rnd in range(int(sys.argv[1])):
    for n in sys.argv[2:] or ('bench-steps200', 'bench-jobs60'):
        D.publish(n)
        m, r = D.meta(n), None
        while not r or r['status'] != 'completed':
            time.sleep(6)
            r = (D.api(f'repos/{D.REPO}/actions/runs?head_sha={m["sha"]}')['workflow_runs'] or [None])[0]
        J = D.api(f'repos/{D.REPO}/actions/runs/{r["id"]}/jobs?per_page=100')['jobs']
        s, e = [T(j['started_at']) for j in J], [T(j['completed_at']) for j in J]
        q = [a - T(j['created_at']) for a, j in zip(s, J)]
        res.append({'case': n, 'round': rnd + 1, 'url': r['html_url'], 'conclusion': r['conclusion'], 'jobs': len(J), 'steps': sum(len(j['steps']) for j in J),
                    'push_to_end': round(max(e) - m['pushed'], 1), 'first_start_to_end': max(e) - min(s), 'queue_median': st.median(q), 'queue_max': max(q),
                    'job_seconds': sum(b - a for a, b in zip(s, e)), 'job_median': st.median(b - a for a, b in zip(s, e)),
                    'most_at_once': max(sum(a <= x < b for a, b in zip(s, e)) for x in s)})
        print(res[-1], flush=True)
os.makedirs(D.ROOT + '/out/bench-small', exist_ok=True)
json.dump(res, open(D.ROOT + '/out/bench-small/github%s.json' % ('-' + sys.argv[2] if sys.argv[2:] else ''), 'w'), indent=1)
