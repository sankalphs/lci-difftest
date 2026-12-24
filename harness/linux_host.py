#!/usr/bin/env python3
"""Linux-only driver for the harness: lci on a native Linux host against real GitHub Actions.

Usage (from the repo root on Linux): python3 harness/linux_host.py all|publish|gh|linux|compare <fixture>...
Same fixtures, branches and out/<name>/ files as difftest.py, with no Windows or WSL leg.

Environment:
  LCI          lci binary (default: lci on PATH)
  DT_HOME      private HOME for lci and the steps (default: ~/.cache/lci-difftest/home); keeps the user config clean
  DIFFTEST_WORK  clone directory (default: ~/.cache/lci-difftest/work)
Tokens, CLAUDE*, AI_AGENT and GITHUB_* variables of the calling shell are removed: lci passes the host env to steps (ADR 0032).
"""
import os, re, shutil, subprocess, sys
import concurrent.futures as cf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D  # noqa: E402

CACHE = os.path.expanduser('~/.cache/lci-difftest')
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_(AUTHOR|COMMITTER|EDITOR)', re.I)
_sh = D.sh


def sh(cmd, **kw):  # older gh has no --allow-escape-sequences
    return _sh([a for a in cmd if a != '--allow-escape-sequences'], **kw)


D.sh = sh


def clean_env():
    home = os.environ.get('DT_HOME') or os.path.join(CACHE, 'home')
    os.makedirs(home, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
    env.setdefault('RUSTUP_HOME', os.path.expanduser('~/.rustup'))
    env.update(HOME=home, DIFFTEST_WORK=os.environ.get('DIFFTEST_WORK') or os.path.join(CACHE, 'work'),
               GIT_CONFIG_GLOBAL=os.path.join(home, '.gitconfig'))
    for k, v in (('user.name', 'difftest'), ('user.email', 'difftest@example.invalid')):
        subprocess.run(['git', 'config', '--global', k, v], env=env, check=True)
    env.pop('GIT_CONFIG_GLOBAL')
    return env


def linux(name):
    m = D.meta(name)
    out = os.path.join(D.out_dir(name), 'linux.json')
    subprocess.run([sys.executable, os.path.join(D.ROOT, 'harness', 'local.py'), D.URL, m['branch'], m['sha'], out]
                   + D.cfg(name).get('lci_args', []), check=True, env=clean_env())
    print('linux', name, 'done', flush=True)


def run_all(names):
    for n in names:
        D.publish(n)
    with cf.ThreadPoolExecutor(3) as ex:
        futs = [(f.__name__, n, ex.submit(f, n)) for n in names for f in (linux, D.gh)]
        for k, n, f in futs:
            try:
                f.result()
            except Exception as e:  # keep going; the report shows what is missing
                print('ERROR', k, n, e, flush=True)
    for n in names:
        w = os.path.join(D.out_dir(n), 'windows.json')  # a stale Windows result is not of this commit
        if os.path.exists(w):
            os.remove(w)
        D.compare(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'publish': D.publish, 'gh': D.gh, 'linux': linux, 'compare': D.compare}[cmd](n)
