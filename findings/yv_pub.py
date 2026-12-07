#!/usr/bin/env python3
"""YV runner: publish (xu_pub: gitlinks, exec, symlinks) and run lci through findings/yv_local.py.

Usage (from D:\\Coding\\lci-difftest): python findings/yv_pub.py all|publish|win|linux|gh|compare <fixture>...
fixtures/<name>/yv.json (optional): {"base": [...], "work": [...]}; see findings/yv_local.py.
"@SHA:<fixture>@" in yv.json and xu.json values is replaced by the published sha of that fixture.
"""
import base64, json, os, re, subprocess, sys, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
sys.path.insert(0, HERE)
import difftest as d  # noqa: E402
import xu_pub  # noqa: E402

os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def subst(text):
    return re.sub(r'@SHA:([A-Za-z0-9_.\-]+)@', lambda m: d.meta(m.group(1))['sha'], text)


def ycfg(name):
    p = os.path.join(d.ROOT, 'fixtures', name, 'yv.json')
    return json.loads(subst(open(p, encoding='utf-8').read())) if os.path.exists(p) else {}


_xcfg = xu_pub.xcfg


def xcfg(name):
    x = _xcfg(name)
    return json.loads(subst(json.dumps(x)))


xu_pub.xcfg = xcfg


def env_cfg(name):
    return base64.b64encode(json.dumps(ycfg(name), separators=(',', ':')).encode()).decode()


def win(name):
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows.json')
    env = dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'], YV_CFG=env_cfg(name))
    subprocess.run([sys.executable, os.path.join(HERE, 'yv_local.py'), d.URL, m['branch'], m['sha'], out]
                   + d.cfg(name).get('lci_args', []), check=True, env=env)
    print('win', name, 'done')


def linux(name):
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux.json'))
    script = d.wsl_path(os.path.join(HERE, 'yv_local.py'))
    args = ' '.join("'" + a + "'" for a in d.cfg(name).get('lci_args', []))
    cmd = (f"export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export YV_CFG='{env_cfg(name)}'; cd ~; "
           f"python3 '{script}' '{d.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)
    print('linux', name, 'done')


def run_all(names, pub=True):
    if pub:
        for n in names:
            xu_pub.publish(n)
    # One local leg at a time (low memory); GitHub in parallel.
    with cf.ThreadPoolExecutor(2) as ex:
        ghf = [ex.submit(d.gh, n) for n in names]
        for n in names:
            for f in (win, linux):
                try:
                    f(n)
                except Exception as e:
                    print('ERROR', f.__name__, n, e)
        for f in ghf:
            try:
                f.result()
            except Exception as e:
                print('ERROR gh', e)
    for n in names:
        d.compare(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    elif cmd == 'local':
        run_all(names, pub=False)
    else:
        for n in names:
            {'publish': xu_pub.publish, 'gh': d.gh, 'win': win, 'linux': linux, 'compare': d.compare}[cmd](n)
