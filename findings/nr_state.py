#!/usr/bin/env python3
"""States of the user's clone (sparse, replace refs, grafts, partial, split index, ...) for one fixture branch.
Usage: nr_state.py <workdir> [state...]   (env as linux_host.py: DT_HOME, LCI)
For each state: `lci run` (shared, twice with the cache), `lci run --isolate`, `lci status --local`; the DIFF:: markers are
compared with the GitHub run of the same commit (out/nr-state/gh.json)."""
import json, os, re, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/harness')
import linux_host as L
FX = 'nr-state'
URL = 'https://github.com/sankalphs/lci-difftest.git'
W = os.path.abspath(sys.argv[1])
os.makedirs(W, exist_ok=True)
ENV = L.clean_env()
ENV['LCI_STATE_DIR'] = W + '/state'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
gh = json.load(open(f'{R}/out/{FX}/gh.json'))
META = json.load(open(f'{R}/out/{FX}/meta.json')) if os.path.exists(f'{R}/out/{FX}/meta.json') else None


def sh(cmd, cwd, check=True):
    p = subprocess.run(['bash', '-c', 'set -e\n' + cmd], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=300)
    if check and p.returncode:
        raise SystemExit(f'state cmd failed: {cmd}\n{p.stdout}{p.stderr}')
    return p.stdout


SEED = W + '/seed.git'
if not os.path.exists(SEED):
    subprocess.run(['git', 'clone', '-q', '--bare', '--single-branch', '--branch', 'fx/' + FX, URL, SEED], check=True, env=ENV)
    sh('git config uploadpack.allowFilter true; git config uploadpack.allowAnySHA1InWant true', SEED)
