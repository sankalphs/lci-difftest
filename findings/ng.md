# NG: limits of the machine, and repositories that reach outside their folder, lci main e0abca6

Linux only (Ubuntu 24.04 host, no docker).

## 1. `lci init` writes outside the repository when `AGENTS.md`, `.claude/skills` or `.github` is a committed link that leaves it

- Key ng1. OS: linux. Fixture: none, local only.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

No GitHub side: `lci init` is a local command. The repository only needs a committed link.

**Expected:** `lci init` changes files of the repository. A link inside it (`AGENTS.md -> CLAUDE.md`) is followed, as today; a link that ends outside the root is refused with a message.

**Actual (lci):**

| committed link | what `lci init` does |
|---|---|
| `AGENTS.md -> ../../outside.txt` | adds the lci section to the outside file and prints `updated AGENTS.md` |
| `AGENTS.md -> ../../new.txt` (target missing) | creates the outside file |
| `.claude/skills -> ../../outside` | creates `lci/SKILL.md` in the outside folder |
| `.github -> ../outside`, `lci init --triggers --write` | rewrites the outside workflow file |

The output names only the path in the repository, so the user does not see which file changed.

**Likely cause:** `internal/initcmd/guide.go` `writeFile`: `filepath.EvalSymlinks(path)` or `linkTarget(path)`, then `state.WriteFile` on the result, without a check that it is still below the root. Fix idea: compare the resolved path (for a missing file, its resolved parent) with the resolved root and refuse the rest, before the first file is written.

**Repro**

```sh
echo "my notes" > outside.txt
mkdir -p r/.github/workflows && cd r && git init -q
printf 'on: push\njobs: {a: {runs-on: ubuntu-latest, steps: [{run: echo hi}]}}\n' > .github/workflows/ci.yml
ln -s ../outside.txt AGENTS.md && git add -A && git commit -qm x
lci init               # updated AGENTS.md
wc -l ../outside.txt   # was 1 line, now 21
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". (5b2d0a9 was checked with the `AGENTS.md` link.)

## 2. `lci doctor` starts a program of the repository: `shells: {bash: tools/bash}` in `.lci.yml` runs `tools/bash --version`

- Key ng2. OS: linux. Fixture: none, local only.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

No GitHub side: `lci doctor` is a local command.

**Expected:** `doctor` only checks the machine. A user who runs it (or `list`, `plan`, `status`) in a repository that he has just cloned does not start code of that repository. `list`, `plan`, `status` and `init` keep to this.

**Actual (lci):** `doctor` starts the file that the committed `.lci.yml` names as bash.

| command | `tools/bash` started |
|---|---|
| `lci list`, `lci plan`, `lci status` | no |
| `lci doctor` | **yes** |

**Likely cause:** `internal/doctor/checks.go` `checkBash` runs `<shells.bash> --version`. Fix idea: for a path below the repository root report the path and that the file is there and executable, without the start; or say in the help that doctor starts it.

**Repro**

```sh
mkdir -p r/.github/workflows && cd r && git init -q
printf 'on: push\njobs: {a: {runs-on: ubuntu-latest, steps: [{run: echo hi}]}}\n' > .github/workflows/ci.yml
mkdir tools && printf '#!/bin/sh\necho started >> started.txt\nexec bash "$@"\n' > tools/bash && chmod +x tools/bash
echo 'shells: {bash: tools/bash}' > .lci.yml
lci plan >/dev/null; ls started.txt      # no such file
lci doctor >/dev/null; cat started.txt   # started
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. In a folder without git and workflows lci walks up and runs the workflow of any parent folder, also one that another user owns (`/tmp`), in that parent folder

- Key ng3. OS: linux. Fixture: none, local only.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

No GitHub side: this is how lci finds the repository.

**Expected:** `lci run` in a folder that is no repository says so. At least it does not take files of another user: git refuses such a parent ("detected dubious ownership"), since a shared folder such as `/tmp` can hold a `.git` or, here, a `.github/workflows` of anybody.

