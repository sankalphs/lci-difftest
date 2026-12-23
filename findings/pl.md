# PL: process life of steps (timeouts, cancel, leftovers, shell lookup, step environment)

lci main e0abca6, Linux only (Ubuntu 24.04, 4 CPUs, no pwsh, no Docker). Old build: 5b2d0a9. Read first: ADR 0170, 0177, 0178, 0182.
Show markers side by side: `python3 findings/pl_show.py <fixture> [job]`. Texts of this file and of issues-pl.json: `findings/pl_write.py`.
Fixtures with a timeout have `lci_args: ["--parallel", "N"]`, so the 1-minute jobs run at the same time in lci. The jobs of one lci run share
the workspace and the process table: give each job its own ports, sleep times and file names.

## 1. (Linux) A step timeout or job cancel still kills the step's background server and children when one of them holds the step's output, or when the step ignores SIGTERM; on GitHub they live on (rest of #741)

- OS: Linux (Windows not run). Severity: medium. Fixture: `pl-min-tmokill`.

#741 (closed, ADR 0178) says: off Windows only the step process is stopped at a timeout or cancel; the rest of its tree lives until the job ends. That holds only when every left process has its stdout **and** stderr redirected and the step process ends at SIGINT or SIGTERM. In the usual cases lci still sends SIGKILL to the whole process group. Minimal workflow (fixture `pl-min-tmokill`):

```yaml
on: push
jobs:
  steptimeout:
    runs-on: ubuntu-latest
    steps:
      - timeout-minutes: 1
        continue-on-error: true
        run: |
          python3 -m http.server 8931 --bind 127.0.0.1 &   # output not redirected
          sleep 301
      - if: always()
        run: |
          curl -fsS -o /dev/null http://127.0.0.1:8931/ && echo "DIFF::server=up" || echo "DIFF::server=down"
          pgrep -xf "sleep 301" > /dev/null && echo "DIFF::fg=alive" || echo "DIFF::fg=gone"
```

**Expected (GitHub)** and **actual (lci)**, in the `if: always()` step after the stop:

| case | GitHub | lci |
|---|---|---|
| step timeout, server and foreground child write to the step's stdout (https://github.com/sankalphs/lci-difftest/actions/runs/51249916370) | `server=up`, `fg=alive` | `server=down`, `fg=gone` |
| the same with the job `timeout-minutes` (same run, job `jobtimeout`) | `server=up` | `server=down` |
| all output redirected (same run, job `redirected`, control) | `server=up` | `server=up` |
| all output redirected, `trap 'echo cleanup' INT TERM` in the step (fixture `pl-min-tmodeaf`, https://github.com/sankalphs/lci-difftest/actions/runs/51251044142) | `server=up`, `fg=alive` | `server=down`, `fg=gone` |

Also with a plain `npm test`, `make -j4`, a local node action that spawned a child, and a composite step (https://github.com/sankalphs/lci-difftest/actions/runs/51248638119 step timeout, https://github.com/sankalphs/lci-difftest/actions/runs/51249365914 job timeout): the children are alive on GitHub and gone in lci. Outcomes, outputs, env files, traps and the signal order (SIGINT, 7.5 s, SIGTERM, 2.5 s, SIGKILL) match in all these cases.

**Impact:** the `always()`/`failure()` step after a hung test that reads the state of the server, collects its log over HTTP or runs a clean shutdown fails in lci only; later steps see a free port that is still in use on GitHub.

**Likely cause:** `internal/executor/local.go:stop` ends with `_ = tree.Kill()`, and `internal/proctree/proctree_unix.go:Kill` sends SIGKILL to `-pgid`. The runner's `NixKillProcessTree` kills the step process only. Two ways lead there: (1) the step process ignores or defers SIGTERM; (2) the step process exits at SIGTERM, but `waited` closes only after `pipes.wait(waitDelay)` (5 s), which is longer than the 2.5 s after SIGTERM, so `stop` takes the step as still running and kills the group. When the step process has already exited and a child holds the pipe as the timeout comes, the group is killed too (by source reading: both signals fail, and `stop` skips the waits; `pl-mix` job `pipewin`, https://github.com/sankalphs/lci-difftest/actions/runs/51250558437: `bg=alive` on GitHub, `gone` in lci). On Unix the last stage needs a kill of the step process only (the helper's child), and none when it has exited.

**Repro**

```sh
python3 harness/linux_host.py all pl-min-tmokill      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-tmokill https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: 5b2d0a9 kills the group too. Repeated 3 times with the same result.

## 2. (main only) (Linux) `GOMEMLIMIT` or `GODEBUG` in a workflow `env:` also configures lci's step helper: a value that Go refuses (`GOMEMLIMIT: 2GB`) fails every step with exit code 2 before its script starts

- OS: Linux (Windows not run). Severity: medium. Fixture: `pl-min-goenv`.

Since ADR 0170 lci starts each Unix step through itself (`lci __lci-step-helper__ ...`), and the helper gets the environment of the step. The helper is a Go program, so the Go runtime in it reads the step's `GOMEMLIMIT` and `GODEBUG`. Minimal workflow (fixture `pl-min-goenv`):

```yaml
on: push
jobs:
  badlimit:
    runs-on: ubuntu-latest
    env:
      GOMEMLIMIT: 2GB          # not a Go memory limit (GiB is); no Go program runs in this job
    steps:
      - run: echo "DIFF::bash=ran"
      - shell: python
        run: print("DIFF::python=ran")
  fips:
    runs-on: ubuntu-latest
    steps:
      - env: {GODEBUG: 'fips140=enabled'}
        run: echo "DIFF::fips=ran"
  envfile:
    runs-on: ubuntu-latest
    steps:
      - run: echo "GOMEMLIMIT=512M" >> "$GITHUB_ENV"
      - run: echo "DIFF::envfile=ran"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51249922266):** all jobs `success`; every marker is printed. Only a Go program that the step starts reads these variables.

