# Findings: prefix zg (Windows script shells: pwsh, powershell, cmd, custom templates)

lci versions: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same tree).
Generator: `findings/zg_gen.py` (helpers `findings/zg_files/h.ps1`, `cp.ps1`). Runner source checked:
actions/runner `src/Runner.Worker/Handlers/ScriptHandler.cs`, `ScriptHandlerHelpers.cs` (main).

## 1. Custom shell with `pwsh.exe`, `powershell.exe`, `cmd.exe` or a path to the program: lci adds the pwsh/cmd fix-ups; GitHub adds them only for the exact words `pwsh`, `powershell`, `cmd`

OS: both (Windows: `pwsh.exe`, `powershell.exe`, `cmd.exe`, `C:\Windows\System32\cmd.exe`, `C:\...\powershell.exe`; Linux: `/tmp/zgpw/pwsh`)

The runner calls `ScriptHandlerHelpers.FixUpScriptContents(shellCommand, contents)` with the first word of `shell:` as it is. Its `switch` has only `case "cmd"`, `case "powershell"`, `case "pwsh"` (ordinal, case-sensitive). So `pwsh.exe ...`, `cmd.exe ...` or `/usr/bin/pwsh ...` gets no `$ErrorActionPreference = 'stop'`, no `exit $LASTEXITCODE` suffix and no `@echo off`. lci's `Script()` keys on `Command.Program()`, which takes the base name, lower-cases it and removes `.exe`. So these templates get the fix-ups in lci. Effects: `$ErrorActionPreference` is `Stop` (GitHub `Continue`); a failing native command fails the step in lci (exit 3) and passes on GitHub; cmd does not echo commands in lci (GitHub echoes `D:\a\...>echo ...` lines; `echo` alone prints `ECHO is on.`).

The extension is the same on both sides (none for these names; `Extension()` matches the runner's table, #907).

Minimal workflow (`fixtures/zg-min-exefixup`):

```yaml
name: zg-min-exefixup
on: push
jobs:
  fx:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: pwshexe
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: pwsh.exe -NoProfile -Command "Invoke-Expression (Get-Content -Raw -LiteralPath '{0}')"
        run: |
          Write-Output "DIFF::pwshexe_eap=$ErrorActionPreference"
          cmd /c exit 3
          Write-Output "DIFF::pwshexe_after=$LASTEXITCODE"
      - id: cmdexe
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: cmd.exe /D /C "copy /y {0} %RUNNER_TEMP%\zgx.cmd >nul & %RUNNER_TEMP%\zgx.cmd"
        run: |
          echo > "%RUNNER_TEMP%\st.txt"
          set /p S=<"%RUNNER_TEMP%\st.txt"
          echo DIFF::cmdexe_echo=%S%
      - name: link pwsh
        if: runner.os == 'Linux'
        run: mkdir -p /tmp/zgpw && ln -sf "$(command -v pwsh)" /tmp/zgpw/pwsh
      - id: pwshpath
        if: runner.os == 'Linux'
        continue-on-error: true
        shell: /tmp/zgpw/pwsh -NoProfile -Command "Invoke-Expression (Get-Content -Raw -LiteralPath '{0}')"
        run: |
          Write-Output "DIFF::pwshpath_eap=$ErrorActionPreference"
          sh -c 'exit 3'
          Write-Output "DIFF::pwshpath_after=$LASTEXITCODE"
      - if: always()
        shell: bash
        run: |
          echo "DIFF::o_pwshexe=${{ steps.pwshexe.outcome }}"
          echo "DIFF::o_cmdexe=${{ steps.cmdexe.outcome }}"
          echo "DIFF::o_pwshpath=${{ steps.pwshpath.outcome }}"
```

Steps to reproduce: commit the workflow, `lci run --json` on Windows and on Linux.

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47708887378):
- Windows: `pwshexe_eap=Continue`, `pwshexe_after=3`, `o_pwshexe=success`; `cmdexe_echo=ECHO is on.` and the log has echoed commands (`D:\a\lci-difftest\lci-difftest>echo DIFF::cmdexe_echo=ECHO is on.`).
- Linux: `pwshpath_eap=Continue`, `pwshpath_after=3`, `o_pwshpath=success`.

