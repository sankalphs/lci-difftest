# NJ: state that outlives a run, upgrades and two lci processes, lci main e0abca6

Linux only (Ubuntu 24.04 host). Builds: 5b2d0a9 (old), 138b83f2 (in between), e0abca6 (main).

## 1. Linked worktrees: `lci run --failed` takes the failed jobs of the newest run of ANY worktree: `ok: true`, exit 0 while the job that failed in this worktree is still broken; `lci logs` and `lci trace` show the run of the other branch

- Key nj1. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

Two linked worktrees of one clone are the usual setup for two coding agents. They share the state directory, and "the last run" is the last run of the repository, not of this worktree.

Minimal workflow (fixture `nj-min-worktree`):

```yaml
name: nj-min-worktree
on: push
jobs:
  api:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: grep -qx ok api.txt
  web:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: grep -qx ok web.txt
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51398003449: job `api` is red at this commit, `web` is green.

**Actual (lci):** worktree 1 runs (`api` fails), then worktree 2 runs another commit (`web` fails). In worktree 1 `lci run --failed --json` gives `ok: true`, exit 0, with `api` = `skip:not-selected` and `web` = success. No warning says that the list of failed jobs is from another commit and branch. The result is partial (`full: false`), so the guard does not accept it; but the fix loop of AGENTS.md (run, fix, `run --failed`) reports that the fix works although the job never ran.

Also from the same cause:

- when the last run of worktree 2 passed, worktree 1 gets `usage.no_failed_jobs`;
- `lci logs api` in worktree 1 prints the log of worktree 2 (success), and `lci trace` and `--rerun last` take the run of worktree 2. (`failures[].hint` names `--run <id>`, so the hints are right.)

**Likely cause:** `latestRootRun` (`internal/cli/record.go`) returns the newest run with the same workflow root; `findRun` and `selectFailed` (`internal/cli/cmd_run.go`) do not compare the commit, the branch or the worktree. #737 added a commit check for the kept matrix legs only. A run record could name its worktree, and "last" could prefer it.

**Repro**

```sh
git clone -q -b fx/nj-min-worktree https://github.com/sankalphs/lci-difftest.git r && cd r
git switch -qc fix-web
git worktree add -q -b other ../wt
( cd ../wt && echo ok > api.txt && echo bad > web.txt && git commit -qam "other work" )
lci run --json > /dev/null                  # this worktree: api fails, web passes
( cd ../wt && lci run --json > /dev/null )  # the other worktree: web fails, api passes
lci run --failed --json; echo "exit $?"     # this worktree again: api is still broken
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not "(main only)".

## 2. --isolate: `git commit` of the edits while a run goes on: later jobs check out the OLD commit without the edits, and the run is green with no warning (false green)

- Key nj2. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

The run starts with an uncommitted edit, and the user (or an agent) commits this edit before the run ends.

Minimal workflow (fixture `nj-min-commitrun`):

```yaml
name: nj-min-commitrun
on: push
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::lint=$(cat price.txt)"
          # local test only: hold the first job until the test script has committed
          if [ -n "$NJ_GATE" ]; then touch "$NJ_GATE/in"; for i in $(seq 200); do [ -e "$NJ_GATE/go" ] && break; sleep 0.1; done; fi
  test:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::test=$(cat price.txt)"
          test "$(cat price.txt)" = 10
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51398011786 (the commit with the edit): `DIFF::lint=11`, `DIFF::test=11`, job `test` is red.

**Actual (lci):** `DIFF::lint=11`, `DIFF::test=10`, `ok: true`, `full: true`, exit 0, `warnings` empty; 10 of 10 tries. Job `lint` tested the edit, job `test` tested the commit before it. A fresh run is red. `lci watch --isolate` prints `"ok":true` for the same case and starts no second run, because no file changed.

Without `--isolate` lci sees it: the checkout of `test` fails with "the workspace HEAD is ..., not the tested commit ... (the work tree changed during the run)". `lci status` refuses the isolated run later (`guard.sha_mismatch`), so only the result of `run` and `watch` is wrong.

**Likely cause:** `readOverlay` (`internal/shims/overlay.go`): `if err != nil || head != sha { return ov, nil }` returns an empty overlay when HEAD moved, and nothing reports it. ADR 0121 copies the edits "when the tested commit is HEAD"; for a run that started dirty, a moved HEAD should fail the checkout as in the shared mode.

**Repro**

```sh
git clone -q -b fx/nj-min-commitrun https://github.com/sankalphs/lci-difftest.git r && cd r
echo 10 > price.txt; git commit -qam "good price"
echo 11 > price.txt                         # the edit with the bug, not committed
export NJ_GATE=$(mktemp -d)                 # job 1 waits for $NJ_GATE/go
lci run --isolate --json > ../out.json & p=$!
while [ ! -e "$NJ_GATE/in" ]; do sleep 0.1; done
git commit -qam "new price"; touch "$NJ_GATE/go"
wait $p; echo "exit $?"; cat ../out.json
unset NJ_GATE; lci run --isolate --json > /dev/null; echo "fresh run: exit $?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not "(main only)".

