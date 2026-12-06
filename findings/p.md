# Findings, prefix p (job outputs, env precedence, job fields)

lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4062fd` (same tree).

## 1. A job output that fails to evaluate drops only that output; GitHub drops all outputs of the job

- OS: both
- Minimal workflow (`fixtures/p-min-outerr`):

```yaml
on: push
jobs:
  a:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    outputs:
      good: ok
      fromstep: ${{ steps.s.outputs.v }}
      bad: ${{ fromJSON(steps.s.outputs.raw) }}
    steps:
      - id: s
        shell: bash
        run: |
          echo "v=step-value" >> "$GITHUB_OUTPUT"
          echo "raw={" >> "$GITHUB_OUTPUT"
  b:
    needs: a
    if: always()
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::a_result=${{ needs.a.result }}"
          echo "DIFF::good=[${{ needs.a.outputs.good }}]"
          echo "DIFF::fromstep=[${{ needs.a.outputs.fromstep }}]"
```

- Reproduce: `python harness/difftest.py all p-min-outerr` (or commit the workflow and run `lci run --json`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47666402489, also p-outputs run 47665830369):
  job `a` fails with `##[error]Fail to evaluate job outputs` / `The template is not valid. ... Error reading JObject from JsonReader`.
  In `b`: `a_result=failure`, `good=[]`, `fromstep=[]`. No output of `a` reaches `needs`.
- Actual (lci, both OSes): `a` fails (same), but `good=[ok]`, `fromstep=[step-value]`. Only `bad` is missing.
- Likely cause: `internal/runner/leg.go:258` keeps the map that `jobOutputs` returns when `outErr != nil`; `internal/runner/leg.go:312-330` (`jobOutputs`) evaluates "the other outputs" and keeps them. On an output error, `lr.res.Outputs` should be empty.
- Duplicates: none open. Close: Sathvikar01/lci#149 "A job passes when its output expression fails" (closed; fixed the job result, not the outputs).

## 2. Job concurrency groups that differ only in letter case share one group; on GitHub (one run) they are separate groups

- OS: both
- Minimal workflow (`fixtures/p-min-conc-case`, lci with `--parallel 4`):

```yaml
on: push
jobs:
  long_same:            # control: same case
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    concurrency:
      group: same-${{ matrix.os }}
    steps:
      - shell: bash
        run: sleep 60
  long_case:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    concurrency:
      group: CASE-${{ matrix.os }}
    steps:
      - shell: bash
        run: sleep 60
  start:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: sleep 15
  kick_same:
    needs: start
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    concurrency:
      group: same-${{ matrix.os }}
      cancel-in-progress: true
    steps:
      - shell: bash
        run: echo "DIFF::kick_same=ran"
  kick_case:
    needs: start
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    concurrency:
      group: case-${{ matrix.os }}
      cancel-in-progress: true
    steps:
      - shell: bash
        run: echo "DIFF::kick_case=ran"
  report:
    needs: [long_same, long_case, kick_same, kick_case]
    if: always()
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::long_same=${{ needs.long_same.result }}"
          echo "DIFF::long_case=${{ needs.long_case.result }}"
```

- Reproduce: `python harness/difftest.py all p-min-conc-case`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47666398219): `long_same=cancelled` (the control works), `long_case=success`.
  `kick_case` ran while `long_case` was still running. GitHub treats `CASE-x` and `case-x` as two groups. The first run, p-conc (https://github.com/sankalphs/lci-difftest/actions/runs/47665845393), shows the same thing with `P-CC-...` and `p-cc-...`: `cc_kick` ran from 15:16:25 to 15:16:29 while `cc_long` ran from 15:16:00 to 15:17:34, and `cc_long` passed.
- Actual (lci, both OSes): `long_same=cancelled`, `long_case=cancelled` (`cancelled:concurrency`).
- Waiting case (no `cancel-in-progress`), `fixtures/p-min-conc-wait`: `long` has group `WAIT-<os>` and sleeps 60 s. `kick` has group `wait-<os>` and needs a 15 s `start` job.
  GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/47666956736) ran `kick` from 15:27:08 to 15:27:11, while `long` ran from 15:26:47 to 15:27:50: it did not wait.
  lci (`lci trace --json`) started `kick` at 60.4 s, after `long` ended: it waited. The harness shows MATCH, because only the timing differs.
