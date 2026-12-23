#!/usr/bin/env python3
"""NW: run states of one clone in order, each mode with its own new HOME.

nw_run.py <mode> <fixture>[@home] <fixture>...   mode: S (shared), I (--isolate), H (--hosted), P (--isolate --parallel 3)
All fixtures are commits of one repository (the files of the next one replace the last). `+new` runs the last state again with a new HOME (control).
`--keep` keeps the private HOME and prints it. Env: DT (work folder), LCI.
"""
import glob, json, os, pwd, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import linux_host as L, ns_run as N  # noqa: E402
FL = {'S': ['--isolate=false'], 'I': ['--isolate'], 'H': ['--hosted'], 'P': ['--isolate', '--parallel', '3']}


REAL = [os.path.join(pwd.getpwuid(os.getuid()).pw_dir, x) for x in ('.m2', '.gradle', '.ivy2', '.sbt', '.npmrc', '.config/go', '.config/pip', '.config/composer', '.bundle', '.cargo/config.toml', '.cargo/bin', '.local/bin', '.local/share/pipx', '.profile', '.bashrc', '.aws', '.bun/install/cache')] + ['/usr/local/share/.config', '/opt/node22/bin'] + ['/opt/node22/lib/node_modules/%s/package.json' % x for x in ('npm', 'pnpm', 'yarn', 'corepack')]


def real():
    out = {}
    for r in REAL:
        for d, _, fs in os.walk(r) if os.path.isdir(r) else [(os.path.dirname(r), [], [os.path.basename(r)])]:
            for f in fs:
                try:
                    out[os.path.join(d, f)] = os.lstat(os.path.join(d, f)).st_mtime_ns
                except OSError:
                    pass
    return out


def snap(h):
    return {os.path.relpath(os.path.join(d, f), h) for d, _, fs in os.walk(h) for f in fs}


def main():
    a = sys.argv[1:]; keep = '--keep' in a; a = [x for x in a if x != '--keep']; only = []
    if '--job' in a:
        i = a.index('--job'); only = ['--job', a[i + 1]]; del a[i:i + 2]
    mode, fxs = a[0], a[1:]
    for fx in fxs:                    # steps that change the machine never run here
        for f in glob.glob(os.path.join(ROOT, 'fixtures', fx, '.github/workflows/*')):
            bad = re.search(r'npm (install|i|add) (-g|--global)|\bnpm link|yarn (global|link)|\bsudo\b|apt-get', open(f).read())
            if bad:
                sys.exit('refused, %s has: %s' % (fx, bad.group(0)))
    k = 0
    while os.path.exists('%s/%s%d' % (os.environ['DT'], mode.lower(), k)): k += 1
    base = '%s/%s%d' % (os.environ['DT'], mode.lower(), k); os.makedirs(base); home = base + '/h0'; os.makedirs(base + '/t')
    os.environ['DT_HOME'] = home; w = base + '/repo'; n = 0
    for fx in fxs:
        if fx == '+new':
            n += 1; home = base + '/h%d' % n; os.environ['DT_HOME'] = home
        env = L.clean_env(); env.update(TMPDIR=base + '/t', PATH=env['PATH'])
        for k in ('NPM_CONFIG_USERCONFIG', 'XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'CARGO_HOME', 'GOPATH', 'GRADLE_USER_HOME', 'PIPX_HOME', 'PIP_CONFIG_FILE', 'PLAYWRIGHT_BROWSERS_PATH', 'PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD', 'BUN_INSTALL'):
            env.pop(k, None)
        # Java takes user.home from the user database, not from $HOME: without this Maven and Gradle write to the real home
        env['JAVA_TOOL_OPTIONS'] = (env.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + home).strip(); env['GRADLE_USER_HOME'] = home + '/.gradle'
        env['LCI_TOOL_CACHE'] = os.environ['DT'] + '/toolcache'
        g = lambda *c: subprocess.run(['git', '-C', w] + list(c), env=env, check=True, capture_output=True)
        if fx != '+new':
            if not os.path.exists(w):
                os.makedirs(w); g('init', '-q', '-b', 'main'); g('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
            g('rm', '-rqf', '--ignore-unmatch', '.')
            shutil.copytree(os.path.join(ROOT, 'fixtures', fx), w, dirs_exist_ok=True)
            g('add', '-A'); g('commit', '-q', '--allow-empty', '-m', fx)
        b4 = snap(home); rb = real()
        p = subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json', '--no-cache'] + FL[mode] + only, cwd=w, env=env, capture_output=True, text=True, timeout=1500)
        try:
            r = json.loads(p.stdout); res = r.get('result') or {}; ld = res['log_dir']
        except Exception as e:
            print('ERR', e, p.stdout[-800:], p.stderr[-800:]); return
        full = json.load(open(ld + '/result.json')); jobs = N.lci_norm(full, ld)
        print('==', mode, fx, 'exit', p.returncode, 'gaps', full.get('gaps'), 'warnings', [x[:150] for x in (full.get('warnings') or [])], 'parity', full.get('parity'))
        for k, v in jobs.items():
            print('   %-28s %-8s %s %s' % (k.split('/', 1)[1], v['conclusion'], v['markers'], v['exit_codes']))
        leak = sorted(k for k, v in real().items() if rb.get(k) != v)
        if leak:
            print('!! REAL HOME CHANGED (by this run or by another process), stop:', leak[:10]); return
        new = {}
        for f in snap(home) - b4:
            t = '/'.join(f.split('/')[:3]) if f.startswith(('.cache/', '.local/', '.config/')) else '/'.join(f.split('/')[:2]); new[t] = new.get(t, 0) + 1
        print('   new in HOME:', dict(sorted(new.items(), key=lambda x: -x[1])[:14]))
    print('kept' if keep else 'base', base)


if __name__ == '__main__':
    main()