## 3. (main only) Two lci runs at once (also of two repositories): the end of one run takes `git config --global user.name` away from the running steps of the other (false red), and the user keeps `release-bot` in `~/.gitconfig` for good while the warning says "put it back as it was"

- Key nj3. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

Two runs that overlap share `~/.gitconfig`. Each run reads the file before its first step and writes these bytes back at its end.

Minimal workflow (fixture `nj-min-homefile`):

```yaml
name: nj-min-homefile
on: push
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          git config --global user.name "release-bot"
          git config --global user.email "bot@example.invalid"
          # local test only: hold the run open between two steps
          if [ -n "$NJ_GATE" ]; then touch "$NJ_GATE/in"; for i in $(seq 200); do [ -e "$NJ_GATE/go" ] && break; sleep 0.1; done; fi
      - run: |
          echo "DIFF::name=$(git config --global user.name)"
          test "$(git config --global user.name)" = release-bot
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51397994060: green, `DIFF::name=release-bot`. Each job has its own home.

**Actual (lci):** run A starts, run B starts, A ends, B ends:

1. The end of A writes the old file back while B is between two steps: `DIFF::name=me`, B is red. 10 of 10 tries. It also happens when A is a run of another repository that never calls `git config`.
2. B read the file after A had changed it, so B "restores" the setting of A. After both runs the global config of the user has `user.name = release-bot`, and also the `url.<...>.insteadOf` of a job that sets one. 10 of 10 tries. The next commits of the user have the wrong author, no later run repairs it, and the warning says "lci put it back as it was after the run".

**Known text:** ADR 0144 names the overlap ("Two runs at once can keep a file of the other run ... rare; a lock across runs would cost more than it saves"). That was written for files such as `~/.gemrc`. ADR 0175 added `~/.gitconfig`, which most release jobs write and each commit of the user reads, and two agents or a pre-push hook next to a run make the overlap common. The red run (1) is not in the ADR. Related: #1076 (one run that is killed).

**Likely cause:** `guardHome` / `restoreHome` (`internal/runner/homefiles.go`): the copy is per process, there is no lock or shared record between processes, and `restoreHome` also writes when no step of its own run changed the file.

**Repro**

```sh
export HOME=$(mktemp -d)                    # do not test with your own home
git config --global user.name me; git config --global user.email me@example.invalid
git clone -q -b fx/nj-min-homefile https://github.com/sankalphs/lci-difftest.git a && git clone -q a b
mkdir ga gb; D=$PWD
( cd a && NJ_GATE=$D/ga lci run --json > ../a.json ) & a=$!
while [ ! -e ga/in ]; do sleep 0.1; done
( cd b && NJ_GATE=$D/gb lci run --json > ../b.json; echo "b: exit $?" ) & b=$!
while [ ! -e gb/in ]; do sleep 0.1; done
touch ga/go; wait $a; touch gb/go; wait $b
git config --global user.name               # GitHub: nothing of a job stays; expected here: me
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only) for the red run: 138b83f2 passes and leaves the file as it was in both cases; the change came with 377baf10 (ADR 0175). 5b2d0a9 has no restore at all and leaves the setting in the file.

