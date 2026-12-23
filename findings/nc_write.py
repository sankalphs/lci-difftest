#!/usr/bin/env python3
"""Writes nc.md, issues-nc.json, nc_c209.md and nc_c1038.md."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GH = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
SAME = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".'
REPO = 'https://github.com/sankalphs/lci-difftest.git'


def show(n):
    t = open(os.path.join(R, 'fixtures', n, '.github/workflows/w.yml')).read().strip()
    return 'Minimal workflow (fixture `%s`):\n\n```yaml\n%s\n```\n\n' % (n, t)


def repro(n, cmds):
    return '**Repro**\n\n```sh\ngit clone -q -b fx/%s %s r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s\n%s\n```\n\n' % (n, REPO, n, cmds)


F = [
 ('nc1', 'nc-min-temprepo',
  'lci started by git (pre-push hook in a linked worktree, `git rebase -x`, alias) passes `GIT_DIR` to the steps: a test that makes its own temp repository commits to the branch of the user and sets `core.bare=true` in his repository',
  '**Expected (GitHub):** ' + GH + '51282076232: green, `DIFF::log=test commit`. The test repository has one commit and nothing else changes.\n\n'
  '**Actual (lci, default mode, `git push` from a linked worktree with the hook of `lci hook install`):** green, no warning, `DIFF::log=test commit,feat: my work,fixture nc-min-temprepo`. The commands of the step ran in the repository of the user:\n\n'
  '- branch `feat` has a new commit `test commit` on top of the work of the user;\n'
  '- the tag `v1` is in the repository of the user;\n'
  '- `user.name` and `user.email` of the repository are now `test` and `test@example.invalid`;\n'
  '- `git init` wrote `core.bare = true` into the shared config, so in the main clone every command that needs the work tree fails: `fatal: this operation must be run in a work tree`.\n\n'
  '**When it happens:** git exports `GIT_DIR` when it starts a program from a linked worktree. Seen with git 2.43 in a worktree: all hooks (pre-push, pre-commit, post-commit, ...), `git rebase -x "lci run"` and an alias `!lci run`. In the main clone `GIT_DIR` is not set, but commit hooks get `GIT_INDEX_FILE` there. Test suites that make temp repositories are common (release tools, git hooks, linters, anything that calls git), and linked worktrees are the usual setup for several coding agents on one repository.\n\n'
  '**Likely cause:** `internal/executor/local.go`: the step environment is `os.Environ()`. `internal/git/git.go` has the list `repoEnv` (`GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, ...) and drops it for the temp repositories of lci itself, but not for the steps. The steps of a job never need these names from the host (a workflow `env:` that sets them must still work). `GIT_CONFIG_PARAMETERS` (from `git -c key=value push`) is of the same kind; not tested.\n\n'
  + repro('nc-min-temprepo', 'git init -q --bare ../origin.git && git remote set-url --push origin "$PWD/../origin.git"\nlci hook install\ngit worktree add -q -b feat ../wt && cd ../wt\necho two >> a.txt && git commit -qam "feat: my work"\ngit push origin feat\ngit log --format="%an | %s" -3      # test | test commit\ngit -C ../r status                   # fatal: this operation must be run in a work tree'), SAME),
 ('nc2', 'nc-min-hookenv',
  '--isolate from a git hook: the checkout shim runs git with the `GIT_DIR` / `GIT_INDEX_FILE` of the user: `git commit -a` with a pre-commit hook `lci run --isolate` makes an empty commit, and `git push` from a linked worktree fails and sets `core.bare=true` in the repository of the user',
  '**Expected (GitHub):** ' + GH + '51282082799: green. The workflow only checks out and reads a file. lci must not change the repository of the user.\n\n'
  '**Actual (lci, `--isolate` or `isolate: true`):**\n\n'
  '1. **The commit loses the change.** `.git/hooks/pre-commit` holds `exec lci run --isolate`. lci is green, git reports success, and the commit is empty or has other content:\n\n'
  '| command | files in the commit | afterwards |\n|---|---|---|\n'
  '| `git commit -am work` | none | ` M a.txt` |\n'
  '| `git commit a.txt -m work` | none | `M  a.txt` |\n'
  '| `git add new.txt; git commit -am work` | none | ` M a.txt`, `?? new.txt` |\n'
  '| `git add a.txt; git commit -m work` | `a.txt` | clean (correct) |\n\n'
  '2. **The push fails and the repository is broken.** With `isolate: true` in `.lci.yml`, `lci hook install` and `git push` from a linked worktree, the checkout step fails:\n\n'
  '```\ncheckout: git remote add origin https://github.com/<owner>/<repo>: exit status 3: error: remote origin already exists.\n```\n\n'
  'and the config of the user now has `core.bare = true`: in the main clone `git status` says `fatal: this operation must be run in a work tree` until the user finds that key. `git rebase -x "lci run --isolate"` and an alias `!lci run --isolate` in a worktree do the same. It also happens when the leg has a slot from an earlier run.\n\n'
  '**When it happens:** for `git commit -a` and `git commit <path>` git sets `GIT_INDEX_FILE` to its lock file (an absolute path) for the pre-commit hook, in every clone. In a linked worktree git also sets `GIT_DIR` for every hook, `rebase -x` and alias.\n\n'
  '**Likely cause:** `internal/shims/overlay.go` `gitEnvIn` runs git with `append(os.Environ(), ...)`. So `git init`, `git remote add`, `git checkout --force` and `git read-tree` of `freshCheckout` and `scrubClone` work on the repository and the index of the user, not on the clone. `repoEnv` of `internal/git/git.go` is the list to drop for each git process that runs in the clone. For the reads of the source (the overlay of uncommitted changes) `GIT_INDEX_FILE` may matter: a pre-commit hook should test what is staged. The steps get the same variables; that is the issue about temp repositories.\n\n'
  + repro('nc-min-hookenv', "printf '#!/bin/sh\\nexec lci run --isolate\\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit\necho 'my edit' >> a.txt\ngit commit -am work          # green\ngit show --stat HEAD         # empty commit\ngit status --short           #  M a.txt"), SAME),
 ('nc3', 'nc-min-pushrec',
  '`lci hook install` and a step that runs `git push`: the pre-push hook starts lci again in the step, without an end (each level starts a new run)',
  'The two `NC_DEPTH` lines only stop the reproduction at depth 4.\n\n'
  '**Expected (GitHub):** ' + GH + '51282097710: green, one run, `DIFF::depth=0`.\n\n'
  '**Actual (lci, default mode, after `lci hook install`):** the `git push` of the step (here to a bare repository that the job made) runs the pre-push hook of the user, which runs `lci run`, whose step pushes again. The logs of `.git/lci/runs` have `DIFF::depth=0`, `1`, `2`, `3` and `4` for one `lci run`. Without the two lines it does not stop: after 8 seconds there were 15 nested runs, and after `kill -9` of the first lci the others went on.\n\n'
  'A plain `git push` of the user starts the same chain (his push runs the hook, the hook runs lci, the step pushes). `--isolate` helps only when the hook is in `.git/hooks`: with a global `core.hooksPath`, which `lci hook install` honours, the isolated clone has the hook too and the depth was 4 again.\n\n'
  '**When it happens:** any job that mirrors, publishes to a second remote or tests a release script with a push, on a machine where the user followed the docs and installed the hook.\n\n'
  '**Likely cause:** `internal/hook/hook.go` `Script` skips the run only for `LCI_PUSH=1`, which `lci push` sets for its own `git push`. Steps have `LCI_RUN_ID` in their env (ADR 0032), so the hook could also exit 0 when that is set.\n\n'
  + repro('nc-min-pushrec', 'lci hook install\nlci run --no-cache\ngrep -rh "^DIFF::depth" .git/lci/runs | sort'), SAME),
 ('nc4', 'nc-min-release',
  'Default (shared) mode: `git commit`, `git tag`, `git config` and `git worktree` of a release job stay in the repository of the user: his branch has a bot commit with his unfinished edits, he is `github-actions[bot]`, and the next run fails; the warning names none of this',
  '**Expected (GitHub):** ' + GH + '51282089835: green in each run; the clone is gone after the job.\n\n'
  '**Actual (lci run, default mode):** green. After it, in the repository of the user:\n\n'
  '- the checked-out branch has the commit `chore: release 1.0.1` by `github-actions[bot]`. `git commit -a` of the step took the uncommitted edits of the user into it (tested with an edit of a tracked file);\n'
  '- the tag `v1.0.1` exists. The next `git push --tags` would publish it;\n'
  '- `.git/config` has `user.name = github-actions[bot]`: every later commit of the user has the wrong author;\n'
  '- in the same way (tested one by one in a larger job): `git stash -u` leaves a stash entry, `git config core.hooksPath` turns his hooks off, a new branch, remote or worktree entry stays.\n\n'
  '**Next run (false red):** the job fails, as its state is still there: `nothing to commit, working tree clean`, or for a step that makes the tag first `fatal: tag \'v2\' already exists`. In the same run each later job fails in `actions/checkout`: `the workspace HEAD is ..., not the tested commit ... (the work tree changed during the run)`; on GitHub these jobs are green.\n\n'
  'The hooks of the user run too: with a failing `.git/hooks/pre-commit` the release step is red.\n\n'
  '**What lci says:** on a clean tree, `the run changed the working tree; no leg was cached`. It names no commit, tag or config key. With `--no-cache` or uncommitted changes `warnings` is empty.\n\n'
  '**Design:** the shared working tree is ADR 0030, and the README says that files of one job are there in the next. Nothing there or in ADR 0040 says that a run can move the branch, change the identity or put uncommitted work into a commit. `--isolate` has none of these effects (checked: refs, HEAD, config, reflogs, hooks, modes and stash are the same after success, failure, SIGINT, SIGTERM and SIGKILL).\n\n'
  '**Possible fix:** compare HEAD, the refs (`for-each-ref`), `refs/stash` and `.git/config` before and after the run, name each change in `warnings` with the command that undoes it; or warn before the run (as `gitwarn.go` does for the identity) when a `run:` step has `git commit`, `git tag`, `git stash`, `git reset`, `git switch` or `git config` without `--global` and the mode is shared, with the hint `--isolate`; or isolate such a job by itself.\n\n'
  '**Likely cause:** `internal/cli/cmd_run.go` `dirtyRunWarning` lists only changed paths (`git.Changes`), which is empty after a commit.\n\n'
  + repro('nc-min-release', 'git config user.name dev\necho "my unfinished edit" >> .gitattributes\nlci run\ngit log --stat --format="%h %an | %s" -1; git tag -l "v1.0*"; git config user.name\nlci run      # red'), SAME),
 ('nc5', 'nc-min-lostcommit',
  '(main only) --isolate: jobs that share the run workspace (artifact jobs, ADR 0195) see the commits of the earlier job with `fetch-depth: 0`: `git checkout ${{ needs.release.outputs.sha }}` passes for a commit that was never pushed (false green)',
  '**Expected (GitHub):** ' + GH + '51376624445 (`failure`): the new clone does not have the commit: `fatal: unable to read tree (cc63e9e4...)`, exit 128. A forgotten `git push` in a release workflow gives this error.\n\n'
  '**Actual (lci run --isolate):** exit 0, `DIFF::log=chore: release 1.0.1` in job `publish`, in 3 of 3 runs. `LCI_SLOTS=0` is red as on GitHub. `lci push` isolates by default, so the push guard is green. The larger fixture `nc-release` (' + GH + '51282013733) shows the same with `git cat-file -e <sha>`.\n\n'
  '**When it happens:** both jobs take the workspace of the run (they upload or download artifacts) and check out with `fetch-depth: 0`. The default depth is not affected, as that clone gets its own pack (#451). Commands that take the SHA of the other job (`git checkout`, `git cherry-pick`, `git diff`, `git tag v1 <sha>`) pass. ADR 0122 accepts that a slot keeps objects of the last run because they "are not visible as history"; since ADR 0195 they come from another job of the same run, whose SHA is in `needs`.\n\n'
  '**Likely cause:** `internal/shims/fresh.go` `scrubClone` keeps `.git/objects`; `ownObjects`, which drops the old objects, runs only for `depth > 0`. A full-history slot reads the history through `objects/info/alternates`, so its own loose objects and packs could be removed in the scrub.\n\n'
  + repro('nc-min-lostcommit', 'lci run --json --no-cache --isolate'),
  '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. Main only: with 5b2d0a9 job `publish` fails as on GitHub.'),
 ('nc6', 'nc-min-globalcfg',
  'SIGHUP (closed terminal, lost ssh) or SIGKILL during a run: `git config --global` of a step stays in `~/.gitconfig` of the user for good; the next run takes it as the original',
  '**Expected (GitHub):** ' + GH + '51378808900: each job has a new home: `DIFF::name=` in job `next`. After the run nothing is left. ADR 0175 has the same goal: "After the run the user\'s global git config is as before".\n\n'
  '**Actual (lci):** `git config --global user.name` after each way to end lci during `sleep`:\n\n'
  '| end | exit code | `user.name` after |\n|---|---|---|\n| normal end | 0 | Dev |\n| SIGINT, once or twice | 130 | Dev |\n| SIGTERM | 130 | Dev |\n| SIGHUP | killed by signal 1 | **github-actions[bot]** |\n| SIGKILL | killed by signal 9 | **github-actions[bot]** |\n\n'
  'A later complete run does not repair it: `guardHome` reads the changed file as the state to keep. So every commit of the user in every repository has the author `github-actions[bot]`, with no message. It happens in both modes (`--isolate` too). `~/.gemrc`, `~/.m2/toolchains.xml` and `~/.rustup/settings.toml` are guarded by the same code (not tested).\n\n'
  '**When it happens:** the user closes the terminal or loses the ssh connection while a job runs that sets the identity with `--global`, which most bot and release workflows do; an out-of-memory kill or a power loss has the same effect.\n\n'
  '**Likely cause:** `internal/runner/homefiles.go` keeps the old content only in memory, and lci does not handle SIGHUP. Handling SIGHUP as SIGTERM covers the closed terminal (the related issue about containers after SIGHUP needs it too); a copy of the files in the state directory, put back by the next run, covers SIGKILL.\n\n'
  + repro('nc-min-globalcfg', 'git config --global user.name        # your name\nlci run --no-cache & sleep 3; kill -HUP $!; wait\ngit config --global user.name        # github-actions[bot]; set your own again'),
  '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 leaves the value after SIGINT and SIGTERM too, so this is not "(main only)".'),
 ('nc7', 'nc-min-usedbranch',
  '--isolate: a second actions/checkout after `git rebase` stopped on a conflict, or with a branch in a linked worktree, keeps the clone; GitHub cannot delete the branch ("used by worktree") and makes the clone again (false red and false green)',
  '**Expected (GitHub):** ' + GH + '51377889984. The second checkout deletes the local branches with `git branch --delete --force`. git refuses a branch that is being rebased or is checked out in another worktree, so the action warns and starts again with an empty folder:\n\n'
  '```\nerror: cannot delete branch \'feat\' used by worktree at \'/home/runner/work/.../...\'\nWarning: Unable to prepare the existing repository. The repository will be recreated instead.\n```\n\n'
  '- `rebase` is green: the rebase is gone, `DIFF::rebasing=0`, `git switch -c next` works.\n- `worktree` is red: `.git/worktrees` is gone, so `git -C ../pages status` ends with exit 128.\n\n'
  '**Actual (lci run --isolate):** the reverse.\n\n'
  '- `rebase` is red (false red): `DIFF::rebasing=1` and `fatal: cannot switch branch while rebasing`, exit 128.\n- `worktree` is green (false green).\n\n'
  'As the folder is not emptied, untracked files also stay with `clean: false` where GitHub removes them (seen in an earlier form of the fixture, ' + GH + '51376617088: `build.o`).\n\n'
  '**When it happens:** a job that checks if the branch can be rebased and then checks out again, or that builds a gh-pages branch with `git worktree add` and then uses a second checkout. Also seen in the larger fixtures `nc-backport` (' + GH + '51282026516) and `nc-pages` (' + GH + '51282056584).\n\n'
  '**Likely cause:** `internal/shims/fresh.go` `dropStaleRefs` deletes the branches with `git update-ref -d`, which has no such check. With `git branch --delete --force` (or an error for a branch that `git for-each-ref --format=%(worktreepath)` or `rebase-merge/head-name` names) the existing path "the clone is made again" (#541) would follow.\n\n'
  + repro('nc-min-usedbranch', 'lci run --json --no-cache --isolate'), '@@V7'),
 ('nc8', 'nc-min-localsha',
  '(low) --isolate: a second actions/checkout with `fetch-depth: 0` and `ref:` of a commit made in the job fails with "could not be found in the local clone"; GitHub checks it out (false red)',
  '**Expected (GitHub):** ' + GH + '51376633507: green, `a=1.0.1`, `log=chore: release 1.0.1`. With `fetch-depth: 0` the action fetches all branches and tags, finds that the commit is already in the clone and checks it out. With the default depth it fetches the SHA itself, which fails on both sides (fixture `nc-regen`, ' + GH + '51282050301). A tag or branch that only the clone has fails on both sides too.\n\n'
  '**Actual (lci run --isolate):** the second checkout fails: `checkout: a branch, tag or commit with the name <sha> could not be found in the local clone`.\n\n'
  '**When it happens:** a composite or later part of a release job that starts with its own `actions/checkout` of `${{ steps.commit.outputs.sha }}`, after a checkout with all history. Without `--isolate` the step fails by design (ADR 0040: HEAD must be the tested commit).\n\n'
  '**Likely cause:** `internal/shims/checkout.go` `checkoutFresh` looks up a SHA only in the repository of the user (`c.Source`), before it looks at the clone that is already in the workspace. The check is also before the clone is prepared, so with `continue-on-error` the local branches and tags stay, which GitHub removes first.\n\n'
  + repro('nc-min-localsha', 'lci run --json --no-cache --isolate'), SAME),
 ('nc9', 'nc-min-hostcfg',
  '(enhancement) Settings of the user\'s global git config change results, also with --isolate: `status.showUntrackedFiles=no` or a global ignore file hides new generated files (false green), `commit.gpgsign`, `core.hooksPath`, `color.ui=always` and `diff.noprefix` fail steps (false red); lci warns only about the identity',
  '**Expected (GitHub):** ' + GH + '51378358245: `commit` green, `generated` red (planted: a new generated file is not committed), `patch` green. A runner has no user git config.\n\n'
  '**Actual (lci run --isolate), one global key at a time:**\n\n'
  '| `~/.gitconfig` | commit | generated | patch |\n|---|---|---|---|\n| (none) | success | failure | success |\n'
  '| `status.showUntrackedFiles = no` | success | **success** | success |\n| `core.excludesFile` with `*.gen` | success | **success** | success |\n'
  '| `commit.gpgsign = true` | **failure** (`gpg failed to sign the data`) | failure | success |\n| `core.hooksPath` with a failing pre-commit | **failure** | failure | success |\n'
  '| `color.ui = always` | success | failure | **failure** (`No valid patches in input`) |\n| `diff.noprefix = true` | success | failure | **failure** |\n\n'
  '`warnings` is empty in each run.\n\n'
  '**Design:** ADR 0139 and ADR 0175 let the steps read the global config of the user on purpose (credentials, `safe.directory`), and the README names only the identity. So this is a request, not a broken rule: `internal/cli/gitwarn.go` could name the keys that change results when a job of the run calls `git`, or `--hosted` / `--isolate` could give the steps a global config that keeps only credentials, `url.*`, `http.*` and `safe.directory`. (`GIT_CONFIG_GLOBAL` in the step env is not a way: #762.)\n\n'
  'Checked with 164 key values: the checkout shim itself is correct with nearly all of them (line endings, index version, `submodule.recurse`, `protocol.version`, `fetch.*`, ...). It fails with `protocol.file.allow=never`, and `core.attributesFile`, `core.hooksPath` (post-checkout) and `branch.autoSetupMerge=false` change its result.\n\n'
  + repro('nc-min-hostcfg', 'git config --global status.showUntrackedFiles no     # unset it afterwards\nlci run --json --no-cache --isolate'), SAME),
]
V7 = SAME
F = [tuple(V7 if y == '@@V7' else y for y in x) for x in F]

C209 = '''Another file of the home that stays (ADR 0144 names the limit, but not this case): GPG keys.

A job that imports or makes a signing key with the default `~/.gnupg` (the usual `gpg --import` step of release workflows) leaves the **secret key** in the keyring of the user after the run, also with `--isolate`. Fixture `nc-sign`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51282063684:

| | GitHub | lci main e0abca6 |
|---|---|---|
| secret keys that a job without a key sees (`gpg-after`, after `gpg-home`) | 0 | 1 |
| secret keys at the start of `gpg-home` in the second run | 0 | 1, and one more after each run |

So a later job that forgot the import step can sign in lci and fails on GitHub, and a CI signing key that was given with `--secret` stays on the machine without a password. The git config, `~/.gemrc` and the Maven and rustup files are put back, this folder is not. A warning at the end of the run ("a step changed ~/.gnupg/pubring.kbx") would already help. `~/.ssh` was not tested on the host (no ssh there).

Linux only (Ubuntu 24.04). A `GNUPGHOME` below `RUNNER_TEMP` works as on GitHub (key, agent over several steps, signed commit and tag, loopback pinentry).
'''
C1038 = '''A normal setting shows this too: `core.splitIndex = true` in the global git config of the user, with no git command in the steps (fixture `nc-min-hookenv`: checkout and one `tail`; GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51282082799, green).

`lci run --json --no-cache --isolate`, 17 runs in a row with lci main e0abca6: 3 runs fail in the checkout with exit 128:

```
fatal: .git/sharedindex.<hash>: index file open failed: No such file or directory
```

The other runs are green, some with `the workspace of the last run is not reused: git ls-files: exit status 128`. 5b2d0a9 was green in 5 of 5 runs. Linux only (Ubuntu 24.04), git 2.43.
'''
TAIL = open(os.path.join(R, 'findings', 'nc_tail.md')).read()
if __name__ == '__main__':
    iss, md = [], ['# NC: workflows that change git state or sign things, lci main e0abca6\n\nLinux only (Ubuntu 24.04 host). Every expected value is from GitHub. All fixtures use throw-away keys, and every `git push` goes to a bare repository that the job made. Written by `findings/nc_write.py`.\n']
    for i, (k, fx, title, body, v) in enumerate(F, 1):
        b = show(fx) + body + v
        iss.append({'key': k, 'fx': fx, 'title': title, 'body': b, 'label': 'enhancement' if title.startswith('(enhancement)') else 'bug'})
        md.append('## %d. %s\n\n- Key %s. OS: linux.\n- Duplicate check: `dd.py`, findings/issues-p*.json, no match.\n\n%s\n' % (i, title, k, b))
    json.dump(iss, open(os.path.join(R, 'findings', 'issues-nc.json'), 'w'), indent=1, ensure_ascii=False)
    open(os.path.join(R, 'findings', 'nc_c209.md'), 'w').write(C209)
    open(os.path.join(R, 'findings', 'nc_c1038.md'), 'w').write(C1038)
    open(os.path.join(R, 'findings', 'nc.md'), 'w').write('\n'.join(md) + '\n' + TAIL)
