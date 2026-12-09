# UE: strategy and runs-on decided at run time (ADR 0084, ADR 0105)

lci build: 0.0.0-dev+5b2d0a9 (Windows and WSL). Harness: `python harness/difftest.py all <fixture>`, lci_args `--parallel 1`.
The harness runs Windows with `--os-policy strict`, so `ubuntu-latest` jobs skip there. Every fixture was also run on
Windows with `--os-policy host` (`findings/ue_tool.py <fixture>`: clone of `fx/<fixture>`, `lci run --json --os-policy host
--no-cache --parallel 1`, markers per leg; output in `findings/out_ue_2.log`, `_4`, `_6`, `_8`, `_9`).

Status: done. 14 fixtures (ue-*), 4 findings (2 low), 6 comment candidates (#79, #164, #80, #373, #190, #78).
Source lines cited are from `D:\Coding\lci` main (ahead of the 5b2d0a9 build); each finding says whether main still has it.

## 1. A whole `strategy:` given as one expression (`strategy: ${{ fromJSON(needs.gen.outputs.s) }}`) is refused at load; GitHub runs the matrix

- OS: both. lci 0.0.0-dev+5b2d0a9.
- Minimal fixture: `fixtures/ue-dwholestrat` (branch `fx/ue-dwholestrat`):
  ```yaml
  name: ue-wholestrat
  on: push
  jobs:
    gen:
      runs-on: ubuntu-latest
      outputs:
        s: ${{ steps.g.outputs.s }}
      steps:
        - id: g
          shell: bash
          run: echo 's={"fail-fast":false,"matrix":{"x":[1,2]}}' >> "$GITHUB_OUTPUT"
    ws:
      needs: gen
      strategy: ${{ fromJSON(needs.gen.outputs.s) }}
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::ws_${{ matrix.x }}=${{ strategy.fail-fast }} ${{ strategy.job-total }}"
  ```
- Steps: `python harness/difftest.py all ue-dwholestrat` (or `lci plan --json` in a commit of the fixture).
- Expected (GitHub, run [48212924731](https://github.com/sankalphs/lci-difftest/actions/runs/48212924731)): run `success`;
  jobs `gen`, `ws (1)`, `ws (2)`; markers `ws_1=false 2`, `ws_2=false 2` (the fail-fast and matrix from the JSON are used).
- Actual (lci, both hosts): exit 2, `config.workflow_invalid`:
  `.github/workflows/wholestrat.yml:14: cannot unmarshal !!str `${{ fro...` into model.Strategy`. No job runs. With #49 one such
  file stops the whole lci run (all other workflows too).
- Likely cause: `internal/act/model/workflow.go:209` (`Strategy *Strategy` decodes only a mapping) and the planner's
  `workflow.Strategy` (`internal/workflow/types.go:198`); ADR 0084 expands only `strategy.matrix` at run time, not the whole
  `strategy` value. Main: `model.Strategy` is still a struct and `convertStrategy` (`internal/workflow/load.go:1028`) reads
  only a mapping; by code reading still on main (not run on main). No ADR lists a whole-strategy expression as a gap
  (checked 0025, 0078, 0084, 0086, 0105).
- Duplicate check: none (`strategy expression`, `whole strategy`, `model.Strategy`, `strategy fromJSON` on sankalphs/lci and
  Sathvikar01/lci). Related: #230 (whole `env:` expression), #164 (max-parallel load refusal + #49).
- Severity: medium (load refusal of a valid file; with #49 lci cannot run the repository at all).

## 2. (low) A job whose run-time strategy value fails (fail-fast/max-parallel from needs) is a failure, but each of its legs is reported `skipped skip:if-false`

- OS: both. lci 0.0.0-dev+5b2d0a9.
- Minimal fixture: `fixtures/ue-min-stratleg` (job `ffstr` below + `gen` that writes `fff=false` + an `after` job that prints
  `needs.ffstr.result`); also `fixtures/ue-dmix` jobs `ffstr`, `mpstr`, `mpzero`:
  ```yaml
    ffstr:
      needs: gen            # gen writes fff=false (a string output)
      strategy:
        fail-fast: ${{ needs.gen.outputs.fff }}
        matrix:
          x: [1, 2]
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::ffstr_${{ matrix.x }}=${{ strategy.fail-fast }}"
  ```
- Steps: `python harness/difftest.py all ue-min-stratleg`; Windows `python findings/ue_tool.py ue-min-stratleg`.
- Expected (GitHub, runs [48215450636](https://github.com/sankalphs/lci-difftest/actions/runs/48215450636) (minimal) and
  [48212897639](https://github.com/sankalphs/lci-difftest/actions/runs/48212897639)): the job fails
  before any leg exists: no `ffstr (1)` / `ffstr (2)` job in the run, `needs.ffstr.result` = `failure`.
- Actual (lci): job `failure` with error `strategy: fail-fast: Unexpected value 'false'` (match), but `result.json` lists
  `ffstr (1)` and `ffstr (2)` as `skipped` with reason `skip:if-false`, although no `if:` was evaluated. The same for
  `mpstr` (`strategy: max-parallel: expression gives a string "1", want a number`) and `mpzero` (`"0" must be greater than zero`).
  An agent that reads the legs sees "if: false" instead of a setup failure.
- Likely cause: `internal/runner/runner.go:750-762`: when the job status is set before it starts, every leg without a status
  gets `StatusSkipped, ReasonIfFalse`, also when the job status is `failure` (strategy at `runner.go:680-684`, or a
  concurrency/if error). Leg reason should follow the job (as it does for `StatusSkipped`), or the legs should be omitted.
  This code is on main (read on main, not run on main).
- Duplicate check: none ("skip:if-false strategy", "legs skipped strategy error", "setup.strategy"). Related: #36 (call job
  reported skip:if-false).
- Severity: low (reporting only; the job result is right).

## 3. A reusable-workflow call job (`uses:`) whose `strategy.matrix` reads `needs` outputs fails in lci (`needs.gen` is empty); GitHub runs one call per leg (false red)

- OS: both. lci 0.0.0-dev+5b2d0a9.
- Minimal fixture: `fixtures/ue-min-callmat` (branch `fx/ue-min-callmat`):
  ```yaml
  # .github/workflows/callmat.yml
  name: ue-callmat
  on: push
  jobs:
    gen:
      runs-on: ubuntu-latest
      outputs:
        xs: ${{ steps.g.outputs.xs }}
      steps:
        - id: g
          shell: bash
          run: echo 'xs=[1,2]' >> "$GITHUB_OUTPUT"
    call:
      needs: gen
      strategy:
        matrix:
          x: ${{ fromJSON(needs.gen.outputs.xs) }}
      uses: ./.github/workflows/callee.yml
      with:
        v: ${{ matrix.x }}
    callnowith:            # whole matrix from needs, with: does not read the matrix
      needs: gen
      strategy:
        matrix: ${{ fromJSON(format('{{"x":{0}}}', needs.gen.outputs.xs)) }}
      uses: ./.github/workflows/callee.yml
      with:
        v: 7
    after:
      needs: [call, callnowith]
      if: always()
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::r_call=${{ needs.call.result }}"
            echo "DIFF::r_callnowith=${{ needs.callnowith.result }}"
  # .github/workflows/callee.yml
  on:
    workflow_call:
      inputs:
        v: {type: number, required: true}
  jobs:
    inner:
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::inner_${{ inputs.v }}=ran"
  ```
- Steps: `python harness/difftest.py all ue-min-callmat`; Windows also `lci run --json --os-policy host --parallel 1`.
- Expected (GitHub, run [48214608937](https://github.com/sankalphs/lci-difftest/actions/runs/48214608937), success): jobs
  `call (1) / inner` (`inner_1=ran`), `call (2) / inner` (`inner_2=ran`), `callnowith (1) / inner`, `callnowith (2) / inner`
  (`inner_7=ran`); `r_call=success`, `r_callnowith=success`.
- Actual (lci, Windows and WSL): `call/inner` fails before it starts:
  `config.expression_invalid: .github/workflows/callmat.yml:16: job call/inner: expression "fromJSON(needs.gen.outputs.xs)":
  Invalid JSON: unexpected end of JSON input` (callnowith: `Invalid JSON: invalid character '}' ...`, the format() got `''`).
  Job `call` = failure ("a job of the called workflow failed"), its leg listed `skipped skip:if-false`; `r_call=failure`,
  `r_callnowith=failure`. `lci plan` shows `call/inner` with `matrix_at_run_time: true` and no legs.
  Also seen in `fixtures/ue-dmore2` job `call` (run [48214307664](https://github.com/sankalphs/lci-difftest/actions/runs/48214307664),
  callee output `o` = `1` on GitHub, `''` in lci).
- Likely cause: the caller's `strategy.matrix` moves to the called job (`call/inner`), and the runner expands it with that job's
  own context (`internal/runner/runner.go:691-696` -> `planner.RunTimeJob`), whose `needs` are the callee job's needs (none), not
  the caller job's `needs: gen`. ADR 0084 made run-time matrices work for normal jobs and for callee matrices that read late
  inputs (Sathvikar01/lci#135, `plan.go:885`), but not for a caller matrix that reads `needs`.
- Duplicate check: Sathvikar01/lci#135 (closed) is the callee-side matrix from an input, fixed; Sathvikar01/lci#543 (closed)
  is run-time `with:` inputs. sankalphs: #412 (strategy.* in with:), #37/#71 (naming/context of called jobs). Searches
  "reusable matrix needs", "call matrix outputs", "uses matrix fromJSON needs", "caller matrix needs": no match.
  In 5b2d0a9 the leg of the failed call job is listed `skipped skip:if-false`; main already gives a call leg the call's status
  (`runner.go:754-756`, #36), so that part is fixed on main.
- Main: `runner.go:691-696` on main still calls `planner.RunTimeJob` with the called job's own context (`c := *base`), and
  `plan.go:885` defers a call matrix only for late inputs; by code reading the bug is still on main (not run on main).
- Severity: high (false red; a common pattern: one reusable test workflow per item of a generated list).

## 4. (low) An empty matrix key (`""`) runs in lci; GitHub refuses the file (static) or fails the job (run-time matrix)

- OS: both. lci 0.0.0-dev+5b2d0a9.
- Minimal fixtures: `fixtures/ue-min-emptykeys` (static) and `fixtures/ue-min-emptykey` (run-time):
  ```yaml
  # static (ue-min-emptykeys)
  jobs:
    eks:
      strategy:
        matrix:
          "": [1]
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::eks=ran"
  # run-time (ue-min-emptykey): gen writes m={"":[1]} and m2={"x":[1],"include":[{"":"v"}]}
    ek:
      needs: gen
      strategy:
        matrix: ${{ fromJSON(needs.gen.outputs.m) }}     # ekinc: needs.gen.outputs.m2
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::ek=ran"
  ```
- Steps: `python harness/difftest.py all ue-min-emptykey ue-min-emptykeys`.
- Expected (GitHub): static: run failure with no jobs (file refused), run
  [48214622078](https://github.com/sankalphs/lci-difftest/actions/runs/48214622078). Run-time: `ek` and `ekinc` fail
  (`needs.ek.result` = `failure`, no leg), run [48214616449](https://github.com/sankalphs/lci-difftest/actions/runs/48214616449).
  Also `{"":[1]}` in `ue-dmore2` (`r_emptykey=failure`).
- Actual (lci, both hosts): `eks (1)`, `ek (1)`, `ekinc (1)` run and pass (`toJSON(matrix)` = `{"":1}`); exit 0, green.
- Likely cause: matrix key checks in `internal/planner/matrix.go` (`expandMatrix`) accept any key text; the workflow loader does
  not refuse an empty mapping key in `strategy.matrix`.
- Duplicate check: #162 (closed; empty values pass; its comments list empty keys in container `env:`, `services:`, job
  `outputs:`), #247 (closed; empty `with:` key), #281 (closed; null key). No matrix key. Not checked on main. The run-time part
  (job failure) is the same check at run time.
- Severity: low (false green for an unusual file).

## Fixtures

| fixture | GitHub run | windows (harness, strict) | linux |
|---|---|---|---|
| ue-dmat | [48212889179](https://github.com/sankalphs/lci-difftest/actions/runs/48212889179) | ubuntu jobs skipped (strict); host policy: same as linux | c_excall (#79), names #38/#80, toJSON key order (ADR 0117) |
| ue-dmix | [48212897639](https://github.com/sankalphs/lci-difftest/actions/runs/48212897639) | strict skip; host: same as linux | mpzero (#164), incexpr name order (#80), ffdyn leg 2 started on GitHub only (parallelism) |
| ue-drun | [48212904030](https://github.com/sankalphs/lci-difftest/actions/runs/48212904030) | strict skip; host: MATCH (ro_matwin ubuntu leg os-covered, ADR 0008) | MATCH |
| ue-dneeds | [48212910182](https://github.com/sankalphs/lci-difftest/actions/runs/48212910182) | strict skip; host: MATCH | MATCH (needs.*.outputs key order = #65) |
| ue-difmat | [48212916300](https://github.com/sankalphs/lci-difftest/actions/runs/48212916300) | MATCH (both refuse: matrix in job if:) | MATCH |
| ue-dwholestrat | [48212924731](https://github.com/sankalphs/lci-difftest/actions/runs/48212924731) | finding 1 | finding 1 |
| ue-dmore | [48213657846](https://github.com/sankalphs/lci-difftest/actions/runs/48213657846) | strict skip; host: MATCH (romix leg 1 os-covered, ADR 0008) | MATCH (ffdefault legs 2/3 started on GitHub only: parallelism) |
| ue-dundecl | [48213665065](https://github.com/sankalphs/lci-difftest/actions/runs/48213665065) | strict skip; host: MATCH | MATCH (`use` reads needs of a job it does not need: fails on both) |
| ue-dmore2 | [48214307664](https://github.com/sankalphs/lci-difftest/actions/runs/48214307664) | strict skip; host: same as linux | call (finding 3), emptykey (finding 4), excpart (#78) |
| ue-min-callmat | [48214608937](https://github.com/sankalphs/lci-difftest/actions/runs/48214608937) | finding 3 (host) | finding 3 |
| ue-min-emptykey | [48214616449](https://github.com/sankalphs/lci-difftest/actions/runs/48214616449) | finding 4 (host) | finding 4 |
| ue-min-emptykeys | [48214622078](https://github.com/sankalphs/lci-difftest/actions/runs/48214622078) | finding 4 (host) | finding 4 |
| ue-min-stratleg | [48215450636](https://github.com/sankalphs/lci-difftest/actions/runs/48215450636) | finding 2 (host) | finding 2 |
| ue-drunodd | [48213671823](https://github.com/sankalphs/lci-difftest/actions/runs/48213671823) (cancelled by hand after 2 min 13 s) | host: same as linux | ro_pad/ro_unknown/ro_num run in lci, queued on GitHub (#373/#190); ro_obj, ro_arr2 MATCH |

## Comment candidates

- **#79** (exclude removes every combination): the same for a run-time matrix. `matrix: ${{ fromJSON(needs.gen.outputs.excall) }}`
  with `{"x":[1,2],"exclude":[{"x":1},{"x":2}]}`: GitHub runs `c_excall` once (`matrix.x` empty, `strategy.job-total` 1,
  `needs.c_excall.result` success; run [48212889179](https://github.com/sankalphs/lci-difftest/actions/runs/48212889179));
  lci skips it (`skip:empty-matrix`, result `skipped`) on both hosts. ADR 0084 states this skip as design. Fixture `ue-dmat`.
- **#164** (max-parallel 0 refused): at run time too. `max-parallel: ${{ fromJSON(needs.gen.outputs.mpz) }}` with `0`: GitHub
  runs both legs (`strategy.max-parallel` = 2, run [48212897639](https://github.com/sankalphs/lci-difftest/actions/runs/48212897639));
  lci fails the job (`strategy: max-parallel: "0" must be greater than zero`, `needs.mpzero.result` failure) and lists both legs as
  `skipped skip:if-false`. Fixture `ue-dmix` job `mpzero`. Cause `internal/planner/plan.go:1314` (`intValue`).
- **#80** (null/empty value in job names): single-key form. A run-time matrix `{"x":[1,true,null,"s",1.5,0,false,""]}` names the
  null and `""` legs `c_types` on GitHub; lci names them `c_types ()`. Values in the legs match. Fixture `ue-dmat` job `c_types`.
- **#373** (labels GitHub never serves run as a match): the run-time form of the padded label. `runs-on: ${{ needs.gen.outputs.pad }}`
  = ` ubuntu-latest ` (job labels `[" ubuntu-latest "]`) stayed `queued` with no runner on GitHub for 2 min 13 s
  (02:30:47-02:33:00 UTC, then cancelled by hand; `gen`, `ro_obj`, `ro_arr2` got a runner in 4 s), run
  [48213671823](https://github.com/sankalphs/lci-difftest/actions/runs/48213671823); #373 has 7-minute evidence for the static
  forms. lci 5b2d0a9 runs it as a full match (no gap) on both hosts. Main has ADR 0025:22 (blank label from an expression is a
  mismatch); whether the run-time path (ADR 0105) uses that check on main was not checked. Fixture `ue-drunodd` job `ro_pad`.
- **#190** (closed; runs-on group, with a design question about bare custom labels): the run-time form of a bare unknown
  label. `runs-on: ${{ needs.gen.outputs.unk }}` = `ue-no-such-label` (labels `["ue-no-such-label"]`) and
  `runs-on: ${{ fromJSON(needs.gen.outputs.num) }}` = `5` (labels `["5"]`) stayed `queued` on GitHub in the same run; lci runs
  both as a full match with no gap. Static bare `self-hosted` and its run-time form also both give no gap (lci-only check), so
  the run-time path matches the static one. Fixture `ue-drunodd` jobs `ro_unknown`, `ro_num`.

- **#78** (include/exclude match exactly): the run-time form. `{"x":[1,2],"y":["a","b"],"exclude":[{"x":"1"}]}`: GitHub
  removes the two `x: 1` legs (`job-total` 2); lci keeps 4 legs. Run
  [48214307664](https://github.com/sankalphs/lci-difftest/actions/runs/48214307664), fixture `ue-dmore2` job `excpart`.

## Notes

- Not rerun: a run-time matrix over 256 legs (`v-mxdyn257` already matches).
- GitHub's error text for a run-time matrix that fails to expand is not in the jobs API or the check-run annotations (the job has
  no record); only `needs.<job>.result` was compared, not the message text.

- Pre-check (`lci plan --json`): `ue-difmat` (job `if: matrix.x == 1`) is refused by lci (`Unrecognized named-value: 'matrix'`);
  GitHub refuses the file too (run failure, no jobs). Match.
- Jobs whose run-time matrix fails to expand are not listed by the GitHub jobs API, but `needs.<job>.result` is `failure`.
  The harness shows them as "only in lci (failure)"; the `r_*` markers match.
- With `--os-policy strict` on Windows, a skipped (os-mismatch) producer gives empty outputs, so an `if: always()` consumer
  with `fromJSON(needs.p.outputs.m)` fails (`c_pskip`, `c_pfail` in windows.json). Policy effect, not a bug.
- `gh run view --log` mixes the logs of jobs with the same name (duplicate legs); use the per-job `gh-<id>.log` files.

## Checked and matching

Run-time matrix (`strategy.matrix: ${{ fromJSON(needs.gen.outputs.X) }}`), Linux and Windows (host policy):
- Failure (job fails, `needs.X.result` failure, other jobs run): `{}`, `[]`, `{"include":[]}`, `{"x":[]}`, `{"x":"a"}`, `"abc"`,
  `5`, `null`, `{"include":{"a":1}}`, invalid JSON `{"x":[1,}`, a UTF-8 BOM before the JSON, output missing because the producer
  was skipped (`if: always()` consumer).
- Values: only `include`; include + exclude; nested objects/arrays (`matrix.cfg.arr[1]`, `matrix.cfg.obj.k == null`); numbers,
  booleans, null, `""` (`matrix.x`, `toJSON(matrix.x)`, `format`, `== null`, `== 0`, truthiness); keys `a.b` and `c-d`;
  include adding a null value; multi-line JSON with blanks (heredoc output); duplicate values (4 legs).
- Output of a failed producer feeds an `if: always()` consumer (legs 7, 8); without `always()` the consumer is skipped.
- Mixed: static key + dynamic key, `include:` / `exclude:` as one expression beside static keys, one include item as an
  expression, `fail-fast: ${{ fromJSON(...) }}` (true, cancels the other leg), `fail-fast: ${{ needs.gen.outputs.fff }}`
  (string 'false': job fails on both), `max-parallel: ${{ fromJSON('1') }}`, `max-parallel` as string '1' (fails on both),
  `continue-on-error: ${{ matrix.x }}` booleans and strings (#84 behavior matches).
- runs-on from outputs: plain label, JSON array, matrix value from a run-time matrix (also with a windows-latest leg), label in
  other case, `format('{0}-latest', ...)`, `runs-on: {labels: <array expr>}`, `{labels: <string expr>}`, an `||` fallback when the
  producer was skipped, a run-time `if:` false job with a run-time runs-on.
- needs after a run-time matrix: outputs of the last leg win (`max-parallel: 1`), an output set only by leg 1 stays,
  `needs.<job>.result` failure with one failing leg, success with a continue-on-error leg, skipped when `if: false` or a needed
  job failed, custom job `name:` with matrix and needs values, job `if:` that reads the needs JSON.
- More (ue-dmore): chained run-time matrices (m2 from the last leg of m1), default fail-fast cancels the other legs,
  continue-on-error leg does not trigger fail-fast, outputs of a failed leg (step outputs before the failure, last leg wins),
  static `include:`/`exclude:` beside a run-time key, runs-on from needs in a static-matrix job (also mixed with matrix), step
  `if:` reading the run-time matrix. A job reading `needs.gen` without needing `gen` fails on both (ue-dundecl).
- More (ue-dmore2): run-time `fail-fast` null / `''` and `max-parallel` null fail on both; `max-parallel: 300` with 2 legs;
  exclude with a key that is not a matrix key and include entry `1` fail on both; `timeout-minutes: ${{ matrix.t }}` from a
  run-time matrix; numbers `1e2`, `2.0`, `-0.5`, `10000000000000000` (`100`, `2`, `-0.5`, `1E+16` in names and values);
  `runs-on` from an unset output fails on both.
- runs-on from JSON object `{"labels":["ubuntu-latest"]}` and duplicate labels `["ubuntu-latest","ubuntu-latest"]` run on both.
- lci-only: run-time runs-on gets the same gaps as the static form (`[self-hosted, gpu]`, `[ubuntu-latest, arm64]`,
  `ubuntu-24.04-arm`: `run:os-substituted` gaps on Windows host).

## Ruled out

- `c_dup` on Windows host policy: the second of two identical legs is `skip:os-covered`. ADR 0008 `host` groups legs that differ
  only in runs-on keys; identical legs fall in one group. Linux (strict) runs all 4 legs as GitHub does.
- `toJSON(matrix.cfg)` / `toJSON(needs.mout.outputs)` key order: ADR 0117 / #65.
