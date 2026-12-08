# YZ: context values and env precedence (runner.*, github.*, job.*, strategy.*, env levels)

lci version: `0.0.0-dev+5b2d0a9` (Windows and WSL).

Baseline already covered by YA, YD, XH, XI, YB (not run again): see "Checked and matching".
This child tests the read location (job-level keys, composites, callees) and state changes (temp wipes, env residue).

Result: 2 findings (1 medium, 1 low), 2 comment candidates (#34, #59). 7 fixtures run.

## 1. Job `if:`, `continue-on-error`, `runs-on`, `name`, `strategy.matrix` and step `name:` see `github.job` and `github.workspace`; GitHub evaluates them with both null (job `if:` result can flip, false green)

- OS: both. lci `0.0.0-dev+5b2d0a9`. Severity: medium (a job runs or is skipped against GitHub; a failing job
  passes, so the run is green where GitHub is red).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47973391744 `yz-srv` and
  https://github.com/sankalphs/lci-difftest/actions/runs/47973666550 `yz-srv2`): in the keys that GitHub evaluates
  before the job starts (job `if:`, `name:`, `runs-on:`, `continue-on-error:`, `strategy.matrix`) and in step `name:`,
  these `github` fields are `null`: `job`, `workspace`, `action`, `action_path`, `action_ref`, `action_repository`,
  `event_path`, `env`, `path`, `output`, `state`, `step_summary` (and `token`). So:
  - `if: github.job == ''` runs; `if: github.workspace != ''` is skipped;
  - `runs-on: ${{ github.workspace == '' && 'ubuntu-latest' || 'windows-latest' }}` runs on ubuntu;
  - `continue-on-error: ${{ github.job == 'jcoe' }}` is false: the failing job fails and the run fails;
  - `name: jn|${{ github.job }}|${{ github.workspace != '' }}` gives `jn||false`; step `name: s-${{ github.action }}`
    gives `s-`; matrix `v: ${{ fromJSON(format('["{0}"]', github.workspace != '')) }}` gives `false`.
- Actual (lci, Windows and Linux): `github.workspace` is the repository root in all these keys. `github.job` is the
  job id in a run-time `name:` (see the two passes below), `continue-on-error`, step `name:`, and in the run-time pass of job `if:`. Step `name:` also sees
  `github.action` (`__run`, the step id) and `github.event_path`. Results in `yz-srv`:
  - `ji_jobempty` (`github.job == ''`) skipped (GitHub ran); `ji_ws` (`github.workspace != ''`) ran (GitHub skipped);
  - `rows` runs on windows-latest (GitHub ubuntu-latest);
  - `jcoe` is `continue-on-error`: `needs.jcoe.result` = `success` (GitHub `failure`), lci exit 0 (GitHub run failure);
  - job name `jn|ubuntu-latest|jn|true|...` (GitHub `jn|ubuntu-latest||false|...`); steps `s-__run`, `s2-named`,
    `s3-__run_2-jn-false` (GitHub `s-`, `s2-`, `s3---false`); matrix leg `mx (true)` (GitHub `mx (false)`).
- Two passes for job `if:` (checked in a scratch repo, Windows lci):
  - `lci plan --json` evaluates it with `github.job` null, as GitHub does: `if: github.job == ''` gives
    `if_result: "true"`, `if: github.job == 'ji_id'` gives `"false"`.
  - `lci run` evaluates the `if:` of each planned job again, with `github.job` = the job id. So
    `github.job == ''` (also `!github.job`, `github.job == null`, `format('{0}', github.job) == ''`) is skipped at run
    time, and `github.job == '<id>'` is skipped at plan time. Only a condition true in both passes runs:
    `if: github.job == '' || github.job == 'ji_either'` runs.
  - Job `name:` follows the same split. A name that reads only plan-time fields is evaluated at plan time:
    `a-${{ github.job }}` gives `a-` (as GitHub). A name that also reads `github.event_path`, `github.ref_protected`
    or `github.action` (the run-time list in `internal/planner/if.go:83`) is evaluated at run time:
    `c-${{ github.job }}-${{ github.event_path != '' }}` gives `c-n3-false` (GitHub `c--false`). This is why the
    `yz-srv` name had `jn` and the `yz-min-srvjob` name had `""`.
- Minimal fixture: `fixtures/yz-min-srvjob` (see "Fixtures" for the run):
  ```yaml
  on: push
  jobs:
    ji_empty:
      if: github.job == ''
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::ji_empty=ran"
    jcoe:
      continue-on-error: ${{ github.job == 'jcoe' }}
      runs-on: ubuntu-latest
      steps:
        - run: exit 1
    rows:
      runs-on: ${{ github.workspace == '' && 'ubuntu-latest' || 'windows-latest' }}
      steps:
        - run: echo "DIFF::rows=${{ runner.os }}"
  ```
- Confirmed on the minimal fixture, https://github.com/sankalphs/lci-difftest/actions/runs/47974001206 (run
  conclusion `failure`): `ji_empty` (both OS) and `ji_ws` ran on GitHub, lci skipped them (`skip:if-false`); `rows` on
  ubuntu-latest on GitHub, windows-latest in lci; `jcoe` fails the GitHub run (and fail-fast cancels the windows leg),
  lci exit 0 with `failure:continue-on-error` on both hosts (false green); job name `n--true` (lci `n--false`),
  step name `s---true` (lci `s-jname-__run-false`); matrix leg `mx (true)` (lci `mx (false)`).
