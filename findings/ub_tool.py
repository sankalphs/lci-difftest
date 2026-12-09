#!/usr/bin/env python3
"""UB: run fixtures with the lci MAIN build (private state) and compare with existing GitHub results.

Usage (from D:\\Coding\\lci-difftest):
  python findings/ub_tool.py [--base] win|wsl|both <fx>...   run legs into out/ub-main/<fx>/ (or out/ub-base/<fx>/)
  python findings/ub_tool.py cmp <fx>...                     compare main and base (if any) with GitHub and old reports
Main binaries: %TEMP%/ub-bin/lci.exe (Windows) and /tmp/ub-bin/lci (WSL), built from sankalphs/lci main.
Main runs set LCI_STATE_DIR / LCI_TOOL_CACHE / LCI_ACTIONS_DIR to private dirs under ub-state.
--base runs the installed lci (5b2d0a9) with the same args (default state dirs).
"""
import json, os, re, shutil, subprocess, sys, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest  # noqa: E402

TEMP = os.environ.get('TEMP') or os.environ.get('TMP')
WIN_BIN = os.path.join(TEMP, 'ub-bin')
WIN_STATE = os.path.join(TEMP, 'ub-state')
BASE_WIN = os.path.expanduser('~/AppData/Local/Programs/lci/lci.exe')
BASE = '--base' in sys.argv
OUT = 'ub-base' if BASE else 'ub-main'
_cfg = difftest.cfg
difftest.cfg = lambda n: _cfg(n.split('/')[-1])
SKIP = {'vm-nodefork2', 'vm-noderun', 'vm-race', 'vv-subssh', 'zw-cache'}


def excluded(fx):
    if fx in SKIP:
        return 'skip list'
    if 'u' in json.load(open(os.path.join(ROOT, 'out', fx, 'meta.json'))):
        return 'multi-commit fixture'
    a = _cfg(fx).get('lci_args', [])
    for bad in ('--secret', '--isolate', '--hosted', '--pr', '--event-file'):
        if any(x == bad or x.startswith(bad + '=') for x in a):
            return 'lci_args ' + bad
    return ''


def args_for(fx):
    a = list(_cfg(fx).get('lci_args', []))
    out, skip = [], False
    for x in a:
        if skip:
            skip = False
            continue
        if x == '--parallel':
            skip = True
            continue
        if x.startswith('--parallel='):
            continue
        out.append(x)
    return out + ['--parallel', '1']


def prep(fx, side):
    d = os.path.join(ROOT, 'out', OUT, fx)
    os.makedirs(d, exist_ok=True)
    for f in ('meta.json', 'gh.json'):
        shutil.copy(os.path.join(ROOT, 'out', fx, f), os.path.join(d, f))
    p = os.path.join(d, side + '.json')
    if os.path.exists(p):
        os.remove(p)
    return d


def win(fx):
    d = prep(fx, 'windows')
    m = difftest.meta(fx)
    env = dict(os.environ)
    env['DIFFTEST_WORK'] = os.path.join(TEMP, 'ub-work')
    if BASE:
        env['LCI'] = BASE_WIN
    else:
        env['PATH'] = WIN_BIN + os.pathsep + env['PATH']
        env['LCI'] = os.path.join(WIN_BIN, 'lci.exe')
        for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
            env[k] = os.path.join(WIN_STATE, sub)
            os.makedirs(env[k], exist_ok=True)
    env['PATH'] = os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'local.py'), difftest.URL, m['branch'], m['sha'],
                    os.path.join(d, 'windows.json')] + args_for(fx), env=env, timeout=1800)
    print('win', OUT, fx, 'done', flush=True)


