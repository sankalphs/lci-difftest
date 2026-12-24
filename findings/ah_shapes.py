#!/usr/bin/env python3
"""AH: one repository, many shapes of the local clone, the same checkouts (Linux).

AH_ROOT=<own empty folder> ah_shapes.py hub                                 # the "GitHub" side: bare repositories, no network
AH_ROOT=... ah_shapes.py sim                                                # what actions/checkout does, with plain git
AH_ROOT=... ah_shapes.py run <label> <lci> <modes> <shape>...               # shape: key=value,key=value (missing key: default)
AH_ROOT=... ah_shapes.py make <folder> <shape>                              # only the clone
modes: iso (two runs, the second in the used slot), iso0 (LCI_SLOTS=0), hosted, def. Results: $AH_ROOT/res/<label>/<shape>.json

The origin of a clone is git@github.com:ah-org/ah-shapes: core.sshCommand of a private HOME starts git-upload-pack on the bare
repository. https://github.com/ah-org/ (the origin that lci writes, and the submodule) is mapped by url.*.insteadOf. No network.
"""
import json, os, re, shlex, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_gen as G  # noqa: E402

R = os.path.realpath(os.environ.get('AH_ROOT') or sys.exit('AH_ROOT is not set'))
T, B = 'fx/ah-shapes', G.BASE
URL, SSH = 'https://github.com/ah-org/ah-shapes', 'git@github.com:ah-org/ah-shapes'
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_|^AWS_|^LCI_|^RUNNER_', re.I)
DEF = dict(hist='full', refs='all', remote='origin', layout='plain', state='clean', cfg='none', pushed='yes', sub='no', event='push', via='shell')


TMP = 'tmp'   # per label: two processes can work at once


def env(home='home', tag=0, **kw):
    e = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
    e.update(HOME=f'{R}/{home}', LANG='C.UTF-8', GIT_CONFIG_NOSYSTEM='1', XDG_CACHE_HOME=f'{R}/{home}/.cache', TMPDIR=f'{R}/{TMP}',
             LCI_TOOL_CACHE=f'{R}/tc', RUSTUP_HOME=f'{R}/rust/rustup', CARGO_HOME=f'{R}/rust/cargo', LCI_DOCKER='0', GIT_TERMINAL_PROMPT='0')
    d = '2026-01-02T03:04:%02dZ' % tag
    e.update(GIT_AUTHOR_DATE=d, GIT_COMMITTER_DATE=d, **kw)
    return e


def g(d, *a, tag=0, home='home', check=True, **kw):
    p = subprocess.run(['git', '-C', d, *a], env=env(home, tag, **kw), capture_output=True, text=True, errors='replace')
    if check and p.returncode:
        raise RuntimeError(f'git {a}: {p.stdout}{p.stderr}')
    return p.stdout.strip()


def rm(p):
    p2 = os.path.realpath(p)
    if not p2.startswith(R + '/') or p2.count('/') < R.count('/') + 2:
        raise RuntimeError('refused: ' + p2)
    if os.path.lexists(p):
        shutil.rmtree(p)


def wr(d, f, s, mode='w'):
    os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
    open(os.path.join(d, f), mode).write(s)


MESSWF = '''name: mess
on: push
jobs:
  m:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: bash "$AH_MESS"     # a file outside of the repository (ah_undo.py)
'''


