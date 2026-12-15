#!/usr/bin/env python3
"""QS driver: event payloads and github.* of non-push events, lci (Windows + WSL) vs GitHub Actions.

Usage (Windows host python):
    python qs_tool.py setup                         # scratch repo %TEMP%/qs-scratch/r, write workflows
    python qs_tool.py wf                            # (re)write the workflow files into the scratch repo
    python qs_tool.py lci <case> <label> [win|both] -- <lci args>   # run lci on the current checkout
    python qs_tool.py gh <case> <run id>            # collect DIFF markers of a GitHub run
    python qs_tool.py cmp <case> <label> <run id> <workflow file>   # print marker diffs
The scratch repo has origin = sankalphs/lci-difftest; git steps are done by hand (see findings/qs.md).
WSL runs use ~/qs-w, a copy with the same local branches, refs/remotes/origin/* and tags.
Arguments that start with C:/ or C:\\ are passed to WSL as /mnt/c/... paths.
"""
import json
import os
import re
import subprocess
import sys
import time

SCR = os.path.join(os.environ['TEMP'], 'qs-scratch')
R = os.path.join(SCR, 'r')
OUT = r'D:\Coding\lci-difftest\out'
FIX = r'D:\Coding\lci-difftest\fixtures\qs-ev'
REPO = 'sankalphs/lci-difftest'
URL = 'https://github.com/' + REPO + '.git'
DISTRO = 'Ubuntu-26.04'
LINUX_PATH = '$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
GENV = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')

HEADS = {
    'qs-ev.yml': "name: qs-ev\non:\n  push:\n    branches: ['fx/qs-**']\n  pull_request:\n    branches: ['fx/qs-**']\n"
                 "  release:\n  pull_request_review:\n  workflow_dispatch:\njobs:\n  show:\n",
    'qs-create.yml': "name: qs-create\non:\n  create:\njobs:\n  show:\n",
    'qs-cp.yml': "name: qs-cp\non:\n  push:\n    branches: ['fx/qs-**']\n    paths: ['nomatch/**']\n  create:\njobs:\n  show:\n",
    'qs-wr.yml': "name: qs-wr\non:\n  workflow_run:\n    workflows: [qs-ev]\njobs:\n  show:\n",
}


def wmnt(p):
    p = p.replace('\\', '/')
    if re.match(r'^[A-Za-z]:/', p):
        return '/mnt/' + p[0].lower() + p[2:]
    return p


def g(*a, check=True):
    p = subprocess.run(['git', '-C', R] + list(a), capture_output=True, env=GENV)
    if check and p.returncode:
        raise RuntimeError('git %s: %s' % (a, p.stderr.decode('utf-8', 'replace')))
    return p.stdout.decode('utf-8', 'replace').strip()


def write_wf():
    steps = open(os.path.join(FIX, 'steps.yml.txt'), encoding='utf-8').read()
    for name, head in HEADS.items():
        text = head + steps
        for d in (os.path.join(FIX, '.github', 'workflows'), os.path.join(R, '.github', 'workflows')):
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)


def setup():
    if not os.path.isdir(os.path.join(R, '.git')):
        os.makedirs(R, exist_ok=True)
        subprocess.run(['git', 'init', '-q', '-b', 'fx/qs-base', R], check=True)
        g('config', 'core.autocrlf', 'false')
        g('remote', 'add', 'origin', URL)
        g('fetch', '-q', 'origin', 'main')
        g('remote', 'set-head', 'origin', 'main')
    write_wf()


def free_mb():
    o = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True).stdout.strip()
    try:
        return int(o)
    except ValueError:
        return 99999


def wait_mem():
    t0 = time.time()
    while True:
        m = free_mb()
        if m >= 1500:
            if time.time() - t0 > 1:
                print('  memory ok after %ds: %d MB' % (time.time() - t0, m), flush=True)
            return
        print('  low commit memory %d MB, waiting' % m, flush=True)
        time.sleep(20)


def parse_result(stdout, stderr=''):
    res = {'exit': None, 'jobs': {}, 'warnings': None, 'error': None, 'event': None, 'replay': None}
    try:
        envl = json.loads(stdout)
    except Exception:
        res['error'] = 'bad json: ' + stdout[-800:] + stderr[-800:]
        return res
    res['error'] = envl.get('error')
    r = envl.get('result') or {}
    res['warnings'] = r.get('warnings')
    res['event'] = r.get('event')
    res['run_id'] = r.get('run_id')
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['replay'] = full.get('replay')
    for job in full.get('jobs', r.get('jobs', [])):
        for leg in job.get('legs') or []:
            marks = {}
            for stp in leg.get('steps') or []:
                lp = os.path.join(log_dir, stp.get('log') or '')
                if stp.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        m = MARK.match(line.strip('\r'))
                        if m:
                            marks[m.group(1)] = m.group(2)
            res['jobs'].setdefault(job.get('key', job.get('id')), {})[leg.get('name', '')] = {
                'status': leg.get('status'), 'reason': leg.get('reason'), 'markers': marks}
    return res


