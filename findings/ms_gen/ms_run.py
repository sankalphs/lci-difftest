#!/usr/bin/env python3
"""ms_run.py <fixture> <mode> [workflow,...]   mode: default | isolate | hosted  (env OLD=1: build 5b2d0a9)
Fresh clone, the dev state of the entries (ms-cat-state), one lci run, normalized JSON in dt/ms/res/."""
import json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
DT = os.environ['DT']
sys.path.insert(0, os.path.join(ROOT, 'harness')); sys.path.insert(0, HERE)
os.environ['DT_HOME'] = DT + '/home'; os.environ['DIFFTEST_WORK'] = DT + '/work'; os.environ['TMPDIR'] = DT + '/t'
import linux_host as L
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
URL = 'https://github.com/sankalphs/lci-difftest.git'


def main(fx, mode, wfs=None):
    old = os.environ.get('OLD') == '1'
    lci = os.environ['LCI_OLD'] if old else 'lci'
    tag = fx + '-' + mode + ('-' + wfs.replace(',', '_')[:40] if wfs else '') + ('-old' if old else '')
    env = L.clean_env()
    home = tempfile.mkdtemp(prefix='h', dir=DT + '/homes'); env['HOME'] = home
    tmp = tempfile.mkdtemp(prefix='t', dir=DT + '/t'); env['TMPDIR'] = tmp
    for k in ('TMP', 'TEMP', 'GIT_CONFIG_COUNT', 'GIT_EDITOR'):
        env.pop(k, None)
    subprocess.run(['git', 'config', '--global', 'user.name', 'dev'], env=env, check=True)
    subprocess.run(['git', 'config', '--global', 'user.email', 'dev@example.invalid'], env=env, check=True)
    par = tempfile.mkdtemp(prefix='w', dir=DT + '/work'); w = par + '/lci-difftest'
    br = 'fx/' + fx
    subprocess.run(['git', 'clone', '-q', '--single-branch', '-b', br, URL, w], check=True, env=env)
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], env=env, capture_output=True)
    subprocess.run(['git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/' + br], check=True, env=env)
    sha = subprocess.run(['git', '-C', w, 'rev-parse', 'HEAD'], check=True, env=env, capture_output=True, text=True).stdout.strip()
    if fx == 'ms-cat-state':
        import dsl, e_state
        for e in dsl.ENTRIES:
            if e['fixture'] == fx and e['dev'] and (not wfs or e['id'] in os.environ.get('ONLY', e['id'])):
                p = subprocess.run(['bash', '-ec', e['dev']], cwd=w, env=env, capture_output=True, text=True)
                if p.returncode: print('DEV', e['id'], p.stderr[-300:])
        env['PATH'] = home + '/bin:' + env['PATH']
        env.update({k: v.replace('@WORK@', w) for k, v in e_state.DEVENV.items()})
    cmd = [lci, 'run', '--json', '--no-cache'] + {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode]
    if wfs: cmd += ['--workflow', wfs]
    if fx == 'ms-cat-state':
        srv = subprocess.Popen([sys.executable, '-m', 'http.server', '18123', '--bind', '127.0.0.1', '-d', home + '/bin'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    try:
        p = subprocess.run(['timeout', '-k', '10', os.environ.get('LIMIT', '560')] + cmd, cwd=w, env=env, capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL)
    finally:
        if fx == 'ms-cat-state': srv.terminate(); srv.wait()
    out = {'fx': fx, 'mode': mode, 'wfs': wfs, 'sha': sha, 'exit': p.returncode, 'sec': round(time.time() - t0, 1), 'jobs': {}, 'work': w, 'stderr': p.stderr[-1500:]}
    try:
        d = json.loads(p.stdout)
    except Exception:
        out['raw'] = p.stdout[-3000:]; d = {}
    out['error'] = d.get('error'); r = d.get('result') or {}
    full, ld = r, r.get('log_dir') or ''
    if ld and os.path.exists(ld + '/result.json'): full = json.load(open(ld + '/result.json'))
    for k in ('gaps', 'warnings', 'skipped', 'missing_secrets', 'annotations', 'parity', 'failures'):
        out[k] = full.get(k, r.get(k))
    out['env_warnings'] = r.get('warnings'); out['keys'] = sorted(full)
    for j in full.get('jobs', []):
        wf = j['key'].split('/')[0]; legs = j.get('legs') or []
        if not legs:
            out['jobs'][wf + '/' + (j.get('name') or j['id'])] = {'c': j.get('status'), 'reason': j.get('reason'), 'error': j.get('error'), 'm': {}, 'steps': []}
        for l in legs:
            m, st = {}, []
            for s in l.get('steps') or []:
                lp = os.path.join(ld, s.get('log') or ''); tail = ''
                if s.get('log') and os.path.isfile(lp):
                    t = open(lp, errors='replace').read(); tail = t[-500:]
                    for x in t.splitlines():
                        k = MARK.match(x)
                        if k: m[k.group(1)] = k.group(2)
                st.append([s.get('name'), s.get('conclusion') or s.get('status'), s.get('reason'), s.get('exit_code'), s.get('error'), tail])
            out['jobs'][wf + '/' + l.get('name', j['id'])] = {'c': l.get('status'), 'reason': l.get('reason') or j.get('reason'), 'error': l.get('error') or j.get('error'), 'm': m, 'steps': st}
    os.makedirs(DT + '/res', exist_ok=True)
    json.dump(out, open(f'{DT}/res/{tag}.json', 'w'), indent=1)
    print(tag, 'exit', p.returncode, out['sec'], 's', len(out['jobs']), 'jobs', (out['error'] or {}).get('code'), (out['error'] or {}).get('message', '')[:150], out.get('raw', '')[:200])


if __name__ == '__main__':
    for d in ('homes', 't', 'work', 'res'): os.makedirs(DT + '/' + d, exist_ok=True)
    main(*sys.argv[1:])
