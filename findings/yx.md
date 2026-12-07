# YX: job graph and status functions (timeouts, matrix outputs, continue-on-error, run result)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04).

Method: one case per workflow file (own GitHub run conclusion, own lci exit code). `findings/yx_tool.py` is a copy of
`xk_tool.py` with `--parallel 1` and one file at a time: `local <fx> windows`, `wsl <fx>`, `gh <fx>`, `cmp <fx>` ->
`out/<fx>/yx-report.md`. All jobs are `ubuntu-latest` (lci `--os-policy all`) except `yx-graph2/w1-win.yml`
(`windows-latest`). Do not put `--os-policy` in `difftest.json` `lci_args`: the harness already passes
`--os-policy strict`, and lci refuses the flag twice (`usage.flag_value`).

Status: done on the Windows host. Linux (WSL) legs not run: see Notes.


## 1. Job `continue-on-error` that evaluates to null or '' (the "experimental" matrix pattern) runs as false; GitHub fails the whole job, so a release job after it runs only in lci (false green)

- OS: Windows host confirmed. Linux not run (WSL VM did not start, see Notes); the code path (`boolValue`) is OS-independent.
- Minimal fixture `fixtures/yx-min-coenull` (branch `fx/yx-min-coenull`):

```yaml
# a-matrix.yml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    continue-on-error: ${{ matrix.experimental }}   # null in the v=1 leg
    strategy:
      matrix:
        v: [1]
        include:
          - v: 2
            experimental: true
    steps:
      - run: echo "DIFF::a.test.${{ matrix.v }}=ran"
  release:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::a.release=ran"
# b-empty.yml: the same with continue-on-error: ${{ needs.src.outputs.none }} ('', an unset output) on a non-matrix job.
```

- Reproduce: `python harness/difftest.py publish yx-min-coenull`, then `python findings/yx_tool.py local yx-min-coenull windows`,
  `python findings/yx_tool.py gh yx-min-coenull`, `python findings/yx_tool.py cmp yx-min-coenull`. Or in a clone of
  `fx/yx-min-coenull`: `lci run --json --no-cache --os-policy all --parallel 1`.
- Expected (GitHub): no leg of `test` runs. Annotation `Error when evaluating 'continue-on-error' for job 'test'.
  .github/workflows/a-matrix.yml (Line: 7, Col: 24): Unexpected value ''`. `release` is skipped, run `failure`.
  - a-matrix: https://github.com/sankalphs/lci-difftest/actions/runs/47889729464
  - b-empty ('' from an unset needs output): https://github.com/sankalphs/lci-difftest/actions/runs/47889729450
  - Also in `yx-graph2` w6 (run 47889054819): both "experimental" jobs fail the same way, `needs.*.result=failure`.
- Actual (lci): both legs of `test` run and pass, `release` runs (`DIFF::a.release=ran`), exit 0, `ok: true`. The same
  for b-empty. A deploy/release job runs that GitHub never runs, and `lci push` posts a green status for a red commit.
- Step-level `continue-on-error: ${{ matrix.none }}` / `${{ steps.s0.outputs.none }}` (null / '') is accepted by
  GitHub (c-step.yml, run in the same fixture, matches lci): only the job-level key is strict.
- Likely cause: `internal/runner/control.go:157-162` (`boolValue`: `nil` and `""` return false with no error), called
  for the job at `internal/runner/leg.go:153`. For the job key, GitHub accepts only a boolean.
- Duplicate check: closest is #84 (non-boolean job continue-on-error `1`/`0`/`'yes'` fails only its own legs). #84 does
  not cover null/''; there lci fails the leg, here lci passes it. Searches "continue-on-error null", "continue-on-error
  empty", "experimental matrix continue-on-error" (sankalphs/lci, Sathvikar01/lci): no match. Could be filed as its own
  issue or as a comment on #84 (same function, but the symptom is a false green).
- Design check: commit 57239745 (fix #238) says "A null or empty result stays false" on purpose, for steps and jobs.
  That is right for steps (c-step.yml matches GitHub) and wrong for the job key. No ADR covers it.
- Severity: medium. GitHub fails this form, so no green GitHub workflow uses it; the impact is that lci is green
  (and `release` runs) on a commit that GitHub marks red.

## 2. A run-time job `if:` that fails to evaluate fails the job in lci; GitHub skips the job, so a `failure()` rollback job runs only in lci (false red)

- OS: Windows host confirmed. Linux not run (see Notes); OS-independent code path (`runner.go`).
- Minimal fixture `fixtures/yx-min-iferrrt`:

```yaml
on: push
jobs:
  src:
    runs-on: ubuntu-latest
    outputs:
      bad: notjson
    steps:
      - run: echo "DIFF::src=ran"
  deploy:
    needs: src
    if: ${{ fromJSON(needs.src.outputs.bad) == 1 }}   # run-time value, evaluation error
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::deploy=ran"
  rollback:
    needs: deploy
    if: failure()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::rollback=ran"
  report:
    needs: deploy
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::report=${{ needs.deploy.result }}"
```

- Reproduce: as finding 1, with `yx-min-iferrrt`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47889740649): `deploy` is `skipped` (run
  annotation `Error when evaluating 'if' for job 'deploy'. ... Error from function 'fromJSON': Unexpected symbol:
  'notjson'`), `rollback` skipped, `report` prints `skipped`, run `success`.
