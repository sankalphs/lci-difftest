# XA findings: names (steps, jobs, calls, run-name), annotation limits, lci logs addressing

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04). Helper: `python findings/xa_cmp.py <fixture>`
lists GitHub job/step names (raw jobs API, no dict collapse, Post steps kept) next to lci `result.json` names and
`failures[]`. Annotations: `python findings/o_annot_cmp.py <fixture>`.

## 1. Default step names "Run <script>" keep the raw ${{ }} text; GitHub shows the evaluated script

- OS: both. Worth an issue (an agent reads `failures[].step_name` and sees text that GitHub never shows).
- Minimal workflow (`fixtures/xa-min-stepname-fail`):
  ```yaml
  on: push
  jobs:
    f:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - run: echo "DIFF::ok=1"
        - run: echo "check ${{ matrix.os }}"; exit 3
  ```
- Reproduce: `python harness/difftest.py all xa-min-stepname-fail`, then `python findings/xa_cmp.py xa-min-stepname-fail`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47730678578): step name
  `Run echo "check ubuntu-latest"; exit 3` (and `... windows-latest ...` on the Windows leg).
- Actual (lci, both hosts): step name and `failures[0].step_name` = `Run echo "check ${{ matrix.os }}"; exit 3`.
  Same in `lci logs` step lists. Also seen in `xa-names` (run 47729839621: `Run echo "DIFF::s_dflt=${{ matrix.os }}" ${{ env.J }}`
  where GitHub shows `... =ubuntu-latest" jv`) and in called workflows (run 47729839462: lci
  `Run echo "DIFF::inner_${{ inputs.x }}=1"`, GitHub `Run echo "DIFF::inner_hi=1"`).
- Likely cause: `internal/workflow/types.go:234` `DisplayName` builds `"Run " + s.Run` from the raw script;
  `internal/runner/step.go:65` evaluates only `s.Name` (explicit `name:`), so a default name is never interpolated.
  `planner/steps.go:71` has the same `s.Name != ""` gate.
- Duplicates: none found (`step name expression`, `default step name`, `display name` on sankalphs/lci and
  Sathvikar01/lci). Related, different: Sathvikar01#192 (composite log groups, explicit names; closed).
  ZY noted it in zy.md "Ruled out" without a check.

## 2. (low) Step name edge cases: empty or failing name expression, trailing spaces, job.status

- OS: both. Low (display only; the step runs the same).
- Minimal workflow (`fixtures/xa-min-stepname`):
  ```yaml
  on: push
  jobs:
    s:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - run: echo "DIFF::dflt=${{ matrix.os }}"
        - name: ${{ '' }}
          run: echo "DIFF::empty=1"
        - name: bad ${{ fromJSON('{') }}
          run: echo "DIFF::bad=1"
        - name: "trail ${{ runner.os }}   "
          run: echo "DIFF::trail=1"
        - run: exit 3
        - name: after ${{ job.status }}
          if: always()
          run: echo "DIFF::after=1"
  ```
- Reproduce: `python harness/difftest.py all xa-min-stepname`, then `python findings/xa_cmp.py xa-min-stepname`
  (names) and `python findings/o_annot_cmp.py xa-min-stepname` (warning).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47730483471; also 47729839615, 47729839621):

  | step `name:` | GitHub name | lci name |
  |---|---|---|
  | `${{ '' }}` | `run` | `` (empty) |
  | `bad ${{ fromJSON('{') }}` | `run` + warning annotation `Encountered an error when evaluating display name ${{ format('bad {0}', fromJSON('{')) }}. The template is not valid. ...` | `bad ${{ fromJSON('{') }}`, no warning |
  | `"trail ${{ runner.os }}   "` | `trail Linux` (trimmed) | `trail Linux   ` |
  | `after ${{ job.status }}` (if: always(), after a failed step) | `after ` | `after failure` |

  Steps run and pass the same on both sides (markers match).
- Likely cause: `internal/runner/step.go:66` keeps the raw text when `InterpolateString` fails and has no empty
  fallback; `internal/workflow/types.go:247` `FormatStepName` trims only leading white space (`TrimLeft`).
