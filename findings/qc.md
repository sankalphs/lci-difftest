# QC: built-in and custom `shell:` values other than cmd/pwsh/powershell (ubuntu-latest, windows-latest)

lci build: installed main 138b83f2 on Windows and WSL (`~/.local/bin/lci`). Driver: `python findings/qc_tool.py
all|win|linux|gh|compare|local <fixture>` (copy of `rs_tool.py`: one lci run at a time, private state dirs, memory
check; it copies lci's `result.json` to `out/<fixture>/<os>-result.json`). `QC_MAIN=1` runs a 5b2d0a9 build
(`%TEMP%\qc-scratch\lci-5b.exe`, `lci-5b-linux`, built offline from a local clone; deleted at the end).
Logs: `out_qc_1.log` (qc-look1, qc-err1), `out_qc_2.log` (minimal fixtures, then the 5b2d0a9 runs),
`out_qc_3.log` (minimal fixtures again with the installed build, so `out/` holds main results), `out_qc_4.log`
(qc-look1 with 5b2d0a9; `out/qc-look1` was then restored to the 138b83f2 results).

The runner's program lookup (`WhichUtil.Which`, actions/runner `src/Runner.Sdk/Util/WhichUtil.cs`) gives the shell
program to `Directory.EnumerateFiles(<PATH entry>, <program>)` as a search pattern (Linux; Windows when the program
already has a PATHEXT extension), or `"<program>.*"` and then compares each hit with `Path.Combine(<entry>,
"<program><ext>")` (Windows, no extension). Two .NET rules of that call give the two findings below: a directory
part in the pattern is joined to the PATH entry, and `*` / `?` are wildcards.

## 1. (main only) A relative custom shell program (`shell: qcw/qcpy {0}`) is not looked up under the PATH entries; GitHub runs `<first PATH entry>/qcw/qcpy` (false red)

- OS: both. lci main 138b83f2 (installed, Windows and WSL); the code is unchanged on main e363bbc7. A 5b2d0a9 build
  matches GitHub on the minimal fixture (both OSes): regression from 12f9606d (the #331 fix).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49438488231 (minimal; jobs 152181551238
  ubuntu, 152181551597 windows), https://github.com/sankalphs/lci-difftest/actions/runs/49437948312 (fixture
  `qc-look1`, jobs `look` and `wsp`, more forms).
