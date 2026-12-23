# NE: the edit loop (lci watch, init, hook, edit histories, watchers in steps), lci main e0abca6

Linux only (Ubuntu 24.04 host). Written by `findings/ne_write.py`.

## 1. `lci hook install`: the pre-push hook tests the working tree, not the commits that git pushes: a push of a broken commit passes when the fix is not committed or when another branch is checked out (false green)

- Key ne1. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-hookpush`; the committed `a.txt` is `bad`):

```yaml
name: ne-min-hookpush
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          echo "DIFF::a=$(cat a.txt)"
          grep -qx good a.txt
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51389619540: the pushed commit fails, `DIFF::a=bad`. The hook is there to stop this push (ADR 0051: "a human who runs plain `git push` should not push code that fails locally").

**Actual (lci):** the hook runs `lci run` in the current working tree. It reads the refs that git gives on stdin, but uses them only for the chained hook. No warning in these cases:

| state | `git push` | hook | what arrives |
|---|---|---|---|
| fix saved in `a.txt`, not committed | `git push origin HEAD` | `1/1 jobs passed` | `a.txt` = `bad` |
| branch `good` checked out, `main` is broken | `git push origin main` | `1/1 jobs passed` | `a.txt` = `bad` |
| branch with the broken commit checked out | `git push origin good` | failed, push blocked | nothing (false red) |

The first case is the usual one: fix the file, forget to commit it, push. `lci push` refuses a dirty tree and isolates, so only the plain `git push` has the gap.

**Likely cause:** `internal/hook/hook.go` `Script`: the last line is `exec "$pm" run`; `$input` (local ref, local sha, remote ref, remote sha) does not reach lci. The hook could refuse, or at least warn, when a pushed sha is not HEAD or when the tree is dirty.

**Repro**

```sh
git clone -q -b fx/ne-min-hookpush https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-hookpush
git init -q --bare ../r.git && git remote set-url --push origin "$PWD/../r.git"
lci hook install
echo good > a.txt                    # the fix, not committed
git push origin HEAD; echo "rc=$?"   # 1/1 jobs passed, rc=0
git show HEAD:a.txt                  # bad
git commit -qam fix && git push origin HEAD~1:refs/heads/old; git -C ../r.git show old:a.txt   # passes, bad
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. `lci hook install`: the pre-push hook also runs, and blocks, pushes that start no workflow on GitHub: delete a branch, nothing to push, a branch without workflow files (gh-pages), and with a global `core.hooksPath` every other repository of the user

- Key ne2. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Fixture `ne-min-hookpush` (one workflow, `on: push`, that fails at HEAD).

**Expected (GitHub):** a deleted branch and a push of no new ref start no push run of `on: push`, and a branch without `.github/workflows` has nothing to run (https://github.com/sankalphs/lci-difftest/actions/runs/51389619540 is the only run of the fixture). So the hook has nothing to check and the push must go on.

**Actual (lci):**

| command | result with the hook |
|---|---|
| `git push origin :other` (delete), work tree red | all workflows run, push blocked, rc 1 |
| `git push origin main` with nothing to push, work tree red | all workflows run, rc 1 (without the hook: `Everything up-to-date`, rc 0) |
| `git push origin gh-pages` from a worktree with the site branch | `error: no workflow files in <path>/.github/workflows [config.no_workflows]`, push blocked, rc 1 |
| `git config --global core.hooksPath ~/ghooks`, then `lci hook install` in one repository | the hook goes to `~/ghooks/pre-push` with no word that it is global; every push in every other repository without workflows is blocked with `config.no_workflows`, and in the ones with workflows lci runs |

`git push --no-verify` is the only way out, and it also turns off the other hooks.

**Likely cause:** `internal/hook/hook.go` `Script` runs `lci run` always. An empty `$input` means "nothing to push", a local sha of only zeros means "delete". `Install` writes to `git rev-parse --git-path hooks` also when that folder is outside the repository; and a repository without workflows has nothing to test, so the hook should let the push go.

**Repro**

```sh
git clone -q -b fx/ne-min-hookpush https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-hookpush
git init -q --bare ../r.git && git remote set-url --push origin "$PWD/../r.git"
git push -q origin HEAD:other HEAD
lci hook install
git push origin :other; echo "rc=$?"     # runs the workflow, blocked
git push origin HEAD; echo "rc=$?"       # nothing to push, blocked
git worktree add -q --orphan -b gh-pages ../site && cd ../site
echo hi > index.html && git add -A && git commit -qm site
git push origin gh-pages; echo "rc=$?"   # no workflow files, blocked
# global hooks folder (use a private HOME)
git config --global core.hooksPath "$HOME/ghooks" && cd ../r && lci hook install
git init -q ../plain && cd ../plain && git commit -q --allow-empty -m x && git push ../r.git HEAD:refs/heads/p; echo "rc=$?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. `lci hook install --chain` with husky 9: the pre-push hook of the user (`.husky/pre-push`) never runs again, without a message, and the next `npm ci` (also the one in the lci run) removes the lci hook

