#!/usr/bin/env python3
"""AN driver: one commit, many surroundings. Runs lci in a base surrounding and in variants, and compares the whole normalized answer (Linux only).

AN_WORK=<own folder> LCI=<binary> an_drv.py list | run <fixture,...|own> <variant regex> [mode...] | pairs <rows> <seed> | show <fixture> <variant> [mode]
Modes: default isolate hosted. Each run has its own sandbox below $AN_WORK/r with a private HOME, TMPDIR and cache; the clone is copied from $AN_WORK/cl.
Results go to $AN_WORK/res.jsonl; a difference is a list of `field: base -> variant`.
"""
import json, os, random, re, shutil, subprocess, sys, time, itertools
import concurrent.futures as cf
W, LCI = os.path.realpath(os.environ['AN_WORK']), os.environ['LCI']
assert W.count('/') > 3 and W.endswith('/an')
URL = 'https://github.com/sankalphs/lci-difftest.git'
OWN = ['an-probe', 'an-tools', 'an-act', 'an-red', 'an-dock']
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_(AUTHOR|COMMITTER|EDITOR)|^AWS_|^AN_WORK$|^LCI|^DT_|^DIFFTEST|^OLDPWD$|^PWD$|^SHLVL$|^_$|^XDG_|^TMPDIR$|^TERM$|^DEBUG$', re.I)


def rm(p):
    r = os.path.realpath(p)
    assert r.startswith((W + '/r/', W + '/cl/')), r
    if os.path.lexists(p):
        subprocess.run(['chmod', '-R', 'u+rwX', r], capture_output=True)
        shutil.rmtree(r, ignore_errors=True)


def rustup():
    rd = W + '/ru'
    if not os.path.isdir(rd + '/toolchains'):
        os.makedirs(rd + '/toolchains')
        os.symlink(os.path.expanduser('~/.rustup/toolchains/stable-x86_64-unknown-linux-gnu'), rd + '/toolchains/an-host')
        open(rd + '/settings.toml', 'w').write('version = "12"\ndefault_toolchain = "an-host"\nprofile = "minimal"\n')
    return rd


def base_env(box):
    e = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
    e.update(HOME=box + '/home', TMPDIR=box + '/t', LANG='C.UTF-8', GIT_CONFIG_NOSYSTEM='1', XDG_CACHE_HOME=box + '/xc', LCI_TOOL_CACHE=W + '/tc',
             RUSTUP_HOME=rustup(), CARGO_HOME=W + '/ca', GOCACHE=W + '/gocache')
    e['PATH'] = ':'.join(p for p in e['PATH'].split(':') if p and '/.local/share/' not in p)
    return e


def mkhome(h):
    os.makedirs(h, exist_ok=True)
    open(h + '/.gitconfig', 'w').write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n')


def clone(fx):
    d = W + '/cl/' + fx
    if os.path.isdir(d + '/.git'):
        return d
    e = base_env(W + '/r/_c'); mkhome(e['HOME'])
    g = lambda *a: subprocess.run(['git', *a], check=True, env=e, capture_output=True)
    g('clone', '-q', '--no-tags', '--single-branch', '-b', 'fx/' + fx, URL, d)
    g('-C', d, 'branch', '--unset-upstream'); g('-C', d, 'update-ref', '-d', 'refs/remotes/origin/fx/' + fx)
    return d


# ---- variants: name -> dict(path=, link=, env=, home=, cwd=, pre=, sh=, args=) ; {B} is the sandbox
V = {'base': {}, 'base2': {}}
long = lambda n: 'p' + 'abcdefghi/' * 40
for n, l in (('len60', 60), ('len120', 120), ('len200', 200), ('len400', 400)):
    V['path-' + n] = {'len': l}
V['path-len10'] = {'jailrepo': '/tmp/an/x1'}
for k, s in dict(space='my repo', hash='a#b', pct='a%20b', pct2='100%s', amp='a&b', quote="it's", dquote='a"b', dollar='a$HOME', tick='a`id`b', colon='a:b', comma='a,b', eq='a=b', at='user@host', brk='[x]',
                 tilde='~', tilde2='a~1', nfc='caf\u00e9', nfd='cafe\u0301', cjk='\u6e2c\u8a66 \U0001f680', dash='-n', star='a*b', qm='a?b', brace='{a,b}', paren='a(b)', semi='a;b', excl='a!b', bslash='a\\b', plus='a+b',
                 pipe='a|b', lt='a<b>', dot='.hidden', dot2='repo.git', trail='repo ', lead=' repo', nl='a\nb', tab='a\tb', nonutf='a\udcffb', caps='MyRepo', expr='${{ x }}', cmd='::error::x', nm='node_modules', github='.github', tmpname='tmp', vendor='vendor', gitsub='x.git/repo').items():
    V['name-' + k] = {'name': s}
V['path-symlink'] = {'link': True}
V['path-linkparent'] = {'linkparent': True}
V['path-tmpfs'] = {'tmpfs': 'repo'}
for k, fs in {'git': {}, 'package.json': {'package.json': '{"name":"up","type":"module","private":true,"workspaces":["*"]}'}, 'npmrc': {'.npmrc': 'ignore-scripts=true\n'}, 'nvmrc': {'.nvmrc': '14\n'},
              'pyproject': {'pyproject.toml': '[tool.pytest.ini_options]\naddopts = "--nope"\n'}, 'editorconfig': {'.editorconfig': 'root = true\n'}, 'go.work': {'go.work': 'go 1.21\n'},
              'Cargo.toml': {'Cargo.toml': '[workspace]\nmembers = []\n'}, 'cargo-config': {'.cargo/config.toml': '[build]\ntarget-dir = "up-target"\n'}, 'tsconfig': {'tsconfig.json': '{}'}, 'eslintrc': {'.eslintrc': '{}'},
              'pytest.ini': {'pytest.ini': '[pytest]\naddopts = --nope\n'}, 'gitignore': {'.gitignore': '*\n'}, 'lciyml': {'.lci.yml': 'skip_jobs: [good, py]\nisolate: true\n'}, 'python-version': {'.python-version': '3.9\n'}, 'tool-versions': {'.tool-versions': 'python 3.9\nnodejs 14\n'},
              'workflows': {'.github/workflows/up.yml': 'on: push\njobs: {up: {runs-on: ubuntu-latest, steps: [{run: exit 1}]}}\n'}}.items():
    V['above-' + k] = {'above': fs, 'abovegit': k == 'git'}