- Expected (GitHub): the runner searches each PATH entry with the relative path as the pattern; .NET joins the
  directory part to the entry (`<entry>/qcw` + file `qcpy`). With the workspace as the first PATH entry
  (GITHUB_PATH), `shell: qcw/qcpy {0}` (Linux) and `shell: qcw\qcpy {0}` / `shell: qcw/qcpy.cmd {0}` (Windows) run
  `<workspace>/qcw/qcpy[.cmd]`: `DIFF::rel=success...`, `DIFF::relext=success`. The same works for any first PATH entry:
  in `qc-look1` job `look` the first entry is `RUNNER_TEMP/qcp`, and `sub/qcpy2 {0}`, `./sub/qcpy2 {0}` (Linux),
  `sub\qcpy2 {0}`, `sub\qcpy2.cmd {0}` (Windows) run `RUNNER_TEMP/qcp/sub/qcpy2`. The step fails on GitHub only when
  the first existing PATH entry that is searched has no such sub directory: then `EnumerateFiles` throws
  `Could not find a part of the path '<entry>/qcw'` (this is the #331 case). On Windows a `/` in a name without an
  extension does not match (the runner compares the hit `...\qcw\qcpy.cmd` with `...\qcw/qcpy.cmd` as text), so
  `qcw/qcpy {0}` and `./sub/qcpy2 {0}` go on to the next entry and fail there as above; `qcw\qcpy {0}` and
  `qcw/qcpy.cmd {0}` (extension branch, no compare) run.
- Actual (lci 138b83f2, both OSes): every relative program fails before the lookup:
  `##[error]qcw\qcpy: command not found` and
  `##[error]shell qcw\qcpy: qcw\qcpy is a relative path; GitHub does not look it up in the workspace, so the step fails there too: use an absolute path or a program on PATH: program not found`
  (markers `rel=failure`, `relext=failure`; in `qc-look1`: `relsub`, `reldot`, `relbs`, `relbsext`, `wsrel`,
  `wsdot`, `wsbs` all `failure` where GitHub has `success`). 5b2d0a9 (relative path joined to the workspace) matched GitHub
  on the minimal fixture (both OSes) and on `qc-look1` job `wsp` for `wsrel`/`wsdot` (Linux) and `wsbs` (Windows); on
  Windows it also ran `qcw/qcpy3` and `./qcw/qcpy3`, which fail on GitHub (the old #331 false green). It fails the
  `RUNNER_TEMP/qcp` forms of job `look` as 138b83f2 does (run of `qc-look1` with 5b2d0a9, `out_qc_4.log`). So the
  regression is the workspace-first case; the other relative forms never worked in lci.
- Minimal fixture: `qc-min-relpath` (`tools/mk.py` writes `qcw/qcpy`: Linux an executable `#!/bin/sh` script that
  runs `python3 "$@"`, Windows `qcw\qcpy.cmd` with `@python %*`; with `QC_ADDPATH=1` it appends the directory to
  GITHUB_PATH)

```yaml
on: push
jobs:
  rel:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        env:
          QC_ADDPATH: '1'
        run: python tools/mk.py "${{ github.workspace }}" qcw/qcpy
      - id: lin
        if: runner.os == 'Linux'
        continue-on-error: true
        shell: qcw/qcpy {0}
        run: print("ran")
      - id: win
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: qcw\qcpy {0}
        run: print("ran")
      - id: winext
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: qcw/qcpy.cmd {0}
        run: print("ran")
      - if: always()
        shell: bash
        run: |
          echo "DIFF::rel=${{ steps.lin.outcome }}${{ steps.win.outcome }}"
          echo "DIFF::relext=${{ steps.winext.outcome }}"
```

- Repro: `lci run --json` in a clone of branch `fx/qc-min-relpath` (no other flags needed; the harness adds
  `--os-policy strict --no-cache --parallel 1`).
- Likely cause: `internal/executor/local.go:546-548` (138b83f2; :552-554 on e363bbc7) refuses every program with a
  `/` or `\` that is not absolute. The commit message and ADR 0030 say "the runner looks a program up only in the
  PATH entries, never in the workspace", which is true, but it does look a relative program up under each PATH
  entry. Fix: for a relative program, walk the PATH entries as `findInPath` does with `filepath.Join(dir, name)`;
  stop with the runner's `Could not find a part of the path '<entry>/<dir part>'` error at the first existing entry
  that lacks the directory part; on Windows, without an extension, accept only a name whose separators are `\`
  (or match the runner's text compare).
- Duplicates: none on sankalphs/lci or Sathvikar01/lci (searched "relative shell program", "shell program PATH
  entry", "EnumerateFiles"; list read up to #788). Closed #331 (the opposite direction: lci ran a relative program from the workspace when no
  PATH entry has it; its fix over-blocks); Sathvikar01/lci#245 (closed, relative custom shell and `--cwd`).
- Severity: low-medium (false red; needs a relative shell program and a PATH entry that holds it, e.g. a job that
  puts the workspace or a tools root on GITHUB_PATH and uses `shell: bin/myshell {0}`).

## 2. (low) A custom shell program name with `?` or `*` (`shell: 'qcp? {0}'`) is a wildcard on GitHub and runs; lci looks up the literal name and fails (false red)

- OS: both (Windows only for a program with a PATHEXT extension, e.g. `qcp?.cmd`). lci main 138b83f2; 5b2d0a9 fails
  the same way (not a regression).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49438480129 (minimal; jobs 152181521838
  ubuntu, 152181521426 windows), https://github.com/sankalphs/lci-difftest/actions/runs/49437948312 (`qc-look1` job
  `look`: `qcp? {0}`, `qcp* {0}` on Linux; `qcp?.cmd {0}`, `qcp*.cmd {0}` on Windows).
- Expected (GitHub): the program is a `Directory.EnumerateFiles` search pattern, so `qcp?` (Linux) and `qcp?.cmd`
  (Windows) find `RUNNER_TEMP/qcp/qcpy[.cmd]` in the first PATH entry and the step runs: `DIFF::wild=success`
  (Linux `successskipped`, Windows `skippedsuccess`). On Windows a wildcard name without an extension (`qcp? {0}`)
  fails on GitHub too (`qcp?: command not found`: the runner compares each hit with the literal name), and lci
  matches that.
- Actual (lci, both OSes): `##[error]qcp?.cmd: command not found`, `##[error]shell qcp?.cmd: qcp?.cmd is not on PATH:
  program not found`; `DIFF::wild=failure`.
- Minimal fixture: `qc-min-wild` (`tools/mk.py` writes `RUNNER_TEMP/qcp/qcpy`: Linux an executable `#!/bin/sh`
  script that runs `python3 "$@"`, Windows `qcpy.cmd` with `@python %*`; with `QC_ADDPATH=1` it appends the
  directory to GITHUB_PATH, so it is the first PATH entry)

```yaml
on: push
jobs:
  wild:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        env:
          QC_ADDPATH: '1'
        run: python tools/mk.py "${{ runner.temp }}/qcp" qcpy
      - id: lin
        if: runner.os == 'Linux'
        continue-on-error: true
        shell: qcp? {0}
        run: print("ran")
      - id: win
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: qcp?.cmd {0}
        run: print("ran")
      - if: always()
        shell: bash
        run: echo "DIFF::wild=${{ steps.lin.outcome }}${{ steps.win.outcome }}"
```

- Repro: `lci run --json` in a clone of branch `fx/qc-min-wild`.
- Likely cause: `findInPath` (`internal/executor/local.go:728`, 138b83f2) tests `filepath.Join(dir, name)` as a
  literal file. The runner's pattern rules: Linux `EnumerateFiles(dir, name)` (first hit that is not a dangling
  link); Windows with a PATHEXT extension the same; Windows without one `EnumerateFiles(dir, name + ".*")` plus a
  literal compare. With `*` the first hit depends on the directory order (not deterministic on GitHub either).
