#!/usr/bin/env python3
"""XE: lci in WSL on 3 clones of one fixture branch: ext4 (~), /mnt by WSL git, /mnt by Git for Windows.

Usage (Windows, from D:\\Coding\\lci-difftest): python harness/xe_guard.py <fixture> [lci run args...]
Per clone: WSL git status count, `lci run --json` twice (cache), `lci status --json --local`,
result.json git fields; then a Windows-side `git status` on the /mnt clones and again WSL status + run.
Never runs lci push/post. Prints a compact JSON report and writes out/<fixture>/xe-guard.json.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as d  # noqa: E402

SP_WIN = r'C:\Users\sanka\AppData\Local\Temp\claude\ce282ed2767886a2\512b7b0d-603a-444e-b970-8faad60a6be3\scratchpad\xe'
SP_WSL = '/mnt/c/Users/sanka/AppData/Local/Temp/claude/ce282ed2767886a2/512b7b0d-603a-444e-b970-8faad60a6be3/scratchpad/xe'

WSL_PROBE = r'''
import json, os, subprocess, sys
d, args = sys.argv[1], sys.argv[2:]
def run(c, **kw):
    p = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', **kw)
    return p
def short(p):
    try:
        j = json.loads(p.stdout)
    except Exception:
        return {'exit': p.returncode, 'raw': (p.stdout + p.stderr)[-600:]}
    r = j.get('result') or {}
    out = {'exit': p.returncode, 'ok': j.get('ok'), 'error': (j.get('error') or {}).get('code')}
    if j.get('error'):
        out['error_msg'] = j['error'].get('message', '')[:300]
    for k in ('summary', 'guard', 'clean', 'workspace', 'warnings', 'notes'):
        if k in r:
            out[k] = r[k]
    if 'log_dir' in r and os.path.exists(os.path.join(r['log_dir'], 'result.json')):
        full = json.load(open(os.path.join(r['log_dir'], 'result.json')))
        out['git'] = full.get('git')
        out['legs'] = {}
        for job in full.get('jobs', []):
            for leg in job.get('legs') or []:
                out['legs'][job['key'] + '/' + str(leg.get('name') or leg.get('key'))] = [
                    leg.get('status') or leg.get('conclusion'), leg.get('reason', '')]
    return out
mode = os.environ.get('XE_MODE', 'full')
rep = {'dir': d}
rep['git_status'] = run(['git', 'status', '--porcelain']).stdout.splitlines()[:8]
rep['git_status_n'] = len(run(['git', 'status', '--porcelain']).stdout.splitlines())
if mode == 'full':
    rep['run1'] = short(run(['lci', 'run', '--json', '--os-policy', 'strict'] + args))
    rep['git_status_after_n'] = len(run(['git', 'status', '--porcelain']).stdout.splitlines())
    rep['run2'] = short(run(['lci', 'run', '--json', '--os-policy', 'strict'] + args))
rep['status'] = short(run(['lci', 'status', '--json', '--local']))
print(json.dumps(rep))
'''


def wsl_py(dir_, args, mode='full'):
    cmd = (f'export PATH={d.LINUX_PATH}; export XE_MODE={mode}; '
           f"python3 {SP_WSL}/xe_probe.py '{dir_}' " + ' '.join("'" + a + "'" for a in args))
    p = subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], capture_output=True,
                       text=True, encoding='utf-8', errors='replace',
                       env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {'raw': (p.stdout + p.stderr)[-1500:]}


def setup_branch(git, work, branch, sha):
    subprocess.run(git + ['-C', work, 'checkout', '-q', '-B', branch, sha], check=True)
    subprocess.run(git + ['-C', work, 'branch', '--unset-upstream'], capture_output=True)
    subprocess.run(git + ['-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], check=True)


def main():
    name, args = sys.argv[1], sys.argv[2:]
    m = d.meta(name)
    os.makedirs(SP_WIN, exist_ok=True)
    open(os.path.join(SP_WIN, 'xe_probe.py'), 'w').write(WSL_PROBE)
    br, sha = m['branch'], m['sha']
    tag = name.replace('xe-', '')
    ext, wslmnt, winmnt = f'/home/sankalp/xe-work/g-{tag}', f'{SP_WSL}/gw-{tag}', f'{SP_WSL}/gn-{tag}'
    # WSL git clones (ext4 and /mnt)
    sh = (f'export PATH={d.LINUX_PATH}; set -e; mkdir -p ~/xe-work; '
          f'for w in {ext} {wslmnt}; do rm -rf "$w"; git clone -q --branch {br} {d.URL} "$w"; '
          f'git -C "$w" checkout -q -B {br} {sha}; git -C "$w" branch --unset-upstream >/dev/null 2>&1 || true; '
          f'git -C "$w" update-ref -d refs/remotes/origin/{br}; done')
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', sh], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    # Git for Windows clone (system core.autocrlf=true applies)
    wdir = os.path.join(SP_WIN, 'gn-' + tag)
    subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                    f"if (Test-Path '{wdir}') {{ Remove-Item -Recurse -Force '{wdir}' }}"], check=True)
    subprocess.run(['git', 'clone', '-q', '--branch', br, d.URL, wdir], check=True)
    setup_branch(['git'], wdir, br, sha)
    rep = {'fixture': name, 'sha': sha}
    for label, dir_ in (('ext4', ext), ('mnt_wslgit', wslmnt), ('mnt_wingit', winmnt)):
        rep[label] = wsl_py(dir_, args)
    # Windows-side git status on the /mnt clones, then WSL lci status (+ a run) again
    for label, wd in (('mnt_wslgit', os.path.join(SP_WIN, 'gw-' + tag)), ('mnt_wingit', wdir)):
        st = subprocess.run(['git', '-C', wd, 'status', '--porcelain'], capture_output=True, text=True)
        rep[label + '_wingit_status'] = st.stdout.splitlines()[:8]
        rep[label + '_after_wingit'] = wsl_py(SP_WSL + '/' + os.path.basename(wd), args, mode='status')
    out = os.path.join(d.out_dir(name), 'xe-guard.json')
    json.dump(rep, open(out, 'w'), indent=1)
    print(json.dumps(rep, indent=1)[:12000])


if __name__ == '__main__':
    main()
