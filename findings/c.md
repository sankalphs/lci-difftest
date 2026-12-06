# Findings: prefix c (workflow semantics, language-neutral)

lci version for all findings: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64)` (the WSL `~/.local/bin/lci` is the same commit).

Steps to reproduce (all findings): from `D:\Coding\lci-difftest`, run `python harness/difftest.py all <fixture>`, then read `out/<fixture>/report.md`.
By hand: clone branch `fx/<fixture>` of sankalphs/lci-difftest and run `lci run --json --os-policy strict --no-cache`.

---

## 1. `::add-mask::` does not mask the encoded forms of a value (URL, JSON, base64)

- OS: both
- Fixture: `c-min-mask-encoded` (also seen in `c-cmds`, marker `pct`)

```yaml
on: push
jobs:
  mask:
    runs-on: ubuntu-latest   # also windows-latest
    steps:
      - shell: bash
        run: |
          echo "::add-mask::my secret%val"
          echo "DIFF::url=my%20secret%25val"
          echo '::add-mask::q"uo\te'
          echo 'DIFF::json=q\"uo\\te'
          echo "::add-mask::basesixtyfour"
          echo "DIFF::b64=$(printf '%s' basesixtyfour | base64)"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641421625): `url=***`, `json=***`, `b64=***`. The runner masks the URL-escaped, JSON-escaped and base64 forms of each secret too (its value encoders).
- Actual (lci): `url=my%20secret%25val`, `json=q\"uo\\te`, `b64=YmFzZXNpeHR5Zm91cg==`. The masked value leaks in its encoded forms. This also applies to secrets.
- Likely cause: `internal/runner/output.go:44` `masker.add` registers only the value and its lines, with no encoded variants.
- ADR check: ADR 0033 covers `::add-mask::` and does not mention encoded forms.
- Duplicate check: searched "add-mask url encoded" and "mask encoded", and "mask" in titles, in sankalphs/lci and Sathvikar01/lci. Found #352 and #52 (closed; job scope and minimum length). No match.

## 2. `github.action` of a local action (`uses: ./...`) is `__run_N`, not `__self`

- OS: both
- Fixture: `c-min-action-local` (also `c-context`)

```yaml
# .github/actions/who/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::local_${{ github.action }}=$GITHUB_ACTION"
# workflow
jobs:
  act:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/who
      - uses: ./.github/actions/who
      - shell: bash
        run: echo "DIFF::run_after_local=${{ github.action }} $GITHUB_ACTION"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641426704): the first call is `__self`, the second is `__self_2`, and the later run step is `__run __run`.
- Actual (lci): the calls are `__run` and `__run_2`, and the later run step is `__run_3 __run_3`. A local action takes a `__run` number, so every later anonymous run step is renumbered.
- Likely cause: `internal/runner/leg.go:364` `nextAction` returns `""` for `./` actions, and `actionName` (leg.go:410) then counts the step as a run step. GitHub uses `__self` with its own `_2`, `_3` counter.
- Duplicate check: searched "__self" and "github.action composite". Only #845 (Sathvikar01, closed, about `if` on `github.action` of an action step). Not the same.

## 3. Inside a composite action, `github.action` is the inner step's id, not the calling step's name

- OS: both
- Fixture: `c-min-action-composite-id` (also `c-composite`, marker `nested_action_name`)

```yaml
# .github/actions/inner/action.yml
runs:
  using: composite
  steps:
    - id: u
      shell: bash
      run: echo "DIFF::inside=${{ github.action }} $GITHUB_ACTION"
