#!/usr/bin/env python3
"""TR: small local probes (one workflow file per case) with the lci MAIN build, Windows host.

  python findings/tr_probe.py <set>      sets: nullkey, typedkey
Each case: scratch repo %TEMP%/tr-probe/<case>, `lci run --json --no-cache --os-policy all --parallel 1`.
Prints ok / error message / DIFF:: markers per case. Private state %TEMP%/tr-state.
"""
import json, os, re, shutil, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8')
TEMP = os.environ['TEMP']
LCI = os.path.join(TEMP, 'tr-bin', 'lci.exe')
ENV = dict(os.environ, GIT_AUTHOR_NAME='tr', GIT_AUTHOR_EMAIL='tr@example.invalid', GIT_COMMITTER_NAME='tr',
           GIT_COMMITTER_EMAIL='tr@example.invalid')
for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
    ENV[k] = os.path.join(TEMP, 'tr-state', sub)

STEP = "    steps:\n      - shell: bash\n        run: echo \"DIFF::env=$(echo '${{ toJSON(env) }}' | tr -d ' \\n')\"\n"
SETS = {
    'nullkey': {f'n_{n}': f"on: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    env:\n      X_A: a\n      {k}: v\n" + STEP
                for n, k in (('tilde', '~'), ('null', 'null'), ('Null', 'Null'), ('NULL', 'NULL'))},
    'typedkey': {f'k_{n}': f"on: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    env:\n      {k}: v\n" + STEP
                 for n, k in (('1e3', '1e3'), ('False', 'False'), ('inf', '.inf'), ('m0', '-0'), ('1p0', '1.0'),
                              ('hex', '0x1F'), ('oct', '0o10'))},
}
_L = 'g' * 540
_J = "jobs:\n  j:\n    runs-on: ubuntu-latest\n{c}    steps:\n      - shell: bash\n        run: echo \"DIFF::ran=yes\"\n"
SETS['conc'] = {
    'cw_exprnull': "on: push\nconcurrency: ${{ null }}\n" + _J.format(c=''),
    'cw_obj': "on: push\nconcurrency: ${{ github.event.head_commit }}\n" + _J.format(c=''),
    'cw_long': "on: push\nconcurrency: ${{ format('" + _L + "{0}', github.ref) }}\n" + _J.format(c=''),
    'cj_obj': "on: push\n" + _J.format(c="    concurrency: ${{ fromJSON('{\"a\":1}') }}\n"),
    'cj_long': "on: push\n" + _J.format(c="    concurrency: ${{ format('" + _L + "{0}', github.ref) }}\n"),
    'cl_400_control': "on: push\nconcurrency: " + 'c' * 400 + "\n" + _J.format(c=''),
}
SETS['nullkey']['n_matrix'] = ("on: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n"
                               "        v: [1]\n        ~: [2]\n" + STEP)


def run(case, text):
    w = os.path.join(TEMP, 'tr-probe', case)
    shutil.rmtree(w, ignore_errors=True)
    os.makedirs(os.path.join(w, '.github', 'workflows'))
    open(os.path.join(w, '.github', 'workflows', 'p.yml'), 'w', encoding='utf-8', newline='\n').write(text)
    g = ['git', '-C', w, '-c', 'core.autocrlf=false']
    subprocess.run(g + ['init', '-q', '-b', 'tr-probe'], check=True, env=ENV)
    subprocess.run(g + ['add', '-A'], check=True, env=ENV)
    subprocess.run(g + ['commit', '-qm', 'p'], check=True, env=ENV)
    p = subprocess.run([LCI, 'run', '--json', '--no-cache', '--os-policy', 'all', '--parallel', '1'], cwd=w,
                       capture_output=True, text=True, encoding='utf-8', env=ENV)
    try:
        j = json.loads(p.stdout)
    except ValueError:
        return 'noparse ' + p.stdout[-200:]
    err = ''
    if j.get('error'):
        err = 'ERROR ' + j['error'].get('code', '') + ': ' + j['error'].get('message', '')[:200] + ' | '
        if not j.get('result'):
            return err
    ld = (j.get('result') or {}).get('log_dir', '')
    marks = []
    for root, _, files in os.walk(ld):
        for f in files:
            if f.endswith('.log'):
                for line in open(os.path.join(root, f), encoding='utf-8', errors='replace'):
                    m = re.search(r'(DIFF::\S+)', line)
                    if m and '${{' not in line and 'echo' not in line:
                        marks.append(m.group(1))
    jobs = ' '.join(f"{jb.get('id')}={jb.get('status')}:{(jb.get('error') or jb.get('reason') or '')[:120]}"
                    for jb in (j.get('result') or {}).get('jobs', []))
    gaps = [g.get('id') for g in (j.get('result') or {}).get('gaps', [])]
    inv = [i.get('message', '')[:160] for i in (j.get('result') or {}).get('invalid_workflows') or []]
    return err + f"ok={j.get('ok')} jobs[{jobs}] gaps={gaps} invalid={inv} " + ' '.join(sorted(set(marks)))


if __name__ == '__main__':
    for case, text in SETS[sys.argv[1]].items():
        print(case, run(case, text), flush=True)
