# WA findings: reusable workflows (on: workflow_call), deltas after YB/XB/XK

lci `0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04). Source line refs are for 5b2d0a9 (`git show 5b2d0a9:<file>`).
All runs with `--parallel 1` (difftest.json `lci_args`).

<!-- findings below -->

## 1. Matrix reusable call: a called job `if:` on an input whose `with:` value reads `strategy.*` (job-index, job-total) is decided at plan time without the strategy; the job is skipped for every leg

- OS: both. Severity: medium. GitHub runs the called job for the matching legs; lci skips it silently (no gap, no
  warning), so a failure in that job (a deploy) is never seen: a false green whenever the job would fail. In the
  fixtures the deploy job only echoes, so both sides are green and only the job list and markers differ.
- Fixtures: `fixtures/wa-strat` (first seen), minimal `fixtures/wa-min-stratwith` (job-index) and
  `fixtures/wa-min-stratwith2` (job-total).

```yaml
# .github/workflows/main.yml
on: push
jobs:
  callu:
    strategy:
      matrix:
        v: [ua, ub]
    uses: ./.github/workflows/_c.yml
    with:
      v: ${{ matrix.v }}
      os: ubuntu-latest
      last: ${{ strategy.job-index == 1 }}
# .github/workflows/_c.yml
on:
  workflow_call:
    inputs:
      v: {type: string, required: true}
      os: {type: string, required: true}
      last: {type: boolean, required: true}
jobs:
  show:
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::${{ inputs.v }}.last=${{ inputs.last }}"
  deploy:
    if: inputs.last
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::${{ inputs.v }}.deploy=ran"
```

- Steps: `python harness/difftest.py all wa-min-stratwith`, or
  `git clone -b fx/wa-min-stratwith https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`.
- Expected (GitHub), minimal: run [47974905732](https://github.com/sankalphs/lci-difftest/actions/runs/47974905732):
  `callu (ub) / deploy` and `callw (wb) / deploy` success, the `ua`/`wa` legs skipped.
- Actual (lci), minimal: `callu / deploy` (Linux host) and `callw / deploy` (Windows host) skipped as a whole job,
  `skip:if-false`; exit 0. The `osx` call (`os: ${{ strategy.job-index == 0 && 'ubuntu-latest' || 'windows-latest' }}`)
  gets the right `runs-on` per leg, so only the plan-time job `if:` is wrong.
- Expected (GitHub), first fixture: wa-strat run [47974616280](https://github.com/sankalphs/lci-difftest/actions/runs/47974616280):
  caller matrix `v: [a, b, c]`, `deploy: ${{ strategy.job-index == 2 }}` gives `mxu (c) / deploy` success and the
  a, b legs skipped; `d0: ${{ strategy.job-index == 0 }}` gives `deploy0` success for leg a only; step
  `if: inputs.deploy` and the printed values `idx=i0/i1/i2`, `tot=3` match per leg.
- Actual (lci, Windows and Linux): `mxu / deploy` and `mxw / deploy` are skipped as a whole job (`skip:if-false`,
  no legs) at plan time; the run is green. `deploy0` is right (leg a runs, b and c skip at run time). The printed
  `inputs.*` values in run steps are right for a caller with a matrix.
- job-total form: wa-min-stratwith2 run [47975050238](https://github.com/sankalphs/lci-difftest/actions/runs/47975050238):
  caller matrix `x: [1, 2]`, `go: ${{ strategy.job-total == 2 }}`: GitHub `totu (1) / deploy`, `totu (2) / deploy`
  (and `totw`) success; lci `totu / deploy` and `totw / deploy` skipped (`skip:if-false`), both hosts. The run-step
  value `s` = `job-index/job-total/fail-fast` is right per leg (`0/2/true`, `1/2/true`).
- Not affected (checked, match): a calling job without a matrix (GitHub gives an empty `strategy` in `with:`:
  `///`, `job-total == 1` false; lci the same), and a callee matrix job reading such an input (`///` on both).
