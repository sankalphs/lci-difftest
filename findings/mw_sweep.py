#!/usr/bin/env python3
"""mw_sweep.py <list-file>  For each fixture: lci (default mode) and the GitHub side of its known run; results in $MW/res, $MW/gh. One line per fixture."""
import concurrent.futures as cf, json, os, shutil, subprocess, sys
import mw_run as M, mw_gh as H
MAXRED = 25


def ghside(fx):
    if os.path.exists(f'{M.MW}/gh/{fx}.json'): return
    o = f'{M.ROOT}/out/{fx}/'; g = json.load(open(o + 'gh.json')); out = {'runs': g['runs'], 'jobs': {}}; todo = []
    for k, v in g['jobs'].items():
        i = v['url'].split('/')[-1]; lp = o + 'gh-' + i + '.log'
        out['jobs'][k] = {'id': i, 'c': v['conclusion'], 'url': v['url'], 'steps': [[n, a, b] for n, (a, b) in enumerate(v['steps'], 1)], 'log': '', 'ann': []}
        if v['conclusion'] == 'failure' and len(todo) < MAXRED:
            out['jobs'][k]['log'] = open(lp, errors='replace').read() if os.path.exists(lp) else ''
            todo.append((k, i))
        elif v['conclusion'] == 'failure': out['jobs'][k]['c'] = 'failure-notread'
    with cf.ThreadPoolExecutor(5) as ex:
        for (k, i), a in zip(todo, ex.map(lambda t: H.api(f"{H.R}/check-runs/{t[1]}/annotations?per_page=100") or [], todo)):
            out['jobs'][k]['ann'] = [{x: b.get(x) for x in ('path', 'start_line', 'end_line', 'start_column', 'annotation_level', 'title', 'message')} for b in a]
    json.dump(out, open(f'{M.MW}/gh/{fx}.json', 'w'), indent=1)


def one(fx):
    e = M.env()
    try: w = M.clone(fx, e)
    except subprocess.CalledProcessError: return print(fx, 'NO CLONE', flush=True)
    sha = subprocess.run(['git', '-C', w, 'rev-parse', 'HEAD'], capture_output=True, text=True, env=e).stdout.strip()
    try:
        if sha != json.load(open(f'{M.ROOT}/out/{fx}/meta.json'))['sha']: return print(fx, 'OTHER SHA', flush=True)
        ghside(fx)
        p = M.run(w, e, ['run', '--no-cache', '--json'], '170')
        out = f'{M.MW}/res/{fx}-default'; os.makedirs(out, exist_ok=True); open(out + '/stdout', 'w').write(p.stdout)
        try: ld = (json.loads(p.stdout).get('result') or {}).get('log_dir') or ''
        except ValueError: ld = ''
        if ld and os.path.isdir(ld): shutil.rmtree(out + '/run', ignore_errors=True); shutil.copytree(ld, out + '/run', symlinks=True, ignore=shutil.ignore_patterns('artifacts', 'cache*'))
        json.dump({'work': w, 'exit': p.returncode, 'log_dir': ld}, open(out + '/meta.json', 'w'))
        print(fx, 'exit', p.returncode, '' if ld else p.stdout[:300], flush=True)
    except Exception as x: print(fx, 'ERROR', repr(x)[:200], flush=True)
    finally: shutil.rmtree(os.path.dirname(w), ignore_errors=True)


if __name__ == '__main__':
    for f in open(sys.argv[1]).read().split():
        if not os.path.exists(f'{M.MW}/res/{f}-default/meta.json'): one(f)