# workflow step
      - id: outer
        uses: ./.github/actions/inner
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47642203342): `inside=outer outer`. At any depth, a step in a composite sees the name of the top-level workflow step. In `c-composite` (https://github.com/sankalphs/lci-difftest/actions/runs/47641377200), the step of a nested composite (`greet` → `upper` → step `u`) prints `g`, `bad` and `__self`, the names of the three top-level `greet` calls (`id: g`, `id: bad`, no id). The GitHub log context shows `id=__self.__run`.
- Actual (lci): `inside=u u`, the inner step's own id (also `u` for all three calls in c-composite).
- Likely cause: the composite child steps get their own `actionID`/`actionName` in `internal/runner/leg.go:344` and `:410`, not the name of the top-level step. Findings 2 and 3 probably share one root cause: finding 2's markers are also printed from inside a composite, and the top-level name of a local action is `__self`. The orchestrator can merge them.
- Duplicate check: title searches for "github.action" found #209, #774 and #845 (Sathvikar01, all closed). #774 "Action hook conditions do not receive `github.action` for the calling step" is the closest. It is about pre/post hooks, not composite child steps. No exact match.

## 4. `strategy.max-parallel` is 0 when it is not set

- OS: both
- Fixture: `c-min-max-parallel` (also `c-context`)

```yaml
jobs:
  mat:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        k: [a, b, c]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::mp_${{ matrix.k }}=${{ strategy.max-parallel }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641431820): `6`, the number of legs. For a 2-leg matrix in `c-context` it is `2`. An explicit `max-parallel: 1` gives `1` on both sides.
- Actual (lci): `0`.
- Likely cause: `internal/planner/plan.go:570` puts `float64(pj.MaxParallel)` into the strategy context, and that is 0 ("no limit", types.go:245) when the key is not set.
- Duplicate check: "strategy.max-parallel" and "max-parallel" in titles found #341, #369 and #586 (Sathvikar01, closed: input timing, explicit 0, string values). Not the same.

## 5. A job-level `defaults.run` is merged key by key with the workflow `defaults.run`; GitHub replaces it

- OS: both (Windows shows it as a different shell; Linux as a different working directory and `pipefail`)
- Fixture: `c-min-defaults-merge` (also `c-defaults`)

```yaml
defaults:
  run:
    shell: bash
    working-directory: sub
jobs:
  only_wd:
    runs-on: windows-latest   # matrix ubuntu/windows in the fixture
    defaults:
      run:
        working-directory: .
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::wd_shell=bash-$BASH_VERSINFO"
  only_shell:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::sh_in_sub=$([ -f marker.txt ] && echo yes || echo no)"   # sub/marker.txt exists
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47642194981):
  - In `only_wd`, the workflow `shell: bash` does not apply. On Windows the step runs in pwsh (`wd_shell=bash-`, `$-` printed literally). In `c-defaults` (https://github.com/sankalphs/lci-difftest/actions/runs/47641373028) the bash script fails under pwsh. On Linux it runs in the default `bash -e` (`pipefail off`).
  - In `only_shell`, the workflow `working-directory: sub` does not apply (`sh_in_sub=no`, on both OSes).
- Actual (lci): `wd_shell=bash-5` on Windows, `pipefail on` on Linux (c-defaults), and `sh_in_sub=yes`. lci takes the missing key from the workflow defaults.
- Likely cause: `internal/planner/steps.go:344` falls back to `w.Defaults.Shell` when `j.Defaults.Shell` is empty, and `internal/runner/step.go:795-799` does the same for the working directory. GitHub uses the workflow `defaults.run` only when the job has no `defaults.run` at all.
- ADR check: ADR 0009 states the order step → job defaults → workflow defaults "as on GitHub". The run above contradicts it when the job has a `defaults.run` without `shell`.
- Duplicate check: searched "defaults.run job workflow merge" and "job defaults replace workflow defaults", and "defaults" in titles. Found #662, #656, #219 and #636 (closed, other topics). No match.

## 6. Outputs of a failed reusable-workflow call are dropped

- OS: both
- Fixture: `c-min-failed-outputs` (also `c-reusable`, marker `u_callfail_out`)

```yaml
# callee.yml
on:
  workflow_call:
    inputs: { os: { type: string, required: true } }
    outputs:
      v: { value: "${{ jobs.inner.outputs.v }}" }
jobs:
  inner:
    runs-on: ${{ inputs.os }}
    outputs: { v: "${{ steps.s.outputs.v }}" }
    steps:
      - id: s
        shell: bash
        run: echo "v=called-before-failure" >> "$GITHUB_OUTPUT"
      - shell: bash
        run: exit 1
# caller
jobs:
  call:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    uses: ./.github/workflows/callee.yml
    with: { os: "${{ matrix.os }}" }
  use:
    needs: [call]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: echo "DIFF::call_v=[${{ needs.call.outputs.v }}]"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47642199199): `call_v=[called-before-failure]`. A plain failed job (`produce` in the same fixture) also keeps its outputs. That case matches in lci.
- Actual (lci): `call_v=[]`. In lci's result the call job `call` is `skipped` with reason `skip:if-false`, though `needs.call.result` is `failure`.
- Likely cause: not located. ADR 0078 says that the result job `j` has `on.workflow_call.outputs` as its outputs, so `needs.j.outputs` works. Here that result job is reported `skipped` (`skip:if-false`), so its outputs are probably never evaluated. See the call result handling in `internal/runner/runner.go:516` and the needs-output assignments near `runner.go:680-735`. Not tested without a caller matrix: both fixtures call with a matrix.
- Duplicate check: searched "failed job outputs", "outputs of a failed job" and "call outputs" (title). Found #111, #627, #11, #67 and #630 (Sathvikar01, closed). None is about outputs of a failed call.

## 7. A called job under a caller matrix is named `call / inner (os)`; GitHub names it `call (os) / inner`

- OS: both
- Fixtures: `c-min-failed-outputs`, `c-reusable` (workflow as in finding 6)
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47642199199): job `call (ubuntu-latest) / inner`.
- Actual (lci): leg `call / inner (ubuntu-latest)`. The result also has an extra job `call` (the call's result job).
- Likely cause: `internal/workflow/call.go:314` sets `c.Name = callerName + " / " + name`. Then `legName` (`internal/planner/matrix.go:428`) adds the caller's matrix values at the end of the whole name.
- ADR check: ADR 0078 names a called job `j / c` "as on GitHub"; it does not cover a caller matrix. ADR 0086 expands the caller matrix but says nothing about the name.
- Duplicate check: searched "reusable workflow matrix job name", "called job name matrix" and "matrix name" in titles. No match (#731 is about secrets).

## 8. A matrix value that is an object or array is written as JSON in the job name

- OS: both
- Fixture: `c-min-matrix-object-name` (also `c-matrix`, job `objmat`)

```yaml
jobs:
  obj:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
        cfg:
          - { name: alpha, n: 1 }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::cfg=${{ matrix.cfg.name }}"
  arr:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
        pair:
          - [x, 2]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: exit 1
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641777148): `obj (ubuntu-latest, alpha, 1)` and `arr (ubuntu-latest, x, 2)`. GitHub lists the values of the object or array, in their order.
- Actual (lci): `obj (ubuntu-latest, {"n":1,"name":"alpha"})` and `arr (ubuntu-latest, ["x",2])`. The leg names and job keys in lci's result differ from GitHub's.
- Likely cause: `internal/planner/matrix.go:451-454` `legName` does `json.Marshal` for a map value. Arrays fall through to `expr.ToString`, which also gives JSON.
- Duplicate check: searched "matrix object value name", "matrix object job name", and "matrix name" / "leg name" in titles. Found #12 (closed, leg name with include keys), #180, #340, #549, #637 and #659. None is about object or array values in the name.

