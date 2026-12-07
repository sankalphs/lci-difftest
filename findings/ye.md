# Findings YE: timeouts, cancellation and failure propagation

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL).

## 1. Job `cancel-timeout-minutes` is ignored: after a job timeout, `if: always()` cleanup steps run with no limit; GitHub kills the job `cancel-timeout-minutes` after the cancel

- OS: both (windows, linux).
- Fixtures: `ye-canceltm` (jobs `ct1_*` literal 1, `ctx_*` `${{ fromJSON('1') }}`, control `ct0_*` without the key), minimal `ye-min-canceltm` (branch `fx/ye-min-canceltm`).
- Minimal workflow (`fixtures/ye-min-canceltm/.github/workflows/ct.yml`, `src/work.py N` sleeps N seconds):

```yaml
on: push
jobs:
  ct:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    timeout-minutes: 1
    cancel-timeout-minutes: 1
    steps:
      - uses: actions/checkout@v4
      - run: python src/work.py 100
      - if: always()
        run: |
          echo "DIFF::clean_start=1"
          python src/work.py 150
          echo "DIFF::clean_end=1"
```

- Steps to reproduce: `python harness/difftest.py all ye-canceltm` (or `ye-min-canceltm`), or in a clone of the branch: `lci run --json`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47803291276): `ct1_l` started 10:45:34 and ended 10:47:34 (exactly 2:00 = 1 min job timeout + 1 min cancel timeout). The job timeout cancels step 3 at 10:46:46; the `always()` step 4 starts at 10:46:46 and is killed when the job ends at 10:47:34, 1 minute after the job timeout (10:46:34), so the limit counts from the timeout. Step 4 has no conclusion (`in_progress`, `completed_at: null` in the jobs API). Later steps and the checkout post step never run (`pending`). GitHub uploads no step log for the job (0 lines); annotation `The job has exceeded the maximum execution time of 1m0s`. Same for `ct1_w`, `ctx_l`, `ctx_w` (expression form). Control `ct0_*` (default cancel timeout, 5 min): the 150 s cleanup runs to its end (`clean_end=1`), so the kill comes only from `cancel-timeout-minutes`.
- Actual (lci, both hosts): `ct1_*` and `ctx_*` behave like the control. The cleanup step runs 150 s to its end (`clean_start=1`, `clean_end=1`, step `success`), and the next `always()` step runs (`after=success/cancelled`). The job is `cancelled` (`cancelled:timeout`) on both sides, so only the step results and the run time differ. lci reports no gap or warning for the key (`gaps: []`), so this is a silent contract gap.
- Minimal fixture (`ye-min-canceltm`, https://github.com/sankalphs/lci-difftest/actions/runs/47815717097): on GitHub the cleanup step has no conclusion and no `clean_start`/`clean_end` marker in a log, on both OSes. In lci the cleanup step is `success` with `clean_start=1` and `clean_end=1`, and the run takes 212 s (Windows) / 210 s (WSL) = 60 s + 150 s.
- Impact: a cleanup step that hangs after a job timeout (for example a stuck `docker compose down` or upload) runs without limit in lci. The GitHub docs give a default limit of 5 minutes after the cancel. I did not measure that default; the control shows only that 150 s is within it. The step and log results differ from GitHub: lci reports a `success` cleanup and runs later `always()` steps that GitHub never runs.
- Likely cause: `cancel-timeout-minutes` appears only in `internal/act/schema/workflow_schema.json` (accepted at load). No Go code reads it (`grep -rn cancel-timeout internal --include=*.go` finds nothing). After a job timeout, `internal/runner/step.go:109-111` runs `always()` steps on `lr.root` with no deadline. ADR 0035 describes the job timeout, but not a cancel timeout. No ADR mentions `cancel-timeout-minutes`.
- Duplicate check: `gh issue list --state all --search "cancel-timeout-minutes"` on sankalphs/lci finds only #293 (a literal `${{ '5' }}` value passes the load check: a different topic). On Sathvikar01/lci it finds nothing about this key. #216 is the opposite case: a running `always()` step is cut off at the job timeout. Here the `always()` step starts after the timeout, and lci gives it no limit. New.

## 2. (comment on #99) Runner-made timeout annotations are missing: step timeout, job timeout, and a bad step `timeout-minutes` value

- OS: both. Fixtures `ye-steptm2` (run https://github.com/sankalphs/lci-difftest/actions/runs/47803283235) and `ye-canceltm` (run 47803291276). Tool: `python findings/o_annot_cmp.py ye-steptm2 ye-canceltm`.
- GitHub makes these error annotations; lci makes none (0 annotations in `result.json`):
  - Step timeout: `The action 'Run sleep 100' has timed out after 1 minutes.` (`real_*`), and `The action 'Run ./.github/actions/sleepy' has timed out after 1 minutes.` (`node_*`, local node action).
  - Job timeout: `The job has exceeded the maximum execution time of 1m0s` (every `ct*` job).
  - A step `timeout-minutes` expression that gives no number (`${{ env.T }}` = `'1'`, `${{ steps.x.outputs.t }}`, `''`, `fromJSON('')`): two errors per step, `The template is not valid. .github/workflows/steptm.yml (Line: 276, Col: 26): Unexpected value '1'` and `An error occurred when attempting to determine the step timeout.`.
- lci finds the same 14 bad values on the same steps and stores the text only in the step `error` field of `result.json` (for example `timeout-minutes: the expression gives the string "1", not a number`, `the step timed out after 1 minutes (timeout-minutes)`). The step results match: the step runs with no step limit, and the outcome is `success`. Only the annotations differ.
- Duplicate check: the body and comments of #99 do not name timeout annotations (`grep "timed out|maximum execution|step timeout"` finds nothing). Add this as new evidence to #99.

## Checked and matching (lci = GitHub on both hosts unless noted)

Values are from the GitHub runs listed in the table at the end. "a/b/c" = `job.status`/`steps.s.outcome`/`steps.s.conclusion`.

- **fail-fast** (`ye-ff`, `--parallel 12`, a full chain for each OS):
  - `fail-fast: true` + `max-parallel: 1`, legs `[bad, g1, g2]`: `bad` failure, `g1`/`g2` `cancelled` with no steps. Legs `[g1, bad, g2]`: `g1` success, `bad` failure, `g2` cancelled. `fail-fast: false` + `max-parallel: 1`: every leg runs. `needs.X.result=failure`.
  - A leg with job `continue-on-error: ${{ matrix.k == 'bad' }}` that fails does not trigger fail-fast. The other leg ends `success`, and `needs.coe.result=success`. A dependant with the default `if` runs.
  - `fail-fast: ${{ github.event_name != 'push' }}` (false): the slow leg finishes.
  - A step timeout in one leg (`timeout-minutes: ${{ matrix.k == 'to' && 1 || 10 }}`) is a failure: the leg is `failure/failure/failure`, and the other leg is cancelled (`cancelled()` step runs, `cancelled/cancelled/cancelled`).
  - A job timeout in one leg (job `timeout-minutes` from a matrix expression) does NOT trigger fail-fast: the timed-out leg is `cancelled`, the slow leg ends `success`, `needs.jobto.result=cancelled`.
  - Aggregate `needs.X.result` with `fail-fast: false`: failure + cancelled + success = `failure`, cancelled + success = `cancelled` (a dependant with the default `if` is skipped), failed `continue-on-error` leg + success = `success`.
- **Step timeout values** (`ye-steptm2`): literal `0.05`, `0.9`, `0`, `-1` set no limit (the step runs and passes). `${{ matrix.t }}` (1), `fromJSON(env.T)` and `fromJSON(steps.mk.outputs.t)` work. A string from `env`/`steps` outputs, `''`, `fromJSON('')`, a missing output and `steps.x.outputs.none || null` give an error, and the step runs with no step limit and passes (`success/success`, `job.status=success`). Note: a generator slip left `V_NULL`/`V_TRUE`/`V_FALSE`/`V_NEG`/`V_ZERO`/`V_BIG`/`V_OBJ` unset, so those cases tested `fromJSON('')` (an error on both sides), not null/bool/number JSON. Not tested: step `timeout-minutes` from a null, boolean, negative, zero, large or object JSON value, and from `inputs.*`. A real difference there would need a sleep over 60 s. I did not rerun because host memory was low.
  - A real step timeout with `continue-on-error: ${{ matrix.t == 1 }}`: `failure/success`, the next default step runs, job `success`.
  - A local node20 action with a post step that times out: `failure/failure`, and the post step runs (`post=ran`). The `main_end` marker is absent on both sides.
- **Job results** (`ye-jobres`): job `continue-on-error: true` (literal or `${{ github.ref_name != '' }}`) with a failing step: the job is `failure` and `needs.X.result=success`; dependants with the default `if` run, and `failure()`/`cancelled()` dependants are skipped. `continue-on-error: true` with a job timeout: job `cancelled`, `needs.X.result=cancelled`, and the default dependant is skipped. A job `timeout-minutes: ${{ fromJSON(needs.src.outputs.t) }}`: cancelled at 1 min. Called workflow `timeout-minutes: ${{ inputs.t }}` (number input): inner job `cancelled`, inner `job.status=cancelled`, `needs.call.result=cancelled`. Chain a(failure) → b(skipped) → c: `always()`, `failure()` and `!cancelled()` run (`needs.b.result=skipped`, `job.status=success`), and `success()`/`cancelled()` are skipped. In the reporter: `contains(needs.*.result, 'failure')/'cancelled'` = `true/true`, `job.status=success`.
- **Concurrency in one run** (`ye-conc`, `--parallel 12`, entrants staggered with `needs`): three entrants with no `cancel-in-progress`: the first `success`, the pending second `cancelled` (no steps), the newest `success`. `cancel-in-progress: true` only on the newer entrant (literal or `${{ github.event_name == 'push' }}`): the older running job `cancelled` (its `cancelled()` step runs), the newer `success`. `cancel-in-progress: true` only on the older entrant: the newer one waits, and both are `success`. Matrix legs that share one group: `needs.cm.result=cancelled` on both sides.
- **Exit codes and signals**: not run again. `h-exitcodes`, `h-pwsh-exit`, `h-signal` and `h-cmd` (findings/h.md, re-run on 5b2d0a9 in the XC sweep, findings/xc.md) cover out-of-range and negative codes in `bash`, `pwsh`, `powershell`, `python` and `cmd`, and self-kill with `kill -TERM/-INT/-HUP/-KILL $$` (bash), `os.kill(..., SIGKILL)` (python) and pwsh self-kill: known #72. Not tested: `shell: sh` exit codes and signals, and SIGTERM self-kill in python/pwsh.
- **Process cleanup**: after every run, `pgrep` in WSL (script file) and a `Win32_Process` command-line search on Windows found no leftover `sleep`, `work.py` or node process.

## Ruled out

- `ye-steptm` (run 47802175056): GitHub refused the file at load (0 jobs, "workflow file issue"). It holds literal expressions in step `timeout-minutes` (`${{ '' }}`, `${{ null }}`, `${{ true }}`, `${{ '0.5' }}`), and lci ran it. This is known #293. The fixture was replaced by `ye-steptm2` (values from `env`/`steps`).
- `ye-conc` `cm_* (1)`/`(2)`: three matrix legs in one group with no `cancel-in-progress`. GitHub ran leg 2 and cancelled leg 1; lci ran leg 1 and cancelled leg 2. The arrival order of legs started at the same moment is not defined. One leg is cancelled on both sides, and the aggregate result matches. This is timing, not a bug.
- `ye-jobres` `call_l`/`call_w` "only in lci (skipped skip:if-false / skip:needs-skipped)": lci's synthetic row for a reusable caller job. This is the reporting part of #36. The called job `call_* / inner` matches.
- The process-tree kill at a step timeout is ADR 0035/0030 (already in findings/h.md). It was not tested again. The kill at once (no SIGINT) is #215. A running `always()` step cut off by a job timeout is #216. Fractional job timeouts are #83, `0` is #102 and `.inf` is #104.
- Host notes (environment, not lci): the global git config holds `http.postBuffer=1048576000`, so a Windows harness `git clone` asked for 1 GB and failed with "Out of memory" while host commit memory was low (77 MB free at 11:00 UTC). The reruns set `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576` in the harness environment. One WSL leg failed with `Wsl/Service/E_UNEXPECTED` during the same memory shortage, and the rerun passed.

## Fixtures run

| fixture | windows | linux | GitHub run |
| --- | --- | --- | --- |
| ye-ff | MATCH | MATCH | 47802168499 |
| ye-steptm | GitHub refused the file (#293) | same | 47802175056 |
| ye-steptm2 | MATCH (annotations: finding 2) | MATCH (annotations: finding 2) | 47803283235 |
| ye-jobres | 2 diffs (#36 caller rows) | 2 diffs (#36 caller rows) | 47802183465 |
| ye-conc | 2 diffs (matrix-leg arrival order) | 2 diffs (same) | 47802191243 |
| ye-canceltm | 8 diffs (finding 1) | 8 diffs (finding 1) | 47803291276 |
| ye-min-canceltm | 3 diffs (finding 1) | 3 diffs (finding 1) | 47815717097 |
