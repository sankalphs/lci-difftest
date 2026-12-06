# Findings: prefix h (process lifetime, exit status, Windows specifics)

lci version: Windows `lci 0.0.0-dev+1bd0c06` (1bd0c06), WSL bfbcbe4 (same tree).
Run each minimal fixture with `python harness/difftest.py all <fixture>` from `D:\Coding\lci-difftest`.
Note: on this host, `git push` failed twice with `Out of memory, malloc failed (tried to allocate 1048576000 bytes)`.
The global `http.postBuffer` is 1 GB. As a workaround, I ran the harness with
`GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576`. I did not change the harness.

## 1. A step killed by a signal has exit code -1; GitHub reports 128+N (143 for SIGTERM, 137 for SIGKILL)

- OS: linux
- Minimal fixture: `h-min-signal-exit`

```yaml
on: push
jobs:
  term:
    runs-on: ubuntu-latest
    steps:
      - run: kill -TERM $$
  kill9:
    runs-on: ubuntu-latest
    steps:
      - run: kill -KILL $$
```

- Reproduce: `python harness/difftest.py all h-min-signal-exit`. Then read `exit_code` of the step in `<log_dir>/result.json`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647873537): `##[error]Process completed with exit code 143.` (term) and `137` (kill9).
  h-signal (run 47646494337) gives the same pattern: INT=130, HUP=129, python `os.kill(SIGKILL)`=137, `os.abort()`=134, pwsh `kill -9 $PID`=137.
- Actual (lci): the step fails with `"exit_code": -1`, `"error": ""`. The step log has no exit line.
  The schema defines -1 as "no process exited ... or the step did not exit by itself". The agent JSON (`failures[].exit_code`) therefore says "no exit code" for a step that a signal ended.
  Conclusions and outcomes match.
- Likely cause: `internal/executor/local.go:238` returns `cmd.ProcessState.ExitCode()`. Go returns -1 for a signaled process.
  To fix, map `WaitStatus.Signaled()` to `128 + Signal()`, as .NET does in the runner.
- Duplicate check: "signal exit code", "killed by signal", "exit_code -1" on both repos. No match. Sathvikar01 #99 and #298 are about other -1 or 0 codes. No ADR text says that a signal gives -1 (grep of `docs/decisions` for "signal", "did not exit by itself").

## 2. Windows: a negative exit code is reported as unsigned (4294967295, not -1)

- OS: windows
- Minimal fixture: `h-min-win-negexit`

```yaml
on: push
jobs:
  cmdneg:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: exit /b -1
  pwshneg:
    runs-on: windows-latest
    steps:
      - shell: pwsh
        run: '[Environment]::Exit(-5)'
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47648309909): `Process completed with exit code -1.` and `-5.`
  h-exitcodes (run 47646498208) also gives python `raise SystemExit(-1)` = -1. h-signal gives python `os.abort()` = `-1073740791` (0xC0000409).
- Actual (lci): `exit_code` 4294967295, 4294967291, and 3221226505 for the abort.
  NTSTATUS crash codes (0xC0000005 and others) are therefore shown as large positive numbers, not the signed values that GitHub logs.
- Likely cause: `internal/executor/local.go:238`. On Windows, Go's `ExitCode()` returns `int(uint32)`. Convert with `int(int32(uint32(code)))` on Windows.
- Duplicate check: "negative exit code", "4294967295" on both repos. No match.

## 3. A background process that leaves the step's process group (`setsid`) lives on after the job ends; GitHub kills it

- OS: linux
- Minimal fixture: `h-min-setsid-leak`

```yaml
on: push
jobs:
  start:
    runs-on: ubuntu-latest
    steps:
      - run: setsid sleep 187 > /dev/null 2>&1 < /dev/null &
      - run: sleep 2
  after:
    needs: start
    runs-on: ubuntu-latest
    steps:
      - run: |
          if pgrep -f 'sleep 187' > /dev/null; then echo "DIFF::leaked=1"; else echo "DIFF::leaked=0"; fi
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47648315622): `leaked=0`.
  The "Complete job" log of h-bgproc (run 47646510688, job 146072587920) has `Cleaning up orphan processes` / `Terminate orphan process: pid (2349) (sleep)` for the setsid sleep.
  GitHub likely finds orphans by the `RUNNER_TRACKING_ID` env var. lci does not set it: h-bgproc gives `has_tracking_id` GitHub=1, lci=0.
