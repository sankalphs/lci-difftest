# XK: differential fuzz of the job graph and status propagation

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04).

Method:
- `findings/xk_gen.py`: one case per workflow file (own run conclusion, own lci exit code), `runs-on: ubuntu-latest` only.
  - `xk-fuzz1`: 23 hand cases (h01-h23) + 60 seeded random DAGs (seed 20261207). `xk-fuzz2`: 80 random DAGs (seed 4242).
  - Random DAG: 3-8 jobs; `needs` biased to recent jobs (chains, diamonds); job `if:` from none, `always()`, `success()`, `failure()`,
    `cancelled()`, `!cancelled()`, `false`, `needs.X.result == ...`, `needs.X.outputs.o == ''`, `contains(needs.*.result, ...)` and
    `&&`/`||` mixes; job `continue-on-error` true/false/`${{ matrix.v == N }}`; matrix `v: [1,2(,3)]` with one failing leg (or none),
    fail-fast true/false/default (`max-parallel: 1` when fail-fast is on, so it is deterministic); steps pass/fail/step
    continue-on-error/step `if:` with status functions; job outputs `o` (first step) and `p` (last step, after failures).
  - Reusable workflows `_called.yml` (inner + `after: if: always()`) and `_called_one.yml` (inner only), inputs fail/skip/coe.
  - Markers: `DIFF::<case>.<job>.<leg>.needs=<toJSON(needs)>`, `.s<k>=ran:<job.status>`, `.end=<job.status>|<outcome>/<conclusion>...`.
