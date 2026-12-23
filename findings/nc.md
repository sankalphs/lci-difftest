# NC: workflows that change git state or sign things, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is from GitHub. All fixtures use throw-away keys, and every `git push` goes to a bare repository that the job made. Written by `findings/nc_write.py`.

## 1. lci started by git (pre-push hook in a linked worktree, `git rebase -x`, alias) passes `GIT_DIR` to the steps: a test that makes its own temp repository commits to the branch of the user and sets `core.bare=true` in his repository

- Key nc1. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-temprepo`):

```yaml
name: nc-min-temprepo
on: push
jobs:
  test:                       # a test suite that makes a repository of its own
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          mkdir "$RUNNER_TEMP/repo" && cd "$RUNNER_TEMP/repo"
          git init -q
          git config user.name test; git config user.email test@example.invalid
          git commit -q --allow-empty -m 'test commit'
          git tag v1
          echo "DIFF::log=$(git log --format=%s | paste -sd,)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51282076232: green, `DIFF::log=test commit`. The test repository has one commit and nothing else changes.

**Actual (lci, default mode, `git push` from a linked worktree with the hook of `lci hook install`):** green, no warning, `DIFF::log=test commit,feat: my work,fixture nc-min-temprepo`. The commands of the step ran in the repository of the user:

- branch `feat` has a new commit `test commit` on top of the work of the user;
- the tag `v1` is in the repository of the user;
- `user.name` and `user.email` of the repository are now `test` and `test@example.invalid`;
- `git init` wrote `core.bare = true` into the shared config, so in the main clone every command that needs the work tree fails: `fatal: this operation must be run in a work tree`.

**When it happens:** git exports `GIT_DIR` when it starts a program from a linked worktree. Seen with git 2.43 in a worktree: all hooks (pre-push, pre-commit, post-commit, ...), `git rebase -x "lci run"` and an alias `!lci run`. In the main clone `GIT_DIR` is not set, but commit hooks get `GIT_INDEX_FILE` there. Test suites that make temp repositories are common (release tools, git hooks, linters, anything that calls git), and linked worktrees are the usual setup for several coding agents on one repository.