def wsl(fx):
    d = prep(fx, 'linux')
    m = difftest.meta(fx)
    out = difftest.wsl_path(os.path.join(d, 'linux.json'))
    script = difftest.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in args_for(fx))
    if BASE:
        pre = 'export PATH=' + difftest.LINUX_PATH + '; export LCI=$HOME/.local/bin/lci; '
    else:
        src = difftest.wsl_path(os.path.join(WIN_BIN, 'lci-linux'))
        pre = (f"[ -x /tmp/ub-bin/lci ] || {{ mkdir -p /tmp/ub-bin && cp '{src}' /tmp/ub-bin/lci && chmod +x /tmp/ub-bin/lci; }}; "
               'export PATH=/tmp/ub-bin:' + difftest.LINUX_PATH + '; export LCI=/tmp/ub-bin/lci; '
               'export LCI_STATE_DIR=/tmp/ub-state/state; '
               'export LCI_TOOL_CACHE=/tmp/ub-state/tools; export LCI_ACTIONS_DIR=/tmp/ub-state/actions; '
               'mkdir -p /tmp/ub-state/state /tmp/ub-state/tools /tmp/ub-state/actions; ')
    cmd = (pre + 'export DIFFTEST_WORK=/tmp/ub-work; mkdir -p /tmp/ub-work; cd ~; '
           f"timeout 1800 python3 '{script}' '{difftest.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    subprocess.run(['wsl', '-d', difftest.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd],
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'), timeout=2000)
    print('wsl', OUT, fx, 'done', flush=True)


def report_diffs(path):
    res = {}
    if not os.path.exists(path):
        return res
    side = None
    for line in open(path, encoding='utf-8'):
        mm = re.match(r'^## (windows|linux) ', line)
        if mm:
            side = mm.group(1)
            res[side] = []
            continue
        if side and line.startswith('- ') and line.strip() != '- MATCH':
            res[side].append(re.sub(r'"(work|log_dir|hint)": "[^"]*"', '', line.rstrip())[:400])
    return res


def run_cmp(out, fx):
    import io, contextlib
    d = os.path.join(ROOT, 'out', out, fx)
    if not os.path.isdir(d):
        return None
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            difftest.compare(out + '/' + fx)
        except Exception as e:  # noqa: BLE001
            return {'error': str(e)}
    return report_diffs(os.path.join(d, 'report.md'))


def lci_err(out, fx, side):
    p = os.path.join(ROOT, 'out', out, fx, side + '.json')
    if not os.path.exists(p):
        return 'MISSING'
    e = json.load(open(p, encoding='utf-8')).get('error')
    return (e.get('code') if isinstance(e, dict) else str(e)[:80]) if e else 'ok'


def cmp(fx):
    g = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))
    concl = ','.join(sorted({str(r['conclusion']) for r in g['runs']}))
    old = report_diffs(os.path.join(ROOT, 'out', fx, 'report.md'))
    new = run_cmp('ub-main', fx) or {}
    base = run_cmp('ub-base', fx)
    for side, osn in (('windows', 'windows'), ('linux', 'linux')):
        nj = sum(1 for v in g['jobs'].values() if v['os'] == osn)
        ref = base.get(side) if base and side in base else old.get(side, [])
        refname = 'base' if base and side in base else 'old'
        n = new.get(side)
        if n is None:
            print(f'{fx} {side}: main MISSING ({lci_err("ub-main", fx, side)})')
            continue
        o = set(ref)
        tag = 'SAME' if o == set(n) else 'CHANGED'
        print(f'{fx} {side}: gh_jobs={nj} gh={concl} main_err={lci_err("ub-main", fx, side)} '
              f'{refname}={len(o)} main={len(n)} {tag}')
        for x in sorted(o - set(n)):
            print('   gone:', x[:300])
        for x in sorted(set(n) - o):
            print('   new: ', x[:300])


if __name__ == '__main__':
    av = [a for a in sys.argv[1:] if a != '--base']
    cmd, names = av[0], av[1:]
    if cmd == 'cmp':
        for n in names:
            cmp(n)
        sys.exit(0)
    run = []
    for n in names:
        why = excluded(n)
        if why:
            print('EXCLUDED', n, why, flush=True)
        else:
            run.append(n)
    if cmd == 'both':
        with cf.ThreadPoolExecutor(2) as ex:
            for n in run:
                fs = [ex.submit(win, n), ex.submit(wsl, n)]
                for f in fs:
                    try:
                        f.result()
                    except Exception as e:  # noqa: BLE001
                        print('ERROR', n, e, flush=True)
    else:
        for n in run:
            try:
                {'win': win, 'wsl': wsl}[cmd](n)
            except Exception as e:  # noqa: BLE001
                print('ERROR', n, e, flush=True)