**Actual (lci):** the three jobs fail (false red). The script does not start; the log has the crash of lci's own runtime:

```
GOMEMLIMIT=2GB
fatal error: malformed GOMEMLIMIT; see `go doc runtime/debug.SetMemoryLimit`
...
##[error]Process completed with exit code 2.
```

```
panic: fips140: unknown GODEBUG setting fips140=enabled
```

A valid value also has an effect: `GODEBUG: inittrace=1`, `gctrace=1`, `schedtrace=500` or `fips140=debug` print lines of the helper into the stderr of each step, also of a step that runs no Go program (`init errors @0.78 ms, ...`, `SCHED 504ms: ...`). GitHub's log has none of them (job `trace`).

**Likely cause:** `internal/executor/spawn_unix.go:spawnMain` and `proc_unix.go:command`: the environment of the step is the environment of the helper process. The helper could start with a clean environment without the variables of the Go runtime (`GODEBUG`, `GOMEMLIMIT`, `GOGC`, `GOTRACEBACK`, `GOMAXPROCS`) and get the step's values another way (fd 3, or renamed variables that it puts back in `cmd.Env`).

**Repro**

```sh
python3 harness/linux_host.py all pl-min-goenv      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-goenv https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only): lci 5b2d0a9 runs all jobs green (it starts the step directly).

## 3. The path of `bash` is looked up once per PATH value: a bash that a step installs into a directory already on PATH is not used by later steps, and after a removal the next step fails to start

- OS: Linux (Windows not run). Severity: medium. Fixture: `pl-min-bashcache`.

lci keeps the result of the bash lookup for the whole leg, keyed by the `PATH` text. GitHub looks the shell up for each step. Minimal workflow (fixture `pl-min-bashcache`; `tools/bash` is a wrapper that sets `WHO=tool` and runs the system bash):

```yaml
on: push
jobs:
  install:                              # the tool directory is on PATH before the tool is in it
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p "$RUNNER_TEMP/bin" && echo "$RUNNER_TEMP/bin" >> "$GITHUB_PATH"
      - run: |
          echo "DIFF::before=${WHO:-system}"
          install -m 755 tools/bash "$RUNNER_TEMP/bin/bash"
      - run: echo "DIFF::default=${WHO:-system}"
      - {shell: bash, run: 'echo "DIFF::bash=${WHO:-system}"'}
      - {shell: 'bash -e {0}', run: 'echo "DIFF::custom=${WHO:-system}"'}
  remove:                               # the tool goes away again
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p "$RUNNER_TEMP/bin" && install -m 755 tools/bash "$RUNNER_TEMP/bin/bash" && echo "$RUNNER_TEMP/bin" >> "$GITHUB_PATH"
      - run: |
          echo "DIFF::before=${WHO:-system}"
          rm "$RUNNER_TEMP/bin/bash"
      - run: echo "DIFF::after=${WHO:-system}"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51251410956):** `install`: `before=system`, then `default=tool`, `bash=tool`, `custom=tool`. `remove`: `before=tool`, `after=system`, job `success`.

