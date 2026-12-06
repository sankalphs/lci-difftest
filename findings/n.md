# Findings: prefix n (shells and script languages in run steps)

lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4062fd` (same tree).

## 1. Shell names with upper-case letters: lci lower-cases them; GitHub matches the name case-sensitively for the script fix-ups (Windows) and the program lookup (Linux)

OS: both (different effects per OS).

Minimal workflow (`fixtures/n-min-shellcase`):

```yaml
on: push
jobs:
  case:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: upper
        continue-on-error: true
        shell: PWSH
        run: |
          Write-Output "DIFF::eap=$ErrorActionPreference"
          if ($IsWindows) { cmd /c exit 3 } else { sh -c 'exit 3' }
      - id: ucmd
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: CMD
        run: |
          echo > state.txt
          set /p S=<state.txt
          echo DIFF::cmd_echo=%S%
      - if: always()
        shell: bash
        run: echo "DIFF::o_upper=${{ steps.upper.outcome }}"
```

Steps to reproduce: `lci run --json` on Windows and in WSL (or `python harness/difftest.py all n-min-shellcase`).

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664200040 and n-shellword run https://github.com/sankalphs/lci-difftest/actions/runs/47663933934):
- Windows: the runner finds the program and the argument template without case (`shell: C:\Program Files\PowerShell\7\PWSH.EXE -command ". '{0}'"`, script `.ps1`), but it does not apply the fix-ups. `PWSH`, `Pwsh` and `PowerShell` get no `$ErrorActionPreference = 'stop'` and no `exit $LASTEXITCODE`: `eap=Continue`, a failing cmdlet does not stop the script, a failing native command does not fail the step (outcome `success`). `CMD` gets no `@echo off`: each command is echoed (`cmd_echo=ECHO is on.`).
- Linux: `##[error]Bash: command not found`, `PWSH: command not found`, `Python: command not found`, `SH: command not found`. The step does not run.

Actual (lci):
- Windows: `eap=Stop`, `cmd_echo=ECHO is off.`, `o_upper=failure` (lci step exit code 1). n-shellword: `upwsh_after_error` missing (the cmdlet error stops the script), `o_upwsh`, `o_upwsh_native`, `o_upowershell` are `failure` (GitHub `success`), `upowershell_eap=Stop`.
- Linux: `Bash`, `PWSH`, `Pwsh`, `Python`, `SH` run as `bash`, `pwsh`, `python`, `sh`, with the fix-ups (`eap=Stop`, `ubash_ran=1`, `upy_ext=.py`, `ush_ran=1`). A workflow that is red on GitHub can be green in lci.

Likely cause: `internal/shell/command.go:52-53` `Resolve` looks up `commands[strings.ToLower(v)]` and stores the lower-case name, and `internal/shell/script.go:12` `Program()` lower-cases the program, so `Script` (`script.go:50`) applies the cmd/pwsh fix-ups to any case. The runner keys the fix-ups (`ScriptHandlerHelpers.FixUpScriptContents`) on the exact shell word, and on Linux `WhichUtil.Which` looks up the exact word on a case-sensitive file system. The argument template and the extension tables are case-insensitive on GitHub (lci matches there).

Duplicate check: searches "shell name case", "uppercase shell", "shell: PWSH" in sankalphs/lci and Sathvikar01/lci: no match. Related, closed: Sathvikar01/lci #501 (LookPath switch case-sensitive on Windows, `.exe` names), #907 (extension from the whole shell word). Not the same behavior. ADR 0031 line 12 says the fix-ups are "as in the runner"; it has no rule on name case.

## 2. An empty working-directory expression falls back to defaults.run.working-directory; GitHub runs the step in the workspace (reverses Sathvikar01/lci #208)

OS: both.

Minimal workflow (`fixtures/n-min-wd-empty`, `job-default/marker.txt` committed):

```yaml
on: push
jobs:
  wdempty:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
        working-directory: job-default
    steps:
      - uses: actions/checkout@v4
      - working-directory: ${{ '' }}
        run: echo "DIFF::empty_lit=$(test -f marker.txt && echo job-default || echo workspace-root)"
      - working-directory: ${{ env.NOT_SET }}
        run: echo "DIFF::empty_ctx=$(test -f marker.txt && echo job-default || echo workspace-root)"
      - run: echo "DIFF::no_wd=$(test -f marker.txt && echo job-default || echo workspace-root)"
```

