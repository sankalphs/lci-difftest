#!/usr/bin/env python3
"""LN: edit after a cached pass. The base runs until it is green and stored, then each mutant takes the place of the same file (commit, lci run with
the cache), then the base again. The result must be that of the run with --no-cache ($LN/res/<fixture>-<mode>.json of ln_mut.py run).

ln_cache.py <worker> <mode> <fixture>...
"""
import json, os, re, shutil, subprocess, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ln_mut as M


def go(w, env, mode):
    subprocess.run(['git', '-C', w, 'clean', '-fdxq'], check=True, env=env)  # own copy below $LN: no files of the last run
    p = subprocess.run(['timeout', '-k', '5', '150', os.environ['LCI'], 'run', '--json', '--secret-file', os.environ['LN'] + '/s.env'] + (['--isolate'] if mode == 'isolate' else []), cwd=w, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try: d = json.loads(p.stdout)
    except Exception: return {'jobs': {}, 'ok': None, 'raw': p.stdout[-300:] + p.stderr[-300:], 'cached': 0}
    r = d.get('result') or {}; ld = r.get('log_dir') or ''
    if ld and os.path.exists(ld + '/result.json'): r = json.load(open(ld + '/result.json'))
    J = {}; c = 0
    for j in r.get('jobs', []):
        for l in j.get('legs') or [{'name': j.get('name'), 'status': j.get('status')}]:
            n = l.get('name') or j['id']; J[n if n not in J else n + ' (2)'] = l.get('status'); c += bool(l.get('cached'))
    return {'jobs': J, 'ok': d.get('ok'), 'cached': c}


if __name__ == '__main__':
    wid, mode = sys.argv[1:3]
    for fx in sys.argv[3:]:
        work = f'{os.environ["LN"]}/c{wid}'
        if os.path.isdir(work): subprocess.run(['chmod', '-R', 'u+rwX', work]); M.own_rm(work)
        os.makedirs(work); env = M.env_for(work); src = M.clone(fx, env); w = work + '/lci-difftest'; shutil.copytree(src, w, symlinks=True); F = {}
        ref = json.load(open(f'{os.environ["LN"]}/res/{fx}-{mode}.json')); G = ['git', '-C', w]
        for d, _, fs in os.walk(w + '/.github'):
            for f in fs: F[os.path.relpath(os.path.join(d, f), w)] = open(os.path.join(d, f)).read()
        own = {p: t for p, t in F.items() if not re.search(r'/m\d{3}[._]', p)}
        shutil.rmtree(w + '/.github') if os.path.realpath(w).startswith(os.path.realpath(os.environ['LN']) + '/') else sys.exit('path')

        def put(i):
            S = dict(own)
            for p, t in F.items():
                if f'/{i}.' in p or f'/{i}_' in p: S[p.replace(i + '_', '').replace(f'/{i}.', '/main.')] = t.replace(i + '_', '').replace(i, 'm000')
            subprocess.run(G + ['clean', '-fdxq'], check=True, env=env)  # else `add -A` commits what the last mutant left
            for p, t in S.items(): os.makedirs(os.path.dirname(f'{w}/{p}'), exist_ok=True); open(f'{w}/{p}', 'w').write(t)
            subprocess.run(G + ['add', '-A'], check=True, env=env); subprocess.run(G + ['commit', '-q', '--allow-empty', '-m', i], check=True, env=env)
        put('m000'); go(w, env, 'default'); u = subprocess.run(G + ['status', '--porcelain', '-uall'], capture_output=True, text=True, env=env).stdout.splitlines()
        with open(w + '/.gitignore', 'a') as f: f.write('__pycache__/\nnode_modules/\n' + ''.join('/' + q[3:].strip('"') + '\n' for q in u if q.startswith('??')))  # as a normal repository has it
        put('m000'); a = go(w, env, mode); b = go(w, env, mode); bad = 0; tot = 0; print(fx, mode, 'base', a['ok'], 'second run', b['ok'], 'cached legs', b['cached'], 'of', len(b['jobs']), flush=True)
        for i in sorted(ref):
            if i == 'm000': continue
            put(i); r = go(w, env, mode); q = {n: j['c'] for n, j in ref[i]['jobs'].items()}; tot += r['cached']
            if r['ok'] != ref[i].get('ok') or r['jobs'] != q:
                bad += 1; x = {n: (q.get(n), r['jobs'].get(n)) for n in set(q) | set(r['jobs']) if q.get(n) != r['jobs'].get(n)}; print(' ', fx, i, 'no-cache', ref[i].get('ok'), 'cache', r['ok'], 'cached legs', r['cached'], x, r.get('raw', ''), flush=True)
        put('m000'); z = go(w, env, mode); print(fx, mode, 'differences', bad, 'cached legs in the edited runs', tot, 'base again', z['ok'], 'cached', z['cached'], flush=True)
        M.own_rm(work)