**Actual (lci):** `install`: `default=system`, `bash=system`, `custom=system`: the steps run with the old bash (false green or false red, when the job installs a newer bash or a wrapper). `remove`: job `failure`, the last step does not start: `shell bash at <temp>/bin/bash could not start: fork/exec <temp>/bin/bash: no such file or directory`.

The same when the entry is a symlink whose target goes away (`pl-r4`, https://github.com/sankalphs/lci-difftest/actions/runs/51251417476, marker `dang`). `shell: sh` (control job `sh` of the fixture), `python` and custom programs are looked up for each step and match.

**Likely cause:** `internal/executor/local.go:lookBash` caches the answer in `w.bash[key]` with the key PATH, LCI_BASH, ProgramFiles, SystemRoot, windir. The files in the PATH directories are not in the key. Off Windows the lookup is a few stat calls and needs no cache; on Windows the slow part (`git --exec-path`) has its own cache (`shell.gitExecPath`).

**Repro**

```sh
python3 harness/linux_host.py all pl-min-bashcache      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-bashcache https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: 5b2d0a9 gives the same result.

## 4. A step `timeout-minutes` that ends an `if: always()` step after the job was cancelled (job timeout, fail-fast) gives outcome `failure`; GitHub gives `cancelled`

- OS: Linux (Windows not run). Severity: low to medium. Fixture: `pl-min-canceltmo`.

Cleanup steps often have `if: always()` and their own `timeout-minutes`. When the job is already cancelled, the runner does not count the step timeout as a failure. Minimal workflow (fixture `pl-min-canceltmo`):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - run: sleep 200                 # cancelled by the job timeout
      - id: a                          # cleanup with its own limit, starts after the cancel
        if: always()
        timeout-minutes: 1
        run: sleep 201
      - id: b
        if: always()
        timeout-minutes: 1
        continue-on-error: true
        run: sleep 202
      - if: always()
        run: |
          echo "DIFF::a=${{ steps.a.outcome }}/${{ steps.a.conclusion }}"
          echo "DIFF::b=${{ steps.b.outcome }}/${{ steps.b.conclusion }}"
      - if: ${{ always() && steps.a.outcome == 'failure' }}
        run: echo "DIFF::failure_branch=ran"
```

| (https://github.com/sankalphs/lci-difftest/actions/runs/51249946711) | GitHub | lci |
|---|---|---|
| `a` | `cancelled/cancelled` | `failure/failure` |
| `b` (`continue-on-error: true`) | `cancelled/cancelled` | `failure/success` |
| step with `steps.a.outcome == 'failure'` | skipped | runs |
| job `across`: an `always()` step that runs across the job timeout and then reaches its own 2 minute limit | `cancelled/cancelled` | `failure/failure` |
| job `control`: step timeout without a job cancel | `failure/success` | `failure/success` |

The same for a composite step (`pl-r5` job `compalways`, https://github.com/sankalphs/lci-difftest/actions/runs/51252610707: `cancelled/cancelled` against `failure/failure`). The annotation differs too: GitHub writes `The operation was canceled.` for these steps, lci `The action 'Run sleep 201' has timed out after 1 minutes.` The job result is `cancelled` in both.

**Likely cause:** `internal/runner/step.go` (after `r.exec`): `cancelReason(cause) == ReasonStepTimeout` always sets a failure. The runner's `StepsRunner.RunStepAsync` reports a step timeout only when the step's token is cancelled **and** the job's token is not (`!jobContext.CancellationToken.IsCancellationRequested`); else the step is `Canceled`. So a step timeout with `lr.cancelled != ""` or `lr.legCtx.Err() != nil` is `cancelled`. The annotation text comes from `internal/runner/output.go:canceled`.

**Repro**

```sh
python3 harness/linux_host.py all pl-min-canceltmo      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-canceltmo https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: 5b2d0a9 gives the same for `a` and `b` (there `across` is stopped by the job timeout, #216). Repeated 3 times on main with the same result.

## 5. (low, Linux) A step process that leads its own process group (`exec setsid ...`, `os.setsid()`) and ignores SIGTERM lives on after the step timeout; GitHub kills it

- OS: Linux (Windows not run). Severity: low. Fixture: `pl-min-setsidstop`.

The last stage of a timeout in lci is a SIGKILL to the process group of the step helper. A step process that left this group is not hit. Minimal workflow (fixture `pl-min-setsidstop`; `worker.py` ignores SIGINT and SIGTERM and adds a byte to `beat.txt` each second):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - timeout-minutes: 1
        continue-on-error: true
        run: exec setsid python3 worker.py
      - if: always()
        run: |
          pgrep -f worker[.]py > /dev/null && echo "DIFF::worker=alive" || echo "DIFF::worker=gone"
          a=$(wc -c < beat.txt); sleep 5; b=$(wc -c < beat.txt)
          test "$a" = "$b" && echo "DIFF::beat=stopped" || echo "DIFF::beat=runs"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51249928144):** `worker=gone`, `beat=stopped`: the runner kills the step process by its pid 10 s after the timeout.

**Actual (lci):** `worker=alive`, `beat=runs`: the step ends as timed out, but its process goes on and writes into the workspace while the next steps run, until the job ends (the `RUNNER_TRACKING_ID` cleanup ends it). The same with `shell: python` and `os.setsid()` (job `py`).

**Likely cause:** `internal/executor/local.go:stop` -> `internal/proctree/proctree_unix.go:Kill` (`kill(-pgid, SIGKILL)`): it kills only the helper and what is left in its group. SIGINT and SIGTERM reach the step, because the helper passes them on to its child. One fix can solve this and the group kill of children that must live on (`pl-min-tmokill`): kill the step process itself, for example with a request to the helper.

**Repro**

```sh
python3 harness/linux_host.py all pl-min-setsidstop      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-setsidstop https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 also leaves the worker alive in job `t`, but for another reason: there `setsid` forks (#674) and the step passes at once. Repeated 3 times on main with the same result.

## 6. (low, Linux) The bash lookup trims and cleans GITHUB_PATH entries: `<dir>/fk ` (trailing blank) and `<dir>/build/../fk` (no `build`) run `<dir>/fk/bash`; GitHub skips the first and fails the step for the second

- OS: Linux (Windows not run). Severity: low. Fixture: `pl-min-pathentry`.

#568 (Windows) and #818 made the lookup of `sh`, `python` and custom programs use a PATH entry as written. The bash lookup (also of the default shell) still cleans the text. Minimal workflow (fixture `pl-min-pathentry`; `fk/bash`, `fk/sh` and `fk/fktool` are wrappers that set `WHO=fk`):

```yaml
on: push
jobs:
  blank:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo "$GITHUB_WORKSPACE/fk " >> "$GITHUB_PATH"      # trailing blank: no such directory
      - {shell: bash, run: 'echo "DIFF::bash=${WHO:-system}"'}
      - {run: 'echo "DIFF::default=${WHO:-system}"'}
      - {shell: sh, run: 'echo "DIFF::sh=${WHO:-system}"'}
  dotdot:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo "$GITHUB_WORKSPACE/build/../fk" >> "$GITHUB_PATH"      # build/ does not exist
      - {id: b, continue-on-error: true, shell: bash, run: 'echo "DIFF::bash=${WHO:-system}"'}
      - {id: d, continue-on-error: true, run: 'echo "DIFF::default=${WHO:-system}"'}
      - {id: s, continue-on-error: true, shell: sh, run: 'echo "DIFF::sh=${WHO:-system}"'}
      - {id: c, continue-on-error: true, shell: 'fktool {0}', run: 'echo "DIFF::tool=${WHO:-system}"'}
```

| (https://github.com/sankalphs/lci-difftest/actions/runs/51249935553) | GitHub | lci |
|---|---|---|
| blank: `shell: bash`, default shell | `system` | `fk` |
| blank: `sh` | `system` | `system` |
| dotdot: `shell: bash`, default shell | step fails | passes with `fk/bash` (false green) |
| dotdot: `sh` | step fails | passes with the system `sh` (false green) |
| dotdot: `fktool {0}` | step fails | step fails |

GitHub's error for the bash step of `dotdot`: `An error occurred trying to start process '<workspace>/build/../fk/bash' with working directory '<workspace>'. No such file or directory`. So `WhichUtil` finds the file (probably .NET cleans the entry when it lists the directory), but the start uses the text as written, and the kernel does not find it. The lookup must stop at such an entry and the step must fail; #818 made lci go on to the next entry, which is wrong for a name that a later entry also has (`sh`).

**Likely cause:** `internal/shell/bash.go:ResolveBash` (`strings.Trim(strings.TrimSpace(dir), "\"")` and `path.Join` off Windows) for bash; `internal/executor/local.go:findInPath`/`entryJoin` for the `..` case of `sh`, `python` and custom programs.

**Repro**

```sh
python3 harness/linux_host.py all pl-min-pathentry      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-pathentry https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: 5b2d0a9 also uses `fk/bash` in both jobs.

## 7. (main only) (low, Linux) The step helper repeats the step's command line, so `pgrep -f`, `pkill -f` and single-instance guards see each step twice (a guard that is the step's `shell:` always says "busy")

- OS: Linux (Windows not run). Severity: low. Fixture: `pl-min-selfcount`.

ADR 0170 starts a step as `lci __lci-step-helper__ <program> <args>`. The helper lives as long as the step, and its command line holds the whole command line of the step. Minimal workflow (fixture `pl-min-selfcount`):

```yaml
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - shell: python ci/once.py {0}      # exits 1 when `pgrep -f ci/once.py` finds another process
        run: print("DIFF::deploy=ran")
  count:
    runs-on: ubuntu-latest
    steps:
      - shell: python
        run: |
          import subprocess
          n = subprocess.run(["pgrep", "-fc", __file__], capture_output=True, text=True).stdout.strip()
          print("DIFF::processes=" + n)
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51251038324):** `guard=free`, `deploy=ran`, `processes=1`; both jobs `success`.

**Actual (lci):** `guard=busy`, the step fails with exit code 1 (false red); `processes=2`.

**Likely cause:** `internal/executor/proc_unix.go:command` puts `p.Path` and `argv` into the arguments of the helper. They could go to the helper through a pipe or an environment variable, so that `/proc/<pid>/cmdline` of the helper is only `lci __lci-step-helper__`.

**Repro**

```sh
python3 harness/linux_host.py all pl-min-selfcount      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-selfcount https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only): lci 5b2d0a9 gives `guard=free`, `processes=1`.

## 8. (main only) (low, Linux) `RUNNER_TRACKING_ID` from `env:` or GITHUB_ENV is overwritten in every step; GitHub keeps the value of the workflow

- OS: Linux (Windows not run). Severity: low. Fixture: `pl-min-trackid`.

`RUNNER_TRACKING_ID: ''` in a step `env:` is the known way to keep a process alive after a job on a self-hosted runner. lci replaces the value just before it starts the step. Minimal workflow (fixture `pl-min-trackid`):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - env: {RUNNER_TRACKING_ID: ''}
        run: echo "DIFF::empty=[$RUNNER_TRACKING_ID]"
      - env: {RUNNER_TRACKING_ID: mine}
        run: echo "DIFF::mine=[$RUNNER_TRACKING_ID]"
      - run: echo "RUNNER_TRACKING_ID=file" >> "$GITHUB_ENV"
      - run: echo "DIFF::file=[$RUNNER_TRACKING_ID]"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51249941709):** `empty=[]`, `mine=[mine]`, `file=[file]`.

**Actual (lci):** `lci_<hex>` in all three.

**Likely cause:** `internal/executor/local.go:withTrackID` runs last (in `Run`) and drops every `RUNNER_TRACKING_ID` of the step environment. It must replace only the value that lci inherited from its own environment, not one that the workflow sets. The cleanup at the end of the leg then misses such a process, as on GitHub (#73).

**Repro**

```sh
python3 harness/linux_host.py all pl-min-trackid      # in a checkout of sankalphs/lci-difftest
# or by hand
git clone -q -b fx/pl-min-trackid https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only): lci 5b2d0a9 gives GitHub's values (it does not set the variable).

## Comment candidates

- **#500** (`pl_c500.md`): `PWD` that a workflow sets for a python or custom-shell step is dropped.

## Fixtures

| fixture | lci main against GitHub | GitHub run |
|---|---|---|
| pl-tmo (19 jobs, step timeouts) | finding 1 (comp, exittrap, ignall, makej, nodesrv, npmexec, npmtest, trapfg), finding 5 (setsidign); `makeexec` = two jobs of one workspace (ruled out) | https://github.com/sankalphs/lci-difftest/actions/runs/51248638119 |
| pl-ff (17 `if:` forms at a fail-fast cancel, calls, concurrency) | MATCH, apart from the key order of `toJSON` (ADR 0117) | https://github.com/sankalphs/lci-difftest/actions/runs/51248866553 , https://github.com/sankalphs/lci-difftest/actions/runs/51248866658 |
| pl-jto (18 jobs, job timeouts) | findings 1 and 4; `pipewin` = timing (ruled out) | https://github.com/sankalphs/lci-difftest/actions/runs/51249365914 |
| pl-env (Go variables, env names, shell variables, exit codes, custom shells, PATH entries) | findings 2, 6, 8, comment #500 | https://github.com/sankalphs/lci-difftest/actions/runs/51249360174 |
| pl-mix (leftovers, java, go, unittest, rust) | findings 1 (pipewin), 7 | https://github.com/sankalphs/lci-difftest/actions/runs/51250558437 |
| pl-r4 (lookup changes in a job, process substitution, two jobs) | finding 3 (`dang`) | https://github.com/sankalphs/lci-difftest/actions/runs/51251417476 |
| pl-r5 (stopped step, closed stdout, output until the kill, composite with pre/post action, cargo) | finding 4 (`compalways`) | https://github.com/sankalphs/lci-difftest/actions/runs/51252610707 |
| pl-min-tmokill, pl-min-tmodeaf | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/51249916370 , https://github.com/sankalphs/lci-difftest/actions/runs/51251044142 |
| pl-min-goenv | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51249922266 |
| pl-min-bashcache | finding 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51251410956 |
| pl-min-canceltmo | finding 4 | https://github.com/sankalphs/lci-difftest/actions/runs/51249946711 |
| pl-min-setsidstop | finding 5 | https://github.com/sankalphs/lci-difftest/actions/runs/51249928144 |
| pl-min-pathentry | finding 6 | https://github.com/sankalphs/lci-difftest/actions/runs/51249935553 |
| pl-min-selfcount | finding 7 | https://github.com/sankalphs/lci-difftest/actions/runs/51251038324 |
| pl-min-trackid | finding 8, comment #500 | https://github.com/sankalphs/lci-difftest/actions/runs/51249941709 |

## Matches (checked, no difference)

- Step timeout: outcome, conclusion and `job.status` for a trap that exits 0, a trap that exits 9, a cleanup of 4 s, a cleanup of over 10 s (cut off by
  SIGKILL), a step that ignores all signals, python `KeyboardInterrupt` with a process pool, dash with traps, `exec npm test`, `go test`, a java
  shutdown hook, a Go program with `signal.Notify`, unittest `tearDown`, `exec cargo test`, a step stopped by SIGSTOP, a step that closed its stdout, a composite
  step whose inner node action hangs (`continue-on-error` on the inner step, `pre`, `post-if: failure()`). Signals: one SIGINT, one SIGTERM (the helper does not double them).
  Outputs, GITHUB_ENV, GITHUB_PATH and GITHUB_STATE written before the kill or in the trap are kept; the post step of a stopped node action runs.
- Job cancel: 17 `if:` forms of a running step (`always()`, `!cancelled()`, `success() || cancelled()`, `!failure()`, `failure() || job.status == ...`,
  `always() && !cancelled()`, `steps.x.outcome` with and without a status function, ...) stop or run on as on GitHub. The same for `failure()` steps
  after a failed step, called workflows under a caller matrix with fail-fast, and job concurrency groups with cancel-in-progress. `needs.*.result`, job outputs of
  cancelled legs and of `always()` steps after the cancel, `cancelled()` steps that fail, `continue-on-error` on a cancelled step, job
  `continue-on-error`: same. A server of an earlier step answers after the cancel on both.
- Leftovers: `&`, `nohup`, `disown`, `setsid`, `coproc`, double fork, node `spawn` detached or with inherited stdio, composite step: all alive in later steps; 2 MB
  written to the old step's stdout after the 5 s bound does not block or kill the writer; outputs and env that a child writes within 5 s count,
  later ones do not; process substitution (`exec > >(tee ...)`) is waited for. Servers of job A are gone in job B.
- Shell lookup: a directory named `bash`, a dangling symlink, symlinks to files and directories, entries with `/`, `//` and `/.` at the end; workflow, job and
  composite shells; bad interpreter, CRLF shebang, no shebang and empty file as a custom shell (all fail to start).
- Step environment: names with `-`, `.`, blank, digit first and non-ASCII, exported bash functions, empty and multi-line values, `UID`, `SHLVL`, `OLDPWD`,
  `CI: false`, `GITHUB_ACTIONS: no`, `BASH_ENV` (also with `exit`), `SHELLOPTS`, `POSIXLY_CORRECT`, `CDPATH`, `PYTHONHOME`, `PYTHONINSPECT`, `PYTHONOPTIMIZE`, `PATH: ''`,
  `LD_PRELOAD` of a missing file.
- Exit codes: 256, -1, SIGSEGV, SIGUSR1, SIGRTMIN+3, SIGXCPU/SIGXFSZ limits, abort, `exit 300` in an EXIT trap, E2BIG (126), closed stdout, `timeout`, `script`,
  `setsid -w`, `make -f {0}`, rust panic, abort, stack overflow, broken pipe.

## Ruled out

- `pl-tmo` `makeexec`: `make` of two jobs in the one shared workspace, and `pgrep` saw the children of the other job. By hand, with one job, make deletes the partial file and ends its children, as on GitHub.
- `pl-jto` `pipewin`: the job clock of GitHub starts some seconds before the first step, so the timeout hit another step. The step form is in `pl-mix` (outcome same).
- `pl-env` exit code 126 (GitHub) against 127 (lci) for a script with a bad interpreter: the bash of the GitHub image writes another message
  (`bad interpreter`, no line number), so it looks like another bash version (not checked). `unshare -r`: the hosted image refuses it. `perl` marker: the random script name.
- `kill 0`, `nohup lci run` (SIGHUP ignored in steps), `OLDPWD` of the calling shell: known notes in vg.md and sm.md.
- `pl-min-tmokill` job `deaf`: bash ends at SIGTERM with only an EXIT trap, so it is a second control; the real case is `pl-min-tmodeaf`. Job `stop` of
  `pl-min-tmodeaf` proves nothing: PID 1 of this container keeps the killed server as a zombie, so `kill` still succeeds.
- One of three `pl-min-tmokill` runs gave `fg=alive` in lci (`server=down` as always): the shared host ran another fixture with `sleep 301` at that time
  (seen with its `LCI_RUN_ID`).

## Not verified

- Windows and job containers. `docker` steps: the Docker CLI is a Go program too; if it gets the step environment, finding 2 can apply there.
- Statements about the runner source (StepsRunner, ProcessInvoker, WhichUtil) are from memory; the evidence is the GitHub runs.
- `sudo` steps that the runner user cannot signal, pytest-xdist (not installed), a cancel by a user, `--isolate`.

## Filing (orchestrator)
- pl1-pl8 filed after a second run on a quieter host (pl1, pl4, pl5 with `--parallel 4`, same results). Comment on #500.
