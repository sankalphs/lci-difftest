"""WG: run lci from a cwd whose drive letter (or whole path) is lower case; write a windows.json like harness/local.py.

Usage: python findings/wg_lcdrive.py <fixture> <mode: lowdrive|alllower> <out.json> [lci args...]
Clones fx/<fixture> (sha from out/<fixture>/meta.json) to %TEMP%/wg-lc/<fixture>. Delete %TEMP%/wg-lc after use.
Compare: copy out/<fixture> to out/<fixture>-<mode>, put the file there as windows.json, run difftest.py compare.
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import local  # noqa: E402  (markers_from, norm_status)

fx, mode, out = sys.argv[1:4]
extra = sys.argv[4:]
sha = json.load(open(os.path.join(ROOT, 'out', fx, 'meta.json')))['sha']
branch = 'fx/' + fx
base = os.path.join(os.environ['TEMP'], 'wg-lc')
os.makedirs(base, exist_ok=True)
work = os.path.join(base, fx)
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
if not os.path.isdir(work):
    subprocess.run(['git', 'clone', '-q', '--branch', branch, 'https://github.com/sankalphs/lci-difftest.git', work],
                   check=True, env=env)
    subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', branch, sha], check=True)
    subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
    subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], check=True)
cwd = work[0].lower() + work[1:] if mode == 'lowdrive' else work.lower()
cmd = ['lci', 'run', '--json', '--os-policy', 'strict', '--no-cache'] + extra
p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
res = {'host': sys.platform, 'cmd': cmd, 'exit': p.returncode, 'seconds': 0, 'work': cwd, 'jobs': {}, 'error': None,
       'gaps': [], 'skipped_actions': []}
envj = json.loads(p.stdout)
res['error'] = envj.get('error')
r = envj.get('result') or {}
log_dir = r.get('log_dir') or ''
full = json.load(open(os.path.join(log_dir, 'result.json'), encoding='utf-8'))
for job in full.get('jobs', []):
    wf = job['key'].split('/')[0]
    for leg in job.get('legs') or []:
        steps, marks = [], {}
        for st in leg.get('steps') or []:
            steps.append([st.get('name'), local.norm_status(st.get('conclusion') or st.get('status')), st.get('reason', '')])
            lp = os.path.join(log_dir, st.get('log') or '')
            if st.get('log') and os.path.isfile(lp):
                marks.update(local.markers_from(open(lp, encoding='utf-8', errors='replace').read()))
        res['jobs'][wf + '/' + leg.get('name', job['id'])] = {
            'conclusion': local.norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
            'error': leg.get('error', ''), 'steps': steps, 'markers': marks, 'exit_codes': []}
json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
print('cwd', cwd, 'exit', p.returncode, 'log_dir', log_dir)