- The waiting case has no same-case control in my fixtures. Related evidence: `findings/e.md` line 169 says that for `e-conc` (same-case job groups) GitHub cancels a pending job (`jb`), so same-case groups do interact there. The cancel case above (`long_same=cancelled`) is the direct control.
- Scope tested: job-level `concurrency:` in one workflow run, with and without `cancel-in-progress`. Workflow-level groups and groups shared by two runs were not tested.
- Note: the GitHub docs (https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency) say "The concurrency group name is case insensitive. For example, `prod` and `Prod` will be treated as the same concurrency group." Three GitHub runs (above) show the opposite for job groups in one run. ADR 0113 follows the docs.
- Likely cause: `internal/runner/concurrency.go:57-61` (`groupName`) makes the group lower case "as GitHub compares it" (ADR 0113: "Group names are compared without case, as GitHub does").
- Duplicates: none. Close: Sathvikar01/lci#59 "Enforce workflow and job concurrency groups in local runs" (the feature that added the lowercasing).

## 3. Job `timeout-minutes: 0` fails the job; GitHub runs the job

- OS: both
- Minimal workflow (`fixtures/p-min-tmo0`; `fixtures/p-more` job `tmo0` uses `${{ fromJSON('0') }}`):

```yaml
on: push
jobs:
  lit0:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    timeout-minutes: 0
    steps:
      - shell: bash
        run: echo "DIFF::lit0_ran=1"
  expr0:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    timeout-minutes: ${{ matrix.os == 'none' && 5 || 0 }}
    steps:
      - shell: bash
        run: echo "DIFF::expr0_ran=1"
```

- Reproduce: `python harness/difftest.py all p-min-tmo0` (literal `timeout-minutes: 0` and an expression that gives 0).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47666636024 and https://github.com/sankalphs/lci-difftest/actions/runs/47666407577): the jobs pass and their steps run (`lit0_ran=1`, `expr0_ran=1`, `tmo0_ran=1`).
- Actual (lci, both OSes): job `failure` with no steps: `job timeout-minutes: "0" is not a positive number of minutes`.
- Likely cause: `internal/runner/control.go:68-69` (`minutes`): `m <= 0` is an error. For steps, `stepMinutes` (line 77) already treats 0 or less as no timeout. A step with `timeout-minutes: 0` matched GitHub.
- Duplicates: close to #83 (fractional job `timeout-minutes`, "0.4 = no 24 s limit"). #83 is about truncation; this one is the error for a plain 0.

## Not bugs / matched (for the orchestrator)