- Actual (lci): `deploy` leg listed `skipped` (`skip:if-false`), but the job result is `failure`: `report` prints
  `failure`, `rollback` runs, exit 1 `run.job_failed` "1 of 4 jobs failed".
- Also in `yx-graph2` w3 (run 47889054694): `e_always` GitHub `skipped:[]`, lci `failure:[]`; `d_failure` runs only in lci.
- Likely cause: `internal/runner/runner.go:529-531`: an `if:` error from `planner.JobIf` sets `jr.Status = StatusFailure`
  (with setup code `CodeSetupIf`). GitHub treats it as a false `if:` (job skipped, run not failed by it).
- Duplicate check: #298 is the plan-time variant (an `if:` lci can evaluate at plan time stops the whole run). This
  run-time path (the `if:` reads `needs`) does not stop the run; it fails the job. Searches "job if error skipped",
  "if evaluation error needs", "Error when evaluating if": only #298. Could be a comment on #298 (same GitHub rule,
  other code path and symptom).
- Design check: ADR 0035 says every `if:` is evaluated again at run time; it says nothing about evaluation errors.
- Severity: medium (false red; a `failure()` rollback/notify job runs only in lci).

## 3. Job `if: ${{ !success() }}` (or `success() != true`) is decided at plan time as false: the notify job is skipped although a needed job failed; GitHub runs it

- OS: Windows host confirmed. Linux not run (see Notes); plan logic, OS-independent. Step-level `!success()` and
  `success() == false` match GitHub (steps are fine).
- Minimal fixture `fixtures/yx-min-notsuccess` (`a.yml`): `test` (matrix ubuntu/windows) runs `bash tests/check.sh 2`
  (planted failure); then

```yaml
  notify:
    needs: test
    if: ${{ !success() }}
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::job_notsuccess=ran"
  notify2:
    needs: test
    if: success() != true
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::job_succnottrue=ran"
  notify3:            # control
    needs: test
    if: failure()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::job_failure=ran"
```

- Reproduce: `python harness/difftest.py publish yx-min-notsuccess`, `python findings/yx_tool.py local yx-min-notsuccess windows`,
  `... gh ...`, `... cmp ...` (or in a clone of `fx/yx-min-notsuccess`: `lci run --json --no-cache --os-policy all`).
- Expected (GitHub): `notify`, `notify2` and `notify3` run. https://github.com/sankalphs/lci-difftest/actions/runs/47890706821 (lci: both skipped, see Actual).
  Also `yx-graph2` w4 `notsucc` (`if: ${{ !success() }}` after a failed `test_b`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/47889054687: GitHub `success` (ran).
- Actual (lci): `notify` and `notify2` are `skipped` with reason `skip:if-false` and no legs (decided in the plan);
  `notify3` (`failure()`) runs. The step-level forms in the same file run in lci, as on GitHub.
- Likely cause: `internal/planner/if.go:14` `deferredFunctions = {"failure", "cancelled", "hashfiles"}` lacks
  `success` (and `always`). `evalIfWith` (`if.go:30-41`) then evaluates the job `if:` in the plan, where every
  ancestor is assumed to pass, so `!success()` is false and `plan.go:699-700` skips the job before any job runs.
  An `IfTrue` is checked again at run time, so only conditions that are false when all pass are wrong:
  `!success()`, `success() != true` (both run at job level). `success() == false` and `always() && !success()` at job
  level are expected from the code, not run.
- Design check: ADR 0026 (line 18 of the index entry) says plan-time `if:` "assumes that everything before succeeds"
  and defers `failure()`, `cancelled()`, `hashFiles()`, but not `success()`. ADR 0035 says every `if:` is evaluated
  again at run time, but a plan-time `skip:if-false` job is never evaluated again. The ADR does not intend this result.
- Duplicate check: "!success()", "not success", "success() plan time" (sankalphs/lci, Sathvikar01/lci): no match.
  #246 (job with all needs skipped starts early) and #298 (plan-time if error) are other plan-time issues.
- Severity: medium-high. A "notify/cleanup when the build did not succeed" job never runs in lci, and the run hides it
  as an ordinary `if:` skip.

## Fixtures

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| yx-graph1 (t1-t6) | 4 diffs, none a bug (see Ruled out) | not run (WSL VM `E_ABORT`, commit memory 303 MB) | t1 47887028795, t2 47887028689, t3 47887028568, t4 47887028859, t5 47887028562, t6 47887028766 |
| yx-graph2 (w1-w6) | w3: finding 2; w4: finding 3; w6: finding 1; w1 run cancelled/failure (design); w2, w5 MATCH | not run (WSL) | w1 47889055026, w2 47889054979, w3 47889054694, w4 47889054687, w5 47889054916, w6 47889054819 |
| yx-graph3 (g01-g11, job fields from needs outputs) | MATCH (10 files) | not run (WSL) | g01 47890331875 ... g11 47890331910 |
| yx-min-coenull (a-matrix, b-empty, c-step) | finding 1 (a, b); c MATCH | not run (WSL) | a 47889729464, b 47889729450 |
| yx-min-iferrrt | finding 2 | not run (WSL) | 47889740649 |
| yx-min-notsuccess | finding 3 (job level); step level MATCH | not run (WSL) | 47890706821 |

## Comment candidates

- **#84** (non-boolean job continue-on-error): if finding 1 is not filed on its own, add null/'' (`${{ matrix.experimental }}`
  with the key only in `include`, or an unset needs output): GitHub "Unexpected value ''", lci runs the legs as false
  (false green). Runs 47889729464, 47889729450.