- Duplicates: none found (`step name trailing`, `display name`). The missing warning fits #99 (runner-made annotations).
- Not tested: `Pre <name>` names. GitHub does not run `pre:` of a local action (warning "`pre` execution is not
  supported for local action"), and lci listed no Pre step either; remote actions with pre were out of scope (see zy.md).

## 3. (low) Job names over 100 characters: GitHub cuts them to 97 + "..."; lci keeps the full name

- OS: both. Low (display; harnesses or agents that match GitHub job names do not find the job).
- Minimal workflow (`fixtures/xa-min-longname`, V and N runs shortened here):
  ```yaml
  on: push
  jobs:
    ln:
      name: ${{ matrix.os }} NNNN...(113 N)...-end
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps: [{run: echo "DIFF::ln=1"}]
    lv:
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
          v: ['VVVV...(104 V)...-end']
      runs-on: ${{ matrix.os }}
      steps: [{run: exit 2}]
  ```
- Reproduce: `python harness/difftest.py all xa-min-longname` (report lists the names as only-GitHub/only-lci).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47730488675): `lv (ubuntu-latest, VVV...`
  is exactly 100 chars (97 + `...`; lci: 128/129 chars). In run 47729839462 a static 160-char `name:` and the
  147-char default name `vals (LLL...-end)` are also cut to 100. A `name:` with an expression (`ln`, 131/132 chars)
  is NOT cut on GitHub.
- Actual (lci, both hosts): the full names in `jobs[].legs[].name` and `failures[].leg_name`. The expression name matches.
- Likely cause: `internal/planner/matrix.go:428` `legName` (no 100-char cut for the default matrix name and the
  static `name:`).
- Duplicates: none found (`job name 100 characters`, `truncate job name`).

## 4. (low) Annotation caps: no 50-per-job cap, no 4096-char message cut

- OS: both. Low-medium: `result.json` shows more than GitHub, but `run --json` (what agents read) caps 50 per RUN,
  so one noisy job hides the annotations of other jobs; GitHub caps 50 per JOB and shows every job's own.
- Minimal workflow (`fixtures/xa-min-annot`):
  ```yaml
  on: push
  jobs:
    a:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - run: for i in $(seq 1 10); do echo "::error::s1-e$i"; echo "::warning::s1-w$i"; done
        - run: for i in $(seq 1 10); do echo "::error::s2-e$i"; echo "::warning::s2-w$i"; done
        - run: for i in $(seq 1 10); do echo "::error::s3-e$i"; echo "::warning::s3-w$i"; done
    m:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - run: |
            m=$(printf 'M%.0s' $(seq 1 5000))
            echo "::warning title=lm::${m}"
  ```
- Reproduce: `python harness/difftest.py all xa-min-annot`; `python findings/o_annot_cmp.py xa-min-annot`; then in the
  kept work dir (Windows and WSL): `lci run --json --os-policy strict --no-cache` and count `result.annotations` by job.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47730493960): job `a` has 50 annotations:
  the first 50 in output order; `s3-e6..s3-e10` and `s3-w6..s3-w10` are dropped (both legs). Job `m` has its warning,
  message cut to 4096 chars (both legs).
  In `xa-names` (run 47729839463) a job with 6 steps (140 kept by the step limit, notices included) has 50 on GitHub;
  a 70000-char `::error` message is cut to 4096. A 300-char title is kept on both sides.
- Actual (lci, both hosts): `result.json` has 60 for job `a` (140 in xa-names) and the full 5000/70000-char messages.
  `run --json` lists 32 annotations, all of job `a`, `annotations_omitted: 29`; job `m`'s warning is NOT listed
  (Windows and WSL the same). `run --json` caps at 50 per run (`MaxAnnotations`), not per job, and then drops the
  last ones for the output budget (ADR 0056, the 5000-char message counts in full). In xa-names `run --json`
  listed 0 annotations (`annotations_omitted: 215`).
- Likely cause: `internal/runner/annotation.go:60-66` (comment says "as on GitHub", but only the step limit is
  applied; `MaxAnnotations` = 50 is per run); `internal/cli/budget.go:37` `Shrink` drops annotations last to first.
