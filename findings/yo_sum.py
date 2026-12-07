"""Summarize an `lci run --json` output file: ok, exit, error, parity, gaps, warnings, jobs/legs.

Usage: python yo_sum.py <run.json> [exit_code]
"""
import json
import sys

raw = open(sys.argv[1], encoding='utf-8', errors='replace').read()
code = sys.argv[2] if len(sys.argv) > 2 else '?'
try:
    d = json.loads(raw[raw.index('{'):])
except Exception as e:  # noqa: BLE001
    print('exit', code, 'unparsable:', raw[:300].replace('\n', ' '))
    sys.exit(0)
r = d.get('result') or {}
err = d.get('error')
print('exit', code, 'ok', d.get('ok'), 'error', json.dumps(err)[:300] if err else None)
p = r.get('parity') or {}
print('parity', p.get('status'), 'gaps', [(g['kind'], g['id'], g.get('job'), g.get('reason')) for g in r.get('gaps') or []])
for w in r.get('warnings') or []:
    print('warn', w[:220])
if r.get('missing_secrets'):
    print('missing_secrets', r['missing_secrets'])
for j in r.get('jobs') or []:
    legs = ['%s:%s/%s' % (lg.get('name') or lg.get('index'), lg.get('status'), lg.get('reason') or '') for lg in j.get('legs') or []]
    print('job', j.get('key'), j.get('status'), j.get('reason') or '', legs)
