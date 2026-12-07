# YF: defaults, working-directory and paths

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04, BRIEF build).

## 1. Linux: a working-directory with `..` after a symlinked directory is cleaned as text (`lnk/..` = workspace); GitHub lets the OS resolve the link first (`lnk/..` = the parent of the link target)

- OS: linux (Windows matches: Win32 also cleans `..` as text, also for junctions).
- Minimal fixture: `fixtures/yf-min-symdotdot` (branch `fx/yf-min-symdotdot`).

```yaml
    steps:
      - run: |
          mkdir -p sub/deep
          echo root > WHERE; echo sub > sub/WHERE; echo deep > sub/deep/WHERE
          ln -s sub/deep lnk
      - id: up
        continue-on-error: true
        working-directory: lnk/..
        run: echo "DIFF::lnk_up=$(cat WHERE)"
      - id: updeep
        continue-on-error: true
        working-directory: lnk/../deep
        run: echo "DIFF::lnk_up_deep=$(cat WHERE)"
      - id: lnk
        continue-on-error: true
        working-directory: lnk
        run: echo "DIFF::lnk_logical=$(basename "$PWD") physical=$(basename "$(pwd -P)")"
```

- Reproduce: `python harness/difftest.py all yf-min-symdotdot` (or `lci run --json` in a clone of the branch, in WSL).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47815974647/job/146618125337):
  `lnk_up=sub`, `lnk_up_deep=deep`, `lnk_logical=deep physical=deep`, all three steps succeed. The runner
  passes `<workspace>/lnk/..` to the OS unchanged; `chdir` follows `lnk` to `sub/deep`, then `..` is `sub`.
- Actual (lci, WSL): `lnk_up=root` (the step runs in the workspace), `lnk_up_deep` step fails (`<workspace>/deep`
  does not exist), `lnk_logical=lnk physical=deep`.
- Impact: a step can run in another directory than on GitHub (wrong files read or written, wrong `npm`/`go` module),
  or fail/pass where GitHub does the opposite. Needs a symlinked directory and `..` after it (for example
  `working-directory: node_modules/pkg/..`, monorepo links, `vendor -> ../shared`).
- Severity: low/medium (needs a symlinked directory).
- Secondary (same cause class, deliberate code without an ADR: `withPWD` comment): lci sets `PWD` to the logical directory (`withPWD`), so bash `$PWD` is
  `.../lnk`; on GitHub bash gets no matching `PWD` and `$PWD` is the physical path `.../sub/deep`.
- Likely cause: `internal/runner/step.go:825-826` `filepath.Join(root, filepath.FromSlash(d))` cleans `..` lexically;
  use the joined path without `Clean` (plain string join) on Unix. `PWD`: `internal/executor/local.go:519` `withPWD`.