- Duplicates: none found (`annotations per job`, `annotation 4096`, `annotation limit`). ZY saw the 50 cap (zy.md) and
  did not report it. The exit-code annotation does not take a slot when a step already has 10 errors (job `cap`
  matches: 10 on both sides).

## 5. (low) A job name: expression that fails at run time stops the whole lci run at load; GitHub fails only that job

- OS: both. Low-medium (both sides are red, but lci runs no other job or workflow).
- Minimal workflow (`fixtures/xa-min-jobname-expr`), `jx.yml`:
  ```yaml
  on: push
  jobs:
    j:
      name: j ${{ fromJSON('{') }}
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::j=1"}]
    ok:
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::ok=1"}]
  ```
  plus `other.yml` with one passing job.
- Reproduce: `python harness/difftest.py all xa-min-jobname-expr` (report: lci error, `jx.yml/ok` and
  `other.yml/other` only on GitHub).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47730499606 and 47730499546): job `ok`
  passes, job `j` is never created, the run is `failure` with the run annotation
  `Error when evaluating 'name' for job 'j'. .github/workflows/jx.yml (Line: 5, Col: 11): Error from function 'fromJSON': ...`.
  `other.yml` passes. On GitHub a matrix name `${{ fromJSON(matrix.v) }}` acts the same (xa-jn-bad, run
  47729849294: only `ok` runs). lci stopped at job `j` there, so its matrix variant was not reached.
- Actual (lci, both hosts): exit 2, `config.expression_invalid` `.github/workflows/jx.yml:4: job j: expression "fromJSON('{')": Invalid JSON`;
  no job runs, also not `ok` and not `other.yml`.
- Likely cause: `internal/planner/matrix.go:437` `legName` returns the interpolation error, and the plan stops.
- Duplicates: same class as #49 (one invalid file stops the run), #135 (matrix > 256), #165 (unknown shell):
  load-time refusal where GitHub fails one job. Probably a comment on #49 or #135, not a new issue.

## 6. (low) The caller job of a reusable workflow: failed job with a skipped "if-false" leg and a raw name

- OS: both (WSL ran the calls; on Windows they were skipped by strict os-policy, leg reason `skip:needs-skipped`).
- Workflow: `fixtures/xa-names/.github/workflows/jobnames.yml`, jobs `call`, `callnamed` (`name: CN ${{ github.event_name }}`),
  `callnest` (calls `mid.yml`, which calls `leaf.yml`); the called jobs `plain` / `leafj` fail.
- Reproduce: `python harness/difftest.py all xa-names`, then read `jobs[]` of the WSL `result.json` (or
  `python findings/xa_cmp.py xa-names`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47729839462): no job row for the caller;
  the called jobs are `CN push / inner there`, `CN push / plain`, `callnest / deep / leafj`.
- Actual (lci WSL, result.json): `jobnames.yml/callnamed` has `status: failure` but one leg
  `{"name": "CN ${{ github.event_name }}", "status": "skipped", "reason": "skip:if-false"}`; the same for `call`,
  `callnest`, `callnest/deep` (no `if:` in the file). `failures[]` lists `jobnames.yml/call` with `step 0` and a hint
  to read the called jobs (that part is clear). The called jobs' names are right (`CN push / plain`).
- Likely cause: the Result job of ExpandCalls (`internal/workflow/types.go:266` `Call.Result`) gets a skipped leg with
  the default reason (`internal/runner/runner.go:602` sets `ReasonIfFalse` for legs with no status); its name is the
  plan text (the run-time name evaluation at `runner.go:612` comes after that early return).
- Duplicates: none found (`caller job leg skipped`, `reusable caller name expression`). Related: #66 (call skipped by
  if: false still lists called jobs). Not reduced to a min fixture.

## Checked, matches GitHub

- Explicit step `name:` with matrix, workflow/job/step `env`, `github.*`, `runner.os`, `strategy.job-index`,
  `job.status` (normal step), earlier `steps.*.outputs`, later/self step outputs (empty), `inputs.x` on push (empty),
  multi-line value (cut at the line break), skipped step (`if: false`, evaluated name).
