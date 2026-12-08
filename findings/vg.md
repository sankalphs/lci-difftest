# VG: process environment of run: steps (streams, locale, lifetime, limits)

lci build: 5b2d0a9 (Windows and WSL Ubuntu-26.04). WSL ran for every fixture. 5 fixtures run; 1 finding, 1 comment candidate.

## 1. (low) Linux: lci sets PWD for every step shell; GitHub gives python, pwsh and custom shells no PWD (false green)

- OS: linux (Windows lci does not set PWD; there the host value passes through, ADR 0032).
- lci version: 0.0.0-dev+5b2d0a9. Main still sets PWD (main only adds the `..` exception of #329).
- Fixture: `vg-min-pwd`, run https://github.com/sankalphs/lci-difftest/actions/runs/48080927818
  (job `pwd-read`, job log id 147528450151). Found in `vg-proc2` (run https://github.com/sankalphs/lci-difftest/actions/runs/48080099673).

```yaml
on: push
jobs:
  pwd-read:
    runs-on: ubuntu-latest
    steps:
      - name: python reads PWD
        shell: python
        run: |
          import os
          print(f"DIFF::pwd_set={'PWD' in os.environ}")
          print("pwd is", os.environ["PWD"])
  pwsh-pwd:
    runs-on: ubuntu-latest
    steps:
      - shell: pwsh
        run: Write-Output "DIFF::pwsh_env_pwd_set=$($null -ne $env:PWD)"
```

- Steps: `git clone -b fx/vg-min-pwd https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`
  (Linux host).
- Expected (GitHub): `pwd_set=False`; the step fails with `KeyError: 'PWD'`, job `pwd-read` = failure.
  `pwsh_env_pwd_set=False`. The runner process has no PWD, and only bash makes one for itself.
  In `vg-proc2`, Python on GitHub Windows also has no PWD (`py.pwd_set=False`, `pwsh.pwd_set=False`).
- Actual (lci, WSL): `pwd_set=True`, the step prints the step directory, and job `pwd-read` = success.
  `pwsh_env_pwd_set=True`. With `working-directory: sub`, PWD is `.../sub` (`pysub.pwd_is_cwd=True`, GitHub False).
  The value follows the step directory, so lci sets it; it is not the host PWD passed through (ADR 0032).
- Effect: a Python, pwsh, node or other custom-shell step (or a tool such as `make` with `$(PWD)`, started from such a step)
  that reads `PWD` passes in lci and fails or gets an empty value on GitHub.
- Likely cause: `internal/executor/local.go` `withPWD` (called in `Run`, `cmd.Env = withPWD(...)`, main line 209/620). It sets
  `PWD=<dir>` for every Unix step, to make bash `$(pwd)` keep the logical path (macOS `/var` vs `/private/var`). Bash and sh
  need it; other shells do not get PWD on the runner. A fix could set PWD only for the POSIX shells (bash, sh, ...), or drop
  the host PWD for the others. ADR 0031 mentions PWD only for the `..` case (#329); no ADR decides PWD for non-POSIX shells.
- Duplicate check: `PWD`, `OLDPWD`, `working directory environment` on sankalphs/lci and Sathvikar01/lci: no match
  (#329 is the `..` text case of the same function, #441 is the drive case).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vg-proc1 | 2 diffs: `win.priority` (note), `win.job.kill_on_close` (ADR 0030 design) | 6 diffs: `lx.fd0` (#61, fixed after 5b2d0a9), `lx.tty` pts/0 (#208, fixed after), `lx.sigign` SIGPIPE (#115, fixed after), `lx.pgid_is_parent` (ADR 0030 own group), `lx.oom_adj` (note), `lx.bashfds` (runner fd leak, note) | https://github.com/sankalphs/lci-difftest/actions/runs/48079445230 |
| vg-proc2 | 3 diffs: PWD/OLDPWD from the host (ADR 0032; Windows `withPWD` does nothing) | 11 diffs: finding 1 (4), `killzero` (ruled out), `nofile_soft`/`nofile_soft_eq_hard`/`core`/`stack` (host limits, same as the WSL shell outside lci), OLDPWD (host env) | https://github.com/sankalphs/lci-difftest/actions/runs/48080099673 |
| vg-min-pwd | MATCH (ubuntu-only jobs) | finding 1: `pwd-read` failure vs success, `pwd_set`, `pwsh_env_pwd_set` | https://github.com/sankalphs/lci-difftest/actions/runs/48080927818 |
| vg-min-jobctl | MATCH (ubuntu-only jobs) | MATCH on markers; process outlives the lci run (comment on #73) | https://github.com/sankalphs/lci-difftest/actions/runs/48080942197 |
| vg-life2 | MATCH | MATCH (windows-only jobs) | https://github.com/sankalphs/lci-difftest/actions/runs/48080951566 |

Logs: `findings/out_vg_1.log` (vg-proc1), `out_vg_2.log` (vg-proc2), `out_vg_3.log` (vg-min-pwd, vg-min-jobctl, vg-life2 and the
after-run process check: `557 sleep 3023` still alive in WSL after `lci run` ended). The line `win leftovers: 4` in
`out_vg_3.log` is wrong: the check counted its own command lines. A later exact check found no leftover Windows process.

## Comment candidates

- **#73** Not only `setsid`: a job-control background process (`set -m; sleep 3023 &; set +m`) gets its own process group in the
  same session. lci does not kill it at the end of the leg. It outlives the run: after `lci run` exited, `pgrep -af '^sleep 3023$'`
  in WSL found it (`findings/out_vg_3.log`, also `sleep 3017` from `vg-proc1`). GitHub ends it in "Complete job":
  `Terminate orphan process: pid (2256) (sleep)` (fixture `vg-min-jobctl`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48080942197, job log id 147528498303). Same root cause: the tree is
  killed by process group only (`internal/proctree/proctree_unix.go` `Kill`: `syscall.Kill(-t.pgid, SIGKILL)`; `Empty` also
  checks only the group, so the step's tree is released when the step ends). Main starts the step with `Setsid`
  (28d687ba) but still kills by group, so this case stays on main. Not tested: Python `os.setpgrp()`. The `nohup sleep &`
  control (same group) is ended on both sides. Duplicate check: #73 body and comments have no `set -m`/`setpgid`/job-control
  case; Sathvikar01/lci searches ("process group", "setpgid", "job control", "orphan") have no match.

## Notes

- GitHub Windows steps run at BELOW_NORMAL priority (`GetPriorityClass` 0x4000); lci steps at NORMAL (0x20). Only speed under
  load changes. Not reported.
- GitHub Linux steps have `oom_score_adj` 500 (the runner makes steps the first OOM victims); lci 0 (inherited). Not reported.
- GitHub Linux bash steps inherit two extra fds (142, 145) from the runner; lci gives 0, 1, 2 only (+3 and 255 from bash). Runner leak.
- On Windows lci passes the caller's `PWD` and `OLDPWD` to every step (host env, ADR 0032). GitHub has neither in python/pwsh
  steps. This is host env, but the value is the directory lci was started from, not the step directory.

## Checked and matching

- Windows (`vg-proc1`, Python ctypes): the step is in a Job Object on both sides; `CREATE_BREAKAWAY_FROM_JOB` is refused on both
  (ERROR_ACCESS_DENIED 5; no `BREAKAWAY_OK`/`SILENT_BREAKAWAY_OK`); Ctrl+C is ignored on both (PEB `ConsoleFlags` bit 0);
  `GetErrorMode` 0x3 on both; full CPU affinity; stdout and stderr are pipes (`GetFileType` 3).
- Linux: fds 0/1/2 blocking; `SigBlk` 0; SIGQUIT ignored in bash on both; nice 0; `NoNewPrivs` 0; umask 0022 (Linux and Git
  bash); full CPU affinity; fd1/fd2 are pipes; on 5b2d0a9 the step shell is not a session leader on either side (main starts
  steps with `Setsid`, so there it is).
- Background processes alive in the next step on both sides: `nohup sleep &`, a job-control `sleep &` (Linux), plain
  `Start-Process` (Windows). The Windows `Start-Process` process is gone after the lci run (Job Object close); GitHub ends it
  in "Complete job" (`Terminate orphan process: pid (7288) (PING)`).
- Windows Python children (`vg-life2`): `subprocess.Popen` with no flags, `DETACHED_PROCESS`, `CREATE_NEW_CONSOLE`,
  `CREATE_NO_WINDOW` and `CREATE_NEW_PROCESS_GROUP` all outlive the step and finish their 40 s sleep on both sides
  (`started+done`). So #74 (GitHub ends `start /b`) does not extend to Python children.

## Ruled out

- `kill 0` in a trap (`vg-proc2` job `killzero`): on GitHub the step shell is in the runner's process group, so `kill 0`
  signals the runner: "The runner has received a shutdown signal", job cancelled. In lci the step has its own group (ADR 0030),
  the step fails and later steps run. A runner pathology; lci should not copy it.
- `ulimit -n`/`-c`/`-s` (Linux): lci steps get the same values as a WSL shell outside lci (soft 10240, hard 1048576, core 0,
  stack 8192); GitHub's image differs (65536, unlimited, 16384). Host env.
- Already filed and fixed after 5b2d0a9, seen again: stdin `/dev/null` (#61), controlling tty `pts/0` (#208), SIGPIPE not ignored
  (#115), signal exit codes (#72). Covered earlier and not rerun: code page (#144), stdout/stderr pipes (#308), BOM (#309),
  invalid UTF-8 (#310), lone CR (#236), late child output (#237), > 64 KiB lines (#409/#410), timeout/cancel signals (#215),
  locale and tty env (xy.md), env-file encodings (n.md, w.md, yy.md), missing working-directory (n.md, ve.md).
