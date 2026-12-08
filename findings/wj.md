# WJ: run-step execution (shells, script file, defaults) and the job step summary

lci build: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Prior coverage read first: XN, YY, YF, YC, XJ, O, WI, ZG, ZK, XH, YZ.

Area: `shell:` values and templates, pwsh/cmd fix-ups, script text and file, `defaults.run`, working-directory, default
shell with a step PATH, and `GITHUB_STEP_SUMMARY` as seen by later steps. 5 fixtures, 2 findings.

## 1. (low) A job `defaults.run.shell` from a matrix value with leading whitespace (`' bash'`, `"\tbash"`, `' pwsh'`) runs in lci; GitHub fails the step

- OS: both. lci 5b2d0a9.
- Minimal workflow (`fixtures/wj-min-shellpad/.github/workflows/shellpad.yml`):

```yaml
jobs:
  shellpad:
    name: shellpad-${{ matrix.k }}-${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        k: [plain, space, tab, pwsh]
        include:
          - {k: plain, sh: 'bash'}
          - {k: space, sh: ' bash'}
          - {k: tab, sh: "\tbash"}
          - {k: pwsh, sh: ' pwsh'}
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: ${{ matrix.sh }}
    steps:
      - id: a
        continue-on-error: true
        run: echo DIFF::a=ran
      - if: always()
        shell: bash
        run: echo "DIFF::outcome=${{ steps.a.outcome }}"
  literal:            # control: the same text as a literal is trimmed by GitHub
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: ' bash'}}
    steps:
      - run: echo "DIFF::literal=ran"
```

