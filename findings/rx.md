# RX: `shell: pwsh` and `shell: powershell` (Windows PowerShell 5.1) on windows-latest

lci build: main 138b83f2 (Windows `lci 0.0.0-dev+138b83f2`). WSL has no pwsh, so this area is Windows only;
Linux legs run only a bash pass step. The 5b2d0a9 check used a build from source in the scratch dir
(`lci 0.0.0-dev+5b2d0a9`).

Method: fixtures with one probe per step (`continue-on-error: true`, `id:`), outcomes printed by a last bash step
as `DIFF::` markers; harness `all` (lci started from Git Bash via python). The PSModulePath case needs lci
started from pwsh 7: `pwsh -NoProfile -Command 'python harness/difftest.py win <fixture>'`, then `linux`, `gh`,
`compare` from Git Bash.

## 1. (Windows) lci started from pwsh 7 passes pwsh's PSModulePath to `shell: powershell` steps: Windows PowerShell 5.1 loses Get-FileHash and other cmdlets (false red)

- OS: Windows. lci main 138b83f2; a 5b2d0a9 build started from pwsh 7 fails the same way (not a regression).
- pwsh 7 puts its own module directories first in its process `PSModulePath`. On the host, pwsh's value is
  `%USERPROFILE%\OneDrive\<Documents>\PowerShell\Modules;%ProgramFiles%\PowerShell\Modules;%ProgramFiles%\powershell\7\Modules;`
  `%ProgramFiles%\WindowsPowerShell\Modules;C:\Windows\system32\WindowsPowerShell\v1.0\Modules`. lci copies the host
  environment into every step (`internal/executor/local.go:239` `localWorkspace.Environ`, ADR 0032 host layer) and
  does not reset `PSModulePath`. A `shell: powershell` step (powershell.exe 5.1) then searches the pwsh 7 module
  directories first, and the script cmdlets of `Microsoft.PowerShell.Utility` (and others, see the list below) are
  not found (the exact module-loading reason inside 5.1 was not traced). pwsh itself avoids this: when pwsh starts
  `powershell.exe` directly, the child gets the Windows PowerShell module path (measured on GitHub and on the host:
  `modpwsh_child51=SHA256`); lci is a non-PowerShell process in between, so this does not happen.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49325457969, job 151779948906): the
  runner's step environment has the machine/user `PSModulePath`; the step passes, `DIFF::ps51_hash=SHA256`.
  rx-ps1 (run 49325003919) also shows `mod51_pwshpaths=0` (no pwsh 7 module dirs in a 5.1 step) on GitHub.
- Actual (lci started from pwsh 7): the step fails with exit code 1:
  ```
  Get-FileHash : The term 'Get-FileHash' is not recognized as the name of a cmdlet, function, script file, or operable
  program. ...
  At %TEMP%\lci-temp-0\<guid>.ps1:3 char:34
  ##[error]Process completed with exit code 1.
  ```
  The job fails (GitHub: success). Control runs (main 138b83f2, same fixture): lci started from Git Bash with
  only `PSModulePath` set to pwsh's value above: the same failure (so `PSModulePath` alone is the cause); lci started
  from Git Bash with its normal value (harness run of rx-ps1: `mod51_hash=SHA256` on both sides) and lci started
  from Windows PowerShell 5.1: pass. A `shell: pwsh` step is not affected (lci from powershell 5.1:
  `pwsh_hash=SHA256`). lci started from cmd was not run.
- Cmdlets missing in a 5.1 step started with pwsh's `PSModulePath` (host check, `Get-Command`): `Get-FileHash`,
  `New-Guid`, `New-TemporaryFile`, `Format-Hex`, `Import-PowerShellDataFile`, `ConvertFrom-SddlString`,
  `Get-PackageProvider`. Still present: `ConvertTo-Json`, `Expand-Archive`, `Compress-Archive`, `Invoke-WebRequest`.
  pwsh 7 is the default profile of Windows Terminal, so this is a common way to start lci on Windows. Not run
  through lci, inferred from the host check (`cmd /c powershell.exe -NoProfile -File x.ps1` started under pwsh
  loses the same cmdlets): a custom template `powershell -File {0}` and a `cmd`/`bash` step that starts
  `powershell.exe` are affected the same way.