B = 'fx/' + FX
CLONE = f'git clone -q {{opt}} --branch {B} file://{SEED} r'
EDIT = "echo v=2 > app/src/lib.sh"
STATES = {
    'plain': ('', ''),
    'packed': ('', 'git pack-refs --all --prune; git gc -q'),
    'graph': ('', 'git commit-graph write --reachable; git repack -adbq; git multi-pack-index write'),
    'partial': ('--filter=blob:none', ''),
    'partialtree': ('--filter=tree:0', ''),
    'shallow': ('--depth 1', ''),
    'shared': ('-s', ''),
    'untracked': ('', 'git config core.untrackedCache true; git status -s'),
    'split': ('', 'git update-index --split-index; git status -s'),
    'splitedit': ('', 'git update-index --split-index; ' + EDIT + '; git add -A'),
    'splitskip': ('', 'git update-index --skip-worktree app/src/lib.sh; git update-index --split-index; ' + EDIT),
    'v4': ('', 'git update-index --index-version 4'),
    'sparse_app': ('', 'git sparse-checkout set app .github'),
    'sparse_nowf': ('', 'git sparse-checkout set app'),
    'sparse_idx': ('', 'git sparse-checkout init --cone --sparse-index; git sparse-checkout set app .github tools; git status -s'),
    'sparse_nocone': ('', "git sparse-checkout set --no-cone '/*' '!/docs/'"),
    'skip': ('', 'git update-index --skip-worktree app/src/lib.sh; ' + EDIT),
    'assume': ('', 'git update-index --assume-unchanged app/src/lib.sh; ' + EDIT),
    'ita': ('', "echo exit 1 > app/tests/test_new.sh; git add -N app/tests/test_new.sh"),
    'ignoredtracked': ('', "echo app/src/lib.sh >> .git/info/exclude; " + EDIT),
    'infoexclude': ('', "echo app/tests/test_x.sh >> .git/info/exclude; echo exit 1 > app/tests/test_x.sh"),
    'replace_blob': ('', "n=$(echo v=2 | git hash-object -w --stdin); git replace HEAD:app/src/lib.sh $n; rm app/src/lib.sh; git checkout -q -- ."),
    'replace_commit': ('', EDIT + "; git stash -q; git stash apply -q; git add -A; t=$(git write-tree); c=$(git commit-tree $t -m new); git replace HEAD $c; git status -s"),
    'replace_good': ('', "echo lci > docs/guide.md; git add -A; c=$(git commit-tree $(git write-tree) -m fixed); git replace HEAD $c; git status -s"),
    'graft': ('', "echo $(git rev-parse HEAD) $(git commit-tree HEAD^{tree} -m old) > .git/info/grafts"),
    'filemode': ('', "git config core.fileMode false; chmod +x tools/run.sh"),
    'symlinks': ('', "git config core.symlinks false"),
    'merge': ('', "git switch -qc o; echo v=3 > app/src/lib.sh; git commit -qam o; git switch -q -; echo v=4 > app/src/lib.sh; git commit -qam m; git merge o || true; git status -s"),
    'mergeours': ('', "git switch -qc o; echo v=3 > app/src/lib.sh; git commit -qam o; git switch -q -; git merge --no-commit --no-ff -s ours o; git status -s"),
    'rebase': ('', "echo 1 > z; git add z; git commit -qm z; echo 2 > z; git commit -qam z2; GIT_SEQUENCE_EDITOR='sed -i 1s/pick/edit/' git rebase -q -i HEAD~2 || true; git status | head -5"),
    'bisect': ('', "echo 1 > z; git add z; git commit -qm z; echo 2 > z; git commit -qam z2; git bisect start -q HEAD HEAD~2; git status | head -3"),
    'cherry': ('', "git switch -qc o; echo v=3 > app/src/lib.sh; git commit -qam o; git switch -q -; echo v=4 > app/src/lib.sh; git commit -qam m; git cherry-pick o || true; git status -s"),
    'worktree': ('', "git worktree add -q -b wt ../wt; "),
    'racy': ('', "git config core.checkStat minimal; git config core.trustctime false; touch -d '2020-01-01' app/src/lib.sh; git status -s; " + EDIT + "; touch -d '2020-01-01' app/src/lib.sh; git status -s"),
    'fsmon': ('', "printf '#!/bin/sh\\nprintf \"t\\\\0\"\\n' > .git/fsm; chmod +x .git/fsm; git config core.fsmonitor .git/fsm; git status -s; git status -s; " + EDIT + "; echo \"[$(git status -s)]\""),
    'filter': ('', "echo 'docs/guide.md filter=x' > .git/info/attributes; git config filter.x.smudge 'echo lci; cat'; git config filter.x.clean 'tail -n +2'; rm docs/guide.md; git checkout -q -- docs; git status -s"),
    'sparse_dirty': ('', 'git sparse-checkout set app .github; ' + EDIT),
    'sparse_idx_dirty': ('', 'git sparse-checkout init --cone --sparse-index; git sparse-checkout set app .github; ' + EDIT + '; echo n > app/new; git status -s'),
    'sparse_present': ('', 'git sparse-checkout set app .github; mkdir -p docs; echo lci > docs/guide.md; git status -s'),
    'partial_dirty': ('--filter=blob:none', EDIT),
    'shallow_dirty': ('--depth 1', EDIT),
    'graft_new': ('', "echo z > z; git add z; git commit -qm z; git replace --graft HEAD; git log --oneline | cat"),
    'renamed_dirty': ('', "git mv docs/test_links.sh docs/links.sh; echo x >> docs/links.sh"),
    'removed_cached': ('', "git rm -q --cached docs/guide.md; echo docs/guide.md >> .git/info/exclude; git status -s"),
    'gitdirfile': ('', "mv .git ../g; echo 'gitdir: ../g' > .git; git status -s"),
    'worktreecfg': ('', "git config extensions.worktreeConfig true; git config --worktree core.sparseCheckout false; git worktree add -q -b wt ../wt; cd ../wt; git sparse-checkout set app .github"),
    'manyrefs': ('', "s=$(git rev-parse HEAD); for i in $(seq 1 30000); do echo \"create refs/remotes/origin/feature/some-long-branch-name-of-a-team-with-a-ticket-$i $s\"; done > ../u; for i in $(seq 1 5000); do echo \"create refs/tags/v0.$i $s\"; done >> ../u; git update-ref --stdin < ../u; git pack-refs --all"),
}


