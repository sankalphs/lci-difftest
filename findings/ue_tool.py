"""Run a published fixture branch with lci on Windows, --os-policy host, and print every
leg's status and markers (leg names may repeat). Usage: ue_win.py <fixture> [extra lci args]"""
import json, os, re, shutil, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
name = sys.argv[1]
extra = sys.argv[2:]
meta = json.load(open(rf'D:\Coding\lci-difftest\out\{name}\meta.json'))
work = os.path.join(os.environ['TEMP'], 'ue-win', name)
if os.path.exists(work):
    def _rw(f, p, _e):
        os.chmod(p, 0o700); f(p)
    shutil.rmtree(work, onerror=_rw)
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
subprocess.run(['git', 'clone', '-q', '--branch', meta['branch'], 'https://github.com/sankalphs/lci-difftest.git', work], check=True, env=env)
subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', meta['branch'], meta['sha']], check=True)
subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + meta['branch']], check=True)
cmd = ['lci', 'run', '--json', '--os-policy', 'host', '--no-cache', '--parallel', '1'] + extra
p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
env = json.loads(p.stdout)
print('exit', p.returncode, 'error', json.dumps(env.get('error'))[:300])
r = env.get('result') or {}
log_dir = r.get('log_dir') or ''
full = json.load(open(os.path.join(log_dir, 'result.json'), encoding='utf-8'))
for job in full.get('jobs', []):
    legs = job.get('legs') or []
    if not legs:
        print(f"{job['key']} [{job.get('status')}] {job.get('reason', '')} {str(job.get('error', ''))[:200]}")
        continue
    if job.get('status') not in ('passed', 'success', 'ok') or job.get('error'):
        print(f"  JOB {job['key']} [{job.get('status')}] {job.get('reason', '')} {str(job.get('error', ''))[:250]}")
    for leg in legs:
        marks = []
        for st in leg.get('steps') or []:
            lp = os.path.join(log_dir, st.get('log') or '')
            if st.get('log') and os.path.isfile(lp):
                for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                    m = MARK.match(line.rstrip('\r'))
                    if m:
                        marks.append(m.group(1) + '=' + m.group(2))
        print(f"{leg.get('name')} [{leg.get('status')}] {leg.get('reason', '')} {str(leg.get('error', ''))[:200]} :: {' | '.join(marks)}")
