# TG findings: shell: and working-directory: matrix, less common cases

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL lci 5b2d0a9 (same commit). Harness runs with private
`LCI_STATE_DIR`/`LCI_ACTIONS_DIR` under %TEMP% (Windows) and /tmp (WSL), `--parallel 1`.
Driver: `tg_all.sh` (scratch; publish, win, linux, gh, compare). Logs: findings/out_tg_1.log, out_tg_2.log.

## 1. (low, Windows) Drive-relative working-directory (`C:`, `D:`, `D:a`) is joined to the workspace and fails; GitHub runs it in that drive's current directory

- OS: Windows. lci 5b2d0a9. Main 4e2d132b still has it: `joinWorkDir` (internal/runner/step.go:1100) keeps only
  `filepath.IsAbs` paths and `\`-rooted paths (#90 fix); `C:` is neither, so it goes to `filepath.Join(root, d)`.
  At 5b2d0a9 the same happens in `(*run).workingDir` (`if !filepath.IsAbs(d) { d = filepath.Join(root, ...) }`).
- GitHub: `Path.Combine(workspace, "C:")` returns `C:` (a drive-relative path is rooted for .NET), and Windows resolves
  it against the runner process's current directory on that drive.
- Minimal fixture `fixtures/tg-min-drivewd` (branch fx/tg-min-drivewd), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48278646986 (first seen in tg-tpl, run 48278073105):

```yaml
jobs:
  win:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: echo "WSDRIVE=${GITHUB_WORKSPACE:0:2}" >> "$GITHUB_ENV"
      - id: c
        continue-on-error: true
        working-directory: 'C:'
        shell: pwsh
        run: Write-Output "cwd=$((Get-Location).Path)"
      - id: w
        continue-on-error: true
        working-directory: ${{ env.WSDRIVE }}      # the workspace drive, e.g. D:
        shell: cmd
        run: echo cwd=%CD%
      - id: s
        continue-on-error: true
        working-directory: ${{ env.WSDRIVE }}a     # e.g. D:a
        shell: cmd
        run: echo DIFF::s_ran=1
      - if: always()
        shell: bash
        run: echo "DIFF::o=${{ steps.c.outcome }},${{ steps.w.outcome }},${{ steps.s.outcome }}"
```

- Expected (GitHub): all three steps succeed (`o=success,success,success`). `C:` runs in
  `C:\actions-runner\cached\2.338.2\bin` (the runner's current directory), `D:` runs in `D:\`; `D:a` runs too
  (cwd not printed; inferred `D:\a`).
  `C:Windows` fails on GitHub ("An error occurred trying to start process ... with working directory 'C:Windows'.
  The directory name is invalid."), because there is no `Windows` folder under the runner's `C:` directory.
- Actual (lci, Windows host, `python harness/difftest.py win tg-min-drivewd`, then `lci logs w.yml/win --step 3..5`):
  `o=failure,failure,failure`:
  `##[error]working-directory %TEMP%\lci-difftest-work\fx_tg-min-drivewd-4d0dbfd5\C: does not exist or is not a directory`
  (also `...\C:a` for the workspace drive + `a`).
- Reproduce: `python harness/difftest.py all tg-min-drivewd` (Windows leg; the Linux leg has no jobs).
- Scope: `workingDir` reads the step value, the job `defaults.run` and the workflow `defaults.run` the same way, so a
  drive-relative default fails the same (not run separately).
- Likely fix: on Windows, keep a path with a volume name that is not absolute (`filepath.VolumeName(d) != ""`), and
  resolve it as Win32 does (`filepath.Abs` gives the process's current directory on that drive). lci's own current
  directory on a drive takes the place of the runner's.
- Severity: low (a false red for an odd but valid value; no false green). Duplicate check: not in sankalphs/lci
  (searched titles for "drive", "working-directory") or Sathvikar01/lci. Related: #90 (rooted `\` or `/` without
  a drive; closed 2026-12-08, its fix does not cover this form).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| tg-tpl | 2 diffs: `working-directory: 'C:'` (finding 1) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48278073105 |