- Repro: `python harness/difftest.py all yz-min-srvjob`, or clone `fx/yz-min-srvjob` and run
  `lci run --json --os-policy strict --no-cache`.
- Likely cause (lines at 5b2d0a9): `internal/runner/runner.go:487` sets `base.Github.Job` ("set for the steps only"),
  then `runner.go:515` evaluates the job `if:` (`planner.JobIf`) and later the name and `continue-on-error` with that
  `base`. `internal/planner/plan.go:252` puts `Workspace: o.Root` in the plan-time `github` context. No ADR
  documents either value (checked `docs/DECISIONS.md`, ADR 0024, 0026, 0032).
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search` "github.job job if", "server-side github
  context", "github.workspace runs-on", "plan-time github context": no match. #315 is about server rules for
  `toJSON` (escapes) in the same keys, not about field values. #94/#207 are key sets and `null` vs `""`.
  Close match on the fork: Sathvikar01/lci#164 and Sathvikar01/lci#411 (both closed) "A job condition sees github.job before the
  job starts". Their fix covers only the plan pass (`lci plan` now gives `github.job == 'test'` false). The
  run-time pass in `lci run` still sets the job id, and with the plan pass it now skips every `github.job`
  condition. The `github.workspace` part, `runs-on`, `continue-on-error`, names and matrix are not in those issues.
  Treat this as a new issue that names Sathvikar01/lci#164 / Sathvikar01/lci#411 (incomplete fix), not a reopen.

## 2. (low) Job `outputs:` lose the last step's `github.action`, `github.env` and `github.path`

- OS: Linux measured (the reader job `rd` is ubuntu-only, so the Windows host skipped it). Severity: low.
  `github.output`/`state`/`step_summary` are also empty here, but they are empty in `run:` too (YD comment on #94);
  only `action`, `env` and `path` are new for this location.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47974007552): the runner evaluates job
  `outputs:` at job end with the `github` context of the last step: `github.action` = `__run`, and `github.env`,
  `github.path`, `github.output`, `github.state`, `github.step_summary` are the file paths. Output
  `${{ github.action }}|${{ github.env != '' }}|${{ github.path != '' }}|${{ github.output != '' }}|${{ github.step_summary != '' }}`
  reads `__run|true|true|true|true`.
- Actual (lci, Linux): `|false|false|false|false`.
- Minimal fixture `fixtures/yz-min-ctxloc`:
  ```yaml
  on: push
  jobs:
    loc:
      runs-on: ubuntu-latest
      outputs:
        o: ${{ github.action }}|${{ github.env != '' }}|${{ github.path != '' }}|${{ github.output != '' }}|${{ github.step_summary != '' }}
      steps:
        - run: echo hi
    rd:
      needs: loc
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::rd=${{ needs.loc.outputs.o }}"
  ```
- Repro: `python harness/difftest.py all yz-min-ctxloc`.
- Likely cause: lci evaluates job outputs with the job context, without the per-step `github` fields
  (`internal/runner/step.go` `commandPaths` / `stepEnvAs` set them only for a step). Same area as #59 and #94 (YD
  comment: `github.output`/`state`/`step_summary` empty in `run:`); the job-output location is not in either.
- Duplicate check: searched "job outputs github.action", "outputs github.env", "job outputs context": no match.
  Could be a comment on #94 instead. Fork (Sathvikar01/lci) "job outputs", "event_path": no match.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| `yz-ctx` | 1 file-command name shape (ADR 0033), 1 harness exit-code artifact; envres `er` not run (needs an ubuntu job, strict os-policy) | `nomat` max-parallel 3 vs 1 (comment #34); same 2 known rows | 47972464178 (tmp), 47972464353 (strat), 47972464227 (comp), 47972464243 (envres) |
| `yz-call` | not run (first job ubuntu, strict os-policy): rerun in `yz-ctx2` | MATCH (only the call-job rows that GitHub does not list) | 47972469850 |
| `yz-srv` | job name, `rows` (finding 1) | `ji_jobempty`, `ji_ws`, `rows`, `mx`, `jcoe`/`rd`, names (finding 1); `rd` outputs (finding 2); `ji_attempt` (`retention_days` empty, YD comment on #94) | https://github.com/sankalphs/lci-difftest/actions/runs/47973391744 |
| `yz-srv2` (36 `github` fields, shape N/E/S per read location; generator `findings/yz_gen_srv2.py`) | job name (finding 1) | job name, matrix (finding 1); outputs (finding 2); job/step `env:` `event_path` (comment #59); rest known (see Notes) | https://github.com/sankalphs/lci-difftest/actions/runs/47973666550 |
| `yz-min-srvjob` | `ji_empty`, `jcoe`, name (finding 1) | `ji_empty`, `ji_ws`, `rows`, name, step name, `mx` (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47974001206 |
| `yz-min-ctxloc` | `loc` (comment #59) | `loc` (comment #59), `rd` (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47974007552 |
| `yz-ctx2` | `nostratwin` max-parallel 0 vs 1 (comment #34); rest MATCH | `nostrat`, `emptystrat` 0 vs 1, `nomatmp` 7 vs 1 (comment #34); rest MATCH | 47973028759 (resv), 47973028475 (strat2), 47973028636 (envres), 47973028501 (caller2) |

## Comment candidates

- **#34** (`strategy.max-parallel` is 0 when not set): the same field is also wrong in jobs without a matrix.
  GitHub gives `1` for every job without a matrix, also when `max-parallel` is set. lci gives `0` (not set) or the
  YAML value. With a matrix, an explicit value is kept as is, also when it is more than the leg count, on both sides.
  - Evidence: https://github.com/sankalphs/lci-difftest/actions/runs/47973028475 (`yz-ctx2` `strat2.yml`) and
    https://github.com/sankalphs/lci-difftest/actions/runs/47972464353 (`yz-ctx` `strat.yml` job `nomat`).
  - Windows lci measured only `nostratwin`; the other rows are Linux lci (ubuntu jobs).
  - | job | strategy | GitHub | lci |
    |---|---|---|---|
    | `nostrat` (ubuntu), `nostratwin` (windows) | none | `1` | `0` |
    | `emptystrat` | `strategy: {}` | `1` | `0` |
    | `nomatmp` | `max-parallel: 7`, no matrix | `1` | `7` |
    | `nomat` | `fail-fast: false`, `max-parallel: 3`, no matrix | `1` | `3` |
    | `mpclamp` | matrix 2 legs, `max-parallel: 5` | `5` | `5` (match) |
    | `mpexcl` | 3 legs after exclude, `max-parallel: 10` | `10` | `10` (match) |
    | `mpexpr` | `${{ fromJSON('3') }}`, 4 legs | `3` | `3` (match) |
  - Cause (5b2d0a9): `internal/planner/plan.go:570` (`LegContext`) puts `float64(pj.MaxParallel)` in the context. Rule on
    GitHub: no matrix gives `1`; a matrix gives the explicit value, else the leg count (#34).
  - Repro: `python harness/difftest.py all yz-ctx2` (job `strat2.yml`). Minimal workflow:
    ```yaml
    on: push
    jobs:
      nostrat:
        runs-on: ubuntu-latest
        steps:
          - run: echo "DIFF::nostrat=${{ toJSON(strategy.max-parallel) }}"
      nomatmp:
        strategy:
          max-parallel: 7
        runs-on: ubuntu-latest
        steps:
          - run: echo "DIFF::nomatmp=${{ toJSON(strategy.max-parallel) }}"
    ```
    GitHub `1` and `1`; lci `0` and `7`.
- Fork (Sathvikar01/lci) search "max-parallel": #586, #369, #341 are about refused values, not the context value.
- **#59** (`github.env`/`github.path` in a step `env:`): `github.event_path` behaves the same. GitHub has it `null`
  in a step `env:` and in a job `env:`; lci gives the event file path. `run:` matches (set on both).
  - Evidence: https://github.com/sankalphs/lci-difftest/actions/runs/47974007552 (`yz-min-ctxloc`): marker
    `loc_<os>` = `$JEP|$SEP|${{ github.event_path != '' }}` is `false|false|true` on GitHub, `true|true|true` in lci
    (Windows and Linux). `yz-srv2` shows the same for job `env:`: also `github.env`/`path` null there on GitHub,
    `""` in lci, so only `event_path` differs in a comparison.
  - Cause: `internal/runner/step.go` `stepEnvAs` (named in #59) and the job env evaluation put `EventPath` in the
    context.

## Notes

- `yz-srv2` shape table (N = null, E = `""`, S = set), known rows: `retention_days`, `secret_source`,
  `repositoryUrl` E in lci (S on GitHub) everywhere (#94, YD comment); `token` E (#272); fields GitHub has null
  where lci has `""` (`action_path`, `action_ref`, `action_repository`, `job_workflow_sha`, step-only fields in job
  keys): #207. In `run:` all diffs are known (`output`/`state`/`step_summary` empty = YD comment on #94).
- GitHub step `name:` (as the API lists it) uses the same null fields as the job keys (finding 1), not the
  runner-side context of `run:`.
- The harness takes lci exit codes only from top-level steps: a failing composite inner step with
  `continue-on-error` shows as `failing exit codes GitHub=[4] lci=[]`. Harness artifact, not lci.
- `lci run` keeps the leg `RUNNER_TEMP` removal error (`internal/runner/leg.go:204` discards `Close`): a leftover dir
  cannot change a job result, so it was not tested.
- Host memory was low (commit memory 451 MB free at one point); the `yz-min-ctxloc` Windows clone failed once with
  "paging file is too small" and was rerun step by step (`win`, `linux`, `gh`, `compare`).

## Checked and matching

Baseline from YA/YD/XH/XI/YB/m-avail (not rerun): `runner.*` values and env pairs, default env shapes, file-command
files, GITHUB_ENV syntax/values/names/precedence (15 combos), reserved names, PATH, matrix order/index/total,
context availability per key (`m-avail`), callee contexts (`github.workflow`, `workflow_ref`, caller `env:` not
passed).

New in YZ (all equal on GitHub, Windows and Linux):
- `RUNNER_TEMP` at the first step: entries `G.sh,_github_workflow,_runner_file_commands` (names normalized) and the
  7 file-command files (`add_path`, `artifacts`, `artifacts_list`, `save_state`, `set_env`, `set_output`,
  `step_summary`; suffix GUID on GitHub, step number in lci = ADR 0033). `RUNNER_TOOL_CACHE` is a directory.
- A step that deletes everything in `RUNNER_TEMP`: same-step GITHUB_OUTPUT/GITHUB_ENV writes after the delete fail
  and earlier ones are lost; the next step gets new file-command files and the event file again; a step that deletes
  `RUNNER_TEMP` itself: the next step has it again; a node action post after that sees its state and can write
  GITHUB_OUTPUT. A file in `RUNNER_TEMP` is gone in the next job and in called-workflow jobs (also nested calls).
- `strategy.*` in job `env`, `name`, `continue-on-error`, `timeout-minutes`, `concurrency.group`, `outputs` and
  `runs-on` (`fromJSON('[...]')[strategy.job-index]`); test sharding by `job-index`/`job-total` (planted failing
  test 7 in the same leg); `fail-fast` as an expression; non-matrix `job-index` 0 / `job-total` 1.
- Composite: `GITHUB_ACTION_PATH` / `github.action_path` restored in the outer composite after a nested one, unset in
  the next `run:` step; `job.status` in a composite after a `continue-on-error` failure is `success`; GITHUB_ENV
  from inner and outer composites reaches later steps; `runner.temp == env.RUNNER_TEMP` is false (env context has no
  runner vars) on both.
- Job outputs `job.status`, `runner.os`, `runner.temp != ''`, `strategy.job-index`; `continue-on-error` job
  `needs.X.result`.
- Env residue: GITHUB_ENV/GITHUB_OUTPUT/GITHUB_PATH written by a step that then fails apply to later `always()`
  steps; job env from `matrix`, `strategy`, `needs`, `github.ref_name`; step env reads them via `${{ env.X }}`.
- Case-variant names (`yz_case`, `YZ_CASE` from GITHUB_ENV, job `Yz_Case`, step `yz_CASE`): Linux keeps 3-4
  distinct names; Windows has one variable that keeps the first spelling (`Yz_Case`) with the last value, and
  `${{ env.<any case> }}` gives that value. Same on both sides.
- Reserved names through GITHUB_ENV (`RUNNER_TEMP`, `GITHUB_SHA`, `GITHUB_JOB`, `RUNNER_ARCH`), job env `RUNNER_OS`,
  workflow env `GITHUB_REF_NAME`, step env `GITHUB_EVENT_NAME`: `${{ env.X }}` has the user value, the process and
  `runner.*`/`github.*` have the runner value; `working-directory: ${{ runner.temp }}` works and
  `working-directory: ${{ env.RUNNER_TEMP }}` (`/yz`) fails the step.
- Callee: workflow/job/step env and GITHUB_ENV precedence in a called job (matrix both OS), callee workflow env with
  `inputs.*`, callee env not passed to a nested callee, `github.workflow` / `GITHUB_WORKFLOW_REF` = caller in the
  nested callee, `github.job` = `n1`, `workflow_sha == sha`.

## Ruled out

- Not testable on the shared repo: `runner.debug` = `1` (needs ACTIONS_STEP_DEBUG/RUNNER_DEBUG secret), `github.run_attempt` > 1
  (needs a re-run), `github.ref_protected: true` (needs a protected branch).
- File-command file names `<prefix>_<step>` vs GitHub `<prefix>_<guid>`: ADR 0033 (also in findings d/xj).
- `comp.yml/comp` "failing exit codes GitHub=[4] lci=[]": harness reads only top-level steps (see Notes).
- `ji_attempt` (`github.retention_days != ''`) skipped in lci: `retention_days` empty, YD comment on #94.
- Legs that the Windows host skips (`skip:os-mismatch`, strict) and jobs that need them (`envres`, `yz-call` on
  Windows in round 1): harness design; rerun without the ubuntu-only dependency in `yz-ctx2`.
- Matrix leg name `mx ()` vs GitHub `mx` for an empty value: #80.
- Contexts inside composite actions (`matrix`, `strategy`, `secrets`, `vars`): covered by XL; `m-avail` covers
  context availability per key, so no load-matrix fixture was made.
