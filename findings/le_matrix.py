#!/usr/bin/env python3
"""Matrix place x fault for one workflow: le_matrix.py <repo> <state dir> <hosts,comma> <faults,comma> [--good] [lci args...]
Faults of le_proxy.py for the hosts; also none (unshare -rn) and down (dead proxy). --good: a last run with the good network.
Environment: LCI, LE_CA (folder with ca.crt, ca.key, bundle.crt), LE_LIMIT. Prints one block per fault."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
repo, state, hosts, faults = sys.argv[1:5]
rest = sys.argv[5:]
good = '--good' in rest
args = [a for a in rest if a != '--good']
LCI, CA = os.environ['LCI'], os.environ.get('LE_CA')


def tree(p):
    n, size, names = 0, 0, []
    for r, ds, fs in os.walk(p):
        if r.count(os.sep) - p.count(os.sep) < 3:
            names += [os.path.relpath(os.path.join(r, d), p) for d in ds]
        n += len(fs)
        size += sum(os.lstat(os.path.join(r, f)).st_size for f in fs)
    return '%d files %.1f MB %s' % (n, size / 1e6, sorted(names)[:14])


def one(f):
    cmd = [sys.executable, os.path.join(HERE, 'le_run.py'), '--state', state, '--cwd', repo, '--limit', os.environ.get('LE_LIMIT', '100'), '--log']
    if f in ('none', 'down'):
        cmd.append('--' + f)
    elif f != 'good':
        ft, _, first = f.partition('@')
        r = [{'host': h, 'fault': ft} for h in hosts.split(',')]
        if first:
            r = [dict(x, first=int(first)) for x in r]
        cmd += ['--rules', json.dumps(r)]
        if ft.startswith('page'):
            cmd += ['--ca', CA]
    out = subprocess.run(cmd + ['--', LCI, 'run', '--json'] + args, capture_output=True, text=True).stdout
    i, tail = out.find('{"schema"'), out[out.find('LE exit'):].strip()
    print('\n### fault', f, '|', tail.split('\n')[0])
    try:
        d = json.JSONDecoder().raw_decode(out[i:])[0]
    except ValueError:
        print('  no JSON:', out[-600:])
        return
    r = d.get('result') or {}
    p = os.path.join(r.get('log_dir') or '-', 'result.json')
    full = json.load(open(p)) if os.path.exists(p) else r
    e = d.get('error') or {}
    print('  ok=%s code=%s parity=%s gaps=%s' % (d['ok'], e.get('code'), (r.get('parity') or {}).get('status'), [g['id'] + '=' + g['reason'] for g in r.get('gaps') or []]))
    if e and e.get('code') != 'run.job_failed':
        print('  error:', e.get('message', '')[:700], '| hint:', e.get('hint', '')[:300])
    for w in d.get('warnings') or r.get('warnings') or []:
        print('  warning:', w[:400])
    for j in full.get('jobs', []):
        for l in j.get('legs') or [{'status': j.get('status'), 'reason': j.get('reason')}]:
            print('  job', j['key'], l.get('status'), l.get('reason') or '', 'cached' if l.get('cached') else '', (l.get('error') or '')[:300])
            for s in l.get('steps') or []:
                lp = os.path.join(r.get('log_dir', ''), s.get('log') or '-')
                txt = open(lp, errors='replace').read() if os.path.isfile(lp) else ''
                m = [x for x in txt.splitlines() if x.startswith('DIFF::') or 'could not' in x or '##[error]' in x or '##[warning]' in x]
                if m or s.get('outcome') not in ('success', None):
                    print('    -', s.get('name'), s.get('outcome'), s.get('reason') or '', '|', (s.get('error') or '')[:500])
                    for x in m[:5]:
                        print('        ', x[:500])
    for x in r.get('failures') or []:
        print('  failure:', x.get('code'), '|', x.get('error', '')[:300], '| fix:', x.get('fix', ''), '| hint:', x.get('hint', '')[:200])
    con = [x.split(' ', 1)[1] for x in tail.split('\n')[1:] if 'CONNECT' in x]
    print('  connections:', dict((c, con.count(c)) for c in con))
    print('  tools:', tree(os.path.join(state, 'tools')))


for f in faults.split(',') + (['good'] if good else []):
    if f:
        one(f)
