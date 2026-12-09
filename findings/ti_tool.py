#!/usr/bin/env python3
"""TI driver: workflow_dispatch cases and tag pushes, GitHub vs lci, one lci run at a time.

Usage (from D:\\Coding\\lci-difftest):
  python findings/ti_tool.py pub <fixture>
  python findings/ti_tool.py disp <fixture> <cases.json> [label ...]   # q_dispatch case format
  python findings/ti_tool.py tag <fixture> <tag> [light|annot:<msg>] [commit:<msg>]
Local runs: Windows then WSL, sequential, private LCI_STATE_DIR / LCI_ACTIONS_DIR, --parallel 1,
http.postBuffer=1 MiB, free commit memory >= 1500 MB before each run.
Tag mode keeps a clone in %TEMP%/ti-clone (branch fx/<fixture>), adds the tag there (optionally on a new
commit), pushes only refs/tags/<tag>, waits for the GitHub push runs of that tag, then runs
`lci run --tag <tag>` on a fresh clone detached at the tag (findings/xq_local.py).
"""
import calendar, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import difftest as d  # noqa: E402
import q_dispatch as q  # noqa: E402  (patches d.cfg for '--' pseudo names)

TMP = tempfile.gettempdir()
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
WIN_ENV = dict(GITENV, LCI_STATE_DIR=os.path.join(TMP, 'ti-state'), LCI_ACTIONS_DIR=os.path.join(TMP, 'ti-actions'))
WSL_EXPORT = ('export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576 '
              'LCI_STATE_DIR=/tmp/ti-state LCI_ACTIONS_DIR=/tmp/ti-actions; ')
os.environ.update(GITENV)


def free_mb():
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True)
    try:
        return int(p.stdout.strip())
    except ValueError:
        return 99999


def wait_mem():
    t0 = time.time()
    while True:
        m = free_mb()
        if m >= 1500:
            if time.time() - t0 > 5:
                print('NOTE waited', int(time.time() - t0), 's for memory', flush=True)
            return
        print('low commit memory', m, 'MB; waiting', flush=True)
        time.sleep(30)


