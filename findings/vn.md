# Findings VN: concurrency, timeouts and cancellation inside one run

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Every lci leg ran with `--parallel 1`, one leg at a time
(host memory low). So job-level groups never overlap in lci (ADR 0113, #197). Only these are compared: group and
`cancel-in-progress` evaluation, the deadlock check, and workflow-level groups (they still wait and cancel under
`--parallel 1`).

## 1. A concurrency group that evaluates to `''` runs green in lci with no gap; GitHub fails the job (job level) or the whole run (workflow level)

- OS: both (windows, linux).
- Severity: medium (silent false green: no gap, no error, `lci run` exits 0).
- Same fixture, second part (comment candidate on #129, not the headline): a `cancel-in-progress` that evaluates to a
  non-boolean at run time (string `'true'`, `'yes'`, number `1`). GitHub fails the job or the run, and lci runs it with the
  gap `unsupported:concurrency-expression`. The gap is ADR 0113 behaviour ("cannot be evaluated"). The #291 body calls
  this form "fail-closed already", so the orchestrator decides if it is a bug.
- Minimal fixture: `vn-min-concval` (branch `fx/vn-min-concval`). First seen in `vn-conc` (`jg.yml`: `gempty`, `cipstr`,
  `cipyes` = `'yes'`, `cipnum` = number `1`; GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48096673674,
  `needs.<job>.result` = `failure` for all four, `gblank` (`' '`) runs on both sides).
- Minimal workflows:

```yaml
# jg.yml (job level)
on: push
jobs:
  gempty:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    concurrency: ${{ matrix.os == 'nope' && 'x' || '' }}
    steps:
      - run: echo "DIFF::gempty=ran"
  cipstr:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    concurrency:
      group: vn-mincip-${{ matrix.os }}
      cancel-in-progress: ${{ matrix.os != 'nope' && 'true' || 'false' }}
    steps:
      - run: echo "DIFF::cipstr=ran"
# wfempty.yml (workflow level)
on: push
concurrency: ${{ github.event_name == 'nope' && 'x' || '' }}
jobs: {j: {runs-on: ubuntu-latest, steps: [run: echo ran]}}
# wfcip.yml (workflow level)
on: push
concurrency:
  group: vn-wfcip-grp
  cancel-in-progress: ${{ github.event_name == 'push' && 'true' || 'false' }}
jobs: {j: {runs-on: ubuntu-latest, steps: [run: echo ran]}}
```

- Steps to reproduce: `python harness/difftest.py all vn-min-concval`, or in a clone of `fx/vn-min-concval`:
  `lci run --json --parallel 1`.
- Expected (GitHub):
  - jg.yml, https://github.com/sankalphs/lci-difftest/actions/runs/48099854183: `gempty` and `cipstr` fail before any
    leg starts (no job rows), the run fails. Annotations:
    `Error when evaluating 'concurrency' for job 'gempty'. .github/workflows/jg.yml (Line: 10, Col: 18): Unexpected value ''`
    and `Error when evaluating 'concurrency' for job 'cipstr'. .github/workflows/jg.yml (Line: 21, Col: 27): Unexpected value 'true'`.
  - wfempty.yml, https://github.com/sankalphs/lci-difftest/actions/runs/48099854649: run `failure`, no jobs,
    `invalid input on acquire: GroupLeaseInput{PlanID: ..., GroupName: , RepoGlobalID: ...}`.
  - wfcip.yml, https://github.com/sankalphs/lci-difftest/actions/runs/48099854611: run `failure`, no jobs,
    `evaluate plan concurrency: Error when evaluating 'concurrency'. .github/workflows/wfcip.yml (Line: 6, Col: 23): Unexpected value 'true'`.
- Actual (lci, Windows and WSL): `lci run` exit 0. Every leg of `gempty`, `cipstr`, `wfempty/j` and `wfcip/j` is
  `success`. Gaps only for the `cancel-in-progress` cases:
  `{"kind": "concurrency", "job": "jg.yml/cipstr", "reason": "unsupported:concurrency-expression"}` and the same for
  `wfcip.yml/j`. The `''` group has no gap and no error.
- Likely cause (same code on main 554ce550):
  - `internal/runner/concurrency.go:149` (`legGroup`) and `internal/runner/wfconc.go:74`: `group == ""` after evaluation
    means "no group". `groupName` (`concurrency.go:82`) refuses only null, objects and 400+ characters (#291 fix). An
    expression that gives `''` is the same GitHub error as null (`Unexpected value ''`).
  - `concurrency.go:144` / `wfconc.go:68`: a `boolValue` error for `cancel-in-progress` (string `'true'`, `'yes'`,
    number `1`) gives the gap `ReasonConcurrencyUnevaluated` and the leg runs. ADR 0113 says: "A value that GitHub
    refuses fails the leg before its first step, code `setup.concurrency`". The value can be evaluated, but GitHub refuses it.
  - A blank group `' '` is not an error on GitHub (`gblank` runs). lci trims it to `''` (no group), and both sides run it.
- Duplicate check: #291 (closed) covers null, objects and 400+ characters, not `''` or `cancel-in-progress`. #162 covers
  a literal `''` group (load-time). #129 covers a literal non-boolean `cancel-in-progress` at load (`yes`, `${{ 'yes' }}`,
  `${{ 1 }}`; GitHub refuses the file). Here the values come from matrix/github at run time: GitHub fails the job or
  the run, not the file. The bodies and comments of #291, #162 and #129 do not name a group that evaluates to `''`
  (`gh issue view N --comments`). Sathvikar01/lci: nothing (`concurrency group empty`, `cancel-in-progress expression`).
  The `''` group is new; it could also be a comment on #291 (same check, same GitHub text as null).

## 2. Workflow-level concurrency groups that differ only in case cancel each other in lci; on GitHub they are separate groups (false red)

- OS: both (windows, linux).
- Severity: medium (false red: lci exit 1, a workflow `cancelled:concurrency` that runs on GitHub).
- Minimal fixture: `vn-min-wfcase` (branch `fx/vn-min-wfcase`). First seen in `vn-wfcase` with a same-case control pair.
- Minimal workflows (two files, one push):

```yaml
# wfa1.yml                                   # wfa2.yml: the same, name vn-wfa2, group VN-MINWFC-grp
name: vn-wfa1
on: push
concurrency:
  group: vn-minwfc-Grp
  cancel-in-progress: true
jobs:
  j:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - run: |
          echo "DIFF::wfa1=start"
          sleep 25
          echo "DIFF::wfa1=end"
        shell: bash
```

- Steps to reproduce: `python harness/difftest.py all vn-min-wfcase`, or in a clone of `fx/vn-min-wfcase`:
  `lci run --json --parallel 1`.
- Expected (GitHub): both runs `success`, and they ran at the same time. Runs
  https://github.com/sankalphs/lci-difftest/actions/runs/48099864339 and
  https://github.com/sankalphs/lci-difftest/actions/runs/48099864545. In `vn-wfcase` (runs 48096682855 `vn-wfa1` and
  48096682427 `vn-wfa2`), the jobs of both ran from 15:41:42 to 15:42:10-12 UTC. The control pair with the same group
  `vn-wfsame-grp` (`wfb1`/`wfb2`, runs 48096682507 / 48096682810) shows that `cancel-in-progress` works there: `wfb1`
  `cancelled` (its jobs ended after 1 s), `wfb2` `success`.
- Actual (lci, Windows and WSL): `wfa1.yml/j` is `cancelled`, reason `cancelled:concurrency`, with no steps. `wfa2` passes.
  lci exits 1. The control pair `wfb1`/`wfb2` matches GitHub.
- Likely cause: `internal/runner/wfconc.go:79` (main 554ce550): `workflowGroupPrefix + strings.ToLower(group)`. At 5b2d0a9,
  `concurrency.go:60` `groupName` lower-cases every group. ADR 0113 says "A workflow group is compared without case, as the
  docs say; no GitHub run tested its case". These runs test it: GitHub keeps the case, as it does for job groups (#101).
- Duplicate check: #101 (closed) is about job groups only. #211 is about Windows+WSL locks. #194 is about a shared
  `run_id`. Nothing on Sathvikar01/lci (`concurrency case workflow`). New.

## Fixtures

| fixture | windows | linux | GitHub run |
| --- | --- | --- | --- |
| vn-conc | dlsame diff (#195, fix not in 5b2d0a9); jg cases finding 1; jbool/ok/distinct/mp1/gblank/dlcase match | same | jg 48096673674, jtm 48096674425, dlcase 48096673649, dlsame 48096673747 |
| vn-wfcase | finding 2 (wfa pair); wfb control MATCH | same | 48096682855, 48096682810, 48096682507, 48096682427 |
| vn-steptm | 2 `end` marker diffs (#215) | same | 48096692847 |
| vn-min-concval | finding 1 | finding 1 | 48099854183, 48099854649, 48099854611 |
| vn-min-wfcase | finding 2 | finding 2 | 48099864339, 48099864545 |
| vn-min-steptmfrac | MATCH | 2 `el` timing bucket diffs (#215) | 48099875355 |
| vn-cancelpost | MATCH | MATCH | 48101980755 |

## Comment candidates

- **#291** (closed): finding 1 is the same check for a group that evaluates to `''` (same GitHub text `Unexpected value ''`),
  if the orchestrator prefers a comment to a new issue.
- **#129**: the run-time form of a non-boolean `cancel-in-progress` (finding 1, second part). Job level
  (`${{ matrix.os != 'nope' && 'true' || 'false' }}`, also `'yes'` and `1`): GitHub
  `Error when evaluating 'concurrency' for job 'cipstr'. ... Unexpected value 'true'`, and the job fails with no legs
  (run 48099854183). Workflow level: the run fails with no jobs (run 48099854611). lci runs it green, with only the gap
  `unsupported:concurrency-expression`.
- **#197** (low): matrix legs of one job in one group with `max-parallel: 1` (3 legs per OS, `vn-conc` `mp1`). GitHub runs
  them one by one, all `success` (run 48096673674). On main (554ce550), `serialGroups.note`
  (`internal/runner/concurrency.go:308-319`) gives every pair of legs of one job the gap `unsupported:concurrency-parallel-1`,
  also with `max-parallel: 1`. ADR 0113 says no GitHub run tested that case. This run shows that the gap is not
  needed there. 5b2d0a9 has no such gap, so this is a reading of the main code, not a test.

## Notes

- Not tested: a SIGTERM-ignoring child or a Windows console child at a job timeout (#215 decides the result); reusable
  workflow concurrency (#196); step `timeout-minutes` from null, negative, zero, object and `inputs.*` JSON values (still
  open from YE; lci sets no limit for all of them, so only a GitHub limit could differ); every job-group overlap case
  (`--parallel 1`).
- Harness: the runs used a scratch driver script (publish, then `win` and `linux` one fixture at a time,
  then `gh` and `compare`), not `difftest.py all`, to keep one lci leg at a time.
- No secrets, variables or environments were created. Logs: `findings/out_vn_1.log` .. `out_vn_3.log`.
- GitHub shows no job row for a job that fails at concurrency evaluation; the error text is only on the run page.

## Checked and matching

- Step `timeout-minutes` (vn-steptm, vn-min-steptmfrac): GitHub truncates a fraction to whole minutes, as lci does
  (ADR 0086). `0.6` (literal and `${{ matrix.os != 'nope' && 0.6 || 0 }}`) sets no limit (45 s sleep passes). `1.4`,
  `1.9` and `${{ ... && 1.9 || 0 }}` fire at 1 minute (step `failure`). A boolean from an expression (`${{ matrix.os != 'nope' }}`)
  sets no limit (65 s sleep passes, `success`).
- A node action post step runs under the step's `timeout-minutes` on GitHub too: main quick, post sleeps 65 s,
  `timeout-minutes: 1`: `post_start` only, the job fails on both sides (vn-steptm `t_post`).
- A composite action whose inner step has `timeout-minutes`: the step fails on both sides, and no inner step runs
  (`t_comp`). GitHub: `innertm/action.yml (Line: 11, Col: 7): Unexpected value 'timeout-minutes'` and
  `Failed to load ...action.yml`. In lci the step is also `failure`, with no `comp_start` marker.
- After a job timeout (`timeout-minutes: 1`, `sleep 75`), the post step of an earlier local node action runs
  (`qp_post=ran`), and an `if: cancelled()` step sees `job.status=cancelled`; job `cancelled` (vn-cancelpost `jt`).
- An outer `timeout-minutes: 1` on a composite step whose first inner step sleeps 65 s: no later inner step runs on
  either side (`always()`, `failure()`, `cancelled()` and default inner steps are all absent). The outer step is
  `failure/failure`, and job `failure` (vn-cancelpost `ct`; `c_end` printed on GitHub only, ignored as #215).
- Job `timeout-minutes` from a boolean expression: the job fails before its steps on both sides (`jbool`; GitHub no job row).
- Job groups from `${{ github.workflow }}-${{ matrix.os }}-${{ matrix.x }}` (distinct per leg): every leg runs.
- Matrix legs in one job group with `max-parallel: 1` (3 legs per OS): GitHub runs every leg one by one, all `success`;
  lci 5b2d0a9 the same, with no gap (see the #197 comment candidate for main).
- GitHub data only (5b2d0a9 has no deadlock check, #195 fix absent): a job group equal to the workflow group except for
  case (`vn-dlcase-Grp` / `vn-dlcase-grp`) is no deadlock on GitHub, and both legs pass (run 48096673649). This supports
  ADR 0113's untested rule that the deadlock check compares with case.
- A group of one blank (`' '`) from an expression: the job runs on both sides.

## Ruled out

- `vn-conc` `dlsame` (job group = workflow group): GitHub fails each leg (deadlock); lci runs it. This is #195. Its fix
  (PR #398, 653a9fac) is not in 5b2d0a9.
- `vn-steptm` `t_lit19`/`t_expr19` `end` marker (GitHub `end=1` but step `failure`): the GitHub runner sends SIGINT at
  60 s; bash waits for the running `sleep 65`, then echoes, then exits, and the step is still marked timed out. lci kills
  the tree at once. This is #215. With `sleep 75` (vn-min-steptmfrac), the GitHub Linux step ends at about 75 s (SIGTERM
  7.5 s after SIGINT kills bash; the orphan `sleep` keeps the pipe open), and lci ends at 60 s: the same #215.
- Job concurrency overlap cases (cancel of a running leg, pending replaced, fail-fast + `cancelled()` on overlapping legs)
  were not tested: lci ran with `--parallel 1` (memory), where job groups never wait or cancel (ADR 0113, #197).
- A job timeout while a child ignores SIGTERM: not run. lci kills at once (#215), so only timing could differ.
