# XW: step-level differential fuzz (step status, outcome/conclusion, job.status, post steps)

lci version: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9).

Method: `findings/xw_gen.py <fx> <seed> <files> <jobs>` writes seeded random jobs (one case per job,
`runs-on: ubuntu-latest`, several jobs per workflow file). Each job: `s0` checkout, `s1` setup, 4-10 random
steps (pass / `exit 1` / step `continue-on-error` literal or expression / local composite with random inner
steps / local node action with `post-if` always(), failure(), success(), `runner.os == 'Linux'`,
`job.status == 'failure'`, default, or `pre` / checkout / cache), random `if:` from status functions,
`steps.<prev>.outcome|conclusion`, `job.status` and mixes, then `end` (`if: always()`). Markers:
`DIFF::<case>.<step>=ran|<job.status>|<toJSON(steps)>`, composite inner steps the same, node posts
`DIFF::<case>.<step>.post=post|<job.status>|<post order so far>`. Hand cases: `findings/xw_hand.py`.
Run and compare: `findings/xw_tool.py` (like xk_tool; per workflow file, `--os-policy all`; compares markers
with JSON sorted, job conclusions, run conclusion vs exit code, and the step list incl. posts).

## 1. A step or job `if:` that lci can evaluate at plan time and that fails (`fromJSON('x') == 1`) stops the whole run; GitHub fails only that step (step `if:`) or skips the job (job `if:`)

- OS: both.
- Fixtures: `xw-min-iferr` (step), `xw-min-iferrjob` (job). Found with `xw-hand` h1.

```yaml
# xw-min-iferr/.github/workflows/a.yml
on: push
jobs:
  e:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: echo "DIFF::e_first=ran"
      - if: fromJSON('x') == 1
        run: echo "DIFF::e_bad=ran"
      - run: echo "DIFF::e_next=ran"
      - if: always()
        run: echo "DIFF::e_always=ran"
  ok:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::ok=ran"
        shell: bash

# xw-min-iferrjob/.github/workflows/b.yml
on: push
jobs:
  je:
    if: fromJSON('x') == 1
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::je=ran"
  ok2:   # same matrix job as ok above
```

