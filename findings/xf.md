# Findings xf: step and job timeouts, cancellation, process trees

lci version: Windows `0.0.0-dev+5b2d0a9`, WSL `0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9).
Fixtures are made by `findings/xf_gen.py` (`python findings/xf_gen.py <fixture>`).

## 1. A timeout or cancel kills the step at once; GitHub first sends SIGINT/SIGTERM (Linux) or Ctrl-C (Windows), so `trap` handlers and pwsh `finally` blocks do not run in lci

- OS: both
- Fixture: `xf-min-cancel-signal` (also `xf-step`, `xf-job`, `xf-ff`, `xf-comp`, `xf-proc`)
- Minimal workflow:

```yaml
on: push
defaults: { run: { shell: bash } }
jobs:
  sig:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: trap
        timeout-minutes: 1
        continue-on-error: true
        run: |
          f="$RUNNER_TEMP/sig_trap"; : > "$f"
          trap 'echo int >> "$f"' INT
          trap 'echo term >> "$f"' TERM
          for i in $(seq 12); do sleep 10 & wait $!; done
      - id: fin
        timeout-minutes: 1
        continue-on-error: true
        shell: pwsh
        run: |
          Set-Content "$env:RUNNER_TEMP/sig_fin" ''
          try { Start-Sleep -Seconds 120 } finally { Add-Content "$env:RUNNER_TEMP/sig_fin" 'finally' }
      - id: deaf                 # ignores INT and TERM
        timeout-minutes: 1
        continue-on-error: true
        run: |
          date +%s > "$RUNNER_TEMP/t_deaf"
          trap '' INT TERM
          sleep 100
      - if: always()
        run: |   # prints the trap file, the finally file and the seconds the deaf step ran
```

- Reproduce: `python harness/difftest.py all xf-min-cancel-signal`, or clone `fx/xf-min-cancel-signal` and run `lci run --json`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737391303):
  - `finally=,finally,` on both OS: pwsh gets Ctrl-C/SIGINT and runs its `finally` block.
  - Linux: `trap=int,`. The bash INT trap runs at the timeout. No run shows `term`: the step ends soon after the INT trap.
  - The step that ignores the signals runs past the timeout: 75 s on Linux and 68 s on Windows. The order SIGINT, about 7.5 s, SIGTERM, about 7.5 s, kill (Linux) and Ctrl-C, about 7.5 s, kill (Windows) is inferred from these timings, not seen directly.
  - Windows: the Git-bash INT trap file is empty on GitHub too (MSYS bash does not see the console Ctrl-C as a trap). On Windows only the pwsh `finally` and the timing differ.
  - Linux: the same happens at a job timeout and at a fail-fast cancel: `jt_trap=int,` (xf-job, run 47736312153), `ff_trap=int,` (xf-ff, run 47736322591), `cjt_trap`/`cst_trap=int,` inside a composite (xf-comp, run 47736327638). For these cases the evidence is Linux only. xf-step (run 47736307278): the Windows bash step ran 68 s.
- Actual (lci, both hosts): `finally=,` `trap=` (empty), `deaf_elapsed=lt64`. lci kills the tree at exactly 60 s. Outcomes and conclusions match (`failure`/`cancelled`).
- Impact: cleanup in `trap ... INT/TERM`, pwsh `try/finally`, and SIGINT handlers in tools (test runners that write partial reports, servers that flush) runs on GitHub and is silently skipped in lci. Timing: a step that ignores the signals gets 7.5 to 15 s more on GitHub.
- Windows side effect (low, observed, cause not proven): `xf-proc` (run 47736336772): `nohup sleep 291 &` (Git bash) from step 1 is alive in the step before the timeout on both sides. About 75 s later, after a later step timed out, it is gone on GitHub (`after_bg_nohup=0`, also the signal-ignoring `after_bg_ignore=0`) but alive in lci (`1`). Same in `xf-jobproc` after a job timeout (run 47736341444, `cl_nohup`/`cl_ignore` GitHub 0, lci 1). A `Start-Process` pwsh (own console) lives on both sides. No control separates the timeout from the elapsed time; a likely cause is the Ctrl-C to the shared console.
- Likely cause: `internal/proctree/proctree_unix.go:51-57` (`Kill` sends SIGKILL to the group) and `internal/proctree/proctree_windows.go:105-117` (`TerminateJobObject`), set as `cmd.Cancel` (`proctree_unix.go:34`, `proctree_windows.go:61`). `internal/executor/local.go:213` sets only `WaitDelay`. This is the documented design: ADR 0030 line 22 says "A timeout or Ctrl-C (context done) kills the tree at once", and ADR 0035 says "A timeout kills the process tree". GitHub contradicts that design: it signals first and kills later.
- Duplicate check: searched "SIGINT", "trap timeout", "grace", "SIGKILL", "finally timeout" on sankalphs/lci and Sathvikar01/lci. No match. Related but different: #72 (exit code of a signal), #73 (setsid orphan), h.md "Ruled out" (children of a timed-out step are killed: ADR 0035).
- Worth an issue: yes.

## 2. A job timeout or fail-fast cancels a running `if: always()` step; GitHub lets it finish

- OS: both
- Fixture: `xf-min-always-running` (also `xf-order` job `fail_then_to`)
- Minimal workflow:

```yaml
on: push
defaults: { run: { shell: bash } }
jobs:
  jt:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    timeout-minutes: 1
    steps:
      - id: cl
        if: always()
        run: |
          sleep 80
          echo end > "$RUNNER_TEMP/jt_cl"
      - if: always()
        run: |
          echo "DIFF::jt_cl=${{ steps.cl.outcome }}/${{ steps.cl.conclusion }}"
          echo "DIFF::jt_cl_file=$(cat "$RUNNER_TEMP/jt_cl" 2>/dev/null)"
  ffl:                         # ffw: the same on windows-latest
    runs-on: ubuntu-latest
    strategy: { matrix: { k: [fail, slow] } }
    steps:
      - if: matrix.k == 'fail'
        run: sleep 20; exit 1
      - id: cl
        if: always() && matrix.k == 'slow'
        run: |
          sleep 60
          echo end > "$RUNNER_TEMP/ff_cl"
      - if: always() && matrix.k == 'slow'
        run: echo "DIFF::ff_cl=${{ steps.cl.outcome }}/${{ steps.cl.conclusion }}"
