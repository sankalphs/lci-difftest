# VR: expression rewrite paths not yet covered (lci 5b2d0a9 vs GitHub)

Area: `githubWhole`, `githubExtra`, `jobWhole`/`jobStatusOuter` (job context outside and inside a composite),
`jobServices`, `stepsCancelled`, `case()`; each combined with constructs that need other rewrites.
Generators: `findings/vr_gen.py` (vr-gen1), `findings/vr_jif.py` (vr-jif), `findings/vr_cancel.py` (vr-cancel2),
`findings/vr_min.py` (vr-min-ghwhole, vr-min-jobstar, vr-gen2), `findings/vr_min2.py` (vr-min-stepscancel,
vr-min-compcancel). Cases: `findings/vr_cases_*.json`. Compare: `PYTHONIOENCODING=utf-8 python findings/vp_cmp.py <fixture> <cases.json>`.

Rewrites at 5b2d0a9 (`internal/expr/expr.go` `evaluate`): `literalAccess`, `numberLiterals`, `githubExtra`, `githubWhole`,
`jobStatusOuter`, `jobWhole`, `jobServices`, `stepsCancelled`, then per part `wildcards`, `stringIndexes`,
`arrayProperties`, `funcCalls` (incl. `caseCall`, `lazyError`), `floatIndexes`, `nullCompares`, `structTruthy`; Linux
`envFix`; after evaluation `envUnmangle`, `normalize`. On main: `numberLiterals` is replaced by `actSyntax`; `wildcards`
takes the needs order; the other names and the order are the same. `envcase.go` (the whole-context rewrites) is
unchanged on main.

## 1. `githubWhole` copies the github context: `github['event'] == github.event` is false (GitHub true), and `if:` gates on it skip steps and jobs

- OS: both (Windows and WSL Linux), lci 5b2d0a9. Still on main: yes, from the code (`githubWhole` unchanged; main `nullcmp.go` changes only case folding).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48107233639 (`fixtures/vr-min-ghwhole`). Fuzz runs:
  https://github.com/sankalphs/lci-difftest/actions/runs/48106384837 (`vr-gen1`, 11 of 74 GW cases), job `if:`
  https://github.com/sankalphs/lci-difftest/actions/runs/48106401964 (`vr-jif`, j01, j07, j09).
- Severity: medium. Wrong value with no error; a step `if:`, a job `if:` and an `if:` inside a composite action are
  skipped in lci and run on GitHub.

Minimal workflow (`fixtures/vr-min-ghwhole/.github/workflows/vr.yml`, matrix ubuntu + windows; the fixture also has the
same cases in `with:` of a local composite action and in the action's own `env:`/`if:`):

```yaml
      - name: values
        env:
          M0: "=${{ github.event == github.event }}"                       # control: true on both
          M1: "=${{ github['event'] == github['event'] }}"                 # control: true on both
          M2: "=${{ github['event'] == github.event }}"
          M3: "=${{ github[format('{0}', 'event')] == github.event }}"
          M4: "=${{ contains(github.*, github.event) }}"
          M5: "=${{ github['event'].head_commit == github.event.head_commit }}"
          M6: "=${{ contains(github.event.commits, github['event'].commits[0]) }}"
          M7: "=${{ fromJSON('[10,20]')[github['event'] == github.event] }}"  # also #522
        run: for k in M0 M1 M2 M3 M4 M5 M6 M7; do echo "DIFF::$k=[${!k}]"; done
      - name: gate g1
        if: github['event'] == github.event
        run: echo "DIFF::if.g1=ran"
  if-j1:
    if: github['event'] == github.event
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| M0, M1 (controls) | `=true` | same |
| M2-M6 | `=true` | `=false` |
| M7 (compare inside an index: #522 on top) | `=20` | `=` |
| step `if:` g1, g2; job `if:` j1, j2; action `if:` | run | skipped |
| composite `with:` WM2-WM7, action `env:` A1 (= M2) | as M2-M7 | as M2-M7 |

M7 is also #522 (a compare inside an index is decided by plain act; a plain false index gives 10). M2-M6 and the gates need no other rewrite.

Repro: `python harness/difftest.py all vr-min-ghwhole`.

Expected (GitHub): `github['event']` and `github.event` read the same object; GitHub compares objects by instance, so
they are equal; `github.*` holds that same object.

Actual (lci): `githubWhole` (`internal/expr/envcase.go:291`) replaces every `github` that is not the receiver of
`github.NAME` with one `fromJSON('<json of act's github context + extra>')` literal (it runs because `github.Extra`
is always set, `internal/runner/runner.go:502`). A literal string index `github['event']` is replaced too (`jobWhole`
at `:380` leaves `job['NAME']` alone; `githubWhole` has no such case). The literal makes new maps, so an object read
through `github[...]` or `github.*` is never the instance that `github.event` reads, and `nullCompares`/`containsItem`
compare maps by pointer. `github['event'] == github['event']` matches because both sides are the same literal text.
Also in vr-gen1: `github['event'].repository`, `['commits']`, `github[env.K]`, `contains(github['event'].commits,
github.event.commits[0])`, `github['event'].commits[0] == github.event.commits[0]`. Strings, numbers and booleans read
through `github[...]` match (vr-gen2: 41 fields `github['X'] == github.X`, all equal).

Duplicate check: not filed. Related: #469 (open: `.*` filters break object identity; here no filter is needed:
`github['event']` alone breaks it, and `github.*` breaks for the same reason), Sathvikar01/lci#658 (closed: github
compares unequal to itself, the fix that added `instances`), #94 (missing fields).