V.update({
    'tmp-unset': {'env': {'TMPDIR': None}, 'tmpns': True}, 'tmp-empty': {'env': {'TMPDIR': ''}, 'tmpns': True}, 'tmp-long': {'env': {'TMPDIR': '{B}/' + 'long' * 30}, 'mk': ['{B}/' + 'long' * 30]}, 'tmp-space': {'env': {'TMPDIR': '{B}/my tmp'}, 'mk': ['{B}/my tmp']},
    'tmp-colon': {'env': {'TMPDIR': '{B}/a:b'}, 'mk': ['{B}/a:b']}, 'tmp-comma': {'env': {'TMPDIR': '{B}/a,b'}, 'mk': ['{B}/a,b']}, 'tmp-quote': {'env': {'TMPDIR': "{B}/it's"}, 'mk': ["{B}/it's"]}, 'tmp-dollar': {'env': {'TMPDIR': '{B}/a$b'}, 'mk': ['{B}/a$b']}, 'tmp-brk': {'env': {'TMPDIR': '{B}/[x]'}, 'mk': ['{B}/[x]']}, 'tmp-excl': {'env': {'TMPDIR': '{B}/!x#y'}, 'mk': ['{B}/!x#y']}, 'tmp-uni': {'env': {'TMPDIR': '{B}/cafe\u0301'}, 'mk': ['{B}/cafe\u0301']}, 'tmp-dot': {'env': {'TMPDIR': '{B}/.cache/t'}, 'mk': ['{B}/.cache/t']},
    'tmp-tmpfs': {'tmpfs': 't'}, 'tmp-link': {'env': {'TMPDIR': '{B}/tl'}, 'ln': [('{B}/t', '{B}/tl')]}, 'tmp-missing': {'env': {'TMPDIR': '{B}/none'}}, 'tmp-rel': {'env': {'TMPDIR': 'reltmp'}, 'mk': ['{R}/reltmp']}, 'tmp-reldot': {'env': {'TMPDIR': '.'}}, 'tmp-relout': {'env': {'TMPDIR': '../t'}},
    'tmp-inrepo': {'env': {'TMPDIR': '{R}/ign/t'}, 'mk': ['{R}/ign/t'], 'exclude': 'ign/'}, 'tmp-slash': {'env': {'TMPDIR': '{B}/t/'}}, 'tmp-dots': {'env': {'TMPDIR': '{B}/home/../t'}}, 'tmp-0700': {'chmod': [('{B}/t', 0o700)]}, 'tmp-1777': {'chmod': [('{B}/t', 0o1777)]}, 'tmp-samehome': {'env': {'TMPDIR': '{B}/home'}},
    'home-long': {'home': '{B}/' + 'h' * 120}, 'home-space': {'home': '{B}/my home'}, 'home-link': {'homelink': True}, 'home-missing': {'env': {'HOME': '{B}/nohome'}}, 'home-unset': {'env': {'HOME': None}}, 'home-empty': {'env': {'HOME': ''}}, 'home-rel': {'env': {'HOME': 'relhome'}},
    'home-slashend': {'env': {'HOME': '{B}/home/'}}, 'home-uni': {'home': '{B}/caf\u00e9'}, 'home-colon': {'home': '{B}/a:b'}, 'home-dollar': {'home': '{B}/a$b'}, 'home-quote': {'home': "{B}/it's"}, 'home-hash': {'home': '{B}/a#b'}, 'home-repo': {'env': {'HOME': '{R}'}}, 'home-parent': {'env': {'HOME': '{P}'}},
    'xdg-relcache': {'env': {'XDG_CACHE_HOME': 'relcache'}}, 'xdg-emptycache': {'env': {'XDG_CACHE_HOME': ''}}, 'xdg-nocache': {'env': {'XDG_CACHE_HOME': None}}, 'xdg-misscache': {'env': {'XDG_CACHE_HOME': '{B}/no/such'}}, 'xdg-spacecache': {'env': {'XDG_CACHE_HOME': '{B}/x c'}}, 'xdg-config': {'env': {'XDG_CONFIG_HOME': '{B}/cfg'}}, 'xdg-relconfig': {'env': {'XDG_CONFIG_HOME': 'cfg'}},
    'xdg-data': {'env': {'XDG_DATA_HOME': '{B}/data', 'XDG_STATE_HOME': '{B}/state', 'XDG_RUNTIME_DIR': '{B}/run'}}, 'xdg-datarel': {'env': {'XDG_DATA_HOME': 'data', 'XDG_STATE_HOME': '', 'XDG_RUNTIME_DIR': 'none'}}, 'tc-rel': {'env': {'LCI_TOOL_CACHE': '../relx'}}, 'tc-space': {'env': {'LCI_TOOL_CACHE': '{B}/tool cache'}}, 'tc-empty': {'env': {'LCI_TOOL_CACHE': ''}},
    'cwd-deep': {'cwd': '.github/workflows'}, 'cwd-ignored': {'cwd': 'ignx/deep', 'mk': ['{R}/ignx/deep'], 'exclude': 'ignx/'}, 'cwd-link': {'cwdlink': True}, 'cwd-flag': {'cwdflag': True}, 'cwd-flagrel': {'cwdflag': 'rel'}, 'cwd-pwdwrong': {'env': {'PWD': '/usr'}}, 'cwd-pwdlink': {'pwdlink': True}, 'cwd-git': {'cwd': '.git'}, 'cwd-lci': {'cwd': '.git/lci', 'mk': ['{R}/.git/lci']},
    'lang-C': {'env': {'LANG': 'C'}}, 'lang-unset': {'env': {'LANG': None}}, 'lang-de': {'env': {'LANG': 'de_DE.UTF-8', 'LC_ALL': 'de_DE.UTF-8'}}, 'lang-lcallC': {'env': {'LC_ALL': 'C'}}, 'lang-tr': {'env': {'LC_ALL': 'tr_TR.ISO-8859-9', 'LANGUAGE': 'tr'}},
    'tz-tokyo': {'env': {'TZ': 'Asia/Tokyo'}}, 'tz-bad': {'env': {'TZ': 'No/Where'}}, 'tz-empty': {'env': {'TZ': ''}}, 'tz-half': {'env': {'TZ': 'XXX+5:45'}},
    'umask-002': {'sh': 'umask 002; '}, 'umask-077': {'sh': 'umask 077; '}, 'umask-000': {'sh': 'umask 000; '}, 'umask-027': {'sh': 'umask 027; '},
    'PATH-double': {'path': lambda p, b: p + ':' + p}, 'PATH-empty1': {'path': lambda p, b: ':' + p}, 'PATH-emptyend': {'path': lambda p, b: p + ':'}, 'PATH-emptymid': {'path': lambda p, b: p.replace(':', '::', 1)}, 'PATH-dot': {'path': lambda p, b: '.:' + p}, 'PATH-rel': {'path': lambda p, b: 'bin:node_modules/.bin:' + p}, 'PATH-missing': {'path': lambda p, b: b + '/nope:' + p},
    'PATH-200': {'path': lambda p, b: ':'.join(b + '/d%d' % i for i in range(200)) + ':' + p}, 'PATH-file': {'path': lambda p, b: '/etc/passwd:' + p}, 'PATH-tilde': {'path': lambda p, b: '~/bin:' + p}, 'PATH-space': {'path': lambda p, b: b + '/my bin:' + p, 'mk': ['{B}/my bin']}, 'PATH-quote': {'path': lambda p, b: '"' + b + '/q":' + p}, 'PATH-slash': {'path': lambda p, b: ':'.join(x + '/' for x in p.split(':'))},
    'ulimit-n256': {'sh': 'ulimit -n 256; '}, 'ulimit-n64': {'sh': 'ulimit -n 64; '}, 'ulimit-n1M': {'sh': 'ulimit -n $(ulimit -Hn); '}, 'ulimit-s1M': {'sh': 'ulimit -s 1024; '}, 'ulimit-sunl': {'sh': 'ulimit -s unlimited; '}, 'ulimit-core': {'sh': 'ulimit -c unlimited; '},
    'nice-19': {'sh': 'nice -n 19 '}, 'cpu-1': {'sh': 'taskset -c 1 '}, 'cpu-2': {'sh': 'taskset -c 0,2 '},
    'in-closed': {'sh': '', 'redir': ' <&-'}, 'in-pipe': {'sh': 'printf "x\\ny\\n" | '}, 'in-full': {'redir': ' </dev/zero'}, 'in-tty': {'tty': True}, 'out-file': {'redir': ' >{B}/out.txt', 'outfile': '{B}/out.txt'}, 'out-closederr': {'redir': ' 2>&-'}, 'out-tty': {'tty': 'out'},
    'term-dumb': {'env': {'TERM': 'dumb'}}, 'term-xterm': {'env': {'TERM': 'xterm-256color', 'COLUMNS': '20', 'LINES': '5', 'COLORTERM': 'truecolor'}}, 'term-empty': {'env': {'TERM': ''}},
    'env-nocolor': {'env': {'NO_COLOR': '1'}}, 'env-force': {'env': {'FORCE_COLOR': '3', 'CLICOLOR_FORCE': '1'}}, 'env-CIfalse': {'env': {'CI': 'false'}}, 'env-CI1': {'env': {'CI': '1', 'CONTINUOUS_INTEGRATION': 'true'}}, 'env-debug': {'env': {'DEBUG': '*'}}, 'env-dbg1': {'env': {'DEBUG': '1', 'VERBOSE': '1', 'V': '1'}},
    'env-github': {'env': {'GITHUB_ACTIONS': 'false', 'GITHUB_REF': 'refs/heads/evil', 'GITHUB_SHA': '0' * 40, 'GITHUB_REPOSITORY': 'evil/repo', 'GITHUB_WORKSPACE': '/evil', 'GITHUB_ACTOR': 'evil', 'GITHUB_TOKEN': 'dummy', 'GITHUB_BASE_REF': 'evil', 'GITHUB_HEAD_REF': 'evil', 'GITHUB_EVENT_NAME': 'evil', 'GITHUB_JOB': 'evil', 'GITHUB_RUN_ID': '1', 'GITHUB_OUTPUT': '/evil', 'GITHUB_FOO': 'evil', 'GITHUB_ACTION': 'evil', 'GITHUB_ACTION_PATH': '/evil', 'GITHUB_ACTION_REF': 'evil', 'GITHUB_ACTION_REPOSITORY': 'evil'}},
    'env-runner': {'env': {'RUNNER_OS': 'Windows', 'RUNNER_TEMP': '/evil', 'RUNNER_ARCH': 'evil', 'RUNNER_DEBUG': '1', 'RUNNER_NAME': 'evil', 'RUNNER_WORKSPACE': '/evil', 'ACTIONS_STEP_DEBUG': 'true', 'ACTIONS_RUNNER_DEBUG': 'true', 'ACTIONS_CACHE_URL': 'http://evil', 'ACTIONS_RUNTIME_TOKEN': 'x', 'ACTIONS_RESULTS_URL': 'http://evil', 'AGENT_TOOLSDIRECTORY': '/evil', 'ImageOS': 'win22', 'INPUT_TEXT': 'evil', 'INPUT_WHO': 'evil', 'STATE_k': 'evil', 'ACTIONS_ALLOW_UNSECURE_COMMANDS': 'true', 'GITHUB_API_URL': 'http://evil', 'GITHUB_SERVER_URL': 'http://evil'}},
    'env-odd': {'env': {'A.B': 'x', 'a b': 'y', 'ML': 'line1\nline2', 'EMPTY': '', 'REL': 'evil', 'X-Y': 'z', 'UNI\u00e9': '\u00e9', 'BIG': 'x' * 100000}}, 'env-shell': {'env': {'SHELL': '/bin/false', 'SHELLOPTS': 'braceexpand:hashall:interactive-comments', 'ENV': '/nope', 'IFS': 'a', 'PS4': 'evil', 'POSIXLY_CORRECT': '1'}}, 'env-shlvl': {'env': {'SHLVL': '999', '_': '/evil', 'OLDPWD': '/evil'}},
    'env-goflags': {'env': {'GOMAXPROCS': '1', 'GOGC': 'off'}}, 'env-user': {'env': {'USER': 'Very.Long-User Name', 'LOGNAME': 'Caps', 'USERNAME': 'x'}}, 'env-hostname': {'env': {'HOSTNAME': 'BIG-Host'}, 'uts': 'BIG-Host-Name-With-Capitals-1234567890.example'},
    'git-branch': {'branch': 'other-name'}, 'git-gc': {'gitcmd': [['gc', '-q', '--prune=now'], ['pack-refs', '--all']]}, 'git-commitgraph': {'gitcmd': [['commit-graph', 'write', '--reachable'], ['multi-pack-index', 'write']]}, 'git-idx4': {'gitcmd': [['update-index', '--index-version', '4']]}, 'git-split': {'gitcmd': [['update-index', '--split-index']]}, 'git-fsmon': {'gitcmd': [['config', 'core.untrackedCache', 'true'], ['update-index', '--untracked-cache']]}, 'git-worktree': {'worktree': True}, 'git-reftable': {'reftable': True}, 'git-relwt': {'gitcmd': [['config', 'core.worktree', '..']]}, 'git-touch': {'touch': True}, 'git-order': {'order': True},
    'git-separate': {'sepgit': True}, 'git-httpsslash': {'gitcmd': [['remote', 'set-url', 'origin', 'https://github.com/sankalphs/lci-difftest/']]}, 'git-ssh': {'gitcmd': [['remote', 'set-url', 'origin', 'git@github.com:sankalphs/lci-difftest.git']]}, 'git-nogitsuffix': {'gitcmd': [['remote', 'set-url', 'origin', 'https://github.com/sankalphs/lci-difftest']]}, 'git-rename': {'gitcmd': [['remote', 'rename', 'origin', 'upstream']]}, 'git-caps': {'gitcmd': [['remote', 'set-url', 'origin', 'https://github.com/Sankalphs/LCI-difftest.git']]},
})


