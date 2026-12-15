#!/usr/bin/env python3
"""RY regression sweep driver (copy of the SA method, results only under out/ry/<fx>).

Usage (from D:\\Coding\\lci-difftest):
  python findings/ry_tool.py run <fixture>...   copy out/<fx>/{gh.json,meta.json} to out/ry/<fx>, run lci on
                                                Windows (+WSL), compare against the recorded GitHub data
  python findings/ry_tool.py list               print progress
The recorded out/<fx>/ files are never written. Windows clones go to %TEMP%/ry-scratch/work, WSL clones to
~/ry-work; both are deleted after each fixture unless a side turns MATCH -> DIFF (kept for triage).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
sys.path.insert(0, os.path.join(ROOT, 'findings'))
import difftest as D  # noqa: E402
import sa_tool as S  # noqa: E402

TMP = tempfile.gettempdir()
WORK = os.path.join(TMP, 'ry-scratch', 'work')
PROG = os.path.join(ROOT, 'findings', 'ry_progress.json')
RYOUT = os.path.join(ROOT, 'out', 'ry')


def ry_out_dir(name):
    d = os.path.join(RYOUT, name)
    os.makedirs(d, exist_ok=True)
    return d


D.out_dir = ry_out_dir
ENV = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576',
           DIFFTEST_WORK=WORK)


def run_win(name, timeout=900):
    m = D.meta(name)
    out = os.path.join(ry_out_dir(name), 'windows.json')
    cmd = [sys.executable, os.path.join(ROOT, 'harness', 'local.py'), D.URL, m['branch'], m['sha'], out] + \
        D.cfg(name).get('lci_args', [])
    env = dict(ENV, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    return _run(cmd, env, timeout, 'win', name)


def run_linux(name, timeout=900):
    m = D.meta(name)
    out = D.wsl_path(os.path.join(ry_out_dir(name), 'linux.json'))
    script = D.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in D.cfg(name).get('lci_args', []))
    cmd = (f'export PATH={D.LINUX_PATH}; export DIFFTEST_WORK=$HOME/ry-work; '
           'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; cd ~; '
           f"python3 '{script}' '{D.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    return _run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], env, timeout, 'linux', name)


def _run(cmd, env, timeout, side, name):
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding='utf-8', errors='replace')
    try:
        outp, _ = p.communicate(timeout=timeout)
        ok, tail = p.returncode == 0, outp[-600:]
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        if side == 'linux':
            subprocess.run(['wsl', '-d', D.DISTRO, '-e', 'bash', D.wsl_path(os.path.join(TMP, 'ry-scratch', 'rykill.sh'))],
                           capture_output=True, env=dict(os.environ, MSYS_NO_PATHCONV='1'))
        try:
            p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            pass
        ok, tail = False, 'TIMEOUT'
    S.log(f'  {side} {name}: {"ok" if ok else "FAIL"} {round(time.time() - t0)}s' + ('' if ok else ' ' + S.norm((outp[:400] + ' ... ' if ok is False and tail != 'TIMEOUT' else '') + tail)))
    return ok


def diff_lines(report, side):
    if not os.path.exists(report):
        return []
    txt = open(report, encoding='utf-8', errors='replace').read()
    m = re.search(r'^## ' + side + r' \(.*?\)\n\n(.*?)(?=^## |\Z)', txt, re.M | re.S)
    if not m:
        return []
    out = []
    for ln in m.group(1).splitlines():
        if not ln.startswith('- ') or ln == '- MATCH':
            continue
        # work dir and RUNNER_TEMP layout differ between the harness and this driver
        ln = ln.replace('ry-scratch/work', 'lci-difftest-work').replace('ry-scratch\\work', 'lci-difftest-work')
        ln = ln.replace('/ry-work/', '/difftest-work/')
        ln = re.sub(r'lci-(?:temp-)?\d+', 'lci-N', ln)
        ln = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '<uuid>', ln)
        out.append(ln)
    return out


def load():
    return json.load(open(PROG)) if os.path.exists(PROG) else {}


def run(name):
    src = os.path.join(ROOT, 'out', name)
    if not os.path.exists(os.path.join(src, 'gh.json')) or not os.path.exists(os.path.join(src, 'meta.json')):
        S.log('skip', name, 'no gh.json/meta.json')
        return
    d = ry_out_dir(name)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    for f in ('gh.json', 'meta.json'):
        shutil.copy2(os.path.join(src, f), os.path.join(d, f))
    old = S.sides(os.path.join(src, 'report.md'))
    gj = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))['jobs'].values()
    gos = {j['os'] for j in gj}
    do_win = 'windows' in old and 'windows' in gos
    wsl_tool = S.wsl_lacks(S.fx_text(name))
    do_linux = 'linux' in old and 'linux' in gos and not wsl_tool
    S.log('fixture', name, 'old', old, 'win' if do_win else '-', 'linux' if do_linux else ('-(WSL tool)' if wsl_tool else '-'))
    res = {'old': old, 'wsl': do_linux, 'win': do_win, 'wsl_tool': wsl_tool}
    if do_win:
        S.wait_mem()
        res['win_ok'] = run_win(name)
        if not res['win_ok']:  # transient clone failures (git exit 128): retry once
            S.wait_mem()
            res['win_ok'] = res['win_retry'] = run_win(name)
    if do_linux:
        S.wait_mem()
        res['linux_ok'] = run_linux(name)
        if not res['linux_ok']:
            S.wait_mem()
            res['linux_ok'] = res['linux_retry'] = run_linux(name)
    if os.path.exists(os.path.join(d, 'windows.json')) or os.path.exists(os.path.join(d, 'linux.json')):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            D.compare(name)
    rp = os.path.join(d, 'report.md')
    res['new'] = S.sides(rp)
    res['ts'] = time.strftime('%Y-%m-%d %H:%M')
    tags, newd, gone = [], {}, {}
    for s in ('windows', 'linux'):
        o, n = old.get(s), res['new'].get(s)
        ran = res.get('win_ok') if s == 'windows' else res.get('linux_ok')
        if o and ran is False:
            tags.append(s + ':NORUN')
        elif o == 'MATCH' and n == 'DIFF':
            tags.append(s + ':REGRESSION?')
        elif o == 'DIFF' and n == 'MATCH':
            tags.append(s + ':fixed')
        if o == 'DIFF' and n == 'DIFF':
            ol = set(diff_lines(os.path.join(src, 'report.md'), s))
            nl = set(diff_lines(rp, s))
            if nl - ol:
                newd[s] = sorted(nl - ol)[:20]
                tags.append(s + ':newdiff')
            if ol - nl:
                gone[s] = sorted(ol - nl)[:20]
                tags.append(s + ':gonediff')
    res['tags'], res['newdiff'], res['gonediff'] = tags, newd, gone
    S.log('  result', name, res['new'], tags)
    m = json.load(open(os.path.join(d, 'meta.json')))
    wd = m['branch'].replace('/', '_') + '-' + m['sha'][:8]
    if not any('REGRESSION' in t for t in tags):
        cleanup(wd)
    else:
        res['kept'] = wd
    prog = load()
    prog[name] = res
    json.dump(prog, open(PROG, 'w'), indent=1)


def cleanup(wd):
    p = os.path.join(WORK, wd)
    if os.path.exists(p):
        subprocess.run(['cmd', '/c', 'attrib', '-R', '/S', '/D', p + '\\*'], capture_output=True)
        shutil.rmtree('\\\\?\\' + os.path.abspath(p), ignore_errors=True)  # names ending in dot/space
    subprocess.run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'rm', '-rf', 'ry-work/' + wd],
                   capture_output=True, env=dict(os.environ, MSYS_NO_PATHCONV='1'))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        names = sys.argv[2:]
        if len(names) == 1 and names[0].startswith('@'):
            names = json.load(open(names[0][1:]))
        done = load()
        for n in names:
            if n in done and os.environ.get('RY_REDO') != '1':
                continue
            try:
                run(n)
            except Exception as e:
                S.log('ERROR', n, repr(e))
    elif sys.argv[1] == 'list':
        for k, v in load().items():
            print(k, v.get('old'), v.get('new'), v.get('tags'))