- Duplicates: none on sankalphs/lci or Sathvikar01/lci (searched "shell wildcard", "shell program PATH entry",
  "EnumerateFiles"). Related: #731 (open: Windows PATHEXT order vs the directory listing order of the same lookup),
  #740 (open: Linux exec bit not checked by the runner).
- Severity: low (false red; a wildcard in a shell program name is rare and works on GitHub only by accident of the
  .NET API).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qc-look1 (look.yml: jobs look, wsp, test) | 138b83f2: 6 diffs: wildcard (`patqw`, `patstarw`), relative path (`relbs`, `relbsext`, `wsbs`), `test` job step 2 (ruled out: host `tests` package). 5b2d0a9: same, but `wsbs` matches and `wsrel`/`wsdot` differ (#331) | 138b83f2: 6 diffs: wildcard (`patq`, `patstar`), relative path (`relsub`, `reldot`, `wsrel`, `wsdot`). 5b2d0a9: `wsrel`/`wsdot` match | 49437948312 |
| qc-err1 (err.yml: jobs err, misc, red) | MATCH (markers, outcomes, exit codes); annotations differ (comment #99) | MATCH; annotations differ (comment #99) | 49437955801 |
| qc-min-wild | 1 diff (wildcard), 138b83f2 and 5b2d0a9 | 1 diff (wildcard), 138b83f2 and 5b2d0a9 | 49438480129 |
| qc-min-relpath | 2 diffs on 138b83f2; MATCH on 5b2d0a9 | 1 diff on 138b83f2; MATCH on 5b2d0a9 | 49438488231 |

## Comment candidates

- **#99** (checked on main 138b83f2): two runner-made error annotations of a step whose shell cannot start still
  differ, both OSes (fixture `qc-err1`, job `err`, run https://github.com/sankalphs/lci-difftest/actions/runs/49437955801;
  step outcomes match, `failure` with `continue-on-error`). (a) `shell: bash -e` (program found, no `{0}`): GitHub
  makes the annotation `Invalid shell option. Shell must be a valid built-in (bash, sh, cmd, powershell, pwsh) or a
  format string containing '{0}'`; lci makes no annotation for that step (ed78ba36 covers only "command not found").
  (b) An absolute program path that does not exist (`shell: /qc/nosuch {0}` on Linux, `shell: C:\qc\nosuch.exe {0}`
  on Windows): GitHub `Second path fragment must not be a drive or UNC name. (Parameter 'expression')` (the
  runner's `File.Exists` is false, so it passes the rooted path to `EnumerateFiles` as a pattern, which throws);
  lci `/qc/nosuch: command not found` / `C:\qc\nosuch.exe: command not found`. These match GitHub's text:
  `qc-nosuch {0}` and `qc-nosuch` (no `{0}`, not found) both `qc-nosuch: command not found`; on Linux `shell: cmd`
  `cmd: command not found` and `shell: powershell` `powershell: command not found`.

## Notes

- The relative-program finding is titled "(main only)" because 5b2d0a9 matched GitHub on its minimal fixture
  (workspace first on PATH, both OSes). See its body for the 5b2d0a9 result of the other relative forms. If the
  orchestrator prefers, the non-workspace forms can be a separate (not main-only) issue; the fix is the same lookup.
- Not tested: `node {0}`, `perl {0}` and `python3 -u {0}` (no case in QC). Reasons: WSL has no node; Windows
  `python3` is the WindowsApps stub; Windows perl is Git's MSYS perl (YY ruled its line endings out as
  environment); the Linux perl/python templates were covered by YY/VT/SM. `bash -l {0}` (SM, ZB) not repeated.
- `out_qc_2.log` and `out_qc_4.log` print `build: main` for the 5b2d0a9 runs: the driver label was not renamed
  (`QC_MAIN=1` runs `lci-5b.exe` / `/tmp/qc-lci-5b`; the `cmd` field of `windows.json`/`linux.json` showed it).
- Prior coverage not repeated: XN, YY, TG, VT, WJ, ST, SM, ZB, RI (templates, `{0}` twice/quoted, extra args,
  `bash -x`, `bash -l` on both OSes, `env bash {0}`, `/bin/bash -e {0}`, extensions, dash, shebang/CRLF
  shebang files, exec bit (#740), `%ComSpec%` (#672), PATHEXT order (#731), relative custom shell (#331)).
- WSL ran normally for all runs. Free commit memory was over 19 GB before each run.
- The D:\Coding\lci checkout moved to e363bbc7 during the session (not by me); line numbers are for 138b83f2.

## Checked and matching

qc-err1 (run 49437955801, both OSes unless noted; markers and step outcomes equal):
- Step outcomes (all `failure` under `continue-on-error`) of `qc-nosuch {0}`, `qc-nosuch`, `bash -e`, a missing
  absolute program, Linux `shell: cmd` and `shell: powershell`; their annotation texts as listed under #99.
- `shell: sh`: Linux dash (`$-` = `e`, no BASH_VERSION, no posix in SHELLOPTS), Windows Git sh (bash, `$-` = `ehB`,
  no `posix` in SHELLOPTS), script extension `.sh` on both.
- Composite action with custom templates: `python -u {0}` (`__file__` extension `.py`, step output through the
  composite outputs), `bash {0}` (no `-e`: the script goes on after `false`; `.sh`), `bash -e {0}` (`$-`).
- A custom `python -u {0}` step with `sys.exit(3)`: failure, exit code 3, annotation `Process completed with exit
  code 3.` on both. Planted red job (`shell: sh`, `false | true` passes without pipefail, then `test 1 -eq 2`): exit 1
  on both.

qc-look1: `plain` (`qcpy {0}`, a GITHUB_PATH program without wildcard or directory part) runs on both; Windows
`qcp? {0}` (wildcard without an extension) and the forward-slash relative forms without extension (`sub/qcpy2`,
`./sub/qcpy2`, `qcw/qcpy3`, `./qcw/qcpy3`) fail on both (GitHub: `qcp?: command not found` and `Could not find a part
of the path 'C:\Program Files\MongoDB\Server\7.0\bin\sub'`). Linux `test` job: planted `mul` bug fails, `add` passes, on both.

## Ruled out

- qc-look1 `test (windows-latest)` step `add test (passes)` fails in lci with `ModuleNotFoundError: No module named
  'tests.test_calc'`: the host Python 3.11 has a regular package `tests` in its site-packages, which wins over the
  fixture's namespace package `tests/`. Host environment (the fixture has no `tests/__init__.py`), not lci.
