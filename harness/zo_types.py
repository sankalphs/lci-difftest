#!/usr/bin/env python3
"""Per-activity plan check for zo-types (after zo_pub.py publish+collect): for every PR activity (step), the set of
pull_request workflows that GitHub ran vs `lci plan --json --event-file <real payload of that activity>` (merge_commit_sha
set to the final merge commit, which a clone can fetch). Windows only. Usage: zo_types.py <fixture>"""
import json, os, subprocess, sys, tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D  # noqa: E402

name = sys.argv[1]
od = D.out_dir(name)
st = json.load(open(os.path.join(od, 'zo_state.json')))
runs = json.load(open(os.path.join(od, 'gh_runs.json'), encoding='utf-8'))
steps = st['steps']


def ts(r):
    return datetime.strptime(r['created'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()


groups = {}
for r in runs:
    if r['event'] != 'pull_request':
        continue
    i = max(k for k, s in enumerate(steps) if s['t'] - 20 <= ts(r)) if any(s['t'] - 20 <= ts(r) for s in steps) else 0
    g = groups.setdefault(i, {'runs': [], 'payload': None, 'action': None, 'urls': []})
    g['runs'].append(r['path'])
    g['urls'].append(r['url'])
    g['action'] = g['action'] or r['action']
    if r['payload'] and not g['payload']:
        g['payload'] = r['payload']

final = st['pr_api']['merge_commit_sha']
work = os.path.join(tempfile.gettempdir(), 'lci-difftest-work', 'zo-types-plan')
if not os.path.exists(work):
    subprocess.run(['git', 'clone', '-q', '--branch', st['head'], D.URL, work], check=True)
subprocess.run(['git', '-C', work, 'fetch', '-q', 'origin', f'refs/pull/{st["number"]}/merge', f'refs/pull/{st["number"]}/head'], check=True)
subprocess.run(['git', '-C', work, 'checkout', '-q', '--detach', final], check=True)
lines = [f'# {name} per activity', '']
for i in sorted(groups):
    g = groups[i]
    step = steps[i]['step']
    if not g['payload']:
        lines.append(f'- step {i} {step}: action={g["action"]} GitHub ran {sorted(g["runs"])}; no payload captured')
        continue
    p = json.loads(json.dumps(g['payload']))
    raw_merge = p['pull_request'].get('merge_commit_sha')
    p['pull_request']['merge_commit_sha'] = final
    ev = os.path.join(od, f'payload-{i}.json')
    json.dump(p, open(ev, 'w', encoding='utf-8'))
    out = subprocess.run(['lci', 'plan', '--json', '--event-file', ev], cwd=work, capture_output=True, text=True, encoding='utf-8')
    doc = json.loads(out.stdout)
    if not doc.get('ok'):
        lines.append(f'- step {i} {step}: lci error {json.dumps(doc.get("error"))[:300]}')
        continue
    sel = sorted(w['file'] for w in doc['result']['workflows'] if w['status'] != 'skip')
    gh = sorted(set(g['runs']))
    notes = {w['file']: w.get('filter_notes') for w in doc['result']['workflows']}
    diff = sorted(set(sel) ^ set(gh))
    lines.append(f'- step {i} {step}: action={p.get("action")} raw merge_commit_sha={raw_merge} '
                 f'{"MATCH" if not diff else "DIFF " + str(diff)}\n  - GitHub: {gh}\n  - lci:    {sel}\n  - urls: {g["urls"][:3]}')
    for f in diff:
        lines.append(f'  - notes {f}: {notes.get(f)}')
open(os.path.join(od, 'types_report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
print('\n'.join(lines))
