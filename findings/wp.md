# WP: status check functions and result propagation

lci 0.0.0-dev+5b2d0a9 (Windows host and WSL Ubuntu-26.04). Harness: `python harness/difftest.py all <fixture>`.
Prior coverage read first: findings/yx.md (#391-#393), xw.md (#297-#300), xk.md (#245/#246).

## 1. A composite step's `continue-on-error: true` does not cover the post step of a node action inside it: the failed post fails the job in lci; GitHub tolerates it (false red)

- OS: both (Windows host and WSL). lci 0.0.0-dev+5b2d0a9.
- Minimal fixture `wp-min-comppost` (found in `wp-post`, job `p_wrap`):

```yaml
# .github/actions/postfail: runs: {using: node24, main: main.js, post: post.js}   # post.js: process.exitCode = 3
# .github/actions/wrap:     runs: {using: composite, steps: [{uses: ./.github/actions/postfail, with: {tag: ...}},
#                                                           {shell: bash, run: echo after}]}
jobs:
  tolerated:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/wrap
        continue-on-error: true
  deploy:
    needs: tolerated
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::deploy=${{ needs.tolerated.result }}"
```

- Reproduce: `python harness/difftest.py all wp-min-comppost` (or clone `fx/wp-min-comppost`, `lci run --json --no-cache`).
- Expected (GitHub, `wp-post` run https://github.com/sankalphs/lci-difftest/actions/runs/48003401766 (workflow
  `postcoe.yml`, run conclusion `success`; lci run exit 1 = run-level false red), job
  https://github.com/sankalphs/lci-difftest/actions/runs/48003401766/job/147263704618): the inner post runs and
  fails (`##[end-action ...postfail...;outcome=failure;conclusion=failure]`), but the one step
  `Post Run ./.github/actions/wrap` has conclusion `success` and the job is `success` on ubuntu and windows.
  `needs.p_wrap.result=success`. Control without `continue-on-error` (`f_wrap`): post `failure`, job failure.
- Actual (lci, both hosts): step `Post Run ./.github/actions/postfail` failure, job `failure`, run exit 1,
  `needs.p_wrap.result=failure` (Linux `after` marker `success,success,success,success,failure,success`).
  The same node action used directly with `continue-on-error: true` (`p_true`), and inner
  `continue-on-error: true` on the node step inside the composite (`p_wrapcoe`), match GitHub (job success).
- Likely cause: `internal/runner/action.go:397` at 5b2d0a9 (`nodeAction`; `:411` at main f12488c8) registers the post
  with `coe: s.ContinueOnError` of the inner node step only; `postFailed` (`:700` at 5b2d0a9, `:758` at main) reads
  only `p.coe`. The `continue-on-error` of the enclosing composite step(s) is not carried into the post (the
  `lr.frame != nil` branch copies env and inputs only). GitHub runs the nested posts inside the composite's own
  post step (#200), which has the outer step's `continue-on-error`. Still present at main f12488c8 (code read).
  Not tested: the same for a remote action pre/post (`registerPrePost`, `:376` at 5b2d0a9).
- Severity: medium (false red; a composite action that wraps a caching/cleanup node action is common:
  `continue-on-error: true` on it does not make the job green).
- Duplicate check: #200 (low, step list of composite inner posts) is the related shape, not the result;
  Sathvikar01/lci#211 (closed) fixed the plain node-action case only (`p_true` matches now); Sathvikar01/lci#557
  (closed) is post-if/scope. Searches `post continue-on-error composite` on both repos: no other match.
- Confirmed on the minimal fixture `wp-min-comppost` (run https://github.com/sankalphs/lci-difftest/actions/runs/48003767371):
  GitHub `tolerated` success on ubuntu and windows, `deploy` runs with `needs.tolerated.result=success`, `control`
  failure. lci: `tolerated` failure on both hosts, `deploy` `skip:needs-failed` (Linux), `control` failure (match).

## Fixtures

| fixture | content | windows | linux |
|---|---|---|---|
| wp-step | 46 step `if:` forms after a failure and in a passing job; step continue-on-error from run-time values; skipped step outcome; composite inner continue-on-error | MATCH (composite exit-code noise) | MATCH (same) |
| wp-jobs | job graph: A fails, B skipped, C with always/failure/success/needs.result, unrelated failure, template ifs, coe job after failure | ubuntu-only: strict-skipped | MATCH (33 jobs) |
| wp-coeonly | run whose only failures are continue-on-error (job, matrix.experimental, step), all-skipped job | MATCH, exit 0 | MATCH, exit 0 (GitHub run success) |
| wp-fnplace | status functions where GitHub allows none (env, run, outputs, coe, timeout, names, runs-on, concurrency, matrix, args), one file each | all 16 refused = GitHub (startup failure each); lci stops the whole run (#49) | same |
| wp-post | node action post failure under step / composite / inner continue-on-error | finding 1 (+ fail-fast cancel timing, exit-code noise) | finding 1 (+ exit-code noise) |
| wp-coelit1 | literal quoted `'true'`/`'false'`/`"true"` step coe, `'true'` job coe (one file each) | refused at load = GitHub | same |
| wp-coelit2 | `${{ 'true' }}` step/job coe, unquoted `True`, composite inner coe `${{ inputs.coe }}` / `fromJSON(inputs.coe)` / `'true'` / `true` | MATCH (ubuntu jobs strict-skipped) | `${{ 'true' }}` files: GitHub refuses, lci runs (#293/#106); rest MATCH |
| wp-min-comppost | finding 1 minimal (run https://github.com/sankalphs/lci-difftest/actions/runs/48003767371) | finding 1 | finding 1 (+ `deploy` skipped:needs-failed) |
| wp-load | missing / invalid local actions (no shell, status fn in env/output, bad using, `Failure()` inner if) with and without coe | ubuntu-only: strict-skipped | MATCH (24 jobs) |
| wp-call1 / wp-call2 | coe on a uses: job; status functions around a failed / skipped / always() reusable call | call1 refused = GitHub; call2 only #36/#66 noise | call2: `cc-always.s` = #245 |

Windows coverage limit: ubuntu-only jobs are strict-skipped on the Windows host. Local per-file lci runs on Windows
(scratch repos, host os-policy) gave job results only (no markers) for: all 16 wp-fnplace files, the 11 coelit cases,
8 of 12 wp-load cases, the 4 call cases; these job results equal the Linux legs and GitHub. wp-jobs was not run on
Windows (Linux only).

## Comment candidates

- **#106** (step `continue-on-error: ${{ 'yes' }}` runs; GitHub refuses) / **#293** (literal expressions not
  type-checked at load): the step-level `'true'` form too. `continue-on-error: ${{ 'true' }}`
  on a step: GitHub refuses the file (wp-coelit2 `cl-s-expr-str.yml`, startup failure, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48003417689); lci runs it and treats the value as false (step fails). The job-level form
  (`cl-j-expr-str.yml`) is already in #293's table. #106 covers `${{ 'yes' }}`.
- **#245** (status functions stop at a reusable call): seen again in wp-call2 `cc-always`: `bad` fails, `call`
  (`if: always()`) passes, `s` (needs call, default if) runs in lci; GitHub skips it (run
  https://github.com/sankalphs/lci-difftest/actions/runs/48003793827). No new information.
- (not a candidate) #167 (closed, filed against 5b2d0a9): the same "Unknown Property run" text is given for a
  status function in a step `env:`/`continue-on-error:`/`timeout-minutes:`/`name:`/`working-directory:` and
  `if: success(1)` (wp-fnplace); expected with the tested build.

## Notes

- WSL started and ran every Linux leg. All lci runs used `--parallel 1` (difftest.json).
- Under the harness the Windows host skips ubuntu-only jobs (strict), so job-graph fixtures compare on Linux only;
  the status/result code is OS-independent.
- GitHub fact: a run-time string `'true'` (step output, composite input) does not enable step `continue-on-error`;
  the runner logs `The step failed and an error occurred when attempting to determine whether to continue on
  error.` and `Unexpected value 'true'`. Use `fromJSON(...)` or a comparison. lci gives the same result.
- GitHub fact: `continue-on-error` of a step covers its post step (and, for a composite step, the posts of node
  actions inside it, finding 1).

- lci refuses all 16 wp-fnplace files at load on Windows (`config.workflow_invalid`: `Unknown Function Call`,
  `Too many parameters`; the step-level cases give the confusing `Unknown Property run`).

## Checked and matching

Round 1 (`findings/out_wp_1.log`), lci = GitHub on both hosts unless noted. Windows legs of ubuntu-only jobs are
`skip:os-mismatch` under the harness (strict), so job-graph cases are compared on Linux only (OS-independent code).

- `wp-step` steps.yml (runs https://github.com/sankalphs/lci-difftest/actions/runs/48002565004 and .../48002564509),
  46 `if:` forms after a failed step (`red`) and in a passing job (`green`), ubuntu + windows legs. GitHub facts:
  - After a failure, run: `failure() || true`, `!success()`, `always() && steps.t.outcome == 'failure'`,
    `${{ failure() }} || false`, `!cancelled() && failure()`, `cancelled() || failure()`, `success() == false`,
    `failure() == true`, `!!failure()`, `(failure())`, `format('{0}', failure()) == 'true'`,
    `contains(toJSON(always()), 'true')`, `failure() && 'a' || 'b'`, `Failure()`, `ALWAYS() && ...`,
    `always() && !success()`, `failure() != false`, `success() || ...`, `!cancelled()`, `${{ always() }} && false`,
    `failure() > 0`, `failure() == 1`, `success() < 1`, `${{ success() }} || true`, `toJSON(success()) == 'false'`,
    `failure() && steps.nosuch.outcome == null`, block scalars `|` / `>-`, `"  failure()  "`, `${{ always() }}`,
    `${{ failure() }}`, `always() || fromJSON('x')`.
  - After a failure, skipped: `success() && false`, `!failure()`, `${{ false }} || failure()` (template: no status
    call in the tree, implicit success()), `failure() && false`, `steps.t.conclusion == 'failure'`,
    `job.status == 'failure'`, `${{ success() }}`, `cancelled()`, `always() == 'true'`, `${{ 'x' }} == failure()`,
    `contains('failure()', 'f')`, `... && 'always()'`, `always() && null`.
  - Passing job: `${{ false }} || failure()`, `${{ failure() }} || false`, `${{ success() }} || true`,
    `${{ 'x' }} == failure()`, `contains('failure()', 'f')` run (template text truthy).
- `wp-step` coe.yml: step `continue-on-error` from run-time values: output `'true'`, `'false'`, `''`, null, `'1'`,
  `'TRUE'` (direct `${{ steps.o.outputs[...] }}` or inside `||`/`&&`): GitHub does NOT continue
  (`The step failed and an error occurred when attempting to determine whether to continue on error.` /
  `Unexpected value 'true'`), job failure; a boolean expression continues. lci: same results.
  Skipped step (`if: false` + coe, `if:` on a missing step): `skipped/skipped`. coe on a passing step
  `success/success`. `failure()` + coe step after a tolerated failure: skipped.
  Composite with inner coe (`inputs.coe == 'true'`): inner `success()` runs, outer `success/success`, outputs
  `o1=failure`, `o2=success`; composite failing inside with outer coe: `failure/success`; inner `failure()` and
  `!cancelled()` steps; `job.status` inside the composite.
- `wp-jobs` (run https://github.com/sankalphs/lci-difftest/actions/runs/48002571899), Linux: build fails, package
  skipped. `always()` runs (`needs.package.result=skipped`, `toJSON(needs.build)=null`), `failure()` runs
  (transitive), `success()` skipped, `needs.build.result == 'failure'` (direct need, implicit success) skipped,
  grand-need form skipped, `always() && needs.build.result == 'failure'` runs (outputs `built`, `job.status`
  output `failure`), `failure()` after only a passing `lint` skipped (unrelated failure not seen), `failure()` /
  `cancelled() || !always()` with no needs skipped, `!cancelled()` runs, template `${{ false }} || failure()`
  skipped, `${{ failure() }} || false` runs (also after only `lint`), `success() || failure()` runs, `!failure()`
  skipped, `Always() && ...` runs, `failure() && false` skipped, `failure() && 'yes'` runs, `failure() == true`
  runs, `format('{0}', failure()) == 'true'` runs, `contains('always()', 'a') && ...` runs. Job
  `continue-on-error` job after the failure (`if: always()`, fails): `needs.coe_after.result=success`, output
  `job.status=failure`, default dependant skipped (transitive failed `build`), `failure()` dependant runs.
  Job `continue-on-error` job skipped by its failed need: `skipped`. `cleanup` (`always()`) runs, default job after
  it skipped, `failure()` job after it runs. Run conclusion failure, lci exit 1.
- `wp-coeonly` (run https://github.com/sankalphs/lci-difftest/actions/runs/48002578674): only tolerated failures
  (job coe, `continue-on-error: ${{ matrix.experimental }}` with `fail-fast: true`, step coe) and an all-skipped job:
  GitHub run `success`, lci exit 0 / `ok: true` on both hosts (on Windows only the windows-latest `exp` legs ran;
  the ubuntu-only jobs are strict-skipped). `needs.flaky.result=success`, output `job.status`
  `failure`, `needs.exp.result=success`, all-skipped job `success` (output `job.status=success`, skipped step
  outcome `skipped`); `failure()` notify skipped.

Round 2/3 (`findings/out_wp_2.log`, `out_wp_3.log`):
- `wp-post` (runs https://github.com/sankalphs/lci-difftest/actions/runs/48003401797, .../48003401766): failing
  post of a node action with step `continue-on-error: true`, with a boolean expression, with main+post failing,
  main failing + post passing, inner coe on the node step inside a composite: job success on both sides; no coe:
  failure; run-time string `'true'` coe with a failing post: failure on both sides.
- `wp-coelit1`: GitHub refuses quoted `'true'`, `'false'`, `"true"` on a step and `'true'` on a job (startup
  failure, runs .../48003412971, .../48003410889, .../48003409746, .../48003408168); lci refuses them too.
  `wp-coelit2`: unquoted `True` accepted as true on both sides; composite inner `continue-on-error: ${{ inputs.coe }}`
  (string `'true'`): step fails on both sides; `fromJSON(inputs.coe)` and literal `true` tolerate; inner `'true'`
  fails the composite (action.yml refused) on both sides.
- `wp-load` (12 files): missing local action, composite without `shell`, status function in composite `env:` and
  `outputs.value`, `using: compost`: step failure, `always()`/`failure()` steps run, outcome `failure`; with step
  `continue-on-error: true` the job is success (`failure/success`). Inner `if: Failure()` / `Always()` work.
- `wp-call1`: `continue-on-error` on a `uses:` job refused by GitHub (run .../48003785545) and lci.
- `wp-call2`: failed call: `failure()` dependant runs, default dependant and `needs.call.result == 'failure'`
  skipped, `always() && ...` runs; call skipped by `if: false`: `always()` runs with `skipped`. Only #245 differs.

## Ruled out

- `wp-post` Windows `postfail.yml` legs: GitHub `cancelled` (fail-fast after the ubuntu leg failed first); lci runs
  only the windows leg (strict) so nothing cancels it. Timing / host policy, not a bug.
- Harness "failing exit codes" lists for composite inner steps and node posts: known harness noise (see i.md, d.md).
- `wp-call2` `call` / `call / inner` rows "only in lci": #36 / #66 report shape, known.
- `wp-fnplace` / `wp-coelit1` / `wp-call1`: lci stops the whole run on the first invalid file: #49.
- A run where every job is skipped: GitHub `skipped`, lci exit 0: design, ruled out in xk.md.
