# TK: identifiers and names (job ids, step ids, names, strategy context)

Build: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Main checked by source: 4e2d132b.

## 1. A job id or step id that starts with `__` runs in lci; GitHub refuses the file ("IDs starting with '__' are reserved") (false green)

- OS: both (load check, OS-independent).
- GitHub runs (one file per case, fixture `tk-load`, branch `fx/tk-load`):
  - step id `__x`: https://github.com/sankalphs/lci-difftest/actions/runs/48280966623
    "(Line: 7, Col: 13): The identifier '__x' is invalid. IDs starting with '__' are reserved."
  - step id `__run` (beside an anonymous run step): https://github.com/sankalphs/lci-difftest/actions/runs/48280971666
  - step id `__RUN_2` (upper case): https://github.com/sankalphs/lci-difftest/actions/runs/48280957273
  - job id `__x`: https://github.com/sankalphs/lci-difftest/actions/runs/48280968900
    "(Line: 4, Col: 3): The identifier '__x' is invalid. IDs starting with '__' are reserved."
  - job id `__`: https://github.com/sankalphs/lci-difftest/actions/runs/48280955342
- Actual (lci): `lci plan --json` is `ok: true` for all five files; the jobs run.
- Called workflows too (fixture `tk-call2`): a callee job id `__x` (`_c1.yml`, caller `w1.yml` run
  https://github.com/sankalphs/lci-difftest/actions/runs/48282968016; GitHub: "(Line: 4, Col: 3): The identifier '__x'
  is invalid. IDs starting with '__' are reserved.") and a callee step id `__x` (`_c3.yml`, caller `w3.yml` run
  https://github.com/sankalphs/lci-difftest/actions/runs/48282968238): GitHub refuses the caller
  file and the callee file; lci runs `call / __x` and `call / j` green (WSL leg).
- With `id: __run` lci gives the user step and the next anonymous run step the same name: `GITHUB_ACTION` and
  `github.action` are `__run` in both steps, and `steps.__run.outputs.o` keeps the user step's value (scratch run,
  Windows: `A1=__run|__run`, `A2=__run|__run`, `R=mine|`).
- Not refused by GitHub: step id `_` and `_x` (one underscore, l03), and a step id `__inner` on a
  composite action's inner step in `action.yml` (l05, run 48280975308: the composite runs). lci accepts these too.
- Minimal fixture `fixtures/tk-min-dunder` (harness, both hosts), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48284534681 (startup failure, no jobs:
  "(Line: 10, Col: 13): The identifier '__y' is invalid. IDs starting with '__' are reserved."). lci: exit 0, job
  `__x (windows-latest)` / `__x (ubuntu-latest)` success, `DIFF::dunder_*=__x|__y` (report: "only in lci (success)").

  ```yaml
  name: dunder
  on: push
  jobs:
    __x:
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - id: __y
          run: echo "DIFF::dunder_${{ runner.os }}=${{ github.job }}|${{ github.action }}"
          shell: bash
  ```

- Repro: `python findings/tk_tool.py all tk-min-dunder` (or `python harness/difftest.py all tk-min-dunder`); load only:
  `python findings/tk_plan.py tk-load 'l0[1246]*'` (and `l15*`) -> `ok: true`.
- Likely cause: `internal/workflow/load.go` at 5b2d0a9: the job id loop (load.go:487-491), `validID` (1317) and
  `stepIDError` (1324) check only `[A-Za-z_][A-Za-z0-9_-]*`, the length and duplicates. GitHub also refuses the `__`
  prefix (its generated names `__run`, `__self`, `__<owner>_<repo>` use it). Main 4e2d132b: `stepIDError` at 1906 has
  the same checks and no `__` check (`git show 4e2d132b:internal/workflow/load.go`): still has the bug.
- Severity: medium (false green: a workflow that GitHub never runs passes locally). With `__run` a user id can also
  take the name that lci gives an anonymous run step.
