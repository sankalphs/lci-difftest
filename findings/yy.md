# YY: step shells (powershell 5.1, pwsh, cmd, bash/sh on Windows, python, custom templates, Linux sh/pwsh)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04).

Status: done (Windows host and WSL). 2 findings (both low), 8 fixtures.

## 1. (low, design question) Windows: `shell: pwsh` ignores a `pwsh.cmd` / `pwsh.bat` shim earlier on PATH (GITHUB_PATH); GitHub runs the first PATHEXT match, lci always runs a `pwsh.exe`

- OS: Windows. Linux matches (a `pwsh` shim on GITHUB_PATH runs on both).
- Minimal fixture `fixtures/yy-min-pwshshim` (branch `fx/yy-min-pwshshim`), `tools/shims/pwsh.cmd` = `@echo DIFF::shim.pwsh=used` / `@exit /b 0`:

```yaml
on: push
jobs:
  pwsh-shim:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - shell: python
        run: |
          import os
          with open(os.environ["GITHUB_PATH"], "a") as f:
              f.write(os.path.join(os.environ["GITHUB_WORKSPACE"], "tools", "shims") + "\n")
      - shell: pwsh            # tools\shims\pwsh.cmd is first on PATH
        run: |
          Write-Output "DIFF::real.pwsh=ran"
          exit 4
  python-shim:                # control: the same with python.cmd and shell: python
```

- Reproduce: `python harness/difftest.py all yy-min-pwshshim`, or in a clone of `fx/yy-min-pwshshim`:
  `lci run --json --no-cache --parallel 1`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47970870124): the step runs the shim
  (`shim.pwsh=used`), job `success`. The runner's WhichUtil takes, per PATH directory in order, `pwsh` + each PATHEXT
  extension (`.COM;.EXE;.BAT;.CMD;...`).
- Actual (lci): the step runs the real `pwsh.exe` (`real.pwsh=ran`), exits 1, job `failure`, `run.job_failed`.
  The control job (`python.cmd` shim, `shell: python`) matches GitHub: lci finds it with PATHEXT. In yy-shells3 the
  `node.cmd` and `powershell.cmd` shims also match; only pwsh differs.
- Likely cause: `internal/shell/pwsh.go:52` (`ResolvePwsh` looks for the file name `pwsh.exe` only), called from
  `internal/executor/local.go:375` (`LookPath`, `case shell.Pwsh`). ADR 0064 picks `pwsh.exe` before the
  WindowsApps alias; it does not say anything about `.cmd`/`.bat` shims. Not tested: steps without `shell:` (default
  pwsh) are expected to behave the same, as they use the same lookup.
- Design check: ADR 0009 makes bash resolution "independent of PATH order" on purpose, and ADR 0064 makes pwsh
  resolution prefer a real `pwsh.exe`. So this is the same design question as #254, now for pwsh.
- Duplicate check: #254 (bash/sh ignore PATH, design question, open) and #253 (cmd ignores PATH) are the same class
  for other shells; #231 (PATHEXT in env) and #330 (relative GITHUB_PATH entry) are different. Searches "pwsh PATH",
  "pwsh.cmd", "shim GITHUB_PATH shell", "PATHEXT shell lookup" on sankalphs/lci and Sathvikar01/lci: no match
  (Sathvikar01 #501 is LookPath case for `.exe` names, fixed). Best as a comment on #254.
- Severity: low. A batch shim named pwsh is rare (pyenv-win style `.bat` shims exist for python, which works).

## 2. (low) Windows: lci starts step programs with an unquoted program path in the command line; GitHub (.NET Process) always quotes it

- OS: Windows (raw command line; Linux has argv).
- Minimal fixture `fixtures/yy-min-cmdline`:

```yaml
on: push
jobs:
  cmdline:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: echo DIFF::cmd.first=%CMDCMDLINE:~0,1%
      - shell: powershell
        run: Write-Output ("DIFF::powershell.first=" + [Environment]::CommandLine.Substring(0, 1))
      - shell: python
        run: |
          import ctypes
          f = ctypes.windll.kernel32.GetCommandLineW
          f.restype = ctypes.c_wchar_p
          print("DIFF::python.first=" + f()[0])
```

- Reproduce: `python harness/difftest.py all yy-min-cmdline`, or in a clone of `fx/yy-min-cmdline`:
  `lci run --json --no-cache --parallel 1`, then read the `*.first` markers in the step logs.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47970875712): the command line starts with
  `"` for cmd, powershell and python. Only the first character was measured; the full form
  (`"C:\Windows\system32\cmd.EXE" /D /E:ON ...`) is inferred from .NET `BuildCommandLine`, which quotes `FileName`
  when it is not quoted yet. The arguments after the program match (yy-shells1 `w16.args`, `w29`, `w30`).