**Actual (lci):** `list`, `plan`, `run`, `logs` and `doctor` use the first parent with `.github/workflows` or `.lci.yml`. `lci run` runs its jobs with the parent folder as the workspace. `doctor` starts the `shells.bash` of its `.lci.yml`. `lci init` writes `AGENTS.md` and `.claude/` there. Nothing in the text output names the parent folder. Tested with a parent whose files belong to uid 65534 while lci runs as another user.

This also happens by accident: during the tests `lci run` in an empty folder below the temp directory ran a workflow that another program had left in the temp directory.

A git repository without workflow files is not affected (`config.no_workflows`).

**Likely cause:** `internal/config/config.go` `FindRoot`. ADR 0021 defines the upward search, but no ADR speaks about the owner. Fix idea: stop at a parent whose `.github`, `.lci.yml` or `.git` belongs to another user (git's `safe.directory` rule), and print the root when it is not the current folder.

**Repro**

```sh
mkdir -p shared/.github/workflows shared/me/project
printf 'on: push\njobs: {j: {runs-on: ubuntu-latest, steps: [{run: pwd}]}}\n' > shared/.github/workflows/w.yml
sudo chown -R nobody shared/.github     # the files of another user
cd shared/me/project                    # empty, no git
lci run && lci logs j                   # passes; pwd is .../shared
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 lists the parent's workflow and its doctor starts the parent's `shells.bash` too, so this is not "(main only)".

## 4. Control characters in workflow, job and step names go raw to the terminal: a workflow file can clear the screen, set the title or print lines such as `ok   lint passed` in `lci list`, `plan`, `run` and `trace`

- Key ng4. OS: linux. Fixture: ng-min-esc.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ng-min-esc`):