**Likely cause:** `internal/executor/local.go`: the step environment is `os.Environ()`. `internal/git/git.go` has the list `repoEnv` (`GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, ...) and drops it for the temp repositories of lci itself, but not for the steps. The steps of a job never need these names from the host (a workflow `env:` that sets them must still work). `GIT_CONFIG_PARAMETERS` (from `git -c key=value push`) is of the same kind; not tested.

**Repro**

```sh
git clone -q -b fx/nc-min-temprepo https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-temprepo
git init -q --bare ../origin.git && git remote set-url --push origin "$PWD/../origin.git"
lci hook install
git worktree add -q -b feat ../wt && cd ../wt
echo two >> a.txt && git commit -qam "feat: my work"
git push origin feat
git log --format="%an | %s" -3      # test | test commit
git -C ../r status                   # fatal: this operation must be run in a work tree
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. --isolate from a git hook: the checkout shim runs git with the `GIT_DIR` / `GIT_INDEX_FILE` of the user: `git commit -a` with a pre-commit hook `lci run --isolate` makes an empty commit, and `git push` from a linked worktree fails and sets `core.bare=true` in the repository of the user

- Key nc2. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-hookenv`):

```yaml
name: nc-min-hookenv
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::a=$(tail -1 a.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51282082799: green. The workflow only checks out and reads a file. lci must not change the repository of the user.

**Actual (lci, `--isolate` or `isolate: true`):**

1. **The commit loses the change.** `.git/hooks/pre-commit` holds `exec lci run --isolate`. lci is green, git reports success, and the commit is empty or has other content:

| command | files in the commit | afterwards |
|---|---|---|
| `git commit -am work` | none | ` M a.txt` |
| `git commit a.txt -m work` | none | `M  a.txt` |
| `git add new.txt; git commit -am work` | none | ` M a.txt`, `?? new.txt` |
| `git add a.txt; git commit -m work` | `a.txt` | clean (correct) |

2. **The push fails and the repository is broken.** With `isolate: true` in `.lci.yml`, `lci hook install` and `git push` from a linked worktree, the checkout step fails:

```
checkout: git remote add origin https://github.com/<owner>/<repo>: exit status 3: error: remote origin already exists.
```

and the config of the user now has `core.bare = true`: in the main clone `git status` says `fatal: this operation must be run in a work tree` until the user finds that key. `git rebase -x "lci run --isolate"` and an alias `!lci run --isolate` in a worktree do the same. It also happens when the leg has a slot from an earlier run.

**When it happens:** for `git commit -a` and `git commit <path>` git sets `GIT_INDEX_FILE` to its lock file (an absolute path) for the pre-commit hook, in every clone. In a linked worktree git also sets `GIT_DIR` for every hook, `rebase -x` and alias.

**Likely cause:** `internal/shims/overlay.go` `gitEnvIn` runs git with `append(os.Environ(), ...)`. So `git init`, `git remote add`, `git checkout --force` and `git read-tree` of `freshCheckout` and `scrubClone` work on the repository and the index of the user, not on the clone. `repoEnv` of `internal/git/git.go` is the list to drop for each git process that runs in the clone. For the reads of the source (the overlay of uncommitted changes) `GIT_INDEX_FILE` may matter: a pre-commit hook should test what is staged. The steps get the same variables; that is the issue about temp repositories.

**Repro**

```sh
git clone -q -b fx/nc-min-hookenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-hookenv
printf '#!/bin/sh\nexec lci run --isolate\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
echo 'my edit' >> a.txt
git commit -am work          # green
git show --stat HEAD         # empty commit
git status --short           #  M a.txt
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. `lci hook install` and a step that runs `git push`: the pre-push hook starts lci again in the step, without an end (each level starts a new run)

- Key nc3. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-pushrec`):

```yaml
name: nc-min-pushrec
on: push
jobs:
  mirror:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          echo "DIFF::depth=${NC_DEPTH:-0}"
          export NC_DEPTH=$(( ${NC_DEPTH:-0} + 1 ))
          [ "$NC_DEPTH" -le 4 ]              # only so that the reproduction ends
          git init -q --bare "$RUNNER_TEMP/mirror.git"
          git push -q "$RUNNER_TEMP/mirror.git" HEAD:refs/heads/x 2>&1 | grep -c shallow || true
```

The two `NC_DEPTH` lines only stop the reproduction at depth 4.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51282097710: green, one run, `DIFF::depth=0`.

**Actual (lci, default mode, after `lci hook install`):** the `git push` of the step (here to a bare repository that the job made) runs the pre-push hook of the user, which runs `lci run`, whose step pushes again. The logs of `.git/lci/runs` have `DIFF::depth=0`, `1`, `2`, `3` and `4` for one `lci run`. Without the two lines it does not stop: after 8 seconds there were 15 nested runs, and after `kill -9` of the first lci the others went on.

A plain `git push` of the user starts the same chain (his push runs the hook, the hook runs lci, the step pushes). `--isolate` helps only when the hook is in `.git/hooks`: with a global `core.hooksPath`, which `lci hook install` honours, the isolated clone has the hook too and the depth was 4 again.

**When it happens:** any job that mirrors, publishes to a second remote or tests a release script with a push, on a machine where the user followed the docs and installed the hook.

**Likely cause:** `internal/hook/hook.go` `Script` skips the run only for `LCI_PUSH=1`, which `lci push` sets for its own `git push`. Steps have `LCI_RUN_ID` in their env (ADR 0032), so the hook could also exit 0 when that is set.

**Repro**

```sh
git clone -q -b fx/nc-min-pushrec https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-pushrec
lci hook install
lci run --no-cache
grep -rh "^DIFF::depth" .git/lci/runs | sort
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. Default (shared) mode: `git commit`, `git tag`, `git config` and `git worktree` of a release job stay in the repository of the user: his branch has a bot commit with his unfinished edits, he is `github-actions[bot]`, and the next run fails; the warning names none of this

- Key nc4. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-release`):