- Actual (lci): `leaked=1`. After `lci run` ends, `pgrep -af "sleep 18"` in WSL still lists `sleep 182` from h-bgproc. The process outlives the whole run, not only the job.
  A later job or run on the same host can see it, for example a server on a port, or a lock.
  This also breaks ADR 0030 ("lives until the leg ends, as on GitHub").
- Note: the first version, with only the setsid step in the job, matched. The leg ended before `setsid()` ran, so the group kill still caught it. The second step is needed.
- Likely cause: `internal/proctree/proctree_unix.go:57`. `Kill` sends SIGKILL to the process group only. Also `Empty()` at line 69 releases the tree at step end when the group is empty, but a setsid child is still running.
  A per-leg tracking id (env var scan, as the runner does), a cgroup, or `PR_SET_CHILD_SUBREAPER` would catch it.
- Duplicate check: "setsid", "orphan process", "background process leg". Sathvikar01 #498 (cancel race) and #499 (recycled PGIDs) are related code, not this case. Sathvikar01 #925 (closed) is about lci's own background git process outliving the run, not a step process.

## 4. Windows: a background process started with `start /b`, `start` or `Start-Process -NoNewWindow` lives on until the leg ends; GitHub kills it soon after the step ends

- OS: windows
- Minimal fixture: `h-min-startb`

```yaml
on: push
jobs:
  startb:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: |
          start "" /b pwsh -NoProfile -Command "Set-Content $env:RUNNER_TEMP\sb1.txt started; Start-Sleep -Seconds 40; Add-Content $env:RUNNER_TEMP\sb1.txt done"
          ping -n 3 127.0.0.1 > nul
      # same with `start ""` (sb2) and `Start-Process -NoNewWindow` (sb3);
      # plain `Start-Process` (sb4) and bash `&` (sb5) are controls
      - shell: pwsh
        run: |
          Start-Sleep -Seconds 50
          foreach ($i in 1..5) { $f = "$env:RUNNER_TEMP\sb$i.txt"; Write-Output "DIFF::sb$i=$(if (Test-Path $f) { (Get-Content $f) -join '+' } else { 'none' })" }
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647890404): `sb1=started`, `sb2=started`, `sb3=started`. Each process was killed before it finished its 40 s sleep.
  The controls `sb4` (plain `Start-Process`) and `sb5` (bash `&`) are `started+done` on both sides.
  For `start /b`, h-bgproc (run 47646510688) shows the process is already gone in the next step: `cmd_bg_alive` GitHub=0, lci=1. For `start ""` and `-NoNewWindow`, the evidence is only "killed within 40 s".
- Actual (lci): `sb1/sb2/sb3=started+done`. The process lives until the leg ends.
  A workflow that starts a server with `start /b` in one step and uses it in a later step passes in lci and fails on GitHub.
- Likely cause: lci keeps every leftover process of a step tree until `Workspace.Close` (ADR 0030 line 23, `internal/executor/local.go:230`).
  The GitHub Windows runner ends the processes that share the step's console when the step ends. Only a process with its own console (plain `Start-Process`) stays.
  I did not find the exact runner mechanism. The behaviour is shown by the run above.
- Duplicate check: "start /b", "Start-Process", "background process Windows" on both repos. No match.

## 5. (low priority) A step that prints one line of about 1 MB passes; on GitHub the step hangs until the job timeout

- OS: both
- Minimal fixture: `h-min-bigout`

```yaml
on: push
jobs:
  oneline:
    timeout-minutes: 2
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: python
        run: |
          print("y" * 1100000)
          print("DIFF::after_1m_line=1")
  manylines:   # control: 13000 lines of 100 chars (about 1.4 MB) + DIFF::after_many=1
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47648747525): `oneline` is `cancelled` at the 2 min job timeout on both OS. The step never ends and `after_1m_line` is not printed.
  `manylines` passes on GitHub and matches lci. So the trigger is the single long line, not the total size. h-output (run 47646525943) shows the same: that job hung until its 5 min timeout.