```

- Reproduce: `python harness/difftest.py all xf-min-always-running` (`.lci.yml` `parallel: 3`, so both fail-fast legs run at once).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737396492): the `cl` step runs to its end after the job timeout and after the fail-fast cancel: `jt_cl=success/success`, `jt_cl_file=end`, `ff_cl=success/success`, `ff_cl_file=end`. The job and the leg are still `cancelled`. In xf-order (run 47736317085) an `always()` cleanup step that started after a failure ran 120 s in a job with a 1-minute timeout (`ft_cleanup=success/success`, `ft_trap=end,`).
- Actual (lci, both hosts): `cl` is `cancelled` (`cancelled:timeout` / `cancelled:fail-fast`) at the timeout or the fail-fast cancel, the file is not written. Job results match (`cancelled`).
- Impact: a cleanup or report step (`if: always()`) that is running when the job times out is cut off in lci; on GitHub it completes and its outputs exist.
- Likely cause: `internal/runner/step.go:105-111`. A step runs under `lr.legCtx` when the leg was not yet cancelled at the step start, so the job timeout or fail-fast kills it. This is the documented design: ADR 0035 says "Job: ... A timeout kills the running step and cancels the leg". GitHub contradicts it for `always()` steps. The data (a running `always()` step survives; a running default-`if` step is cancelled, xf-job/xf-order) is consistent with the GitHub runner (StepsRunner) evaluating the `if:` of the running step again at the job cancel, with status cancelled, and cancelling the step only when it becomes false. The re-evaluation rule itself is not shown by a run (for example an `if: failure()` step running at the cancel was not tested). lci could do the same when legCtx ends: evaluate `if:` with `job.status = cancelled`; if true, move the step to `lr.root`. (GitHub's job cancel timeout, about 5 min, still limits it; not measured.)
- Duplicate check: searched "always step job timeout", "running step job timeout", "cancel timeout always" on both repos. Related, not the same: Sathvikar01#624 (composite step timeout and inner always() steps), Sathvikar01#95.
- Worth an issue: yes.

## 3. `job.status` inside a composite action stays `success` after the job timeout; GitHub gives `cancelled`

- OS: both
- Fixture: `xf-min-comp-jobstatus` (also `xf-comp` job `cjt`)
- Minimal workflow:

```yaml
# .github/actions/jscomp/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: sleep 90
    - if: always()
      shell: bash
      run: echo "DIFF::inner_job_status=${{ job.status }}"
# workflow
on: push
jobs:
  cjt:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    timeout-minutes: 1
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/jscomp
      - if: always()
        shell: bash
        run: echo "DIFF::outer_job_status=${{ job.status }}"
