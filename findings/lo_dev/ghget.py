#!/usr/bin/env python3
"""ghget.py FIXTURE...: the stored GitHub runs (lc_index.json) as LO_WORK/gh/<fixture>.json, for lo_run.py show."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D, linux_host as H  # noqa: E402,F401
W = os.path.join(os.environ['LO_WORK'], 'gh'); os.makedirs(W, exist_ok=True)
ix = json.load(open(os.path.join(ROOT, 'findings', 'lc_index.json')))
for n in sys.argv[1:]:
    o = os.path.join(W, n + '.json')
    if os.path.exists(o) or n not in ix:
        continue
    res = {'jobs': {}, 'runs': []}
    for i in ix[n]['runs']:
        r = D.api(f'repos/{D.REPO}/actions/runs/{i}'); res['runs'].append(r['html_url'])
        for j in D.api(f'repos/{D.REPO}/actions/runs/{i}/jobs?per_page=100&filter=latest')['jobs']:
            if D.job_os(j.get('labels') or []) not in ('linux', 'other'):
                continue
            marks = {}
            if j.get('conclusion') not in ('skipped', None):
                try:
                    log = D.sh(['gh', 'api', f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs'])
                except Exception:
                    log = ''
                marks = dict(m.groups() for m in (D.MARK.match(D.TS.sub('', l.rstrip('\r'))) for l in log.splitlines()) if m)
            res['jobs'][os.path.basename(r['path']) + '/' + j['name']] = {'conclusion': j['conclusion'], 'markers': marks}
    json.dump(res, open(o, 'w'))