| tg-calldef | MATCH (by hand; job names differ, #37) | MATCH (by hand, #37) | https://github.com/sankalphs/lci-difftest/actions/runs/48278080166 |
| tg-wfdefa | lci refuses the file (#105 class, fixed on main) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48278087777 |
| tg-wfdefb | MATCH (both refuse the file) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48278095137 |
| tg-wd2 | 1 diff: `c_none` (workspace folder name of the harness clone, artifact) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48278637546 |
| tg-min-drivewd | 5 diffs (finding 1) | MATCH (no Linux jobs) | https://github.com/sankalphs/lci-difftest/actions/runs/48278646986 |

## Comment candidates

## Notes

- WSL private dirs: `tg_all.sh` set `LCI_STATE_DIR=/tmp/tg-lci/state` in Git Bash before starting native python, so
  Git Bash converted it to a `C:/.../Temp/...` path; lci in WSL then used a relative `C:` directory inside each WSL
  clone (`~/difftest-work/fx_tg-*/C:`), not `/tmp/tg-lci`. Still private (not the shared state dir); deleted with
  the clones. A `C:` folder in the WSL workspace did not change any compared value.
- Host memory: free commit memory was 4.9-6.8 GB before each run; no waits.
- Area coverage before TG (5b2d0a9, cited, not rerun): XN (templates: `{0}` twice, quoted `{0}`, `{0,60}`, `sh -c ". {0}"`,
  script bytes, CR, extensions), YY (powershell/pwsh/cmd edge cases, `perl {0}`, `node {0}` on Windows,
  `python -u`, script encoding), YF (working-directory forms incl. `~`, `..`, spaces, expressions, `${{ matrix.* }}`
  defaults), VT (workflow-level `defaults.run`), WJ (matrix shells, composite `shell:`/`working-directory` from inputs),
  ZK/XV (`shell:`/`working-directory` on `uses:` steps refused on both). WSL has no node: `node {0}` on Linux is host
  environment.

## Checked and matching

tg-tpl (both OS unless noted; outcomes and exit codes equal):
- `pwsh -NoProfile -File {0}`: `.ps1`, `$ErrorActionPreference` = `Stop` (fix-ups apply), `PSEdition` Core, a failing
  native command mid script does not stop it, then the fix-up exits 3; `throw` (exit 1); extra template arguments
  after `{0}` (`extra1 "two words"`: 2 args); `pwsh -NoProfile -NonInteractive -Command {0}` (`.ps1`, `$LASTEXITCODE` 4 after a failing native command, step
  exit 1).
- `bash --noprofile --norc -eo pipefail -x {0}` (`$-` = `ehxB`, `.sh`, pipefail stops), `bash -e {0}` (`ehB`, no
  pipefail, `false` stops).
- An interpreter not on PATH (`tg-no-such-interp {0}`), `"bash" -e {0}`, an unquoted interpreter path with a space
  (`/usr/bin/tg dir/py {0}`, `C:\Program Files\PowerShell\7\pwsh.exe -File {0}`), a quoted one
  (`"/usr/bin/python3" {0}`, `"C:\Program Files\...\pwsh.exe" -File {0}`): the step fails on both.
- `python -u {0}` (`.py`, unbuffered, exception exit 1), `shell: python` `sys.exit("msg")` (1).
- Windows: `cmd /c call {0}` (`.cmd`, `@echo off`, a failing non-last command: `%ERRORLEVEL%` 1, step exit 1),
  `cmd /c {0}` (`exit /b 7`), `cmd /D /C "{0}"` (last command ok: success), `powershell -NoProfile
  -ExecutionPolicy Bypass -File {0}` (Desktop, `Stop`, last native exit 6), `working-directory: 'C:Windows'`
  (fails on both).

tg-calldef (compared by hand, #37 names; the extra lci row `caller.yml/call` skip:if-false is lci's umbrella row
of a matrix call, as in YQ): callee workflow-level `defaults.run` (`shell: bash`, `working-directory:
sub`) applies to callee jobs on both OS (cwd `sub`, `-e`, pipefail on); a step `working-directory: deep` is relative
to the workspace (fails on both); a callee job `defaults.run` with only `working-directory: sub/deep`; the caller's
workflow `defaults.run` (`python`, `callerdir`) does not reach the callee but applies to the caller's own job.

tg-wd2 (both OS):
- Typed plain scalars as `working-directory` take GitHub's typed text on both: `1.10` → `1.1`, `0x1F` → `31`,
  `True` → `true`, `1e2` → `100`, `0o17` → `15`, `.5` → `0.5`; quoted `'1.10'` stays `1.10`. Same in a composite
  `action.yml` run step (`1.10` → `1.1`) and from a typed input default (`default: 0x1F` → `31`).
- Job `defaults.run.shell: ${{ env.JSH }}` (job env `python`) and `working-directory: ${{ env.JWD }}`; job
  `defaults.run.shell: ${{ env.WFSH }}` from workflow env (`bash`: `.sh`, pipefail stops).
- Composite run steps: `working-directory: ${{ github.action_path }}` (action dir), `${{ inputs.wd }}`, none
  (workspace; job `defaults.run.working-directory` not applied), `..` (parent of the workspace).
- Missing directory (`red` job): GitHub "An error occurred trying to start process ... with working directory ..."
  and no process exit code; lci fails the step without starting a process (no exit code). Job fails on both.

tg-wfdefb: workflow-level `defaults.run.working-directory: ${{ github.workspace }}/sub`: GitHub refuses the file (no
jobs), lci refuses it at load ("expressions are not allowed here").

## Ruled out

- tg-wfdefa: workflow-level `defaults.run.shell: ${{ 'bash' }}`: GitHub folds the literal and runs bash
  (run 48278087777); lci 5b2d0a9 refuses the file ("is not bash, ... has no {0}"). Same root cause as #105
  problem 1 (step `shell: ${{ 'python' }}`); fixed on main by 6dd797f6 (literal fold, Refs #105, closed after the build).