def hub():
    for h, base in (('home', f'{R}/hub'), ('off', f'{R}/nohub')):
        os.makedirs(f'{R}/{h}', exist_ok=True)
        wr(f'{R}/{h}', 'ssh', '#!/bin/sh\nfor a; do :; done\ncd "%s" || exit 1\na=${a#*/}; exec git-upload-pack "${a%%\\\'}.git"\n' % base); os.chmod(f'{R}/{h}/ssh', 0o755)
        wr(f'{R}/{h}', '.gitconfig', f'[core]\n\tsshCommand = {R}/{h}/ssh\n'
           '[user]\n\tname = t\n\temail = t@example.invalid\n[protocol "file"]\n\tallow = always\n[init]\n\tdefaultBranch = main\n'
           f'[url "file://{base}/"]\n\tinsteadOf = https://github.com/ah-org/\n[advice]\n\tdetachedHead = false\n[uploadpack]\n\tallowFilter = true\n\tallowAnySHA1InWant = true\n')
    for d in ('hub', 'w', 'tmp', 'tc', 'rust', 'res', 'sim'):
        os.makedirs(f'{R}/{d}', exist_ok=True)
    for d in ('hub/ah-shapes.git', 'hub/ah-shapes-lib.git', 'hub/ah-fork.git', 'w/truth', 'w/lib'):
        rm(f'{R}/{d}')
    lib, w = f'{R}/w/lib', f'{R}/w/truth'
    subprocess.run(['git', 'init', '-q', lib], env=env(), check=True)
    for i in range(3):
        wr(lib, 'l.txt', f'{i}\n'); g(lib, 'add', '-A'); g(lib, 'commit', '-qm', f'lib {i}', tag=i)
    g(lib, 'clone', '-q', '--bare', lib, f'{R}/hub/ah-shapes-lib.git')
    subprocess.run(['git', 'init', '-q', '-b', B, w], env=env(), check=True)
    n = [0]

    def c(msg, f, s):
        n[0] += 1
        wr(w, f, s, 'a'); g(w, 'add', '-A'); g(w, 'commit', '-qm', msg, tag=n[0])
    wr(w, 'src/m.txt', 'm\n'); wr(w, 'docs/d.txt', 'd\n'); wr(w, '.gitignore', '*.log\nbuild/\n'); wr(w, 'Ünï code.txt', 'u\n')
    G_args = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ah_gen.py'), w]
    subprocess.run(G_args, check=True)
    wr(w, '.github/workflows/mess.yml', MESSWF)
    c('chore: base', 'a.txt', 'a\n')
    g(w, 'submodule', 'add', '-q', URL + '-lib', 'lib'); g(w, 'config', '-f', '.gitmodules', 'submodule.lib.url', '../ah-shapes-lib')
    g(os.path.join(w, 'lib'), 'checkout', '-q', 'HEAD~1')
    c('feat: lib', 'a.txt', 'lib\n'); g(w, 'tag', 'ah-v1')
    c('feat: base 2', 'src/m.txt', 'b2\n')
    g(w, 'checkout', '-qb', T)
    c('feat: one', 'src/m.txt', 'one\n'); g(w, 'tag', '-am', 'v2', 'ah-v2', tag=50)
    g(w, 'checkout', '-qb', 'side', 'HEAD~1'); c('feat: side', 'docs/d.txt', 'side\n')
    g(w, 'checkout', '-q', T); g(w, 'merge', '-q', '--no-ff', '-m', 'merge side', 'side', tag=51); g(w, 'branch', '-D', 'side')
    c('feat: two', 'a.txt', 'two\n')
    g(w, 'checkout', '-q', B); c('fix: only on base', 'base.txt', 'x\n')
    for b in ('fx/ah-shapes-more', 'fx/Ah-shapes', 'fx/ah-other/x'):
        g(w, 'branch', b, B + '~1')
    g(w, 'branch', 'main', B)
    g(w, 'checkout', '-q', T)
    g(w, 'clone', '-q', '--bare', w, f'{R}/hub/ah-shapes.git'); g(f'{R}/hub/ah-shapes.git', 'symbolic-ref', 'HEAD', 'refs/heads/main')
    g(f'{R}/hub/ah-shapes.git', 'remote', 'remove', 'origin')
    g(w, 'clone', '-q', '--bare', '--single-branch', '-b', T, 'file://' + w, f'{R}/hub/ah-fork.git')
    last(w)   # the commit that is not pushed
    print(g(w, 'log', '--oneline', '--graph', '--all'))


def last(d):  # the same commit id in every shape
    wr(d, 'a.txt', 'three\n', 'a'); g(d, 'commit', '-qam', 'feat: three', tag=40)


def shape(s):
    d = dict(DEF)
    for kv in filter(None, s.split(',')):
        k, v = kv.split('=')
        if k not in d:
            sys.exit('unknown key ' + k)
        d[k] = v
    return d