- **#298** (plan-time `if:` error): if finding 2 is not filed on its own, add the run-time path: `if:` that reads
  `needs` and fails is a job `failure` in lci (`failure()` dependants run), GitHub skips the job. Run 47889740649.

## Notes

- WSL: the WSL VM did not start for the whole session (`Wsl/Service/CreateInstance/CreateVm/E_ABORT`, later
  `ERROR_NETNAME_DELETED`; host commit memory 300-650 MB free with other children running). I did not run
  `wsl --shutdown`. All Linux legs are "not run". To run them later (fixtures are published):
  `python findings/yx_tool.py wsl yx-min-coenull`, `... wsl yx-min-iferrrt`, `... wsl yx-min-notsuccess`, then
  `python findings/yx_tool.py cmp <fx>`. The three findings sit in OS-independent code (`internal/runner/control.go`,
  `internal/runner/runner.go`, `internal/planner/if.go`).
- `findings/yx_tool.py`: copy of `xk_tool.py` with `--parallel 1` and one file at a time (low memory).
- Gaps (t5, one run with `--os-policy all`): `ok: true`, exit 0; `result.gaps` has only `run:os-substituted` entries.
  A failed job `continue-on-error` job is not a gap (GitHub run `success` too). Low note: in `result.jobs` that job is
  `success` (its leg is `failure:continue-on-error`); the GitHub API job conclusion is `failure`. Reporting only.
- The WSL harness run of yx-graph1 (before the VM failed) left `~/difftest-work/fx_yx-graph1-53c90bd5` in WSL (lci
  refused the duplicate `--os-policy` flag, so nothing ran there). Not deleted: WSL does not start.
- GitHub facts measured here (useful for later work):
  - A job that hits its job `timeout-minutes` is `cancelled`. Its job outputs are still evaluated and passed on:
    `needs.a.outputs.o=early` (from a step before the timeout), `lit=literal`, `st=${{ job.status }}=cancelled`.
  - In that job, `if: always()` and `if: cancelled()` steps run after the timeout (`job.status=cancelled`,
    `steps.slow.outcome=cancelled`); `failure()` steps do not.
  - A run whose only bad job is a job timeout (also under job `continue-on-error: true`, t4) has run conclusion
    `cancelled`, not `failure`.
  - Matrix outputs (`max-parallel: 1`): the leg that ends last wins per key, empty values do not overwrite, and a failed
    leg's values count (`z=two` from the failed leg 2). With fail-fast, a cancelled leg that never started gives nothing
    (`x=2`, `w=2` from the failed leg 2).

## Checked and matching

Windows host, `yx-graph1` (GitHub runs above), lci = GitHub:
- t1, job timeout in `a`: `a` cancelled; in `a` the `always()` and `cancelled()` steps run, `failure()` does not.
  Dependants of `a`: no `if` skipped, `always()` runs (`needs.a.result=cancelled`, outputs `o`/`lit`/`st` kept,
  `job.status=success`), `failure()` skipped, `cancelled()` skipped, `!cancelled()` runs, `success()` skipped,
  `needs.a.result == 'cancelled'` skipped (implicit success()). Through the skipped `b`: `always()` runs
  (`needs.b.result=skipped`), `failure()` and `cancelled()` skipped; a default job after the `!cancelled()` job is
  skipped (transitive cancelled ancestor).
