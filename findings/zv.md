# Findings, prefix zv (concurrency semantics)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04).
Read first: ADR 0113 (concurrency groups), ADR 0035 (run-time control). Earlier rounds: p.md (case of job groups, #101),
e.md (`--parallel 1` never cancels, ruled out), y.md / zk.md (validation, #129 / #162 / #163).

## F1. The same group at the workflow and the job level: GitHub fails the job ("deadlock"); lci runs it, exit 0, no gap

- OS: both.
- Minimal workflow (simplified from the pushed `fixtures/zv-min-deadlock/.github/workflows/w.yml`, which uses the os matrix and `DIFF::` markers in every job; also `fixtures/zv-same`, with and without `cancel-in-progress`):
  ```yaml
  name: zv-min-deadlock-w
  on: push
  concurrency: zv-mdl-${{ github.ref }}
  jobs:
    x:
      concurrency: zv-mdl-${{ github.ref }}
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - run: echo "DIFF::x=ran"
          shell: bash
    ok:
      runs-on: ubuntu-latest
      steps:
        - run: echo ok
  ```
- Steps: `python harness/difftest.py all zv-min-deadlock` (or `lci run --json` in a repository with the file).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47726722429): both `x` legs end `failure` with no
  steps; annotation "Canceling since a deadlock was detected for concurrency group: 'zv-mdl-refs/heads/fx/zv-min-deadlock'
  between a top level workflow and 'x (windows-latest)'". The run is `failure`. A job `needs: x` + `if: always()` sees
  `needs.x.result == 'failure'` (zv-same, https://github.com/sankalphs/lci-difftest/actions/runs/47725647667; with
  `cancel-in-progress: true` the same: https://github.com/sankalphs/lci-difftest/actions/runs/47725647735).
- Actual (lci, both OSes): `x` runs and passes, exit 0, `ok: true`, no gap, no warning. False green.
- By design in part: ADR 0113 says "The group of a job and the group of a workflow are separate (`job:` and `workflow:`
  prefix). On GitHub the same name at both levels cancels the job; here it would make the run wait for itself." But lci does
  not report it, and GitHub fails the job (it does not cancel it). lci could fail the job (or add a gap) when the evaluated job group
  equals the group of its workflow.
- Likely cause: `internal/runner/concurrency.go:11-16` (`jobGroupPrefix` / `workflowGroupPrefix`), `legGroup` (`:67`), `wfconc.go:68`.
  No deadlock check exists anywhere in `internal/` (grep `deadlock`: no matches).
- Duplicate check: none on sankalphs/lci ("concurrency", "deadlock", "concurrency group"). Sathvikar01/lci: #59 (the feature),
  #775, #776 (other concurrency topics). Not a duplicate.

## F2. Reusable workflows: concurrency of a `uses:` caller job and of the called workflow is ignored (no deadlock failure, no group)

- OS: both.
- Minimal workflows (simplified from the pushed `fixtures/zv-min-deadlock` files `r.yml`+`called.yml` and `rj.yml`+`calledj.yml`; the pushed called jobs use the os matrix, `DIFF::` markers, and `calledj.yml` has a `name:`):
  ```yaml
  # r.yml: caller workflow group == called workflow group
  name: zv-min-deadlock-r
  on: push
  concurrency: zv-mdlc-${{ github.ref }}
  jobs:
    call:
      uses: ./.github/workflows/called.yml
  # called.yml
  name: zv-min-deadlock-called
  on: workflow_call
  concurrency: zv-mdlc-${{ github.ref }}
  jobs:
    inner: {runs-on: ubuntu-latest, steps: [{run: echo inner}]}
  # rj.yml: caller job group == called job group
  name: zv-min-deadlock-rj
  on: push
  jobs:
    call:
      concurrency: zv-mdlj-${{ github.ref }}
      uses: ./.github/workflows/calledj.yml
  # calledj.yml
  on: workflow_call
  jobs:
    inner:
      concurrency: zv-mdlj-${{ github.ref }}
      runs-on: ubuntu-latest
      steps: [{run: echo inner}]
  ```
- Expected (GitHub):
  - r.yml: run `failure`, the called jobs never start; annotation "Canceling since a deadlock was detected for concurrency group:
    'zv-mdlc-refs/heads/fx/zv-min-deadlock' between a top level workflow and 'call'"
    (https://github.com/sankalphs/lci-difftest/actions/runs/47726722381). A dependent `if: always()` job sees
    `needs.call.result == 'failure'` (zv-reuse r1, https://github.com/sankalphs/lci-difftest/actions/runs/47725642809).
  - rj.yml: `call / inner` legs `failure`, no steps; "... deadlock was detected for concurrency group: 'zv-mdlj-...' between 'call'
    and 'call / inner (windows-latest)'" (https://github.com/sankalphs/lci-difftest/actions/runs/47726722468; zv-reuse r2
    https://github.com/sankalphs/lci-difftest/actions/runs/47725642883).
- Actual (lci, both OSes): every called job runs and passes, exit 0, no gap. False green.
- Not documented: ADR 0113 does not mention reusable workflows.
- Likely cause: `internal/workflow/call.go:292` `expandCall` copies env, defaults, strategy, if and needs from the caller and the
  callee, but drops `caller.Concurrency` (the `uses:` job) and `callee.Concurrency` (the called workflow's workflow-level group).
  So no group of a call reaches the runner. See also F3.
- Duplicate check: none ("concurrency", "deadlock", "reusable concurrency"). Close: #182/#183 (other reusable call topics).

## F3. The workflow-level `concurrency:` of a called (reusable) workflow is ignored: two calls in one run both run (GitHub cancels one)

- OS: both. Same root cause as F2 (`expandCall` drops `callee.Concurrency`); the orchestrator may file F2+F3 as one issue.
- Minimal workflow (`fixtures/zv-min-calledwf`, flow style shortened from the pushed files; lci `--parallel 3`, so it is not the `--parallel 1` limit):
  ```yaml
  # r.yml
  name: zv-min-calledwf-r
  on: push
  jobs:
    k1: {uses: ./.github/workflows/called.yml}
    k2: {uses: ./.github/workflows/called.yml}
  # called.yml
  name: zv-min-calledwf-called
  on: workflow_call
  concurrency:
    group: zv-mcw-${{ github.ref }}
    cancel-in-progress: true
  jobs:
    inner:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - run: sleep 20; echo "DIFF::inner=done"
          shell: bash
  ```
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47726727922): `k1 / inner` legs pass; `k2 / inner`
  legs `cancelled`; annotation "Canceling since a higher priority waiting request for zv-mcw-refs/heads/fx/zv-min-calledwf exists";
  run `cancelled`. Also zv-reuse r4 (group with `${{ github.workflow }}`, which is the caller's name there):
  https://github.com/sankalphs/lci-difftest/actions/runs/47725642884 (`after` printed `needs` results `success-cancelled`).
- Actual (lci, both OSes): k1 and k2 run at the same time (20.5 s total) and pass, exit 0, no gap.
- Likely cause: `internal/workflow/call.go:292` `expandCall` (as F2); `internal/runner/wfconc.go:45` `wfGroup` reads
  `jb.w.Concurrency` of the top workflow only.
- Control: a job-level group inside a called workflow with `inputs.*` works (zv-reuse r3 with `--parallel 3` locally: one
  `same` call cancelled, the `other` call ran, as on GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47725642766).
- Duplicate check: none.

## F4. All workflows of one lci run share one `github.run_id`: groups with `${{ github.head_ref || github.run_id }}` cancel sibling workflows (false red)

- OS: both.
- Minimal workflows (`fixtures/zv-min-runid`, flow style shortened from the pushed files; e1.yml and e2.yml differ only in the name and marker):
  ```yaml
  name: zv-min-runid-e1
  on: push
  concurrency:
    group: zv-mri-${{ github.run_id }}
    cancel-in-progress: true
  jobs:
    j:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - run: sleep 15; echo "DIFF::e1=done"
          shell: bash
  ```
- Expected (GitHub): each workflow run has its own run id, so the groups differ and both pass:
  https://github.com/sankalphs/lci-difftest/actions/runs/47726733543, https://github.com/sankalphs/lci-difftest/actions/runs/47726733525.
  The common form `${{ github.head_ref || github.run_id }}` (zv-expr e1/e2) gives the same on a push:
  https://github.com/sankalphs/lci-difftest/actions/runs/47725638085, https://github.com/sankalphs/lci-difftest/actions/runs/47725638009.
- Actual (lci, both OSes; harness at the default `--parallel 1`, and a local Windows run with `--parallel 3` gives the same): `e1.yml/j` ends `cancelled:concurrency`, exit 1, `ok: false`. The push is red in lci and
  green on GitHub. Job-level groups with the same expression in two workflows (zv-expr f1/f2) pass on GitHub
  (https://github.com/sankalphs/lci-difftest/actions/runs/47725638193, .../47725638137); lci with `--parallel 3` cancels `f1` (local check);
  with `--parallel 1` they do not overlap and pass.
- Likely cause: one run id for the whole lci run: `internal/runner/runner.go:496` `base.Github.RunID = NumericRunID(r.opt.RunID)`
  and `internal/runner/wfconc.go:51` (same for the workflow group). ADR 0032 documents one `GITHUB_RUN_ID` per lci run, but not this
  effect on groups. A fix could give each workflow of a run its own id (for example the run number plus a per-workflow suffix).
- Duplicate check: none on sankalphs/lci ("run_id", "GITHUB_RUN_ID"). Close: #188 (leg cache and run_id). Sathvikar01/lci: #98
  (concurrent lci runs got the same GITHUB_RUN_ID; fixed), #804 (cached job returns an old run_id). Not a duplicate.

## F5. (low, documented) With the default `--parallel 1`, job-level groups never wait or cancel, and lci says nothing: exit 0 where GitHub cancels jobs

- OS: both.
- Minimal workflow (`fixtures/zv-min-par1/.github/workflows/p.yml`, as pushed; no `lci_args`, so `--parallel 1`):
  ```yaml
  name: zv-min-par1
  on: push
  jobs:
    mx:
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
          n: [1, 2, 3]
      runs-on: ${{ matrix.os }}
      concurrency: zv-mp1-${{ github.ref }}-${{ matrix.os }}
      defaults:
        run:
          shell: bash
      steps:
        - run: sleep 20; echo "DIFF::mx_${{ matrix.n }}=done"
    agg:
      needs: mx
      if: always()
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      defaults:
        run:
          shell: bash
      steps:
        - run: echo "DIFF::agg_mx=${{ needs.mx.result }}"
  ```
- Steps: `python harness/difftest.py all zv-min-par1`; or `lci run --json` in a repository with the file.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47727592680): per OS one of the 3 legs is `cancelled`
  (the pending leg replaced by a newer one); `agg` prints `agg_mx=cancelled`; run `cancelled`.
- Actual (lci, both OSes): the 3 legs run one after another and pass, `agg_mx=success`, exit 0. A local run on Windows shows
  `result.gaps: []`, `result.warnings: []`, no notes.
- Larger fixture `fixtures/zv-job2` (default `--parallel 1`) and its twin `fixtures/zv-jobp2` (`--parallel 3`), same workflow: matrix legs that
  share a job group (with and without `cancel-in-progress`), a long `hold` job, a `mid` job that waits in the group and is replaced by a
  later `last` job, and dependents of `mid` (`if:` default / `always()` / `cancelled()` / `!cancelled()` / `failure()`), and an
  `always()` aggregator that prints `needs.*.result`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47726710075): `mid` cancelled, one `mx` leg cancelled,
  two `mxc` legs cancelled; annotations "Canceling since a higher priority waiting request for zv-job2-ch-... exists"; `d_default`
  skipped; `d_always` sees `cancelled`; aggregator `contains(needs.*.result, 'cancelled')` is `true`; run `cancelled`.
- Actual (lci `--parallel 1`, both OSes): all jobs pass, `d_default` runs, aggregator sees `success` for `mid`/`mx`/`mxc`, exit 0,
  no gap and no warning.
- With `--parallel 3` (zv-jobp2, https://github.com/sankalphs/lci-difftest/actions/runs/47726716090) lci matches GitHub: same counts of
  cancelled legs (only which leg is cancelled differs: GitHub's leg order is not fixed), same `needs.*.result`, `cancelled()` false,
  `!cancelled()` true in dependents. lci exit 1 there; GitHub's run is `cancelled`.
- By design: ADR 0113 "With `--parallel 1` two legs never overlap, so `cancel-in-progress` has no effect there" (e.md ruled it out). The
  gap here is that lci does not report it: no coverage gap or warning for a job group that would interact on GitHub. lci could add a
  gap (kind `concurrency`) when two legs of one run evaluate to the same job group and `--parallel` is 1.
- Likely cause: `internal/runner/concurrency.go` `arrive` is called only when a slot is free; nothing records that a group was shared.
- Duplicate check: none. Close: e.md "Ruled out"; Sathvikar01/lci #775/#776 (other concurrency topics).

## Ruled out / matches

- Workflow-level groups shared by workflows of one push (`zv-wf`): GitHub and lci agree in counts. Group a (3 workflows, wait):
  one cancelled, two ran; group b (3, cancel-in-progress): two cancelled, one ran; group c (2, wait): both ran. Which workflow is
  cancelled differs (GitHub start order is not fixed; lci uses plan order). GitHub's runs cancelled while pending have no jobs; lci lists
  their jobs as `cancelled:concurrency`. A local Windows run with `--parallel 3` gives the same result as the harness run at
  `--parallel 1` (workflows enter their groups up front, `wfconc.go:94`), so workflow-level groups do not depend on `--parallel`.
- `github.workflow` inside a called workflow is the caller's name on both sides (zv-reuse r3 marker `in_wf=zv-reuse-r3` matched for
  the legs that ran).
  Annotations "Canceling since a higher priority waiting request for zv-wf-a-... exists": lci makes none (#99 covers runner-made annotations).
- lci exit code for a run with only concurrency cancels: exit 1, `ok: false`, the error says "N of M jobs failed" (a cancelled job is
  counted as failed). GitHub's run conclusion is `cancelled`, not `failure`. Not reported: GitHub also shows a red X.
- `github.workflow` in a group: two workflows with the same `name:` share the group on both sides (zv-expr s1/s2: one cancelled); a
  workflow without `name:` gets its path (zv-expr noname marker matches). `matrix.*` in a job group: separate groups on both sides.
- `needs` after a concurrency-cancelled job (zv-jobp2): `needs.x.result == 'cancelled'`, matrix job with one cancelled leg gives
  `cancelled`, `cancelled()` false and `!cancelled()` true in the dependent, default `if:` skips: lci matches GitHub.
- Status functions inside a step `run:` (`${{ cancelled() }}`): GitHub refuses the file ("Unrecognized function: 'cancelled'"), lci
  refuses it too (`Unknown Function Call cancelled`). zv-job / zv-jobp were refused on both sides; zv-job2 / zv-jobp2 are the fixed copies.
  For a one-line `run:` lci names the wrong key ("Unknown Property shell"), covered by #167.
- `inputs.*` in a job group inside a called workflow: works with `--parallel 3` (see F3 control).
- Skipped dependents (`d_cancelled`, `d_failure`, and `d_default` in zv-jobp2) appear "only in lci": GitHub lists a skipped matrix
  job once, unexpanded (#39), and the harness drops it; the 14 GitHub jobs per OS in zv-jobp2 confirm they were skipped there.

## Fixtures run

| fixture | windows | linux | GitHub run(s) |
|---|---|---|---|
| zv-wf | 6 diffs (which workflow is cancelled; counts match) | same | 47725621777 ... (9 runs) |
| zv-job | refused on both sides (status function in run:) | same | 47725627073 |
| zv-jobp (`--parallel 3`) | refused on both sides | same | 47725631265 |
| zv-expr | diffs (F4) | diffs (F4) | 47725638085, 47725638009, ... |
| zv-reuse | diffs (F2, F3; r3 `--parallel 1` limit) | same | 47725642809, 47725642883, 47725642884, 47725642766 |
| zv-same | diffs (F1) | diffs (F1) | 47725647667, 47725647735 |
| zv-job2 | diffs (F5) | diffs (F5) | 47726710075 |
| zv-jobp2 (`--parallel 3`) | counts match (leg order only) | same | 47726716090 |
| zv-min-deadlock | diffs (F1, F2) | diffs (F1, F2) | 47726722429, 47726722381, 47726722468 |
| zv-min-calledwf (`--parallel 3`) | diffs (F3) | diffs (F3) | 47726727922 |
| zv-min-runid | diffs (F4) | diffs (F4) | 47726733543, 47726733525 |
| zv-min-par1 | diffs (F5) | diffs (F5) | 47727592680 |