- Key ne3. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-husky`: `husky` 9.1.7 with `"prepare": "husky"`, and a `.husky/pre-push` that exits 1):

```yaml
name: ne-min-husky
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci
      - run: echo "DIFF::test=ok"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51387001736 (green; the workflow is only there so that the hook has something to run). On the machine of the user, ADR 0051 says of `--chain`: "keeps the hook and runs it first"; the push must stop with `husky pre-push: secret scan failed`, as before `lci hook install --chain`.

**Actual (lci):** husky 9 sets `core.hooksPath=.husky/_`, so `lci hook install` finds `.husky/_/pre-push`, refuses, and gives the hint `--chain`. With `--chain` two things go wrong:

1. **The hook of the user is off.** `--chain` renames `.husky/_/pre-push` to `pre-push.lci-chained`. The husky script finds the script of the user by its own file name: `n=$(basename "$0")`, `s=$(dirname "$(dirname "$0")")/$n`, `[ ! -f "$s" ] && exit 0`. It now looks for `.husky/pre-push.lci-chained`, does not find it, and exits 0. The push goes out, and lci says `installed ... (with the earlier hook pre-push.lci-chained)`.
2. **The hook of lci goes away.** `npm ci` and `npm install` run `prepare`, and `husky` writes `.husky/_/pre-push` again. The `npm ci` step of the first `lci run` (default mode, the working tree of the user) already does this: after one `git push` the lci hook is gone and nobody is told.

Hook scripts that find their work by `$0` are the general case (husky, multi-call hook dispatchers such as `run-parts "$0.d"`). Hooks that name their type in the script (git-lfs) are fine.

**Likely cause:** `internal/hook/hook.go` `Script` / `Install`: the chained copy runs under another `$0`. It could be kept in a subfolder with the same file name, but husky reads its parent folder too; for `core.hooksPath` that ends in `.husky/_`, the right place for lci is a line in `.husky/pre-push`, which survives `npm ci` (install could refuse there and say so).

**Repro**

```sh
git clone -q -b fx/ne-min-husky https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-husky
git init -q --bare ../r.git && git remote set-url --push origin "$PWD/../r.git"
npm ci                                   # sets core.hooksPath=.husky/_
git push origin HEAD; echo "rc=$?"       # husky pre-push: secret scan failed, rc=1
lci hook install                         # refused, hint: --chain
lci hook install --chain
git push origin HEAD; echo "rc=$?"       # 1/1 jobs passed, rc=0: the user hook did not run
head -3 .husky/_/pre-push                # the husky file again: the lci hook is gone
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. `lci run` and `lci watch` take `.git/index.lock` in the repository of the user: a `git add`, `git commit` or `git rebase` at the same time fails with "Unable to create index.lock: File exists", and a rebase stops half way

- Key ne4. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-indexlock`; any workflow does it):

```yaml
name: ne-min-indexlock
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ok=1"
```

