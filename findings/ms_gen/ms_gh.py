#!/usr/bin/env python3
"""GitHub side of ms-cat-inv: more than 100 runs, so page by page. ms_gh.py <fixture>"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); REPO = 'repos/sankalphs/lci-difftest'
api = lambda p, raw=False: (lambda s: s if raw else json.loads(s))(subprocess.run(['gh', 'api', p], check=True, capture_output=True, text=True, errors='replace').stdout)
fx = sys.argv[1]; m = json.load(open(f'{ROOT}/out/{fx}/meta.json')); runs = []
for pg in (1, 2, 3): runs += api(f'{REPO}/actions/runs?head_sha={m["sha"]}&per_page=100&page={pg}')['workflow_runs']
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z '); MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$'); res = {}
for r in runs:
    f = os.path.basename(r['path']); e = res[f] = {'url': r['html_url'], 'status': r['status'], 'c': r['conclusion'], 'jobs': {}, 'm': {}}
    for j in api(f'{REPO}/actions/runs/{r["id"]}/jobs?per_page=100')['jobs']:
        e['jobs'][j['name']] = j['conclusion']
        if j['conclusion'] not in (None, 'skipped'):
            try: log = api(f'{REPO}/actions/jobs/{j["id"]}/logs', True)
            except subprocess.CalledProcessError: log = ''
            e['log'] = log[-1500:]
            for l in log.splitlines():
                k = MARK.match(TS.sub('', l))
                if k: e['m'][k.group(1)] = k.group(2)
json.dump(res, open(f'{ROOT}/out/{fx}/gh_all.json', 'w'), indent=1)
print(len(runs), 'runs', {k: sum(v['status'] == k for v in res.values()) for k in {v['status'] for v in res.values()}})