- Duplicate check: sankalphs/lci and Sathvikar01/lci "reserved", "IDs starting", "identifier invalid", "underscore",
  "reserved identifier"; all 575 sankalphs/lci titles grepped for a literal `__` (only #33, #130, #490: generated names).
  No match. Related, not the same: Sathvikar01/lci#275 (closed; invalid characters in ids), #549, #247, #162.

## Fixtures

| fixture | windows | linux | GitHub |
|---|---|---|---|
| tk-load (23 one-case files; load verdicts by `findings/tk_plan.py` vs `findings/up_ghload.py`) | plan: finding 1 (l01 l02 l04 l06 l15) | (plan is OS-independent) | 23 runs, 10 refused |
| tk-load2 (the 13 files both accept) | MATCH (ubuntu jobs skipped by strict policy) | l05 `github.action` `__inner` vs `__self` (#33); step names #202, #204 (comment) | 13 runs |
| tk-ids (ids.yml, strat.yml, names.yml, `_callee.yml`) | #34 (inclonly max-parallel 0 vs 3); #204 job-name comment; 99-char id leg name cut (#204); call unexpanded (ADR 0086) | the same + #95 (`ffonly` matrix `{}` vs null) | 48281739746, 48281739800, 48281740003 |
| tk-ffstr / tk-ffs (strategy literal expression types, 11 files) | both refuse (phase differs, see Ruled out) | the same | 48281749393, tk-ffs runs |
| tk-kw (keyword-like job/step ids and matrix keys read in expressions, callee ids) | MATCH except called-job names (#37) | the same | 48282577318 |
| tk-call2 (`__` ids in called workflows, outputs case) | finding 1 (callee variant) | finding 1 | 48282968016, 48282968238, 48282968190 |
| tk-min-dunder (finding 1, minimal) | finding 1 (job `__x` green) | finding 1 | 48284534681 (startup failure) |
| tk-min-misc (step names of 304 / 320 chars) | MATCH (GitHub does not cut step names) | MATCH | 48284542834 |
| tk-min-numid (step `id: 123`, load only) | both refuse (same text) | - | 48284515869 |
| tk-call3 (workflow_call outputs `jobs.<ID>` in other case, Linux) | - | MATCH | 48283241975 |

## Comment candidates

- **#204** (open, name edge cases; two more job-name cases, both hosts, fixture `tk-ids` `names.yml`,
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48281740003):
  - A job `name:` expression that evaluates to `''` (`name: ${{ matrix.none }}`): GitHub names the job by its id
    (`nm2`); lci gives the leg the name `''` (`jobs[]` key `names.yml/`).
  - A job `name:` expression with leading blanks (`name: "  lead-${{ matrix.os }}"`): GitHub trims it
    (`lead-ubuntu-latest`); lci keeps `  lead-ubuntu-latest`.
  - The existing #204 comments cover only text names (`"  lead and trail  "`, block scalars) and a step `name: ~`;
    these two are expression names.
  - Main 4e2d132b: `internal/planner/matrix.go` `legName` (line 557) returns the `expr.InterpolateString` result
    without `TrimSpace` and without the job-id fallback (only the text path trims); its caller `plan.go:1024` and the
    run-time evaluation `runner.go:812` add neither. Still on main (source reading).
  - Not proposed: a literal step `name: ''` shows `run` on GitHub and the default `Run echo ...` in lci (tk-load2 l17,
    https://github.com/sankalphs/lci-difftest/actions/runs/48281730572): same as the existing #204 comment on `name: ~`.

## Notes

- Not re-run by TK (covered before): node-action and composite `github.action`, repeated-action suffix (#33, #130,
  #490, #491; zy.md, uj.md, vs.md); duplicate step ids and case-only duplicates (ADR 0087, vy.md s10, ww.md `v_TRUE`/`v_True`);
  `strategy.max-parallel` in a job without a matrix (YZ comment on #34; the `bare`/`ffonly` markers do not print it);
  100/101-char ids, `1job`, `a.b`, `-ab`, `jöb` (r.md, v.md); job `name:` context availability (m.md m-avail).
- Created no secrets, variables or environments. WSL `/tmp/tk-*` was already gone at cleanup.
- Driver: `findings/tk_tool.py` (private LCI_STATE_DIR/LCI_ACTIONS_DIR/DIFFTEST_WORK under %TEMP%/tk-* and /tmp/tk-*,
  memory check). Load verdicts: `findings/tk_plan.py <fx>` (one file per temp repo, `lci plan --json`), GitHub texts:
  `findings/up_ghload.py <fx>`. Generator: `findings/tk_gen_load.py`.

## Checked and matching

- Load verdicts (tk-load): job ids `Build` + `build` refused by both ("'build' is already defined", same line);
  job ids `if`, `needs`, `jobs`, `steps`, `uses`, `with`, `name`, `env`, `github`, `secrets`, `matrix`, `strategy`,
  `runs-on`, `on`, `push`, `job`, quoted `'true'`/`'null'`/`'yes'`, plain `true:`, `yes:`, `off:`, `No:` accepted by both;
  `needs: [a, A]` and `needs: [a, a]` accepted by both; job `name: ''`, step `name: ''`, job/step names with a
  newline accepted by both; job `name:` with `secrets`, `env`, `steps` refused by both ("Unrecognized named-value");
  step name with `secrets` accepted by both.
- Run-time ids (tk-ids, tk-kw, both hosts): `github.job` / `GITHUB_JOB` for `_lead`, `a-`, `a--b`, a 99-char id,
  `true`, `null`, `NaN`, `Infinity`, keyword job ids, callee job ids `_Inner-Job` and `true`; `needs.<id>` in any case
  (`needs._LEAD`, `needs['_LEAD']`, `needs.A-`, `needs.TRUE`, `needs.nan`) and `needs` lists in other case;
  `steps.<id>` in any case (`steps.MYSTEP`, `steps['mYsTeP']`, `steps.TRUE`, `steps.Null`, `steps.nan`), ids `_`,
  `a-`, `true`, `false`, `null`, `NaN`, `Infinity`, `if` read as `steps.true.outputs.o` etc.; matrix keys `true`/`null`
  read as `matrix.true`, `matrix['true']`; `jobs.INNER-JOB` / `jobs['Inner-Job']` / `jobs.SECOND` in
  `on.workflow_call.outputs`.
- Step names of 304 and 320 characters (text and expression): not cut on GitHub, not cut in lci (tk-min-misc).
- Step `id: 123`: both refuse ("The identifier '123' is invalid ...").
- `github.action` / `GITHUB_ACTION`: `__run`, `__run_2`, then `__run_3` after two `actions/checkout@v4` steps (both hosts).
- Strategy (both hosts): job without strategy `0/1/true` (also in job `name:` and job `env:`); `fail-fast: false`
  without matrix `0/1/false`; include/exclude legs: `job-index` order and `job-total` 5, `max-parallel: 3`,
  include-only matrix `job-index` 0..2 / 3; `fail-fast: ${{ github.event_name == 'push' }}` and
  `max-parallel: ${{ fromJSON('2') }}`; `timeout-minutes: ${{ strategy.job-total }}` and `continue-on-error` with
  strategy; `github.job` in a matrix job (`incl`).
- Names (both hosts): job name with `matrix`, `vars` (unset), `inputs` (push), `github.event_name`
  (`n1-ubuntu-latest---push`); job name with a newline from `fromJSON` (`ja\njb`); literal job `name: ''` gives the
  job id; step names with `env` from `GITHUB_ENV`, `steps.<id>.outputs`/`outcome` of an earlier step
  (`env-dyn-out-out1-st-success`: evaluated when the step starts, on both), `secrets` (`sec--x-Linux`), a newline
  (cut to the first line `sa` / `s1`), a leading tab (trimmed).

## Ruled out

- `needs: [a, B]` in job `b` (self in another case): both refuse; GitHub "Job 'b' depends on unknown job 'B'.",
  lci "needs cycle: b -> b". Only the text differs.
- Strategy literal expression types (tk-ffs, 11 files): `fail-fast: ${{ 'false' }}` / `'true'` / `'x'` / `''` /
  `'FALSE'` and `max-parallel: ${{ '2' }}` / `'x'`: both refuse the file at load ("Unexpected value 'false'").
  `fail-fast: ${{ 0 }}` / `${{ 1 }}` and `max-parallel: ${{ true }}`: GitHub accepts the file and fails the run
  ("Error when evaluating 'strategy' for job 'j'. ... Unexpected value '0'", runs 48282570457, 48282570466,
  48282570619), lci refuses at load. Both red; with #49 (fixed on main) the lci refusal also stops other workflows.
  `fail-fast: ${{ fromJSON('false') }}` runs on both.
- A called job with its own `strategy` under a caller matrix is not expanded (`unsupported:reusable-workflow`): ADR 0086
  ("when no called job has its own strategy").
- Matrix job legs and call legs that `--os-policy strict` skips on one host (harness pairing), and the
  `tk-call2` `w2.yml` needs chain skipped on each host: harness design; redone as `tk-call3` (Linux).
