#!/usr/bin/env python3
"""mu_run.py <fixture> <mode>...   one new clone per mode, unpushed branch; prints job results and markers beside GitHub (out/<fixture>/gh.json)

mode: def, iso, iso0 (LCI_SLOTS=0), old-def, old-iso; a number suffix (iso:2) gives the runs in the same clone. Env: DT_HOME, DIFFTEST_WORK, TMPDIR.
"""
import json, os, re, shutil, subprocess, sys
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D, linux_host as L, local as M  # noqa: E402
OLD = os.environ['LCI_OLD']


def clone(fx, tag):
    w = os.path.join(os.environ['DIFFTEST_WORK'], '%s-%s' % (fx, tag))
    if os.path.exists(w):
        subprocess.run(['chmod', '-R', 'u+rwX', w]); shutil.rmtree(w)
    subprocess.run(['git', 'clone', '-q', '--single-branch', '-b', 'fx/' + fx, D.URL, w], check=True)
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], check=True)
    subprocess.run(['git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/fx/' + fx], check=True)
    return w


def lci(w, args, old=False, env=None, timeout=280):
    e = dict(L.clean_env(), **(env or {}))
    p = subprocess.run([OLD if old else 'lci', 'run', '--json'] + args, cwd=w, env=e, capture_output=True, text=True, errors='replace', timeout=timeout)
    try:
        r = json.loads(p.stdout)
    except Exception:
        return {'exit': p.returncode, 'err': p.stdout[-500:] + p.stderr[-500:], 'jobs': {}}
    r = r.get('result') or {'err': r.get('error')}
    if 'log_dir' not in r:
        return {'exit': p.returncode, 'err': str(r)[:600], 'jobs': {}}
    full = json.load(open(os.path.join(r['log_dir'], 'result.json')))
    out = {'exit': p.returncode, 'gaps': full.get('gaps'), 'warn': full.get('warnings') or r.get('warnings'), 'jobs': {}, 'log': r['log_dir']}
    for j in full['jobs']:
        for l in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j['status'], 'reason': j.get('reason')}]:
            o = {'c': M.norm_status(l['status']), 'r': l.get('reason') or '', 'm': {}, 'f': ''}
            for st in l.get('steps') or []:
                lp = os.path.join(r['log_dir'], st.get('log') or '')
                t = open(lp, errors='replace').read() if st.get('log') and os.path.isfile(lp) else ''
                o['m'].update(M.markers_from(t))
                if (st.get('conclusion') or '') == 'failure' or st.get('status') == 'failure':
                    o['f'] = o['f'] or '%s: %s' % (st.get('name'), t.strip()[-160:].replace('\n', ' / '))
            out['jobs'][j['key'].split('/')[0] + '/' + l.get('name', j['id'])] = o
    return out


def ghjobs(fx):
    f = os.path.join(ROOT, 'out', fx, 'gh.json')
    if not os.path.exists(f):
        return {}
    return json.load(open(f)).get('jobs', {})


if __name__ == '__main__':
    fx = sys.argv[1]; g = ghjobs(fx); short = '-q' in sys.argv
    for mode in [a for a in sys.argv[2:] if a != '-q']:
        mode, _, n = mode.partition(':')
        w = clone(fx, mode)
        for i in range(int(n or 1)):
            r = lci(w, ['--no-cache'] + (['--isolate'] if 'iso' in mode else []), mode.startswith('old'), {'LCI_SLOTS': '0'} if mode.endswith('0') else None)
            print('==', fx, mode, 'run', i + 1, 'exit', r['exit'], r.get('err', ''), 'gaps', r.get('gaps'), 'warn', r.get('warn'))
            for k, o in sorted(r['jobs'].items()):
                h = g.get(k) or {}
                bad = h and (h.get('conclusion') != o['c'] or h.get('markers', {}) != o['m'])
                if bad or not short:
                    print('  %s %-28s lci %s %s %s | gh %s %s %s' % ('!!' if bad else '  ', k, o['c'], o['r'], o['m'], h.get('conclusion'), h.get('markers'), ('| ' + o['f'][:260]) if o['f'] and bad else ''))