def run_win(pseudo, m, args, wrapper='local.py', extra_env=None):
    wait_mem()
    out = os.path.join(d.out_dir(pseudo), 'windows.json')
    work = os.path.join(TMP, 'ti-work', pseudo.replace('/', '_'))
    env = dict(os.environ, **WIN_ENV, DIFFTEST_WORK=work,
               PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    env.update(extra_env or {})
    script = os.path.join(d.ROOT, 'harness', 'local.py') if wrapper == 'local.py' else os.path.join(HERE, wrapper)
    subprocess.run([sys.executable, script, d.URL, m['branch'], m['sha'], out] + args + ['--parallel', '1'],
                   check=True, env=env)
    print('win', pseudo, 'done', flush=True)


def run_wsl(pseudo, m, args, wrapper='local.py', extra_env=None):
    wait_mem()
    out = d.wsl_path(os.path.join(d.out_dir(pseudo), 'linux.json'))
    script = d.wsl_path(os.path.join(d.ROOT, 'harness', 'local.py') if wrapper == 'local.py'
                        else os.path.join(HERE, wrapper))
    qa = ' '.join("'" + a + "'" for a in args + ['--parallel', '1'])
    ex = ''.join(f"export {k}='{v}'; " for k, v in (extra_env or {}).items())
    cmd = (f'export PATH={d.LINUX_PATH}; {WSL_EXPORT}{ex}export DIFFTEST_WORK=/tmp/ti-work/{pseudo.replace("/", "_")}; cd ~; '
           f"python3 '{script}' '{d.URL}' '{m['branch']}' '{m['sha']}' '{out}' {qa}")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', pseudo, 'done', flush=True)


def disp(fixture, cases_file, only):
    cases = [c for c in json.load(open(cases_file, encoding='utf-8')) if not only or c['label'] in only]
    m = d.meta(fixture)
    pseudos = []
    for c in cases:
        p = fixture + '--' + c['label']
        pseudos.append(p)
        json.dump(m, open(os.path.join(d.out_dir(p), 'meta.json'), 'w'), indent=1)
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(4) as ex:
        futs = [ex.submit(q.gh_case, p, c, m) for p, c in zip(pseudos, cases)]
        for p, c in zip(pseudos, cases):  # local legs one at a time
            args, f = q.lci_args(p, c)
            try:
                run_win(p, m, args)
            except Exception as e:
                print('ERROR win', p, e, flush=True)
            wargs = [('@' + d.wsl_path(f) if a.startswith('@') else a) for a in args]
            try:
                run_wsl(p, m, wargs)
            except Exception as e:
                print('ERROR wsl', p, e, flush=True)
        for f in futs:
            f.result()
    for p in pseudos:
        d.compare(p)
        print('report', p, flush=True)


def git(*a, cwd, env=None, check=True):
    return subprocess.run(['git', '-C', cwd] + list(a), check=check, capture_output=True, text=True,
                          env=env).stdout.strip()


AUTH = dict(GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
            GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')


def tag(fixture, name, kind='light', commit_msg=None):
    m0 = d.meta(fixture)
    clone = os.path.join(TMP, 'ti-clone', fixture)
    if not os.path.exists(clone):
        subprocess.run(['git', 'clone', '-q', '--branch', m0['branch'], d.URL, clone], check=True)
    git('checkout', '-q', '--detach', m0['sha'], cwd=clone)
    env = dict(os.environ, **AUTH)
    if commit_msg:
        git('commit', '-q', '--allow-empty', '-m', commit_msg, cwd=clone, env=env)
    sha = git('rev-parse', 'HEAD', cwd=clone)
    if kind.startswith('annot:'):
        git('tag', '-a', name, '-m', kind[6:], cwd=clone, env=env)
    else:
        git('tag', name, cwd=clone)
    t0 = time.time()
    git('push', '-q', d.URL, 'refs/tags/' + name, cwd=clone)
    pseudo = fixture + '--tag-' + name.replace('/', '_')
    m = dict(m0, sha=sha, pushed=t0, tag=name)
    json.dump(m, open(os.path.join(d.out_dir(pseudo), 'meta.json'), 'w'), indent=1)
    # GitHub runs of this tag push
    res = {'runs': [], 'jobs': {}}
    end = time.time() + 1800
    runs = []
    while time.time() < end:
        runs = [r for r in d.api(f'repos/{d.REPO}/actions/runs?event=push&head_sha={sha}&per_page=100')['workflow_runs']
                if r['head_branch'] == name]
        if time.time() - t0 > 90 and all(r['status'] == 'completed' for r in runs):
            break
        time.sleep(15)
    for r in runs:
        res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['html_url']})
        wf = os.path.basename(r['path'])
        for j in d.api(f'repos/{d.REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']:
            log = ''
            if j.get('conclusion') not in ('skipped', None):
                try:
                    log = d.sh(['gh', 'api', '--allow-escape-sequences', f'repos/{d.REPO}/actions/jobs/{j["id"]}/logs'])
                except subprocess.CalledProcessError:
                    log = ''
            marks, codes = {}, []
            for line in log.splitlines():
                line = d.TS.sub('', line.rstrip('\r'))
                mm = d.MARK.match(line)
                if mm:
                    marks[mm.group(1)] = mm.group(2)
                ee = d.EXIT.search(line)
                if ee:
                    codes.append(int(ee.group(1)))
            res['jobs'][wf + '/' + j['name']] = {'conclusion': j['conclusion'], 'os': d.job_os(j.get('labels') or []),
                                                 'labels': j.get('labels'),
                                                 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []],
                                                 'markers': marks, 'exit_codes': codes, 'url': j['html_url']}
            open(os.path.join(d.out_dir(pseudo), 'gh-' + str(j['id']) + '.log'), 'w', encoding='utf-8').write(log)
    json.dump(res, open(os.path.join(d.out_dir(pseudo), 'gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', pseudo, len(res['runs']), 'runs', [os.path.basename(r['path']) for r in res['runs']], flush=True)
    args = ['--tag', name]
    for fn in (run_win, run_wsl):
        try:
            fn(pseudo, m, args, wrapper='xq_local.py', extra_env={'XQ_TAG': name})
        except Exception as e:
            print('ERROR', fn.__name__, pseudo, e, flush=True)
    d.compare(pseudo)
    print('report', pseudo, flush=True)


def main():
    cmd = sys.argv[1]
    if cmd == 'pub':
        d.publish(sys.argv[2])
    elif cmd == 'disp':
        disp(sys.argv[2], sys.argv[3], set(sys.argv[4:]))
    elif cmd == 'tag':
        kind, cmsg = 'light', None
        for a in sys.argv[4:]:
            if a.startswith('commit:'):
                cmsg = a[7:]
            else:
                kind = a
        tag(sys.argv[2], sys.argv[3], kind, cmsg)


if __name__ == '__main__':
    main()