- Duplicate check: `gh issue list --search "symlink working-directory"`, `"PWD symlink"`, `"filepath.Join"` on
  sankalphs/lci and Sathvikar01/lci: no match (#63 is the `./` clean of action paths, a different field).

## 2. A relative GITHUB_PATH entry (`fk`, `node_modules/.bin`) is used to find the step's shell (bash, python), relative to lci's own directory; GitHub ignores it for the shell lookup. With a working-directory the step then fails to start

- OS: both (bash on Linux only: Windows bash is always Git bash, #254).
- Minimal fixture: `fixtures/yf-min-relpath` (branch `fx/yf-min-relpath`).

```yaml
    steps:
      - shell: bash
        run: |
          mkdir -p fk sub
          printf '#!/bin/sh\necho "DIFF::python=fake"\n' > fk/python
          printf '#!/bin/sh\necho "DIFF::bash=fake"\n' > fk/bash
          printf '@echo DIFF::python=fake\r\n' > fk/python.cmd
          chmod +x fk/python fk/bash
          echo fk >> "$GITHUB_PATH"          # relative entry
      - {id: py, continue-on-error: true, shell: python, run: 'print("DIFF::python=real")'}
      - {id: bash, if: runner.os == 'Linux', continue-on-error: true, run: 'echo "DIFF::bash=real"'}
      - {id: pysub, continue-on-error: true, working-directory: sub, shell: python, run: 'print("DIFF::python_sub=real")'}
```

- Reproduce: `python harness/difftest.py all yf-min-relpath`.
- Expected (GitHub, Linux https://github.com/sankalphs/lci-difftest/actions/runs/47815982836/job/146618152518,
  Windows .../job/146618152945): `python=real`, `bash=real`, `python_sub=real`, all steps succeed. The runner's
  `WhichUtil` checks a relative PATH entry against the runner process directory, so `fk` is not found and the
  real shell runs.
- Actual (lci): Linux `python=fake`, `bash=fake`; Windows `python=fake` (`fk\python.cmd`). The `pysub` step
  (working-directory `sub`) fails on both hosts: lci finds `fk/python` relative to its own cwd (the workspace) and
  returns the relative path, then starts it from `sub`, where `fk/python` does not exist (outcome failure; GitHub success).
  lci step log (Windows): `##[error]shell python at fk\python.cmd could not start: fork/exec fk\python.cmd: The system cannot find the path specified.`
  First seen in `yf-wd2` (`gp_python`, `gp_bash`, `gp_out`), https://github.com/sankalphs/lci-difftest/actions/runs/47803671425.
- Impact: `echo node_modules/.bin >> $GITHUB_PATH` / `echo ./bin >> $GITHUB_PATH` is common; a `python` (both OSes) or
  `bash` (Linux) file in such a directory replaces the step shell in lci only, and every later step of that shell with
  another working-directory fails to start (false red). Not seen for pwsh: a relative `fk\pwsh.cmd` on Windows was not
  used (`shell.ResolvePwsh` path); pwsh on Linux and custom-template programs (node, perl) were not tested.
- Severity: medium.
- Likely cause: `internal/executor/local.go:469-486` `findInPath` joins a relative PATH entry with the name and
  checks it against the process cwd (`isFile(filepath.Join(dir, name))`), and `shell.ResolveBash`
  (`internal/shell/bash.go:113`) does the same for bash; called from `internal/runner/step.go:782` `lookShell`.
  Fix: skip relative PATH entries in the shell lookup (as the runner does in practice), or at least return an absolute path.
- Duplicate check: `"relative GITHUB_PATH"`, `"relative PATH entry"` on both repos: no match. #253/#254 are about
  cmd/bash ignoring PATH on Windows (the reverse); Sathvikar01/lci#272 is a relative LCI_TOOL_CACHE.

## 3. A custom shell given as a relative path (`shell: ./tools/myshell {0}`, `tools/myshell {0}`) runs in lci (resolved against the workspace); GitHub fails the step (false green, reverses Sathvikar01/lci#245)

- OS: both.
- Minimal fixture: `fixtures/yf-min-relshell` (branch `fx/yf-min-relshell`; `tools/myshell` committed with mode 100755, plus `tools/myshell.cmd`).

```yaml
    steps:
      - uses: actions/checkout@v4
      - id: dot
        continue-on-error: true
        shell: ./tools/myshell {0}
        run: echo body
      - id: plain
        continue-on-error: true
        shell: tools/myshell {0}
        run: echo body
      - if: always()
        shell: bash
        run: echo "DIFF::outcomes=${{ steps.dot.outcome }} ${{ steps.plain.outcome }}"
```

- Reproduce: `python harness/difftest.py all yf-min-relshell`.
- Expected (GitHub): both steps fail with `##[error]Could not find a part of the path '/opt/pipx_bin/tools'.`
  (Linux, https://github.com/sankalphs/lci-difftest/actions/runs/47815990130/job/146618179123) and
  `Could not find a part of the path 'C:\Program Files\MongoDB\Server\7.0\bin\tools'.` (Windows, .../job/146618179445).
  The runner looks the program up only in PATH entries (`<first PATH entry>/tools`), never in the workspace;
  `outcomes=failure failure`. Also with `working-directory: sub` (yf-wd2 `shrel` job, run 47803671425).
- Actual (lci, both hosts): both steps run `<workspace>/tools/myshell`, print `DIFF::myshell=ran` and succeed
  (`outcomes=success success`). With `working-directory: sub` lci still uses `<workspace>/tools/myshell`.
- Severity: medium (false green). No ADR; ADR 0031 line 20 covers only relative `working-directory`.
- Impact: a workflow that works only in lci; on GitHub every such step fails. A user must write an absolute path
  (there is no expression in `shell:`) or put the directory on PATH.
- Likely cause: `internal/executor/local.go:316-320` (joins a relative program name with the workspace, added for
  Sathvikar01/lci#245, whose expected result had no GitHub evidence). Matching GitHub: refuse a relative program path
  with a hint (or keep it as a documented gap with a warning).
- Duplicate check: `"relative shell"`, `"shell relative path"` on both repos: only Sathvikar01/lci#245 (closed; it asked for
  the current behavior). No sankalphs/lci issue.

## 4. Spaces and tabs around a literal `working-directory` (step or `defaults.run`) are kept in lci; GitHub trims them (`' sub'`, `'sub '`, `"sub\t"` run in `sub`)

- OS: both (Windows: only the leading space and the tab differ, Win32 drops a trailing space itself).
- Minimal fixture: `fixtures/yf-min-wdspace` (branch `fx/yf-min-wdspace`).

```yaml
  step:
    defaults: {run: {shell: bash}}
    steps:
      - run: |
          mkdir -p sub; echo root > WHERE; echo sub > sub/WHERE
          if [ "$RUNNER_OS" = Linux ]; then mkdir -p "sp " sp; echo trailing-space-dir > "sp /WHERE"; echo sp > sp/WHERE; fi
      - {id: lead, continue-on-error: true, working-directory: ' sub', run: 'echo "DIFF::lead=$(cat WHERE)"'}
      - {id: trail, continue-on-error: true, working-directory: 'sub ', run: 'echo "DIFF::trail=$(cat WHERE)"'}
      - {id: expr, continue-on-error: true, working-directory: "${{ format(' {0} ', 'sub') }}", run: 'echo "DIFF::expr=$(cat WHERE)"'}
      - {id: tab, continue-on-error: true, working-directory: "sub\t", run: 'echo "DIFF::tab=$(cat WHERE)"'}
      - {id: realsp, if: runner.os == 'Linux', continue-on-error: true, working-directory: 'sp ', run: 'echo "DIFF::realsp=$(cat WHERE)"'}
  jobdef:
    defaults: {run: {shell: bash, working-directory: ' sub '}}
```

- Reproduce: `python harness/difftest.py all yf-min-wdspace`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47816708306): Linux job `step`
  (.../job/146620626265): `lead=sub`, `trail=sub`, `tab=sub`, `realsp=sp` (a real directory `sp ` cannot be
  selected: the literal is trimmed to `sp`); the expression result `' sub '` is NOT trimmed and fails
  (`working directory '/home/runner/work/lci-difftest/lci-difftest/ sub '. No such file or directory`).
  Windows (.../job/146620626290) the same. Job `jobdef` with `working-directory: ' sub '`: `jobdef=sub`, success (.../job/146620625870).
- Actual (lci): Linux `lead`, `trail`, `tab` and `jobdef` steps fail (directory does not exist), `realsp=trailing-space-dir`;
  Windows `lead`, `tab` and `jobdef` fail (`trail` passes only because Win32 drops the trailing space). The expression case
  fails on both sides (match).
- Also seen in `yf-wd3` (`n_lead`, `n_trsp`), https://github.com/sankalphs/lci-difftest/actions/runs/47815998147.
- Severity: low.
- Impact: a stray space in a quoted value (`working-directory: "app "`, block scalars) gives a false red;
  a real directory name with an edge space is chosen in lci only.
- Likely cause: `internal/workflow/load.go:631` (step) and `:452`/`:545` (defaults) keep the YAML string as written;
  `internal/runner/step.go:790-828` `workingDir` uses it untrimmed. GitHub trims literal string tokens of this field, not
  expression results; lci should `strings.TrimSpace` the literal (not the evaluated result). Not checked: whether `shell:`
  literals are trimmed the same way.
- Duplicate check: `"working-directory space"`, `"working-directory trim"`, `"working-directory whitespace"` on both repos:
  no match. #89 (empty expression) and #90 (rooted `\`) are other inputs of the same function.

## Comment candidates (not new issues)

- **#165** (unknown shell refused at load): the value can come from a matrix leg. Job
  `defaults: {run: {shell: ${{ matrix.sh }}}}` with `sh: [bash, pwsh, ..., nosuch]`: lci refuses the whole file
  (`config.workflow_invalid`, ".github/workflows/wd.yml:218: job defsh step 1: shell "nosuch" is not bash, pwsh, python,
  sh, cmd or powershell, and has no {0}", exit 2, no job runs, both hosts). GitHub runs every leg; only the `nosuch` leg's
  step fails (`##[error]nosuch: command not found`, step `continue-on-error`, job success),
  https://github.com/sankalphs/lci-difftest/actions/runs/47803241376 (fixture `yf-wd`).
- **#162** (empty values mean "default" in lci): the same at run time through a matrix value. Job
  `defaults.run.shell: ${{ matrix.sh }}` and `defaults.run.working-directory: ${{ matrix.d }}` with a leg value `''`:
  GitHub fails only that leg at job start, `##[error]The template is not valid. .github/workflows/wd.yml (Line: 216, Col: 16): Unexpected value ''`
  (and Line 235 Col 28 for working-directory), https://github.com/sankalphs/lci-difftest/actions/runs/47803671425
  (fixture `yf-wd2`, jobs `defsh (ubuntu-latest)`, `defwd (ubuntu-latest)` and the Windows ones). lci runs the leg with the
  default shell / the workspace and it passes (both hosts).

## Checked and matching (no finding)

yf-wd2 (run https://github.com/sankalphs/lci-difftest/actions/runs/47803671425), both OSes unless noted:
- working-directory forms: `.`, `./sub`, `sub/`, `sub/deep/..`, `sub//deep`, `sp ace`, `üni`, `~` and `~/sub` (both fail: no
  tilde expansion), missing dir, a file, a dir made by an earlier step, a dir removed by an earlier step, `${{ runner.temp }}/x`,
  `${{ env.X }}` from GITHUB_ENV, `${{ steps.x.outputs.wd }}`, `${{ github.workspace }}/sub`, `..` (parent of the workspace).
  Windows: `sub\deep`, `sub\`, `SUB` (leaf keeps the written case), lower-case drive letter (pwsh `Get-Location` shows upper case, a
  python child of cmd sees lower case, on both), `\?\` prefix, forward-slash absolute path, `sub/deep/../deep/`, trailing separator in pwsh, junction
  `lnk`, `lnk\..`, `lnk\..\deep` (Win32 cleans `..` as text on both sides).
- Failure semantics of a missing directory: outcome/conclusion `failure/success` with continue-on-error; without it the job
  fails, `if: failure()` runs, `steps.bad.outcome` = failure (job `badwd`).
- Shells in a working-directory: pwsh, python, sh, bash, cmd; hashFiles in a step with working-directory reads the workspace.
- Path forms: `github.workspace` == `GITHUB_WORKSPACE`, backslashes on Windows / slashes on Linux, no trailing separator,
  upper-case drive; same for `runner.temp`/`RUNNER_TEMP`, `runner.tool_cache`, `GITHUB_ENV`/`OUTPUT`/`PATH`/`STATE`/
  `STEP_SUMMARY`/`EVENT_PATH`; RUNNER_TEMP outside the workspace; script file in RUNNER_TEMP (bash `$0`, `$PSCommandPath`,
  python `__file__`); pwsh/python/cmd cwd == GITHUB_WORKSPACE (case-sensitive compare); `.ps1`/`.cmd` extensions.
- Precedence: job `defaults.run.working-directory: sub` + step `.`, step `${{ github.workspace }}`, step `deep` (relative to the
  workspace, fails on both), step `shell: pwsh` over the default shell; composite steps ignore job defaults (relative
  directory = workspace, missing dir with continue-on-error inside the composite); `actions/checkout` and a local composite run
  while the default directory does not exist yet.
- Job `defaults.run.shell: ${{ matrix.sh }}` with bash, pwsh, sh, cmd, powershell, `bash -e {0}` (Linux cmd/powershell fail on both);
  job `defaults.run.working-directory: ${{ matrix.d }}` with `sub`, `./sub/`, `.`, `nope`; `${{ matrix.d }}${{ strategy.job-index }}`.
- GITHUB_PATH: a relative entry used by bash for a tool (resolved against the step cwd on both: `root` / `sub`), entries
  with a space and a trailing separator, the relative entry kept as written in PATH.
- Reusable callee job `defaults.run` from `inputs.*` (shell and working-directory); caller workflow `defaults` not applied.
- yf-wd3 names: `sub.` (Linux fails on both; Windows works on both), `./`, `sub/./deep`, `-x`, `d$x`, `a'q`; `$HOME`, `%TEMP%`,
  `${GITHUB_WORKSPACE}` are not expanded (fail on both).

Not tested here (covered by XN/XL or left out): a JS `uses:` step under a default directory, the default shell
when none is given (XN), `$0`/`__file__`/`$PSCommandPath` shapes beyond "in RUNNER_TEMP" (XN, zg), `perl {0}`.

## Ruled out (not reported)

- yf-wd2 `f_pwd_form` (Windows): lci's workspace is under `%TEMP%`, which Git bash shows as `/tmp/...`; GitHub `D:\a` is
  `/d/a/...`. Host path, scripts still work (BRIEF: Windows paths under %TEMP%).
- yf-wd2 `usedef` `cmp_*_usedef0`: shared workspace (ADR 0040), other jobs had made `WHERE` and `sub` first.
- yf-wd `c_lnk`/yf-wd2 `c_lnk`: GitHub masked part of the line (`***`); retested with other text in yf-min-symdotdot (finding 1).
- yf-wd3 `call` "only in lci": lci's result lists the calling job itself (no steps, success) next to `call / inner (...)`;
  GitHub lists only the called jobs. Result-shape artifact; the callee jobs and markers match. yf-wd2 `defsh (os, )`:
  empty matrix value in the job name (#80).
- yf-wd3 `copath`: `checkout` with `path:` is a reported gap (`unsupported:checkout-path`), as documented; both sides fail the
  job (the last step inherits the planted workflow default `nope-caller`).
- Load-time context checks of `defaults.run` (workflow level expressions, `runner`/`steps`/`secrets` in job defaults),
  `working-directory`/`shell` on `uses:` steps, empty literals: covered by XV, ZK (#162).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| yf-wd | lci refused the file (comment #165) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47803241376 |
| yf-wd2 | 18 diffs: findings 2, 3; #162 comment; host `/tmp`; shared-workspace artifact; GitHub mask | 21 diffs: findings 1, 2, 3; #162 comment; shared-workspace artifact | https://github.com/sankalphs/lci-difftest/actions/runs/47803671425 |
| yf-wd3 | 2 diffs: finding 4; caller-job row | 5 diffs: finding 4; caller-job row; checkout path gap (design) | https://github.com/sankalphs/lci-difftest/actions/runs/47815998147 |
| yf-min-symdotdot | MATCH | 4 diffs (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47815974647 |
| yf-min-relpath | 3 diffs (finding 2) | 4 diffs (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47815982836 |
| yf-min-relshell | 2 diffs (finding 3) | 2 diffs (finding 3) | https://github.com/sankalphs/lci-difftest/actions/runs/47815990130 |
| yf-min-wdspace | 5 diffs (finding 4) | 7 diffs (finding 4) | https://github.com/sankalphs/lci-difftest/actions/runs/47816708306 |

Harness note: two runs lost their WSL/Windows legs to host memory pressure (git `malloc failed`, bash fork failures);
the legs were rerun with `difftest.py win|linux` + `compare`.