## 2. `job.*` outside a composite action is not flattened: `contains(job.*, 'success')` is false and `join(job.*.status, ',')` is `success` (GitHub true and empty)

- OS: both, lci 5b2d0a9. Still on main: likely yes (main `filterStart`, `internal/expr/rewrite.go:1379`, flattens only
  act's `steps` and `needs` maps; the job context is act's struct).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48107247980 (`fixtures/vr-min-jobstar`); fuzz:
  https://github.com/sankalphs/lci-difftest/actions/runs/48106384837 (`vr-gen1` JW00, JW01, JW21, gate g02).
- Severity: low. Needs `job.*`; wrong value with no error; flips an `if:`.

Minimal workflow (`fixtures/vr-min-jobstar`, same layout as finding 1):

```yaml
        env:
          J0: "=${{ contains(runner.*, runner.os) }}"                      # control: true on both
          J1: "=${{ contains(job.*, 'success') }}"
          J2: "=${{ contains(job.*, job.status) }}"
          J3: "=${{ join(job.*.status, ',') }}"
          J5: "=${{ fromJSON('[10,20]')[contains(job.*, 'success')] }}"
      - name: gate g1
        if: contains(job.*, 'success')
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| J0 (control) | `=true` | same |
| J4 `job.*[0] == job.status` | `=false` | same (match) |
| J1, J2 | `=true` | `=false` |
| J3 | `=` | `=success` |
| J5 | `=20` | `=10` |
| step `if:` g1 | runs | skipped |
| composite `with:` WJ1-WJ5 | as J1-J5 | as J1-J5 |
| action `env:` `contains(job.*, 'success')`, `join(job.*.status, ',')`, action `if:` | `=true`, `=`, runs | same (match) |

Repro: `python harness/difftest.py all vr-min-jobstar`.

Actual (lci): outside a composite, `jobWhole` does not run (`internal/expr/envcase.go:361`: only with a parent job
status), and `wildcards` (`internal/expr/rewrite.go:1157`) leaves a filter on act's `JobContext` struct to act, which
gives the struct itself as the one item: `contains` finds no `success` item, and `.status` of that item is `success`.
Inside a composite, `jobWhole` turns `job` into a fromJSON literal first, and the same forms match. `runner.*`,
`strategy.*`, `matrix.*`, `env.*`, `github.*` (scalar items) match.

Duplicate check: not filed. Related, closed: #311 (filters on `steps`/`needs` entries not flattened; its fix covers only
those two contexts). #94 (job fields).

## 3. `stepsCancelled` misses computed and filter reads: after a job timeout `steps[env.ID].outcome` is `success`, `contains(steps.*.outcome, 'cancelled')` false

- OS: both, lci 5b2d0a9. Still on main: yes (`stepsCancelled` unchanged; main `filterStart` builds `steps.*` items from
  act's step results, which have no cancelled value).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48107843578 (`fixtures/vr-min-stepscancel`; the
  harness did not get the ubuntu job log, its markers are in `findings/out_vr_4.log`, job 147624361415, all as Windows);
  fuzz: https://github.com/sankalphs/lci-difftest/actions/runs/48107219243 (`vr-cancel2`, 38 forms).
- Severity: medium. Cleanup steps that check whether a step was cancelled take the wrong branch: an
  `if: always() && steps[env.ID].outcome == 'success'` step runs in lci and not on GitHub, and the `== 'cancelled'` gate
  is skipped.

Minimal workflow (`fixtures/vr-min-stepscancel/.github/workflows/vr.yml`):

```yaml
env:
  KSID: st
