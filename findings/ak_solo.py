#!/usr/bin/env python3
"""As ak_run.py, but each job alone in its own small repository: the answer has the most room for the failure.
Usage: ak_solo.py <fixture> [job-id...]   Env as ak_run.py; writes <id>.json (--json), <id>.txt (text) and <id>.log (the log of the failing step)."""
import json, os, re, shutil, subprocess, sys
import ak_run as R


def solo(w, i):
    """Keep only job i in ci.yml and only its folder."""
    p = w + '/.github/workflows/ci.yml'
    L = subprocess.run(['git', '-C', w, 'show', 'HEAD:.github/workflows/ci.yml'], check=True, capture_output=True, text=True).stdout.split('\n')
    a = L.index(f'  {i}:')
    b = next((n for n in range(a + 1, len(L)) if re.match(r'  [a-z0-9]+:$', L[n])), len(L))
    s = '\n'.join(L[:3] + L[a:b]).rstrip('\n') + '\n'
    if i == 'pipefail':
        s = s.replace('        run: |', '        shell: bash\n        run: |').replace('      - run: |', '      - shell: bash\n        run: |')
    open(p, 'w').write(s)
    if i != 'called':
        f = w + '/.github/workflows/reuse.yml'
        if os.path.exists(f):
            os.remove(f)


if __name__ == '__main__':
    fx, ids = sys.argv[1], sys.argv[2:]
    out = os.path.join(os.environ['AK_OUT'], fx)
    os.makedirs(out, exist_ok=True)
    ids = ids or [c['id'] for c in json.load(open(os.path.join(R.ROOT, 'findings', 'ak_cases.json'))) if 'ak-' + c['group'] == fx]
    w = R.clone(fx, '-solo')
    g = ['git', '-C', w, '-c', 'user.name=x', '-c', 'user.email=x@example.invalid']
    for i in ids:
        solo(w, i)
        subprocess.run(g + ['add', '-A', '.github'], check=True)
        subprocess.run(g + ['commit', '-qm', 'solo ' + i], check=True)
        c, o, e = R.lci(w, ['run', '--no-cache', '--json'])
        open(f'{out}/{i}.json', 'w', errors='surrogateescape').write(o)
        try:
            f = json.loads(o)['result']['failures'][0]
            if f['log']:
                shutil.copy(json.loads(o)['result']['log_dir'] + '/' + f['log'], f'{out}/{i}.log')
        except (KeyError, IndexError, ValueError):
            pass
        c2, o2, e2 = R.lci(w, ['run', '--no-cache'])
        open(f'{out}/{i}.txt', 'w', errors='surrogateescape').write(o2 + '\n--stderr--\n' + e2)
        subprocess.run(g + ['reset', '-q', '--hard', 'HEAD~1'], check=True)
        print(fx, i, c, c2, len(o), len(o2), flush=True)