- `findings/xk_tool.py`: lci per case file (`--os-policy all --no-cache`, called files kept), GitHub collection, compare of
  markers (needs JSON parsed), job conclusions per job (lci caller entry dropped; #39/#66 collapsed) and run conclusion vs lci exit code.
- `findings/xk_mins.py`: the minimal fixtures. `fixtures/xk-win2`: windows-latest checks (harness `all`).
- Result: 163 random + 23 hand cases (about 1100 jobs on GitHub). Only the classes below and known issues differ.

## 1. Job status functions stop at a reusable-workflow call: a failed or skipped job above the call is not seen by `failure()` or the implicit `success()` of a job below it

- OS: both
- Fixture: `xk-min-callanc` (c1, c2; c3 is the control with a plain job in the middle). Also `xk-fuzz1` r33, r44.
- GitHub: c1 https://github.com/sankalphs/lci-difftest/actions/runs/47743339173 , c2 https://github.com/sankalphs/lci-difftest/actions/runs/47743339104 ,
  control c3 matches. windows-latest: `xk-win2` `graph.yml` https://github.com/sankalphs/lci-difftest/actions/runs/47744010874
  (`after: needs: call, if: failure()` behind a call with a failed `slow` above it: GitHub runs both legs; lci on the Windows host
  skips the windows-latest leg, skip:if-false, default `--parallel 1`. The WSL side is not evidence: the called job is
  windows-latest, so there the call is skipped as os-mismatch). r33 https://github.com/sankalphs/lci-difftest/actions/runs/47742446843 , r44 https://github.com/sankalphs/lci-difftest/actions/runs/47742444065

```yaml
# c1.yml (_one.yml: workflow_call, one job `inner` that passes)
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    steps: [{run: exit 1}]
  k:
    needs: [a]
    if: ${{ always() }}
    uses: ./.github/workflows/_one.yml
  d:                                 # GitHub: runs (ancestor a failed). lci: skipped (skip:if-false)
    needs: [k]
    if: ${{ failure() }}
    runs-on: ubuntu-latest
    steps: [{run: echo d}]
  e:                                 # GitHub: skipped (implicit success() sees a). lci: runs
    needs: [k]
    runs-on: ubuntu-latest
    steps: [{run: echo e}]
  f:                                 # GitHub: skipped. lci: runs
    needs: [k]
    if: ${{ !failure() }}
    runs-on: ubuntu-latest
    steps: [{run: echo f}]
# c2.yml: the same with `a: if: false` (skipped): GitHub skips e (no if) and f (if: success()); lci runs both.
```

Steps: `python harness/difftest.py publish xk-min-callanc`, then `python findings/xk_tool.py local xk-min-callanc windows all`
(and `wsl xk-min-callanc all`), `gh`, `cmp`. Or in the fixture: `lci run --json --os-policy all`.

Expected (GitHub): status functions of a job read every ancestor; a call's own `needs` are ancestors of the jobs that need the call.
`d` runs; `e` and `f` are skipped (c1). `e` and `f` are skipped (c2). The run conclusion is the same (failure / success).

Actual (lci, both hosts): c1 `d skipped skip:if-false`, `e success`, `f success`. c2 `e success`, `f success`.
Same shape with a plain job instead of the call (c3) matches GitHub. In r33 a job with `if: success() || failure()` behind two
skipped calls is skipped (GitHub runs it: an ancestor failed above the calls); in r44 a job with no `if:` behind a call runs
(GitHub skips it: an ancestor above the call was skipped).

Likely cause: `internal/runner/runner.go:796-800` (`graph`: "A call stands for its called jobs: its result sums them up, so the
walk stops here (#67)") and the plan-time copy `internal/planner/plan.go:655-658`. The walk records the call's result but does not
walk `aj.Needs` of the call job, so `jobFailure`/`jobSuccess` (`internal/act/exprparser/functions.go:185-228`, transitive needs)
never see the caller's ancestors. Per ADR 0078 the call job `j` "needs all called jobs", so its `Needs` are the called jobs, and
the stop is deliberate: Sathvikar01#67 ("Keep callers runnable when an optional job in a reusable workflow is skipped") made a
skipped optional called job not fail the implicit `success()` downstream. No ADR says that the caller's own ancestors are dropped
(checked 0024, 0026, 0035, 0078). Fix idea: keep the call node's summed result (do not walk the called jobs, so #67 stays fixed),
but walk the needs of the caller job in the caller workflow (`j.Call.Needs` of a called job / the original `needs:` of the call).

Wrong in both directions: a fix-up job (`if: failure()`) after a call never runs, and a deploy job (no `if:`) after a call runs
although a job above the call failed or was skipped.

Duplicate check: `gh issue list -R sankalphs/lci --state all --search` "ancestor reusable", "failure() ancestor", "implicit success
ancestor", "status function call": no match. Sathvikar01/lci: no match (closest S#343, a status-function name in literal text,
unrelated). #66/#36 are other call issues.

## 2. With `--parallel` 2 or more, a job whose needs were all skipped at plan time starts before its other ancestors finish: `failure()` / `!failure()` read a still-running ancestor

- OS: both
- Fixture: `xk-min-earlyskip` (e1; e3 is the control with a run-time skip, it matches). Also `xk-fuzz1` r32.
- GitHub: e1 https://github.com/sankalphs/lci-difftest/actions/runs/47743344667 , r32 https://github.com/sankalphs/lci-difftest/actions/runs/47742444022

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    steps: [{run: sleep 15; exit 1}]
  s:
    needs: [a]
    if: false
    runs-on: ubuntu-latest
    steps: [{run: echo s}]
  c:                                 # GitHub: runs (a failed). lci: skipped (skip:if-false)
    needs: [s]
    if: ${{ failure() }}
    runs-on: ubuntu-latest
    steps: [{run: echo c}]
  d:                                 # GitHub: skipped. lci: runs
    needs: [s]
    if: ${{ !failure() }}
    runs-on: ubuntu-latest
    steps: [{run: echo d}]
```

Steps: as finding 1 with `xk-min-earlyskip` (xk_tool runs `--parallel 4`). The `sleep 15` only makes the race certain; r32
(no sleep, `a` = an `always()` job that fails) shows it too. Needs `--parallel` 2 or more (or `parallel:` in `.lci.yml`, e.g. 3
in lci's own repo): checked on the Windows host, e1 with the default `--parallel 1` gives `c success`, `d skipped` (as GitHub);
with `--parallel 2` it gives `c skipped`, `d success`. Also `xk-win2` (harness, default parallel 1) `graph.yml/late` matches.

Expected (GitHub): `s` is skipped only after `a` completes, so `c`/`d` evaluate their `if:` with `a` = failure: `c` runs, `d` is skipped.

Actual (lci, both hosts): `s` is skipped at plan time (`if: false`), so `c` and `d` are ready at once and evaluate their `if:` while
`a` still runs (result ""): `c skipped skip:if-false`, `d success`. Control e3 (`s` skipped at run time by `needs.a.result == 'nope'`)
waits for `a` and matches GitHub.

Likely cause: `internal/runner/runner.go:455` `ready()` checks only the direct needs (`r.jobs[k].Status == ""`); a need skipped at
plan time already has a status. `graph()` (`runner.go:777`) then reads ancestors that have not finished (`needResult` of a running job).
Fix idea: a job is ready when every ancestor in its graph is done (or a plan-skipped job becomes done only after its own needs are done).

Duplicate check: "skipped needs before", "transitive needs", "failure() ancestor": no match on sankalphs/lci or Sathvikar01/lci.

## 3. (low) A `workflow_call` output whose value is empty is dropped from `needs.<call>.outputs`; GitHub keeps the key with ""

- OS: both
- Fixture: `xk-min-calloutskip` (s1-s3 differ; s4 is the control: a call skipped by the caller's `if: false` gives `{}` on both).
  Also `xk-fuzz1` h07, h08 and `xk-fuzz2` r01, r48, r70.
- GitHub: s1 https://github.com/sankalphs/lci-difftest/actions/runs/47744632304 , s2 https://github.com/sankalphs/lci-difftest/actions/runs/47744632363 ,
  s3 https://github.com/sankalphs/lci-difftest/actions/runs/47744632340 , s4 https://github.com/sankalphs/lci-difftest/actions/runs/47744632460

```yaml
# _two.yml
on:
  workflow_call:
    inputs:
      skip: {type: boolean, default: false}
      set: {type: boolean, default: true}
    outputs:
      o: {value: "${{ jobs.inner.outputs.o }}"}
      q: {value: "${{ jobs.other.outputs.q }}"}
jobs:
  inner:
    if: ${{ !inputs.skip }}
    runs-on: ubuntu-latest
    outputs: {o: "${{ steps.s.outputs.o }}"}
    steps:
      - id: s
        run: if [ "${{ inputs.set }}" = "true" ]; then echo "o=x" >> "$GITHUB_OUTPUT"; fi
  other:
    runs-on: ubuntu-latest
    outputs: {q: "${{ steps.s.outputs.q }}"}
    steps: [{id: s, run: echo "q=y" >> "$GITHUB_OUTPUT"}]
# s3.yml (inner runs, sets no output); s1 uses with: {skip: true}
on: push
jobs:
  k: {uses: ./.github/workflows/_two.yml, with: {set: false}}
  d:
    needs: [k]
    if: ${{ always() }}
    runs-on: ubuntu-latest
    steps: [{run: "echo '[${{ needs.k.outputs.o }}][${{ needs.k.outputs.o == null }}][${{ toJSON(needs.k.outputs) }}]'"}]
```

Steps: `python findings/xk_tool.py local xk-min-calloutskip windows all` (and `wsl`), `gh`, `cmp`.

Expected (GitHub): s1 and s3 `{"o": "", "q": "y"}`; s2 (only job skipped, call result `skipped`) `{"o": ""}`. Every declared
`workflow_call` output is listed once the called workflow ran, also when its value is empty.

Actual (lci, both hosts): s1 and s3 `{"q": "y"}`; s2 `{}`. `needs.k.outputs.o` is "" and `== null` is true on both, so only
`toJSON(needs)` / `toJSON(needs.<call>.outputs)` and `.*` over them differ.
Plain job outputs are different on GitHub: an empty job output is left out (h03 `needs.a.outputs` has no `p`), and lci matches that.
So lci applies the plain-job rule to call outputs.

Likely cause: the outputs of the call result job (ADR 0078: "Its outputs are `on.workflow_call.outputs`") go through the same
empty-value filter as job outputs; runner call leg (`internal/runner/runner.go:516`, `callConclusion` at `runner.go:992` and the
call output mapping). GitHub keeps empty `workflow_call` outputs.

Duplicate check: "skipped called job outputs", "workflow_call outputs empty", "call outputs skipped", "reusable outputs missing key"
on sankalphs/lci and Sathvikar01/lci: no match. Closest: #36 (failed call outputs lost), #207 (toJSON unknown key "" vs null,
another context), S#686 (output without value passes loading). Could be a comment on #36.

## Known issues seen again (not reported)

- #36: outputs of a failed call are lost (`xk-fuzz1` h05, r34, r43, r56; `xk-fuzz2` r51).
- #39 / #66: skipped matrix job per leg, skipped call lists its jobs (compare collapses them).

## Ruled out (differences, not reported)

- Run conclusion `skipped` on GitHub when every job is skipped (`xk-fuzz1` r00/r10/r16, `xk-fuzz2` r62/r77); lci exits 0 with
  `ok: true`. lci has no skipped run state; a skipped run is neutral on GitHub too.
- `xk-fuzz1` h19 (fail-fast true without max-parallel): GitHub's passing leg finished before the failing leg; lci cancelled it. Timing only.

## Checked and matching (no finding)

GitHub values read from `out/xk-fuzz1/xk-gh.json` (lci gives the same on both hosts):
- h03, job `continue-on-error: true` that fails: API conclusion `failure`, `needs.a.result` = `success` (outputs kept), `b` (no if)
  runs, `c` (`failure()`) and `d` (`needs.a.result == 'failure'`) skipped, run `success`.
- h09, called job with `continue-on-error: ${{ inputs.coe }}` that fails: `k / inner` = failure, `needs.k.result` = `success` with
  outputs, `f` (`failure()`) skipped, run `success`.
- h10, fail-fast true + `max-parallel: 1`, leg 1 fails: legs 2/3 `cancelled`, `needs.m.result` = `failure`, `cancelled()` job and
  `needs.m.result == 'cancelled'` job skipped, run `failure`.
- h11, `continue-on-error: ${{ matrix.v == 2 }}` on the failing leg (fail-fast false): `needs.m.result` = `success`, run `success`.
- h12, the same expression on a passing leg only: `needs.m.result` = `failure`, run `failure`.
- h13, fail-fast true + `max-parallel: 1` and the failing leg 1 tolerated: legs 2/3 still run (`success`), result `success`.
- Also matching in all random cases: transitive ancestors through plain jobs (implicit `success()`, `failure()`, `!failure()`;
  h01, h15, h17), a needed job skipped by `if: false` (h02, h16), `contains(needs.*.result, ...)` (h04), a needed matrix job with one
  failing leg (h20), step `continue-on-error` outcome/conclusion and step status functions (h14, h18, h23), `job.status`, outputs
  of skipped and failed plain jobs, `needs.<call>.outputs` of a call skipped by its caller's `if:` (h06).
- `xk-win2/status.yml` on windows-latest (Windows host): pwsh `throw` and cmd `exit /b 3` with step continue-on-error, bash
  `exit 2`, step `failure()`/`always()` after them, `job.status`, outcome/conclusion; `b` (`if: always()`, job continue-on-error,
  pwsh `exit 5`) and its `toJSON(needs)`. `c`/`d` follow the failed `a` above `b`, so they say nothing about `b`'s continue-on-error.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xk-fuzz1 (83 cases) | 13 files differ: findings 1-3, #36, all-skipped run, h19 timing | same |
| xk-fuzz2 (80 cases) | 6 files differ: finding 3, #36, all-skipped run | same |
| xk-min-callanc | finding 1 (c1, c2); c3 MATCH | same |
| xk-min-earlyskip | finding 2 (e1); e2, e3 MATCH | same |
| xk-min-calloutskip | finding 3 (s1, s2, s3); s4 MATCH | same |
| xk-win | invalid fixture (`failure()` in `run:`, GitHub refused it too); replaced by xk-win2 | - |
| xk-win2 (harness, os matrix, windows-latest legs on the Windows host) | graph.yml: finding 1 (`after`); `late` MATCH (parallel 1); status.yml MATCH except #39 (`c` per leg) and toJSON key order (ADR 0117) | same (ubuntu legs) |