- Reproduce: `python harness/difftest.py all xw-min-iferr xw-min-iferrjob`.
- Expected (GitHub):
  - step `if:` (https://github.com/sankalphs/lci-difftest/actions/runs/47772067427): `e_first` runs; the step
    with the bad `if:` is `failure` (annotation `The template is not valid. Newtonsoft.Json.JsonReaderException:
    Unexpected character encountered while parsing value: x ...`); `e_next` skipped; `e_always` runs; job `e`
    failure; job `ok` runs and passes; run `failure`.
  - job `if:` (https://github.com/sankalphs/lci-difftest/actions/runs/47772073538): job `je` is `skipped`, `ok2`
    passes, run `success`.
- Actual (lci, Windows and WSL): no job runs. Exit 2, `config.expression_invalid`:
  `.github/workflows/a.yml:10: job e: step 2: if: expression "fromJSON('x') == 1": Invalid JSON: invalid character 'x' ...`
  (job case: `b.yml:4: job je: if: ...`). The same `if:` with a run-time value (`fromJSON(steps.s1.outcome) == 1`,
  `xw-hand` h1 `iferr`) is evaluated when the step runs and matches GitHub (step failure, later steps follow
  `failure()`).
- Impact: a step-level error turns into "the workflow is invalid": the other jobs and workflows do not run, and
  for the job case GitHub is green (job skipped) while lci exits 2. `lci push` refuses a commit whose GitHub CI is green.
- Likely cause: `internal/planner/if.go:34-36` (`evalIfWith` returns the evaluation error of a plan-time `if:`);
  `internal/planner/steps.go:85-86` and `internal/planner/plan.go:695-696` turn it into a plan error.
- ADR: 0024 says the planner reports an `*expr.Error` as `config.expression_invalid`; 0026 says a plan-time `if:` that
  reads no run-time context is decided at plan time. But 0035 says "An `if:` that cannot be evaluated fails the step
  or the job". So: documented plan-time behavior, but it conflicts with 0035 and with GitHub (step fails; job skipped). Fix idea:
  on an evaluation (not parse) error, defer the `if:` to run time for a step (the step then fails), and skip the
  job for a job `if:` as GitHub does.
- Duplicate check: no match on sankalphs/lci (`if fromJSON`, `expression error refuses run`, `job if error skipped`,
  `if evaluation error`, `Invalid JSON if`) or Sathvikar01/lci. Close: #214 (parse errors such as
  `format('{0}', 1,)` refused at load; GitHub fails only that step) - same effect, but there the text does not
  parse; here it parses and fails only when the planner evaluates it. #135 / #49 (whole run stops) are other causes.
- Not tested: a job `if:` whose error depends on run-time values (`fromJSON(needs.a.outputs.none)`); close closed
  match Sathvikar01#298 ("A deferred job condition error reports exit code zero and an empty hint").
- Worth an issue: yes (medium; the job-level case is a false red for a green GitHub run).

## 2. Post steps of node actions: (a) `with:` / `env:` get a stale `job.status` when the failing step is the last main step; (b) inside a composite, `with:` / `env:` are not evaluated again at all

- OS: both.
- Fixture: `xw-min-comppost` (found in `xw-fuzz1` f1j5, f5j5, f6j2, f7j4 and `xw-fuzz2` f0j3, f2j3: node action
  inside a composite, `status: ${{ job.status }}`).

```yaml
# .github/actions/n/action.yml: runs: {using: node20, main: main.js, post: post.js}
#   inputs tag, status, later; main.js and post.js print
#   DIFF::<tag>.<main|post>=<INPUT_STATUS>|<INPUT_LATER>|<XW_ENV>
# .github/actions/cp/action.yml (composite):
#   - id: nn
#     uses: ./.github/actions/n
#     env: {XW_ENV: "${{ job.status }}"}
#     with: {tag: inner, status: "${{ job.status }}", later: "${{ steps.after.outputs.v }}"}
#   - id: after
#     shell: bash
#     run: echo "v=late" >> "$GITHUB_OUTPUT"
on: push
jobs:
  red:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/cp
      - id: top
        uses: ./.github/actions/n
        env: {XW_ENV: "${{ job.status }}"}
        with: {tag: top, status: "${{ job.status }}", later: "${{ steps.late.outputs.v }}"}
      - id: late
        shell: bash
        run: echo "v=late" >> "$GITHUB_OUTPUT"
      - shell: bash
        run: exit 1          # the last main step fails
  green:                     # same, without top/late/exit 1
```

- Reproduce: `python harness/difftest.py all xw-min-comppost`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47773195744): the runner evaluates
  `with:` and `env:` again for each post, with the contexts at post time, also for a node action inside a
  composite (there `steps` are the composite's steps):
  `top.post=failure|late|failure`, `inner.post=failure|late|failure` (job `red`), `inner.post=success|late|success`
  (job `green`).
- Actual (lci, Windows and WSL):
  - (a) `top.post=success|late|success`: `later` is evaluated again, but `job.status` is still `success`.
    With a step after the failure (`if: always()` or a skipped step), the post gets `failure` (local check;
    all 66 top-level post markers in `xw-fuzz1`/`xw-fuzz2` matched, because every fuzz job ends with an `always()` step).
  - (b) `inner.post=success||success` in both jobs: the post of a node action inside a composite keeps the values of
    its main step (`later` empty, `job.status` of main time).
  - `post-if` itself reads the right `job.status` (fuzz: `n-fail`/`n-succ`/`n-js` posts run or skip as on GitHub).
- Impact: an action that reports the job result from its post (`status: ${{ job.status }}` input, a notifier, a
  cleanup that reads `steps.*`) gets `success` for a failed job when the failure is in the last step, and always the
  main-time values when it is used inside a composite action.
- Likely cause: (a) `internal/runner/action.go:589` (`runStage`): the re-evaluation (`stepEnvAs`, then
  `actionInputs(p.act, p.step, stepCtx, ...)` at action.go:639) uses `lr.ctx`, whose `JobStatus` is set only when a step
  starts (`internal/runner/step.go:48`); `status := lr.status()` (action.go:584) goes only into the post-if context
  (action.go:616). (b) The re-evaluation runs only for `p.scope == nil && lr.frame == nil` (action.go:588), so posts of
  actions inside a composite never get it. ADR 0043 still says the post "gets the same inputs" (written before
  Sathvikar01#827); for (b) that text is the documented behavior, and GitHub differs.
  The two parts can be filed separately: (a) is a plain bug, (b) a design gap. Fix idea: set the context's `JobStatus` to `status` before
  `stepEnvAs`, and re-evaluate nested posts with `p.scope` (the composite contexts).
- Duplicate check: no match on sankalphs/lci (`post job.status`, `post inputs re-evaluated`, `post with: evaluated`,
  `composite post inputs`, `post in:title`: #198-#200 are pre/order/step names). Sathvikar01#827 (closed) "Node post
  hooks use inputs and step environment evaluated before the main action" added the re-evaluation; this is an
  incomplete fix (stale job.status, composites not covered). Sathvikar01#557/#191 (post-if scope) are different.
- Nested composites (`xw-fuzz3` f3j4, f4j5, f7j6: runs https://github.com/sankalphs/lci-difftest/actions/runs/47773297103,
  .../47773297077, .../47773297139; `xw-win` f0j1 on windows-latest: .../47773611996): for a node action two composites deep, with `tag: ${{ inputs.tag }}.i2` in the inner
  composite, GitHub's post gets `f7j6.s6.i2` (the OUTER composite's `inputs.tag`), main got `f7j6.s6.i1.i2`; lci keeps
  `f7j6.s6.i1.i2`. GitHub re-evaluates nested posts with the outermost composite's `inputs`; a fix that copies GitHub
  must take that scope, not the inner one.
- Worth an issue: yes (medium).

## 3. An `if:` that fails to evaluate inside a composite action fails only that inner step; GitHub stops the composite (later inner steps, also `if: always()`, do not run)

- OS: both.
- Fixture: `xw-min-comperr` (found in `xw-hand` h3 `cerr`, `cerrcoe`).

```yaml
# .github/actions/ce/action.yml
runs:
  using: composite
  steps:
    - {shell: bash, run: 'echo "DIFF::i0=ran"'}
    - if: fromJSON('x') == 1
      shell: bash
      run: echo "DIFF::i1=ran"
    - {shell: bash, run: 'echo "DIFF::i2=ran"'}
    - if: always()
      shell: bash
      run: echo "DIFF::i3_always=ran"
    - if: failure()
      shell: bash
      run: echo "DIFF::i4_failure=ran"
# .github/workflows/a.yml
on: push
jobs:
  e:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/ce
      - if: always()
        shell: bash
        run: echo "DIFF::after=ran"
```

- Reproduce: `python harness/difftest.py all xw-min-comperr`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47773203573): `i0` runs, the `if:` error
  fails the composite step, and no later inner step runs (`i3_always`, `i4_failure` absent). `after` runs; job failure.
  `xw-hand` (https://github.com/sankalphs/lci-difftest/actions/runs/47772049907): the same with `continue-on-error: true`
  on the composite step (`cerrcoe`): outcome failure, conclusion success, `i3` (`always()`) does not run.
- Actual (lci, Windows and WSL): the failing inner step is marked failed and the composite goes on: `i3_always=ran`,
  `i4_failure=ran`. Step and job conclusions match.
  At job level lci matches GitHub (the bad step fails, later `always()`/`failure()` steps run; `xw-hand` h1 `iferr`).
- Impact: low; cleanup or `failure()` steps of a composite run in lci but not on GitHub after an `if:` error.
- Likely cause: `internal/runner/step.go:78-81` sets the step failed and returns; the composite step loop in
  `internal/runner/action.go` (composite runner, around the `cc`/`sc` contexts at action.go:259-300) treats it like an
  ordinary failed step. On GitHub an `if:` evaluation error inside a composite ends the composite.
  ADR 0035 ("an `if:` that cannot be evaluated fails the step") and 0043 (composite steps run through the job-step code)
  describe lci's behavior; no ADR covers the composite stop.
- Duplicate check: no match (`composite if error`, `if evaluation error`, `fromJSON if step`); #217 (composite
  job.status after timeout) is different.
- Worth an issue: low.

## 4. `continue-on-error: ${{ steps.<id>... }}` on a step that uses a composite action reads the job's steps; GitHub reads the composite's inner steps (false green)

- OS: both.
- Fixture: `xw-min-compcoe` (found in `xw-fuzz3` f5j5, run https://github.com/sankalphs/lci-difftest/actions/runs/47773297109:
  job failure on GitHub, success in lci).

```yaml
# .github/actions/cf:  composite, one step: exit 1
# .github/actions/cfi: composite, inner step `id: s1` (passes), then exit 1
# .github/actions/nf:  node20 action, process.exitCode = 1
on: push
env: {XW: '1'}
jobs:
  c:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        case: [comp_steps, comp_inner_steps, comp_true, comp_env, comp_job, node_steps, run_steps]
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - id: s1
        run: echo s1 passes
      - if: matrix.case == 'comp_steps'
        continue-on-error: ${{ steps.s1.conclusion == 'success' }}
        uses: ./.github/actions/cf
      - if: matrix.case == 'comp_inner_steps'
        continue-on-error: ${{ steps.s1.conclusion == 'success' }}
        uses: ./.github/actions/cfi
      # comp_true: ${{ true }}; comp_env: ${{ env.XW == '1' }}; comp_job: ${{ job.status == 'success' }} (all on cf)
      # node_steps: the steps.s1 expression on nf; run_steps: the same on `run: exit 1`
      - if: always()
        env: {S: "${{ toJSON(steps) }}"}
        run: echo "DIFF::${{ matrix.case }}=${{ job.status }}|..."
```

- Reproduce: `python harness/difftest.py all xw-min-compcoe`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47773998278): `comp_steps` legs fail
  (`t` outcome failure, conclusion failure, job.status failure): the expression is evaluated in the composite's
  scope, where `steps.s1` does not exist. `comp_inner_steps` passes (the composite's own inner step `s1` succeeded).
  `comp_true`, `comp_env`, `comp_job`, `node_steps`, `run_steps` pass (continue-on-error true).
- Actual (lci, Windows and WSL): `comp_steps` passes (conclusion success, reason `failure:continue-on-error`), lci
  exit 0. All other cases match.
- Impact: a false green. `continue-on-error: ${{ steps.check.outputs.optional == 'true' }}` (or any `steps.*`) on a
  `uses:` of a composite action tolerates the failure in lci and fails the job on GitHub.
- Likely cause: `internal/runner/step.go:162` evaluates `boolValue(s.ContinueOnError, &c)` with the calling step's
  context `c`. For a composite step GitHub evaluates it after the composite ran, with the composite's step scope
  (its `steps`; `env`, `job` read the same). Fix: for a `uses:` of a composite, evaluate it with the composite's final
  scope (the frame's `steps`). ADR 0043: "`continue-on-error` of the composite step applies as for any step" (scope not
  stated); no ADR covers it.
- Duplicate check: no match on sankalphs/lci (`continue-on-error composite`, `continue-on-error steps context`,
  `composite continue-on-error expression`). Sathvikar01#557/#625/#131 (closed) are post / env-case / GITHUB_ENV
  issues of continue-on-error, not the steps scope.
- Worth an issue: yes (false green; GitHub's scope is surprising, but lci should match it or warn).

## Low notes (not reduced to an own finding)

- A node action whose `with:` fails to evaluate (`fail: ${{ fromJSON('x') }}`, `xw-hand` h2 `witherr`/`witherrcoe`,
  run https://github.com/sankalphs/lci-difftest/actions/runs/47772049852): GitHub still lists a `Post s1` step, which
  evaluates `with:` again and fails with the same error (conclusion failure; success under `continue-on-error`); the
  post script does not run. lci lists no post step. Job and step conclusions match. Step list only; not worth an issue.

## Known issues seen again (not reported)

- #200: posts of node actions inside a composite are separate `Post Run ./.github/actions/n-alw` steps (all fuzz
  fixtures; the compare drops composite posts).
- checkout shim has no post step (`Post s0` / `Post Run actions/checkout@v4` only on GitHub): design (ADR 0040).

## Ruled out (differences, not reported)

- `runner.os == 'Linux'` post-if (`n-lin`) on the Windows host: lci runs ubuntu-latest jobs with
  `--os-policy all` on Windows, so `runner.os` is `Windows` and those posts skip (all Windows-only diffs in
  xw-fuzz1/2/3 are this). Environment.
- `if: ${{ 'false' }}` / `${{ '0' }}` / `${{ 'null' }}` skip, `${{ 'failure()' }}` / `${{ 'always()' }}` act as the
  calls, `${{ 'yes' }}` is refused: lci unwraps a lone string literal (`internal/workflow/load.go:1751`
  `unwrapIfLiterals`) and GitHub does the same (`xw-min-ifstr` run https://github.com/sankalphs/lci-difftest/actions/runs/47772054993
  MATCH both hosts; `xw-min-ifword` run https://github.com/sankalphs/lci-difftest/actions/runs/47772060543: GitHub refuses
  the file, lci `Unrecognized named-value: 'yes'`). Not a bug.
- GitHub API job/step `conclusion` of a continue-on-error step is `success`; lci's step `status` is the outcome.
  The compare uses lci's `conclusion`.

## Checked and matching (no finding)

Random cases (192 jobs, 3 seeds, ~1500 steps), on both hosts unless noted above:
- `steps.*.outcome` / `conclusion` for run, node, composite, checkout, cache steps; continue-on-error `true`,
  `${{ true }}`, `${{ false }}`, `${{ fromJSON('true') }}`, `${{ job.status == 'success' }}`, `${{ steps.<prev>... }}` on
  run and node steps; job-level `continue-on-error: true` (fuzz3).
- `if:` with none, `always()`, `success()`, `failure()`, `cancelled()`, `!cancelled()`, `steps.<prev>.outcome|conclusion`,
  `job.status`, `${{ failure() }}`, `steps.<prev>.outputs.v != ''`, and `&&`/`||` mixes (implicit `success()`).
- `job.status` seen by each step and inside composites (inner `failure()`, `success()`, `always()`, `job.status`
  after an outer failure / an outer continue-on-error failure / an inner failure / an inner continue-on-error failure:
  `xw-hand` h3 `cstat*`); composite outputs after an inner failure, with and without continue-on-error on the
  composite step (`coutcoe`, `coutfail`: `o0`/`o1` kept, `o2` "" , `oc`/`oo` failure, `o2c` skipped).
- Post steps: order of node-action, cache and composite-inner posts (reverse main-step order; no pre hook ran, since
  GitHub runs no `pre` of a local action), `post-if` default,
  `always()`, `failure()`, `success()`, `job.status == 'failure'` (no implicit success()), failing posts (`postfail`)
  and later `success()` posts; `job.status` in top-level posts when a step runs after the last failure; `pre` of a
  local action not run (GitHub warns); cache post skipped/run.
- Errors: run-time `if:` error at job level (step fails, `always()`/`failure()` later steps run; `iferr`, `iferr2`
  with continue-on-error: still failure, `iferr3`); `continue-on-error: ${{ fromJSON('x') }}` on a failing step
  (failure) / passing step (success) / skipped step; step `env:` error (step fails); `with:` error on a node action;
  `post-if: fromJSON('x')` (post fails, job failure); `timeout-minutes: ${{ fromJSON('x') }}` (step runs, success).
- Non-boolean `if:` values: `${{ 0 }}`, `steps.s1.outputs.none`, `${{ fromJSON('[]') }}`, `${{ fromJSON('{}') }}`,
  `${{ null }}`, `${{ fromJSON('0.0') }}`, `${{ false }} && false` (template text: truthy), `${{ true }} && false`,
  `'false'`, `success() && 0`, `always() && ''`; after a failure `${{ true }}`, `${{ success() || true }}`,
  `${{ always() }} && false`.
- windows-latest (`xw-win`, Git bash steps, node actions, nested composites, run https://github.com/sankalphs/lci-difftest/actions/runs/47773611996):
  only finding 2 (`f0j3.s3.i1.post` job.status, nested inputs) and #200.
- Step name expression that fails: not run again; covered by #204 (`xa-min-stepname`: steps run the same).
- Not tested: `cancelled()` with a real cancel (timeouts are #215/#216/#217).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xw-fuzz1 (64 jobs) | finding 2 (4 composite posts), n-lin env, #200, checkout post | finding 2, #200, checkout post |
| xw-fuzz2 (64 jobs) | finding 2 (2), n-lin env, #200, checkout post | same without n-lin |
| xw-fuzz3 (64 jobs, nested composites) | finding 4 (f5j5), finding 2 (nested inputs), n-lin env, #200 | same without n-lin |
| xw-hand (23 jobs) | finding 3 (cerr, cerrcoe), low note (witherr post), checkout post | same |
| xw-win (8 jobs, windows-latest) | finding 2 (f0j3, f0j1 nested), #200, checkout post | - (Windows only) |
| xw-min-iferr | finding 1 | finding 1 |
| xw-min-iferrjob | finding 1 | finding 1 |
| xw-min-ifstr | MATCH | MATCH |
| xw-min-ifword | MATCH (both refuse the file) | MATCH |
| xw-min-comppost | finding 2 | finding 2 |
| xw-min-comperr | finding 3 | finding 3 |
| xw-min-compcoe | finding 4 (other markers equal after JSON key sort) | finding 4 |

Tools: `findings/xw_gen.py`, `findings/xw_hand.py`, `findings/xw_tool.py` (reports in `out/<fx>/xw-report.md`).
Seeds: xw-fuzz1 `xw_gen.py xw-fuzz1 101 8 8`, xw-fuzz2 `... 202 8 8`, xw-fuzz3 `XW_MODE=2 ... 303 8 8`, xw-win
`XW_MODE=2 ... xw-win 404 1 8` then `runs-on: ubuntu-latest` -> `windows-latest` (sed). xw_gen.py changed after fuzz1/fuzz2 were
published (inner composite nodes now pass `fail:`), so regenerating fuzz1/fuzz2 does not give the published branches:
use the published `fx/xw-fuzz1`, `fx/xw-fuzz2`. Local runs: `xw_tool.py local <fx> windows all`, `wsl <fx> all`;
xw-win: `local xw-win windows strict`.
