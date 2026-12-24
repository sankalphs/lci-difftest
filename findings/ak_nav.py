#!/usr/bin/env python3
"""From the answer to the log and to a repeat. Usage: ak_nav.py <fixture> [flags of the first run...]   Env as ak_run.py
Runs the fixture, then for each failure of the answer: the hint, `logs`, `trace --job`, `plan --job`, `run --job` with the job name of the answer; then `run --failed`."""
import json, shlex, sys
import ak_run as R


def j(w, a):
    c, o, e = R.lci(w, a)
    try:
        return c, json.loads(o)
    except ValueError:
        return c, {'ok': None, 'error': {'code': 'NOJSON', 'message': (o + e)[:200]}}


def names(r):
    return sorted((x['key'], l['index'], l['status'], l['reason']) for x in r['jobs'] for l in (x.get('legs') or [{'index': '-', 'status': x['status'], 'reason': x['reason']}]) if x['reason'] != 'skip:not-selected')


w = R.clone(sys.argv[1], '-nav')
c, d = j(w, ['run', '--json'] + sys.argv[2:])
r = d['result']
bad = [n for n in names(r) if n[2] not in ('success', 'skipped')]
print('run', c, 'failures', len(r['failures']), 'omitted', r['failures_omitted'], 'bad legs', len(bad))
listed = {x['key'] for x in []}
lc, ld = j(w, ['list', '--json'])
print('list', json.dumps(ld.get('result'))[:600])
seen = set()
for f in r['failures']:
    key, run = f['job'], r['run_id']
    if f['hint'].startswith('lci '):
        a = shlex.split(f['hint'])[1:]
        c1, d1 = j(w, a + ['--json'])
        res = d1.get('result') or {}
        ok = res.get('step') == f['step'] and res.get('leg') == f['leg'] and res.get('status') in ('failure', 'cancelled') and res.get('total_lines', 0) >= len(f['tail'])
        print('hint', key, f['leg'], f['step'], 'exit', c1, 'right step' if ok else ('WRONG', json.dumps(d1)[:400]))
    else:
        print('hint', key, f['hint'][:160])
    if key in seen:
        continue
    seen.add(key)
    for a in (['logs', key], ['trace', '--job', key], ['trace', '--job', key, '--status', 'failure'], ['plan', '--job', key], ['run', '--no-cache', '--job', key]):
        c1, d1 = j(w, a + ['--json'])
        if d1.get('error') and d1['error']['code'] != 'run.job_failed':
            print('   ', shlex.join(a), 'exit', c1, d1['error']['code'], d1['error']['message'][:160], '| hint', d1['error'].get('hint', '')[:160])
        elif a[0] == 'run':
            print('   ', shlex.join(a), 'exit', c1, names(d1['result']))
c, d = j(w, ['run', '--json'] + sys.argv[2:])
c, d = j(w, ['run', '--failed', '--json'] + [x for x in sys.argv[2:]])
print('failed: exit', c, d.get('error') and d['error']['code'])
if d.get('result'):
    print('  legs run by --failed:', [n for n in names(d['result']) if n[2] != 'skipped'])
    print('  bad legs of the full run:', bad)