## 9. A matrix job that is skipped because a needed job failed is reported per leg; GitHub reports one unexpanded job

- OS: both
- Fixture: `c-min-skipped-matrix-name` (also `c-needs`: `after_broken`, `chain`)

```yaml
jobs:
  broken:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps: [ { shell: bash, run: exit 1 } ]
  after:
    needs: broken
    strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps: [ { shell: bash, run: echo hi } ]
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641781291): one job `after`, skipped, with no matrix values in its name.
- Actual (lci): skipped legs `after (ubuntu-latest)` and `after (windows-latest)` (`skip:needs-failed`). `needs.after.result` is still `skipped` on both sides (c-needs `r_after_broken` matches). Low severity: job names and count only.
- Likely cause: the planner expands the matrix before the run-time skip (`internal/planner/matrix.go`). GitHub does not expand the matrix of a job that it skips before it starts.
- ADR check: ADR 0035 gives the skip reasons per leg; it does not say whether GitHub expands a skipped job.
- Duplicate check: searched "skipped matrix job name needs", and "skipped matrix" in titles. No match.

---

## Ruled out (not reported)

- `github.ref`, `ref_name`, `ref_type`, `event.ref`, `workflow_ref` are empty in lci (c-context, c-defaults `ov_ref_name`). The harness runs on a detached HEAD, and ADR 0032 says the ref is empty then.
- `runner.environment=self-hosted`, empty `github.token`, `secret_source` and `retention_days`, unset `GITHUB_ACTION_REPOSITORY` (c-context): ADR 0082/0085/0034 (`--hosted`, no automatic token). The `GITHUB_ACTION_REPOSITORY` unset-versus-empty case is trivial.
- `toJSON(matrix)` sorts the keys, while GitHub keeps the declaration order (c-expr, c-matrix). ADR 0117 says contexts that hold a decoded object "still sort".
- `actions/checkout` with `path:` is skipped as `unsupported:checkout-path` (c-context). This is a declared gap.
- `exit_code -1` in lci's JSON for steps that fail with no process exit code (env-file errors, missing working-directory, timeouts, composite). GitHub logs no "exit code" line for them, so this is harness noise. Conclusions and outcomes match.
- c-defaults `shellexpr_wd_has_sub`: the job has no checkout. lci uses the shared working tree (ADR 0079, `--isolate` is opt-in).
- c-matrix `ff_report` on Windows: `ff_linux` runs only on ubuntu, so lci skips it by OS policy (ADR 0008). In `ff_* (slow)`, lci cancels the leg before any step starts, while GitHub cancels it during the step. Both conclusions are `cancelled`.
- c-defaults Windows diffs other than `shell_opts`: all follow from finding 5 (GitHub ran the bash step in pwsh and failed early).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| c-shells | MATCH | MATCH | 47640934660 |
| c-envfiles | 1 diff (exit_code -1, harness noise) | 1 diff (same) | 47640938326 |
| c-ifs | MATCH | MATCH | 47640942385 |
| c-ifedge | MATCH | MATCH | 47640946532 |
| c-expr | 1 diff (toJSON(matrix) order, ADR 0117) | 1 diff (same) | 47640950943 |
| c-context | 26 diffs (findings 2, 4; rest ruled out) | 26 diffs (same) | 47640954911 |
| c-cmds | 1 diff (finding 1) | 1 diff (finding 1) | 47640959014 |
| c-needs | 2 diffs (finding 9) | 2 diffs (finding 9) | 47641355767 |
| c-coe | MATCH | MATCH | 47641360244 |
| c-matrix | 6 diffs (finding 8; rest ruled out) | 4 diffs (finding 8; rest ruled out) | 47641364766 |
| c-timeout | 1 diff (exit_code -1 noise) | 1 diff (same) | 47641369028 |
| c-defaults | 20 diffs (finding 5) | 4 diffs (finding 5; rest ruled out) | 47641373028 |
| c-composite | 3 diffs (finding 3; exit codes noise) | 3 diffs (same) | 47641377200 |
| c-reusable | 7 diffs (findings 6, 7) | 7 diffs (same) | 47641381009 |
| c-min-mask-encoded | 3 diffs (finding 1) | 3 diffs | 47641421625 |
| c-min-action-local | 5 diffs (finding 2) | 5 diffs | 47641426704 |
| c-min-max-parallel | 3 diffs (finding 4) | 3 diffs | 47641431820 |
| c-min-matrix-object-name | 4 diffs (finding 8) | 4 diffs | 47641777148 |
| c-min-skipped-matrix-name | 1 diff (finding 9) | 1 diff | 47641781291 |
| c-min-defaults-merge | 3 diffs (finding 5) | 1 diff (finding 5) | 47642194981 |
| c-min-failed-outputs | 4 diffs (findings 6, 7) | 4 diffs | 47642199199 |
| c-min-action-composite-id | 1 diff (finding 3) | 1 diff | 47642203342 |

Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.
Harness notes: on Windows, `git clone` in `harness/local.py` failed several times with "Out of memory, malloc failed (1 GB)". Two `publish` pushes also failed. Each was rerun until both sides completed.
