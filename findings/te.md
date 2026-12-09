# TE: status flow (outcome/conclusion, job.status, status functions in composites, needs results)

lci build 5b2d0a9 (Windows and WSL). Driver: `python findings/te_tool.py all <fixture>` (publish, then one lci
run at a time: Windows, then WSL; private `LCI_STATE_DIR`/`LCI_ACTIONS_DIR` under %TEMP%/te-* and /tmp/te-*;
waits while free commit memory < 1500 MB). Logs: `findings/out_te_1.log` to `out_te_5.log`.

## 1. Step `continue-on-error: ${{ steps.<own id>.outputs.X }}` does not see the outputs the failing step wrote; GitHub sees them and continues (false red)

- OS: both (Windows and WSL). lci 5b2d0a9; main 4e2d132b has the same code (see Likely cause).
- Pattern: a test step marks its own failure as tolerable ("known flake", "quarantined test") through
  `GITHUB_OUTPUT` and its `continue-on-error:` reads that output.
- Minimal fixture `te-min-selfcoe`:

```yaml
on: push
jobs:
  flaky:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - id: test
        run: |
          echo "known_flake=true" >> "$GITHUB_OUTPUT"
          python -m unittest test_calc        # fails
        continue-on-error: ${{ steps.test.outputs.known_flake == 'true' }}
      - id: n                                   # local node24 action: writes m=exitcode, process.exitCode = 1
        uses: ./.github/actions/nact
        with: {mode: exitcode}
        continue-on-error: ${{ steps.n.outputs.m == 'exitcode' }}
      - if: always()
        run: |
          echo "DIFF::test=${{ steps.test.outcome }}/${{ steps.test.conclusion }}/${{ steps.test.outputs.known_flake }}"
          echo "DIFF::n=${{ steps.n.outcome }}/${{ steps.n.conclusion }}/${{ steps.n.outputs.m }}"
          echo "DIFF::status=${{ job.status }}"
```

- Reproduce: `python findings/te_tool.py all te-min-selfcoe` (or `python harness/difftest.py all te-min-selfcoe`).
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/48277098638, both legs): `test` is
  `failure/success/true`, the node step runs and is `failure/success/exitcode`, `job.status` `success`, job and run
  `success`. Observed: on GitHub the `continue-on-error` expression sees the outputs the step wrote, while
  `steps.<self>.outcome` is still null there (`steps.<self>.outcome == null` is true, te-steps3 `b`; lci matches).