- Actual (lci): `oneline` passes in about 1 s and prints `after_1m_line=1`.
- Note: this is GitHub runner behaviour, not a wrong value in lci. A step that prints minified JSON or a base64 blob of about 1 MB on one line is green in lci and red (cancelled) on GitHub. lci could warn about a line over 1 MB (it already cuts at 64 KiB, ADR 0033). The orchestrator decides whether to file it.
- Likely cause: no lci bug site. `internal/runner/output.go:245` is where lci sees the long line.
- Duplicate check: "long line", "1 MB line", "line length" on both repos. Only the 64 KiB cut issues (Sathvikar01 #468, #560) and `lci logs` memory issues (#40, #103). No match.

## Ruled out (not reported)

- A log line over 64 KiB is cut into two lines (h-min-longline, run 47648322255; h-output2, run 47647894471). `print("x"*65536 + "DIFF::ghost=1")` gives a separate `DIFF::ghost=1` line in the lci log, and none on GitHub. ADR 0033 line 21 documents the cut: "A line over 64 KiB without a newline is cut into parts, so a progress bar cannot grow memory without end". Related: Sathvikar01 #468 and #560, both closed. Side effect the ADR does not name: text after the cut point appears as a line of its own, and a `^DIFF::`/`^::` grep matches it. Workflow commands are not cut, so no false annotation is made (checked: no `ghost-warning` annotation).
- Step timeout kills the whole tree (h-steptimeout, run 47646559071): GitHub leaves children of a timed-out step alive (`bash_child_alive=1`, `pwsh_child_alive=1`); lci kills them. ADR 0035 ("A timeout kills the process tree") and ADR 0030 document this. Conclusion and outcome match (`failure`).
- h-git `red` on Linux: lci's checkout fails with `the workspace HEAD is 02fbba1308b6, not the tested commit ... (the work tree changed during the run)`, because the `git` job ran `git commit` in the shared working tree. This is ADR 0040 (checkout checks HEAD) and ADR 0079 (shared tree by default, `--isolate` opt-in). Side note for the orchestrator: an in-job `git commit` lands on the developer's real branch in the default mode.
- h-envwin `bash_msystem` GitHub=UCRT64, lci=MINGW64: the Git for Windows build on the host (environment).
- Exec bit and symlinks: the harness pushes from Windows with `git add -A`, so every file is `100644` (checked with the git trees API for h-perms). A committed `+x` script or symlink cannot be tested with this harness. Runtime `chmod +x`/`ln -s` across steps matched.
- `-1` codes in the harness `exit_codes` lists of other children: finding 1 shows that some of those `-1` values (a signal kill) do have a GitHub exit line.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| h-signal | 1 diff (finding 2: abort code) | 2 diffs (finding 1) | 47646494337 |
| h-exitcodes | 1 diff (finding 2) | MATCH | 47646498208 |
| h-pwsh-exit | MATCH | MATCH | 47646502285 |
| h-cmd | MATCH | MATCH (no Linux jobs) | 47646506405 |
| h-bgproc | 2 diffs (finding 4, tracking id) | 2 diffs (finding 3, tracking id) | 47646510688 |
| h-envwin | 1 diff (MSYSTEM, env) | MATCH | 47646514832 |
| h-wdspace | MATCH | MATCH | 47646519000 |
| h-output | 26 diffs (finding 5; rest of job never ran on GitHub) | 26 diffs (same) | 47646525943 |
| h-output2 | 1 diff (64 KiB cut, ADR 0033) | 1 diff (same) | 47647894471 |
| h-git | MATCH | 2 diffs (ADR 0040/0079, ruled out) | 47646547222 |
| h-perms | MATCH | MATCH | 47646550882 |
| h-latewrite | MATCH | MATCH | 47646554712 |
| h-steptimeout | 1 diff (ADR 0035) | 2 diffs (ADR 0035) | 47646559071 |
| h-min-signal-exit | MATCH (no Windows jobs) | 2 diffs (finding 1) | 47647873537 |
| h-min-win-negexit | 2 diffs (finding 2) | MATCH (no Linux jobs) | 47648309909 |
| h-min-setsid-leak | MATCH (no Windows jobs) | 1 diff (finding 3) | 47648315622 |
| h-min-startb | 3 diffs (finding 4) | MATCH (no Linux jobs) | 47647890404 |
| h-min-bigout | 3 diffs (finding 5) | 3 diffs (finding 5) | 47648747525 |
| h-min-longline | 1 diff (ADR 0033) | 1 diff (ADR 0033) | 47648322255 |