def lci(args, cwd, t=300):
    p = subprocess.run([ENV.get('LCI', 'lci')] + args + ['--json'], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=t)
    try:
        return p.returncode, json.loads(p.stdout)
    except Exception:
        return p.returncode, {'error': {'code': 'badjson', 'message': (p.stdout + p.stderr)[-500:]}}


def summary(rc, e):
    r = e.get('result') or {}
    m, jobs = {}, {}
    full = r
    f = os.path.join(r.get('log_dir') or '/nonexistent', 'result.json')
    if os.path.exists(f):
        full = json.load(open(f))
    for j in full.get('jobs', []):
        for l in j.get('legs') or []:
            jobs[j['id']] = l.get('status', '') + (':' + l['reason'] if l.get('reason') else '')
            for s in l.get('steps') or []:
                p = os.path.join(r['log_dir'], s.get('log') or 'x')
                if os.path.isfile(p):
                    for ln in open(p, errors='replace'):
                        k = MARK.match(ln.rstrip('\n'))
                        if k:
                            m[k[1]] = k[2]
    return dict(rc=rc, jobs=jobs, m=m, warn=r.get('warnings'), gaps=r.get('gaps'), err=e.get('error'), clean=(r.get('git') or {}).get('clean'), parity=r.get('parity'))


ghm, ghj = {}, {}
for n, j in gh['jobs'].items():
    ghm.update(j['markers']); ghj[n.split('/')[-1]] = j['conclusion']
print('GITHUB', ghj, ghm)
for st in sys.argv[2:] or STATES:
    opt, cmd = STATES[st]
    d = f'{W}/s_{st}'
    if os.path.realpath(d).startswith(W + '/') and os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    sh(CLONE.format(opt=opt), d)
    r = d + '/r'
    sh(f'git remote set-url origin {URL}; git branch --unset-upstream; git update-ref -d refs/remotes/origin/{B}; git config user.name t; git config user.email t@example.invalid', r)
    out = sh(cmd or 'true', r)
    if st in ('worktree', 'worktreecfg'):
        r = d + '/wt'
    print(f'\n=== {st}  clean={not sh("git status --porcelain", r).strip()!r} {out.strip()[:200]}')
    ENV['LCI_STATE_DIR'] = d + '/state'
    # clean runs with --no-cache give the markers; the cached pair shows the stored passes
    for name, a in (('shared', ['run', '--no-cache']), ('isolate', ['run', '--isolate', '--no-cache']), ('store', ['run']), ('cached', ['run']), ('plan', ['plan']), ('status', ['status', '--local'])):
        rc, e = lci(a, r)
        err = (e.get('error') or {})
        err = err.get('code', '') + ' ' + err.get('message', '')[:260] if err and err.get('code') != 'run.job_failed' else ''
        if name in ('status', 'plan'):
            x = e.get('result') or {}
            g = x.get('guard') or {}
            print('  ' + name, rc, 'clean', (x.get('git') or x).get('clean'), 'guard', g.get('code'), g.get('message', '')[:120], 'warn', [w[:150] for w in x.get('warnings') or []], err)
            continue
        s = summary(rc, e)
        d1 = {k: (s['m'].get(k), v) for k, v in ghm.items() if s['m'].get(k) != v} if '--no-cache' in a else ''
        dj = {k: (s['jobs'].get(k), v) for k, v in ghj.items() if (s['jobs'].get(k) or '').split(':')[0].replace('passed', 'success').replace('failed', 'failure') != v}
        print(f'  {name:8} rc={rc} jobsdiff={dj} markdiff={d1} warn={[x[:200] for x in s["warn"] or []]} gaps={s["gaps"] or ""} {err}')