- t2, matrix outputs: fail-fast false (`x=3 y=one z=two w=3`, result failure), fail-fast true (`x=2 w=2`, leg 3
  cancelled), job `continue-on-error: ${{ matrix.v == 2 }}` (result success, `x=3`, default dependant runs);
  after an `always()` job: default dependant skipped, `failure()` runs, `cancelled()` skipped.
- t3, step level: step timeout = failure (`failure()` runs with `failure:failure/failure`, `!cancelled()` runs,
  `cancelled()` and `success()` skipped); step timeout under step `continue-on-error` (`success:failure/success`, next
  default step runs, job success); `if: always()` step that fails then `success()` skipped, `failure()` + step
  continue-on-error (`failure/success`), `always() && steps.f.outcome == 'failure'`.
- t4: job `continue-on-error: true` + job timeout: `cancelled`, default dependant skipped, `always()` dependant reads
  `cancelled`.
- t5: only a job `continue-on-error` job fails: run success, lci exit 0; `deploy` (default `if`) runs with
  `needs.bad.result=success` and its outputs; `failure()` cleanup skipped. A job skipped by `if:` in the middle of a
  chain: default and `needs.mid.result == 'skipped'` dependants skipped, `always() && ...` runs (`outputs.o` empty),
  the default job after it is skipped.
- t6: one matrix leg times out (cancelled), the other passes: `needs.m.result=cancelled`, `failure()`/`cancelled()`
  skipped, `!cancelled()` runs; after an `always()` job: default and `failure()` skipped, `!cancelled()` runs.

Windows host, `yx-graph2` (runs in the Fixtures table), lci = GitHub:
- w1 (`windows-latest`, pwsh/cmd): job timeout `a` cancelled, outputs `o=early`/`lit` kept in the `always()` job,
  `failure()`/`cancelled()` dependants skipped, `!cancelled()` runs; step timeout = failure (`failure()` and
  `!cancelled()` steps run, `cancelled()` not); cmd `exit /b 2` under job continue-on-error; default dependant of a
  failed job skipped.
- w2 matrix outputs: job `continue-on-error` leg fails after it set `y`: `needs.m.result=success`, `y=two` kept, `e`
  ('' in the last leg) stays `set`, `only3` (only the last leg) = `three`; fail-fast true: `only3` '' (leg 3 never ran),
  `lit` kept, `x=2`.
- w3: run-time matrix `fromJSON` error: job failure, `failure()`/`always()` dependants run (`needs.mx.result=failure`).
  All-steps-skipped job: result success, output `-success`.
- w4: `needs: build_a` for job `Build_A` and `needs.BUILD_A`/`needs.build_a.outputs.art` (case-insensitive ids and
  output names); `success() || failure()` after a failure runs; `failure() && needs.report.result == 'success'` after
  an `always()` job runs; the default job after it is skipped; `needs.*` in a job without needs is `[]`, `toJSON(needs)`
  `{}`.
- w5: a job reads `needs.a` where `a` is only a grandparent: `[]`, `null` (not in the context), `needs.*` lists only the
  direct need.

Windows host, `yx-graph3` (job fields from needs outputs, run-time): `timeout-minutes` '' / null / string `'5'` /
`fromJSON` error, `continue-on-error` string `'true'`/`'false'`, `strategy.fail-fast` '', `max-parallel` '' / `'5'`:
GitHub fails the job at expansion (`Error when evaluating 'timeout-minutes'|'continue-on-error'|'strategy' ... Unexpected
value ...`), `release` skipped, `needs.test.result=failure`. lci: the same results (job failure with a setup error;
the strategy cases list the leg as `skip:if-false`, cosmetic).

## Ruled out

- Run conclusion `cancelled` on GitHub (t1, t4, t6: a job timeout) vs lci exit 1 `run.job_failed`: lci has no
  cancelled run state; both are not green. Design.
- t1 `join(needs.*.result, ',')`: GitHub `cancelled,skipped`, lci `skipped,cancelled`: known #65 (`needs.*` order).
- t4 `depalways` marker missing in `yx-gh.json` only: the GitHub log has `t4.depalways=cancelled` (harness `gh.json`),
  same as lci. Tool artifact.
- t6 `needs.m.outputs.x`: GitHub `1`, lci `2`. On GitHub leg 1 (timed out at 60 s) ended after leg 2; with
  `--parallel 1` lci runs leg 1 first, so leg 2 ends last. Both follow "last ended leg wins". Timing of `--parallel 1`.