## 4. After an upgrade, `lci status` is "ready" with a pass of the older lci: the run record does not name its lci version, though the leg cache does (false green)

- Key nj4. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

A pass that an older build made under older rules counts for the guard of the new build.

Minimal workflow (fixture `nj-min-oldpass`):

```yaml
name: nj-min-oldpass
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: prod
      url: ${{ fromJSON(steps.u.outputs.json).url }}
    steps:
      - id: u
        run: echo "json=not json" >> "$GITHUB_OUTPUT"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51397978946: red (the environment url is not valid).

**Actual (lci):** the old build passes this workflow (a bug that main has fixed). After the upgrade `lci status --local` of the new build prints `passed locally on linux: 1 job` and `post   ready`, though a run of the new build is red. By the code `lci post` uses the same check (`guard.Local`); I did not run `lci post`. `lci push` makes its own run and is not affected.

**Likely cause:** `result.json` and `last/<sha>.json` (`internal/cli/record.go`) have no field for the lci version, so `guard.Local` (`internal/guard/guard.go`) cannot compare it. The key of the leg cache has the version and the commit of the build for this reason (ADR 0011).

**Repro** (`lci-old` is a build of 5b2d0a9, `lci` is main)

```sh
git clone -q -b fx/nj-min-oldpass https://github.com/sankalphs/lci-difftest.git r && cd r
lci-old run --json > /dev/null; echo "old build: exit $?"
lci status --local                          # the new build, no run of its own
lci run --json > /dev/null; echo "new build: exit $?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 also accepts a record of 5b2d0a9.

## 5. `lci status` is "ready" on `main` after a fast-forward merge of a branch that passed: the workflows with `branches: [main]` never ran (false green)

- Key nj5. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

The run record is found by the commit only. A fast-forward merge keeps the commit, but another set of workflows runs for the new branch.

`lint.yml` of the fixture (`on: push`) has one job that passes. `release.txt` has `version=1`.

Minimal workflow (fixture `nj-min-ffbranch`):

```yaml
name: release
on:
  push:
    branches: [main, 'fx/nj-min-ffbranch']   # the second name is the test branch of this fixture
jobs:
  release-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: grep -qx 'version=2' release.txt
```

**Expected (GitHub):** a push to the release branch starts both workflows: https://github.com/sankalphs/lci-difftest/actions/runs/51398432357 (`release.yml`) is red, https://github.com/sankalphs/lci-difftest/actions/runs/51398432642 (`lint.yml`) is green.

**Actual (lci):** on `feature` only `lint.yml` runs: green. After `git merge --ff-only` on `main`, `lci status --local` prints `HEAD ... (main) clean`, `passed locally on linux: 1 job`, `post   ready`. A run on `main` is red (`release-check`). By the code `lci post` uses the same check; I did not run it. `lci push` makes its own run and is not affected.

**Limit:** a commit status on GitHub belongs to the commit, so a status that was posted from `feature` also shows on `main`. The part that lci can fix is the answer of `status` and `post` on the new branch.

**Likely cause:** the record (`internal/cli/record.go`) does not keep the branch or tag of the run, and `guard.Local` compares the commit and the tree only. #224 was the same kind of gap for the event.

**Repro**

```sh
git clone -q -b fx/nj-min-ffbranch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch -m main && git switch -qc feature && git commit -q --allow-empty -m work
lci run --json > /dev/null; echo "feature: exit $?"
git switch -q main && git merge -q --ff-only feature
lci status --local
lci run --json > /dev/null; echo "main: exit $?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not "(main only)".

## 6. (main only) (low, Linux) Steps start through the path of the lci binary: when lci is removed, moved or downgraded during a run, every later step fails

- Key nj6. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

On Linux each step now starts as `<path of lci> __lci-step-helper__ ...`. The path is looked up again for each step.

Minimal workflow (fixture `nj-min-binswap`):

```yaml
name: nj-min-binswap
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::one=1"
          # local test only: hold the step until lci is replaced
          if [ -n "$NJ_GATE" ]; then touch "$NJ_GATE/in"; for i in $(seq 200); do [ -e "$NJ_GATE/go" ] && break; sleep 0.1; done; fi
      - run: echo "DIFF::two=2"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51397986421: green.

