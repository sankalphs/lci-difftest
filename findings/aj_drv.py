"""Run a published fixture in a new single-branch clone per mode and compare jobs and DIFF:: markers with the stored GitHub result.
usage: AJ_WORK=<own folder> LCI=<binary> aj_drv.py <fixture> [mode...]   modes: default isolate hosted (HOME and the other folders come from the caller)"""
import json, os, re, shutil, subprocess, sys
W, LCI = os.environ['AJ_WORK'], os.environ['LCI']
assert os.path.isdir(W) and W.count('/') >= 2
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def markers(t): return [m.rstrip() for m in re.findall(r'(?m)^(?:\S+Z )?(DIFF::\S.*)$', t)]
def main(fx, modes):
    o = f'{R}/out/{fx}'
    gh = {k: v['conclusion'] for k, v in json.load(open(o + '/gh.json'))['jobs'].items()}
    G = sorted(sum((markers(open(f'{o}/{f}').read()) for f in os.listdir(o) if f.endswith('.log')), []))
    for m in modes:
        d = f'{W}/{fx}-{m}'
        if os.path.realpath(d).startswith(os.path.realpath(W) + '/'): shutil.rmtree(d, ignore_errors=True)
        def git(*a, c=d): subprocess.run(['git', '-C', c, *a], check=True, capture_output=True)
        git('clone', '-q', '--no-tags', '--single-branch', '-b', 'fx/' + fx, 'https://github.com/sankalphs/lci-difftest.git', d, c=W)
        git('branch', '--unset-upstream'); git('update-ref', '-d', 'refs/remotes/origin/fx/' + fx)
        r = subprocess.run([LCI, 'run', '--json', '--no-cache'] + ([] if m == 'default' else ['--' + m]), cwd=d, capture_output=True, text=True, timeout=400)
        j = json.loads(r.stdout); res = j.get('result') or {}
        L = []
        for p, _, fs in os.walk(d + '/.git/lci/runs'):
            for f in fs:
                if f.endswith('.log'): L += markers(open(os.path.join(p, f), errors='replace').read())
        L.sort()
        print(f'== {fx} {m}: exit {r.returncode} warnings {res.get("warnings")} gaps {res.get("gaps")}')
        lc = {}
        for x in res.get('jobs', []): lc[(x.get('workflow') or 'ci.yml') + '/' + x['id']] = x['status']
        print('   jobs lci', lc, '\n   jobs gh ', gh)
        for x in sorted(set(G) ^ set(L)): print('   only', 'GitHub' if x in G else 'lci   ', x)
        for f in res.get('failures') or []: print('   ', f['job'], f['step'], f['exit_code'], f['error'][:150], f['tail'][-3:])
if __name__ == '__main__': main(sys.argv[1], sys.argv[2:] or ['isolate', 'hosted', 'default'])
