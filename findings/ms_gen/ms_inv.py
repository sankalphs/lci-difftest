#!/usr/bin/env python3
"""Runs each workflow file of ms-cat-inv alone (its own commit in a scratch clone). ms_inv.py [mode] [ids,...]"""
import json, os, subprocess, sys, tempfile
import ms_run as R
import dsl, e_inv
L = R.L; DT = R.DT


def main(mode='default', ids=None):
    old = os.environ.get('OLD') == '1'
    lci = os.environ['LCI_OLD'] if old else 'lci'
    env = L.clean_env(); env['HOME'] = tempfile.mkdtemp(prefix='h', dir=DT + '/homes'); env['TMPDIR'] = tempfile.mkdtemp(prefix='t', dir=DT + '/t')
    for k in ('TMP', 'TEMP', 'GIT_CONFIG_COUNT'): env.pop(k, None)
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=env, capture_output=True, text=True).stdout
    w = tempfile.mkdtemp(prefix='w', dir=DT + '/work') + '/lci-difftest'
    subprocess.run(['git', 'config', '--global', 'user.name', 'dev'], env=env, check=True)
    subprocess.run(['git', 'config', '--global', 'user.email', 'dev@example.invalid'], env=env, check=True)
    subprocess.run(['git', 'clone', '-q', '--single-branch', '-b', 'fx/ms-cat-inv', R.URL, w], check=True, env=env)
    g('branch', '--unset-upstream'); g('update-ref', '-d', 'refs/remotes/origin/fx/ms-cat-inv')
    base = g('rev-parse', 'HEAD').strip()
    res = {}
    ents = [e for e in dsl.ENTRIES if e['fixture'] == 'ms-cat-inv' and (not ids or e['id'] in ids.split(','))]
    for e in ents:
        g('checkout', '-q', '-f', base); g('checkout', '-q', '-B', 'fx/ms-cat-inv', base)
        wd = w + '/.github/workflows/'
        me = e['id'] + e.get('ext', '.yml')
        text = e['fragment']
        for f in os.listdir(wd):
            if f == me or os.path.isdir(wd + f): continue
            if f.startswith('_') and f in text: continue
            os.remove(wd + f)
        g('add', '-A'); g('commit', '-q', '--amend', '--reset-author', '-m', 'one ' + e['id'])
        p = subprocess.run(['timeout', '-k', '5', '60', lci, 'run', '--json', '--no-cache'] + {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode], cwd=w, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        try: d = json.loads(p.stdout)
        except Exception: d = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        r = d.get('result') or {}
        m = {}; ld = r.get('log_dir') or ''
        for a, _, fs in os.walk(ld):
            for f in fs:
                if f.endswith('.log'):
                    for x in open(a + '/' + f, errors='replace').read().splitlines():
                        k = R.MARK.match(x)
                        if k: m[k.group(1)] = k.group(2)
        res[e['id']] = {'exit': p.returncode, 'err': d.get('error'), 'jobs': {j['key']: [j.get('status'), j.get('reason'), j.get('error')] for j in r.get('jobs', [])},
                        'warnings': r.get('warnings'), 'gaps': r.get('gaps'), 'fail': r.get('failures'), 'm': m, 'raw': d.get('raw')}
    n = DT + '/res/inv-' + mode + ('-old' if old else '') + ('-part' if ids else '') + '.json'
    json.dump(res, open(n, 'w'), indent=1); print(n, len(res))


if __name__ == '__main__': main(*sys.argv[1:])