**Expected:** GitHub runs in its own clone (https://github.com/sankalphs/lci-difftest/actions/runs/51387009831). A tool that works in the background in the repository of the user must not break his git commands; git has `GIT_OPTIONAL_LOCKS=0` for this (git-status(1), "Background Refresh"), and editors set it.

**Actual (lci):** each run starts `git status` (clean check at the start and the end, plan, watch) without `GIT_OPTIONAL_LOCKS=0`. `git status` then holds `.git/index.lock` while it looks at the working tree and writes the refreshed index. Measured in a repository with 4000 small files:

| at the same time as lci | failed |
|---|---|
| `lci watch`; save a file, `git commit -am` 0.3 to 0.65 s later | 2 of 35 commits |
| `lci run` in a loop; `git add -A && git commit` in a loop | 10 of 161 |
| the same with `GIT_OPTIONAL_LOCKS=0` in the environment of lci | 0 of 216 |
| `lci run` in a loop; `git rebase` of 12 commits | 5 of 12 rebases stopped |

```
fatal: Unable to create '<repo>/.git/index.lock': File exists.
Another git process seems to be running in this repository, e.g. an editor opened by 'git commit'. ...
hint: Could not execute the todo command
hint:     pick 7b56f1c r10
hint: It has been rescheduled; ...
```

The commit does not happen, and the rebase stays open in the middle. "Save, then commit" is the normal use of `lci watch`: the run starts one interval (1 s by default) after the save, about when the user commits. An agent that commits while `lci run` works in the background has the same problem. The lock is held longer in a larger tree.

**Likely cause:** `internal/git/git.go` `hostRun`: `Env: []string{"GIT_TERMINAL_PROMPT=0", "LC_ALL=C"}` has no `GIT_OPTIONAL_LOCKS=0`.

**Repro**

```sh
git clone -q -b fx/ne-min-indexlock https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-indexlock
mkdir d && for i in $(seq 4000); do echo x > d/f$i; done && git add -A && git commit -qm files
(for i in $(seq 60); do lci run --no-cache; done) >/dev/null 2>&1 &
for i in $(seq 120); do echo $i > a.txt; touch d/*; git add -A && git commit -qm c$i || echo "FAILED $i"; done
# again with GIT_OPTIONAL_LOCKS=0 before lci run: no failure
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. `lci watch` starts itself again without an end when a step writes a file with a new name in each run (`junit-<time>.xml`, `.coverage.<host>.<pid>`), or when two workflows write into the paths of each other

- Key ne5. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-watchloop`; `reports/` is not in `.gitignore`):