- Why: at plan time the `with:` value is evaluated without the caller's strategy (`strategy.job-index` is null):
  `null == 2` is false, so the plan skips the whole called job; `null == 0` is true, so the plan keeps the job and
  the run-time per-leg `if:` gives the right answer.
- Likely cause (5b2d0a9): `internal/planner/callif.go:120` `LegIfOf` makes the called job `if:` per leg only when the
  input's `with:` value reads `matrix` (`readsMatrix`, `internal/planner/plan.go:490`); `callContext`
  (`internal/planner/plan.go:361`, lines 397 and 424) defers only `matrix` reads too. A `strategy` read is evaluated
  once at plan time with no strategy (null), and `JobIf` then skips the whole called job. Fix idea: treat a
  `strategy` read like a `matrix` read in `readsMatrix` (for a caller with a matrix).
- Not fixed on `main` (b269bac9): `readsMatrix` (`internal/planner/plan.go:490`) and its use in `LegIfOf`
  (`internal/planner/callif.go:127`) are unchanged.
- Duplicate check: sankalphs/lci "strategy job-index with", "strategy reusable call input", "job-index caller
  matrix", "called job if matrix input": no match. #71 (called job gets the caller's strategy context) is about the
  called job's own `strategy`, not about `with:`. Sathvikar01/lci#223 ("A condition on a reusable matrix input skips
  every invocation") and Sathvikar01/lci#724 fixed the same symptom for `matrix` reads only.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| wa-dual | [47973948128](https://github.com/sankalphs/lci-difftest/actions/runs/47973948128), [47973948138](https://github.com/sankalphs/lci-difftest/actions/runs/47973948138) | MATCH (markers) | MATCH |