WSL_HELPER = r'''import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(sys.argv[1]))
src, branch, sha, out = sys.argv[2:6]
extra = sys.argv[6:]
work = os.path.expanduser('~/qs-w')
def g(*a, check=True):
    return subprocess.run(['git', '-C', work] + list(a), check=check, capture_output=True, text=True)
if not os.path.isdir(os.path.join(work, '.git')):
    subprocess.run(['git', 'init', '-q', work], check=True)
    g('config', 'core.autocrlf', 'false')
    g('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
g('checkout', '-q', '--detach', check=False)
for t in g('tag', '-l').stdout.split():
    g('tag', '-d', t)
g('fetch', '-q', '--prune', '--update-head-ok', src,
  '+refs/heads/*:refs/heads/*', '+refs/remotes/origin/*:refs/remotes/origin/*', '+refs/tags/*:refs/tags/*', '+refs/qs/*:refs/qs/*')
g('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main', check=False)
if branch == '-':
    g('checkout', '-q', '-f', '--detach', sha)
else:
    g('checkout', '-q', '-f', '-B', branch, sha)
g('clean', '-q', '-fdx')
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
p = subprocess.run(['lci', 'run', '--json', '--parallel', '1', '--no-cache'] + extra, cwd=work, capture_output=True,
                   text=True, encoding='utf-8', errors='replace', env=env)
json.dump({'stdout': p.stdout, 'stderr': p.stderr[-2000:], 'exit': p.returncode}, open(out, 'w', encoding='utf-8'))
'''


def run_lci(case, label, sides, args):
    od = os.path.join(OUT, 'qs-' + case)
    os.makedirs(od, exist_ok=True)
    sha = g('rev-parse', 'HEAD')
    branch = g('symbolic-ref', '-q', '--short', 'HEAD', check=False) or '-'
    base = ['lci', 'run', '--json', '--parallel', '1', '--no-cache']
    if sides != 'wsl':
        wait_mem()
        p = subprocess.run(base + args, cwd=R, capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env=GENV)
        res = parse_result(p.stdout, p.stderr)
        res['exit'] = p.returncode
        res['cmd'] = ' '.join(base + args)
        res['sha'] = sha
        res['branch'] = branch
        json.dump(res, open(os.path.join(od, label + '-windows.json'), 'w', encoding='utf-8'), indent=1)
        print('  win exit', p.returncode, 'event', res['event'], 'jobs', sorted(res['jobs']),
              (res['error'] or {}).get('code', '') if isinstance(res['error'], dict) else res['error'] or '',
              flush=True)
    if sides == 'win':
        return
    g('update-ref', 'refs/qs/head', sha)
    wait_mem()
    hp = os.path.join(SCR, 'qs_wsl_helper.py')
    with open(hp, 'w', newline='\n') as f:
        f.write(WSL_HELPER)
    raw = os.path.join(SCR, 'wsl_raw.json')
    if os.path.exists(raw):
        os.remove(raw)
    wargs = ' '.join("'" + wmnt(a) + "'" for a in args)
    cmd = (f'export PATH={LINUX_PATH}; cd ~ || exit 1; python3 {wmnt(hp)} {wmnt(hp)} "{wmnt(R)}" "{branch}" {sha} '
           f'"{wmnt(raw)}" {wargs}')
    sp = os.path.join(SCR, 'wsl_run.sh')
    with open(sp, 'w', newline='\n') as f:
        f.write(cmd + '\n')
    e = dict(os.environ, MSYS_NO_PATHCONV='1')
    w = subprocess.run(['wsl', '-d', DISTRO, '--cd', '~', '-e', 'bash', wmnt(sp)], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=e)
    try:
        rw = json.load(open(raw, encoding='utf-8'))
    except Exception:
        print('  wsl failed', w.returncode, w.stdout[-400:], w.stderr[-400:], flush=True)
        return
    # log_dir in the WSL result is a Linux path: read the logs through \\wsl$ is slow; parse inside python here
    res = parse_wsl(rw)
    res['cmd'] = ' '.join(base + args)
    json.dump(res, open(os.path.join(od, label + '-linux.json'), 'w', encoding='utf-8'), indent=1)
    print('  wsl exit', res['exit'], 'event', res['event'], 'jobs', sorted(res['jobs']),
          (res['error'] or {}).get('code', '') if isinstance(res['error'], dict) else res['error'] or '', flush=True)


def parse_wsl(rw):
    try:
        envl = json.loads(rw['stdout'])
    except Exception:
        return {'exit': rw['exit'], 'error': 'bad json: ' + rw['stdout'][-800:] + rw['stderr'][-800:], 'jobs': {},
                'event': None}
    log_dir = (envl.get('result') or {}).get('log_dir') or ''
    unc = '\\\\wsl.localhost\\' + DISTRO + log_dir.replace('/', '\\')
    r = envl.get('result') or {}
    r2 = dict(r, log_dir=unc)
    envl['result'] = r2
    res = parse_result(json.dumps(envl))
    res['exit'] = rw['exit']
    return res