```yaml
name: ne-min-watchloop
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          mkdir -p reports
          echo '<testsuite/>' > "reports/junit-$(date +%s%N).xml"
          echo "DIFF::reports=$(ls reports | wc -l)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51385485860: one run for the push. ADR 0118 wants the same of watch: "otherwise a run that writes a counter or a timestamp would start itself again and again", and at most "one more run".

**Actual (lci):** `lci watch` never comes to rest: 40 runs in 15 s, with nobody at the keyboard, and one more file in the tree of the user for each. Each `watch.change` has `during_run: true` and one new file:

```
watch.change files=["reports/junit-1798043680785875413.xml"] during_run=true
watch.run    run=2 ok=true
watch.change files=["reports/junit-1798043681164018120.xml"] during_run=true
...
```

- The same with a file name that holds a process id (as `coverage run -p` does with `.coverage.<host>.<pid>.<random>`; tested with a one-line Python script that writes such a name): 33 runs in 15 s.
- A file with one fixed name and new content (`date > out.txt`) stops after 2 runs, as the ADR says.
- Two workflows with path filters: `a.yml` (`paths: [src/a/**, gen/b/**]`) writes `gen/a/out.txt`, `b.yml` (`paths: [src/b/**, gen/a/**]`) writes `gen/b/out.txt`, both with a time in the file. After one edit in `src/a` and one in `src/b`, watch runs `a.yml`, `b.yml`, `a.yml`, ... : 31 runs in 12 s. On GitHub a run pushes nothing, so there is no loop.

For a job that costs money, sends mail or runs for minutes, this keeps the machine busy until the user looks.

**Likely cause:** `internal/cli/cmd_watch.go` `runWatch`: `wrote` holds the paths that the last run changed, and only the same path in the next run is left out. A new name is never in it, and with narrowed runs `wrote` has only the files of the last workflow. A limit on follow-up runs in a row (no edit from outside between them), or a set that grows until a change comes while no run is active, stops all three.

**Repro**

```sh
git clone -q -b fx/ne-min-watchloop https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-watchloop
timeout 15 lci watch --json --interval 300 | grep -c '"event":"watch.run"'   # about 40
ls reports | wc -l
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. `lci watch` does not see `chmod` during a run: after `chmod +x tool.sh` it stays red, after `chmod -x` it stays green (false green)

- Key ne6. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-watchmode`; `tool.sh` is committed without the executable bit):

```yaml
name: ne-min-watchmode
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: ./tool.sh
  slow:
    if: always()
    needs: test
    runs-on: ubuntu-latest
    steps:
      - run: sleep 4
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51385497713: `./tool.sh` fails with exit code 126 (`Permission denied`). A commit with the other mode gives the other result.

**Actual (lci):** the step fails, the user sees `Permission denied` and runs `chmod +x tool.sh` while job `slow` still works. After the run watch waits; no `watch.change` comes, also not at the full scan. The last `watch.run` stays `ok: false`, while a new `lci run --no-cache` of the same tree is green (5 of 5). The other direction is a false green: `tool.sh` is 755, `chmod -x` during the run, watch stays `ok: true`, a new run fails (5 of 5). A `chmod` while no run is active is seen.

The same happens when a file is replaced during the run by a symlink to a file with the same bytes (`cp cfg shared; ln -sf shared cfg`): a job that checks for a regular file is not run again.

**Likely cause:** `internal/fswatch/contents.go` `Contents.Changed`: the stamp moved (ctime), then `hashFile` compares only the bytes, through the symlink (`os.Open`). `Stamp` and `hashed` do not have the mode or the file type.

**Repro**

```sh
git clone -q -b fx/ne-min-watchmode https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-watchmode
lci watch --json --interval 300 > ../w.ndjson & sleep 2.5
chmod +x tool.sh          # job slow still runs
sleep 8; grep -c watch.change ../w.ndjson; grep -o '"ok":[a-z]*' ../w.ndjson | tail -1    # 0 changes, ok false
kill -INT $!; lci run --no-cache    # 2/2 jobs passed
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 7. (low) `lci watch` does not see changes that lci itself counts as input: a new HEAD with the same files (`git commit --amend`, `git switch -c release-1`), the `secret_file`, an ignored `.lci.yml`: the last result stays green

- Key ne7. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-watchinputs`):

```yaml
name: ne-min-watchinputs
on: push
jobs:
  lint-message:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          echo "DIFF::subject=$(git log -1 --format=%s)"
          ! git log -1 --format=%s | grep -q WIP
  release-check:
    if: startsWith(github.ref_name, 'release')
    runs-on: ubuntu-latest
    steps:
      - run: exit 1
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51387020834 (green for this commit message and branch). The commit message and the branch name decide the result: a push with the subject `WIP: x` fails `lint-message`, a branch `release-1` runs `release-check`.

**Actual (lci):** `lci watch` runs once, green. Then:

| change | `watch.change` | next `lci run` (cache on) |
|---|---|---|
| `git commit --amend -m 'WIP: x'` | none in 40 s | `lint-message` fails |
| `git switch -c release-1` | none | `release-check` fails |
| new value in `secret_file: .env` (ignored by git, as it must be) | none | runs again with the new value |
| edit of `.lci.yml` when git ignores it | none | runs again with the new `vars` |

(5 of 5 for the first two.) The leg cache has all four in its key (commit, branch, HMAC of the secret values, `env` and `vars` of an ignored `.lci.yml`; ADR 0037), so `lci run` knows that the old result does not count any more, and watch does not. The description of the command says "waits for a change of a file that git tracks or does not ignore", so the first two are a gap in the design; but it also says "A change in .github or .lci.yml runs all", without the exception for an ignored `.lci.yml`. A commit of the tested edits is not run either, so `lci status` has `local: null` and `guard.sha_mismatch` for HEAD although watch is on.

**Likely cause:** `internal/fswatch/watcher.go` `gitDirKind`: `HEAD` and the branch ref are `pathSkip`; an `index` event makes a full scan, but the scan compares only file stamps. `internal/cli/cmd_watch.go` gives the watcher no other files (`secret_file`, `.lci.yml`).

**Repro**

```sh
git clone -q -b fx/ne-min-watchinputs https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-watchinputs
lci watch --json --interval 300 > ../w.ndjson & sleep 3
git commit -q --amend -m 'WIP: x'; sleep 5
grep -c watch.change ../w.ndjson      # 0
kill -INT $!; lci run                 # lint-message fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 8. `lci init --triggers --write` on a release workflow (`on: push: tags:`): a tag no longer starts it on GitHub, and from then on each `lci run` on any branch runs the publish job on the machine of the user

- Key ne8. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ne-min-tagrelease`, next to a normal `ci.yml` with `on: push`):

```yaml
name: release
on:
  push:
    tags: ["v*"]
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::publish=${{ github.ref_name }}"   # npm publish, gh release create, ...
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51385519653: a push to a branch runs only `ci.yml`; `release.yml` waits for a tag. lci agrees before the patch: `1/1 jobs passed`, only `ci.yml/test`. ADR 0065 promises for after the patch: "a plain `lci run --json` and `lci push --json` run the same jobs as before; dispatch-only workflows stay out of the default plan."

**Actual (lci):** `lci init --triggers --write` patches `release.yml` too:

```diff
+# lci:local-triggers push - lci runs these on this machine
 on:
-  push:
-    tags: ["v*"]
+  workflow_dispatch:
```

1. The next `lci run` on `main` runs `release.yml/publish` (`2/2 jobs passed`, `DIFF::publish=main`). A real release job has `npm publish`, `gh release create`, `docker push` or `twine upload` here, and in the default mode it runs with the login of the user (`~/.npmrc`, `gh auth`, docker). `lci push` and the pre-push hook start it as well.
2. `git push origin v1.2.0` starts nothing on GitHub any more. The command prints the diff, but no note that the release of the project is now off.

A push trigger with only `tags:` (or `tags-ignore:`) never matches a branch push, so lci does not cover it, and it should stay, as `release:` and `schedule:` do.

**Likely cause:** `internal/initcmd/triggers.go` `ManualPatch` removes each key in `replaced` (`push`, `pull_request`) without a look at its filters; `Workflow.LocalTriggers` then plans it with `filter: none` (ADR 0065). ADR 0065 names `branches` and `paths` as lost on purpose, not `tags`.

**Repro**

```sh
git clone -q -b fx/ne-min-tagrelease https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-tagrelease
lci run                               # 1/1: ci.yml/test
lci init --triggers --write && git commit -qam triggers
lci run                               # 2/2: release.yml/publish ran on the branch
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 behaves the same, so this is not "(main only)".

## 9. (main only) `lci watch --json | head -3`: watch goes on after the reader of its output is gone and runs the workflows at each save, with nobody to read it; the pipeline never ends

- Key ne9. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Fixture `ne-min-indexlock` (any workflow; GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51387009831).

**Expected:** a program whose standard output is closed ends, as `lci watch` of 5b2d0a9 does (and `tail -f`, `npm run watch`, ...).

**Actual (lci main e0abca6):** `lci watch --json | head -n 1`: `head` prints `watch.start` and exits. lci stays (5 of 5, also without `--json`), runs the workflows at each later save, and drops the events. The shell waits for the pipeline without an end. When the reader is an agent or an editor plugin that was stopped, an invisible lci keeps running the jobs in the working tree of the user until he finds the process. Only at SIGTERM it says `lci: write result: write /dev/stdout: broken pipe`.

| build | process after the reader closed | runs after 3 more saves |
|---|---|---|
| main e0abca6 | lives | 4 |
| 5b2d0a9 | ended | 1 |

**Likely cause:** main ignores SIGPIPE in the lci process, so that steps get it ignored as on GitHub (`internal/executor/proc_unix.go` `ignoreSIGPIPE`). A write to a closed standard output is then only an error, and `internal/output` `Events.Event` and the `fmt.Fprintf` calls of `internal/cli/cmd_watch.go` do not look at it. watch should stop at the first failed write.

**Repro**

```sh
git clone -q -b fx/ne-min-indexlock https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ne-min-indexlock
(lci watch --json --interval 300 & echo $! > ../pid; wait) | head -n 1 &
sleep 1; for i in 1 2 3; do echo $i > a; sleep 1.5; done
kill -0 "$(cat ../pid)" && echo "lives"; ls .git/lci/runs | wc -l      # lives, 4
kill "$(cat ../pid)"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. 5b2d0a9 ends at the first write after the reader is gone, so this is "(main only)".

## Comments for existing issues

- `ne_c966.md`: slot times and a committed generated file (false green on the first run after a source change), fixture `ne-min-slotgen`.
- `ne_c187.md`: (low) new branch, `github.event.commits` and a moved `origin/main`; cached against uncached only.
- `ne_c220.md`: a file changed and put back during a shared run; also for `lci watch`.

## What was tested

| Area | How much | Result |
|---|---|---|
| `lci watch` against a fresh `lci run --no-cache` | about 45 cases: rename save, backup save, same size and mtime, delete, new folders at once, names with a line break and non-ASCII, mode, symlink, `.gitignore`, `.gitattributes`, `.lci.yml`, broken and repaired workflow, local action, amend, reset, switch, linked worktree, symlinked root, started in a subfolder, path of 1200 characters, burst of 6000 files, folder renames, un-ignored folder, `--isolate`, `--job`, `--poll` | match, except ne5, ne6, ne7 |
| watch and signals | SIGINT, SIGTERM, SIGHUP, shared and `--isolate` | SIGINT and SIGTERM: exit 130 after 5 s, no process left; SIGHUP leaves the step process (lci has no SIGHUP handling: same cause as nc6) |
| watch options | `--max-runs`, bad `--job`, `--workflow`, `--event`, `--interval` | exit codes as documented |
| edit histories (`findings/ne_seq.py`: 20 random steps of about 60 kinds, cached against `--no-cache`, with a shrinker) | default cache 163 steps, `task_cache` 160, `task_cache` + `duplicate-legs` 160, `--isolate` 140, `--isolate` + `task_cache` 120 | match, except `ne_c187.md` |
| slot against `LCI_SLOTS=0` with the same histories, also dirty trees | 160 steps | match; a repository made again at the same path gives pv3 |
| `lci init --triggers` (`findings/ne_initfuzz.py`: random `on:` forms, comments, CRLF, mixed line ends, BOM; the patch is applied with `git apply` and compared as YAML) | 960 workflow files | the workflows keep their meaning, except ne8 |
| `lci init` (guide) | AGENTS.md as a symlink to CLAUDE.md, mode 600, open code fence, CRLF, no line end, second run | text of the user kept, second run `unchanged` |
| `lci hook` | plain, own hook with `--chain`, husky 9.1.7, `core.hooksPath` in and outside the repository, linked worktree, uninstall | ne1, ne2, ne3; uninstall puts the old hook back |
| watchers in steps (`ne-watchers`): `node --watch`, inotify through ctypes, `fs.watch` recursive, inotify on the command files, `make -q` after checkout, live reload server over two steps | shared run and 4 `--isolate` runs | match on the first run; from the second `--isolate` run on, `ne_c966.md` |

## Not filed

- `lci init --triggers` on a file with mixed line ends makes all of them CRLF, so the diff shows each line (the meaning stays).
- `lci init --triggers` stops with `patched workflow: yaml: ...` for all files when one push filter has a flow list whose items are less indented than the key (`branches: [` and then ` main` at column 1). It writes nothing.
- Watch loses the events of a folder that replaced an empty folder by a rename (`mv -T new old`) until the next full scan (30 s or more).
- An edit of the same file during two runs in a row is not seen: documented in ADR 0118. In JSON mode no event tells it.
- Uncommitted edits inside a submodule do not start a run (GitHub does not see them either).
- Empty folders and `core.autocrlf` with `task_cache` change a run but not the cache key: documented limits (ADR 0037, ADR 0103).

## Fixtures

| fixture | GitHub run | linux |
|---|---|---|
| ne-watchers | https://github.com/sankalphs/lci-difftest/actions/runs/51385474277 | MATCH (first run; the finding needs the repro steps) |
| ne-min-hookpush | https://github.com/sankalphs/lci-difftest/actions/runs/51389619540 | MATCH (first run; the finding needs the repro steps) |
| ne-min-husky | https://github.com/sankalphs/lci-difftest/actions/runs/51387001736 | MATCH (first run; the finding needs the repro steps) |
| ne-min-indexlock | https://github.com/sankalphs/lci-difftest/actions/runs/51387009831 | MATCH (first run; the finding needs the repro steps) |
| ne-min-watchloop | https://github.com/sankalphs/lci-difftest/actions/runs/51385485860 | MATCH (first run; the finding needs the repro steps) |
| ne-min-watchmode | https://github.com/sankalphs/lci-difftest/actions/runs/51385497713 | MATCH (first run; the finding needs the repro steps) |
| ne-min-watchinputs | https://github.com/sankalphs/lci-difftest/actions/runs/51387020834 | MATCH (first run; the finding needs the repro steps) |
| ne-min-tagrelease | https://github.com/sankalphs/lci-difftest/actions/runs/51385519653 | MATCH (first run; the finding needs the repro steps) |
| ne-min-slotgen | https://github.com/sankalphs/lci-difftest/actions/runs/51386991638 | MATCH (first run; the finding needs the repro steps) |

Obsolete branch to delete from another host: `fx/ne-min-hookref` (its test passed by mistake: "broken" contains "ok"; replaced by `ne-min-hookpush`).

## Filing (orchestrator)
- ne1-ne9 are #1083-#1091; comments on #966, #187, #220. All repeated with a private HOME (index.lock: 4 of 90 commits failed, 0 of 90 with GIT_OPTIONAL_LOCKS=0).
