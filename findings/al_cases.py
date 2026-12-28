"""AL: the cases of al_guess.py. The doc string of a case is the guess."""
import json, os, random, signal, time
from al_guess import case, job, CO  # noqa: E402
W = '.github/workflows/w.yml'
F = '.lci.yml'
ISO = ('run', '--no-cache', '--isolate')
SH = ('run', '--no-cache')
CO0 = '      - uses: actions/checkout@v5\n        with: {fetch-depth: 0}\n'
TREE = '''echo "DIFF::st=$(git status --porcelain | tr '\\n' ' ')"
echo "DIFF::ls=$(find . -path ./.git -prune -o -printf '%P %y %m %l;' | tr ';' '\\n' | LC_ALL=C sort | sha256sum | cut -c1-12) $(ls | tr '\\n' ' ')"
echo "DIFF::old=$(find . -path ./.git -prune -o -type f -mmin +5 -print | wc -l) fut=$(find . -path ./.git -prune -o -newermt '+1 hour' -print | wc -l)"
echo "DIFF::fsck=$(git fsck 2>&1 | grep -v '^Checking' | head -3 | tr '\\n' ' ')"
echo "DIFF::log=$(git log --format=%s | head -4 | tr '\\n' ' ')"'''


def wf(*jobs, on='push', top=''): return f'on: {on}\n{top}jobs:\n' + ''.join(jobs)
def slotlog(c): return sorted({l for t, _, _, x in c.raw for l in x.split('\n') if 'workspace of the last run' in l})


# ------------------------------------------------------------ slots and checkout
@case
def index_v4(c):
    """the user has feature.manyFiles / index.version 4: the second isolated run reads the index of the slot"""
    c.sh('git config --global feature.manyFiles true'); c.repo({W: wf(job('a', TREE)), 'a.txt': 'x\n', 'd/b.txt': 'y\n'})
    c.lci(*ISO); c.write({'a.txt': 'x2\n'}); c.sh('git commit -qam two'); c.lci(*ISO); c.lci(*ISO); c.note('slot', slotlog(c))


@case
def sparse_slot(c):
    """a job changes from sparse-checkout to a full checkout and back, in the reused slot"""
    sp = CO + '        with: {sparse-checkout: d}\n'
    c.repo({W: wf(job('a', TREE, co=sp)), 'a.txt': 'x\n', 'd/b.txt': 'y\n', 'e/c.txt': 'z\n'}); c.lci(*ISO)
    c.write({W: wf(job('a', TREE))}); c.sh('git commit -qam full'); c.lci(*ISO); c.lci(*ISO)
    c.write({W: wf(job('a', TREE, co=sp))}); c.sh('git commit -qam sparse'); c.lci(*ISO); c.lci(*ISO); c.note('slot', slotlog(c))


@case
def dirty_make(c):
    """uncommitted edits next to committed generated files in a reused slot: make must see the same as in a new clone"""
    mk = 'out.txt: in.txt\n\techo built > built.log; cat in.txt > out.txt\n'
    c.repo({W: wf(job('a', 'make -s; echo "DIFF::out=$(cat out.txt) $(cat built.log 2>/dev/null)"\n' + TREE)), 'Makefile': mk, 'in.txt': '1\n', 'out.txt': '1\n'})
    c.lci(*ISO); c.write({'in.txt': '2\n'}); c.lci(*ISO); c.lci(*ISO); c.lci(*ISO, env={'LCI_SLOTS': '0'}); c.sh('git commit -qam in'); c.lci(*ISO); c.lci(*ISO, env={'LCI_SLOTS': '0'})


@case
def slot_upgrade(c):
    """a slot, run records and leg cache of the other build are on disk (upgrade and back)"""
    from al_guess import BIN
    c.repo({W: wf(job('a', TREE + '\necho left > left.txt; chmod 000 left.txt; mkdir -p ro/x && chmod 555 ro'), job('b', 'grep -q ok a.txt', '    needs: a\n')), 'a.txt': 'bad\n'})
    me = c.bin; other = BIN['old' if c.build == 'new' else 'new']
    for m in ('--isolate', '--isolate=false'):
        c.bin = other; c.lci('run', m, tag=f'{m} first'); c.bin = me; c.lci('run', m, '--failed', tag=f'{m} failed'); c.lci('run', m, tag=f'{m} again'); c.lci('status', '--local', tag=f'{m} status')
        c.write({'a.txt': 'ok\n'}); c.sh('git clean -qfdx; git commit -qam ok'); c.lci('run', m, tag=f'{m} fixed'); c.write({'a.txt': 'bad\n'}); c.sh('git clean -qfdx; git commit -qam bad')
    c.facts = {k: v for k, v in c.facts.items() if 'first' not in k}


@case
def tmp_mode(c):
    """TMPDIR changes from 0700 to 1777 between two runs (another place of the slots), and is a link"""
    c.repo({W: wf(job('a', TREE)), 'a.txt': 'x\n'})
    for i, m in enumerate(('700', '1777', '700')): os.chmod(c.d + '/t', int(m, 8)); c.lci(*ISO, tag=f'{i} {m}')
    os.symlink(c.d + '/t', c.d + '/tl'); c.lci(*ISO, tag='link', env={'TMPDIR': c.d + '/tl'}); c.lci(*SH, tag='link shared', env={'TMPDIR': c.d + '/tl'})
    os.makedirs(c.d + '/t p ä'); c.lci(*ISO, tag='blank', env={'TMPDIR': c.d + '/t p ä'}); c.lci(*ISO, tag='missing', env={'TMPDIR': c.d + '/none'}); c.lci(*ISO, tag='relative', env={'TMPDIR': '../t'})


@case
def slot_leftovers(c):
    """a step leaves read-only folders, future times, a changed type and links; two later runs in the slot"""
    dirt = 'chmod 555 d; touch -d 2037-01-01 a.txt d/b.txt; rm e/c.txt && mkdir e/c.txt && touch e/c.txt/x; rm -r g && ln -s d g; ln -s nowhere dang; git config core.fileMode false; git rm -q --cached h.txt; git stash list; git checkout -q -b zz; echo n > n.txt; git add n.txt; git commit -qm n'
    c.repo({W: wf(job('a', TREE + '\n' + dirt)), 'a.txt': 'x\n', 'd/b.txt': 'y\n', 'e/c.txt': 'z\n', 'g/k.txt': 'k\n', 'h.txt': 'h\n', 'l': 'q\n'})
    for i in range(3): c.lci(*ISO); c.write({'z.txt': f'{i}\n'}); c.sh('git add -A; git commit -qm z')


@case
def many_files(c):
    """20000 files, 3000 changed: the reused slot is clean and equal to a new clone"""
    c.repo({W: wf(job('a', TREE)), **{f'p{i % 97}/q{i % 13}/f{i}.txt': f'{i}\n' for i in range(20000)}}); c.lci(*ISO)
    c.write({f'p{i % 97}/q{i % 13}/f{i}.txt': f'n{i}\n' for i in range(3000)}); c.sh('git rm -qr p5; git add -A; git commit -qm many'); c.lci(*ISO); c.lci(*ISO, env={'LCI_SLOTS': '0'})


@case
def sha256_slot(c):
    """a SHA-256 repository in the reused slot"""
    c.repo({W: wf(job('a', TREE), job('b', TREE, co=CO0)), 'a.txt': 'x\n'}, init='git init -q -b main --object-format=sha256')
    for i in range(3): c.lci(*ISO); c.write({'a.txt': f'{i}\n'}); c.sh('git commit -qam n')


@case
def umask_modes(c):
    """umask 077 of the user, and a step that left a file 0600 with the same content: modes in the slot"""
    m = TREE + '''\necho "DIFF::m=$(stat -c '%n %a' a.txt r.sh d d/b.txt | tr '\\n' ' ')"\nchmod 600 a.txt; chmod 700 d; chmod 4755 r.sh'''
    c.repo({W: wf(job('a', m)), 'a.txt': 'x\n', 'r.sh': '#!/bin/sh\n', 'd/b.txt': 'y\n'}); c.sh('chmod +x r.sh; git commit -qam x')
    for i in range(3): c.lci(*ISO)
    c.write({F: 'isolate: true\n'}); c.sh('git add -A; git commit -qm y'); c.lci('run', '--no-cache'); c.lci('run', '--no-cache', '--hosted') if False else None


@case
def two_isolated(c):
    """two lci --isolate at once in one repository, then one more"""
    c.repo({W: wf(job('a', TREE + '\nsleep 1.5; echo l > left'), job('b', TREE, co=CO0)), 'a.txt': 'x\n'}); c.lci(*ISO)
    p = c.popen([*ISO, '--json']); time.sleep(.3); q = c.popen([*ISO, '--json']); c.lci(p=p, tag='first of two'); c.lci(p=q, tag='second of two'); c.lci(*ISO)


@case
def tags_in_steps(c):
    """parallel legs that make tags and read all tags, while lci compares the tags with a local remote"""
    c.repo({W: wf(job('a', 'git tag x${{ matrix.n }}; sleep .2; git describe --tags | grep -q . && echo "DIFF::d=$(git tag | grep -c ^v)"', '    strategy: {matrix: {n: [1, 2, 3]}}\n', co=CO0)), 'a.txt': 'x\n'}, origin=c.d + '/o.git')
    c.sh(f'git init -q --bare {c.d}/o.git; git tag v1; git push -q origin main v1; git tag v2'); c.lci(*ISO, '--parallel', '3'); c.lci(*SH, '--parallel', '3'); c.note('tags', c.sh('git tag'))


@case
def many_refs(c):
    """3000 remote branches and 3000 tags with fetch-depth 0, also with names that contain each other"""
    c.repo({W: wf(job('a', 'echo "DIFF::n=$(git branch -r | wc -l) $(git tag | wc -l) $(git rev-parse HEAD origin/main | uniq | wc -l)"', co=CO0)), 'a.txt': 'x\n'})
    h = c.sh('git rev-parse HEAD').strip(); inp = ''.join(f'create refs/remotes/origin/b/{i} {h}\ncreate refs/tags/t{i} {h}\n' for i in range(3000)) + f'create refs/remotes/origin/main {h}\ncreate refs/remotes/origin/release/1 {h}\ncreate refs/heads/release {h}\n'
    c.write({'in': inp}, c.d); c.sh('git update-ref --stdin < ../in'); c.lci(*ISO); c.lci(*ISO); c.sh('git commit -q --allow-empty -m n'); c.lci(*ISO)


@case
def gone_remote(c):
    """origin is a path that is gone, has a pushurl, or an insteadOf rule: the tag check says nothing and the run ends"""
    c.repo({W: wf(job('a', 'echo "DIFF::t=$(git tag | wc -l)"', co=CO0)), 'a.txt': 'x\n'}, origin=c.d + '/none.git'); c.sh('git tag v1'); c.lci(*ISO); c.lci(*SH)
    c.sh(f'git remote set-url origin https://github.com/example/al.git; git config url.{c.d}/none.git.insteadOf https://github.com/example/al.git'); c.lci(*ISO)
    c.sh('git remote remove origin'); c.lci(*ISO); c.lci(*SH)


@case
def submod_token(c):
    """submodules with a token, checkout twice, reused slot, --failed: no token stays, git works"""
    c.sh('git init -q -b main ../sub; cd ../sub; echo s > s; mkdir n; git add .; git commit -qm s')
    st = '''\n      - uses: actions/checkout@v6\n        with: {submodules: recursive, path: two}\n      - run: |\n          git submodule foreach git status -s; echo "DIFF::s=$(cat 'a b/sub/s') $(cat 'two/a b/sub/s')"; echo "DIFF::cfg=$(cat .git/config two/.git/config $(find .git two/.git -path '*modules*' -name config | tr ' ' '?') | grep -ci 'extraheader\\|includeif')"; test -f ok\n'''
    c.repo({W: wf('  a:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n      - uses: actions/checkout@v5\n        with: {submodules: true}' + st), 'a.txt': 'x\n'})
    c.sh(f'git submodule add -q {c.d}/sub "a b/sub"; git commit -qam sub')
    c.write({'s.env': 'GITHUB_TOKEN=dummytoken0123456789\n'}, c.d)
    for x in (ISO, ISO, ('run', '--isolate', '--failed')): c.lci(*x, '--secret-file', c.d + '/s.env')
    c.write({'ok': '1'}); c.sh('git add ok; git commit -qm ok'); c.lci(*ISO)
    c.note('left', c.sh(f'grep -rl "dummytoken\\|ZHVtbXl0b2tlb" {c.d}/t {c.d}/repo/.git {c.d}/home 2>/dev/null | head; true'))