- Steps: `python harness/difftest.py all wj-min-shellpad` (or commit it in a repo and run `lci run --json --parallel 1`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47995471235): the `space` and `pwsh` legs fail
  step `a` with `##[error]Value cannot be null. (Parameter 'command')` (jobs 147237634678, 147237634697,
  147237634590, 147237634653); the `tab` legs fail with `##[error]	bash: command not found` (147237634698,
  147237634518). `outcome=failure` on both OSes. The `plain` legs and the `literal` job (literal `' bash'`) pass.
  Presumed (not measured): the runner splits the evaluated value at the first space, so a leading blank gives an empty
  program name and a leading tab a tab-prefixed one.
  Trailing blanks are fine on GitHub (`'bash '`, `'pwsh '`, `'sh '`, `'cmd '`, `'powershell '`, `'bash -e {0} '` all run
  as the built-in shells, wj-run2 run https://github.com/sankalphs/lci-difftest/actions/runs/47995173817).
- Actual (lci, Windows and WSL): every leg runs step `a` with bash/pwsh (`DIFF::a=ran`, `outcome=success`).
- Likely cause: `internal/shell/command.go:51` `Resolve` does `strings.TrimSpace(value)` for every value, also for the
  result of an expression (called from `internal/runner/step.go:364` for a deferred job `defaults.run.shell` and from
  `internal/planner/steps.go:363`). GitHub trims only the literal YAML text (like `working-directory`, #332), not an
  evaluated value. A fix trims the literal and keeps leading blanks of an evaluated value (fail the step as GitHub does).
- Severity: low; false green only for an evaluated shell value with a leading blank. Only a matrix value through job
  `defaults.run.shell` was tested (a step-level `shell: ${{ }}` is #105). No ADR documents the trim (0009, 0027, 0031,
  0117 checked; 0117 covers the deferred job `defaults.run.shell` path but not blanks).
- Duplicate check: `shell leading space`, `shell whitespace`, `shell trim`, `Value cannot be null` on sankalphs/lci and
  Sathvikar01/lci: no match. Closest: #332 (working-directory literal trimming, closed; its "Not checked: shell:" note),
  #162 (empty matrix shell, comment from YF), #430 (another `Value cannot be null` case).

## 2. (low, Linux) A step that replaces `GITHUB_STEP_SUMMARY` with a FIFO blocks lci past the job timeout (SIGINT/SIGTERM do not stop it); GitHub skips the empty summary and goes on

- OS: linux (WSL). lci 5b2d0a9; the code is unchanged on main.
- Minimal workflow (`fixtures/wj-min-sumfifo/.github/workflows/fifo.yml`):

```yaml
jobs:
  fifo:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: replace the step summary with a FIFO
        run: |
          rm -f "$GITHUB_STEP_SUMMARY"
          mkfifo "$GITHUB_STEP_SUMMARY"
          echo "DIFF::fifo.made=$(test -p "$GITHUB_STEP_SUMMARY" && echo fifo)"
      - name: next step
        run: echo "DIFF::fifo.next=ran"
```

- Steps: commit it in a Linux repo, run `lci run --json --parallel 1`. (I used `findings/out_wj_4.log`, `out_wj_5.log`, `out_wj_8.log`:
  a clone of `fx/wj-min-sumfifo` in WSL `/tmp`, `timeout -k 10 150 lci run --json --os-policy strict --no-cache --parallel 1`.)
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47995748888, job 147238545054): step 1
  prints `fifo.made=fifo`, step 2 starts 16 ms later and prints `fifo.next=ran`; job success. The runner checks the
  summary size first (presumed from the runner's behavior, not measured: a FIFO has size 0, so there is nothing to upload).
- Actual (lci, WSL): step 1 ends (its log `.../fifo/0/1.log` exists, `fifo.made=fifo`), then lci does not go on.
  - `out_wj_5.log`: after 20 s one lci thread is in the kernel wait `wait_for_partner` (open of a FIFO for reading
    with no writer). lci is still alive 5 s after SIGINT and 5 s after the next SIGTERM; SIGKILL ends it (no JSON result).
    (Its "alive after a writer" line is void: that script found no FIFO path and opened no writer.)
  - `out_wj_4.log`: `timeout -k 10 150` had to send SIGKILL (exit 137, no JSON result).
  - `out_wj_8.log`: with no signal, lci is still alive after 331 s, past the job `timeout-minutes: 5` (300 s).
    Then I opened `.../_runner_file_commands/step_summary_1` (a FIFO) for writing once: lci ended 2 s later, exit 1,
    `run.job_failed` "1 of 2 jobs failed"; step 2 never printed `fifo.next=ran`. So the blocked open of the summary
    FIFO is the cause, and the job timeout does not cover it.
- Likely cause: `internal/runner/step.go:514-521` (`readFileCommands`, `read` closure) calls `lr.ws.ReadFile` on every
  file command and reads the whole file before the 1 MiB check at `:601`. A FIFO blocks in open; a link to
  `/dev/zero` would read without end (not tested: it would fill memory). The same open happens for GITHUB_ENV/OUTPUT/
  PATH/STATE (not compared: the runner reads those files too). A fix: `Lstat`/`Stat` first and skip a non-regular or
  empty summary file, as the runner skips a size-0 file; read at most 1 MiB + 1 byte. Sathvikar01/lci#63 (closed)
  asked to "check the size without allocating the whole file"; the code still reads the whole file.
- Severity: low (a step must make the summary path a FIFO or device), but the result is a run that does not end and
  ignores Ctrl-C, not a red step. No ADR documents it (ADR 0033 describes the per-step files, not non-regular files).
- Duplicate check: `FIFO`, `named pipe`, `summary hang`, `step summary size read`, `SIGTERM ignored` on both repos.
  Related, not the same: Sathvikar01/lci#614 (FIFO in the workflow dir blocks planning, closed), Sathvikar01/lci#63
  (bounded summary read, closed), #243 (summary path replaced by a directory).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wj-run1 | MATCH | 2 diffs (`t14_exprnl`, `t19_crlit`: #252, fixed after 5b2d0a9) | https://github.com/sankalphs/lci-difftest/actions/runs/47994604116 (+7) |
| wj-run2 | 6 diffs (finding 1: `pad ( bash)`, `padwin ( pwsh)`) | 4 diffs (finding 1: `pad ( bash)`) | https://github.com/sankalphs/lci-difftest/actions/runs/47995173817, https://github.com/sankalphs/lci-difftest/actions/runs/47995173899 |
| wj-min-shellpad | 6 diffs (finding 1: space, tab, pwsh legs) | 6 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47995471235 |
| wj-min-sumfifo | not run (ubuntu-latest only) | hang (finding 2; run by hand with `timeout`, not by the harness) | https://github.com/sankalphs/lci-difftest/actions/runs/47995748888 |
| wj-run3 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47996846487 |

## Comment candidates

- **#243** (open, low: summary path replaced by a directory fails the step): the same `read` closure
  (`internal/runner/step.go:514-521`) also blocks when the summary path is a FIFO (finding 2). The orchestrator may add
  finding 2 there instead of a new issue. A fix for both: `Stat` the summary first and skip a non-regular file.

Finding 1 is in the same class as #332 (closed: literal working-directory trimming), but it is about another
field and the reverse case (lci trims an evaluated value). Do not post it on the closed issue.

## Notes

- WSL ran for every fixture. The wj-min-shellpad WSL leg failed once in the harness (WSL VM restart); I reran
  `difftest.py linux` and `compare` for the same sha. wj-run3 failed once on both hosts with `0xC000012D` (host commit
  memory full, other child); I waited for free memory and reran `win`, `linux`, `gh`, `compare` (no new publish).
- The first FIFO run in WSL was cut by a session restart (WSL uptime 0 after it); the rerun (`out_wj_4.log`) and the
  probe (`out_wj_5.log`) are complete. No lci process stayed after them.
- lci source lines are from 5b2d0a9 (`git show 5b2d0a9:<file>`); `internal/runner/step.go` on main has the same `read`
  closure at line 528.
- Not retested here (covered elsewhere): step summary size limits (o.md, xj.md; a 1 MiB summary hangs the GitHub
  job, YK), `core.summary` in JS actions (wi.md), `shell:`/`working-directory` keys on `uses:` steps (xv.md, zk.md),
  bash `-l` login shells (xn.md, zb.md), `$0`/script file shapes and encodings (xn.md, yy.md, zg.md).
- No `--isolate` run was made, so there are no lci slot entries.
- GitHub facts measured: a literal `shell: ' bash'` / `' pwsh'` / block scalar `bash\n` is trimmed; an evaluated value
  with a leading blank gives `Value cannot be null. (Parameter 'command')`, a leading tab `\tbash: command not found`;
  a trailing blank in an evaluated value is fine. A local JS action gets no pre step. A FIFO summary is skipped.

## Checked and matching

wj-run1 (runs https://github.com/sankalphs/lci-difftest/actions/runs/47994604116 and 7 sibling runs; Windows MATCH, Linux only the #252 class):
- `run:` text bytes (dumped with a custom `python -c "..." {0}` shell): `|-`, `|+`, `>`, `>-`, multi-line plain scalar,
  `|2` indentation indicator, leading blank lines, trailing spaces, `\t` and `\\` escapes, `# comment` only, trailing `\`,
  non-ASCII, U+2028/U+0085 from `fromJSON`, NUL from `fromJSON` (kept as `00` on both), typed scalars `42`, `1.50` (`1.5`),
  `0x1F` (`31`), `True` (`true`), `${{ 1.50 }}`, `${{ true }}`, `x${{ null }}y` (`xy`).
- Whitespace-only `run: "   "`, `"\n\n"`, `${{ '' }}`, `${{ ' ' }}`: every step succeeds on both.
- pwsh and powershell fix-up edges: `using namespace` and `param()` first (fail on both), `#requires`, open here-string and
  open `<#` comment (fail), trailing backtick, `exit` without a value after a failing native command (passes on both), trailing comment
  without newline (fails with the native code), `$ErrorActionPreference`/`$PSCommandPath`/`$args`/InvocationName, non-terminating `Write-Error` in an
  advanced function, `$LASTEXITCODE = 6` as the last line (fails on both).
- Local JS action under job `defaults.run.working-directory: sub`: cwd is the workspace on both (pre is not run for a local
  action, post runs); with a missing default directory the JS step passes on both. The post sees the main step's summary
  file with its content.
- Composite: `shell: ${{ inputs.sh }}` (bash, pwsh) and `working-directory: ${{ inputs.wd }}` run on both; a composite
  run step without `shell:` fails the step on both; an inner step's summary file stays readable after the composite.
- Step summary: a new empty file per step in the same directory; the earlier step's file stays and keeps its content,
  a later write into it stays; a failed step's file stays; pwsh `Out-File -Append`, python truncation, cmd `>>`.
- Planted pipe bugs: default shell `python -m unittest | tee` passes on Linux (bash -e, no pipefail) and fails on
  Windows (pwsh, `$LASTEXITCODE`); `shell: bash` fails, `shell: sh` passes, `bash {0}` goes on after a failure, cmd fails
  when `echo` is last and passes when `ver` is last, python `sys.exit(rc+2)`. `BASH_ENV` (loaded; its `set +e`
  does not stop `-e`, step fails on both), `SHELLOPTS: noclobber` (fails on both), `PYTHONPATH` in step env: same on both.

wj-run2 (runs 47995173817, 47995173899), apart from finding 1:
- Job `defaults.run.shell` from a matrix with trailing blanks (`'bash '`, `'pwsh '`, `'sh '`, `'bash -e {0} '`, Windows
  `'cmd '`, `'powershell '`): built-in shells with their flags (`false` stops the script) on both; literal step
  `shell: 'bash '`, `' pwsh'` (fix-ups apply) and a block-scalar `bash\n`: trimmed on both.
- Linux working-directory with a backslash: `sub\deep`, `./sub\deep/`, `${{ format('sub{0}deep', '\') }}` and job
  `defaults.run.working-directory: sub\deep` fail (no such dir); a dir made with the literal name `lit\dir` works.
  Windows: all run in `sub\deep`. (No backslash rewrite as in WI finding 2.)

wj-run3 (run 47996846487): step `env: PATH` set to a missing directory (and `PATH: ''` for bash) does not change
the shell lookup: default shell, bash, sh, pwsh, python, `python -u {0}`, Windows cmd and powershell all start and
run their builtins on both.

## Ruled out

- wj-run1 Linux `t14_exprnl`, `t19_crlit`: lci drops the CR of a CRLF in the run text (from `fromJSON` and from a YAML
  `\r\n` escape) for the python template too. This is #252 (closed), fixed by 4cda2051 after 5b2d0a9 (`Script` keeps
  the text off Windows). Not reported again.