def gh_json(*a):
    return json.loads(subprocess.run(['gh'] + list(a), capture_output=True, text=True, encoding='utf-8',
                                     check=True).stdout)


def gh_collect(case, run_id):
    od = os.path.join(OUT, 'qs-' + case)
    os.makedirs(od, exist_ok=True)
    while True:
        r = gh_json('api', f'repos/{REPO}/actions/runs/{run_id}')
        if r['status'] == 'completed':
            break
        time.sleep(15)
    jobs = gh_json('api', f'repos/{REPO}/actions/runs/{run_id}/jobs')['jobs']
    res = {'run_id': r['id'], 'url': r['html_url'], 'conclusion': r['conclusion'], 'event': r['event'],
           'workflow': r['name'], 'path': r['path'], 'head_branch': r['head_branch'], 'head_sha': r['head_sha'],
           'legs': {}, 'markers': {}}
    for j in jobs:
        log = subprocess.run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'], capture_output=True,
                             text=True, encoding='utf-8', errors='replace').stdout
        marks = {}
        for line in log.splitlines():
            line = line.strip('\r\ufeff')
            line = re.sub(r'^\d{4}-\d\d-\d\dT[\d:.]+Z ', '', line)
            m = MARK.match(line)
            if m:
                marks[m.group(1)] = m.group(2)
        res['legs'][j['name']] = {'conclusion': j['conclusion'], 'markers': marks}
        for k, v in marks.items():
            res['markers'].setdefault(k, v)
    json.dump(res, open(os.path.join(od, 'gh-%s.json' % run_id), 'w', encoding='utf-8'), indent=1)
    print(case, 'gh', run_id, r['event'], r['name'], r['conclusion'], len(res['markers']), 'markers', flush=True)


def cmp(case, label, run_id, wf):
    od = os.path.join(OUT, 'qs-' + case)
    gh = json.load(open(os.path.join(od, 'gh-%s.json' % run_id), encoding='utf-8'))
    print('== %s %s vs %s (%s %s) %s' % (case, label, gh['url'], gh['event'], gh['workflow'], gh['conclusion']))
    for leg, lg in gh['legs'].items():
        if lg['markers'] != gh['markers']:
            diff = [k for k in set(lg['markers']) | set(gh['markers']) if lg['markers'].get(k) != gh['markers'].get(k)]
            print('  gh legs differ:', leg, sorted(diff))
    sides = {}
    for side in ('windows', 'linux'):
        fp = os.path.join(od, '%s-%s.json' % (label, side))
        if not os.path.exists(fp):
            continue
        loc = json.load(open(fp, encoding='utf-8'))
        if loc.get('error'):
            print('  ', side, 'error:', json.dumps(loc.get('error'))[:600])
        if loc.get('warnings'):
            print('  ', side, 'warnings:', json.dumps(loc.get('warnings'))[:600])
        key = '.github/workflows/' + wf
        legs = None
        for k, v in loc['jobs'].items():
            if k.startswith(wf + '/') or k.startswith(key):
                legs = v
        if legs is None:
            print('  ', side, 'no job of', wf, 'in', sorted(loc['jobs']))
            continue
        m = {}
        for ln, lg in legs.items():
            if not lg['markers']:
                print('  ', side, 'leg', ln, lg['status'], lg['reason'], 'no markers')
            for k, v in lg['markers'].items():
                m.setdefault(k, v)
        sides[side] = m
    keys = sorted(set(gh['markers']).union(*[set(m) for m in sides.values()]))
    ign = set(os.environ.get('QS_IGN', 'evk_repository,evk_sender,x_e_sender_set').split(','))
    for k in keys:
        if k in ign:
            continue
        a = gh['markers'].get(k, '<none>')
        vals = {s: mm.get(k, '<none>') for s, mm in sides.items()}
        if any(v != a for v in vals.values()):
            same = len(set(vals.values())) == 1
            print('  %s gh=%s' % (k, a[:300]))
            for s, v in vals.items():
                if v != a:
                    print('  %s %s=%s' % (' ' * len(k), 'both' if same else s, v[:300]))
                    if same:
                        break


def main():
    a = sys.argv[1:]
    if a[0] == 'setup':
        setup()
    elif a[0] == 'wf':
        write_wf()
    elif a[0] == 'lci':
        i = a.index('--')
        sides = a[3] if i > 3 else 'both'
        run_lci(a[1], a[2], sides, a[i + 1:])
    elif a[0] == 'gh':
        gh_collect(a[1], a[2])
    elif a[0] == 'cmp':
        cmp(*a[1:5])


if __name__ == '__main__':
    main()