- Default names: leading blank lines and a comment first line (`Run # first comment`), a 300-char first line (not cut),
  `Run actions/checkout@v4`, `Run ./.github/actions/loc`, `Run ./.github/actions/nd`; `Post <evaluated name>` and
  `Post Run ./.github/actions/nd`. Local action `pre:` runs on neither side (GitHub warns "`pre` execution is not
  supported for local action", runner warning, #99 class).
- Job names: matrix key order with an include-only key (`mx (2, ubuntu-latest, x, y)`), commas and parentheses in
  values, `true`/`1.50`→`1.5`/`0x10`→`16`, `name:` with matrix and `strategy.job-index`, `name:` reading
  `needs.*.outputs`/`result` (success, failure with `if: always()`, skipped job keeps raw text on both),
  call names `call / inner hi`, `CN push / inner there` (named caller), nested `callnest / deep / leafj`,
  `callnest / midj (m1)`, two jobs both named `same` (lci failure uses the unique key `jobnames.yml/d2`).
- `name: j ${{ env.W }}` (env not allowed in a job name): both refuse the file (xa-jn-env, run 47729843895).
- Workflow `name` default for an unnamed file: not tested again; covered by Sathvikar01#480 and #297 (closed).
- `run-name`: GitHub run name/title `rn push fx/xa-names`; lci shows no run title (`workflow_runs` has path and
  numbers only). Not a bug.
- Commit status description (`internal/cli/github.go:177` `describe`, `:235` `describeJob`): counts only, no job or
  step names; per-job contexts use `<file>/<job-id>`. Not run (lci push/post are out of scope).
- `lci logs` (WSL work dir of xa-names only; on Windows the calls were skipped by os-policy): every job key works,
  incl. `jobnames.yml/call/plain`, `jobnames.yml/callnamed/plain`, `jobnames.yml/callnest/deep/leafj` (also without
  the file), `jobnames.yml/d2`, `--leg 1`/`--leg 3` after include, `--step 22`/`23` (Post steps); `--step 24` gives
  `usage.unknown_step` with the known list. Run without `--run` (last run). `lci logs s` (id in two workflows) gives `usage.ambiguous_job`. Display names
  (`jobnames.yml/CN push / plain`) and bare inner ids (`leafj`) are not keys (`usage.unknown_job`), as documented.

## Notes (not reported)

- Step numbers differ by design: GitHub counts `Set up job` as 1 and numbers posts from 42; lci starts at 1 with the
  first workflow step (`lci logs --step N` = GitHub step N+1 for main steps).
- lci masks an `add-mask` value in a step name (`mask *** ...`); GitHub's jobs API shows it clear. lci is safer.
- `Post Run actions/checkout@v4` exists only on GitHub (checkout shim has no post).
- `run --json` of xa-names (26 jobs, 11 failed) listed 1 failure (`failures_omitted: 10`) and 0 annotations: the
  output budget (ADR 0056). `result.json` lists 5 failures (`failures_omitted: 6`, `MaxFailures = 5`,
  `internal/runner/failures.go:14`): design.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| xa-names (also the source of finding 6) | 5 diffs (calls/needs names only in lci under strict skip; harness dict) + names/annotation diffs above | 8 diffs (long names, call caller jobs) + names/annotation diffs above |
| xa-jn-env | MATCH (both refuse) | MATCH (both refuse) |
| xa-jn-bad | lci refuses (finding 5) | lci refuses, `ok` only on GitHub (finding 5) |
| xa-min-stepname | MATCH (harness); names differ (finding 2) | MATCH (harness); names differ (finding 2) |
| xa-min-stepname-fail | MATCH (harness); names differ (finding 1) | MATCH (harness); names differ (finding 1) |
| xa-min-longname | 2 diffs (finding 3) | 2 diffs (finding 3) |
| xa-min-annot | MATCH (harness); annotations 60 vs 50, 4096 cut (finding 4) | same |
| xa-min-jobname-expr | lci refuses (finding 5) | lci refuses, 2 jobs only on GitHub (finding 5) |
