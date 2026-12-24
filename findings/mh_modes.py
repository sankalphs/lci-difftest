"""MH: run fixtures in another lci mode, in a fresh clone.   python3 findings/mh_modes.py <mode> <fixture>...     (source findings/mh_env.sh first)
modes: iso, iso3 (--isolate --parallel 3), cache (default mode twice with the leg cache; the second run is stored). Result: out/<fx>/mode-<mode>.json"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nu_modes as U
D = U.D
OPT = {'iso': ['--isolate', '--no-cache'], 'iso3': ['--isolate', '--parallel', '3', '--no-cache'], 'cache': ['--parallel', '3'], 'par': ['--parallel', '4', '--no-cache']}
mode = sys.argv[1]
for fx in sys.argv[2:]:
    w, env = U.clone(fx, 'mh' + mode)
    for r in subprocess.run(['git', '-C', str(w), 'for-each-ref', '--format=%(refname)', 'refs/remotes'], capture_output=True, text=True).stdout.split('\n'):
        if len(r.split()) > 1:     # mh6: a blank such as U+00A0 in a branch name breaks fetch-depth: 0 with --isolate
            subprocess.run(['git', '-C', str(w), 'update-ref', '-d', r])
    if 'iso' in mode and not os.environ.get('MH_SLOTS'):
        env['LCI_SLOTS'] = '0'      # KNOWN pv1: container jobs in a slot that was used before
    for i in range(2 if mode == 'cache' else 1):
        t = time.time()
        p = subprocess.run([U.LCI, 'run', '--json', '--os-policy', 'strict', *OPT[mode]], cwd=w, env=env, capture_output=True, text=True, timeout=1500)
        try:
            e = json.loads(p.stdout)
            f = e['result']['log_dir'] + '/result.json'
        except Exception:
            print('NO RESULT', fx, mode, p.returncode, p.stdout[-800:], p.stderr[-800:])
            continue
        print(fx, mode, i, 'exit', p.returncode, round(time.time() - t), 's', json.dumps(e.get('error'))[:200], flush=True)
        json.dump({'result': f}, open(f'{D.out_dir(fx)}/mode-{mode}{"" if i or mode != "cache" else "1"}.json', 'w'))