Actual (lci):
- Windows: `pwshexe_eap=Stop`, the step fails with exit code 3 (`o_pwshexe=failure`, no `pwshexe_after` line); `cmdexe_echo=ECHO is off.`, no echoed commands.
- Linux: `pwshpath_eap=Stop`, exit code 3, `o_pwshpath=failure`.

Direct proof (zg-custom, https://github.com/sankalphs/lci-difftest/actions/runs/47708648412): the template prints the first line of the script file. GitHub: `Write-Output zg` / `echo zg` (the run text). lci: `$ErrorActionPreference = 'stop'` / `@echo off`, for `pwsh.exe`, `powershell.exe`, `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`, `cmd.exe`, `C:\Windows\System32\cmd.exe` and `/tmp/zgpw/pwsh`. For plain `pwsh ...` and `cmd ...` templates both sides add the fix-ups (match).

Likely cause: `internal/shell/script.go:50-51` (`Script` switches on `c.Program()`), with `Program()` at `internal/shell/script.go:12-15` (`path.Base`, `ToLower`, `TrimSuffix(".exe")`). The runner compares `c.Name` (the whole first word) exactly. Fix: key the fix-ups on the exact first word (`c.Name == "cmd"/"pwsh"/"powershell"`). ADR 0031 line 12 says "Fix-ups as in the runner", so this is not documented design.

Duplicate check: close match **sankalphs/lci#88** (OPEN; upper-case names `PWSH`/`CMD` get the fix-ups; same function `Program()`, but #88 is about case only, not `.exe` or a path). A fix for #88 that compares case-sensitively but keeps `Program()`'s `.exe`/base-name step leaves this open. Related, both CLOSED: Sathvikar01/lci#907 (a full path to `powershell.exe` got `.ps1`; fixed in `Extension()`, but the fix-ups in `Script()` were not changed), Sathvikar01/lci#501 (LookPath for `.exe` names). No issue found for `.exe`/path fix-ups (searched "@echo off", "ErrorActionPreference", "pwsh.exe", "fix-up", "LASTEXITCODE" in both repos).

## Ruled out / observations (not reported)

- **bash and sh scripts on Windows are written with LF in lci; the runner writes CRLF** (zg-enc, run https://github.com/sankalphs/lci-difftest/actions/runs/47708653989: `e_bash_bytes` GitHub `cr=9 lf=9`, lci `cr=0 lf=9`; `e_sh_bytes` same). The runner's `#if OS_WINDOWS` converts every script to CRLF, with no shell exception. Git bash on GitHub strips the CR: a variable (`e_bash_v=616263`) and a heredoc (`e_bash_here=6c696e65310a`) match. So with Git bash nothing is visible except the bytes of `$0`. lci chooses LF on purpose: ADR 0031 line 13, `posixShells` at `internal/shell/script.go:65`, Sathvikar01/lci#505 (MSYS/Cygwin bash fail on CR). Possible side effect (NOT tested): a template that runs a non-Git bash (MSYS2, Cygwin) could fail with `$'\r'` on GitHub and pass in lci. Documented design; low priority for the orchestrator.
- pwsh/powershell/cmd/python script bytes match exactly (same sha256): UTF-8 without BOM, CRLF, the prefix line and the suffix line without a final newline, `.ps1`/`.cmd`/`.py`, `>-` (no final newline) and `|+` (kept blank lines) bodies, trailing spaces. powershell 5.1 reads the no-BOM script as ANSI on both sides (`s_uni_units` and `u_ps51file_units` match).
- Command line of the step process (`[Environment]::CommandLine` and argv, path replaced by `{0}`, program removed) matches for `pwsh`, `powershell`, `cmd` (`%CMDCMDLINE%`) and the `-File` templates. `e_cmd_strip_cl/argv` differ only by the workspace path (fixture bug: the step did not set `ZG_CL`).
- zg-pwsh Windows diffs: `p_cp` 437 vs 65001, `p_uni_raw`, `p_uni_pipe`, `p_uni_capture` (native output and stdin decoded with code page 437) are **#144**. `s_execpol` `RemoteSigned` (host policy) vs `Unrestricted` (image): environment. zg-enc `e_cmd_uni_last` (`rem é中😀` printed by a pwsh child through the 437 console; the file bytes match): #144.
- All other pwsh and powershell 5.1 probes match on Windows and Linux: native failure in the middle and last, `Write-Error`, `throw`, `exit 3`, `exit` in a function, `$PSNativeCommandUseErrorActionPreference`, stderr from a native program (5.1 `NativeCommandError` with `2>&1`, `2>$null`, none), `trap {}`, `$ErrorActionPreference = 'Continue'` at the top (cmdlet failure, native failure last), `Set-StrictMode -Version Latest`, `$LASTEXITCODE` reset to 0, (`2>&1` on a native stderr line fails the step on both sides for pwsh 7 and 5.1: `o_p_stderr_redir=o_s_stderr_redir=failure`; without `2>&1` both succeed), `$host.Name`, `$PSVersionTable.PSVersion.Major`, `$MyInvocation`, redirected stdout/stderr flags, `UserInteractive`, language mode, `LASTEXITCODE` at start.
- All cmd probes match: errorlevel of the last command (`echo` keeps it, `ver` resets it), `exit /b 4`, `exit 4`, `exit /b` without a number, a failing command in the middle, `!V!` literal and `setlocal EnableDelayedExpansion`, `%%`/`%`/`for %%i`/substrings/undefined vars, `set /a`, `if defined`, `if /i`, `%CMDEXTVERSION%`, echo off by default and `echo on` with a prompt, `call :sub` with args and `goto :eof`, `^` continuation, `setlocal`/`endlocal`, `exit /b` in a block, `%*`/`%~x0`, a user `ERRORLEVEL` variable, the `chcp` line (the harness console was at 65001 for zg-cmd).
- Custom templates from the task match: `pwsh -NoLogo -NonInteractive -File {0}` (`.ps1`, fix-ups, `throw`/`Write-Error` exit 1), `cmd /c {0}` (`.cmd`, `@echo off`; without CALL the step fails only on `exit /b 4`: `cmd /c exit 3` then `echo` (`u_cmdc_after=3`), `call :sub` with `exit /b 5` + `goto :eof`, and `cmd /c exit 3` + `ver` all succeed, while the CALL form fails on the first one (`o_c_errlast=failure`)), `powershell -ExecutionPolicy Bypass -File {0}` (`.ps1`, ANSI read, `throw` exit 1), `pwsh -NoProfile -Command "& '{0}'"`, `cmd.exe /D /E:ON /V:OFF /S /C "CALL "{0}""` (no extension: fails on both sides).
- `$PROFILE`: neither side passes `-NoProfile` (as the runner). The lci host has a pwsh CurrentUserCurrentHost profile (`Test-Path $PROFILE` = True), so lci pwsh steps load it; host environment, no visible effect in zg-pwsh.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zg-pwsh | 5 diffs (#144 code page x4, execution policy env) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47708636466 |
| zg-cmd | MATCH | MATCH (no Linux jobs) | https://github.com/sankalphs/lci-difftest/actions/runs/47708642324 |
| zg-custom | 7 diffs (finding 1) | 3 diffs (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47708648412 |
| zg-enc | 7 diffs (bash/sh CRLF observation x4, fixture path x2, #144 x1) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47708653989 |
| zg-min-exefixup | 4 diffs (finding 1) | 3 diffs (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47708887378 |

Harness note: `difftest.py all` crashed at the end of wave 1 printing non-ASCII to a cp1252 console (`UnicodeEncodeError`); `compare` was rerun with `PYTHONIOENCODING=utf-8`. The reports are complete.