@case
def no_commit_or_detached(c):
    """no commit yet, detached HEAD, unborn branch, in the default mode (repository state is read before and after)"""
    c.sh('git init -q -b main'); c.write({W: wf(job('a', 'echo "DIFF::a=1"', co=''))}); c.lci(*SH); c.sh('git add .; git commit -qm one; git checkout -q --detach'); c.lci(*SH); c.sh('git checkout -q --orphan new'); c.lci(*SH)


# ------------------------------------------------------------ home files, signals
HOMEWF = wf(job('a', 'git config --global al.step "$GITHUB_RUN_ID"; mkdir -p ~/.m2; echo x > ~/.m2/toolchains.xml; echo g > ~/.gemrc; touch "$HOME/in"; sleep ${W:-0}; echo "DIFF::u=$(git config --global user.name)"', co=''))
def homestate(c): return c.sh('cat ~/.gitconfig | sha1sum | cut -c1-8; ls -A ~ | grep -v "^in$\\|cache\\|^ru$\\|^ca$" | tr "\\n" " "; ls ~/.m2 2>/dev/null; find ~/.cache/lci/home -type f 2>/dev/null | wc -l')
def killrun(c, sig, args=SH, wait='30', after=1.0, **k):
    if os.path.exists(c.d + '/home/in'): os.remove(c.d + '/home/in')
    p = c.popen([*args, '--json'], env=dict({'W': wait}, **k.pop('env', {})), **k); t = time.time()
    while not os.path.exists(c.d + '/home/in') and time.time() - t < 20 and p.poll() is None: time.sleep(.02)
    time.sleep(after); p.send_signal(sig)
    try: p.communicate(timeout=30)
    except subprocess_timeout: p.kill(); p.communicate()
    return p.returncode
import subprocess as _s; subprocess_timeout = _s.TimeoutExpired  # noqa: E402


@case
def home_link(c):
    """SIGKILL while ~/.gitconfig is a link to a dotfiles folder, then a run of another repository"""
    c.sh('mkdir ../dot; mv ~/.gitconfig ../dot/gc; ln -s ../dot/gc ~/.gitconfig'); c.repo({W: HOMEWF}); c.note('0', homestate(c)); c.lci(*SH); c.note('1', homestate(c))
    killrun(c, signal.SIGKILL); c.lci('status', '--local'); c.lci(*SH); c.note('2', homestate(c) + c.sh('readlink ~/.gitconfig; true'))


@case
def home_term(c):
    """SIGTERM, SIGHUP and SIGINT put the home files back; SIGHUP under nohup is ignored"""
    c.repo({W: HOMEWF}); c.note('0', homestate(c))
    for s in ('TERM', 'INT'): c.note(s, [killrun(c, getattr(signal, 'SIG' + s)), homestate(c)])
    c.note('nohup', [killrun(c, signal.SIGHUP, wait='2', preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN)), homestate(c)])


@case
def home_readonly(c):
    """the cache folder of lci cannot be made (a file is there), or LCI_STATE_DIR is set, or HOME is not set"""
    c.repo({W: HOMEWF}); c.lci(*SH, env={'XDG_CACHE_HOME': c.d + '/home/.gitconfig'}); c.note('1', homestate(c)); c.lci(*SH, env={'LCI_STATE_DIR': c.d + '/st'}); c.note('2', homestate(c)); c.lci(*SH, env={'XDG_CACHE_HOME': 'rel'}); c.note('3', homestate(c))


@case
def home_nested(c):
    """a step runs lci in another repository (a test suite of lci users): journals of both runs, and a kill of the inner one"""
    inner = 'rm -rf "$RUNNER_TEMP/r"; mkdir "$RUNNER_TEMP/r"; cd "$RUNNER_TEMP/r"; git init -q; mkdir -p .github/workflows; cp "$GITHUB_WORKSPACE/in.yml" .github/workflows/; git add .; git commit -qm i; '
    c.repo({W: wf(job('a', 'git config --global al.outer 1\n' + inner + '\n"$LCIBIN" run --no-cache --json > o.json; echo "DIFF::in=$? $(jq -c .result.summary.legs_passed o.json) $(jq -c ".result.warnings|length" o.json)"\necho "DIFF::outer=$(git config --global al.outer) inner=$(git config --global al.step | wc -l)"\n("$LCIBIN" run --no-cache --json > /dev/null & p=$!; sleep .7; kill -9 $p; wait $p) 2>/dev/null; "$LCIBIN" run --no-cache --json > o.json; echo "DIFF::outer2=$(git config --global al.outer) $(git config --global al.step | wc -l)"')),
            'in.yml': HOMEWF}); c.env['LCIBIN'] = c.bin
    for m in (SH, ISO): c.lci(*m); c.note('h' + m[-1], homestate(c))


@case
def killed_other_commands(c):
    """after SIGKILL: --failed, --rerun last, plan, a cached run and --job put the home files back, or a later run does"""
    c.repo({W: HOMEWF, '.github/workflows/z.yml': wf(job('z', 'false', co=''))}); c.lci('run')
    for a in (('run', '--failed'), ('run', '--job', 'z.yml/z'), ('run',)): killrun(c, signal.SIGKILL, args=('run', '--no-cache', '--job', 'w.yml/a')); c.lci(*a); c.note('home ' + ' '.join(a), homestate(c)); c.lci(*SH); c.note('home2 ' + ' '.join(a), homestate(c))


@case
def concurrent_home(c):
    """two lci in two repositories at once that both write ~/.gitconfig"""
    c.repo({W: HOMEWF}); c.sh('cp -r . ../r2'); c.note('0', homestate(c)); p = c.popen([*SH, '--json'], env={'W': '2'}); time.sleep(.6); q = c.popen([*SH, '--json'], d=c.d + '/r2', env={'W': '0.3'})
    c.lci(p=q, tag='short'); c.lci(p=p, tag='long'); c.note('end', homestate(c))


# ------------------------------------------------------------ environment of the caller
@case
def git_dir_user(c):
    """the user keeps the git folder elsewhere and sets GIT_DIR and GIT_WORK_TREE (a dotfiles repository), or uses an alias"""
    c.repo({W: wf(job('a', 'echo "DIFF::h=$(git rev-parse --abbrev-ref HEAD 2>&1 | cut -c1-40) $(git ls-files | wc -l)"'), job('b', 'echo "DIFF::h=$(git log --format=%s 2>&1 | head -1 | cut -c1-30)"', co='')), 'a.txt': 'x\n'})
    c.sh('git config alias.al "!f() { $LCIBIN \\"$@\\"; }; f"'); c.env['LCIBIN'] = c.bin
    import subprocess
    p = subprocess.Popen(['git', '-c', 'core.abbrev=9', 'al', *SH, '--json'], cwd=c.R, env=c.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); c.lci(p=p, tag='alias')
    c.sh('mv .git ../g.git'); e = {'GIT_DIR': c.d + '/g.git', 'GIT_WORK_TREE': c.R}
    for m in (SH, ISO): c.lci(*m, env=e)


@case
def hook_runs(c):
    """lci in pre-commit (commit -a, partial commit), post-checkout and pre-rebase hooks, both modes"""
    c.repo({W: wf(job('a', 'echo "DIFF::v=$(cat a.txt) $(git status --porcelain | wc -l)"; git init -q "$RUNNER_TEMP/n"; cd "$RUNNER_TEMP/n"; echo 1 > f; git add f; git commit -qm n; echo "DIFF::n=$(git log --oneline | wc -l)"')), 'a.txt': 'x\n', 'b.txt': 'b\n'})
    for m in (SH, ISO):
        open(c.R + '/.git/hooks/pre-commit', 'w').write(f'#!/bin/sh\n{c.bin} {" ".join(m)} --json > {c.d}/h.json || exit 1\n'); os.chmod(c.R + '/.git/hooks/pre-commit', 0o755)
        for i, cm in enumerate(('git commit -qam x', 'git commit -qm y a.txt', 'git commit -q --amend --no-edit')):
            c.write({'a.txt': f'{m[-1]}{i}\n', 'b.txt': f'{i}\n'}); c.sh(cm + '; true', env={'TZ': 'UTC'})
            try: r = json.load(open(c.d + '/h.json')); os.remove(c.d + '/h.json')
            except Exception as e: r = {'result': None, 'E': repr(e)}
            x = r.get('result') or {}; ld = x.get('log_dir') or c.d + '/none'
            c.note(f'{m[-1]} {cm}', [r.get('ok'), c.sh(f'grep -rhoE "^DIFF::.*" {ld} 2>/dev/null; true'), len(x.get('warnings') or []), c.sh('git log --oneline | wc -l; git fsck 2>&1 | grep -v "^dangling" | head -3')])


# ------------------------------------------------------------ expressions, events, names
CTX = '''on:
  push:
  pull_request:
  workflow_dispatch: {inputs: {lvl: {default: low}, n: {type: number, default: 2}, b: {type: boolean, default: true}}}
run-name: r ${{ github.head_ref }} ${{ inputs.lvl }}
jobs:
  p:
    runs-on: ubuntu-latest
    outputs: {j: '{"a":["x","y"],"t":2}', e: ''}
    steps: [{run: 'true'}]
  g:
    needs: p
    name: g ${{ matrix.v }} ${{ github.event_name }}
    strategy: {max-parallel: '${{ fromJSON(needs.p.outputs.j).t }}', fail-fast: "${{ github.event_name == 'push' }}", matrix: {v: '${{ fromJSON(needs.p.outputs.j).a }}'}}
    concurrency: {group: 'c-${{ github.workflow }}-${{ github.head_ref || github.ref }}-${{ inputs.lvl }}-${{ matrix.v }}-${{ needs.p.outputs.e }}', cancel-in-progress: "${{ github.event_name == 'pull_request' }}"}
    timeout-minutes: ${{ inputs.n || 3 }}
    continue-on-error: ${{ matrix.v == 'x' && github.base_ref != '' }}
    runs-on: ${{ fromJSON('["ubuntu-latest"]') }}
    steps:
      - run: echo "DIFF::g=${{ matrix.v }} ${{ strategy.max-parallel }} ${{ strategy.fail-fast }} ${{ github.base_ref }} ${{ github.event.number }} ${{ inputs.b }}"; test "$V" != x
        env: {V: '${{ matrix.v }}'}
  c:
    needs: p
    if: ${{ !cancelled() }}
    uses: ./.github/workflows/c.yml
    with: {s: '${{ github.base_ref }}${{ github.job }}${{ github.actor }}${{ needs.p.outputs.j }}', n: '${{ inputs.n || 1 }}'}
  z:
    needs: [c, g]
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::z=${{ needs.c.outputs.o }} ${{ needs.g.result }}"'}]
'''
CALLEE = '''on: {workflow_call: {inputs: {s: {type: string}, n: {type: number}}, outputs: {o: {value: '${{ jobs.i.outputs.o }}|${{ inputs.n }}|${{ github.job }}'}}}}
jobs:
  i:
    strategy: {matrix: {k: [1, 2]}}
    runs-on: ubuntu-latest
    outputs: {o: '${{ steps.a.outputs.o }}'}
    steps: [{id: a, run: 'echo "o=${{ inputs.s }}" >> "$GITHUB_OUTPUT"; echo "DIFF::i=${{ matrix.k }} ${{ toJSON(inputs) }}" | tr -d "\\n"; echo'}]
'''
@case
def ctx_events(c):
    """server fields (concurrency, timeout, strategy, with, outputs) with pull_request, dispatch and tag events, and one leg at a time"""
    c.repo({W: CTX, '.github/workflows/c.yml': CALLEE}); c.sh('git update-ref refs/remotes/origin/main HEAD; git switch -qc feat; git commit -q --allow-empty -m f')
    for a in ((), ('--event', 'pull_request'), ('--event', 'workflow_dispatch', '--inputs', '{"lvl":"hi","n":"3","b":"false"}'), ('--parallel', '4')): c.lci('run', '--no-cache', *a)
    c.lci('run'); c.lci('run', '--failed'); c.lci('run', '--rerun', 'last', '--failed'); c.sh('git tag v1'); c.lci('run', '--tag', 'v1', '--no-cache')