```

- Reproduce: `python harness/difftest.py all xf-min-comp-jobstatus`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737403155): `inner_job_status=cancelled`, `outer_job_status=cancelled`.
- Actual (lci, both hosts): `inner_job_status=success`, `outer_job_status=cancelled`. In xf-comp the inner `if: cancelled()` step runs on both sides (`cjt_c_cancelled=ran`), so only the `job.status` value is wrong.
- Likely cause: `internal/runner/action.go:259-260`. `composite` copies the parent job status into `cc.ParentJobStatus` once, when the composite starts. A job timeout or fail-fast during the composite does not update it. GitHub's runner sets the job status to cancelled at the cancel, and `job.status` inside the action reads it.
- Duplicate check: searched "composite job.status", "job.status composite cancelled". Sathvikar01#129 (closed, a composite replaced the parent job status) is a different bug, fixed.
- Worth an issue: yes (low priority).

## 4. (extends #36) Outputs of a called workflow whose job timed out are lost

- OS: both. Fixture `xf-reuse`, run https://github.com/sankalphs/lci-difftest/actions/runs/47736332214.
- The called job `inner` (timeout 1 min) sets output `o=set`, then times out (`cancelled`). GitHub: `needs.call.outputs.o=set` in the next job; lci: empty. The call job is also listed as `skip:if-false` in lci. This is #36 (failed call) with a cancelled call. Suggest a comment on #36, no new issue.

## Ruled out / matched (no diff)

- Step timeout: outcome/conclusion `failure/failure` (no `continue-on-error`) and `failure/success` (with it); `job.status=failure`; `steps.x.outcome == 'cancelled'` false; default-`if` later steps skipped; `failure()`, `!cancelled()`, `success() || failure()` run; `cancelled()` skipped; job `failure`; with `continue-on-error` the default step runs and the job is `success`. `lci run` exit 0 when only a `continue-on-error` step times out (xf-proc, xf-min-cancel-signal), else 1.
- Job timeout: running step `cancelled/cancelled` (`steps.x.outcome == 'cancelled'` true: ADR 0035 "reads as success" gap and Sathvikar01#153 are fixed), later default steps `skipped`, `cancelled()` and `always()` steps run, `failure()` and `!cancelled()` skipped, job `cancelled`, `needs.x.result=cancelled`, `contains(needs.*.result,'cancelled')` true, dependent jobs with default `if`, `if: failure()`, `if: cancelled()` all skipped. Step fails after the job timeout (`to_then_fail`): job still `cancelled`. An `always()` step that starts after the timeout runs 30 s to its end on both sides (`long_cleanup`).
- Posts: `post-if` default (always) runs on success, failure, timeout and fail-fast legs; `post-if: success()` only on green legs; `failure()` on the step-timeout and failed legs; `cancelled()` on the job-timeout and fail-fast-cancelled legs. No post ran before the last main step. Order matches.
- Fail-fast (with `parallel: 3`): the running leg is `cancelled`, its step `cancelled/cancelled`, `always()`/`cancelled()` steps run, `needs.ff.result=failure`. Missing fail-fast annotation is #99.
- Composite step timeout (`cst`): composite `failure/failure`; inner `always()`/`failure()`/`cancelled()` steps do not run on GitHub either.
- `timeout-minutes` on a step inside a composite `action.yml` (xf-comp-tm, run 47738200887): GitHub fails the step at load ("Unexpected value 'timeout-minutes'"), and lci fails it too, so the outer step is `failure/success` with `continue-on-error`.
- Reusable called job timeout: `needs.call.result=cancelled`, inner `job.status=cancelled`, inner step timeout with `continue-on-error` `failure/success`: match.
- Processes: background `nohup` / signal-ignoring / `Start-Process` processes of a step survive to later steps on both sides; a step that leaves `sleep 25 &` without redirection ends at once on both sides (WaitDelay). At leg end lci kills all of them (next job: all 0, positive control 1), also after a job timeout. Children of the timed-out step are killed by lci and alive on GitHub Linux (`cl_slowchild` 1 vs 0): ADR 0035, already in h.md "Ruled out".
- Timing: lci ends a step or a job exactly at its timeout (job-timeout runs take 60.1-61.4 s), no overshoot. GitHub overshoots only by the signal grace (finding 1).
- `lci run` result (`lci status --json` in the Windows work clones): `ok` is false for every fixture with a failed or cancelled job and true for xf-proc and xf-min-cancel-signal (only `continue-on-error` step timeouts). GitHub run colours agree.
- Leftovers, main evidence: the `next_*` markers in `pt_after` / `jp_after` (xf-proc, xf-jobproc) are 0 on both hosts with a positive control `next_ctl=1`, so lci killed every leftover process at leg end, also after a job timeout. In addition, after each harness run, `pgrep -af sleep` in WSL and a `Win32_Process` command-line search on Windows found no leftover process. Nothing was killed by hand.

## Fixtures run

| fixture | windows | linux | GitHub run |
| --- | --- | --- | --- |
| xf-step | 2 diffs (finding 1) | 2 diffs (finding 1) | 47736307278 |
| xf-job | MATCH | 1 diff (finding 1) | 47736312153 |
| xf-order | 4 diffs (finding 2, 1) | 4 diffs (finding 2, 1) | 47736317085 |
| xf-ff | MATCH | 1 diff (finding 1) | 47736322591 |
| xf-comp | 1 diff (finding 3) | 3 diffs (finding 3, 1) | 47736327638 |
| xf-reuse | 3 diffs (#36, OS-skip noise) | 3 diffs (#36, OS-skip noise) | 47736332214 |
| xf-proc | 2 diffs (finding 1, Windows side effect) | MATCH | 47736336772 |
| xf-jobproc | 2 diffs (finding 1, Windows side effect) | 1 diff (ADR 0035) | 47736341444 |
| xf-min-cancel-signal | 2 diffs (finding 1) | 3 diffs (finding 1) | 47737391303 |
| xf-min-always-running | 2 jobs differ (finding 2) | 2 jobs differ (finding 2) | 47737396492 |
| xf-min-comp-jobstatus | 1 diff (finding 3) | 1 diff (finding 3) | 47737403155 |
| xf-comp-tm | MATCH | MATCH | 47738200887 |