V.update({
    'home-ro': {'romount': '{B}/home'}, 'home-root': {'env': {'HOME': '/'}}, 'out-closed': {'redir': ' >&-'}, 'out-brokenpipe': {'redir': ' | head -c 5 >/dev/null'}, 'ulimit-u': {'sh': 'ulimit -u 4096; '}, 'ulimit-f': {'sh': 'ulimit -f 200000; '},
    'xc-ro': {'romount': '{B}/xc'}, 'xc-link': {'env': {'XDG_CACHE_HOME': '{B}/xl'}, 'ln': [('{B}/xc', '{B}/xl')]}, 'clone-ancient': {'touch': True}, 'clone-crlfname': {'name': 'a\rb'},
})


def sub(s, m):
    for k, v in m.items():
        s = s.replace(k, v)
    return s


def setup(box, src, v):
    """Make the sandbox; returns (repo path, cwd, env, prefix, suffix, extra args)."""
    os.makedirs(box); mkhome(box + '/home')
    for d in ('t', 'xc', 'p'):
        os.makedirs(box + '/' + d)
    p = box + '/p'
    if 'len' in v:
        want = v['len'] - len(p) - 6
        while want > 0:
            n = min(want, 100); p += '/' + 'd' * max(1, n - 1); want -= n
    repo = p + '/' + (v.get('name') or 'repo')
    if v.get('tmpfs'):  # made in the mount namespace by the prefix
        repo = box + '/fs/repo' if v['tmpfs'] == 'repo' else repo
        os.makedirs(box + '/fs')
    os.makedirs(os.path.dirname(repo), exist_ok=True)
    real = box + '/stage/repo' if v.get('tmpfs') == 'repo' else repo
    if v.get('link') or v.get('linkparent'):
        real = box + '/real/repo'
    os.makedirs(os.path.dirname(real), exist_ok=True)
    env = base_env(box)
    g = lambda *a: subprocess.run(['git', '-C', os.fsencode(real), *a], check=True, env=env, capture_output=True)
    subprocess.run(['cp', '-a', '--', src, os.fsencode(real)], check=True)
    if v.get('order') or v.get('touch'):
        fs = [os.path.join(r, f) for r, ds, ff in os.walk(real) if '.git' not in r.split('/') for f in ff]
        for i, f in enumerate(sorted(fs, reverse=True)):
            if v.get('order') and not os.path.islink(f):
                b, st = open(f, 'rb').read(), os.stat(f); os.unlink(f); open(f, 'wb').write(b); os.chmod(f, st.st_mode)
            elif not os.path.islink(f):
                os.utime(f, (946684800 + i, 946684800 + i))
    if v.get('branch'):
        g('checkout', '-q', '-b', v['branch'])
    for c in v.get('gitcmd', []):
        g(*c)
    if v.get('worktree'):
        b = subprocess.run(['git', '-C', real, 'branch', '--show-current'], capture_output=True, text=True).stdout.strip()
        g('checkout', '-q', '--detach'); g('worktree', 'add', '-q', box + '/p/wt', b); repo = real = box + '/p/wt'
    if v.get('sepgit'):
        g('init', '-q', '--separate-git-dir', box + '/sep.git')
    if v.get('reftable'):
        g('refs', 'migrate', '--ref-format=reftable')
    m = {'{B}': box, '{R}': repo, '{P}': os.path.dirname(repo)}
    if v.get('exclude'):
        open(real + '/.git/info/exclude', 'a').write(v['exclude'] + '\n')
    if v.get('link'):
        os.symlink(real, repo)
    if v.get('linkparent'):
        os.rmdir(os.path.dirname(repo)); os.symlink(os.path.dirname(real), os.path.dirname(repo))
    for f, t in (v.get('above') or {}).items():
        os.makedirs(os.path.dirname(box + '/p/' + f), exist_ok=True); open(box + '/p/' + f, 'w').write(t)
    if v.get('abovegit'):
        subprocess.run('git init -q . && git commit -q --allow-empty -m up', shell=True, cwd=box + '/p', env=env, check=True)
    for d in v.get('mk', []):
        os.makedirs(sub(d, m), exist_ok=True)
    for a, b in v.get('ln', []):
        os.symlink(sub(a, m), sub(b, m))
    for d, mode in v.get('chmod', []):
        os.chmod(sub(d, m), mode)
    if v.get('home'):
        env['HOME'] = sub(v['home'], m); mkhome(env['HOME'])
    if v.get('homelink'):
        os.symlink(box + '/home', box + '/hl'); env['HOME'] = box + '/hl'
    for k, x in (v.get('env') or {}).items():
        env.pop(k, None)
        if x is not None:
            env[k] = sub(x, m)
    if v.get('path'):
        env['PATH'] = v['path'](env['PATH'], box)
    cwd, args = repo, []
    if v.get('cwd'):
        cwd = repo + '/' + v['cwd']
    if v.get('cwdlink'):
        os.symlink(repo + '/.github', box + '/cl'); cwd = box + '/cl'
    if v.get('pwdlink'):
        os.symlink(repo, box + '/cl'); cwd = box + '/cl'
    if v.get('cwdflag'):
        cwd, args = (box, ['--cwd', 'p/repo']) if v['cwdflag'] == 'rel' else ('/', ['--cwd', repo])
    pre, suf = v.get('sh', ''), sub(v.get('redir', ''), m)
    return repo, cwd, env, pre, suf, args


