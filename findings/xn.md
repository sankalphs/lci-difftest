# Findings: prefix xn (differential fuzz of `shell:` and `run:` script handling)

lci 5b2d0a9 on Windows and in WSL Ubuntu-26.04 vs GitHub Actions (ubuntu-latest, windows-latest).
Generator: `findings/xn_gen.py` (hand-written cases plus seeded random cases, fixed seeds).

## 1. Linux: lci removes the CR of every CRLF in a run script; GitHub keeps it, so bash/sh steps that fail on GitHub (`set -u\r`, `cd .\r`, `(exit 4)\r`) pass in lci

- OS: linux. On windows-latest the same bash/sh cases match (xn-fuzz1 `Cbash`, `Csh`, `CbT`): the runner writes CRLF, lci writes LF (ADR 0031), and Git bash ignores the CR.
- lci: 0.0.0-dev+5b2d0a9 (Windows), 0.0.0-20261206211229-5b2d0a9df5d2 (WSL)
- Fixture: `fixtures/xn-min-cr`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47747703022
- Seen first in xn-fuzz1 (`Cbash`, `Csh`, `Cdl`, `CbT`; random cases R04bX, R09bLogin, R19bLogin, R34bLead, whose lines end in `\r\n`).

A CR reaches the script text through an expression value (an input, an output, `env`, a commit message) or an escaped `\r` in a double-quoted scalar. On Linux the runner writes the script as it is. lci changes every `\r\n` to `\n` on every OS.

```yaml
name: cr
on: push
env:
  CR: "\r"
jobs:
  cr:
    runs-on: ubuntu-latest
    steps:
      - id: lit
        continue-on-error: true
        run: "x=abc\r\necho \"DIFF::lit=$(printf %s \"$x\" | od -An -tx1 | tr -d ' \\n')\""
      - id: expr
        continue-on-error: true
        run: |
          x=abc${{ env.CR }}
          echo "DIFF::expr=$(printf %s "$x" | od -An -tx1 | tr -d ' \n')"
      - id: fail
        continue-on-error: true
        run: |
          set -u${{ env.CR }}
          echo "DIFF::fail_reached=yes"
      - id: sh
        continue-on-error: true
        shell: sh
        run: "cd .\r\necho DIFF::sh_reached=yes"
      - id: crs
        continue-on-error: true
        run: |
          : ${{ env.CR }}
          echo "DIFF::crs=$(tr -cd '\r' < "$0" | wc -c)"
  red:
    runs-on: ubuntu-latest
    steps:
      - run: |
          set -u${{ env.CR }}
          echo "DIFF::red_reached=yes"
```

Reproduce: `python harness/difftest.py all xn-min-cr` (or `lci run --json` in WSL in a repo with this file).

Expected (GitHub): `lit=6162630d`, `expr=6162630d` (the CR stays in the value); step `fail` fails with exit 2, `sh` fails with exit 2; job `red` fails (exit 2). The script file has the CR (`crs=1`). GitHub log (the CR breaks the line):

```
/home/runner/work/_temp/865178f6-e8ca-456a-9b57-05ded6adea9e.sh: line 1: set: -
: invalid option
##[error]Process completed with exit code 2.
/home/runner/work/_temp/1ffe8e26-67cb-4df2-8cc5-d1bbc49de055.sh: 1: cd: can't cd to .
##[error]Process completed with exit code 2.
```

Actual (lci, WSL): `lit=616263`, `expr=616263`, `fail_reached=yes`, `sh_reached=yes`, all steps pass; job `red` passes (false green). No CR in the file (`crs=0`).

Likely cause: `internal/shell/script.go:49` `Script()` does `strings.ReplaceAll(body, "\r\n", "\n")` before the OS check; the runner (`ScriptHandler`) changes line ends only `#if OS_WINDOWS`. ADR 0031 says "On Unix ... lines end in LF", but the runner does not convert them. A fix: keep `body` as is when `goos != "windows"`. python, perl and pwsh on Linux are not affected in practice (`Cpy`, `Cpl`, `Cpwsh` match: they read CRLF as a line end).

Duplicates: none. #236 is a lone CR in the log output; Sathvikar01 #505 is CRLF in a Windows job container; #148/#193 are checkout line endings.