Steps to reproduce: `lci run --json` (Windows or WSL).

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664204398, both OSes): `empty_lit=workspace-root`, `empty_ctx=workspace-root`, `no_wd=job-default`. The same holds for a workflow-level default (n-wd, https://github.com/sankalphs/lci-difftest/actions/runs/47663938096: `empty_expr=top`).

Actual (lci, both OSes): `empty_lit=job-default`, `empty_ctx=job-default`.

Likely cause: `internal/runner/step.go:789` `workingDir` takes the first value that is not empty after evaluation (`step.go:812`), so an empty step value falls through to the job and workflow defaults. This is the change from Sathvikar01/lci #208 ("An empty working-directory expression bypasses the job default", closed). That issue claimed GitHub applies the default; the real GitHub run above shows the workspace root. The run shows that on GitHub a step `working-directory` that is set but evaluates to empty gives the workspace, not the default (likely the default is used only when the step has no `working-directory` key).

Duplicate check: Sathvikar01/lci #208 is the opposite claim (closed, fixed in lci). No other match for "working-directory empty expression". ADR 0031 line 20 ("the step, else defaults.run of the job, else of the workflow") does not say what an empty evaluated value does.

## 3. Windows: working-directory `\` or `/` runs in the workspace; GitHub runs in the root of the drive

OS: windows.

Minimal workflow (`fixtures/n-min-wd-root`):

```yaml
on: push
jobs:
  wdroot:
    runs-on: windows-latest
    steps:
      - shell: pwsh
        working-directory: \
        run: Write-Output "DIFF::backslash_is_ws=$((Get-Location).Path -eq $env:GITHUB_WORKSPACE)"
      - shell: pwsh
        working-directory: /
        run: Write-Output "DIFF::slash_is_ws=$((Get-Location).Path -eq $env:GITHUB_WORKSPACE)"
```

Steps to reproduce: `lci run --json` on Windows.

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664210008): `backslash_is_ws=False`, `slash_is_ws=False`. The markers show only that the step does not run in the workspace. Inferred: `Path.Combine(workspace, "\")` gives the rooted path `\`, the root of the current drive (`D:\`). n-wd also shows `rooted_has_marker=False` (the workspace files are not there).

Actual (lci): `backslash_is_ws=True`, `slash_is_ws=True`: the step runs in the workspace.

Likely cause: `internal/runner/step.go:824` `if !filepath.IsAbs(d) { d = filepath.Join(root, ...) }`. On Windows `filepath.IsAbs` is false for a rooted path without a drive (`\`, `/`, `\dir`), so lci joins it to the workspace. The runner's `Path.Combine` keeps any rooted path. Probably the same for any rooted path without a drive, such as `\tools` (not run). Low impact.

Duplicate check: searches "working-directory rooted", "working-directory backslash root": no match. ADR 0031 line 20: "A relative path is relative to the workspace"; `\` is not relative on Windows.

## 4. Windows: custom template `bash -c ". {0}"` gets a script path with forward slashes in lci; GitHub passes backslashes and the step fails

OS: windows.

Minimal workflow (`fixtures/n-min-wd-root`, same job):

```yaml
      - id: bashc
        continue-on-error: true
        shell: bash -c ". {0}"
        run: echo "DIFF::bashc_ran=1"
      - if: always()
        shell: bash
        run: echo "DIFF::o_bashc=${{ steps.bashc.outcome }}"
```

Steps to reproduce: `lci run --json` on Windows (or `python harness/difftest.py all n-min-wd-root`).

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664210008 and 47663933934): `/usr/bin/bash: line 1: D:a_temp385e656a-....sh: No such file or directory`, exit 1, `o_bashc=failure`. The runner puts the Windows path (`D:\a\_temp\....sh`) into the argument; bash removes the backslashes when it parses the `-c` string.

Actual (lci): `bashc_ran=1`, `o_bashc=success`.

Likely cause: `internal/shell/script.go:72` `Line` replaces `\` with `/` in the script path for every template whose program is bash or sh, also custom templates where `{0}` is parsed again by the shell (`-c`). The runner does not change the path. The conversion is right for the built-in templates (bash opens the file argument itself), but for a template that re-parses `{0}`, lci passes where GitHub fails. Low impact (rare template).

Duplicate check: searches "bash -c custom shell backslash", "custom shell forward slashes": no match. Related: Sathvikar01/lci #505 (custom templates and quoted paths on Windows, closed) is about quoting, not this conversion. No ADR documents the slash conversion (ADR 0031 has the template rules).

## Ruled out (not reported)

- Not rerun here, covered by earlier fixtures (all MATCH or ruled out there): UTF-8 output per shell (`d-unicode`), CRLF script lines and custom bash/pwsh/python templates (`d-shells2`; `python3` on Windows is an environment gap), bash `-e`/pipefail, sh, pwsh `$ErrorActionPreference`, native commands, cmd `%ERRORLEVEL%`/`exit /b`, python `sys.exit("text")` and exceptions (`c-shells`, `a-py-shells`, `h-cmd`, `h-pwsh-exit`, `h-exitcodes`), working-directory with special characters (`h-wdspace`).
- n-shellword Linux exit-code lists differ only by the upper-case steps of finding 1 (lci runs them, GitHub cannot start them).
- `working-directory: '~'`, a file as working-directory, a missing directory, a missing job default with `uses:` steps and a step override, `${{ matrix.dir }}` job defaults, composite run steps (do not take the defaults), `..` and trailing `/`, `app\inner` on Windows: all match (n-wd).
- GITHUB_OUTPUT/GITHUB_ENV encodings (Windows PowerShell 5.1 `>>` UTF-16LE, `-Encoding utf8` BOM, pwsh `utf8BOM`/`unicode`/`bigendianunicode`, CRLF lines and CRLF heredoc, UTF-8 BOM from bash, cmd `>>` with a trailing space): all match (n-envenc).
- Planted bugs in python unittest, node (unhandled rejection, `process.exitCode`, `node --test`), perl (`die`, exit 3), C with gcc/make (assert abort, compile error): all match (n-code). Perl on Windows lci is Git's MSYS perl, same results.
- defaults.run.shell at workflow and job level, `${{ matrix.shell }}` job defaults with each built-in shell per OS, `cmd`/`powershell` on Linux (both fail): all match (n-defshell).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| n-shellword | 9 diffs (findings 1, 4) | 6 diffs (finding 1) | 47663933934 |
| n-wd | 4 diffs (findings 2, 3) | 1 diff (finding 2) | 47663938096 |
| n-envenc | MATCH | MATCH | 47663941966 |
| n-code | MATCH | MATCH | 47663946448 |
| n-defshell | MATCH | MATCH | 47663950578, 47663950554 |
| n-min-shellcase | 4 diffs (finding 1) | 2 diffs (finding 1) | 47664200040 |
| n-min-wd-empty | 2 diffs (finding 2) | 2 diffs (finding 2) | 47664204398 |
| n-min-wd-root | 5 diffs (findings 3, 4) | MATCH | 47664210008 |