@case
def called_names(c):
    """names of called matrix legs with --job, --failed, --rerun, logs and the leg cache"""
    cal = '''on: {workflow_call: {inputs: {n: {type: string}}}}
jobs:
  t:
    strategy: {fail-fast: false, matrix: {k: [a, b], v: [1, 2]}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::k=${{ matrix.k }}${{ matrix.v }} ${{ inputs.n }}"; test "${{ matrix.k }}${{ matrix.v }}" != b2 || test -f ok'}]
  u:
    name: u ${{ matrix.k }}
    needs: t
    if: always()
    strategy: {matrix: {k: [a, b]}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::u=${{ needs.t.result }}"'}]
'''
    c.repo({W: 'on: push\njobs:\n  p: {runs-on: ubuntu-latest, outputs: {x: q}, steps: [{run: "true"}]}\n  call:\n    needs: p\n    uses: ./.github/workflows/c.yml\n    with: {n: "${{ needs.p.outputs.x }}"}\n  dep: {needs: call, if: "failure()", runs-on: ubuntu-latest, steps: [{run: "echo DIFF::dep=${{ needs.call.result }}"}]}\n', '.github/workflows/c.yml': cal})
    c.lci('run'); c.lci('run', '--failed'); c.lci('run', '--job', 'w.yml/call/t'); c.lci('run', '--job', 'w.yml/call/u'); c.lci('run', '--rerun', 'last')
    for a in ('w.yml/call/t', 'call / t (b, 2)', 't', 'w.yml/call/t --leg 3'): c.note('logs ' + a, c.sh(f'{c.bin} logs {a if "--leg" in a else repr(a)} 2>&1 | grep -v "^{{" | tail -4; true'))
    c.write({'ok': ''}); c.sh('git add ok; git commit -qm ok'); c.lci('run'); c.lci('run')


@case
def deep_expr(c):
    """long && || chains, nested case and format with fromJSON on the server: time and value"""
    ch = " || ".join(f"fromJSON('[{i}]')[0] == 77{i}" for i in range(60)) + " || 'end'"; an = ' && '.join("contains(fromJSON('[1,2]'), 1)" for _ in range(60)); ne = '(' * 40 + "'x'" + " || 'y')" * 40
    c.repo({W: f'''on: push
jobs:
  a:
    strategy: {{matrix: {{v: ["${{{{ {ch} }}}}", "${{{{ {ne} }}}}"], w: "${{{{ fromJSON(format('[{{0}}]', toJSON(github.ref_name))) }}}}"}}}}
    if: {an}
    name: "n ${{{{ {ch} }}}} ${{{{ matrix.v }}}}"
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::v=${{{{ matrix.v }}}} ${{{{ {ch} }}}} ${{{{ {an} }}}}"
'''}); c.lci(*SH, t=60)


@case
def big_matrix(c):
    """a 250-leg matrix from a big JSON document, include with new keys, order of toJSON(matrix)"""
    inc = json.dumps([{'n': i, 'zz': f'v{i}', 'a': {'q': i, 'b': None}} for i in range(120)])
    c.repo({'m.json': inc, W: '''on: push
jobs:
  s: {runs-on: ubuntu-latest, outputs: {m: "${{ steps.x.outputs.m }}"}, steps: [{uses: actions/checkout@v5}, {id: x, run: 'echo "m=$(cat m.json)" >> "$GITHUB_OUTPUT"'}]}
  m:
    needs: s
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {include: "${{ fromJSON(needs.s.outputs.m) }}"}}
    steps: [{env: {M: "${{ toJSON(matrix) }}"}, run: 'echo "DIFF::m=$(echo $M)"'}]
'''}); c.lci(*SH, '--parallel', '4'); c.lci('run', '--parallel', '2'); c.lci('run')


# ------------------------------------------------------------ cache, artifacts, results service
CP = '''mkdir -p s/a/b s/l t "sp ace" 'br[1]' 'cu{a,b}'; echo 1 > s/a/b/1; echo 2 > s/a/2; echo 3 > s/l/3; echo 4 > t/4; echo 5 > "sp ace/5"; echo 6 > 'br[1]/6'; echo 7 > 'cu{a,b}/7'; ln -s ../t s/lt; ln -s loop s/loop; ln -s . s/self; ln -s none s/dang; ln -s s sl; echo e > .hid; mkdir -p s/.h; echo h > s/.h/x; mkdir s/empty; mkfifo s/pipe; echo n > "s/n
l"; mkdir -p ~/al-c; echo hm > ~/al-c/f'''
PATHS = ['s', 'sl', 'sl/*', 's/**', 's/*', 's/a/**\n!s/a/b', 's/**/*\n!s/a/2', './s/a/../l', 's/lt/', 's/*/', '**/1', '**/b', 'sp ace', 'br[1]', 'br[[]1]', 'cu{a,b}', 's/dang', 's/loop', 's/self/a', 's/{a,l}', 'none\nt', 't\nt\n./t', '~/al-c', '~/al-c/*', 's/.h', 's/?', '*.txt\n.hid', '!s\ns', 's\n!s', 's/a/2\ns/a', 's/empty', '.\n!.git\n!.git/**', '# c\nt', ' t ', 't/', '**', 's/a*/**/2', 'S/A', 's/n*', '../repo/t']


@case
def cache_paths(c):
    """cache paths with links, loops, blanks, brackets, exclusions, home, hidden and missing names"""
    js = ''
    for i, p in enumerate(PATHS):
        y = json.dumps(p)
        js += f'  j{i}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n      - run: |\n' + ''.join('          ' + l + '\n' for l in CP.split('\n')) + f'''      - {{id: s, uses: actions/cache/save@v5, continue-on-error: true, with: {{key: 'al{i}-${{{{ github.run_id }}}}', path: {y}}}}}
      - run: chmod -R u+rwx s; find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {{}} +; rm -rf ~/al-c
      - {{id: r, uses: actions/cache/restore@v5, continue-on-error: true, with: {{key: 'al{i}-${{{{ github.run_id }}}}', path: {y}}}}}
      - run: echo "DIFF::{i}=${{{{ steps.s.outcome }}}} ${{{{ steps.r.outputs.cache-hit }}}} $(find . ~/al-c -name .git -prune -o -printf '%p%y ' 2>/dev/null | tr '\\n ' '~\\n' | LC_ALL=C sort | tr '\\n' ' ' | sed "s,$HOME,HOME,g")"\n'''
    c.repo({W: 'on: push\npermissions: {contents: read}\njobs:\n' + js}); c.lci(*ISO, '--parallel', '2', t=170)


@case
def art_edges(c):
    """artifacts of 0 bytes, exactly 16 and 32 MiB and one more, raw uploads, overwrite in a rerun"""
    up = '''      - run: |
          mkdir a; : > a/zero; head -c 16777216 /dev/zero > a/m16; head -c 33554433 /dev/zero > a/m32; printf 'PK\\003\\004x' > r.zip; echo raw > r.txt; : > z.txt; sha256sum a/* r.*
      - {uses: actions/upload-artifact@v7, with: {name: a, path: a}}
      - {id: r, uses: actions/upload-artifact@v7, with: {path: r.txt, archive: false}}
      - {id: z, uses: actions/upload-artifact@v7, continue-on-error: true, with: {path: z.txt, archive: false}}
      - {id: q, uses: actions/upload-artifact@v7, continue-on-error: true, with: {path: r.zip, archive: false}}
      - run: echo "DIFF::d=${{ steps.r.outputs.artifact-digest }} ${{ steps.z.outcome }} ${{ steps.q.outcome }}"
'''
    dn = '''      - {uses: actions/download-artifact@%s, continue-on-error: true, id: d, with: {path: o}}
      - run: echo "DIFF::o=${{ steps.d.outcome }} $(cd o; find . -type f -exec sha256sum {} + | cut -c1-6,65- | LC_ALL=C sort -k2 | tr '\\n' ' ')"; test -f ok
'''
    c.repo({W: 'on: push\njobs:\n  u:\n    runs-on: ubuntu-latest\n    steps:\n' + up + ''.join(f'  d{i}:\n    needs: u\n    runs-on: ubuntu-latest\n    steps:\n{CO}{dn % v}' for i, v in enumerate(('v8', 'v5')))})
    c.lci(*ISO); c.lci('run', '--isolate', '--failed'); c.lci('run', '--rerun', 'last', '--failed'); c.write({'ok': ''}); c.sh('git add ok; git commit -qm ok'); c.lci('run', '--isolate'); c.lci('run')


@case
def shim_timeout(c):
    """a job time limit or cancel while an upload or a cache save copies: no half artifact, later steps run"""
    c.repo({W: '''on: push
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir b; for i in $(seq 9000); do echo $i > b/$i; done
      - {uses: actions/upload-artifact@v5, timeout-minutes: 0.001, continue-on-error: true, id: u, with: {name: a, path: b}}
      - {uses: actions/cache/save@v5, timeout-minutes: 0.001, continue-on-error: true, id: s, with: {key: k, path: b}}
      - {uses: actions/upload-artifact@v5, with: {name: a, path: b}}
      - {uses: actions/download-artifact@v5, with: {name: a, path: o}}
      - run: echo "DIFF::n=$(ls o | wc -l)"
'''}); c.lci(*SH)


@case
def results_curl(c):
    """run steps and parallel legs that call the results service with the exported token, also after the action that gave it"""
    act = {'.github/actions/x/action.yml': 'name: x\nruns: {using: node20, main: m.js}\n', '.github/actions/x/m.js': "const fs=require('fs');for(const k of ['ACTIONS_RUNTIME_TOKEN','ACTIONS_RESULTS_URL'])fs.appendFileSync(process.env.GITHUB_ENV,`${k}=${process.env[k]}\\n`)\n"}
    call = '''tw() { curl -s -o o -w '%{http_code}' -X POST -H "Authorization: Bearer $ACTIONS_RUNTIME_TOKEN" -H 'Content-Type: application/json' -d "$2" "${ACTIONS_RESULTS_URL}twirp/$1"; }
echo "DIFF::c=$(tw github.actions.results.api.v1.CacheService/CreateCacheEntry '{"key":"k${{ matrix.n }}","version":"v"}') $(jq -r '.ok' o)"
U=$(jq -r .signed_upload_url o); [ "$U" = null ] || { head -c 3000000 /dev/zero | curl -s -o /dev/null -w 'DIFF::p=%{http_code}\\n' -X PUT -H 'x-ms-blob-type: BlockBlob' --data-binary @- "$U"; }
echo "DIFF::f=$(tw github.actions.results.api.v1.CacheService/FinalizeCacheEntryUpload '{"key":"k${{ matrix.n }}","version":"v","size_bytes":"3000000"}') $(jq -r '.ok' o)"
echo "DIFF::g=$(tw github.actions.results.api.v1.CacheService/GetCacheEntryDownloadURL '{"key":"k","version":"v","restore_keys":["k"]}') $(jq -r '.ok' o)"'''
    c.repo({**act, W: wf(job('a', call, '    strategy: {fail-fast: false, matrix: {n: [1, 2, 3]}}\n', co=CO + '      - uses: ./.github/actions/x\n'))}); c.lci(*ISO, '--parallel', '1'); c.lci(*ISO, '--parallel', '1'); c.lci('run'); c.lci('run')


# ------------------------------------------------------------ output of steps
def outfuzz(seed, n=60):
    r = random.Random(seed); sec = ['s3cr3t-val', 'a"b\\c%d', 'two\nlines%', 'ünï', 'x' * 40]; L = []
    at = ['hello ', '::warning file=a.js,line=1::', '::error::', '::group::g', '::endgroup::', '::notice title=t%0Au::', '##[error]', '##[warning]w', '%25', '%0A', '%0D%0A', '\r', '\t', '\x1b[31m', '\x00', '\xff', 'é', '\u2028', '::debug::d', '::add-mask::' , 'password=', 'https://u:p@h/', 'Bearer ', 'eyJhbGciOi.eyJx.y', '::echo::on', ' ', ':', '::', 'a.js:3:4: error x', '::set-output name=o::v', '::stop-commands::tok', '::tok::', 'src/a.js(1,2): error TS1: m', '\ufeff']
    for _ in range(n):
        k = r.random(); s = ''.join(r.choice(at) if r.random() < .6 else r.choice(sec)[:r.randrange(1, 60)] for _ in range(r.randrange(1, 7)))
        if k < .12: s = r.choice(['z', 'é', '%2', 's3cr3t']) * r.choice([1020, 16380, 32760, 65530, 131070]) + s + 'y' * r.randrange(3000)
        L.append(s + r.choice(['\n', '\n', '\n', '\r\n', '', '\r']))
    return L, sec


