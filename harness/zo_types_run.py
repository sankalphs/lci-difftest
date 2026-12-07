#!/usr/bin/env python3
"""After zo_types.py: lci run --event-file payload-<i>.json per activity (Windows, the zo-types-plan clone) and compare
selected markers of each workflow that ran with GitHub's markers of the same activity. Usage: zo_types_run.py zo-types"""
import json, os, subprocess, sys, tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D  # noqa: E402
from local import markers_from  # noqa: E402

KEYS = ['action', 'ref', 'base_ref', 'head_ref', 'pr_base_ref', 'pr_draft', 'pr_state', 'label', 'chg_base', 'chg_title',
        'ev_number', 'pr_head_sha']
name = sys.argv[1]
od = D.out_dir(name)
st = json.load(open(os.path.join(od, 'zo_state.json')))
runs = json.load(open(os.path.join(od, 'gh_runs.json'), encoding='utf-8'))
steps = st['steps']
work = os.path.join(tempfile.gettempdir(), 'lci-difftest-work', 'zo-types-plan')


def ts(r):
    return datetime.strptime(r['created'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()


out = []
for i in range(len(steps)):
    ev = os.path.join(od, f'payload-{i}.json')
    if not os.path.exists(ev):
        continue
    gh = {}
    for r in runs:
        if r['event'] == 'pull_request' and max([k for k, s in enumerate(steps) if s['t'] - 20 <= ts(r)] or [0]) == i:
            gh[r['path']] = r['jobs'].get('j (windows-latest)', {}).get('markers', {})
    p = subprocess.run(['lci', 'run', '--json', '--no-cache', '--event-file', ev], cwd=work, capture_output=True, text=True, encoding='utf-8')
    doc = json.loads(p.stdout)
    r = doc.get('result') or {}
    full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
    diffs = []
    for job in full['jobs']:
        wf = job['key'].split('/')[0]
        for leg in job.get('legs') or []:
            if 'windows' not in leg.get('name', ''):
                continue
            m = {}
            for s in leg.get('steps') or []:
                lp = os.path.join(r['log_dir'], s.get('log') or '')
                if s.get('log') and os.path.isfile(lp):
                    m.update(markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            g = gh.get(wf)
            if g is None:
                diffs.append(f'{wf}: only in lci')
                continue
            for k in KEYS:
                if k in g and g.get(k) != m.get(k):
                    diffs.append(f'{wf} {k}: GitHub={g.get(k)!r} lci={m.get(k)!r}')
    out.append(f'- step {i} {steps[i]["step"]}: ' + ('MATCH' if not diffs else '; '.join(diffs)))
print('\n'.join(out))
open(os.path.join(od, 'types_run_report.md'), 'w', encoding='utf-8').write('\n'.join(out))