| wa-types | [47973954136](https://github.com/sankalphs/lci-difftest/actions/runs/47973954136) | MATCH (markers) | MATCH |
| wa-matout | [47973960516](https://github.com/sankalphs/lci-difftest/actions/runs/47973960516) | MATCH on rerun (first run: `fout` host flake 0xC0000142, see Ruled out) | MATCH |
| wa-sec | [47973966357](https://github.com/sankalphs/lci-difftest/actions/runs/47973966357) | MATCH | MATCH |
| wa-remote | [47973972309](https://github.com/sankalphs/lci-difftest/actions/runs/47973972309) | MATCH | MATCH |
| wa-art | [47974389846](https://github.com/sankalphs/lci-difftest/actions/runs/47974389846) | MATCH | MATCH |
| wa-dyn | [47974395615](https://github.com/sankalphs/lci-difftest/actions/runs/47974395615) | MATCH (markers); name `use (e, z)` vs `use (z, e)` = #80 | same |
| wa-if | [47974383882](https://github.com/sankalphs/lci-difftest/actions/runs/47974383882), [47974385619](https://github.com/sankalphs/lci-difftest/actions/runs/47974385619) | MATCH: both refuse (my YAML error in `_a.yml`); fixed copy is wa-if2 | same |
| wa-if2 | [47974610760](https://github.com/sankalphs/lci-difftest/actions/runs/47974610760) | MATCH (markers); #66 (call skipped by `if:` lists its jobs, also nested calls `c5/nest2`, `c6/nest`) | same |
| wa-strat | [47974616280](https://github.com/sankalphs/lci-difftest/actions/runs/47974616280) | finding 1 | finding 1 |
| wa-min-stratwith | [47974905732](https://github.com/sankalphs/lci-difftest/actions/runs/47974905732) | finding 1 | finding 1 |
| wa-min-stratwith2 | [47975050238](https://github.com/sankalphs/lci-difftest/actions/runs/47975050238) | finding 1 (job-total); #34 (`max-parallel`) | same |

"MATCH (markers)": every DIFF:: marker is equal; the report lists only job-key lines of call jobs (lci lists the call
result job, GitHub does not), #36 (failed call shown as skipped) and #37/#39 (names under a caller matrix).

## Comment candidates

- **#34** (strategy.max-parallel default): also in a `with:` value of a matrix call. wa-min-stratwith2 run
  [47975050238](https://github.com/sankalphs/lci-difftest/actions/runs/47975050238): caller matrix `x: [1, 2]` without
  `max-parallel`, `with: s: ${{ strategy.max-parallel }}` gives `2` on GitHub, `0` in lci (both hosts); a plain job
  without a matrix gives `1` on GitHub, `0` in lci (`plainu.s`/`plainw.s` = `0/1/true/1` vs `0/1/true/0`).
- **#66** (call skipped by `if:` still lists its jobs): also for nested calls whose `if:` reads a run-time input
  (wa-if2 `c5u / nest2 / *`, `c6u / nest / *`); results and markers otherwise match.

## Notes

- Not verified on GitHub (scratch, Windows lci only): in a calling job without a matrix, `with: s: ${{ toJSON(matrix) }}`
  gives `{}` and `matrix == null` false in lci; GitHub likely gives `null` (#95 form). Not run on GitHub.

- Fixture folder `fixtures/wa-if2` is the fixed copy of `fx/wa-if`; branch `fx/wa-if` has the broken `_a.yml`
  (YAML error) and is not reproducible from a folder.
- Not repeated (covered by earlier children): depth limit (#136), 50 unique callees (v-call50/51), concurrency (#196),
  permissions (#205), required inputs/secrets missing (YB b38-b40, #131, #317), callee load errors and malformed
  `uses:` (YB, XB, #206, #318), `github.workflow*`/`github.job` in callees (YB, XB, #182), caller `env` not
  passed (YB c21), remote ref forms (XB).
- Remote callee library: branch `fx/wa-lib` (commit 0df002688e), files `wa-lib-m.yml` (= wa-matout `_m.yml`) and
  `wa-lib-t.yml` (= wa-types `_t.yml`). wa-remote calls them with `@fx/wa-lib` (a ref with a slash), `remote_actions: true`.

## Checked and matching

- Calling-job `if:` (wa-if2, both OS chains): `if: failure()` after a failed job, `if: needs.<x>.outputs.go == 'yes'`,
  `if: always()` with a failed need, `if:` false; callee jobs with `needs` + `if: needs.j.outputs.x == 'ok'`,
  `success()`, `failure()`; `toJSON(needs)` in a root callee job is `{}`. Nested calling jobs in a callee with
  `if: inputs.deploy` / `if: ${{ !inputs.deploy }}` where `deploy` comes from `needs.*.outputs` at run time.
- Artifacts and cache across the call (wa-art): caller uploads, callee downloads; callee uploads and
  `cache/save`, a later caller job downloads and `cache/restore` (hit). Both hosts.
- Dynamic matrix inside a callee from `needs.gen.outputs` (+ include), `runs-on` from a needs output, input names
  `my-list` (passed as `MY-LIST`) and `_under`, `inputs['my-list']`, `strategy.job-total/index` of the callee job,
  workflow output with the JSON (wa-dyn).
- Marker check method: besides the harness report (which pairs jobs by name, so jobs renamed by #37 are not
  compared there), every lci marker was compared with the GitHub marker of the same key over all jobs of each fixture
  (both hosts). All equal, except #34 (`max-parallel`) in wa-min-stratwith2. GitHub-only markers: only the deploy
  markers of finding 1.
- Caller matrix + `strategy.*` in `with:` (wa-strat, wa-min-*): run-step values per leg, step-level `if:` on the
  input, `runs-on` from the input, called job `name:` from the input, `continue-on-error` from the input
  (scratch check, Windows), legs with only `strategy.job-index` different are not merged (scratch check).

- Dual trigger `on: {push, workflow_call}` (wa-dual): in the standalone push run `inputs` is `{}`, `inputs.x` is
  null/"" (no workflow_call defaults), `if: inputs.deploy` skips; called with `deploy: false`, values come from `with:`.
- Typed inputs from expressions (wa-types): boolean from `github.ref == ...`, `contains()`, `needs.pre.outputs`,
  `fromJSON('true')`, `1 == 1 && false`; number from literals `1e3`, `1.0`, `0.0000001`, `-1.50`, `${{ 1.5e1 }}`,
  `${{ fromJSON('1e3') }}`: `toJSON`, `format`, raw, `== 'true'`, `== 'false'`, `== true`, `!`, `== '1000'`, `> 10`;
  job `if: inputs.deploy`, `if: inputs.deploy == 'true'`, `if: inputs.deploy != false`,
  `continue-on-error: ${{ !inputs.deploy }}`. Both hosts.
- Callee matrix job outputs (wa-matout, `max-parallel: 1`, legs a then b): a key set by one leg only, the same key
  from both legs (last leg wins), a key set to "" by the last leg, a sibling callee job reading `needs.m.outputs`,
  `jobs.m.result`, `jobs.f.result`/`outputs` of a `continue-on-error` failed job; plain matrix job control. Caller
  matrix of calls (`[dev, prod, qa]`, prod skipped by callee `if:`): `needs.<call>.outputs.e` (= qa),
  `.result`, and a deploy on `outputs.e == 'prod'` skipped.
- Secrets (wa-sec, literal dummy values only): mapped literals; callee workflow-level and job-level `env:` from
  secrets; a step `if: env.JB != ''`; nested `secrets: inherit` (2 levels), explicit subset, `b: ${{ secrets.a }}`,
  no `secrets:`; leaf lengths after inherit. Both hosts.
- Remote callee (wa-remote, `@fx/wa-lib`): caller matrix over os calling a remote callee without strategy; remote
  callee matrix outputs and `needs.<call>.outputs` / `.result`.

## Ruled out

- wa-strat/wa-min-*: names `mxu / j (a)` vs `mxu (a) / j`: #37; the called job listed once when skipped: #39/#66.

- wa-matout Windows `read.fout` (GitHub `fx`, lci ``): the callee job `f` step failed with exit 3221225794
  (0xC0000142, STATUS_DLL_INIT_FAILED): bash did not start (host low memory), so no output was written.
  Linux matches. Host flake: the Windows rerun (`difftest.py win wa-matout`, `findings/out_wa_6.log`) matches.
- Caller matrix + callee `strategy:` or nested call: documented gap (ADR 0086), not tested again.

## Left behind

- Fixture folders `fixtures/wa-dual`, `wa-types`, `wa-matout`, `wa-sec`, `wa-lib`, `wa-remote`, `wa-art`, `wa-dyn`,
  `wa-if2`, `wa-strat`, `wa-min-stratwith`, `wa-min-stratwith2`; results `out/wa-*`; logs `findings/out_wa_1..6.log`.
- Branches on sankalphs/lci-difftest: `fx/wa-dual`, `fx/wa-types`, `fx/wa-matout`, `fx/wa-sec`, `fx/wa-lib`,
  `fx/wa-remote`, `fx/wa-art`, `fx/wa-dyn`, `fx/wa-if`, `fx/wa-if2`, `fx/wa-strat`, `fx/wa-min-stratwith`,
  `fx/wa-min-stratwith2`. Keep `fx/wa-lib` (wa-remote calls it).
- Deleted: harness clones (Windows %TEMP%/lci-difftest-work/fx_wa-*, WSL ~/difftest-work/fx_wa-*), scratch repos,
  GitHub caches `wa-art-u-*`/`wa-art-w-*`, the lci remote-workflow cache entry for `fx/wa-lib` (commit 0df00268 and
  its ref file) on both hosts. No secrets, variables or environments were created. No --isolate slots were used.