jobs:
  vr:
    timeout-minutes: 1
    steps:
      - uses: actions/checkout@v4
      - id: ok
        run: echo "DIFF::ok=ran"
      - id: st
        run: |
          echo "o1=x" >> "$GITHUB_OUTPUT"
          sleep 100
      - name: values
        if: always()
        env:
          S0: "=${{ steps.st.outcome }}"                                   # control: cancelled on both
          S1: "=${{ steps[format('{0}', 'st')].outcome }}"
          S2: "=${{ steps[env.KSID].conclusion }}"
          S3: "=${{ contains(steps.*.outcome, 'cancelled') }}"
          S4: "=${{ join(steps.*.outcome, ',') }}"
          S5: "=${{ fromJSON('[10,20]')[steps[env.KSID].outcome == 'cancelled'] }}"
        run: for k in S0 S1 S2 S3 S4 S5; do echo "DIFF::$k=[${!k}]"; done
      - name: gate g1
        if: always() && steps[env.KSID].outcome == 'cancelled'
        run: echo "DIFF::if.g1=ran"
      - name: gate g2
        if: always() && contains(steps.*.outcome, 'cancelled')
        run: echo "DIFF::if.g2=ran"
      - name: gate n1
        if: always() && steps[env.KSID].outcome == 'success'
        run: echo "DIFF::if.n1=ran"
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| S0 (control), gate g0 (`steps.st.outcome`) | `=cancelled`, runs | same |
| S1, S2 | `=cancelled` | `=success` |
| S3 | `=true` | `=false` |
| S4 | `=success,cancelled` | `=success,success` |
| S5 | `=20` | `=10` |
| gate g1, g2 | run | skipped |
| gate n1 | skipped | runs |

vr-cancel2 adds: `toJSON(steps.*.outcome)`, `steps[format('{0}', 'ST')].outcome`, `steps.st.outcome ==
steps[format('{0}', 'st')].outcome` (lci false). `steps.st`, `steps['st']`, `(steps).st`, `steps.ST`, `steps['st']['outcome']`,
`steps.st == steps['st']`, outputs and `!!steps.st` match.

Repro: `python harness/difftest.py all vr-min-stepscancel` (each leg waits for the 1-minute job timeout).

Actual (lci): act's step status has no cancelled value (it reads success; Sathvikar01/lci#153, closed, added `stepsCancelled`). `stepsCancelled`
(`internal/expr/envcase.go:445`) fixes only the forms that `rewritePropsText` (`:485`) knows: `steps.ID`, `steps['ID']`
and `(steps).ID`. A computed index (`steps[env.K]`, `steps[format(...)]`) and a filter (`steps.*`) still read act's
`success`.

Duplicate check: not filed. Related: #216/#336 (job timeout and always() steps, other symptoms), #311 (closed, filter
values), #469 (identity). Fork: Sathvikar01/lci#729 (closed: parenthesized receivers, the `(steps).ID` case).

## 4. A composite action that starts after the job timeout (`if: always()`) skips its inner steps and gives empty outputs; GitHub runs them (cleanup actions do nothing)

- OS: both, lci 5b2d0a9. Still on main: yes (`legRun.status`, `internal/runner/leg.go:99` on main, unchanged).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48107854801 (`fixtures/vr-min-compcancel`); first
  seen in https://github.com/sankalphs/lci-difftest/actions/runs/48107219243 (`vr-cancel2`: no inner marker of the
  composite in lci, 44 on GitHub).