def key(d):
    return ','.join(f'{k}={v}' for k, v in d.items() if DEF[k] != v) or 'base'


def make(p, d):
    """The clone of the user at p (its parent is an own folder). Returns the folder where lci runs and the HOME."""
    top = os.path.dirname(p)
    a = ['clone', '-q', '-b', T]
    a += {'full': [], 'depth1': ['--depth=1'], 'depth2': ['--depth=2'], 'since': ['--shallow-since=2026-01-02T03:04:04Z'], 'depth1all': ['--depth=1', '--no-single-branch'],
          'blob0': ['--filter=blob:none'], 'tree0': ['--filter=tree:0'], 'blob0off': ['--filter=blob:none'], 'unshallowed': ['--depth=1'], 'deepened': ['--depth=1'],
          'blob0d1': ['--filter=blob:none', '--depth=1']}[d['hist']]
    a += {'single': ['--single-branch'], 'notags': ['--no-tags'], 'singlenotags': ['--single-branch', '--no-tags']}.get(d['refs'], [])
    lay, url, main = d['layout'], SSH, p
    if d['remote'] == 'fork':
        url = 'git@github.com:ah-org/ah-fork'
    if d['remote'] == 'upstream':
        a += ['-o', 'upstream']
    if lay == 'space':
        p = main = os.path.join(top, 'ä b', "ü 'c' (1)"); os.makedirs(os.path.dirname(p))
    if lay == 'nested':
        subprocess.run(['git', 'init', '-q', top], env=env(), check=True); wr(top, 'outer.txt', 'x'); g(top, 'add', 'outer.txt'); g(top, 'commit', '-qm', 'outer')
    if lay == 'worktree':
        main = p + '-main'
    if lay == 'reference':
        g(top, 'clone', '-q', '--bare', SSH, p + '-ref'); a += ['--reference', p + '-ref']
    if lay == 'shared':
        g(top, 'clone', '-q', '--bare', SSH, p + '-ref'); a += ['--shared']; url = p + '-ref'
    if lay == 'sepdir':
        a += ['--separate-git-dir', p + '-gd']
    if lay == 'bareworktree':
        g(top, 'clone', '-q', '--bare', SSH, p + '-bare'); g(p + '-bare', 'config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*')
        g(p + '-bare', 'fetch', '-q', 'origin'); g(p + '-bare', 'worktree', 'add', '-q', p, T)
    else:
        g(top, *a, url, main)
    if lay == 'shared':
        g(main, 'remote', 'set-url', 'origin', SSH)
    if lay == 'worktree':
        g(main, 'checkout', '-q', '--detach'); g(main, 'worktree', 'add', '-q', p, T)
    if lay == 'worktreedet':
        g(main, 'worktree', 'add', '-q', '--detach', p + '-wt', 'HEAD'); p = p + '-wt'
    if lay == 'detached':
        g(p, 'checkout', '-q', '--detach')
    if lay == 'symlink':
        os.rename(p, p + '-real'); os.symlink(p + '-real', p)
    if d['hist'] == 'unshallowed':
        g(p, 'fetch', '-q', '--unshallow')
    if d['hist'] == 'deepened':
        g(p, 'fetch', '-q', '--deepen=2')
    r = d['refs']
    if r == 'nobase':
        g(p, 'update-ref', '-d', 'refs/remotes/origin/' + B, check=False)
    if r == 'localbase':      # a local base branch that is ahead, and local branches that were never pushed
        g(p, 'branch', B, 'HEAD~1', check=False); g(p, 'branch', 'fx/ah-local-only'); g(p, 'tag', 'ah-local')
    if r == 'stale':
        for n in ('fx/ah-gone', 'fx/ah-shapes-more/deep', 'fx/ah-gone2/x'):
            g(p, 'update-ref', 'refs/remotes/origin/' + n, 'HEAD~1', check=False)
    if r == 'onlylocal':      # origin is there, but no origin/* ref
        for n in g(p, 'for-each-ref', '--format=%(refname)', 'refs/remotes').split('\n'):
            g(p, 'update-ref', '-d', '--no-deref', n, check=False)
        g(p, 'branch', B, 'HEAD~2', check=False)
    if r == 'nohead':
        g(p, 'remote', 'set-head', 'origin', '-d')
    if r == 'badhead':
        g(p, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/nothing')
    if r == 'treetag':
        g(p, 'tag', 'ah-tree', 'HEAD^{tree}'); g(p, 'tag', 'ah-blob', 'HEAD:a.txt'); g(p, 'tag', '-am', 'nest', 'ah-nest', 'ah-v2'); g(p, 'update-ref', 'refs/notes/commits', 'HEAD')
    if r == 'packed':
        g(p, 'pack-refs', '--all', '--prune')
    if r == 'oldhead':        # the clone is behind: GitHub's base moved
        g(p, 'update-ref', 'refs/remotes/origin/' + B, 'HEAD~2', check=False)
    rem = d['remote']
    if rem == 'none':
        g(p, 'remote', 'remove', 'origin')
    if rem == 'two':
        g(p, 'remote', 'add', 'backup', 'git@github.com:ah-org/ah-fork'); g(p, 'fetch', '-q', 'backup', check=False)
    if rem == 'fork':
        g(p, 'remote', 'add', 'upstream', SSH); g(p, 'fetch', '-q', 'upstream', check=False)
    if rem == 'path':
        g(p, 'remote', 'set-url', 'origin', f'{R}/hub/ah-shapes.git')
    if d['sub'] == 'init':
        g(p, 'submodule', 'update', '-q', '--init')
    if d['sub'] == 'old':     # .git folder inside the submodule
        g(p, 'submodule', 'update', '-q', '--init'); gd = g(p + '/lib', 'rev-parse', '--absolute-git-dir')
        os.remove(p + '/lib/.git'); shutil.move(gd, p + '/lib/.git'); g(p + '/lib', '--git-dir=.git', 'config', '--unset', 'core.worktree', check=False)
        cf = p + '/lib/.git/config'; s = open(cf).read(); open(cf, 'w').write(re.sub(r'\n\s*worktree = .*', '', s))
    c = d['cfg']
    if c == 'autocrlf':
        g(p, 'config', 'core.autocrlf', 'true'); g(p, 'rm', '-rq', '--cached', '.'); g(p, 'reset', '-q', '--hard')
    if c == 'filemode':
        g(p, 'config', 'core.fileMode', 'false'); os.chmod(p + '/a.txt', 0o755)
    if c == 'wtconfig':
        g(p, 'config', 'extensions.worktreeConfig', 'true'); g(p, 'config', '--worktree', 'ah.x', 'y')
    if c == 'sparse':
        g(p, 'sparse-checkout', 'set', 'src', '.github')
    if c == 'replace':        # the parent of HEAD without its parents
        g(p, 'replace', '--graft', 'HEAD~1')
    if c == 'graft':
        wr(p, '.git/info/grafts', g(p, 'rev-parse', 'HEAD~1') + '\n')
    if c == 'index4':
        g(p, 'update-index', '--index-version', '4')
    if c == 'split':
        g(p, 'update-index', '--split-index')
    if c == 'mirror':
        g(p, 'config', 'remote.origin.fetch', '+refs/*:refs/*')
    if c == 'graph':
        g(p, 'commit-graph', 'write', '--reachable'); g(p, 'multi-pack-index', 'write', check=False); g(p, 'config', 'fetch.writeCommitGraph', 'true')
    if c == 'prunetags':
        g(p, 'config', 'fetch.pruneTags', 'true'); g(p, 'config', 'fetch.prune', 'true')
    if c == 'hook':
        wr(p, '.git/hooks/post-checkout', '#!/bin/sh\necho hook >> hook.txt\n'); os.chmod(p + '/.git/hooks/post-checkout', 0o755)
    if c == 'assume':
        g(p, 'update-index', '--assume-unchanged', 'a.txt')
    if d['pushed'] == 'no':
        last(p)
    if d['pushed'] == 'new':  # as the harness: the branch is not on origin
        last(p); g(p, 'update-ref', '-d', 'refs/remotes/origin/' + T, check=False); g(p, 'branch', '--unset-upstream', check=False)
    st = d['state']
    if st == 'dirty':
        wr(p, 'a.txt', 'edit\n', 'a'); wr(p, 'src/m.txt', 'staged\n', 'a'); g(p, 'add', 'src/m.txt'); wr(p, 'new ä.txt', 'n\n'); wr(p, 'x.log', 'ignored\n')
        os.remove(p + '/docs/d.txt')
    if st in ('merge', 'conflict'):
        ref = g(p, 'rev-parse', '-q', '--verify', 'refs/remotes/origin/' + B, check=False) or 'HEAD~1'
        if st == 'conflict':
            g(p, 'checkout', '-q', '--detach', ref); wr(p, 'a.txt', 'other\n'); g(p, 'commit', '-qam', 'other', tag=41); ref = g(p, 'rev-parse', 'HEAD'); g(p, 'checkout', '-q', T)
        g(p, 'merge', '-q', '--no-commit', '--no-ff', ref, check=False)
    if st == 'rebase':        # stopped at an edit
        g(p, 'rebase', '-q', '-i', 'HEAD~1', check=False, GIT_SEQUENCE_EDITOR="sed -i s/^pick/edit/")
    if st == 'stash':
        wr(p, 'a.txt', 'stash\n', 'a'); g(p, 'stash', '-q'); g(p, 'notes', 'add', '-m', 'note')
    return p, 'off' if d['hist'] == 'blob0off' else 'home'


MARK = re.compile(r'^DIFF::(\w+)=(.*)$')


def lci(binp, p, home, ev, mode, extra=(), via='shell'):
    a = [binp, 'run', '--json', '--no-cache', '--os-policy', 'strict', '--workflow', 'w', '--parallel', '3', *extra]
    e = env(home)
    a += {'iso': ['--isolate'], 'iso0': ['--isolate'], 'hosted': ['--hosted'], 'def': []}[mode]
    if mode == 'hosted':
        a.remove('--parallel'); a.remove('3')
    if mode == 'iso0':
        e['LCI_SLOTS'] = '0'
    a += {'push': [], 'pr': ['--event', 'pull_request'], 'tag': ['--tag', 'ah-here']}[ev]
    t = time.time()
    try:
        if via == 'shell':
            q = subprocess.run(a, cwd=p, env=e, capture_output=True, text=True, errors='replace', timeout=300)
            txt = q.stdout
        else:                 # git starts lci, with its variables
            of = f'{R}/{TMP}/via.json'; cmd = ' '.join(shlex.quote(x) for x in a) + f' > {of} 2>&1'
            hook = {'precommit': 'pre-commit', 'prepush': 'pre-push'}.get(via)
            if hook:
                hd = f'{R}/{TMP}/hooks'; wr(hd, hook, f'#!/bin/sh\n{cmd}\nexit 1\n'); os.chmod(f'{hd}/{hook}', 0o755)
            ga = {'precommit': ['commit', '-qam', 'x', '--allow-empty'], 'prepush': ['push', '-q', f'{R}/w/sink.git', 'HEAD:refs/heads/x'], 'alias': ['-c', 'alias.x=!' + cmd, 'x'],
                  'rebasex': ['rebase', '-q', '--exec', f'sh -c {shlex.quote(cmd)}', 'HEAD~1']}[via]
            if via == 'prepush':
                subprocess.run(['git', 'init', '-q', '--bare', f'{R}/w/sink.git'], env=e, check=True)
            q = subprocess.run(['git'] + (['-c', f'core.hooksPath={hd}'] if hook else []) + ga, cwd=p, env=e, capture_output=True, text=True, errors='replace', timeout=300)
            txt = open(of).read(); os.remove(of)
        j = json.loads(txt)
    except (ValueError, subprocess.TimeoutExpired) as x:
        return {'error': str(x)[:300], 'jobs': {}}
    r = j.get('result') or {}
    out = {'exit': q.returncode, 'sec': round(time.time() - t, 1), 'error': j.get('error'), 'warnings': r.get('warnings'), 'gaps': r.get('gaps'), 'jobs': {}}
    ld = r.get('log_dir') or ''
    full = json.load(open(ld + '/result.json')) if os.path.exists(ld + '/result.json') else r
    for job in full.get('jobs', []):
        for leg in job.get('legs') or [{}]:
            m, err = {}, []
            for s in leg.get('steps') or []:
                lp = s.get('log')
                lp = lp if lp and os.path.isabs(lp) else os.path.join(ld, lp or '-')
                txt = open(lp, errors='replace').read() if os.path.isfile(lp) else ''
                for l in txt.splitlines():
                    k = MARK.match(l)
                    if k:
                        m[k[1]] = k[2]
                    elif '##[error]' in l:
                        err.append(l[:120] + (' ... ' + l[-300:] if len(l) > 420 else l[120:]))
            out['jobs'][job['id']] = {'c': job.get('status'), 'm': m, 'err': err, 'reason': job.get('reason')}
    return out


def run(label, binp, modes, shapes):
    global TMP
    TMP = 'tmp/' + label
    os.makedirs(f'{R}/res/{label}', exist_ok=True); os.makedirs(f'{R}/{TMP}', exist_ok=True)
    for s in shapes:
        d = shape(s); k = key(d); w = f'{R}/w/{label}-{os.getpid()}'
        res = {'shape': k}
        try:
            for mode in modes.split('+'):
                rm(w); os.makedirs(w)
                p, home = make(w + '/ah-shapes', d)
                if d['event'] == 'tag':
                    g(p, 'tag', '-f', 'ah-here')
                res[mode] = lci(binp, p, home, d['event'], mode, via=d['via'])
                if mode == 'iso':
                    res['iso2'] = lci(binp, p, home, d['event'], mode, via=d['via'])
        except (RuntimeError, OSError) as x:
            res['make'] = str(x)[:400]
        json.dump(res, open(f'{R}/res/{label}/{k.replace("/", "_")}.json', 'w'), indent=1)
        print(label, k, res.get('make', ''), *['%s:%s/%s' % (m, v.get('sec'), v.get('exit')) for m, v in res.items() if isinstance(v, dict)], flush=True)
        rm(f'{R}/{TMP}'); os.makedirs(f'{R}/{TMP}')   # the slots of runs that are over; only this process uses it
    rm(w)


def sim(hubp, sha, ref, out):
    """What actions/checkout does for a push of ref at sha, with plain git against the bare repository hubp."""
    res = {}
    br = ref[len('refs/heads/'):] if ref.startswith('refs/heads/') else ''
    for job in G.JOBS:
        w = f'{R}/sim/w'; rm(w); os.makedirs(w)
        for st in job[1]:
            if isinstance(st, str):
                subprocess.run(['bash', '-c', st], cwd=w, env=env()); continue
            ver = int(st[0][1:]); inp = {}
            for kv in filter(None, st[1].split(', ')):
                k, v = kv.split(': ', 1); inp[k] = v.strip('"').replace('${{ github.ref_name }}', ref.split('/', 2)[2]).replace('${{ github.ref }}', ref).replace('${{ github.sha }}', sha)
            d = os.path.join(w, inp.get('path', '')); depth = int(inp.get('fetch-depth', '1')); r = inp.get('ref', ''); commit = sha if not r or r == ref else ''
            if r == sha:
                commit, r = sha, ''; rr = ''
            else:
                rr = r or ref
            if os.path.isdir(d + '/.git'):
                g(d, 'checkout', '-q', '--detach')
                for h in g(d, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').split():
                    g(d, 'branch', '-qD', h)
                if inp.get('clean') != 'false':
                    g(d, 'clean', '-ffdxq'); g(d, 'reset', '-q', '--hard', 'HEAD')
            else:
                subprocess.run(['git', 'init', '-q', d], env=env(), check=True); g(d, 'remote', 'add', 'origin', URL)
            g(d, 'config', '--local', 'gc.auto', '0')
            sp, fl = inp.get('sparse-checkout'), inp.get('filter')
            a = ['fetch', '-q', '--prune', '--no-recurse-submodules']
            ft = inp.get('fetch-tags') == 'true'
            if depth and not (ft and ver < 6):
                a.append('--no-tags')
            if fl or sp:
                a.append('--filter=' + (fl or 'blob:none'))
            if depth:
                a.append(f'--depth={depth}')
            elif os.path.exists(d + '/.git/shallow'):
                a.append('--unshallow')
            if depth == 0:
                specs = ['+refs/heads/*:refs/remotes/origin/*', '+refs/tags/*:refs/tags/*']
            else:
                n = rr
                if n.startswith('refs/heads/'):
                    specs = [f'+{commit or n}:refs/remotes/origin/{n[11:]}']
                elif n.startswith('refs/tags/'):
                    specs = [f'+{commit or n}:{n}']
                elif n:
                    specs = [f'+refs/heads/{n}*:refs/remotes/origin/{n}*', f'+refs/tags/{n}*:refs/tags/{n}*']
                else:
                    specs = [commit]
                if ft and ver >= 6:
                    specs.append('+refs/tags/*:refs/tags/*')
            try:
                g(d, *a, 'origin', *specs)
                if sp and inp.get('sparse-checkout-cone-mode') == 'false':
                    g(d, 'config', 'core.sparseCheckout', 'true'); wr(d, '.git/info/sparse-checkout', f'\n{sp}\n', 'a')
                elif sp:
                    g(d, 'sparse-checkout', 'set', sp)
                n = rr[11:] if rr.startswith('refs/heads/') else rr if rr and not rr.startswith('refs/') else ''
                g(d, 'checkout', '-q', '--force', *(['-B', n, 'refs/remotes/origin/' + n] if n else [rr or commit]))
                if inp.get('submodules'):
                    g(d, 'submodule', 'sync'); g(d, 'submodule', 'update', '--init', '--force', *([f'--depth={depth}'] if depth else []), *(['--recursive'] if inp['submodules'] == 'recursive' else []))
                    g(d, 'submodule', 'foreach', 'git config --local gc.auto 0')
            except RuntimeError as x:
                res.setdefault(job[0], {'c': 'failed', 'm': {}, 'err': [str(x)[:300]]})
        q = subprocess.run(['bash', '-c', 'eval "$FACTS"'], cwd=os.path.join(w, job[2] if len(job) > 2 else ''), env=env(BASE=B, FACTS=G.FACTS), capture_output=True, text=True, errors='replace')
        res.setdefault(job[0], {'c': 'success', 'm': dict(MARK.match(l).groups() for l in q.stdout.splitlines() if MARK.match(l)), 'err': []})
    json.dump({'sim': {'jobs': res}}, open(f'{R}/sim/{out}.json', 'w'), indent=1)


def sims():
    h, t = f'{R}/hub/ah-shapes.git', f'{R}/w/truth'
    a = g(t, 'rev-parse', 'HEAD~1'); b = g(t, 'rev-parse', 'HEAD')
    real = f'{R}/hub/ah-shapes.git'
    keep = f'{R}/sim/hub-keep'; rm(keep); shutil.copytree(real, keep)
    try:
        sim(real, a, 'refs/heads/' + T, 'push-yes')
        g(real, 'tag', 'ah-here', a); sim(real, a, 'refs/tags/ah-here', 'tag-yes'); g(real, 'tag', '-d', 'ah-here')
        g(t, 'push', '-q', real, '+HEAD:refs/heads/' + T); sim(real, b, 'refs/heads/' + T, 'push-no')
    finally:
        rm(real); shutil.move(keep, real)
    rm(f'{R}/sim/w')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'hub':
        hub()
    elif c == 'sim':
        sims()
    elif c == 'make':
        os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])), exist_ok=True); print(make(os.path.abspath(sys.argv[2]), shape(sys.argv[3])))
    else:
        run(sys.argv[2], os.path.abspath(sys.argv[3]), sys.argv[4], sys.argv[5:])