- Repro: from a pwsh 7 prompt, in a clone of branch fx/rx-min-psmodpath: `lci run --json --os-policy strict
  --no-cache --parallel 1` (no other flags needed; `--os-policy strict` only skips the ubuntu leg). From Git Bash:
  `pwsh -NoProfile -Command 'lci run --json'`, or `PSModulePath="$(pwsh -NoProfile -Command '$env:PSModulePath')" lci run --json`.
- Minimal fixture: `rx-min-psmodpath` (shown without its ubuntu leg and second step)
  ```yaml
  on: push
  jobs:
    t:
      runs-on: windows-latest
      steps:
        - shell: powershell
          run: |
            Set-Content -Path "$env:RUNNER_TEMP\rx-a.txt" -Value x
            Write-Output "DIFF::ps51_hash=$((Get-FileHash "$env:RUNNER_TEMP\rx-a.txt").Algorithm)"
  ```
- Likely fix: for a `powershell` step (and a custom template whose program is powershell.exe), remove the pwsh 7
  entries from `PSModulePath` (as pwsh does), or start steps with the machine+user `PSModulePath` from the registry
  as the runner service gets it. A workflow `env: PSModulePath:` must still win.
- Duplicate check: no issue on sankalphs/lci or Sathvikar01/lci mentions PSModulePath (`gh issue list --search
  PSModulePath --state all`: none). Same family as closed #144 (a host console property leaks into steps). UC
  checked `PSModulePath` set by the workflow (GITHUB_ENV / `env:`), not the pwsh-parent case.
- Severity: medium (false red for a common Windows setup; the user sees a "cmdlet not found" error that GitHub
  never gives).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| rx-ps1 | 2 diffs, ruled out (`misc_prio`, `modpwsh_wpsuser`: image/host environment) | MATCH | 49325003919, 49325004367 |
| rx-min-psmodpath | lci from pwsh 7: false red (PSModulePath finding); lci from powershell 5.1: pass | MATCH | 49325457969 |
| rx-ps2 | MATCH | MATCH | 49326189910 |

Logs: `out_rx_1.log` (rx-ps1), `out_rx_2.log` (rx-ps2), `out_rx_3.log` (rx-min-psmodpath from pwsh 7, the 5b2d0a9
check, the powershell 5.1 start).

## Comment candidates

None.

## Notes

- Profiles against PSModulePath: both are host shell state, but they differ. GitHub's template loads profiles
  too (no `-NoProfile` on either side), so a host profile is the host's own setup (ZG). pwsh's PSModulePath is
  not a user setting: pwsh removes it for its own `powershell.exe` children, and GitHub steps never see it. The
  profile part rests on ZG's result; the Windows PowerShell 5.1 profile was not checked (its content must not be
  printed).
- 5b2d0a9 evidence: the build, its state dir and `5b.json` are deleted; only the summary line in `out_rx_3.log`
  remains (ok=false, step 2 exit 1, same CommandNotFoundException).
- Task ideas not rerun because earlier waves cover them (all matching there): script bytes / BOM / CRLF / `.ps1`
  and non-ASCII `run:` in 5.1 and 7 (ZG, YY, RF), U+FEFF as first character of `run:` (UN), exit codes `exit
  256/-1/2147483648`, `throw`, `Write-Error`, `$PSNativeCommandUseErrorActionPreference`, `trap`, `$?` (SJ, SL, ZG,
  XN, VT), native stderr with and without `2>&1` (YY, ZG), GITHUB_ENV/GITHUB_OUTPUT with `Out-File`/`Add-Content`/
  `>>` in 5.1 and 7 (N, RF, YY, ST), custom templates `pwsh -NoProfile -File {0}`, `powershell -File {0}` (TG, YY,
  ST, ZG), `[Console]::OutputEncoding` (RF), `$MyInvocation`/`$PSCommandPath` (ZG, WJ).

- PSModulePath finding: ADR 0032 makes the host environment the lowest layer of the step environment, and TZ /
  culture / TERM pass-through was ruled out as design before. The argument for a bug: the host value here is not
  the user's setting but a pwsh 7 process detail that pwsh itself removes for powershell.exe children; GitHub
  steps never see it, and #144 (console code page from the starting shell) was fixed for the same reason. If the
  orchestrator decides it is ADR 0032 design, it is at least a doctor/doc note.