```yaml
name: nc-min-release
on: push
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          git config user.name 'github-actions[bot]'
          git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
          echo 1.0.1 > a.txt
          git commit -qam 'chore: release 1.0.1'
          git tag v1.0.1
          echo "DIFF::log=$(git log -1 --format=%s)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51282089835: green in each run; the clone is gone after the job.

**Actual (lci run, default mode):** green. After it, in the repository of the user:

- the checked-out branch has the commit `chore: release 1.0.1` by `github-actions[bot]`. `git commit -a` of the step took the uncommitted edits of the user into it (tested with an edit of a tracked file);
- the tag `v1.0.1` exists. The next `git push --tags` would publish it;
- `.git/config` has `user.name = github-actions[bot]`: every later commit of the user has the wrong author;
- in the same way (tested one by one in a larger job): `git stash -u` leaves a stash entry, `git config core.hooksPath` turns his hooks off, a new branch, remote or worktree entry stays.

**Next run (false red):** the job fails, as its state is still there: `nothing to commit, working tree clean`, or for a step that makes the tag first `fatal: tag 'v2' already exists`. In the same run each later job fails in `actions/checkout`: `the workspace HEAD is ..., not the tested commit ... (the work tree changed during the run)`; on GitHub these jobs are green.

The hooks of the user run too: with a failing `.git/hooks/pre-commit` the release step is red.

**What lci says:** on a clean tree, `the run changed the working tree; no leg was cached`. It names no commit, tag or config key. With `--no-cache` or uncommitted changes `warnings` is empty.

**Design:** the shared working tree is ADR 0030, and the README says that files of one job are there in the next. Nothing there or in ADR 0040 says that a run can move the branch, change the identity or put uncommitted work into a commit. `--isolate` has none of these effects (checked: refs, HEAD, config, reflogs, hooks, modes and stash are the same after success, failure, SIGINT, SIGTERM and SIGKILL).

**Possible fix:** compare HEAD, the refs (`for-each-ref`), `refs/stash` and `.git/config` before and after the run, name each change in `warnings` with the command that undoes it; or warn before the run (as `gitwarn.go` does for the identity) when a `run:` step has `git commit`, `git tag`, `git stash`, `git reset`, `git switch` or `git config` without `--global` and the mode is shared, with the hint `--isolate`; or isolate such a job by itself.

**Likely cause:** `internal/cli/cmd_run.go` `dirtyRunWarning` lists only changed paths (`git.Changes`), which is empty after a commit.

**Repro**

```sh
git clone -q -b fx/nc-min-release https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-release
git config user.name dev
echo "my unfinished edit" >> .gitattributes
lci run
git log --stat --format="%h %an | %s" -1; git tag -l "v1.0*"; git config user.name
lci run      # red
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. (main only) --isolate: jobs that share the run workspace (artifact jobs, ADR 0195) see the commits of the earlier job with `fetch-depth: 0`: `git checkout ${{ needs.release.outputs.sha }}` passes for a commit that was never pushed (false green)

- Key nc5. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-lostcommit`):

```yaml
name: nc-min-lostcommit
on: push
jobs:
  release:
    runs-on: ubuntu-latest
    outputs: {sha: '${{ steps.c.outputs.sha }}'}
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - id: c
        run: |
          echo 1.0.1 > a.txt
          git -c user.name=bot -c user.email=b@example.invalid commit -qam 'chore: release 1.0.1'
          echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"      # the planted bug: no push
      - uses: actions/upload-artifact@v4
        with: {name: version, path: a.txt}
  publish:
    needs: release
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - uses: actions/download-artifact@v4
        with: {name: version, path: in}
      - run: git checkout -q '${{ needs.release.outputs.sha }}'
      - run: echo "DIFF::log=$(git log -1 --format=%s)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51376624445 (`failure`): the new clone does not have the commit: `fatal: unable to read tree (cc63e9e4...)`, exit 128. A forgotten `git push` in a release workflow gives this error.

