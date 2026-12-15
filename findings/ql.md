# QL: process environment of a step (stdin, console, job object, error mode, exit codes, odd cwd, NUL output)

lci builds: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. Source checked at main e363bbc7. A Linux
build of e363bbc7 (scratch) was run by hand in WSL on ql-helper (step helper of ADR 0170).

No new bug in this area. One comment candidate (#65, a re-check of an earlier comment). Every other probe matches
GitHub, is fixed on main, is a known open issue (#670), or is ruled out below. Not tested: see Notes.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ql-proc (run 1; Python probe had a ctypes bug) | 1 diff: `pwsh.priority` (ruled out) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49446047979 |
| ql-proc | 3 diffs: priority x2, job limit flags (ruled out) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49446305833 |
| ql-helper | (no Windows jobs) | 5 diffs: session/group leader (#674, fixed on main; main build matches) | https://github.com/sankalphs/lci-difftest/actions/runs/49446313727 |
| ql-nul | 1 diff: `o.keys` output order (#65 comment) | 1 diff: same | https://github.com/sankalphs/lci-difftest/actions/runs/49446747280 |
| ql-min-outorder | 3 diffs: `::set-output` order (#65 comment) | 3 diffs: same | https://github.com/sankalphs/lci-difftest/actions/runs/49447048827 |
| ql-needsorder | 1 diff: `mix` order (#65 comment) | 3 diffs: `mix` (#65 comment), `needs`, `needsall` (GitHub order unstable, ruled out) | https://github.com/sankalphs/lci-difftest/actions/runs/49447213567 |
| ql-out | 3 diffs: console code page 437 (#670, shared console; 65001 by hand) + the cmd step that fails from it | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49447926621 |
| ql-helper (rerun, read/tty/fd probes fixed) | (no Windows jobs) | 5 diffs: #674 (fixed on main; main build matches) | https://github.com/sankalphs/lci-difftest/actions/runs/49447934662 |
| ql-min-needsorder | 1 diff: `needs` order (GitHub unstable, ruled out) | 1 diff: same | https://github.com/sankalphs/lci-difftest/actions/runs/49447941898 (attempt 2: `downw` 2,3,1) |

## Comment candidates

- **#65** (checked on main 138b83f2): `steps.<id>.outputs.*` still lists outputs set with a stdout `::set-output`
  command in sorted name order; GitHub uses the write order. The comment of 2026-12-13 reported this on 6a2dd183;
  it is unchanged on 138b83f2 and on a main e363bbc7 build (Linux, run by hand). Cause:
  `internal/runner/step.go:742` copies the stdout outputs with `for _, k := range sortedKeys(out.outputs) {
  sr.putOutput(...) }`, so `OutputOrder` is sorted; outputs from `GITHUB_OUTPUT` keep their order. A step that runs
  `echo "::set-output name=zz::1"`, then `aa` = 2, then `mm` = 3: `join(steps.cmd.outputs.*, ',')` is `1,2,3` on
  GitHub and `2,3,1` in lci (Windows and Linux); the same values in `GITHUB_OUTPUT` give `1,2,3` on both. A step
  that writes `zz` with `::set-output`, `aa` to `GITHUB_OUTPUT`, then `mm` with `::set-output`: GitHub `1,3,2`,
  lci `3,1,2`. Runs https://github.com/sankalphs/lci-difftest/actions/runs/49447048827 (fixture
  `ql-min-outorder`) and https://github.com/sankalphs/lci-difftest/actions/runs/49447213567 (fixture
  `ql-needsorder`, marker `mix`).

## Notes

- ql-helper on main e363bbc7 (Linux build run by hand in WSL, private `LCI_STATE_DIR`): every marker and every
  exit code matches GitHub run 49446313727 (`sidleader`/`pgleader` n/False, `py.setsid` ok, SigIgn/SigBlk/SigCgt,
  exit codes 1, 137, 138, 139, 130, 44). The step helper of ADR 0170 fixes the 138b83f2 diffs (#674).
- Step `ulimit -Sn/-Hn/-Su/-c/-s` and `umask` in WSL equal the values of the shell that starts lci, for 138b83f2
  and for the main build (10240/1048576/46014/0/8192/0022): the Go NOFILE raise does not reach the steps, also
  through the main step helper. GitHub's values differ (host, sm.md).
- ql-nul first try used the file name `nul.yml`, a Windows reserved name; the harness publish failed. Renamed to
  `zerobytes.yml`; the failed publish dir was deleted.
- `needs.<job>.outputs.*` order is not a finding: GitHub's order changes between attempts, also for a job
  without a matrix (run 49447941898: attempt 1 gave the declaration order `1,2,3` in `downl` and `downw`; attempt 2
  gave `2,3,1` (sorted, as lci) in `downw` and `1,2,3` in `downl`). Same result as the earlier ss-out check for
  matrix jobs. The orchestrator may want to keep this out of #65.
- Code page: the harness Windows leg of ql-out got 437 (`[Console]::OutputEncoding`, `chcp`, InputEncoding),
  GitHub 65001, and the cmd step that passes `é` to python failed. By hand, lci started in a new hidden console
  (`Start-Process cmd.exe -WindowStyle Hidden`) on the same clone gives 65001 for all four values and the job
  passes. So the 437 comes from other lci runs on the shared console of the agents: open #670.
- Main build fds: under my `wsl ... bash script.sh` launch, steps of both 138b83f2 and e363bbc7 have an fd 7 on
  `/dev/ptmx` that the launching shell leaves open (not close-on-exec); the harness launch has none. lci passes
  inherited fds, as the runner does (GitHub steps have the runner's fds 142 and 145). Not an lci bug.
- Not tested: a grandchild that outlives its step (covered by #673, #739, #237, #74), a 1 MB line without a
  newline (hangs the GitHub job), `chcp` inside a step (#670), and stdout/stderr order across streams (two pipes
  on both sides; per-stream order and partial lines were tested).
- The host shell env had only `TERM` of the probed names (no `PYTHON*`, `LANG`, `LC_*`, `TZ`, colour vars).

## Checked and matching

ql-proc, Windows (138b83f2):
- Python step (`shell: python {0}`): `GetErrorMode` 0x8003 (Go runtime and GitHub agree), `IsProcessInJob` true,
  `GetFileType` of stdin/stdout/stderr 3 (pipe), Ctrl-C ignore bit of the step process 0, no console window,
  `CREATE_BREAKAWAY_FROM_JOB` child fails with error 5 on both (GitHub's job also refuses breakaway),
  `DETACHED_PROCESS` and `CREATE_NEW_PROCESS_GROUP` children start, `sys.stdin.read()` returns '' at once,
  `isatty` false, stdout encoding cp1252.
- pwsh: `[Console]::IsInputRedirected` True, `[Console]::In.Peek()` -1, `Start-Process -NoNewWindow -Wait` exit 3.
- `working-directory: dir with ü` for pwsh, cmd (Python child and `%%~nxI`), Git bash; `working-directory:
  emoji 😀 x` for python and cmd: same UTF-8 bytes of the leaf name on both (cmd `echo` of `ü` gives U+FFFD in
  the log on both).
- `working-directory` deeper than 260 characters (relative path of 310 characters, made with `\\?\`): pwsh, cmd,
  Git bash and python steps all fail on both; `rm -rf` of the tree in Git bash works on both.
- Exit codes: pwsh `exit 256` (1), cmd `exit 3000000000` (-1294967296), cmd `exit /b -1073741510` (-1073741510,
  the Ctrl-C NTSTATUS: a plain failure, the job goes on), python `os._exit(0xC000013A)`, Git bash `exit 256`
  (success): `exit_codes` lists and outcomes equal.

ql-proc, Linux: `working-directory` with `ü` and an emoji for bash, python (`getfilesystemencoding` utf-8) and sh;
`exit 256` (success), python `sys.exit(-1)` (255).

ql-helper, Linux (both builds where not named): SigIgn 0x1004 (bash) / 0x1001000 (python), SigBlk, SigCgt, stdin
is a fifo, `exec setsid sleep 3` from a child waits, `kill -9 $$` 137, `kill -QUIT $$` ignored by bash (success),
`kill -USR1 $$` 138, python SIGSEGV 139, `kill -INT $$` 130, TERM trap runs and the step goes on, `exit 300` (44),
PR_GET_PDEATHSIG 0.

ql-nul (both OSes, 138b83f2): NUL bytes in step output and in workflow commands match. Log lines keep the NUL
(`[a\0b]`, `[\0]`, `[end]\0`), pwsh `` `0 `` in `Write-Output` and `[Console]::Out.Write`; `::set-output` with a
NUL in the value keeps it (`toJSON` gives `"a\u0000b"`, `"v\u0000"`); a NUL in the name sets an output that
`steps.s.outputs['k']` does not find; text or a NUL before `::` is not a command on both; `::add-mask::se\0cret`
masks `se\0cret` but not `se`; `::add-mask::xy\0` masks `xy\0` but not `xy`; lines of only NULs and a NUL
without a newline do not stop later output.

ql-out (both OSes, 138b83f2; Linux also on the main build): 60 alternating stdout/stderr lines all arrive; a
partial line finished 2 s and 4 s later is one line (`pc=late`, `pd=midend`, stderr `pe=late`); a `::set-output`
finished 2 s later sets `ab`; an `::add-mask::` finished 2 s later masks `secret7`; a stdout fragment with a full
stderr line in between stays one line on each stream (`pf=x`, `pg=1`); lone CR splits lines (`cr1`, `cr2`, `cr3`,
#236 fixed); invalid UTF-8 in plain output gives U+FFFD per byte; Python stdout encoding and non-ASCII output (Linux
UTF-8; Windows cp1252: `é` is U+FFFD in the log and `✓` raises UnicodeEncodeError on both); pwsh `$OutputEncoding`
65001; pwsh decoding of `cmd /c echo é` (C3-A9); cmd `echo é` from the UTF-8 script.

ql-helper rerun: `read -t 2` rc 1 (EOF), `/dev/tty` fails, stdin a fifo; fds 0-3 and 255 are pipes/script file on
both (GitHub also 142 and 145, the runner's leak).

## Ruled out

- Windows step priority class: GitHub BelowNormal (0x4000), lci Normal (0x20). Already ruled out in rx.md and
  vg.md: the GitHub worker process runs at the lower priority on the image; the runner's
  `DecreaseProcessPriority` is Linux only (oom_score_adj, #675). No workflow-visible effect except speed.
- Windows job object limit flags: GitHub 0x0 (the step is in a job without limits), lci 0x2000
  (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, ADR 0030: the tree dies with lci). Breakaway fails on both.
- `needs.<job>.outputs.*` order (lci sorted, GitHub declaration order or sorted, changing between attempts):
  see Notes.
- Linux session and process group leader on 138b83f2 (`os.setsid()` EPERM): #674, fixed on main by add1f7ab
  (ADR 0170); main build checked.