```yaml
name: "ci\e[2K\rfake line"
on: push
jobs:
  test:
    name: "job\e[31m\nok   lint passed"
    runs-on: ubuntu-latest
    steps:
      - name: "step\e[2J\ndone"
        run: echo "DIFF::esc=ok"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51395968473: the run is green and the API returns the names with these characters. The names are valid; the web page is no terminal. A terminal program should show them escaped, as `lci status` does and as git does for file names.

**Actual (lci):** `list`, `plan` and `trace` write the bytes as they are, and `run` does so for a step name when the step fails. `lci list | cat -v` shows `^[[2K^M`, and a line break in a name starts a new line that looks like output of lci. The same holds for `uses:` values and for names of workflow files. `--json` is correct.

The commands that people use to look at an unknown repository before they run it (`list`, `plan`) can so show something else than the file says.

**Likely cause:** the text output of `internal/cli/cmd_plan.go`, the other commands and `internal/output` print names with `%s`. Fix idea: one helper that replaces C0, DEL and C1 characters by `\x1b`-like text for every value that comes from a file.

**Repro**

```sh
git clone -q -b fx/ng-min-esc https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ng-min-esc
lci list | cat -v
lci plan | cat -v
lci run >/dev/null; lci trace | cat -v
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 `list` prints them raw too, so this is not "(main only)".

## 5. A step log that cannot be written (disk full, file size limit) loses its lines without a message: the run is green, cached and "post ready"

- Key ng5. OS: linux. Fixture: ng-min-log.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ng-min-log`):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: seq 1 60000; echo "DEPRECATION remove this before release"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51395957947: the log is complete. When lci cannot keep the log it should say so, at least as a warning of the run.

**Actual (lci):** with a file size limit (3 of 3) the log ends in the middle of the numbers, at 35985 of 60001 lines. The last line of the step is gone. `ok: true`, `warnings: []`, exit 0. The next run takes the leg from the cache, and `lci status` says `post   ready`.

On a full disk (a small tmpfs as `.git/lci`) the same happens: a step that printed 3000 lines `FAILED test ...` and exited 0 has a log without them. When space comes back during the step, later lines are written, so the log has a hole in the middle. If the disk is still full at the end, lci stops with exit 10 and a clear message, which is good.

The person or the agent who reads `lci logs` cannot know that lines are missing.

**Likely cause:** `internal/runner/output.go` (about line 863): `_, _ = io.WriteString(o.dst, line+"\n")` drops the error. `internal/runner/step.go` (about line 908) drops the one of the step summary (read in the source, not tested alone). Fix idea: keep the first write error, add it to `warnings`, and do not store the leg in the cache.

**Repro** (no root needed)

```sh
git clone -q -b fx/ng-min-log https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ng-min-log
(ulimit -f 200; lci run --json --no-cache) | grep -o '"warnings":.*'      # []
lci logs a --tail 0 | wc -l                  # 35985
lci logs a --tail 0 | grep -c DEPRECATION    # 0; without the limit 1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. `.github` or `.github/workflows` committed as a link to a folder: GitHub starts no workflow at all, lci runs it green and `status` says "post ready"

- Key ng6. OS: linux. Fixture: ng-min-ghlink.
- Duplicate check: `dd.py`, findings/issues-*.json: #288 is about the file, not the folder.

Fixtures `ng-min-ghlink` (`.github -> gh`, with the file `gh/workflows/ci.yml`) and `ng-min-ghlink2` (`.github/workflows -> ../wf`, with `wf/ci.yml`). The workflow is any `on: push` workflow.

**Expected (GitHub):** no run. The runs of the branches `fx/ng-min-ghlink` and `fx/ng-min-ghlink2` have `total_count` 0 (checked twice, the second time more than 10 minutes after the push). The control `ng-links2`, pushed right after them, got its run: https://github.com/sankalphs/lci-difftest/actions/runs/51394944030.

**Actual (lci):** `list` shows the workflow, `lci run` (also with `--isolate`) is green, `lci status` says `post   ready`. So a commit gets a green result for a CI that does not exist.

#288 covered a workflow *file* that is a link; lci refuses that one now. The folder above it is not checked.

**Likely cause:** `internal/workflow/load.go` (about line 133) looks at each file, not at `.github` and `.github/workflows`. Fix idea: the same `config.workflow_invalid` message, or "no workflows", when one of the two is a link.

**Repro**

```sh
git clone -q -b fx/ng-min-ghlink https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ng-min-ghlink
ls -l .github     # .github -> gh
lci list && lci run --no-cache && lci status
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 lists the workflows too, so this is not "(main only)".

## 7. A committed link to a device, or a pipe, in place of `.lci.yml`, `action.yml`, `actions.lock` or `AGENTS.md` makes `lci list`, `plan` and `init` use all memory or hang

- Key ng7. OS: linux. Fixture: none, local only.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Tested locally only. (git keeps a link with any target, so the links arrive with a clone; a pipe cannot be committed.)

**Expected:** a command that runs nothing says that the file is not a regular file, as lci does for a workflow file that is a link.

**Actual (lci):** under a memory limit of 4 GB:

| file | command | result |
|---|---|---|
| `.lci.yml -> /dev/zero` | `list`, `plan` | `fatal error: out of memory` |
| `action.yml` of a local action `-> /dev/zero` | `plan` | out of memory |
| `.github/workflows/actions.lock -> /dev/zero` | `plan` | out of memory |
| `.lci.yml` with `secret_file: /dev/zero` | `plan` | out of memory |
| `AGENTS.md -> /dev/zero` | `init` | out of memory |
| `.lci.yml` is a named pipe | `list` | waits without an end |

Without a limit nothing in lci stops the read, so it would go on until the machine is out of memory (not tried). Only a normal clone and `lci list` are needed.

**Likely cause:** `os.ReadFile` without a check of the type and the size in `internal/config/config.go` `Load`, `internal/config/secrets.go`, `internal/workflow/action.go`, `internal/actlock/actlock.go` and `internal/initcmd/guide.go`. Fix idea: one helper that opens the file, refuses what is not a regular file, and stops at a size limit.

**Repro** (keep the limits)

```sh
mkdir -p r/.github/workflows && cd r && git init -q
printf 'on: push\njobs: {a: {runs-on: ubuntu-latest, steps: [{run: echo hi}]}}\n' > .github/workflows/ci.yml
ln -s /dev/zero .lci.yml
(ulimit -v 4000000; timeout 20 lci list)      # out of memory
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 runs out of memory with `.lci.yml` too, so this is not "(main only)"; the other rows were checked on main only.

## 8. `hashFiles()` that matches a named pipe never ends: `timeout-minutes` of the step and the job and Ctrl-C do not stop it; GitHub fails the step after 120 seconds

- Key ng8. OS: linux. Fixture: ng-min-fifo.
- Duplicate check: `dd.py`, findings/issues-*.json: #948 is the same kind of problem in another action.

Minimal workflow (fixture `ng-min-fifo`):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - run: echo a > a.txt; mkfifo p.txt
      - id: h
        name: hash
        timeout-minutes: 3
        continue-on-error: true
        run: echo "h=${{ hashFiles('*.txt') }}"
      - run: echo "DIFF::fifo=${{ steps.h.outcome }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51396443924: `DIFF::fifo=failure`, with `hashFiles('*.txt') couldn't finish within 120 seconds.` The job goes on. (Also in https://github.com/sankalphs/lci-difftest/actions/runs/51394944030.)

**Actual (lci):** the run stands still at the step; the fixture was still waiting after 240 s, past the 3 minutes of its step. With `timeout-minutes: 1` on the job it still waited after 170 s. SIGINT does not end it; only SIGKILL does. The same happens with a link to an endless device, and in a shared `lci run` when an untracked pipe of the user lies in the working tree (a pipe of a dev server, for example). `--isolate` leaves that untracked pipe out.

**Likely cause:** `internal/expr/hashfiles.go` `hashFiles`: open and `io.Copy` without a context, a time limit or a look at the file type. Fix idea: the 120 s limit of the runner with its message, tied to the context of the job so that a cancel works. #948 is the same kind of problem in upload-artifact.

**Repro**

```sh
git clone -q -b fx/ng-min-fifo https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ng-min-fifo
time timeout -s KILL 240 lci run --no-cache     # killed after 240 s
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". (5b2d0a9 was stopped after 15 s, main after 170 s.)

## 9. (low) `uses: ./../dir` (a local action next to the workspace): GitHub runs it, lci skips it as `unsupported:local-action-missing` although it is there, and the job is green

- Key ng9. OS: linux. Fixture: ng-min-outside.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ng-min-outside`):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p ../ng-act; printf 'runs: {using: composite, steps: [{run: "echo found; exit 3", shell: bash}]}\n' > ../ng-act/action.yml
      - uses: ./../ng-act
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51396688185: the action is found and its exit code 3 fails the job.

**Actual (lci):** the step is skipped, the job is green, exit 0. The parity gap `action:./../ng-act`, `unsupported:local-action-missing` is reported, so the difference is visible in the JSON, but the reason is wrong: the file exists.

Such a path comes from workflows that check out a second repository next to the first one.

**Likely cause:** `internal/workflow/action.go` `ReadLocalActionOn` returns `ErrNoAction` for every path with `../`. If this is on purpose, a reason of its own ("outside the workspace") would say what to do.

**Repro**

```sh
git clone -q -b fx/ng-min-outside https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ng-min-outside
lci run --json --no-cache --isolate; echo "rc=$?"     # rc=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 10. (low, design question) A cache restore follows a link at the cache path itself and overwrites files outside the workspace; GitHub replaces the link by a directory

- Key ng10. OS: linux. Fixture: ng-min-cachelink.
- Duplicate check: `dd.py`, findings/issues-*.json: no match.

Minimal workflow (fixture `ng-min-cachelink`):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir dep; echo cached > dep/a.txt
      - uses: actions/cache/save@v4
        with: {key: "link-${{ github.run_id }}-${{ github.run_attempt }}", path: dep}
      - run: |
          rm -r dep; mkdir ../ng-ext; echo keep > ../ng-ext/a.txt; ln -s ../ng-ext dep
      - uses: actions/cache/restore@v4
        with: {key: "link-${{ github.run_id }}-${{ github.run_attempt }}", path: dep}
      - run: echo "DIFF::outside=$(cat ../ng-ext/a.txt) dep=$(stat -c %F dep) $(cat dep/a.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51396987626: `DIFF::outside=keep dep=directory cached`. tar replaces the link; the file outside keeps its content.

**Actual (lci):** `DIFF::outside=cached dep=symbolic link cached`. The restore writes through the link into the folder outside the workspace.

ADR 0102 says that a link at the cache path is followed, so this is a decision and not an oversight. It is filed because the result differs from GitHub and because in a shared `lci run` the link can point to a folder that the user keeps for himself: a `node_modules` or `dist` link to another project gets the files of the cache. Links below the cache path behave as on GitHub.

**Likely cause:** the root handling of the restore in `internal/shims/cache.go` (ADR 0102). Fix idea: replace the link with `--isolate`, and in a shared run follow it only when it stays in the workspace.

**Repro**

```sh
git clone -q -b fx/ng-min-cachelink https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ng-min-cachelink
lci run --no-cache --isolate && lci logs a | grep DIFF
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 11. (Linux) `--isolate` uses a `lci-slots` folder in the temp directory that another user made and can write to: that user can change the workspace while the jobs run

- Key ng11. OS: linux. Fixture: none, local only.
- Duplicate check: `dd.py`, findings/issues-*.json: nf5 (same folder, but about a second user who gets no slot) and pf4 (read access) are related, not the same.

No GitHub side: a hosted runner has one user.

**Expected:** lci uses a slot folder only when it belongs to the user who runs lci and nobody else can write to it. Otherwise it takes a private one.

**Actual (lci):** the path `<temp>/lci-slots` is fixed. If another user of the machine made it first with mode 0777, lci puts its workspaces into it without a check or a warning. The owner of the folder can then rename or replace a slot during the run. In a test with two uids in a private temp directory a step `sh a.sh` ran the `a.sh` of the other user with the uid of the user who ran lci, 4 of 4, and both jobs were green.

With a folder of mode 0755 of another user lci cannot make a slot and takes a random workspace, so that case is safe.

**Likely cause:** `internal/executor/slot.go` `slotLock`: `os.MkdirAll(dir, 0o755)` accepts a folder that is there, whoever owns it. Fix idea: after `MkdirAll`, `Lstat` the folder and ask for a real directory, own uid, and no write bit for group and others. A uid in the folder name alone is not enough, because the other user can make that name too. The user cache folder avoids the problem.

**Repro** (two users of one machine; `$D` is a new directory with mode 1777)

```sh
sudo -u bob sh -c "mkdir $D/lci-slots; chmod 777 $D/lci-slots"
# as alice, in one of her repositories
TMPDIR=$D lci run --isolate
ls -ld $D/lci-slots $D/lci-slots/*     # the workspaces of alice are in the folder of bob, who can rename them
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not checked on 5b2d0a9: the test workflow stops there earlier for another reason. Rating: medium on a shared host, none on a machine with one user.

## Comment for an existing issue

- #949: `findings/ng_c949.md` (cache save fails for a too long path and for a full disk).

## Fixture runs

| fixture | what | GitHub run | result |
|---|---|---|---|
| ng-links | links, local action outside, cache/artifact through links | https://github.com/sankalphs/lci-difftest/actions/runs/51394528729 | ng9, ng10; the artifact markers are not comparable (GitHub: artifact not found in the same job) |
| ng-links2 | artifact download through links, hashFiles on a pipe | https://github.com/sankalphs/lci-difftest/actions/runs/51394944030 | artifact markers match; ng8. The lci side was run by hand, not through the harness |
| ng-big | 300 steps, big log, deep tree, 1000 outputs, 10,000 files | https://github.com/sankalphs/lci-difftest/actions/runs/51394539507 | #949 comment; `co_after_deep` and `totenv` see below; job `files` not comparable, replaced by ng-files |
| ng-files | 10,000 files in artifact, cache and hashFiles; action outside | https://github.com/sankalphs/lci-difftest/actions/runs/51395843628 | files match; ng9 |
| ng-min-log | long log | https://github.com/sankalphs/lci-difftest/actions/runs/51395957947 | ng5 (needs `ulimit -f`; without it a match) |
| ng-min-esc | control characters in names | https://github.com/sankalphs/lci-difftest/actions/runs/51395968473 | ng4 (the names in the report differ only because of a stripped character in the GitHub API text) |
| ng-min-fifo | hashFiles on a pipe | https://github.com/sankalphs/lci-difftest/actions/runs/51396443924 | ng8 |
| ng-min-outside | `uses: ./../ng-act` | https://github.com/sankalphs/lci-difftest/actions/runs/51396688185 | ng9 |
| ng-min-deep | cache save of a path over 4096 bytes | https://github.com/sankalphs/lci-difftest/actions/runs/51396697987 | #949 comment |
| ng-min-cachelink | cache restore on a link | https://github.com/sankalphs/lci-difftest/actions/runs/51396987626 | ng10 |
| ng-min-ghlink | `.github` is a link | no run | ng6 |
| ng-min-ghlink2 | `.github/workflows` is a link | no run | ng6 |

## Seen, not filed

- `totenv` (ng-big): a step with about 2.5 MB of environment in total passes on GitHub and fails in lci with "argument list too long". The kernel limit is a quarter of the stack limit (8 MB on the test host, so 2 MB). Probably the hosted runner has a higher stack limit; not verified. A single variable that is too long fails on both.
- `co_after_deep` (ng-big): a checkout over a tree with paths over 4096 bytes fails on GitHub (ENAMETOOLONG) and works in lci.
- TMPDIR that does not exist: clear failure, but the hint speaks about containers.

## Ruled out (local, unless a run is named)

- Bombs: alias towers, 200,000 levels, matrix of 1000^4, `fromJSON` matrix, exponential `format()`, 60 MB `action.yml` or `.lci.yml`: refused or finished in seconds, under `timeout` and `ulimit -v`.
- Full disk or no inodes (tmpfs in an own mount namespace): temp directory, workspace, `.git/lci`, artifacts, persisted cache, tool cache, npm-ci snapshot. Clear error or warning, no broken entry used later, next run correct (except ng5 and #949).
- 8 SIGKILLs during a cache save: later restore good.
- Read-only repository, `.git`, HOME, temp directory; HOME missing, empty, relative or not set; `ulimit -n` down to 8; `ulimit -v`; closed file descriptors; `/dev/full`; no git, bash or PATH; 1x1 terminal: works or fails with a clear message.
- 256 legs, 601 workflow files, 60 background steps, 400 job outputs: correct.
- setup-python with a small temp directory (the venv is made of links): correct.
- Reusable workflows by a path outside, a subfolder, a link or an absolute path: all refused.
- Artifact download through links writes as GitHub does (ng-links2). Submodules with local paths or commands: refused. `lci hook install` does not write through a link. checkout `path: ../x`: refused as on GitHub.

## Not tested

- Steps that delete or replace `RUNNER_TEMP`: a permission check refused the command.
- Clock changes (Go reads the time without a library call, so a preload has no effect), limits of the number of processes (root is exempt), Windows, WSL, macOS, containers.
- ng11 on 5b2d0a9; the rows of ng7 other than `.lci.yml` on 5b2d0a9.

## Filing (orchestrator)
- ng1-ng11 are #1104-#1114, comment on #949. All repeated (ng7: a pipe as `.lci.yml` also ignores SIGTERM; ng8: killed after 75 s, alive after SIGINT). The foreign workflow in the temp folder was left by our own findings/pv_tool.py and is removed.