**Actual (lci run --isolate):** exit 0, `DIFF::log=chore: release 1.0.1` in job `publish`, in 3 of 3 runs. `LCI_SLOTS=0` is red as on GitHub. `lci push` isolates by default, so the push guard is green. The larger fixture `nc-release` (https://github.com/sankalphs/lci-difftest/actions/runs/51282013733) shows the same with `git cat-file -e <sha>`.

**When it happens:** both jobs take the workspace of the run (they upload or download artifacts) and check out with `fetch-depth: 0`. The default depth is not affected, as that clone gets its own pack (#451). Commands that take the SHA of the other job (`git checkout`, `git cherry-pick`, `git diff`, `git tag v1 <sha>`) pass. ADR 0122 accepts that a slot keeps objects of the last run because they "are not visible as history"; since ADR 0195 they come from another job of the same run, whose SHA is in `needs`.

**Likely cause:** `internal/shims/fresh.go` `scrubClone` keeps `.git/objects`; `ownObjects`, which drops the old objects, runs only for `depth > 0`. A full-history slot reads the history through `objects/info/alternates`, so its own loose objects and packs could be removed in the scrub.

**Repro**

```sh
git clone -q -b fx/nc-min-lostcommit https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-lostcommit
lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. Main only: with 5b2d0a9 job `publish` fails as on GitHub.

## 6. SIGHUP (closed terminal, lost ssh) or SIGKILL during a run: `git config --global` of a step stays in `~/.gitconfig` of the user for good; the next run takes it as the original

- Key nc6. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-globalcfg`):

```yaml
name: nc-min-globalcfg
on: push
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - run: |
          git config --global user.name 'github-actions[bot]'
          git config --global user.email 'bot@example.invalid'
      - run: sleep 10
  next:
    needs: release
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::name=$(git config --global user.name)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51378808900: each job has a new home: `DIFF::name=` in job `next`. After the run nothing is left. ADR 0175 has the same goal: "After the run the user's global git config is as before".

**Actual (lci):** `git config --global user.name` after each way to end lci during `sleep`:

| end | exit code | `user.name` after |
|---|---|---|
| normal end | 0 | Dev |
| SIGINT, once or twice | 130 | Dev |
| SIGTERM | 130 | Dev |
| SIGHUP | killed by signal 1 | **github-actions[bot]** |
| SIGKILL | killed by signal 9 | **github-actions[bot]** |

A later complete run does not repair it: `guardHome` reads the changed file as the state to keep. So every commit of the user in every repository has the author `github-actions[bot]`, with no message. It happens in both modes (`--isolate` too). `~/.gemrc`, `~/.m2/toolchains.xml` and `~/.rustup/settings.toml` are guarded by the same code (not tested).

**When it happens:** the user closes the terminal or loses the ssh connection while a job runs that sets the identity with `--global`, which most bot and release workflows do; an out-of-memory kill or a power loss has the same effect.

**Likely cause:** `internal/runner/homefiles.go` keeps the old content only in memory, and lci does not handle SIGHUP. Handling SIGHUP as SIGTERM covers the closed terminal (the related issue about containers after SIGHUP needs it too); a copy of the files in the state directory, put back by the next run, covers SIGKILL.

**Repro**

```sh
git clone -q -b fx/nc-min-globalcfg https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-globalcfg
git config --global user.name        # your name
lci run --no-cache & sleep 3; kill -HUP $!; wait
git config --global user.name        # github-actions[bot]; set your own again
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 leaves the value after SIGINT and SIGTERM too, so this is not "(main only)".

## 7. --isolate: a second actions/checkout after `git rebase` stopped on a conflict, or with a branch in a linked worktree, keeps the clone; GitHub cannot delete the branch ("used by worktree") and makes the clone again (false red and false green)

- Key nc7. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-usedbranch`):

```yaml
name: nc-min-usedbranch
on: push
env: {GIT_AUTHOR_NAME: bot, GIT_AUTHOR_EMAIL: b@example.invalid, GIT_COMMITTER_NAME: bot, GIT_COMMITTER_EMAIL: b@example.invalid}
jobs:
  rebase:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - name: does it still rebase?
        run: |
          git switch -qc feat; echo feat > a.txt; git commit -qam feat
          git switch -q --orphan base; echo base > a.txt; git add a.txt; git commit -qm base
          git rebase base feat || echo "conflict, as planned"
      - uses: actions/checkout@v5
      - run: git status | head -3; echo "DIFF::rebasing=$(ls .git | grep -c rebase)"
      - run: git switch -c next
  worktree:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git worktree add -q -b pages ../pages
      - uses: actions/checkout@v5
      - run: git -C ../pages status
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51377889984. The second checkout deletes the local branches with `git branch --delete --force`. git refuses a branch that is being rebased or is checked out in another worktree, so the action warns and starts again with an empty folder:

```
error: cannot delete branch 'feat' used by worktree at '<work folder>'
Warning: Unable to prepare the existing repository. The repository will be recreated instead.
```

- `rebase` is green: the rebase is gone, `DIFF::rebasing=0`, `git switch -c next` works.
- `worktree` is red: `.git/worktrees` is gone, so `git -C ../pages status` ends with exit 128.

**Actual (lci run --isolate):** the reverse.

- `rebase` is red (false red): `DIFF::rebasing=1` and `fatal: cannot switch branch while rebasing`, exit 128.
- `worktree` is green (false green).

As the folder is not emptied, untracked files also stay with `clean: false` where GitHub removes them (seen in an earlier form of the fixture, https://github.com/sankalphs/lci-difftest/actions/runs/51376617088: `build.o`).

**When it happens:** a job that checks if the branch can be rebased and then checks out again, or that builds a gh-pages branch with `git worktree add` and then uses a second checkout. Also seen in the larger fixtures `nc-backport` (https://github.com/sankalphs/lci-difftest/actions/runs/51282026516) and `nc-pages` (https://github.com/sankalphs/lci-difftest/actions/runs/51282056584).

**Likely cause:** `internal/shims/fresh.go` `dropStaleRefs` deletes the branches with `git update-ref -d`, which has no such check. With `git branch --delete --force` (or an error for a branch that `git for-each-ref --format=%(worktreepath)` or `rebase-merge/head-name` names) the existing path "the clone is made again" (#541) would follow.

**Repro**

```sh
git clone -q -b fx/nc-min-usedbranch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-usedbranch
lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 8. (low) --isolate: a second actions/checkout with `fetch-depth: 0` and `ref:` of a commit made in the job fails with "could not be found in the local clone"; GitHub checks it out (false red)

- Key nc8. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-localsha`):

```yaml
name: nc-min-localsha
on: push
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - id: c
        run: |
          echo 1.0.1 > a.txt
          git -c user.name=bot -c user.email=b@example.invalid commit -qam 'chore: release 1.0.1'
          echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
      - uses: actions/checkout@v5
        with: {fetch-depth: 0, ref: '${{ steps.c.outputs.sha }}'}
      - run: echo "DIFF::a=$(cat a.txt)"; echo "DIFF::log=$(git log -1 --format=%s)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51376633507: green, `a=1.0.1`, `log=chore: release 1.0.1`. With `fetch-depth: 0` the action fetches all branches and tags, finds that the commit is already in the clone and checks it out. With the default depth it fetches the SHA itself, which fails on both sides (fixture `nc-regen`, https://github.com/sankalphs/lci-difftest/actions/runs/51282050301). A tag or branch that only the clone has fails on both sides too.

**Actual (lci run --isolate):** the second checkout fails: `checkout: a branch, tag or commit with the name <sha> could not be found in the local clone`.

**When it happens:** a composite or later part of a release job that starts with its own `actions/checkout` of `${{ steps.commit.outputs.sha }}`, after a checkout with all history. Without `--isolate` the step fails by design (ADR 0040: HEAD must be the tested commit).

**Likely cause:** `internal/shims/checkout.go` `checkoutFresh` looks up a SHA only in the repository of the user (`c.Source`), before it looks at the clone that is already in the workspace. The check is also before the clone is prepared, so with `continue-on-error` the local branches and tags stay, which GitHub removes first.

**Repro**

```sh
git clone -q -b fx/nc-min-localsha https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-localsha
lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 9. (enhancement) Settings of the user's global git config change results, also with --isolate: `status.showUntrackedFiles=no` or a global ignore file hides new generated files (false green), `commit.gpgsign`, `core.hooksPath`, `color.ui=always` and `diff.noprefix` fail steps (false red); lci warns only about the identity

- Key nc9. OS: linux.
- Duplicate check: `dd.py`, findings/issues-p*.json, no match.

Minimal workflow (fixture `nc-min-hostcfg`):

```yaml
name: nc-min-hostcfg
on: push
jobs:
  commit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git -c user.name=bot -c user.email=b@example.invalid commit --allow-empty -m release
  generated:                      # "generated files must be committed"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: echo new > api.gen     # the planted bug: a new generated file
      - run: test -z "$(git status --porcelain)"
  patch:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: echo two >> a.txt; git diff > p.diff; git checkout -q a.txt; git apply p.diff
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51378358245: `commit` green, `generated` red (planted: a new generated file is not committed), `patch` green. A runner has no user git config.

**Actual (lci run --isolate), one global key at a time:**

| `~/.gitconfig` | commit | generated | patch |
|---|---|---|---|
| (none) | success | failure | success |
| `status.showUntrackedFiles = no` | success | **success** | success |
| `core.excludesFile` with `*.gen` | success | **success** | success |
| `commit.gpgsign = true` | **failure** (`gpg failed to sign the data`) | failure | success |
| `core.hooksPath` with a failing pre-commit | **failure** | failure | success |
| `color.ui = always` | success | failure | **failure** (`No valid patches in input`) |
| `diff.noprefix = true` | success | failure | **failure** |

`warnings` is empty in each run.

**Design:** ADR 0139 and ADR 0175 let the steps read the global config of the user on purpose (credentials, `safe.directory`), and the README names only the identity. So this is a request, not a broken rule: `internal/cli/gitwarn.go` could name the keys that change results when a job of the run calls `git`, or `--hosted` / `--isolate` could give the steps a global config that keeps only credentials, `url.*`, `http.*` and `safe.directory`. (`GIT_CONFIG_GLOBAL` in the step env is not a way: #762.)

Checked with 164 key values: the checkout shim itself is correct with nearly all of them (line endings, index version, `submodule.recurse`, `protocol.version`, `fetch.*`, ...). It fails with `protocol.file.allow=never`, and `core.attributesFile`, `core.hooksPath` (post-checkout) and `branch.autoSetupMerge=false` change its result.

**Repro**

```sh
git clone -q -b fx/nc-min-hostcfg https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nc-min-hostcfg
git config --global status.showUntrackedFiles no     # unset it afterwards
lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## Comment candidates

- `nc_c209.md` for #209: secret GPG keys of a job stay in `~/.gnupg`.
- `nc_c1038.md` for #1038: `core.splitIndex = true` in the global config of the user shows it too, with no git command in the steps.

## Fixtures

| fixture | GitHub run | lci | result |
|---|---|---|---|
| nc-release | 51282013733 | --isolate | `has_commit` (nc5); version bump, changelog, annotated tag, `--follow-tags`, refused non-fast-forward push, lease, bundle, archive match |
| nc-pages | 51282056584 | --isolate | nc7; no host identity: known (`gitwarn.go`) |
| nc-backport | 51282026516 | --isolate | `rebasing2` (nc7); cherry-pick with conflict, `merge-tree`, rebase, `bisect run` match |
| nc-patch | 51282038304 | --isolate | MATCH (format-patch, am, subtree, stash, notes, sparse checkout, maintenance, gc, repack, clones, hooks, trailers, index.lock) |
| nc-regen | 51282050301 | --isolate | nc8; "commit back", `hashFiles` before and after, push with `permissions: contents: read` to a local remote match |
| nc-sign | 51282063684 | --isolate | `gpg-after` (comment for #209); GPG in `RUNNER_TEMP`, loopback pinentry, wrong passphrase, no tty, openssl CA and signatures, provenance file, checksums match |
| nc-ssh | 51377975305 | default | MATCH (container `alpine/git`: ssh-keygen modes, ssh-agent over steps, signed commit and tag, `allowed_signers`) |
| nc-ident | 51282069590 | --isolate | only the identity of the host (README, ADR 0175) |
| nc-min-temprepo | 51282076232 | default, from a worktree hook | nc1 |
| nc-min-hookenv | 51282082799 | --isolate, from a hook | nc2, comment for #1038 |
| nc-min-pushrec | 51282097710 | default, hook installed | nc3 |
| nc-min-release | 51282089835 | default | nc4 |
| nc-min-lostcommit | 51376624445 | --isolate | nc5 (main only) |
| nc-min-globalcfg | 51378808900 | default, killed | nc6 |
| nc-min-usedbranch | 51377889984 (first form: 51376617088) | --isolate | nc7 |
| nc-min-localsha | 51376633507 | --isolate | nc8 |
| nc-min-hostcfg | 51378358245 | --isolate with one global key | nc9 |

The harness itself shows MATCH for nc-min-temprepo, -hookenv, -pushrec, -release and -hostcfg: their difference needs the start conditions of the repro commands.

## Checked and matching

- The repository of the user before and after `--isolate` (refs, HEAD, config, reflogs, hooks, stash, file modes, objects), with a clean tree and with staged, intent-to-add, untracked and stashed changes, depth 1 and 0, after success, failure, SIGINT, SIGTERM, SIGKILL and SIGKILL at a random moment (32 runs): only the stat data in `.git/index` changes, and a dirty tree adds a few loose objects (ADR 0121).
- 164 global git config values against the checkout of `--isolate`, first and second run (see nc9).
- Leg cache: a new or deleted tag gives a miss for a job that runs `git tag` or `git describe`.

## Ruled out

- The user's global git config and identity are visible to steps: ADR 0139, ADR 0175 (nc9 is a request).
- In the default mode a commit makes the next `actions/checkout` fail: ADR 0040.
- `job.global` of nc-ident: a `git config --global` of an earlier job is seen: ADR 0175.
- `checkout ... fatal: bad object HEAD` after the test repository was made again at the same path: #1030.

## Not verified

- SSH on the host: the test machine has no `ssh`, `ssh-keygen` or `ssh-agent`; only in a container.
- `lci push` (not allowed in this round), macOS, Windows, `--hosted`.
- `gpg.format=ssh` or a signing key in the config of the user that works without a prompt: a bot commit would get the signature of the user (from the design, not run).
- `git maintenance start` and `git config --system`: they write crontab and `/etc` of the test machine.

## Auxiliary refs to delete

`fx/nc-release-base`, `fx/nc-backport-base`, `fx/nc-patch-base` and `fx/nc-regen-base` (made by `pp_pub.py`). No tag was pushed.

## Filing (orchestrator)
- nc1-nc9 are #1071-#1079, all repeated with a private HOME; comments on #209 (repeated: 1 key after run 1, 2 after run 2) and #1038 (repeated: 6 of 24 runs).
