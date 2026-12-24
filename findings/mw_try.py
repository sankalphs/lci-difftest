#!/usr/bin/env python3
"""mw_try.py <cases.py> [name,...]  each case: dict of files -> a scratch repository, `lci run --json` (args from 'ARGS'), prints error, hint, failures, annotations. TEXT=1: text output."""
import json, os, runpy, shutil, subprocess, sys, tempfile
import mw_run as M


def one(name, files, args=(), quiet=False):
    e = M.env(); w = tempfile.mkdtemp(prefix='c', dir=M.MW + '/work') + '/lci-difftest'; os.makedirs(w)
    for k, v in files.items():
        if k == 'ARGS': args = v; continue
        os.makedirs(os.path.dirname(f'{w}/{k}') or w, exist_ok=True); open(f'{w}/{k}', 'wb').write(v if isinstance(v, bytes) else v.encode())
        if k.endswith('.sh'): os.chmod(f'{w}/{k}', 0o755)
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=e, capture_output=True)
    g('init', '-q', '-b', 'main'); g('add', '-A'); g('commit', '-qm', name)
    p = M.run(w, e, ['run'] + ([] if os.environ.get('TEXT') else ['--json', '--no-cache']) + list(args), '170')
    if os.environ.get('TEXT'): return w, e, p, p.stdout + p.stderr
    try: d = json.loads(p.stdout)
    except ValueError: d = {'raw': p.stdout + p.stderr}
    return w, e, p, d


def show(name, d, p):
    print('=====', name, 'exit', p.returncode)
    if isinstance(d, str): return print(d)
    er = d.get('error') or {}
    print(' E', er.get('code'), '|', er.get('message'), '| H', er.get('hint')); print(' D', json.dumps(er.get('details'))[:1500])
    r = d.get('result') or {}
    for f in r.get('failures') or []:
        print(' F', f['job'], repr(f['leg_name']), f['step'], repr(f['step_name']), 'exit', f['exit_code'], f['code'], f['reason'], '| err:', f['error'], '| fix:', f['fix'], '| hint:', f['hint'])
        for t in f['tail']: print('     |', t[:220])
    for a in r.get('annotations') or []: print(' A', {k: v for k, v in a.items() if k not in ('job', 'leg')})
    for j in r.get('jobs') or []: print(' J', j['key'], j['status'], j['reason'], j['error'][:200], [(l['name'], l['status'], l['reason'], l['error'][:200]) for l in j.get('legs') or []][:4])
    for x in r.get('warnings') or []: print(' W', x[:300])
    for x in r.get('gaps') or []: print(' G', x)
    if 'raw' in d: print(d['raw'][:2000])


if __name__ == '__main__':
    c = runpy.run_path(sys.argv[1])['CASES']
    for k, v in c.items():
        if len(sys.argv) > 2 and k not in sys.argv[2].split(','): continue
        w, e, p, d = one(k, v); show(k, d, p); shutil.rmtree(os.path.dirname(w), ignore_errors=True)