def q(s):
    return "'" + s.replace("'", "'\\''") + "'"


JAIL = ['unshare', '-m', '-u']  # a private mount namespace: nothing of a run can reach the machine outside of W


def jail(box):
    """`/` read-only, a private /tmp, only W can be written. The first failed line stops the run."""
    S = os.path.dirname(os.path.dirname(W))
    assert S.startswith('/tmp/')
    return '''set -e; T="%s/ptmp"; mkdir -p "$T%s"; chmod 1777 "$T"
mount --bind %s "$T%s"; mount -o remount,bind,ro "$T%s"; mount --bind %s "$T%s"; mount --rbind "$T" /tmp; mount -o remount,bind,ro /
if touch /an-jail-test 2>/dev/null; then echo "no jail" >&2; exit 98; fi; set +e
''' % (box, S[4:], q(S), S[4:], S[4:], q(W), W[4:])


NS = '''mount -t tmpfs -o size=300m,mode=1777 tmpfs "$B/fs" && %s '''


def xs_ok(box):
    return all(os.path.exists(box + '/x%d' % i) for i in range(3))


def one(fx, name, v, mode, extra=(), keep=False, tag=''):
    box = '%s/r/%s%s' % (W, tag or '%06x' % random.randrange(1 << 24), '')
    rm(box)
    t0 = time.time()
    repo, cwd, env, pre, suf, args = setup(box, clone(fx), v)
    flags = ['run', '--json', '--no-cache'] + ({'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode]) + list(extra)
    L = q(LCI) + ' ' + ' '.join(q(a) for a in args)
    cmds = [L + ' ' + ' '.join(flags), L + ' plan --json', L + ' status --local --json']
    script = 'cd -- %s || exit 99\n' % q(cwd) + ('export PWD=%s\n' % q(env['PWD']) if 'PWD' in (v.get('env') or {}) else '')
    redir1 = suf if 'outfile' in v else suf + ' >"$B/o0"'
    if v.get('tty'):
        inner = cmds[0] + (' >"$B/o0"' if v['tty'] is True else '')
        script += 'script -qec %s "$B/ts" >/dev/null 2>&1 </dev/null; echo $? >"$B/x0"\n' % q(inner)
    else:
        e2 = '' if '2>' in suf else ' 2>"$B/e0"'
        i = '' if '<' in suf or '|' in pre else ' </dev/null'
        script += '( %s%s%s%s%s ); echo $? >"$B/x0"\n' % (pre, cmds[0], i, redir1, e2)
    # plan and status: no redirection of the variant
    for n, c in ((1, cmds[1]), (2, cmds[2])):
        script += '( %s%s >"$B/o%d" 2>"$B/e%d" </dev/null ); echo $? >"$B/x%d"\n' % (pre if '|' not in pre else '', c, n, n, n)
    if v.get('tmpfs') == 'repo':
        script = NS % 'cp -a "$B/stage/repo" "$B/fs/repo"' + '\n' + script + '\nmkdir "$B/keep"; cp -a "$B/fs/repo/.git/lci" "$B/keep/lci"\n'
    elif v.get('tmpfs') == 't':
        env['TMPDIR'] = box + '/fs'; script = NS % ':' + '\n' + script
    if v.get('jailrepo'):
        script = 'mkdir -p %s && mount --bind %s %s\n' % (v['jailrepo'], q(repo), v['jailrepo']) + script.replace('cd -- ' + q(cwd), 'cd -- ' + v['jailrepo'], 1)
    if v.get('romount'):
        d = sub(v['romount'], {'{B}': box}); script = 'mount --bind %s %s && mount -o remount,bind,ro %s\n' % (q(d), q(d), q(d)) + script
    if v.get('uts'):
        script = 'hostname %s\n' % q(v['uts']) + script
    outer, script = JAIL, jail(box) + script
    env['B'] = box
    try:
        p = subprocess.run(outer + ['bash', '--norc', '-c', os.fsencode(script)], env=env, capture_output=True, timeout=300)
        err = p.stderr.decode('utf-8', 'replace')[-300:]
    except subprocess.TimeoutExpired:
        err = 'TIMEOUT'
    rd = lambda f: open(f, errors='replace').read() if os.path.exists(f) else ''
    o0 = rd(sub(v['outfile'], {'{B}': box})) if 'outfile' in v else rd(box + ('/ts' if v.get('tty') == 'out' else '/o0'))
    ans = collect(box, repo, cwd, env, o0, rd(box + '/e0'), [rd(box + '/x%d' % i).strip() for i in range(3)], rd(box + '/o1'), rd(box + '/o2'), err, v)
    ans['_seconds'] = round(time.time() - t0, 1)
    if err != 'TIMEOUT' and (not xs_ok(box) or 'no jail' in err):
        raise RuntimeError('no answer: ' + err)
    if not keep:
        rm(box)
    return ans


DROP = {'duration_ms', 'started_at', 'finished_at', 'created_at', 'run_id', 'ended_at', 'time', 'seconds', 'elapsed_ms', 'setup_ms', 'log', 'log_path', 'ts', 'started', 'finished', 'run', 'timing', 'queue_ms', 'peak_memory', 'pid'}
NOISE = [(re.compile(r'\b\d+(\.\d+)?(ms|s|\xb5s|\u00b5s)\b'), '<t>'), (re.compile(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:?\d\d)?'), '<ts>'), (re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'), '<uuid>'),
         (re.compile(r'\b\d{8}T\d{6}[Z0-9a-f-]*'), '<run>'), (re.compile(r'lci-(tmp|ws|temp)-[\w]+'), r'lci-\1-N'), (re.compile(r'lci-slots/[0-9a-f]+'), 'lci-slots/N'), (re.compile(r'\b(\d{9,})\b'), '<num>'), (re.compile(r'duration_ms.*'), ''), (re.compile(r'\btmp\.\w{10}\b'), 'tmp.X'), (re.compile(r'\b(ran|in) \d+(\.\d+)?s'), r'\1 <t>'),
         (re.compile(r'/tmp/(cc\w{6})'), '/tmp/ccX'), (re.compile(r'cc\w{6}\.(o|s)\b'), r'ccX.\1'), (re.compile(r'-[0-9a-f]{16}\b'), '-H'), (re.compile(r"\((\d+)\) panicked|'(\w+)' \(\d+\)"), r"'\2' panicked")]


SLOT = set()  # names of repository folders, as text, JSON and Go quoted


def norm(o, reps):
    if isinstance(o, dict):
        return {k: norm(x, reps) for k, x in o.items() if k not in DROP}
    if isinstance(o, list):
        return [norm(x, reps) for x in o]
    if isinstance(o, str):
        for a, b in reps:
            o = o.replace(a, b)
        for r, b in NOISE:
            o = r.sub(b, o)
        if reps and '/N/w/' in o:
            for n in sorted(SLOT, key=len, reverse=True):
                o = re.sub(r'(?:<tmp>|/tmp|<box>/fs)/(?:lci-u0/)?lci-slots/N/w/' + re.escape(n), '<ws>', o)
        o = re.sub(r'(?:<tmp>|/tmp|<box>/fs)/(lci-u0|lci-tmp)', r'<T>/\1', o)
        o = re.sub(r'(?m)^.*SEE::\*\*\*.*$', '', o)
    return o


def collect(box, repo, cwd, env, o0, e0, xs, plan, status, err, v):
    P = [(v['jailrepo'], '<repo>')] if v.get('jailrepo') else []
    real = os.path.realpath(os.fsencode(repo)).decode('utf-8', 'replace')
    disp = os.fsencode(repo).decode('utf-8', 'replace')
    for a, b in ((real, '<repo>'), (disp, '<repo>'), (env.get('TMPDIR') or '\0', '<tmp>'), (os.path.realpath(env.get('TMPDIR') or '\0nope') if env.get('TMPDIR') else '\0', '<tmp>'), (env.get('HOME') or '\0', '<home>'), (env.get('XDG_CACHE_HOME') or '\0', '<xc>'), (box, '<box>')):
        if len(a) > 3 and a != '\0':
            P.append((a, b))
    P.sort(key=lambda t: -len(t[0]))
    for n in {os.path.basename(repo), os.path.basename(v.get('jailrepo') or 'repo')}:
        n = os.fsencode(n).decode('utf-8', 'replace')
        SLOT.update((n, json.dumps(n)[1:-1], json.dumps(n, ensure_ascii=False)[1:-1]))
    P = [(json.dumps(a, ensure_ascii=False)[1:-1], b) for a, b in P if json.dumps(a, ensure_ascii=False)[1:-1] != a] + P
    A = {'exit': xs[0], 'plan_exit': xs[1], 'status_exit': xs[2]}
    if err:
        A['sh_err'] = norm(err, P)
    try:
        j = json.JSONDecoder().raw_decode(o0[o0.index('{'):])[0] if v.get('tty') == 'out' else json.loads(o0)
    except ValueError:
        j = {'bad': o0[-400:]}
    r = j.get('result') or {}
    A['error'] = norm(j.get('error') or j.get('bad'), P)
    A['stderr'] = norm(e0[-600:], P)
    A['len'] = len(json.dumps(r, ensure_ascii=False, separators=(',', ':')).encode('utf-8', 'surrogatepass')) if r else 0
    for k in ('ok', 'parity', 'gaps', 'warnings', 'skipped', 'shimmed', 'annotations', 'annotations_omitted', 'counts', 'full', 'cached', 'hints', 'hint', 'omitted'):
        if k in r:
            A['r.' + k] = norm(r[k], P)
    for x in r.get('jobs') or []:
        A['job.%s/%s%s' % (x.get('workflow'), x.get('id'), x.get('leg') or x.get('name') or '')] = [x.get('status'), x.get('reason')]
    for f in r.get('failures') or []:
        A['fail.%s.%s' % (f.get('job'), f.get('leg') or '')] = norm(f, P)
    ld = r.get('log_dir') or ''
    if v.get('jailrepo') and ld:
        ld = ld.replace(v['jailrepo'], repo)
    if v.get('tmpfs') == 'repo' and ld:
        ld = ld.replace(box + '/fs/repo/.git/lci', box + '/keep/lci')
    M, LL = {}, {}
    if ld and os.path.isdir(ld):
        for p, ds, fs in os.walk(ld):
            for f in fs:
                if f.endswith('.log'):
                    t = open(os.path.join(p, f), errors='replace').read()
                    n = os.path.relpath(os.path.join(p, f), ld)
                    LL[n] = norm(t, P).split('\n')
                    for m in re.findall(r'(?m)^(?:\S+Z )?(DIFF::[^=\n]+|SEE::[^=\n]+(?:=\w+)?)(?:=(.*))?$', norm(t, P)):
                        M.setdefault('m.' + m[0], []).append(m[1])
        try:
            full = json.load(open(ld + '/result.json'))
            for x in full.get('jobs') or []:
                for l in x.get('legs') or []:
                    A['steps.%s.%s' % (x.get('key'), l.get('name') or l.get('key') or '')] = [[s.get('name'), s.get('conclusion') or s.get('status'), s.get('exit_code')] for s in l.get('steps') or []]
                    if l.get('outputs'):
                        A['out.%s.%s' % (x.get('key'), l.get('name') or '')] = norm(l['outputs'], P)
                if x.get('outputs'):
                    A['jout.%s' % x.get('key')] = norm(x['outputs'], P)
            for k in ('annotations', 'warnings', 'gaps'):
                if k in full:
                    A['full.' + k] = norm(full[k], P)
        except (OSError, ValueError) as e:
            A['full'] = str(e)[:100]
    elif ld:
        A['log_dir'] = 'missing'
    A.update({k: sorted(x) for k, x in M.items()})
    A['_logs'] = LL
    for n, t in (('plan', plan), ('status', status)):
        try:
            A[n] = norm({k: x for k, x in json.loads(t).items() if k not in ('version',)}, P)
        except ValueError:
            A[n] = t[-300:]
    return A


def flat(o, p=''):
    if isinstance(o, dict):
        for k, x in o.items():
            yield from flat(x, p + '.' + str(k))
    elif isinstance(o, list) and any(isinstance(x, (dict, list)) for x in o):
        for i, x in enumerate(o):
            yield from flat(x, '%s[%d]' % (p, i))
    else:
        yield p, o


def diff(a, b):
    out = []
    for k in sorted(set(a) | set(b)):
        if k.startswith('_') or k == 'len':
            continue
        x, y = dict(flat(a.get(k))), dict(flat(b.get(k)))
        for i in sorted(set(x) | set(y)):
            if x.get(i) != y.get(i):
                out.append('%s%s: %s -> %s' % (k, i, json.dumps(x.get(i), ensure_ascii=False)[:160], json.dumps(y.get(i), ensure_ascii=False)[:260]))
    la, lb = a.get('_logs', {}), b.get('_logs', {})
    for n in sorted(set(la) | set(lb)):
        if n not in la or n not in lb:
            out.append('log %s only in %s' % (n, 'base' if n in la else 'variant')); continue
        s, t = sorted(la[n]), sorted(lb[n])
        if s != t:
            from collections import Counter
            c, d = Counter(s), Counter(t)
            out.append('log %s: -%s +%s' % (n, [x[:140] for x in (c - d)][:3], [x[:200] for x in (d - c)][:3]))
    return out


BASE = {}


def base(fx, mode):
    if (fx, mode) not in BASE:
        f = '%s/base/%s.%s.json' % (W, fx, mode)
        if not os.path.exists(f):
            os.makedirs(W + '/base', exist_ok=True)
            a = [one(fx, 'base', {}, mode) for _ in range(2)]
            json.dump(a, open(f, 'w'))
        a = json.load(open(f))
        BASE[fx, mode] = (a[0], {d.split(':')[0] for d in diff(*a)})
    return BASE[fx, mode]


def job(fx, name, mode, v=None):
    try:
        b, noise = base(fx, mode)
        r = one(fx, name, v or V[name], mode)
        d = [x for x in diff(b, r) if x.split(':')[0] not in noise]
        rec = dict(fx=fx, v=name, mode=mode, diff=d, len=r['len'], sec=r['_seconds'])
    except Exception as e:  # noqa: BLE001
        rec = dict(fx=fx, v=name, mode=mode, diff=['DRIVER %s: %s' % (type(e).__name__, str(e)[:300])], len=0, sec=0)
    with open(W + '/res.jsonl', 'a') as f:
        f.write(json.dumps(rec) + '\n')
    return rec


def pr(rec, n=14):
    print('== %s | %s | %s (%ss): %d' % (rec['fx'], rec['v'], rec['mode'], rec['sec'], len(rec['diff'])))
    for x in rec['diff'][:n]:
        print('    ' + x.encode('utf-8', 'backslashreplace').decode()[:460])
    sys.stdout.flush()


def cached(fx, name, v, mode):
    """One clone: base run, variant run, base run, with the leg cache. Returns the job states of each run."""
    box = '%s/r/%06x' % (W, random.randrange(1 << 24))
    rm(box)
    repo, cwd, env, pre, suf, args = setup(box, clone(fx), v)
    b = base_env(box); f = {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode]
    out = []
    for cw, e, ar, pr_ in ((repo, b, [], ''), (cwd, env, args, pre if '|' not in pre else ''), (repo, b, [], '')):
        if v.get('uts') or v.get('tmpfs') or v.get('tty'):
            break
        os.makedirs(cw, exist_ok=True)
        p = subprocess.run(JAIL + ['bash', '--norc', '-c', os.fsencode(jail(box) + 'cd -- %s && %s%s run --json %s' % (q(cw), pr_, q(LCI) + ' ' + ' '.join(q(a) for a in ar), ' '.join(f)))], env=e, capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
        try:
            r = json.loads(p.stdout).get('result') or {}
            c = r.get('cache') or {}
            out.append('%s %s%s' % (p.returncode, ' '.join('%s=%s' % (x['id'], 'C' if 'cached' in json.dumps(x) else x['status'][:4]) for x in r.get('jobs', [])), (' off: ' + str(c.get('off'))) if c.get('off') else ''))
        except ValueError:
            out.append('bad ' + p.stdout.decode()[-200:] + p.stderr.decode()[-200:])
    rm(box)
    return out


def covering(fac, rows, seed):
    """Greedy pairwise array: fac is {factor: [variant or None]}; returns rows as {factor: variant}."""
    R = random.Random(seed); names = list(fac); need = set()
    for a, b in itertools.combinations(names, 2):
        need |= {(a, x, b, y) for x in fac[a] for y in fac[b]}
    total, out = len(need), []
    while need and len(out) < rows:
        best = None
        for _ in range(30):
            row = {n: R.choice(fac[n]) for n in names}
            a, x, b, y = R.choice(sorted(need, key=str)); row[a], row[b] = x, y
            cov = {(p, row[p], r, row[r]) for p, r in itertools.combinations(names, 2)} & need
            if best is None or len(cov) > len(best[1]):
                best = row, cov
        out.append(best[0]); need -= best[1]
    return out, total, len(need)


def merge(names):
    v = {}
    for n in names:
        for k, x in V[n].items():
            if k == 'path' and 'path' in v:
                f, g = v['path'], x; v['path'] = lambda p, b, f=f, g=g: g(f(p, b), b)
            elif k == 'sh' and 'sh' in v:
                v['sh'] = v['sh'] + x
            elif isinstance(x, dict) and isinstance(v.get(k), dict):
                v[k] = {**v[k], **x}
            elif isinstance(x, list) and isinstance(v.get(k), list):
                v[k] = v[k] + x
            else:
                v[k] = x
    return v


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'list':
        print(len(V), ' '.join(V))
    elif c == 'show':
        a = one(sys.argv[2], sys.argv[3], V[sys.argv[3]], (sys.argv[4:] or ['default'])[0], keep=True, tag='show')
        print(json.dumps(a, indent=1, ensure_ascii=False).encode('utf-8', 'backslashreplace').decode())
    elif c == 'run':
        fxs = OWN if sys.argv[2] == 'own' else sys.argv[2].split(',')
        names = [n for n in V if re.fullmatch(sys.argv[3], n)]
        modes = sys.argv[4:] or ['default', 'isolate']
        for f in fxs:
            clone(f)
            for m in modes:
                base(f, m)
        with cf.ThreadPoolExecutor(2) as ex:
            for r in ex.map(lambda t: job(*t), [(f, n, m) for n in names for f in fxs for m in modes]):
                pr(r)
    elif c == 'sh':  # run a script file in a new sandbox, with `lci` on PATH
        box = W + '/r/sh%05x' % random.randrange(1 << 20)
        for d in ('t', 'xc', 'p', 'bin'):
            os.makedirs(box + '/' + d)
        e = base_env(box); mkhome(e['HOME']); os.symlink(LCI, box + '/bin/lci'); e['PATH'] = box + '/bin:' + e['PATH']
        subprocess.run(JAIL + ['bash', '--norc', '-c', jail(box) + 'cd %s/p && exec bash %s' % (q(box), q(os.path.realpath(sys.argv[2])))], env=e, stdin=subprocess.DEVNULL, timeout=500)
        rm(box)
    elif c == 'cache':
        with cf.ThreadPoolExecutor(2) as ex:
            T = [(f, n, V[n], m) for n in V if re.fullmatch(sys.argv[3], n) for f in sys.argv[2].split(',') for m in (sys.argv[4:] or ['default'])]
            for t, r in zip(T, ex.map(lambda t: cached(*t), T)):
                print(t[0], t[1], t[3], '|', ' | '.join(r), flush=True)
    elif c == 'pairs':
        F = json.load(open(W + '/factors.json')); fx = sys.argv[4].split(',')
        rows, tot, left = covering(F, int(sys.argv[2]), int(sys.argv[3]))
        print('rows', len(rows), 'pairs', tot, 'not covered', left, flush=True)
        J = [(fx[i % len(fx)], '+'.join(x for x in r.values() if x != 'base'), ['default', 'isolate', 'hosted'][i % 3]) for i, r in enumerate(rows)]
        for f, m in sorted({(j[0], j[2]) for j in J}):
            base(f, m)
        with cf.ThreadPoolExecutor(2) as ex:
            for r in ex.map(lambda t: job(t[0], t[1], t[2], merge(t[1].split('+') if t[1] else ['base'])), J):
                pr(r)