- Actual (lci): `C` for all three (an unquoted `C:\...` path). Also in yy-shells3 (`r03b`, `r06`;
  run https://github.com/sankalphs/lci-difftest/actions/runs/47970592740). pwsh shows no diff because .NET Core
  rebuilds `[Environment]::CommandLine` from argv.
- Likely cause: `internal/executor/proc_windows.go:19` `line := syscall.EscapeArg(p.Path)` quotes only a path with a
  space, tab or quote. GitHub form: `"` + path + `"` always.
- Impact: only programs that read the raw command line: batch scripts that parse `%CMDCMDLINE%` (not tested with a
  real-world idiom), PowerShell 5.1 / .NET Framework
  `[Environment]::CommandLine`, `GetCommandLineW`. A `.cmd`/`.bat` program (shim, finding 1) gets its path through
  `cmd /c` unquoted, so a path with `&` or `^` but no space may break in lci only (not tested).
- Duplicate check: searches "CMDCMDLINE", "command line quote program path", "GetCommandLine", "EscapeArg" on
  sankalphs/lci and Sathvikar01/lci: no match (Sathvikar01/lci#505 is about quoted paths inside custom templates, not
  the program).
- Severity: low.

## YX Linux check

WSL started on 2026-12-08. `python findings/yx_tool.py wsl <fx>` then `cmp <fx>` for the three YX minimal fixtures
(`out/<fx>/yx-linux.json`, `out/<fx>/yx-report.md`). Result: **Linux is the same as Windows** for all three.

| fixture | issue | linux result |
|---|---|---|
| yx-min-coenull | #391 | same as Windows: a-matrix and b-empty `RUN GitHub=failure lci=success`, `test` legs and `release` run only in lci (11 diffs on each side, identical). c-step MATCH. |
| yx-min-iferrrt | #392 | same as Windows: `RUN GitHub=success lci=failure (1 of 4 jobs failed)`, `report` prints `failure` (GitHub `skipped`), `rollback` runs only in lci. |
| yx-min-notsuccess | #393 | same as Windows: `notify` (`!success()`) and `notify2` (`success() != true`) skipped in lci, run on GitHub. |

## Fixtures

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| yy-shells1 (36 Windows cases, 13 Linux cases, matrix build) | 1 diff: `w17.name` (cmd non-ASCII file name, #144) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47970089176 |
| yy-shells3 (script location/name/kept, command-line quoting, custom template argv, PATH shims) | 6 diffs: pwsh.cmd shim (finding 1), program not quoted in the command line (finding 2) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47970592740 |
| yy-shells2 (file bytes written by each shell, script file bytes, env/output files, job defaults with a custom template) | 2 diffs, not bugs: `s_bash_custom.bin` (ADR 0031 LF), `f09.txt` (host perl is Git's MSYS perl) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47970271568 |
| yy-shells4 (console/stdin: redirection flags, window width, Format-Table width, cmd timeout/choice/pause/set /p/mode, Read-Host, input()) | 3 diffs: `c05` GNU timeout on PATH (harness), `c06` choice (#61, fixed on main) | 1 diff: `l1.ftWidth` 80 vs 120 (#208, fixed on main) | https://github.com/sankalphs/lci-difftest/actions/runs/47970882191 |
| yy-min-pwshshim | finding 1 (pwsh-shim job); python-shim control MATCH | no Linux jobs | https://github.com/sankalphs/lci-difftest/actions/runs/47970870124 |
| yy-min-cmdline | finding 2 (3 markers) | no Linux jobs | https://github.com/sankalphs/lci-difftest/actions/runs/47970875712 |
| yy-min-cmdwait | `timeout` 125 vs 1 (harness PATH), `choice` passes in lci (#61, fixed on main) | no Linux jobs | https://github.com/sankalphs/lci-difftest/actions/runs/47971120746 |
| yy-min-pwshwidth | no Windows jobs | `/dev/tty` open, `stty </dev/tty` hangs to the job timeout, pwsh width 80 (#208, fixed on main) | https://github.com/sankalphs/lci-difftest/actions/runs/47971127688 |

## Comment candidates

- **#254** (bash/sh ignore PATH, design question): if finding 1 is not filed on its own, add pwsh: a `pwsh.cmd` shim
  earlier on PATH runs on GitHub, lci runs `pwsh.exe` (`internal/shell/pwsh.go:52`). Run 47970870124.
- **#144** (host console code page 437, open): it does not mention file names. A cmd step `echo x> é.txt` makes the file
  `├⌐.txt` in lci (char codes `9500,8976`), `é.txt` on GitHub (`233`). The wrong name stays on disk for later steps.
  yy-shells1 `w17`, run https://github.com/sankalphs/lci-difftest/actions/runs/47970089176.

## Notes

- Extra evidence for closed issues, for the record only (do not post on closed, fixed issues; recheck after the next
  build):
  - #61 (stdin NUL; fixed by f0aef299 after 5b2d0a9): with NUL stdin, `choice /c yn /d y /t 1` waits and takes the
    default (errorlevel 1, step passes); GitHub's empty pipe gives `ERROR: The file is either empty or does not
    contain the valid choices.` (255, step fails). Run 47971120746.
  - #208 (Linux /dev/tty; fixed by 28d687ba after 5b2d0a9): with a controlling terminal, pwsh on Linux formats tables
    at 80 columns (`[Console]::WindowWidth` 80, GitHub 0; Format-Table 120), so a wide `Format-Table` drops columns in
    lci only (`versionShown=False`); `stty size </dev/tty` hangs until the job timeout. Run 47971127688.
- Not tested: non-ASCII text on stdout and `chcp` output (expected #144 / #310 class); workflow-level
  `defaults.run.shell` (XN matched it); `perl {0}` on Windows with a native perl (host has only Git's MSYS perl).
- WSL started this session (2026-12-08); all Linux legs ran. lci was run with `--parallel 1` (difftest.json `lci_args`).
- Fixes after 5b2d0a9 on main: f0aef299 (stdin empty pipe, #61), 28d687ba (Unix step in a new session, #208). Diffs
  from those two classes are not reported as new.
- Findings 1 and 2: the code is unchanged on main (`proc_windows.go:18`, `pwsh.go:52`).
- yy-shells3 compare first failed with `WinError 1455` (paging file too small) in the `gh` stage; I reran `gh` and
  `compare` only.
- The YX leftover `~/difftest-work/fx_yx-graph1-53c90bd5` in WSL is deleted.
- GitHub facts measured here: `shell: powershell` with native stderr and no `2>&1` does not fail (no
  NativeCommandError); with `2>&1` it fails. `cmd`: `echo` does not reset ERRORLEVEL, so a failed `dir` earlier makes
  the step fail with 1. `timeout /t` on GitHub fails at once: `ERROR: Input redirection is not supported` (1).
  pwsh on ubuntu-latest: `[Console]::WindowWidth` 0, Format-Table 120 columns.

## Checked and matching

yy-shells1 (Windows host and WSL = GitHub; exit codes of every failed step equal):
- powershell 5.1: native command fails mid script (`lec=3`, step fails at the suffix), native stderr without and with
  `2>&1` (no NativeCommandError without the redirect, failure with it), `Write-Error`, `Continue` + `Write-Error`,
  `throw`, `exit 7`, `$ErrorActionPreference` = `Stop`, native fail then native ok, a `.ps1` from the repo whose
  last native command fails (`lec=2`, step fails).
- powershell 5.1 script file: no BOM (`36,69,114`), CRLF, `.ps1`; non-ASCII literal read as ANSI
  (`195,169,226,8218,172,...`) on both. pwsh: UTF-8 (`233,8364,252`).
- powershell 5.1 `>>` / `Out-File -Append` (UTF-16 LE with BOM) into GITHUB_OUTPUT / GITHUB_ENV: read on both.
- cmd: failing command not last (`el=1`, step fails with 1), `exit /b 4` mid script, `%%`, `!X!` with /V:OFF,
  undefined `%VAR%`, `setlocal EnableDelayedExpansion`, `^^!`, `%~x0` = `.cmd`, `%CMDCMDLINE%` arguments
  (`/D /E:ON /V:OFF /S /C "CALL "X""`), a repo `.cmd` called with `call`.
- bash on Windows (pipefail fails), sh on Windows (no pipefail), python `sys.exit('msg')` (1), python UTF-8 source,
  buffered print lost by `os._exit(0)`, custom `pwsh -NoProfile -Command "& '{0}'"` (fix-ups apply, exit 5),
  custom `powershell ... -File "{0}"` (exit 6, `.ps1`), custom `cmd /V:ON /C "{0}"` (`!X!`, `.cmd`, exit 3),
  `node {0}` (no extension, exit 4), `python -u {0}` (`.py`), pwsh and powershell `-command ". 'X'"` arguments.
- Linux: `sh` is dash (`$-` = `e`, `echo 'a\nb'` = 2 lines), default shell `bash -e` (`ehB`, pipefail off),
  `shell: bash` pipefail, pwsh native fail mid (exit 1), pwsh script bytes (no BOM, `.ps1`), pwsh native stderr,
  python `sys.exit('msg')`, `perl {0}` (no extension, exit 3), custom `bash --noprofile --norc -e {0}`, bashism in
  `sh` (`[[` fails, script goes on), pwsh `GetCommandLineArgs`.

yy-shells2: bytes of files written by powershell 5.1 (`>` UTF-16 BOM, `Set-Content` ANSI, `Out-File -Encoding utf8`
BOM, `WriteAllText`), pwsh (`>`, `Out-File`), cmd (`echo é€> f`), python `open()` default (cp1252, CRLF), bash,
node; GITHUB_OUTPUT values with non-ASCII from powershell/pwsh/cmd/python/bash; GITHUB_ENV from powershell UTF-8 BOM;
script file bytes of cmd (block and one-line `run:`), python, pwsh, powershell; job `defaults.run.shell: bash
--noprofile --norc -e {0}` on Windows (no pipefail). Linux: pwsh `>`, python, dash printf, sh/pwsh/perl script bytes,
perl `die` exit code.

yy-shells3: script file in RUNNER_TEMP with a GUID name (pwsh, python, cmd, bash, powershell; Linux bash), script kept
after the step, custom template argv (`"a b" 'c d' e\"f "g""h" "" x %YYV% $YYV ~ "i\\" j\\k`: no env expansion, no
single-quote grouping, on Windows (python, node) and Linux (python)), `python.cmd` / `node.cmd` / `powershell.cmd`
shims on GITHUB_PATH (used on both), Linux `python` / `pwsh` / `sh` shims on GITHUB_PATH (used on both).

## Ruled out

- yy-shells1 `w17.name` (cmd `echo x> é.txt` makes `├⌐.txt` in lci): the host console code page 437, #144 (comment
  candidate above).
- yy-shells2 `s_bash_custom.bin`: lci writes LF for a custom `bash ... {0}` script on Windows, GitHub CRLF; ADR 0031
  (same step result).
- yy-shells2 `f09.txt`: `perl {0}` on the host is Git's MSYS perl (LF); GitHub runs Strawberry perl (CRLF). Environment.
- yy-shells4 / yy-min-cmdwait `timeout` exit 125: the harness starts lci from Git Bash, so Git's `/usr/bin` (GNU
  `timeout`: "invalid time interval '/t'") is before System32 on PATH. Host environment (ADR 0032), not lci.
- yy-shells4 `c06` / yy-min-cmdwait `choice`: #61 (stdin is NUL), fixed on main by f0aef299 after 5b2d0a9.
- yy-shells4 `l1.ftWidth`, yy-min-pwshwidth: #208 (controlling terminal), fixed on main by 28d687ba after 5b2d0a9.
- yy-shells4 `c01`..`c04`, `c07`..`c10`, `readhost`: MATCH (console redirection flags, `[Console]::WindowWidth`,
  Windows Format-Table width, `pause`, `set /p <nul`, `mode con`, `Read-Host` and `input()` at EOF).