- Severity: medium. A cleanup composite action (`if: always()` after a timeout) runs only its `always()` inner steps in
  lci; the composite step reports success (the job is cancelled on both sides): silent. Not an expression rewrite; found while testing `stepsCancelled`.

Minimal fixture (`fixtures/vr-min-compcancel`): the same `timeout-minutes: 1` job as finding 3, then

```yaml
      - name: composite
        id: comp
        if: always()
        uses: ./.github/actions/vr
        with:
          x: "=${{ steps.st.outcome }}"
      - name: after
        if: always()
        env:
          R: "=${{ steps.comp.outputs.r }}"
        run: echo "DIFF::after.R=[$R]"
# .github/actions/vr/action.yml (runs.using: composite; outputs r: ${{ steps.i1.outputs.r }})
    - id: i1
      shell: bash
      run: |
        echo "DIFF::inner1=ran x${{ inputs.x }}"
        echo "r=set" >> "$GITHUB_OUTPUT"
    - if: always()
      shell: bash
      run: echo "DIFF::inner2=ran ${{ steps.i1.outcome }}"
    - if: success()
      shell: bash
      run: echo "DIFF::inner3=ran"
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| inner1 (no `if:`) | `ran x=cancelled` | not run |
| inner2 (`always()`) | `ran success` | `ran skipped` |
| inner3 (`success()`) | `ran` | not run |
| after.R (action output) | `=set` | `=` |
| composite step result | success | success |

Repro: `python harness/difftest.py all vr-min-compcancel`.

Expected (GitHub): inside a composite action, the implicit status check and `success()` read the status of the action
(`github.action_status`, `success` on GitHub here, vr-cancel2 marker `act.A04`), not the cancelled job.

Actual (lci): `composite` (`internal/runner/action.go:247`) saves and clears `lr.failed` for the action, but not
`lr.cancelled`; `legRun.status` (`internal/runner/leg.go:95`) then gives `cancelled` inside the action, so each inner
step without `always()` or another status function is skipped (`internal/runner/step.go:82`) and `success()` is false.

Duplicate check: not filed. Related: #217 (open, low: `job.status` inside a composite stays success after the job
timeout; GitHub cancelled; the other direction, same scope mix-up), #216 (a running always() step is cut off),
Sathvikar01/lci#624 (closed: composite step timeout and inner always() steps).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vr-gen1 (138 cases in step env + 126 in composite with: + 29 in the action's env, 12 step if, 3 action if) | 37 diffs: findings 1, 2; ids empty (ADR 0085, ruled out) | same |
| vr-jif (11 job if:) | j01, j07, j09 skipped (finding 1); others match (GitHub step list empty for some jobs: API) | same |
| vr-cancel (first try) | refused at load, as GitHub (status functions in env:): match | same |
| vr-cancel2 (38 forms after a job timeout, step env + composite with: + action env) | 55 diffs: findings 3, 4; `steps.*.outcome[1]` (#311) | same |
| vr-gen2 (41 fields `github['X'] == github.X`, 41 `toJSON` forms, 12 more) | 7 diffs: #94/#207 (see Notes) | same |
| vr-min-ghwhole | finding 1 (M2-M7, WM2-WM7, A1, g1, g2, j1, j2, action if) | same |
| vr-min-jobstar | finding 2 (J1-J5, WJ1-WJ5, g1) | same |
| vr-min-stepscancel | finding 3 (S1-S5, g1, g2, n1) | same (GitHub ubuntu markers from the job log) |
| vr-min-compcancel | finding 4 (inner1-3, after.R) | same |

GitHub runs: vr-gen1 https://github.com/sankalphs/lci-difftest/actions/runs/48106384837, vr-jif 48106401964,
vr-cancel 48106391533 (startup failure, as lci), vr-cancel2 48107219243, vr-gen2 48107259426, vr-min-ghwhole
48107233639, vr-min-jobstar 48107247980, vr-min-stepscancel 48107843578, vr-min-compcancel 48107854801.

## Comment candidates

- **#469** (filters break object identity): `githubWhole` (finding 1) also breaks `contains(github.*, github.event)`;
  if the orchestrator files finding 1 as a comment on #469 instead, the root cause is a different rewrite
  (`internal/expr/envcase.go:291`, no filter needed).
- **#311** (closed, filters on context entries): `job.*` is not covered by its fix (finding 2); and after a job timeout
  `steps.*.outcome[1]` is `success` in lci, `Array` on GitHub (vr-cancel2 C29), the `needs.*.result[0]` form of #311.

## Notes

- `case()`: GitHub documents it (`case(pred1, val1, ..., default)`). lci 5b2d0a9 refuses it at load in a workflow and
  also in a local composite `action.yml` (`Unknown Function Call case`, local probe): #128 (closed, fixed on main).
  No value compare is possible on the installed build; `caseCall` (`internal/expr/rewrite.go:364`) was not compared.
- vr-gen2: `toJSON(github['X']) == toJSON(github.X)` is false in lci for `repositoryUrl`, `secret_source`,
  `job_workflow_sha`, `output`, `state`, `step_summary` (GitHub true): one side reads act's struct (`""` for a field act
  lacks or leaves empty, #207 closed, #94), the other the `githubWhole` literal (`null`). `job[format('{0}',
  'container')] == job.container` is false (GitHub true): act's `job.container` is `{}` not null (#94), two copies.
- The harness did not get the GitHub ubuntu job log of vr-min-stepscancel (all markers None); `gh run view --job
  147624361415 --log` has them (`findings/out_vr_4.log`: S0-S5, if.g0-g2; n1 did not run): equal to the Windows GitHub values.
- Not tested: `literalAccess`, `evalIfTemplate`, `envUnmangle`; `stepsCancelled` after fail-fast and for an inner step of a
  composite; `!!job` / `job && 'Y'` outside a composite (covered by VP / #528).
- No secrets, variables or environments were created. No downloads (only the checkout shim and local actions).

## Checked and matching

- `githubWhole`: `github != null`, `!!github`, `!github`, `github && 'Y'`, `github['event_name']` in 7 spellings/forms
  (case-variant receiver and key, `format()`, `env.K`, parens), `github[null|1|1.5|true]`, `github['nosuch']` null
  forms, `contains(github, ...)`, `startsWith(github, ...)`, `format('{0}', github)`, `github.*` scalars, `github.*.ref`,
  index/compare combos (`fromJSON('[10,20]')[!!github]`, `&& 1.5 || 0.5`, lower-case order), 41 `github['X'] ==
  github.X` fields, `toJSON(github['event']) == toJSON(github.event)` and the event parts, `forced`/`created`/`distinct`.
- `githubExtra`: `ref_protected` in 14 forms (case, parens, index, compares with `false`/`'false'`/`0`, `toJSON`,
  `format`), `workflow_sha`, `workflow_ref` parts, `triggering_actor`.
- `jobStatusOuter`/`jobWhole` inside a composite (29 cases: `job.status` forms, `job == job`, `!!job`, `job.*`,
  `github.action_status` forms, `github['event_name']`): all match.
- `job` outside a composite: `job['status']`, `job[format(...)]`, `job.STATUS`, `JOB.status`, `(job).status`,
  `job[env.K]`, `job == job`, `format('{0}', job)`, compares and index combos.
- `.*` on `runner`, `strategy`, `matrix`, `env`, `steps.*.outcome` (no cancel), `github`.
- Job `if:` with `github['event_name']`, `github[format(...)]`, `!github.ref_protected`, `contains(github.*.ref, ...)`,
  `github.workflow_sha == github.sha`.

## Ruled out

- `github.actor_id`, `github.repository_id`, `github.repository_owner_id` are empty in lci (`> 0` false, `== ''` true):
  ADR 0085, lci stays offline without `--hosted` and does not know the ids. Design.
- `jobServices`: needs `services:` with a running Docker daemon on Linux and an image pull (ADR 0002, ADR 0081). Docker
  is not running and downloads must stay at zero: not tested.
- vr-cancel (status functions in step `env:`): refused by GitHub and lci.
