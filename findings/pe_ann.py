#!/usr/bin/env python3
"""python3 findings/pe_ann.py <fixture>: GitHub runs (conclusion, jobs) with annotations of refused files."""
import json, re, subprocess, sys
R = 'repos/sankalphs/lci-difftest'
def api(p):
    return json.loads(subprocess.run(['gh', 'api', p], capture_output=True, text=True).stdout or '{}')
for n in sys.argv[1:]:
    g = json.load(open(f'out/{n}/gh.json'))
    for r in g['runs']:
        d = api(f"{R}/actions/runs/{r['id']}")
        s = api(f"{R}/check-suites/{d['check_suite_id']}/check-runs?per_page=50").get('check_runs', [])
        a = [x['message'] for c in s for x in api(f"{R}/check-runs/{c['id']}/annotations") if c['output'].get('annotations_count')]
        jobs = api(f"{R}/actions/runs/{r['id']}/jobs").get('total_count')
        msg = ''
        if not jobs:
            h = subprocess.run(['curl', '-sL', r['url']], capture_output=True, text=True).stdout
            msg = ' | '.join(dict.fromkeys(re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', m)).strip() for m in re.findall(r'(?s)<annotation-message[^>]*>(.*?)</annotation-message>', h)))
        print(r['path'].split('/')[-1], d['conclusion'], 'jobs', jobs, r['id'], a or '', msg[:600])