- `strategy.max-parallel != ''`: GitHub true, lci false (p-env `J_TOTAL`): known #34.
- p-jobs `tmo_str` "only in lci": `timeout-minutes: ${{ needs.src.outputs.tmo }}` (string `"1"`). GitHub fails the job before it starts, so the jobs API lists no job. lci fails it with `the expression gives the string "1", not a number`. Both report `needs.tmo_str.result=failure`. Harness artifact (see Sathvikar01/lci#685).
- p-legs Windows: the harness got an empty GitHub log for `use_legs_win` (job 146133771709). The log from `gh run view --log` has the same values as lci (`x=slow`, `y=fast`, `only_bad=bad`, `part=slow`, `status=success`, CRLF kept as `l1\r\nl2`). Match.
- p-more2 (second run 47666631646): step `if: ${{ false }} && true`, `if: ${{ 'false' }}`, `if: "'false'"` and job `if: ${{ false }} || false` match.
- `if: ${{ 'x' }}`: GitHub rejects the file with `Unrecognized named-value: 'x'` (run 47666412111), and lci does too. GitHub evaluates the `${{ }}` result again as an expression, and lci does the same. Job `if: ${{ 'false' }}` and `if: '  ${{ false }}  '`: skipped on both.
- p-jobs Windows gap `version:actions/setup-java failure:version-mismatch`: the host JDK is not 21 (environment, ADR 0041/0073).
- p-jobs first run: `red` passed on GitHub too (the Java planted test did not fail). Fixed to `lcm(0, 0)` (division by zero); the second run (47666961416) fails `red` on GitHub and lci.
- Matched values, read from the marker dumps (not only "no diff"):
  - Matrix-leg outputs (p-legs second run 47666951131, legs `[slow, fast, none, bad]`, lci `--parallel 4`): `x=slow` (the last leg to finish wins even when it is first in matrix order), `y=fast` (the empty value of `slow` does not override), `only_bad=bad` (a failed leg keeps its outputs), `status=success`. A pwsh `Add-Content` heredoc keeps CRLF on Windows (`l1

l2`) and gives LF on Linux.
  - `use_unit`: multi-line `'line1
line2

line4'`, `a::b::c`, `::warning::not-a-command` (no annotation), `a=b=c`, `'  padded  '`, heredoc trailing newline `'x
'`, unicode, `Mixed` read as `mixed`, `dup=second` (last write wins), `env.GE_VAR` from `GITHUB_ENV` in an output, `${{ 1.50 }}` gives `1.5`, `toJSON` pretty-printed. Empty outputs (`empty`, `litempty`) are not keys of `needs.unit.outputs`.
  - `use_red`: a failed job keeps its outputs (`before`, `always`, `partial` set before the failing command). An output from a step that did not run is empty. A skipped job has `result=skipped` and outputs `{}`.
  - Indirect `needs` (`Third`): `needs.first-Job` is empty (result and outputs). Job ids with `-`, `_` and upper case work in any case and with `needs['id']`.
  - p-env `env`: workflow < job < `GITHUB_ENV` < step `env:`. Step `env:` siblings are not visible to `${{ env.X }}` (`S_B=-b`). `${{ env.X }}` reads the `GITHUB_ENV` value. A step `env:` cannot override `GITHUB_JOB`, `RUNNER_OS`, `RUNNER_ARCH`, `GITHUB_ACTIONS` or `GITHUB_REF_NAME` (the runner value wins), but it can override `CI`. `GITHUB_ENV` sets `CI=ge` but cannot override `GITHUB_EVENT_NAME` in the process env. `${{ env.CI }}`/`${{ env.GITHUB_JOB }}` give `ge`. `NODE_OPTIONS` in `GITHUB_ENV` is dropped silently (step success, variable unset). Step `env: ~` and `''` give empty, `1.0` gives `1`, `${{ 1.0 }}` gives `1`, `${{ null }}` gives empty. `github.job` in workflow `env` is the current job id.
  - p-env `objenv`: an object in a step `env:` fails the step on both.
- p-env duplicate marker keys (`CI`, `GITHUB_JOB`, `RUNNER_OS`, `GITHUB_ACTIONS`, `W_SHARED`, `J_SHARED` are printed in two steps; the harness keeps the last one). All occurrences were compared in order from the GitHub logs and `lci logs env --leg N --step S --tail 0`: Linux 12 of 12 equal, Windows 8 of 8 equal for the first occurrences (the rest equal by harness markers).
- p-jobs `dotnet` (Linux only): the job fails before its first marker on GitHub and in WSL lci, so no values were compared. Not reduced.
- Area items left out, because earlier fixtures cover them: masked output values (`j-job-mask`), env key case `Path`/`PATH`, `foo`/`FOO` (`d-envcase`), YAML scalar types in `env:` (`d-yamlenv`), job `env` that reads workflow `env` (ruled out in `findings/e.md`).
- Also matched: `environment:` name/url expressions, `permissions:` (no effect on results), `needs:` as string or list, job `if:` bare / `${{ }}` / `"!failure()"`, step `timeout-minutes` from an expression, `run-name` with expressions (no effect).

## Fixtures run

| fixture | windows | linux |
| --- | --- | --- |
| p-outputs | 1 diff (finding 1) | 1 diff (finding 1) |
| p-env | 1 diff (#34) | 1 diff (#34) |
| p-jobs (2 runs) | 1 diff (harness artifact, tmo_str) | 1 diff (same) |
| p-conc | diffs (finding 2) | diffs (finding 2) |
| p-legs (run 1, legs in finish order) | harness log gap; values MATCH | MATCH |
| p-legs (run 2, slow first) | MATCH | MATCH |
| p-min-conc-wait | MATCH by markers; timing differs (finding 2) | same |
| p-min-conc-case | diffs (finding 2) | diffs (finding 2) |
| p-min-outerr | diffs (finding 1) | diffs (finding 1) |
| p-more | diffs (finding 3) | diffs (finding 3) |
| p-more2 | MATCH (2nd run; 1st: GitHub and lci both reject `${{ 'x' }}`) | MATCH |
| p-min-tmo0 | diffs (finding 3) | diffs (finding 3) |