**Actual (lci):** the binary is removed while step 1 runs; step 2 fails with "shell bash at /usr/bin/bash could not start: fork/exec .../bin/lci: no such file or directory". When 138b83f2 or 5b2d0a9 is moved over the path (what `scripts/install.sh` does), step 2 fails with `error: unknown command "__lci-step-helper__" [usage.unknown_command]`. When the same main build is moved over it, the run is green. The text blames the shell or the step, not the replaced binary. A newer build in place also means that one run uses two builds.

**Likely cause:** `internal/executor/spawn_unix.go` keeps the text of `os.Executable()`. `/proc/self/exe` (or an open file descriptor) names the running binary also after a rename or a remove.

**Repro**

```sh
git clone -q -b fx/nj-min-binswap https://github.com/sankalphs/lci-difftest.git r && cd r
mkdir ../bin && cp "$(command -v lci)" ../bin/lci
export NJ_GATE=$(mktemp -d)
../bin/lci run --json --no-cache > ../out.json & p=$!
while [ ! -e "$NJ_GATE/in" ]; do sleep 0.1; done
rm ../bin/lci; touch "$NJ_GATE/go"
wait $p; echo "exit $?"; cat ../out.json
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only): 138b83f2 and 5b2d0a9 have no step helper and pass. `lci watch` was not tested; it uses the same code.

## 7. (main only) (low) After an upgrade, `lci run --failed` keeps matrix legs of a run of the older lci without their outputs: the job below gets an empty `needs.<job>.outputs`

- Key nj7. OS: linux.
- Duplicate check: `dd.py` and findings/issues-p*.json, issues-n*.json: no match.

The older build does not store the outputs of the legs. The new build keeps the passed legs of this run all the same.

Minimal workflow (fixture `nj-min-oldfailed`):

```yaml
name: nj-min-oldfailed
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix: {part: [api, web]}
    outputs:
      api: ${{ steps.b.outputs.api }}
    steps:
      - id: b
        run: |
          echo "DIFF::built=${{ matrix.part }}"
          if [ ${{ matrix.part }} = api ]; then echo "api=v7" >> "$GITHUB_OUTPUT"; fi
      # a flaky step of the other leg: fails in the first run only (local test)
      - if: matrix.part == 'web'
        run: |
          if [ -n "$NJ_GATE" ]; then [ -e "$NJ_GATE/second" ] || { touch "$NJ_GATE/second"; exit 1; }; fi
  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::deploy=[${{ needs.build.outputs.api }}]"
      - run: test "${{ needs.build.outputs.api }}" = v7
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51398019563: green, `DIFF::deploy=[v7]`.

**Actual (lci):** 5b2d0a9 runs first and leg `web` fails. `lci run --failed` of main keeps leg `api` as `success:cached`, `DIFF::deploy=[]`, and `deploy` is red. A full run is green. There is no warning. With `if: needs.build.outputs.api != ''` on a `deploy` job that fails, the job is skipped and `--failed` is `ok: true`, exit 0, while a full run is red (tested with lci only).

**Likely cause:** `keptLegs` (`internal/cli/cmd_run.go`) reads `rec.LegOutputs[...]` without a check that the record has `leg_outputs`. A record without the field should keep no leg.

**Repro** (`lci-old` is a build of 5b2d0a9, `lci` is main)