@case
def output_fuzz(c):
    """random step output: long lines, secrets cut in parts, commands, escapes, two streams, without a last newline"""
    st, files = '', {}
    for i in range(16):
        L, sec = outfuzz(1000 + i); files[f'o{i}'] = ''.join(L).encode('utf-8', 'surrogateescape').replace(b'\xc3\xbf', b'\xff'); r = random.Random(i)
        cmd = [f'cat o{i}', f'cat o{i} >&2', f'python3 -c "import sys,time\nb=open(\'o{i}\',\'rb\').read()\nfor k in range(0,len(b),{r.choice([7, 997, 4096, 65536])}): sys.stdout.buffer.write(b[k:k+{0}]); sys.stdout.flush()"'][0 if i % 3 else 1]
        st += f'      - {{run: "{cmd}", continue-on-error: true}}\n'
    st += '      - run: echo "DIFF::end=1"\n'
    c.repo({**files, 'a.js': 'x\n', '.github/m.json': json.dumps({'problemMatcher': [{'owner': 'm', 'pattern': [{'regexp': '^(.+):(\\d+):(\\d+): (error) (.*)$', 'file': 1, 'line': 2, 'column': 3, 'severity': 4, 'message': 5}]}]}),
            W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    env: {S1: "${{ secrets.S1 }}", S2: "${{ secrets.S2 }}"}\n    steps:\n' + CO + '      - run: echo "::add-matcher::.github/m.json"\n' + st})
    e = {'S1': 's3cr3t-val', 'S2': 'a"b\\c%d', 'S3': 'two\nlines%', 'S4': 'ünï'}; c.lci(*ISO, '--secret', ','.join(e), env=e, t=150)
    c.note('logs', [[n, len(x), __import__('hashlib').md5(c.norm(x).encode('utf-8', 'replace')).hexdigest()[:10]] for _, _, n, x in c.raw])


@case
def matcher_mix(c):
    """problem matchers added and removed by parallel legs, background steps, composite steps and on both streams"""
    m = lambda o, p, **k: json.dumps({'problemMatcher': [{'owner': o, 'pattern': [dict(regexp=p, **k)]}]})
    act = {'.github/actions/x/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "echo ::add-matcher::.github/b.json; echo B:a.txt:2:inside"}\n'}
    c.repo({**act, '.github/a.json': m('a', '^A:(.+):(\\d+):(.*)$', file=1, line=2, message=3), '.github/b.json': m('b', '^B:(.+):(\\d+):(.*)$', file=1, line=2, message=3), 'a.txt': '1\n2\n',
            W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    strategy: {matrix: {n: [1, 2]}}\n    steps:\n' + CO + '''      - {id: bg, background: true, run: 'echo "::add-matcher::.github/a.json"; echo "A:a.txt:1:bg${{ matrix.n }}"; echo "A:a.txt:2:err" >&2'}
      - {wait: bg}
      - run: echo "A:a.txt:1:after"; echo "B:a.txt:1:none"
      - uses: ./.github/actions/x
      - run: echo "B:a.txt:1:late"; echo "::remove-matcher owner=A::"; echo "A:a.txt:1:gone"; echo "B:$PWD/a.txt:1:abs"; echo "B:/etc/hosts:1:out"
      - parallel:
          - run: echo "B:a.txt:1:p1"
          - run: echo "B:a.txt:2:p2" >&2
      - {if: always(), run: 'cd /; echo "B:a.txt:1:root"'}
'''}); c.lci(*ISO, '--parallel', '2'); c.lci(*SH); c.lci('run'); c.lci('run'); c.lci(*SH, '--hosted') if False else None


# ------------------------------------------------------------ background steps in special runs
@case
def bg_runs(c):
    """background steps with the leg cache, --failed, a matrix, two legs at once and an env, path and output that later steps read"""
    b = CO + '''      - {id: s, background: true, run: 'sleep .3; echo "o=1${{ matrix.n }}" >> "$GITHUB_OUTPUT"; echo "E=e${{ matrix.n }}" >> "$GITHUB_ENV"; mkdir -p "$RUNNER_TEMP/p"; echo "$RUNNER_TEMP/p" >> "$GITHUB_PATH"'}
      - run: echo "DIFF::0=${{ steps.s.outputs.o }}|$E"
      - {wait: s}
      - run: echo "DIFF::1=${{ steps.s.outputs.o }}|$E|$(echo $PATH | grep -c "$RUNNER_TEMP/p")|${{ toJSON(steps) }}" | tr -d '\\n'; echo; test ${{ matrix.n }} = 1 -o -f ok
      - {id: f, background: true, continue-on-error: true, run: exit 3}
      - {if: always(), wait-all: true} 
      - {if: always(), run: 'echo "DIFF::2=${{ steps.f.outcome }} ${{ steps.f.conclusion }} ${{ job.status }}"'}
'''
    b = b.replace('{if: always(), wait-all: true} ', '{wait-all: true}')
    c.repo({W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    strategy: {fail-fast: false, matrix: {n: [1, 2]}}\n    outputs: {o: "${{ steps.s.outputs.o }}"}\n    steps:\n' + b + '  z: {needs: a, if: always(), runs-on: ubuntu-latest, steps: [{run: \'echo "DIFF::z=${{ needs.a.outputs.o != null }} ${{ needs.a.result }}"\'}]}\n'})
    c.lci('run', '--parallel', '2'); c.lci('run', '--failed'); c.write({'ok': ''}); c.sh('git add ok; git commit -qm ok'); c.lci('run'); c.lci('run'); c.lci(*ISO)


@case
def bg_signal(c):
    """Ctrl-C, SIGTERM and SIGHUP while background steps, a composite action in the background and a queue of 12 steps run"""
    act = {'.github/actions/x/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "touch $HOME/in; sleep 20"}\n    - {shell: bash, if: always(), run: "echo c >> $HOME/after"}\n'}
    c.repo({**act, W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n' + CO + ''.join(f'      - {{background: true, run: "sleep 20; echo {i}"}}\n' for i in range(12)) + '      - {background: true, uses: ./.github/actions/x}\n      - {if: always(), run: "echo a >> $HOME/after"}\n'.replace('sleep 20', 'sleep 20')})
    c.sh('touch ~/after')
    for s in ('INT', 'TERM'): t = time.time(); rc = killrun(c, getattr(signal, 'SIG' + s), after=.4); c.note(s, [rc, time.time() - t < 25, c.sh('cat ~/after; : > ~/after')])


# ------------------------------------------------------------ git state of the user in a shared run
@case
def repo_state(c):
    """warnings about the repository: linked worktree, sub folder, many refs, odd config, a user commit and a step that fails or is cached"""
    c.repo({W: wf(job('a', 'git config --add al.k "v ${{ matrix.n }}"; git tag -f t; git stash list; git update-ref refs/al/x HEAD; test ! -f bad', '    strategy: {fail-fast: false, matrix: {n: [1, 2]}}\n')), 'a.txt': 'x\n', 'sub/x': '1\n'})
    c.sh('git config al.k old; git config --add al.k old2; printf "[al]\\n\\tbare\\n" >> .git/config; echo q > a.txt; git stash -q; git worktree add -q ../wt -b w')
    c.lci(*SH); c.sh('git tag -d t; git update-ref -d refs/al/x; git config --unset-all al.k "^v"'); c.lci('run', d=c.R + '/sub', tag='sub'); c.lci('run', tag='cached'); c.lci('run', d=c.d + '/wt', tag='worktree'); c.lci('run', d=c.d + '/wt', tag='worktree cached')
    c.write({'bad': ''}); c.sh('git add bad; git commit -qm bad; git tag -d t'); c.lci('run', tag='failed'); c.lci('run', '--failed', tag='--failed')


# ------------------------------------------------------------ actions that do not load
@case
def load_errors(c):
    """a local action with an error under --job, --failed, a matrix with fail-fast, a called workflow and a background step"""
    bad = {'.github/actions/b/action.yml': 'name: b\nruns:\n  using: composite\n  steps:\n    - {run: "echo hi"}\n', '.github/actions/n/action.yml': 'name: n\nruns:\n  using: composite\n  steps:\n    - {uses: ./.github/actions/b}\n'}
    st = lambda u, x='': f'    runs-on: ubuntu-latest\n    steps:\n{CO}      - {{uses: ./.github/actions/{u}{x}}}\n      - {{if: always(), run: "echo DIFF::after=${{{{ job.status }}}}"}}\n'
    c.repo({**bad, W: 'on: push\njobs:\n  a:\n' + st('b') + '  m:\n    strategy: {matrix: {n: [1, 2]}}\n' + st('n', ', continue-on-error: true') + '  g:\n' + st('b', ', background: true') + '  i:\n' + st('b', ', if: false') + '  d: {needs: [a, m], if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::d=${{ needs.a.result }} ${{ needs.m.result }}"}]}\n'})
    for a in (('run',), ('run', '--failed'), ('run', '--job', 'w.yml/i'), ISO, ('run', '--parallel', '3', '--no-cache')): c.lci(*a)


@case
def second_checkout_mix(c):
    """two checkouts with other inputs in the reused slot: path, clean false, ref, fetch-tags"""
    st = 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - run: echo l > left; echo m >> a.txt\n      - {uses: actions/checkout@v5, with: {clean: false, fetch-depth: 2}}\n      - run: echo "DIFF::1=$(ls | tr \'\\n\' \' \')$(cat a.txt | tr \'\\n\' \' \') $(git rev-list --count HEAD)"\n      - {uses: actions/checkout@v5, with: {fetch-depth: 0, fetch-tags: true}}\n      - run: |\n' + ''.join('          ' + l + '\n' for l in TREE.split('\n')) + '      - {uses: actions/checkout@v5, with: {path: sub/dir, ref: v1}}\n      - run: echo "DIFF::2=$(git -C sub/dir log --format=%s | tr \'\\n\' \' \')"\n'
    c.repo({W: st, 'a.txt': 'x\n'}); c.sh('git tag v1')
    for i in range(3): c.write({'a.txt': f'{i}\n'}); c.sh('git commit -qam n'); c.lci(*ISO)


@case
def nested_same_repo(c):
    """a step runs `lci status`, `lci plan` and `lci run --job` in the same repository (shared mode) while the run works"""
    c.repo({W: wf(job('a', '"$LCIBIN" status --local --json | jq -c "[.ok, .result.guard.code]" | sed "s/^/DIFF::s=/"; "$LCIBIN" plan --json | jq -c "[.ok, (.result.workflows|length)]" | sed "s/^/DIFF::p=/"; timeout 20 "$LCIBIN" run --no-cache --job w.yml/b --json | jq -c "[.ok, .result.summary.legs_passed]" | sed "s/^/DIFF::r=/"'), job('b', 'echo hi'))}); c.env['LCIBIN'] = c.bin
    c.lci(*SH); c.lci(*ISO); c.lci('status', '--local')


@case
def sockets_paths(c):
    """length of paths: a unix socket and a long file name in the workspace, RUNNER_TEMP and TMPDIR of an isolated leg"""
    c.repo({W: wf(job('a', 'for d in "$PWD" "$RUNNER_TEMP" "$TMPDIR"; do python3 -c "import socket,sys; s=socket.socket(socket.AF_UNIX); s.bind(sys.argv[1]+\'/app/run/service.sock\'); print(\'DIFF::ok\')" "$d" 2>&1 | tail -1 | grep -o "DIFF.*\\|too long" ; mkdir -p "$d/app/run"; done; echo "DIFF::extra=$(( $(echo "$PWD" | wc -c) - $(echo "$ALD" | wc -c) ))"'))}); c.env['ALD'] = c.d
    c.lci(*ISO); os.chmod(c.d + '/t', 0o700); c.lci(*ISO)


@case
def readonly_repo(c):
    """the work tree or .git is read-only for the user (only as a normal user a test; as root it must just work)"""
    c.repo({W: wf(job('a', TREE)), 'a.txt': 'x\n'}); c.sh('chmod -R a-w .git/refs .git/objects a.txt'); c.lci(*ISO); c.lci(*SH); c.sh('chmod -R u+w .git')


@case
def empty_values(c):
    """empty inputs and variables: with: values that become empty at run time"""
    c.repo({W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    env: {N: ""}\n    steps:\n      - {uses: actions/checkout@v5, with: {fetch-depth: "${{ env.N }}", path: "${{ env.N }}", ref: "${{ env.N }}", submodules: "${{ env.N }}", fetch-tags: "${{ env.N }}", token: "${{ env.N }}"}}\n      - {id: c, uses: actions/cache@v5, continue-on-error: true, with: {path: "${{ env.N }}", key: k}}\n      - {id: k, uses: actions/cache@v5, continue-on-error: true, with: {path: a, key: "${{ env.N }}"}}\n      - {id: u, uses: actions/upload-artifact@v5, continue-on-error: true, with: {path: "${{ env.N }}"}}\n      - {id: d, uses: actions/download-artifact@v5, continue-on-error: true, with: {name: "${{ env.N }}", path: "${{ env.N }}"}}\n      - run: |\n          echo "::add-matcher::"; echo "::add-mask::"; echo "" >> "$GITHUB_ENV"; echo "" >> "$GITHUB_PATH"; echo "A=" >> "$GITHUB_ENV"\n          echo "DIFF::r=${{ steps.c.outcome }} ${{ steps.k.outcome }} ${{ steps.u.outcome }} ${{ steps.d.outcome }} $(ls | tr \'\\n\' \' \')"\n', 'a.txt': 'x\n'})
    c.lci(*ISO); c.lci(*SH)


@case
def workflow_edit_cache(c):
    """leg cache: the action.yml, the matcher file, the called workflow or the callee input default changes between two runs"""
    c.repo({'.github/actions/x/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "echo DIFF::v=1"}\n', '.github/workflows/c.yml': 'on: {workflow_call: {inputs: {d: {type: string, default: one}}}}\njobs:\n  i: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::d=${{ inputs.d }}"}]}\n',
            W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - uses: ./.github/actions/x\n  c: {uses: ./.github/workflows/c.yml}\n'}); c.lci('run'); c.lci('run')
    c.sh("sed -i 's/v=1/v=2/' .github/actions/x/action.yml; sed -i 's/default: one/default: two/' .github/workflows/c.yml"); c.lci('run'); c.sh('git commit -qam e'); c.lci('run'); c.sh('git revert --no-edit HEAD'); c.lci('run')


# ------------------------------------------------------------ second list
@case
def dotfiles_repo(c):
    """a repository whose git folder is not in the work tree (git --git-dir=... --work-tree=... push with a pre-push hook)"""
    c.repo({W: wf(job('a', 'echo "DIFF::h=$(git rev-parse --abbrev-ref HEAD 2>&1 | cut -c1-40) $(git ls-files | wc -l)"')), 'a.txt': 'x\n'}, origin=c.d + '/o.git')
    c.sh(f'git init -q --bare ../o.git; mv .git ../g.git; git --git-dir=../g.git config core.worktree {c.R}'); h = c.d + '/g.git/hooks/pre-push'
    for m in (SH, ISO):
        c.write({'../g.git/hooks/pre-push': f'#!/bin/sh\n{c.bin} {" ".join(m)} --json > {c.d}/h.json\n'}); os.chmod(h, 0o755)
        o = c.sh(f'git --git-dir={c.d}/g.git --work-tree=. push origin main 2>&1 | tail -1; git --git-dir=../o.git log --oneline | wc -l'); r = json.load(open(c.d + '/h.json')); x = r.get('result') or {}
        c.note(m[-1], [r.get('ok'), r.get('error'), c.sh(f'grep -rhoE "^DIFF::.*" {x.get("log_dir") or "/none"} 2>/dev/null; true'), o]); c.sh('git --git-dir=../o.git update-ref -d refs/heads/main; true')


@case
def raw_then_zip(c):
    """an artifact name that was raw in the first run is a folder artifact in the next one (rerun, --failed, overwrite)"""
    up = lambda raw: '      - {uses: actions/upload-artifact@v7, with: ' + ('{path: r.txt, archive: false}' if raw else '{name: r.txt, path: "r.txt\\ns.txt", overwrite: true}') + '}\n'
    dn = CO + '      - {id: d, continue-on-error: true, uses: actions/download-artifact@v5, with: {name: r.txt, path: o}}\n      - run: echo "DIFF::o=${{ steps.d.outcome }} $(cd o; find . -type f | sort | tr "\\n" " ")"; test -f ok\n'
    f = lambda seq: 'on: push\njobs:\n  u:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo r > r.txt; echo s > s.txt\n' + ''.join(up(x) for x in seq) + '  d:\n    needs: u\n    runs-on: ubuntu-latest\n    steps:\n' + dn
    c.repo({W: f([1])}); c.lci('run'); c.lci('run', '--failed')
    for s in ([1, 0], [0]): c.write({W: f(s)}); c.sh('git commit -qam s'); c.lci('run'); c.lci('run', '--failed'); c.lci('run', '--rerun', 'last')


@case
def upgrade_artifacts(c):
    """artifacts, caches and runs of the other build are used by --failed and --rerun of this build"""
    from al_guess import BIN
    c.repo({F: 'actions_cache: persist\n', W: 'on: push\njobs:\n  u:\n    runs-on: ubuntu-latest\n    steps:\n      - run: mkdir a; echo 1 > a/1; echo r > r.txt; ln -s 1 a/l\n      - {uses: actions/upload-artifact@v7, with: {name: a, path: a}}\n      - {uses: actions/upload-artifact@v7, with: {path: r.txt, archive: false}}\n      - {id: c, uses: actions/cache@v5, with: {key: k1, path: a}}\n      - run: echo "DIFF::c=${{ steps.c.outputs.cache-hit }}"\n  d:\n    needs: u\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - {id: d, uses: actions/download-artifact@v8, with: {path: o}}\n      - run: echo "DIFF::o=$(cd o; find . | sort | tr "\\n" " ")"; test -f ok\n'})
    me = c.bin; other = BIN['old' if c.build == 'new' else 'new']; c.bin = other; c.lci('run', tag='x first'); c.bin = me
    c.lci('run', '--failed'); c.lci('run', '--rerun', 'last'); c.lci('run', '--no-cache'); c.write({'ok': ''}); c.sh('git add ok; git commit -qm ok'); c.lci('run'); c.lci('cache', 'info'); c.facts.pop('x first')


@case
def special_upload(c):
    """upload and cache of folders with a socket, a named pipe, a broken link and an unreadable file"""
    mk = 'mkdir -p a/b; echo 1 > a/1; mkfifo a/p; python3 -c "import socket; socket.socket(socket.AF_UNIX).bind(\'a/s\')"; ln -s none a/x; ln -s ../a a/loop; echo 2 > a/b/2; ln -s b a/lb'
    up = lambda p, v: f'      - {{id: u{v}, uses: actions/upload-artifact@v{v}, continue-on-error: true, with: {{name: n{v}, path: "{p}", include-hidden-files: true}}}}\n'
    c.repo({W: wf(f'  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: {json.dumps(mk)}\n' + up('a', 4) + up('a/**', 5) + up('a/*', 7) + '      - {id: c, uses: actions/cache/save@v5, continue-on-error: true, with: {path: a, key: k}}\n      - {uses: actions/download-artifact@v5, with: {path: o}}\n      - run: echo "DIFF::u=${{ steps.u4.outcome }} ${{ steps.u5.outcome }} ${{ steps.u7.outcome }} ${{ steps.c.outcome }} $(find o | sort | tr "\\n" " ")"\n')}); c.lci(*ISO); c.lci(*SH)


CFG = ['core.fsmonitor true', 'core.untrackedCache true', 'index.skipHash true', 'core.splitIndex true', 'fetch.prune true', 'fetch.pruneTags true', 'core.autocrlf true', 'core.eol crlf', 'core.fileMode false', 'core.symlinks false', 'status.showUntrackedFiles no', 'transfer.fsckObjects true',
       'fetch.writeCommitGraph true', 'fetch.recurseSubmodules true', 'init.defaultObjectFormat sha256', 'core.quotePath false', 'core.ignoreCase true', 'core.checkStat minimal', 'core.trustctime false', 'log.showSignature true', 'color.ui always', 'versionsort.suffix -rc', 'core.sparseCheckout true',
       'push.followTags true', 'gc.auto 1', 'maintenance.strategy incremental', 'checkout.defaultRemote origin', 'diff.external false', 'core.hooksPath ~/hk', 'init.templateDir ~/tpl', 'core.excludesFile ~/ex', 'core.attributesFile ~/at', 'extensions.partialClone origin', 'safe.bareRepository explicit', 'core.preloadIndex false',
       'url.https://none.invalid/.insteadOf https://github.com/', 'submodule.recurse true', 'fetch.unpackLimit 1', 'fetch.output compact', 'core.abbrev 4', 'tag.sort -creatordate', 'branch.sort -committerdate', 'core.pager cat', 'feature.experimental true', 'pack.useSparse false', 'index.threads 1']
@case
def git_configs(c):
    """46 settings of the user in ~/.gitconfig, one at a time: two isolated runs in one slot and a shared run"""
    c.repo({W: wf(job('a', TREE + '\ngit tag -l | tr "\\n" " " | sed "s/^/DIFF::t=/"', co=CO0)), 'a.txt': 'x\n', 'd/b.txt': 'y\n'}); c.sh('git tag v1; git switch -qc rel/1; git switch -q main')
    base = open(c.d + '/home/.gitconfig').read(); c.write({'home/hk/post-checkout': '#!/bin/sh\necho hooked > hooked\n', 'home/tpl/hooks/post-checkout': '#!/bin/sh\necho tpl > tpl\n', 'home/ex': 'left\n', 'home/at': '*.txt text eol=crlf\n'}, c.d); os.chmod(c.d + '/home/hk/post-checkout', 0o755); os.chmod(c.d + '/home/tpl/hooks/post-checkout', 0o755)
    for i, x in enumerate(CFG):
        k, v = x.split(' ', 1); open(c.d + '/home/.gitconfig', 'w').write(base); c.sh(f"git config --global '{k}' '{v}'"); c.write({'a.txt': f'x{i}\n'}); c.sh('git commit -qam x', ok=False); c.lci(*ISO, tag=x + ' iso'); c.lci(*SH, tag=x + ' shared')


@case
def user_edits_home(c):
    """the user changes ~/.gitconfig after a killed run, or while a run works: the change of the user stays"""
    c.repo({W: HOMEWF}); c.lci(*SH)
    killrun(c, signal.SIGKILL); c.sh('git config --global alias.mine status; echo user > ~/.gemrc'); c.lci(*SH); c.note('after kill', c.sh('git config --global alias.mine; git config --global al.step | wc -l; cat ~/.gemrc; true')); c.sh('git config --global --unset alias.mine; rm -f ~/.gemrc')
    c.note('state', homestate(c)); p = c.popen([*SH, '--json'], env={'W': '3'}); time.sleep(1.5); c.sh('git config --global alias.two status'); c.lci(p=p, tag='edit in the run'); c.note('in the run', c.sh('git config --global alias.two; true'))


@case
def ctrl_z(c):
    """a run is stopped with Ctrl-Z (SIGSTOP); another run of another repository in the same home goes on"""
    c.repo({W: HOMEWF}); c.sh('cp -r . ../r2; touch ~/in; rm ~/in'); p = c.popen([*SH, '--json'], env={'W': '4'}); time.sleep(1.2); os.killpg(p.pid, signal.SIGSTOP); t = time.time()
    try: c.lci(*SH, d=c.d + '/r2', tag='other', t=60); c.note('waited', time.time() - t > 15)
    finally: os.killpg(p.pid, signal.SIGCONT)
    c.lci(p=p, tag='stopped one'); c.note('end', homestate(c))


@case
def small_limits(c):
    """64 open files, 8 MB files at most, closed stdin, and a full or read-only file system for the temp folder or the user cache"""
    c.repo({W: wf(job('a', TREE + '\ngit config --global a.b c'), job('b', 'echo "DIFF::ok"', co='')), 'a.txt': 'x\n', **{f'd{i}/f': 'x' for i in range(200)}}); c.sh('git config --global x.y z')
    sh = lambda pre: _s.Popen(['bash', '-c', pre + '; exec "$0" "$@"', c.bin, *ISO, '--json'], cwd=c.R, env=c.env, stdin=_s.DEVNULL, stdout=_s.PIPE, stderr=_s.PIPE, text=True, start_new_session=True)
    c.lci(p=sh('ulimit -n 64'), tag='n64'); c.lci(p=sh('ulimit -f 8000'), tag='f'); c.lci(p=sh('exec <&-'), tag='stdin closed')
    ns = lambda m: _s.Popen(['unshare', '-m', '--propagation', 'private', 'bash', '-c', m + ' || exit 9; exec "$0" "$@"', c.bin, *ISO, '--json'], cwd=c.R, env=c.env, stdin=_s.DEVNULL, stdout=_s.PIPE, stderr=_s.PIPE, text=True, start_new_session=True)
    c.lci(p=ns(f'mount -t tmpfs -o size=300k none {c.d}/t'), tag='temp full'); c.sh('mkdir -p ~/.cache')
    c.lci(p=ns(f'mount -t tmpfs -o size=8k none {c.d}/home/.cache'), tag='cache full'); c.lci(p=ns(f'mount --bind {c.d}/home/.cache {c.d}/home/.cache; mount -o remount,bind,ro {c.d}/home/.cache'), tag='cache read-only')
    c.lci(p=ns(f'mount --bind {c.d}/home {c.d}/home; mount -o remount,bind,ro {c.d}/home'), tag='home read-only'); c.lci(p=ns(f'mount --bind {c.R} {c.R}; mount -o remount,bind,ro {c.R}; cd {c.R}'), tag='repo read-only'); c.note('h', homestate(c))


@case
def uploads_500(c):
    """a matrix of two legs with 260 uploads each through a composite action (500 at most for each job)"""
    act = 'name: u\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: echo 1 > f}\n' + ''.join(f'    - {{uses: actions/upload-artifact@v5, with: {{name: "a${{{{ matrix.n }}}}-{i}", path: f}}}}\n' for i in range(260))
    c.repo({'.github/actions/u/action.yml': act, W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    strategy: {matrix: {n: [1, 2]}}\n    steps:\n' + CO + '      - uses: ./.github/actions/u\n  d: {needs: a, runs-on: ubuntu-latest, steps: [{uses: actions/download-artifact@v5, with: {path: o}}, {run: \'echo "DIFF::n=$(ls o | wc -l)"\'}]}\n'}); c.lci(*ISO, '--parallel', '2', t=170)


@case
def huge_line(c):
    """a line of 60 MB, a line of 3 MB with a secret at each cut, 200000 short lines on two streams"""
    c.repo({W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    env: {S: "${{ secrets.S1 }}"}\n    steps:\n      - run: head -c 60000000 /dev/zero | tr "\\0" z; echo\n      - run: python3 -c "import os,sys; s=os.environ[\'S\']; sys.stdout.write((\'y\'*32761+s)*90)"\n      - run: for i in $(seq 100000); do echo "o$i"; echo "e$i" >&2; done\n      - run: echo "DIFF::end"\n'}); c.lci(*ISO, '--secret', 'S1', env={'S1': 'dummy-s3cr3t-value'}, t=150)
    c.note('logs', [[n[:20], len(x), x.count('dummy'), x.count('***'), x.count('\n')] for _, _, n, x in c.raw])


@case
def two_streams_end(c):
    """a step that leaves a background process with the output open, and a step that is cut by its time limit"""
    c.repo({W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: (sleep 3; echo late) & echo "DIFF::a"\n      - {timeout-minutes: 0.03, continue-on-error: true, run: "echo DIFF::b; trap \'echo DIFF::term\' TERM INT; sleep 20 & wait; echo DIFF::after"}\n      - {id: g, uses: ./x, continue-on-error: true}\n      - run: echo "DIFF::c=${{ steps.g.outcome }}"\n'}); c.lci(*SH); c.lci(*ISO)


@case
def prepush_again(c):
    """a step pushes in another repository whose pre-push hook runs lci (LCI_RUN_ID is set), and lci started from a shell of a step"""
    c.repo({W: wf(job('a', 'cd "$RUNNER_TEMP"; rm -rf q q.git; git init -q --bare q.git; git init -q -b main q; cd q; git remote add origin "$RUNNER_TEMP/q.git"; mkdir -p .github/workflows; printf "on: push\\njobs:\\n  x: {runs-on: ubuntu-latest, steps: [{run: \'false\'}]}\\n" > .github/workflows/x.yml; git add .; git commit -qm q; "$LCIBIN" hook install > /dev/null 2>&1; echo "DIFF::hook=$? $(ls .git/hooks | grep -vc sample)"; git push -q origin main > o 2>&1; echo "DIFF::push=$? $(tail -1 o | cut -c1-80)"', co=''))}); c.env['LCIBIN'] = c.bin; c.lci(*SH); c.lci(*ISO)


@case
def branch_names(c):
    """fetch-depth 0 with branches that differ in case, contain odd characters, or are gone on origin"""
    c.repo({W: wf(job('a', 'echo "DIFF::b=$(git branch -r --format="%(refname)" | LC_ALL=C sort | tr "\\n" " ") $(git symbolic-ref HEAD)"; git log --oneline origin/main | wc -l', co=CO0)), 'a.txt': 'x\n'})
    for b in ('Fix', 'fix', 'a+b', 'ä', 'x@y', "q'uote", 'pct%41', 'HEAD', 'refs/heads/z', 'long/' + 'n' * 200, '-dash'): c.sh('git update-ref --stdin', ok=False) if False else c.sh(f'''git update-ref "refs/remotes/origin/{b}" HEAD''', ok=False)
    c.sh('git update-ref refs/remotes/origin/main HEAD; git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/gone', ok=False); c.lci(*ISO); c.sh('git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main'); c.lci(*ISO); c.sh('git update-ref -d refs/remotes/origin/fix; git switch -qc feat; git commit -q --allow-empty -m f'); c.lci(*ISO); c.sh('git remote rename origin up'); c.lci(*ISO)


@case
def alternates_partial(c):
    """clones with --shared, --reference, --filter=blob:none, a grafted history, a linked worktree and a submodule folder as the repository"""
    c.repo({W: wf(job('a', TREE + '\necho "DIFF::n=$(git rev-list --count HEAD) $(git describe --tags 2>&1 | cut -c1-30)"', co=CO0), job('b', TREE)), 'a.txt': 'x\n'}); c.sh('git tag v1; git commit -q --allow-empty -m two; git config uploadpack.allowFilter true; git config uploadpack.allowAnySHA1InWant true')
    for n, a in (('shared', '--shared .'), ('reference', '--reference . .'), ('blobless', '--filter=blob:none "file://$PWD"'), ('treeless', '--filter=tree:0 "file://$PWD"'), ('single', '--single-branch --no-tags "file://$PWD"')):
        c.sh(f'git clone -q {a} ../{n}; git -C ../{n} remote set-url origin https://github.com/example/al.git'); c.lci(*ISO, d=f'{c.d}/{n}', tag=n); c.lci(*ISO, d=f'{c.d}/{n}', tag=n + ' 2')
    c.sh('git worktree add -q ../lwt -b lw'); c.lci(*ISO, d=c.d + '/lwt', tag='worktree'); c.lci(*SH, d=c.d + '/lwt', tag='worktree shared')
    c.sh('git replace --graft HEAD'); c.lci(*ISO, tag='graft')


@case
def cfg_modes(c):
    """.lci.yml with isolate, reuse, actions_cache persist and tasks beside the new slot times: three runs with an edit between them"""
    c.repo({F: 'isolate: true\nreuse: [npm-ci, npm-ci-snapshot, duplicate-legs]\nactions_cache: persist\n', '.gitignore': 'build/\nnode_modules/\n', 'package.json': '{"name":"a","version":"1.0.0","scripts":{"b":"mkdir -p build; cp a.js build/; date +%s%N > build/t"}}\n', 'package-lock.json': '{"name":"a","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"a","version":"1.0.0"}}}\n', 'a.js': '1\n',
            W: wf(job('a', 'test -d build && echo "DIFF::kept=$(ls build | tr "\\n" " ")"; npm ci > /dev/null 2>&1; npm run -s b; [ build/a.js -nt a.js ] && echo "DIFF::newer"; echo "DIFF::a=$(cat build/a.js)"', co=CO + '      - {id: c, uses: actions/cache@v5, with: {path: build, key: "k-${{ hashFiles(\'a.js\') }}", restore-keys: k-}}\n      - run: echo "DIFF::hit=${{ steps.c.outputs.cache-hit }}"\n'))})
    for i in range(4):
        c.lci('run'); c.lci('run', '--no-cache')
        if i % 2: c.write({'a.js': f'{i}e\n'}); c.sh('git commit -qam e')


@case
def config_token(c):
    """a step changes a git setting of the repository that holds a token of the user (remote URL, extraheader): the warning must not show it"""
    c.repo({W: wf(job('a', 'git remote set-url origin https://github.com/example/other.git; git config --unset-all http.https://github.com/.extraheader; git config url.x.insteadOf y'))}, origin='https://dev:dummytoken0123456789@github.com/example/al.git')
    c.sh('git config http.https://github.com/.extraheader "AUTHORIZATION: basic ZHVtbXl0b2tlbjAxMjM0NTY3ODk="'); r = c.lci(*SH); t = json.dumps(r); ld = r.get('log_dir') or '/none'
    c.note('seen', ['dummytoken0123' in t, 'ZHVtbXl0b2tlb' in t, c.sh(f'grep -rlE "dummytoken0123|ZHVtbXl0b2tlb" {ld} .git/lci 2>/dev/null | sed "s,.*/,," | sort -u; true')])


OLD = '''echo "DIFF::%s=$(find . -name .git -prune -o -mmin +5 -printf '%%P%%y ' | tr '\\n' ' ' | LC_ALL=C sort)"'''
AGE = 'find . -name .git -prune -o -exec touch -h -d "3 hours ago" {} +'
@case
def old_times(c):
    """which files and folders keep the times of the last run in the slot: submodule, sparse, links, folders, path:, clean: false, untracked in reuse"""
    c.sh('git init -q -b main ../sub; cd ../sub; mkdir n; echo s > s; echo t > n/t; git add .; git commit -qm s')
    co = lambda x: '      - {uses: actions/checkout@v5, with: {' + x + '}}\n'; r = lambda x: '      - run: ' + json.dumps(x) + '\n'
    J = {'plain': '', 'sub': 'submodules: true', 'path': 'path: p/q', 'full': 'fetch-depth: 0', 'sparse': 'sparse-checkout: d', 'cone': 'sparse-checkout: "d\\n/a.txt", sparse-checkout-cone-mode: false', 'noclean': 'clean: false', 'token': 'persist-credentials: false', 'lfs': 'lfs: true'}
    c.repo({W: 'on: push\njobs:\n' + ''.join(f'  {k}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n' + co(v) + r(OLD % k) + r(AGE) for k, v in J.items()), 'a.txt': 'x\n', 'd/b.txt': 'y\n', 'd/e/f.txt': 'z\n', 'r.sh': '#!/bin/sh\n'})
    c.sh(f'git submodule add -q {c.d}/sub sm; ln -s a.txt ln; ln -s d dl; chmod +x r.sh; git add -A; git commit -qm m')
    for i in range(3):
        c.lci(*ISO)
        if i: c.write({'d/b.txt': f'{i}\n', 'un.txt': 'u\n'}); c.sh('git commit -qam e') if i == 2 else None
    c.lci(*ISO); c.lci('run', '--no-cache', '--isolate', '--job', 'w.yml/plain')


@case
def docker_legs(c):
    """containers with another user, a service, a docker action and docker run -v in the private folder of the isolated legs"""
    c.env['LCI_DOCKER'] = '1'
    act = {'.github/actions/d/Dockerfile': 'FROM alpine:3.20\nUSER 1001\nENTRYPOINT ["sh","-c","echo DIFF::act=$(id -u) $(ls | wc -l) $(cat a.txt) $(ls $GITHUB_EVENT_PATH | wc -l); echo o=1 >> $GITHUB_OUTPUT || echo DIFF::noout"]\n', '.github/actions/d/action.yml': 'name: d\nruns: {using: docker, image: Dockerfile}\n'}
    c.repo({**act, 'a.txt': 'x\n', W: 'on: push\njobs:\n  c:\n    runs-on: ubuntu-latest\n    timeout-minutes: 4\n    container: {image: "alpine:3.20", options: --user 1001}\n    steps:\n' + CO + '      - run: echo "DIFF::c=$(id -u) $(cat a.txt) $(ls -ld . | cut -c1-10) $(touch new 2>&1 | tail -1) $HOME"\n        shell: sh\n  a:\n    runs-on: ubuntu-latest\n    timeout-minutes: 4\n    steps:\n' + CO + '      - {id: d, uses: ./.github/actions/d, continue-on-error: true}\n      - run: echo "DIFF::d=${{ steps.d.outcome }} ${{ steps.d.outputs.o }}"; docker run --rm --user 1001 -v "$PWD:/w" -v "$RUNNER_TEMP:/t" alpine:3.20 sh -c "cat /w/a.txt; ls /t | wc -l; ls -ld /w" | tr "\\n" " " | cut -c1-20 | sed "s/^/DIFF::r=/"\n'}); c.lci(*ISO); c.lci(*SH)


@case
def two_versions(c):
    """the two builds run at the same time in one repository and one home (an upgrade while a watch works)"""
    from al_guess import BIN
    c.repo({W: HOMEWF.replace("jobs:\n", "jobs:\n" + job('c', TREE + '; sleep 1'))}); c.note('0', homestate(c)); me = c.bin; o = BIN['old' if c.build == 'new' else 'new']
    for m in (SH, ISO):
        c.bin = o; p = c.popen([*m, '--json'], env={'W': '2'}); time.sleep(.5); c.bin = me; c.lci(*m, env={'W': '0.2'}, tag='short ' + m[-1]); c.lci(p=p, tag='long ' + m[-1]); c.note('end ' + m[-1], homestate(c))


@case
def old_git(c):
    """git 2.25.1 of Ubuntu 20.04 (AL_GIT = a folder with that git) with each kind of checkout, cache, status and tags"""
    c.env['PATH'] = os.environ['AL_GIT'] + ':' + c.env['PATH']; c.sh('git init -q ../sub; cd ../sub; echo s > s; git add .; git commit -qm s')
    J = {'plain': 'fetch-depth: 1', 'two': 'fetch-depth: 2', 'full': 'fetch-depth: 0', 'tags': 'fetch-tags: true', 'sub': 'submodules: true', 'sparse': 'sparse-checkout: d', 'path': 'path: p', 'token': 'persist-credentials: false', 'filter': 'filter: "blob:none"'}
    c.repo({W: 'on: push\njobs:\n' + ''.join(f'  {k}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n      - {{uses: actions/checkout@v5, with: {{{v}}}}}\n      - run: echo "DIFF::{k}=$(git --version | cut -c1-16) $(git status --porcelain 2>&1 | head -3) $(git rev-list --count HEAD 2>&1 | head -1) $(git tag 2>&1 | head -2)"\n' for k, v in J.items()), 'a.txt': 'x\n', 'd/b': '1\n'}, init='git init -q; git checkout -q -b main')
    c.sh(f'git submodule add -q {c.d}/sub sm; git commit -qm sm; git tag v1'); c.lci(*ISO); c.write({'a.txt': 'dirty\n'}); c.lci(*ISO); c.lci(*SH); c.lci('run', '--hosted'); c.lci('status', '--local'); c.lci('run'); c.lci('run')


@case
def user_umask(c):
    """the user has umask 077, 027 or 002: modes in the slot (first and second run), of artifacts, cache files and the tool folders"""
    m = '''echo "DIFF::m=$(umask) $(stat -c '%n %a' . a.txt r.sh d d/b.txt "$RUNNER_TEMP" "$GITHUB_OUTPUT" "$HOME" 2>&1 | sed 's,/[^ ]*/,,g' | tr '\\n' ' ')"\necho "DIFF::st=$(git status --porcelain | wc -l)"\nmkdir -p u; echo 1 > u/f; chmod 600 a.txt'''
    c.repo({W: 'on: push\njobs:\n' + job('a', m) + '      - {uses: actions/upload-artifact@v5, with: {name: u, path: u}}\n      - {uses: actions/cache/save@v5, with: {path: u, key: "k-${{ github.run_id }}"}}\n' + job('b', m, '    needs: a\n') + '      - {uses: actions/download-artifact@v5, with: {name: u, path: o}}\n      - {uses: actions/cache/restore@v5, with: {path: u, key: "k-${{ github.run_id }}"}}\n      - run: echo "DIFF::o=$(stat -c %a o o/f u u/f | tr "\\n" " ")"\n', 'a.txt': 'x\n', 'r.sh': '#!/bin/sh\n', 'd/b.txt': 'y\n'}); c.sh('chmod +x r.sh; git commit -qam x')
    for u in ('077', '027', '002', '022'):
        for i in (1, 2): c.lci(*ISO, tag=f'{u} {i}', env={'AL_UMASK': u})
        c.lci(*SH, tag=u + ' shared', env={'AL_UMASK': u})


@case
def odd_origin(c):
    """the remote is not called origin, there are two remotes, pushDefault, a branch with its own remote, or an ssh URL that asks a question"""
    c.repo({W: wf(job('a', 'echo "DIFF::t=$(git tag | wc -l) $(git remote) $(git remote get-url origin) $GITHUB_REPOSITORY"', co=CO0)), 'a.txt': 'x\n'}, origin='https://github.com/example/al.git'); c.sh(f'git init -q --bare ../o.git; git tag v1; git remote rename origin up; git remote add fork {c.d}/o.git')
    c.lci(*ISO); c.sh('git config remote.pushDefault fork'); c.lci(*ISO); c.lci(*SH); c.sh('git config --unset remote.pushDefault; git config branch.main.remote fork; git config branch.main.merge refs/heads/main'); c.lci(*ISO)
    c.sh('git remote add origin git@none.invalid:example/al.git; git config core.sshCommand "sh -c \'read x < /dev/tty; exit 1\'"'); t = time.time(); c.lci(*ISO); c.note('long', time.time() - t > 30)


@case
def cancel_reruns(c):
    """SIGINT in each phase (checkout, step, upload, post), then --failed, --rerun last and a plain run"""
    c.repo({W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - run: mkdir -p b; for i in $(seq 4000); do echo $i > b/$i; done; touch ~/in; sleep ${W:-0}; echo "DIFF::a=$(cat a.txt)"\n      - {uses: actions/upload-artifact@v5, with: {name: b, path: b}}\n      - {uses: actions/cache@v5, with: {path: b, key: k1}}\n  z:\n    needs: a\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - {uses: actions/download-artifact@v5, with: {name: b, path: o}}\n      - run: echo "DIFF::n=$(ls o | wc -l) $(ls | tr "\\n" " ")"\n', 'a.txt': 'x\n'})
    for i, (w, d) in enumerate((('0', 0), ('5', .1), ('0', .15), ('0', .3), ('0', .5))):
        for mode in ('--isolate', '--isolate=false'): c.sh('rm -rf b o; true'); killrun(c, signal.SIGINT, args=('run', mode), wait=w, after=d); c.lci('run', mode, '--failed', tag=f'{i}{mode} failed'); c.lci('run', mode, tag=f'{i}{mode} run'); c.write({'a.txt': f'{i}{mode}\n'}); c.sh('rm -rf b o; git commit -qam n')
    for k, f in c.facts.items():
        if 'failed' in k and isinstance(f, dict): c.facts[k] = f.get('exit')


@case
def checkout_states(c):
    """checkouts with fetch-depth 0, fetch-tags and ref: for tags (also annotated and nested), pull_request, a detached HEAD, a conflict of branch names, an unpushed branch, in new and reused slots"""
    J = {'full': 'fetch-depth: 0', 'full4': 'fetch-depth: 0', 'fulltags': 'fetch-depth: 0, fetch-tags: true', 'tags': 'fetch-tags: true', 'ref': 'fetch-depth: 0, ref: "${{ github.ref }}"', 'sha': 'fetch-depth: 0, ref: "${{ github.sha }}"', 'name': 'ref: "${{ github.head_ref || github.ref_name }}", fetch-depth: 0', 'two': 'fetch-depth: 2', 'filter': 'fetch-depth: 0, filter: "tree:0"', 'sub': 'fetch-depth: 0, sparse-checkout: d'}
    v = {'full4': 'v4', 'tags': 'v7'}
    p = '''echo "DIFF::%s=$(git symbolic-ref -q HEAD || git rev-parse --short HEAD) $(git rev-list --count HEAD) $(git for-each-ref --format='%%(refname):%%(objecttype)' | tr '\\n' ' ')"\necho "DIFF::%s=$(git describe --tags --always) $(git log --oneline --decorate=full -2 | tr '\\n' '|')"'''
    c.repo({W: 'on:\n  push:\n  pull_request:\njobs:\n' + ''.join(f'  {k}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n      - {{uses: actions/checkout@{v.get(k, "v5")}, with: {{{x}}}}}\n      - run: |\n' + ''.join('          ' + l + '\n' for l in (p % (k, k + '2')).split('\n')) for k, x in J.items()), 'a.txt': 'x\n', 'd/b': '1\n'})
    c.sh('git tag l1; git commit -q --allow-empty -m two; git tag -a -m a a1; git tag -a -m n n1 a1; git update-ref refs/remotes/origin/main HEAD; git update-ref refs/remotes/origin/rel/1 HEAD~1; git commit -q --allow-empty -m three; git tag -a -m b a2'); R = lambda t, *a: (c.lci(*ISO, *a, tag=t), c.lci(*ISO, *a, tag=t + ' again'))
    R('push'); R('tag a2', '--tag', 'a2'); R('tag l1', '--tag', 'l1'); R('tag n1', '--tag', 'n1'); c.sh('git switch -qc rel'); R('conflict'); R('pr', '--event', 'pull_request'); c.sh('git switch -qc rel/1/x', ok=False); c.sh('git switch -q --detach main~1'); R('detached'); c.sh('git switch -q main; git pack-refs --all; git gc -q'); R('packed'); c.lci('run', '--hosted', tag='hosted')


@case
def journal_modes(c):
    """a killed run: modes of the copies of files that can hold credentials (~/.npmrc, ~/.docker/config.json, ~/.netrc), and of the files that the next run puts back"""
    c.repo({W: wf(job('a', 'for f in .npmrc .netrc .docker/config.json .m2/settings.xml .cargo/config.toml .config/git/config; do mkdir -p ~/$(dirname $f); echo step >> ~/$f; done; touch ~/in; sleep ${W:-0}', co=''))})
    c.sh('cd ~; mkdir -p .docker .m2 .config/git; for f in .npmrc .netrc .docker/config.json .m2/settings.xml; do echo user > $f; chmod 600 $f; done; chmod 640 .netrc; ln .npmrc npm-hard')
    st = lambda: c.sh('cd ~; stat -c "%n %a %s %h" .npmrc .netrc .docker .docker/config.json .m2/settings.xml .config/git npm-hard 2>&1 | tr "\\n" ";"')
    c.note('0', st()); killrun(c, signal.SIGKILL); c.note('copies', c.sh('find ~/.cache/lci/home -printf "%m %y\\n" 2>/dev/null | sort | uniq -c')); c.lci(*SH); c.note('1', st()); c.note('left', c.sh('find ~/.cache/lci/home -type f -printf "%m %f\\n" 2>/dev/null | sed "s/[0-9a-f]\\{8,\\}//g"; true'))


@case
def silent_net(c):
    """the network takes connections and never answers (or refuses): tag check, Ctrl-C while lci waits for it, a cached run"""
    import socket
    c.repo({W: wf(job('a', 'touch ~/in; echo "DIFF::t=$(git tag | wc -l)"', co=CO0)), 'a.txt': 'x\n'}); c.sh('git tag v1'); s = socket.create_server(('127.0.0.1', 0)); s.listen(50)
    for n, u in (('silent', f'http://127.0.0.1:{s.getsockname()[1]}'), ('refused', 'http://127.0.0.1:9')):
        e = {k: u for k in ('HTTPS_PROXY', 'https_proxy', 'HTTP_PROXY', 'http_proxy', 'ALL_PROXY', 'all_proxy')}
        for a in (ISO, ('run',), ('run',)):
            t = time.time(); c.lci(*a, tag=f'{n} {" ".join(a)} {len(c.facts)}', env=e); c.note(f'{n} {a} {len(c.facts)}', time.time() - t < 12)
        t = time.time(); rc = killrun(c, signal.SIGINT, args=ISO, env=e, after=.8); c.note(n + ' int', [rc if n == 'silent' and c.build == 'new' else 'any', time.time() - t < 6])
        c.sh('git commit -q --allow-empty -m n'); c.note('left ' + n, c.sh('ps -eo args | grep -c "[l]s-remote.*--tags.*origin"; true'))


@case
def home_kinds(c):
    """files of the home folder that are a named pipe, a folder, a broken link, a link to a missing folder, empty or 3 MB; a step changes them, also with a kill"""
    kinds = {'fifo': 'mkfifo', 'dir': 'mkdir', 'dangling': 'ln -s /nonexistent/x', 'empty': ':>', 'big': 'head -c 3000000 /dev/zero >'}
    c.repo({W: wf(job('a', 'touch ~/in; for f in .npmrc .netrc .gemrc; do rm -rf ~/$f; echo step > ~/$f; done; sleep ${W:-0}; echo "DIFF::ok"', co=''))})
    st = lambda: c.sh('cd ~; stat -c "%N %F %a %s" .npmrc .netrc .gemrc 2>&1 | tr "\\n" ";"')
    for k, m in kinds.items():
        c.sh('cd ~; rm -rf .npmrc .netrc .gemrc; for f in .npmrc .netrc .gemrc; do ' + m + ' $f; done'); a = st(); c.lci(*SH, tag=k, t=25); c.note(k + ' kept', [a == st(), st() if a != st() else ''])
        killrun(c, signal.SIGKILL, after=.8); c.lci('run', '--no-cache', '--job', 'w.yml/a', tag=k + ' after kill', t=25); c.note(k + ' kept 2', [a == st(), st() if a != st() else ''])


@case
def upgrade_names(c):
    """a run of the other build with called matrix legs, control steps and a failed leg; then --failed, --rerun, logs and the cache with this build"""
    from al_guess import BIN
    cal = 'on: workflow_call\njobs:\n  t:\n    strategy: {fail-fast: false, matrix: {k: [a, b]}}\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - {id: s, background: true, run: "echo o=1 >> $GITHUB_OUTPUT"}\n      - {wait: s}\n      - run: echo "DIFF::k=${{ matrix.k }} ${{ steps.s.outputs.o }}"; test ${{ matrix.k }} = a -o -f ok\n'
    c.repo({W: 'on: push\njobs:\n  call: {uses: ./.github/workflows/c.yml}\n  m:\n    strategy: {matrix: {k: [a, b]}}\n    uses: ./.github/workflows/c.yml\n  z: {needs: [call, m], if: always(), runs-on: ubuntu-latest, steps: [{run: \'echo "DIFF::z=${{ needs.call.result }} ${{ needs.m.result }}"\'}]}\n', '.github/workflows/c.yml': cal})
    me = c.bin; c.bin = BIN['old' if c.build == 'new' else 'new']; c.lci('run', tag='x'); c.facts.pop('x'); c.bin = me
    c.note('logs', c.sh(f'{c.bin} logs 2>&1 | grep -c DIFF; true')); c.lci('run', '--failed'); c.lci('run', '--rerun', 'last'); c.lci('run'); c.write({'ok': ''}); c.sh('git add ok; git commit -qm ok'); c.lci('run', '--failed'); c.lci('run'); c.lci('run'); c.lci('status', '--local')
    for k, f in c.facts.items():
        if isinstance(f, dict):
            for q in [q for q in f if '|' in q]: f[q] = [f[q][0], f[q][1], f[q][3]]


@case
def kill_beside(c):
    """three repositories at once in one home: the first run is killed, the second goes on, a third one starts"""
    c.repo({W: HOMEWF}); c.sh('cp -r . ../r2; cp -r . ../r3'); c.note('0', homestate(c)); p = c.popen([*SH, '--json'], env={'W': '9'}); time.sleep(1.2); q = c.popen([*SH, '--json'], d=c.d + '/r2', env={'W': '3'}); time.sleep(1.2); p.kill(); p.communicate()
    c.lci(*SH, d=c.d + '/r3', tag='third'); c.lci(p=q, tag='second'); c.note('end', homestate(c)); c.lci(*SH); c.note('later', homestate(c))


@case
def git_env(c):
    """GIT_ variables of the user's shell: trace output on stderr, literal or caseless pathspecs, index version, no optional locks, a flush, a namespace, GIT_CONFIG_GLOBAL, GIT_CONFIG_COUNT, and a git that prints a warning"""
    E = {'trace': {'GIT_TRACE': '1'}, 'trace setup': {'GIT_TRACE_SETUP': '1', 'GIT_TRACE_PERFORMANCE': '1'}, 'trace2': {'GIT_TRACE2': '1'}, 'literal': {'GIT_LITERAL_PATHSPECS': '1'}, 'icase': {'GIT_ICASE_PATHSPECS': '1'}, 'noglob': {'GIT_NOGLOB_PATHSPECS': '1'}, 'index4': {'GIT_INDEX_VERSION': '4'}, 'locks': {'GIT_OPTIONAL_LOCKS': '0'}, 'flush': {'GIT_FLUSH': '1'},
         'global': {'GIT_CONFIG_GLOBAL': c.d + '/gc'}, 'count': {'GIT_CONFIG_COUNT': '2', 'GIT_CONFIG_KEY_0': 'core.quotePath', 'GIT_CONFIG_VALUE_0': 'false', 'GIT_CONFIG_KEY_1': 'core.abbrev', 'GIT_CONFIG_VALUE_1': '5'}, 'ceiling': {'GIT_CEILING_DIRECTORIES': c.d}, 'warn': {'PATH': c.d + '/wb:' + c.env['PATH']}, 'pager': {'GIT_PAGER': 'false', 'PAGER': 'false'}, 'editor': {'GIT_EDITOR': 'false', 'GIT_SEQUENCE_EDITOR': 'false'}, 'attr': {'GIT_ATTR_NOSYSTEM': '1', 'GIT_NO_REPLACE_OBJECTS': '1'}, 'hash': {'GIT_DEFAULT_HASH': 'sha1'}, 'grafts': {'GIT_GRAFT_FILE': '/dev/null'}}
    c.write({'gc': open(c.d + '/home/.gitconfig').read(), 'wb/git': '#!/bin/sh\necho "warning: a line on stderr" >&2\nexec /usr/bin/git "$@"\n'}, c.d); os.chmod(c.d + '/wb/git', 0o755)
    c.sh('git init -q ../sub; cd ../sub; echo s > s; git add .; git commit -qm s'); c.repo({W: wf(job('a', TREE + '\necho "DIFF::h=${{ hashFiles(\'**\') }} $(git tag)"', co=CO0), job('b', 'git submodule status 2>/dev/null | cut -c1-8', co='      - {uses: actions/checkout@v5, with: {submodules: true, sparse-checkout: d}}\n')), 'a.txt': 'x\n', 'd/b.txt': 'y\n', 'ü [x].txt': 'u\n'}); c.sh(f'git submodule add -q {c.d}/sub sm; git commit -qm sm; git tag v1')
    for n, e in E.items():
        c.write({'a.txt': n, 'new.txt': n}); c.lci(*ISO, tag=n + ' iso', env=e); c.lci(*SH, tag=n + ' shared', env=e); c.lci('status', '--local', tag=n + ' status', env=e)


@case
def call_secrets(c):
    """outputs that hold a secret, in called jobs: inherit, a mapping, a built value, two levels, a matrix; full run, cached, --failed; is the value on disk or printed?"""
    leaf = '''on:
  workflow_call:
    secrets: {S1: {required: false}, M: {required: false}}
    outputs: {o: {value: "${{ jobs.j.outputs.o }}"}, p: {value: "${{ jobs.j.outputs.p }}"}, q: {value: "${{ jobs.j.outputs.q }}"}}
jobs:
  j:
    runs-on: ubuntu-latest
    outputs: {o: "${{ steps.s.outputs.o }}", p: "${{ steps.s.outputs.p }}", q: "${{ steps.s.outputs.q }}"}
    steps:
      - {id: s, env: {A: "${{ secrets.S1 }}", M: "${{ secrets.M }}"}, run: 'echo "o=x-$A" >> $GITHUB_OUTPUT; echo "p=x-$M" >> $GITHUB_OUTPUT; echo "q=plain" >> $GITHUB_OUTPUT; echo "a=$A m=$M"; echo "::notice::a=$A m=$M"; echo "sum $A" >> $GITHUB_STEP_SUMMARY'}
      - run: 'exit ${X:-0}'
        env: {X: "${{ vars.X }}"}
'''
    mid = 'on:\n  workflow_call:\n    secrets: {S1: {required: false}}\n    outputs: {o: {value: "${{ jobs.k.outputs.o }}"}, p: {value: "${{ jobs.k.outputs.p }}"}, q: {value: "${{ jobs.k.outputs.q }}"}}\njobs:\n  k:\n    uses: ./.github/workflows/leaf.yml\n    secrets: %s\n'
    top = 'on: push\njobs:\n  inh: {uses: ./.github/workflows/leaf.yml, secrets: inherit}\n  map: {uses: ./.github/workflows/leaf.yml, secrets: {S1: "${{ secrets.S2 }}"}}\n  built: {uses: ./.github/workflows/leaf.yml, secrets: {M: "pre-${{ secrets.S1 }}-post"}}\n  none: {uses: ./.github/workflows/leaf.yml}\n  two: {uses: ./.github/workflows/mid.yml, secrets: inherit}\n  twom: {uses: ./.github/workflows/mid2.yml, secrets: {S1: "${{ secrets.S2 }}"}}\n  end:\n    needs: [inh, map, built, none, two, twom]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - run: |\n' + ''.join(f'          echo "DIFF::{n}={"|".join("${{ needs.%s.outputs.%s }}" % (n, x) for x in "opq")}"\n' for n in ('inh', 'map', 'built', 'none', 'two', 'twom'))
    c.repo({W: top, '.github/workflows/leaf.yml': leaf, '.github/workflows/mid.yml': mid % 'inherit', '.github/workflows/mid2.yml': mid % '{M: "z${{ secrets.S1 }}"}'})
    e = {'S1': 'sekret-one-77', 'S2': 'sekret-two-88'}; s = ['--secret', 'S1,S2']
    for a in (['run'], ['run'], ['run', '--isolate', '--no-cache'], ['run', '--no-cache'], ['run', '--failed']):
        c.write({F: 'vars: {X: "%d"}\n' % (len(c.facts) == 9)})
        c.lci(*a, *s, env=e, tag=f'{len(c.facts)} ' + ' '.join(a)); c.note(f'disk {len(c.facts)}', c.sh('grep -rlE "sekret-(one|two)" .git/lci | sed "s,.*/runs/[^/]*/,,; s/[0-9a-f]\\{16,\\}/H/g" | sort | uniq -c; true')); c.note(f'out {len(c.facts)}', sum('sekret-' in x for t in c.raw for x in t if isinstance(x, str)))


@case
def cache_upgrade(c):
    """actions_cache: persist, the leg cache and the task cache: written by one build, read by the other, in both directions"""
    from al_guess import BIN
    y = 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '''      - {id: c, uses: actions/cache@v5, with: {path: "dep\\n~/.al-dep", key: "k-${{ hashFiles('lock') }}", restore-keys: k-}}
      - run: 'echo "DIFF::hit=${{ steps.c.outputs.cache-hit }} $(cat dep/f 2>/dev/null) $(ls -A dep 2>/dev/null | tr "\\n" " ") $(stat -c %a%s dep/x 2>/dev/null) $(readlink dep/l)"; mkdir -p dep ~/.al-dep; echo "dep $(cat lock)" > dep/f; echo h > ~/.al-dep/h; touch "dep/ü x" dep/x; chmod 755 dep/x; ln -sfn f dep/l'
      - {uses: actions/cache/restore@v5, with: {path: nix, key: "no", restore-keys: "k", lookup-only: true}}
      - {uses: actions/upload-artifact@v5, with: {name: n, path: dep}}
'''
    c.repo({W: y, F: 'actions_cache: persist\n', 'lock': '1\n', '.gitignore': 'dep\n'}); me = c.bin; o = BIN['old' if c.build == 'new' else 'new']
    for m in ('--isolate', '--isolate=false'):
        for i in range(2, 5):
            c.bin = o if i % 2 == 0 else me; c.lci('run', m, tag=f'{m} {i} other' if i % 2 == 0 else f'{m} {i}'); c.lci('run', m, '--no-cache', tag=f'{m} {i} again'); c.sh('rm -rf dep ~/.al-dep; true'); c.write({'lock': f'{m}{i}\n'}); c.sh('git commit -qam n')
    c.bin = me; c.lci('cache', 'info')


@case
def kill_left(c):
    """SIGKILL, SIGTERM and SIGHUP of lci at many moments: which processes of the run live on after two seconds?"""
    c.repo({W: 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - {id: b, background: true, run: "exec sleep 31.7"}\n      - {uses: actions/cache@v5, with: {path: x, key: k}}\n      - run: "touch ~/in; sleep 31.7 & sleep 31.7; true"\n'})
    for sig in (signal.SIGKILL, signal.SIGTERM, signal.SIGHUP):
        for a in (0, .3):
            killrun(c, sig, args=ISO, after=a); time.sleep(2); c.note(f'{sig.name} {a}', c.sh('for p in /proc/[0-9]*; do tr "\\0" "\\n" < $p/environ 2>/dev/null | grep -q "^HOME=$HOME$" && [ ! ${p#/proc/} = $$ ] && [ "$(tr "\\0" " " < $p/cmdline | cut -c1-6)" != "bash -" ] && tr "\\0" " " < $p/cmdline | sed "s,/tmp[^ ]*,P,g" | cut -c1-60; done | sort | uniq -c; true'))
            c.sh('for p in /proc/[0-9]*; do tr "\\0" "\\n" < $p/environ 2>/dev/null | grep -q "^HOME=$HOME$" && tr "\\0" " " < $p/cmdline | grep -q "^sleep 31.7" && kill ${p#/proc/}; done; true')


@case
def same_names(c):
    """all legs of a matrix have one name (name: unit, or a called job with one): --failed, --rerun, logs, the leg cache"""
    leg = "    runs-on: ubuntu-latest\n    steps: [{run: 'echo \"DIFF::k=${{ matrix.k }}\"; test ${{ matrix.k }} != b || test -f ok'}]\n"; m = '    strategy: {fail-fast: false, matrix: {k: [a, b, c]}}\n'
    c.repo({W: 'on: push\njobs:\n  t:\n    name: unit\n' + m + leg + '  call: {uses: ./.github/workflows/c.yml}\n  z: {needs: [t, call], if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::z=${{ needs.t.result }}-${{ needs.call.result }}"}]}\n', '.github/workflows/c.yml': 'on: workflow_call\njobs:\n  i:\n    name: unit\n' + m + leg})
    F = lambda t: [[(l.get('name'), l.get('status'), l.get('reason')) for l in j.get('legs') or []] for j in ((json.loads(t).get('result') or {}).get('jobs') or [])]
    for a in (['run'], ['run', '--failed'], ['run', '--rerun', 'last'], ['run']):
        p = c.popen([*a, '--json']); o, _ = p.communicate(timeout=60); c.note(f'{len(c.facts)} ' + ' '.join(a), [p.returncode, F(o)])
    c.write({'ok': ''}); c.sh('git add ok; git commit -qm ok')
    for a in (['run', '--failed'], ['run']):
        p = c.popen([*a, '--json']); o, _ = p.communicate(timeout=60); c.note(f'{len(c.facts)} ' + ' '.join(a), [p.returncode, F(o)])