## Checked and matching

rx-ps1 (run 49325003919, Windows legs; all equal on GitHub and lci started from Git Bash):
- First-statement rules after the prepended `$ErrorActionPreference = 'stop'` line: `using namespace` first
  (failure), `param()` first (failure), `#Requires -Version 7` in 5.1 (failure), `#Requires -Modules NoSuch`
  (failure), a `<# #>` block comment first (success, EAP `Stop`).
- Exit paths: top-level `return` after a failing native command (5.1 and pwsh: success, the suffix is skipped;
  `$LASTEXITCODE` 3 before the return), bare `exit` after a failing native command (success, 5.1 and pwsh),
  5.1 `exit 256` (failure), `exit -2` (failure), `exit 2147483648` (success), `[Environment]::Exit(-1073741510)`
  (0xC000013A, Ctrl-C status; pwsh and 5.1: failure, exit code -1073741510 on both, no cancel handling),
  `$global:LASTEXITCODE = 'abc'` (pwsh: success), `= '7'` in 5.1 (failure), `= $null` (success).
- Encodings: 5.1 `Write-Host` and `[Console]::WriteLine` of é + CJK (`é中`), 5.1 code pages `65001/65001/20127`,
  5.1 native `cmd /c echo é` read back (233); pwsh `Write-Host` é + CJK + emoji, `65001/65001/65001`.
- `$PSScriptRoot` = RUNNER_TEMP, script name `<guid>.ps1`, `$PSCommandPath`.
- Get-FileHash in 5.1 and pwsh, and in a 5.1 child started by a pwsh step (lci from Git Bash).
- Workflow-level `defaults.run.shell: powershell` (rx-ps1 `defs.yml`): version 5, EAP `Stop`, `.ps1`, native
  `cmd /c exit 5` mid script fails the step (`$LASTEXITCODE` 5), a step `shell: pwsh` overrides it (Core), job
  `defaults.run.shell: bash` on the ubuntu job overrides it.
- The planted test (`tools/test.ps1`, `Add-Two` off by one, `Write-Error`) fails on both.

rx-ps2 (run 49326189910, job 151782541312; all markers, outcomes and exit codes equal):
- Prompts with no console input: `Read-Host` (pwsh and 5.1: returns `""`, not `$null`; success),
  `[Console]::IsInputRedirected` True, `[Console]::In.ReadToEnd()` length 0, `$input` empty; `[Console]::ReadKey()`
  (failure), `Remove-Item -Confirm` (pwsh and 5.1: failure, file kept), 5.1 advanced function `-Debug`
  (`Write-Debug` Inquire prompt: failure), `$Host.UI.PromptForChoice` (failure), 5.1 `Get-Credential` (no failure:
  it waits; both sides hit the 1-minute step timeout, `The action 'getcred' has timed out after 1 minutes.`).
- Log text of the streams, compared by hand: 5.1 `WARNING:`/`VERBOSE:`/information/`Write-Host` lines, the
  `Write-Error` record (`<script> : rx-err-51`, `At line:1 char:1`, CategoryInfo, FullyQualifiedErrorId with the
  script name wrapped at the same column), `[Console]::Error` line, no `#< CLIXML` and no progress text on either
  side; pwsh 7 ANSI-coloured `WARNING:`/`VERBOSE:`/`Write-Error:` lines (same escape codes), no progress text. Only
  the script path differs (RUNNER_TEMP).

## Ruled out

- `misc_prio`: GitHub step processes run at `BelowNormal` priority class, lci steps at `Normal`. The GitHub runner
  worker process runs at a lower priority on the image; no workflow-visible behaviour depends on it. Environment.
- `modpwsh_wpsuser`: on GitHub the pwsh `PSModulePath` holds a `Documents\WindowsPowerShell` entry, the host has
  none: image environment (machine/user variable), not lci.
- Profiles: neither GitHub nor lci passes `-NoProfile` (same template), so both load the PowerShell profiles of the
  machine; host profiles are host environment (as noted by ZG). Not re-tested.