```sh
git clone -q -b fx/nj-min-oldfailed https://github.com/sankalphs/lci-difftest.git r && cd r
export NJ_GATE=$(mktemp -d)                 # makes the leg "web" fail in the first run only
lci-old run --json > /dev/null
lci run --failed --json; echo "exit $?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only): 5b2d0a9 runs all legs again. 138b83f2 behaves as main. A record of 138b83f2 has the outputs, so that upgrade is fine.

## Low candidates, no issue proposed

- Two builds at once with one HOME (5b2d0a9 and main, `remote_actions: true`): the layouts of the action cache differ and each build deletes the entry of the other. 5 of 20 runs failed ("has no action.yml", "copy the action for the job: lstat ..."). 138b83f2 with main and main with main: 0 of 20 each. One after the other is fine.
- `--actions-cache persist`: a cut or empty archive in `actions-cache/entries` makes each later restore fail ("unexpected EOF") until `lci cache clean --actions`. ADR 0102 wants the error of the step; only the missing repair is a gap. It needs a damaged disk or a crash; no GitHub run.
- A cut or empty `result.json` of the newest run: `--failed`, `logs`, `trace` and `--rerun last` give `internal.error` until the next `lci run`.

## Fixtures

| Fixture | GitHub run | GitHub | lci alone | Finding |
|---|---|---|---|---|
| nj-min-worktree | https://github.com/sankalphs/lci-difftest/actions/runs/51398003449 | failure | same | nj1 (needs the repro script) |
| nj-min-commitrun | https://github.com/sankalphs/lci-difftest/actions/runs/51398011786 | failure | same | nj2 (needs the repro script) |
| nj-min-homefile | https://github.com/sankalphs/lci-difftest/actions/runs/51397994060 | success | same | nj3 (needs the repro script) |
| nj-min-oldpass | https://github.com/sankalphs/lci-difftest/actions/runs/51397978946 | failure | same | nj4 (needs the repro script) |
| nj-min-ffbranch | https://github.com/sankalphs/lci-difftest/actions/runs/51398432357 https://github.com/sankalphs/lci-difftest/actions/runs/51398432642 | failure, success | same | nj5 (needs the repro script) |
| nj-min-binswap | https://github.com/sankalphs/lci-difftest/actions/runs/51397986421 | success | same | nj6 (needs the repro script) |
| nj-min-oldfailed | https://github.com/sankalphs/lci-difftest/actions/runs/51398019563 | success | same | nj7 (needs the repro script) |

## Ruled out / matched

- Builds in turn on one clone (shared, `--isolate`, persist): leg cache is separate per build; slots, artifacts, actions/cache archives, tool cache, python template, action clones, `--failed`, `status` and `logs` read across builds. `init` keeps the text of the user; `hook install` updates the script of the other build. The keys of `.lci.yml` are the same in 5b2d0a9 and main, so an unknown key across builds could not be tested.
- Two processes, 10 rounds each, 0 failures: cold remote action, checkout and cache with `persist` (one clone and two clones); cold python 3.11 and node 20.18.0; `npm-ci-snapshot`; `git push` with the pre-push hook during a run; `concurrency` with 3 processes (running, cancelled, pending as on GitHub).
- The holder of a concurrency group killed with SIGKILL: the waiting run starts. 1 try.
- One of three runs stopped with INT, TERM or KILL, shared and `--isolate`, 4 rounds each: files, GITHUB_ENV and background processes of the other runs are untouched.
- `cache clean --actions`, `--legs`, `--runs` during a run with persist and artifacts: 3 rounds each, no failure.
- `lci watch` with `lci run` next to it and edits: right results.
- `.git` layouts: separate git dir, bare clone with worktree, core.worktree, `.git` symlink, linked objects and config, alternates; repository on another file system (/dev/shm).
- mv, swap (only #1030), cp -r, renamed branch, changed remote, `git gc --prune=now`, `git clean -fdx`.
- Damaged state files and damaged slots: lci recovers, except garbage in `.git/shallow` of a slot (made by hand, same kind as #1030).

## Not verified

- `lci post`, `lci push` (not allowed); state of another user; changed HOME; backup with old times; future run ids; a real jj repository (jj is not installed, only a detached HEAD was run); `roots` in the actions-cache index after a downgrade; two artifact runs that wait for one slot, forced.
- python.org, releases.astral.sh and ci.dot.net are refused by the proxy.

## Filing (orchestrator)
- nj1-nj7 are #1115-#1121. All repro scripts repeated on 5b2d0a9, 138b83f2 and e0abca6 with the same results.