- Actual (lci, Windows and WSL): `test` is `failure/failure/true` (the value is there afterwards, but the
  `continue-on-error` expression saw it empty), the next step is `skip:previous-failure`, `job.status` `failure`,
  lci exit 1 (`run.job_failed`). Found in `te-steps3` `selfcoe` (run https://github.com/sankalphs/lci-difftest/actions/runs/48276732870).
- Same in `te-min-selfcoe2` (run https://github.com/sankalphs/lci-difftest/actions/runs/48277286019, both hosts):
  (a) a composite inner run step with `continue-on-error: ${{ steps.t.outputs.known_flake == 'true' }}`: GitHub
  tolerates it (inner `failure/success`, next inner step runs, composite `success/success`, job success); lci fails
  the inner step, stops the composite (`inner_next` missing), composite `failure/failure`, job failure;
  (b) the output written with `::set-output name=flake::yes` on stdout: GitHub `failure/success/yes`, lci
  `failure/failure/yes`.
- Likely cause: `internal/runner/step.go` `(*run).step` evaluates `boolValue(s.ContinueOnError, &c)` with the
  context from before the step (it adds only the step's env writes, `applyEnvWrites`); the step's own entry
  (`expr.Step{Outputs: sr.Outputs}`) is put into `lr.ctx.Steps` by the caller after `step` returns
  (`internal/runner/leg.go:337` on main, `action.go:454` for composite inner steps). Main 4e2d132b
  `step.go:240-247` is unchanged in this respect (only `c.Steps = sr.actionSteps` for composite steps, #297).
- Severity: medium. False red: GitHub is green, lci fails the job, so `lci push` is blocked for a commit whose
  CI passes. The only workaround is to move the decision into `GITHUB_ENV` (`env.X` in `continue-on-error`).
- Duplicate check: `gh issue list --search "continue-on-error own outputs"` / `"continue-on-error steps outputs
  in:title"` on sankalphs/lci and Sathvikar01/lci: only #297 (composite step reads the job's steps; other cause),
  #391, #122. No match. Nearest relative: Sathvikar01/lci#131 ("A step's continue-on-error does not see its
  GITHUB_ENV update", fixed by 02d691ee, `applyEnvWrites` before the evaluation; also Sathvikar01/lci#342): it
  fixed the env half only, its text does not name outputs. Searches `continue-on-error GITHUB_OUTPUT` /
  `continue-on-error GITHUB_ENV` on both repos: nothing else.
- The second `boolValue(s.ContinueOnError, c)` (build `step.go:891`, `loadFailed`) serves steps whose action
  cannot load; no outputs exist there, so it does not share the bug.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| te-steps | https://github.com/sankalphs/lci-difftest/actions/runs/48275157219 | MATCH (exit codes: harness) | MATCH (exit codes: harness) |
| te-comp | https://github.com/sankalphs/lci-difftest/actions/runs/48275167360 | c5 differs (#300); c2/c3 exit codes #494; c1/c4 exit codes: harness | same |
| te-post | https://github.com/sankalphs/lci-difftest/actions/runs/48275176789 | no jobs (ubuntu-only) | MATCH (exit codes: harness) |
| te-jobs | https://github.com/sankalphs/lci-difftest/actions/runs/48275185558 | no jobs (ubuntu-only) | MATCH (22 jobs) |
| te-steps2 | https://github.com/sankalphs/lci-difftest/actions/runs/48275965350 | MATCH | MATCH |
| te-shl | https://github.com/sankalphs/lci-difftest/actions/runs/48275972197 | MATCH | MATCH |
| te-post2 | https://github.com/sankalphs/lci-difftest/actions/runs/48275981300 | pj1: fixture (GitHub fail-fast cancelled the leg) | MATCH (exit codes: harness) |
| te-runok | https://github.com/sankalphs/lci-difftest/actions/runs/48275989324 | `notify` per leg (#39); `tol` exit code #494; `jc` exit codes: harness | same |
| te-steps3 | https://github.com/sankalphs/lci-difftest/actions/runs/48276732870 | selfcoe `a`: finding 1 | same |
| te-jobs2 | https://github.com/sankalphs/lci-difftest/actions/runs/48276742626 | rt/rtnot: strict os-policy (needs an ubuntu-only job) | MATCH |
| te-min-selfcoe | https://github.com/sankalphs/lci-difftest/actions/runs/48277098638 | finding 1 | finding 1 |
| te-min-selfcoe2 | https://github.com/sankalphs/lci-difftest/actions/runs/48277286019 | finding 1 (composite, set-output) | same |

12 fixtures: 8 with no lci difference (after the harness notes below), te-comp only #300, te-steps3 and the two
`te-min-selfcoe*` fixtures show finding 1 (te-steps3 matches otherwise).

Run conclusion vs lci exit (checked by hand, `compare()` does not): te-steps, te-comp, te-post, te-jobs: GitHub
`failure`, lci exit 1 on each host that ran jobs.

## Comment candidates

None.

## Notes

- te-post2 `pj1 (windows-latest)` was cancelled on GitHub by the default `fail-fast: true` (the ubuntu leg failed
  first); lci runs one leg per host. Fixture problem, not a finding; `pj2` and the ubuntu `pj1` cover the case.
- te-jobs2 on the Windows host: `rt`/`rtnot` need the ubuntu-only `cfg` job, which the harness strict os-policy
  skips (`skip:needs-skipped`). Compared on Linux only.
- te-post, te-jobs are ubuntu-only: compared on Linux (WSL) only. WSL ran every round.

- "failing exit codes" diffs: (a) harness asymmetry for node actions (main or post): GitHub logs `Process completed
  with exit code N` only for `run:` steps, lci's result lists the exit code of failed node steps and posts; also for
  composites whose inner failure was tolerated (c1, c4, te-steps3 `ids`): GitHub logs the inner run step's code, lci
  lists only top-level steps. (b) A composite step that failed through an inner run step (te-comp c2/c3, te-runok
  `tol`) has exit code -1 in lci: known #494 (closed 2026-12-08T22:13Z, after build 5b2d0a9).
- te-runok `notify` (`if: failure()`, skipped matrix job) is reported per leg by lci, one job on GitHub: known #39
  (closed 2026-12-09T03:02Z, after build 5b2d0a9).
- Step `if:` with an evaluation error at job level (outcome/conclusion, with and without coe) was not rerun: covered
  by XW (`iferr*`). Only the composite inner form (te-comp c5, #300) was run.

## Checked and matching

te-steps (both hosts; GitHub values):
- Step `continue-on-error: true` on a failing run step: `failure/success`, its `GITHUB_OUTPUT` value kept;
  `continue-on-error: ${{ steps.f1.outcome == 'failure' }}`: `failure/success`; `if: false` + coe: `skipped/skipped`;
  passing step with coe: `success/success`.
- Exit 0 with `::error::`, with stderr output, with a legacy `##[error]` line: `success/success`, job not failed.
- Local node action (node24): `::error::` + exit 0 `success/success`; `process.exitCode = 1`, uncaught throw,
  `process.exit(2)` under coe: `failure/success` with the output written before; stderr only: `success`.
- Step `env:` evaluation error under `continue-on-error: true`: `failure/failure` (coe does NOT apply), job fails,
  later default steps skipped; `failure()` step runs; `steps.own.outcome` read later: `skipped`.
- Hard failure: `always()` step env `job.status` = `failure`; `continue-on-error: ${{ job.status == 'failure' }}` on
  an `always()` failing step: `failure/success`; `failure() && steps.t.conclusion == 'failure'`, `cancelled() ||
  failure()` run; default coe step after failure `skipped/skipped`; `success() || steps.e.outcome == 'skipped'` runs;
  `continue-on-error: ${{ fromJSON('x') }}` on a passing step: `success/success`.
- Step `continue-on-error: ${{ fromJSON(v) }}` on a failing step, v = `1`, `0`, `null`, `"true"`, `""`: not
  tolerated (`failure/failure`, job failure; GitHub log: `The step failed and an error occurred when attempting
  to determine whether to continue on error.` + `Unexpected value '1'`); `true`: tolerated.

te-steps2 (both hosts, GitHub run `success`, lci exit 0):
- Missing `working-directory`, `with:` evaluation error on a node action, `with:` evaluation error on a composite,
  custom `shell: nosuchprog_te {0}` (te-shl), each under `continue-on-error: true`: `failure/success`, job success
  (unlike the `env:` error of te-steps, coe applies here).
- `steps.own.outcome` in its own `env:` and a forward reference: empty; `steps.F1.outcome`, `steps['F1']`,
  `steps.my-step`, `steps['my-step']`: case-insensitive, hyphen ids work; `if: ${{ failure() }}` + coe after only
  tolerated failures: skipped.
- Composite with an inner `::error::` step and a tolerated node failure: `success/success`, inner `failure()` skipped.
- Windows shells: pwsh stderr write `success`; pwsh `Write-Error` `failure`; pwsh native `exit 5` then a passing
  cmdlet `failure` (`$LASTEXITCODE` exit); cmd stderr `success`; powershell `Write-Error` `failure`; pwsh
  `$ErrorActionPreference = 'Continue'` + `Write-Error` `success`.
- Passing and `if: false` steps with `continue-on-error: ${{ fromJSON(v) }}` (v `1`, `null`, `"true"`, `""`):
  `success/success`, `skipped/skipped` (the value is not evaluated unless the step fails).

te-post2 (Linux; Windows `pj2` too): node action `with: js: ${{ job.status }}` and step `env:` read in the post after a
later main step failed: `with:` and `env:` both `failure` in the post, `success` in main; after only a tolerated
failure: `success` everywhere.

te-runok (both hosts): only tolerated failures (job coe matrix legs with `fail-fast: true`, step coe, composite coe,
failing post under step coe, failing post under job coe): GitHub run `success`, lci exit 0 / `ok: true`;
`needs.*.result` all `success`, `failure()` notify skipped.

te-steps3 (both hosts):
- A composite whose inner step ids equal job step ids (`s1`, `outer`): inside, `steps.s1`/`steps.outer` are empty
  before the inner `s1` runs; after, the inner values; the job's `steps.s1` keeps the outer values.
- A failing step under coe and a step with a broken `GITHUB_OUTPUT` heredoc (`failure/success`, no output `x`): their
  `GITHUB_ENV`, `GITHUB_PATH` and outputs are applied; a hard-failing step's `GITHUB_ENV` and outputs reach
  `always()` steps (`$TE_HARD`, `env.TE_HARD`).
- `continue-on-error: ${{ steps.<self>.outcome == null }}`: true (`failure/success`); `== 'failure'`: false.

te-jobs2 (Linux; GitHub run `success`, lci exit 0): job `continue-on-error: ${{ fromJSON(needs.cfg.outputs.coe) }}`
(run-time, true: tolerated) and `${{ !fromJSON(...) }}`; all legs failing under job coe (result `success`, output from
the last leg); include-only `exp` true/false; `contains(needs.*.result, 'failure')` false;
`!contains(needs.*.result, 'failure') && !cancelled()` gate runs.

te-comp (both hosts):
- Composite with an inner coe failure: composite `success/success`, outputs `failure/success`, `job.status`
  success inside; inner `failure()` skipped; `if: failure()` on the next composite `uses:` step skipped; implicit
  success() steps in the next composite run.
- After an outer failure, composites with `if: always()` / `if: failure()`: inner implicit `success()`, `success()`,
  `!failure()`, `always()` and `job.status == 'failure'` steps run; inner `failure()` and `cancelled()` do not.
- Nested: middle composite calls a failing composite with `continue-on-error: true`: inner `failure()` and
  `always()` run, inner later default step skipped (`skipped` in outputs); middle step `failure/success`, middle
  `failure()` skipped, later middle steps run; outer `success/success`.
- Failing composite with `continue-on-error: true` on the job step: `failure/success`, later default step runs,
  `failure()` skipped, `job.status` success.

te-post (Linux):
- Node action whose post fails (main passes): job `failure`; job `outputs:` `job.status` = `failure` (job outputs see
  the post failure), step `success/success`; last main step sees `success`. `failure()` dependant runs.
- Same with step `continue-on-error: true`: job success, output `job.status` success.
- Job `continue-on-error: true` + failing post: `needs.jobcoe.result` success, output `job.status` failure; default
  dependant runs.
- Step coe failure: `needs.coestep.result` success, outputs `success`, `failure/success`.
- Hard failure + `always()` node step: outputs `failure`, `failure/failure`, earlier output kept.

te-jobs (Linux, 22 jobs):
- Matrix job, `fail-fast: false`, `max-parallel: 1`, job coe only on leg b, legs b and c fail: `needs.m.result`
  failure, outputs from the last leg (`c`), `job.status` output `failure`; `!failure()` dependant skipped,
  `success() || failure()` runs.
- Matrix `fail-fast: true`, legs a,b fail under job coe, leg c passes: no cancel, result success.
- Job coe failing job: `!failure()` runs (`needs.jc.result` success, output `failure`), `failure()` skipped; job after
  the skipped `failure()` job: default skipped, `!failure()` runs (`skipped`). Job coe + step coe: success.
- Jobs skipped by a failed need (with and without job coe): `skipped/skipped`; `!cancelled() && !failure()` after them
  skipped (transitive failure); `failure() || success()` after a job coe job and its `!failure()` child runs.

## Ruled out

- te-comp `c5` (inner step `if: fromJSON('x')` with `continue-on-error: true` in a composite): GitHub ends the
  composite (no later inner step, also not `always()`; `s1` `failure/failure`); lci 5b2d0a9 goes on (`s2` skipped,
  `always()` step runs). This is #300 (closed 2026-12-08T05:21Z, fix adf451fe after build 5b2d0a9). Main 4e2d132b:
  `internal/runner/action.go` breaks on `ifError` before the continue-on-error check, so main should match. Not new.