## 2. Windows: `shell: bash`, `sh` and `cmd` ignore PATH (GITHUB_PATH); lci always runs Git for Windows bash/sh and the host `%ComSpec%`, GitHub runs the first `bash`/`sh`/`cmd` on PATH

Two causes, which the orchestrator can split: (a) bash/sh resolution, documented in ADR 0009, so it is a
design question; (b) built-in cmd uses the host `%ComSpec%` (Sathvikar01 #842 fix), which is not
documented as design and is a bug.

- OS: windows (Linux matches: lci finds the fakes on PATH)
- lci: 0.0.0-dev+5b2d0a9
- Fixture: `fixtures/xn-min-shellpath`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47747710147

A step builds a fake shell (`fake/main.go`, prints `DIFF::fake_<name>=<argc>`), copies it to `fakebin\bash.exe`, `sh.exe`, `pwsh.exe`, `python.exe`, `cmd.exe`, and appends `fakebin` to GITHUB_PATH. Later steps use `shell: bash`, `bash -e {0}`, `sh`, `pwsh`, `python`, `cmd`.

```yaml
jobs:
  win:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - shell: powershell
        run: |
          New-Item -ItemType Directory -Force fakebin | Out-Null
          go build -o fakebin/bash.exe fake/main.go
          foreach ($n in 'sh', 'pwsh', 'python', 'cmd') { Copy-Item fakebin/bash.exe "fakebin/$n.exe" }
          (Resolve-Path fakebin).Path | Out-File -Append -Encoding utf8 $env:GITHUB_PATH
      - continue-on-error: true
        shell: bash
        run: echo "DIFF::real_bash=yes"
      - continue-on-error: true
        shell: sh
        run: echo "DIFF::real_sh=yes"
      - continue-on-error: true
        shell: pwsh
        run: Write-Output "DIFF::real_pwsh=yes"
      - continue-on-error: true
        shell: python
        run: print("DIFF::real_python=yes")
      - continue-on-error: true
        shell: cmd
        run: echo DIFF::real_cmd=yes
```

Reproduce: `python harness/difftest.py all xn-min-shellpath` (or `lci run --json` on Windows in a repo with this workflow and `fake/main.go`; Go must be on PATH).

Expected (GitHub): every step runs the fake: `fake_bash=6` (log `shell: D:\a\...\fakebin\bash.EXE --noprofile --norc -e -o pipefail {0}`), `fake_sh`, `fake_pwsh`, `fake_python`, `fake_cmd=6`.

Actual (lci): `fake_pwsh=2` and `fake_python=1` (PATH lookup), but `real_bash=yes`, `real_bashT=yes` (`bash -e {0}`), `real_sh=yes` and `real_cmd=yes`: Git for Windows bash/sh and the host cmd.exe run.

Real-world effect (not tested with a real install): a job that puts Cygwin (`cygwin/cygwin-install-action` with add-to-path) or an MSYS2 `usr\bin` first on PATH and then uses `shell: bash` gets that bash on GitHub and Git bash in lci. Tools, `uname`, `cygpath -m /`, the mount table and the package set then differ.

Likely cause:
- (a) `internal/executor/local.go:321-343` `LookPath` sends `bash` and `sh` to `lookBash` -> `shell.ResolveBash` (`internal/shell/bash.go:92-106`: Git exec path, then `%ProgramFiles%\Git\bin\bash.exe`, before PATH). `sh` is always the `sh.exe` next to that bash. This is ADR 0009 rule 2 ("Same behaviour on every Windows machine, independent of PATH order"), written to avoid the WSL launcher. It conflicts with ADR 0031 ("found on the runner's PATH with the GITHUB_PATH entries first") and with GitHub. Existing override: `LCI_BASH` or `shells.bash` in `.lci.yml` (one fixed path, not per job). A fix could take a bash from GITHUB_PATH entries first and keep ADR 0009 for the host PATH.
- (b) Built-in `cmd` uses the template program `%ComSpec%` (`internal/shell/command.go:26`). `shellLookupEnv` (`internal/runner/step.go:725-745`) sets `ComSpec` to the host value (#842 fix), and `LookPath` expands it (`local.go:309-315`). So a step `ComSpec` in `env:`/GITHUB_ENV is ignored (the `comspec` job matches GitHub), but a `cmd.exe` on GITHUB_PATH is ignored too. The runner resolves `cmd` with `WhichUtil` on its PATH with the GITHUB_PATH entries first (Sathvikar01 #842 body; GitHub log `shell: C:\Windows\system32\cmd.EXE` without the fake, the fake with it).

Side note (low, Linux, visible only to a fake bash): GitHub starts built-in bash as `bash --noprofile --norc -e -o pipefail {0}` (6 arguments), lci as `-eo pipefail` (5 arguments, `internal/shell/command.go:21`).

Duplicates: none (searched "GITHUB_PATH bash", "msys2", "cygwin", "Git Bash PATH", "bash lookup", "shell program PATH" on both repos). Related, closed: Sathvikar01 #598 (lookup uses the step PATH), #506, #205, #842 (step `ComSpec`; its fix took the host `%ComSpec%`, not a PATH lookup); #231 (PATHEXT) is another cause.

## Round 1 triage (xn-fuzz1, xn-tplw1, xn-tpll1)

xn-fuzz1: 8 workflows, 41 shell probes x 2 OS, 44 text cases (non-ASCII, CR, long scripts,
working-directory), 45 exit-code cases, 90 failure-semantics cases, 50 seeded random cases, job and
workflow `defaults.run.shell`, a CRLF workflow file. GitHub runs 47747003174 .. 47747003400.

| diff class | sides | verdict |
|---|---|---|
| `git rev-parse` exit 128 (GitHub) vs 1 (lci) | both | fixture artifact: no checkout step, so the GitHub workspace is not a repository |
| CR in the script text of bash/sh on Linux (`Cbash`, `Csh`, `Cdl`, `CbT`, R04/R09/R19/R34 with `\r\n` lines) | linux | **finding 1** |
| `TERM` (GitHub: unset, bash sets `dumb`; lci: host `xterm-256color`), `SHLVL`, `SHELL` (`/bin/bash.exe` from the host) | both | design: ADR 0032 line 18, the host environment is the base of the step environment |
| `PYTHONIOENCODING=utf-8`, python `enc=utf-8` (Windows) | windows | harness artifact: I started `difftest.py` with `PYTHONIOENCODING=utf-8`; lci passed it on (ADR 0032) |
| python `stdin.isatty()` True in lci | windows | #61 |
| bash/sh `$0` has forward slashes in lci (`bs=0`), GitHub backslashes | windows | same cause as #91 (`shell.Line` converts the path for bash/sh); comment candidate for #91 |
| bash/sh script CR count 0 vs 29 (`crs`, `Kbash_crs`) | windows | ADR 0031 (LF for POSIX shells on Windows), zg "Ruled out" |
| `Lcmd` (non-ASCII literal in a cmd script, printed by python) | windows | harness artifact (`PYTHONIOENCODING`): matches in xn-fuzz2 |
| `PbSrc_*`, `PshDot_*` sum/crs (Linux) | linux | fixture artifact: with `bash -c "source {0}"`, `$0` is `bash`, not the script |
| `bash {0,60}` and `bash {0:x}`: lci refuses the file at load ("has no {0}"); GitHub fails only the step ("Invalid shell option ... format string containing '{0}'") | both | #165 class (comment candidate: a width/format item is also "no {0}") |
| `bash -c "echo {{0}}; . {0}"` passes in lci, fails on GitHub | windows | #91 |

All other cases match: exit codes 0/2/255 for 15 shells, `-e`/pipefail per template (built-in strings,
`bash -e {0}`, `bash {0}`, double spaces, leading space, quoted `"{0}"`, `{0}` twice, extra args),
pwsh/powershell preferences (`ErrorView`, `PSNativeCommandUseErrorActionPreference`, `OutputRendering`,
`$args`, InvocationName dot/amp/path), script extensions and name lengths (`.sh`/`.ps1`/`.py`/`.cmd`, none
for node/perl), script hash without CR, `RUNNER_TEMP` dir, non-ASCII file names, env values,
working-directory with space and non-ASCII, 40 KiB scripts, a 40 000-char line, cmd 9 000-char line,
CRLF workflow file, `defaults.run.shell` at job and workflow level. Risky templates that match:
`{0}` alone and `{0} arg1` (both fail), `"bash" {0}`, tab or newline separator (both fail),
`%ComSpec% /D ... "CALL "{0}""` (both fail), `env XN=1 bash {0}`, trailing spaces,
`python -c "..." {0}`.

## Round 2 clean fuzz (xn-fuzz2): no new diffs

Same generator, round 2: a checkout step first, LF-only joins in the random cases, new seed (2007), harness
started without `PYTHONIOENCODING`. Runs https://github.com/sankalphs/lci-difftest/actions/runs/47748500491 (+7).
Exit-code lists and step outcomes are equal on both hosts for xcode, sem, rand, jobdef, wfdef and crlf.
The only diffs are the known classes of round 1: finding 1 (`Cbash`, `Csh`, `Cdl`, `CbT`), #91 `$0`
slashes, ADR 0031 CR count, ADR 0032 TERM/SHLVL/SHELL, #61 isatty, and the `bash -c source` / `sh -c .` `$0` artifact.

## Round 2 (xn-proc1): process-level behavior, all MATCH

43 cases with a checkout step: bash `trap ... EXIT` (exit 5, and after `false`), `exec python -c 'sys.exit(3)'`,
`exec 1>&- 2>&-` then `sleep 2`, `exec >/dev/null 2>&1; exit 4`, `false && true` last, `! true`, `exit 1000`,
`cat`/`read -t 2`/`sh cat`/python `stdin.read()`/pwsh `[Console]::In.ReadToEnd()` and `$input` (stdin is at
EOF on both), cmd `set /p`, `$PSNativeCommandUseErrorActionPreference = $true`, `$ErrorActionPreference =
'Continue'` + `Write-Error`, `[Environment]::Exit(7)` (pwsh and 5.1), `$host.SetShouldExit(9)`, `try { exit 3 }
finally`, `$global:LASTEXITCODE = 0/4`, `Remove-Variable LASTEXITCODE`, `return 5`, `[Console]::Out.Close()`,
`trap { continue }`, stderr writes, cmd `color 00`, `(call)`, `(call )`, `exit` without /b, `call :f` + `exit /b 6`,
python `os._exit(3)`, `sys.exit(None/True/3.5)`, `sys.stdout.close()`, node timer + `process.exitCode`,
perl `die` with `$! = 0`.

## Comment candidates (not new issues)

- #91: the same `shell.Line` slash conversion also gives built-in `shell: bash` / `sh` steps a `$0` with
  forward slashes (`C:/...`); GitHub's `$0` has backslashes (xn-fuzz1 `P*_bs`, run 47747003320 group).
- #165: `bash {0,60}` and `bash {0:x}` (a valid .NET format item, no literal `{0}`): lci refuses the file at load
  ("has no {0}", `internal/shell/command.go:55`); GitHub fails only the step with "Invalid shell option ...
  format string containing '{0}'" (xn-tplw1/xn-tpll1, run https://github.com/sankalphs/lci-difftest/actions/runs/47747065493).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xn-fuzz1 | 87 diffs: #91 `$0` slashes, ADR 0031 CR count, ADR 0032 host TERM/SHLVL/SHELL, harness PYTHONIOENCODING, #61, #144, git 128 (no checkout) | 54 diffs: finding 1, ADR 0032 TERM/SHLVL, git 128, `bash -c source` `$0` artifact | https://github.com/sankalphs/lci-difftest/actions/runs/47747003320 (+7 sibling runs) |
| xn-tplw1 (xk_tool, 14 files) | 3 files differ: #91 (tbr), #165 class (tpad, tfmt) | - | https://github.com/sankalphs/lci-difftest/actions/runs/47747058833 (+13) |
| xn-tpll1 (xk_tool, 13 files) | - | 2 files differ: #165 class (tpad, tfmt) | https://github.com/sankalphs/lci-difftest/actions/runs/47747065493 (+12) |
| xn-fuzz2 | 64 diffs, all known classes (#91, ADR 0031, ADR 0032, #61) | 35 diffs: finding 1, ADR 0032, `$0` artifact | https://github.com/sankalphs/lci-difftest/actions/runs/47748500491 (+7) |
| xn-min-cr | MATCH (no Windows jobs) | 12 diffs (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47747703022 |
| xn-min-shellpath | 7 diffs (finding 2) | 1 diff (bash `-e -o pipefail` argc, side note) | https://github.com/sankalphs/lci-difftest/actions/runs/47747710147 |
| xn-proc1 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47747952726 |

Not testable this way: a run script over 1 MiB (GitHub refuses workflow files over about 500 KB, #134).
Node and `python3` custom templates ran on Windows only / Linux only (WSL has no node; Windows has no python3).
