# Findings ZQ: value mapping of reusable-workflow calls

lci version: Windows `lci 0.0.0-dev+5b2d0a9`, WSL Ubuntu-26.04 `lci 0.0.0-20261206211229-5b2d0a9df5d2` (both commit 5b2d0a9).
Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.

## 1. A call's `with:` values are applied again on the called scope: `x-${{ inputs.s }}` gives `x-x-`

OS: both. Same root cause as #173 (secrets), but this is the `with:` side: input values are wrong in every
called job, with no error.

Minimal workflow (`fixtures/zq-min-call-with-twice`):

```yaml
# .github/workflows/main.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/c.yml
    with:
      s: x-${{ inputs.s }}
# .github/workflows/c.yml
on:
  workflow_call:
    inputs:
      s: {type: string}
jobs:
  show:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env: {SJ: "${{ toJSON(inputs.s) }}"}
        run: echo "DIFF::s=$SJ"
```

Reproduce: `python harness/difftest.py all zq-min-call-with-twice`, or
`git clone -b fx/zq-min-call-with-twice https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`.

- Expected (GitHub, run 47719936426): `s="x-"`. The caller runs on push, so its `inputs.s` is empty.
- Actual (lci, Windows and Linux): `s="x-x-"`. The second pass reads `inputs.s` of the called workflow (`x-`).

More forms of the same bug (both hosts):

| fixture / case | GitHub | lci | run |
|---|---|---|---|
| zq-call-map `lit`: `s: x-${{ inputs.s }}-${{ inputs.n }}`, `n: 3` | `x--` | `x-x---3` (reads called `n` too) | 47719615343 |
| zq-call-map: input default `${{ github.event_name }}-${{ github.ref_name }}-${{ inputs.s }}` | `push-fx/zq-call-map-` | `push-fx/zq-call-map-x--` | 47719615343 |
| zq-call-map: workflow_call output `${{ jobs.j.outputs.same }}-${{ inputs.n }}` read by the caller | `x---3` | `x-x---3-3` | 47719615343 |
| zq-call-nest, 2 levels: `z: z-${{ inputs.z }}` at the top call (Linux only: Windows skipped the ubuntu-only `pre`) | mid and leaf `z-` | `z-z-` | 47719626122 |
| zq-call-nest, 3 levels: top `t: T${{ inputs.z }}` (only the deeper workflows have `z`) | mid `a=T-top`, leaf `z=T`, output `leaf-T-top/W2\|T-top+T` | `TT-top`, `TT`, `leaf-TT-top/W2\|TT-top+T` | 47719626122 |
| zq-call-matrix (Linux only: ubuntu-only callee), caller matrix `v: [a, b]`: `x: x-${{ inputs.x }}` | `x-` | `x-x-x-` (3 passes) | 47719647236 |
| zq-call-matrix (Linux only), call with `permissions`/`concurrency`: `x: x-${{ inputs.x }}` | `x-` | `x-x-` | 47719647236 |

A value that reads only literals, `needs`, `github` (except `github.job`, finding 4), `vars`, `matrix` or
`strategy` is correct. A nested call
reads the inputs of its parent call correctly: the chain is evaluated again from the top. But the top call of
the chain reads the called scope.

Likely cause: `internal/runner/runner.go:485` builds the base with `planner.JobContext`. That already calls
`CallContext` (`internal/planner/plan.go:322-326`) and sets `c.Inputs`/`c.Secrets` to the called values.
Then `runner.go:511` calls `planner.CallContext(base, ..., true)` again. In `callContext` (`plan.go:364`),
`caller := *Scoped(c, ...)` keeps `c.Inputs`, so the caller's `inputs` are now the called workflow's inputs.
For a caller matrix, `CallLegContext` (`plan.go:502`) adds a third pass. The fix for #173 must also reset
`Inputs` (to the top workflow's dispatch inputs, or `{}`), not only `Secrets`.

Duplicate check: #173 names the same double mapping but shows only `secrets:`. It says "literal values
work", which is true only for values that do not read `inputs`. No other match on sankalphs/lci or
Sathvikar01/lci (`reusable inputs twice`, `with: inputs called workflow`, `workflow_call input default`).
Comment on #173 or file new.

## 2. A run-time `with:` value of the wrong type passes; GitHub fails the call (false green)

OS: both. Related to #70, which covers only literal (context-free) expressions and a startup failure. This is
the run-time form: GitHub fails the call job, lci runs it.

Minimal workflow (`fixtures/zq-min-call-typed-runtime`):

```yaml
# .github/workflows/main.yml
on: push
jobs:
  pre:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    outputs:
      num: ${{ steps.s.outputs.num }}
    steps:
      - id: s
        shell: bash
        run: echo "num=7" >> "$GITHUB_OUTPUT"
  num:
    needs: pre
    uses: ./.github/workflows/c.yml
    with:
      n: ${{ needs.pre.outputs.num }}      # string '7' into a number input
  bool:
    needs: pre
    uses: ./.github/workflows/c.yml
    with:
      b: ${{ needs.pre.outputs.missing }}  # null into a boolean input
# .github/workflows/c.yml: inputs n (number, default 1), b (boolean, default false), s (string);
# one job, matrix os, prints toJSON of each input.
```

- Expected (GitHub, run 47719947311, conclusion failure): `num` and `bool` fail before any called job.
  Annotations: `evaluate reusable workflow inputs: .github/workflows/main.yml (Line: 19, Col: 10): Unexpected value '7'`
  and `... (Line: 24, Col: 10): Unexpected value ''`.
- Actual (lci, Windows and Linux): exit 0. `num / show` runs with `n=7`; `bool / show` runs with `b=false`.
  `lci push` would post a green status for a commit that fails on GitHub.

All cases (fixture zq-call-types, run 47719631642; GitHub messages from the run page annotations). Rows other
than `'7'` → number and null → boolean have Linux lci evidence only (Windows skipped the ubuntu-only `pre`):

| `with:` value (from `needs` at run time) | input type | GitHub | lci |
|---|---|---|---|
| `'7'` | number | fails: `Unexpected value '7'` | runs, `n=7` |
| `' 8 '` | number | fails: `Unexpected value '8'` | runs, `n=8` |
| `'true'` | boolean | fails: `Unexpected value 'true'` | runs, `b=true` |
| missing output (null) | number | fails: `Unexpected value ''` | runs, `n=null` |
| missing output (null) | boolean | fails: `Unexpected value ''` | runs, `b=false` |
| `fromJSON('{"a":1}')` (object) | string | fails: `A mapping was not expected` | runs, `inputs.s` is the object (`toJSON` prints `{` ...) |
| `fromJSON('1.50')` | number | runs, `1.5` | runs, `1.5` (match) |

Likely cause: `internal/planner/plan.go:530-555` `typedInput`. It converts a numeric string to a number and
`"true"`/`"false"` to a boolean. `typedNull` (`plan.go:558`) turns null into `false` or null. A `string`
input takes any value. GitHub accepts only a value of the declared type (number for number, boolean for
boolean, and a scalar for string). Null into a number or boolean is an error.

Duplicate check: #70 (literal strings, startup failure, open); Sathvikar01/lci#683 (closed, literal
`${{ 123 }}` into boolean). Neither covers run-time values, null, or objects.

## 3. A `string` input keeps the type of a non-string value: `toJSON(inputs.s)` is `7`, GitHub `"7"`

OS: both.

Minimal workflows: `fixtures/zq-call-types-static` (`s: ${{ 3 }}`), `fixtures/zq-call-types-static2`
(`s: ${{ false }}`), and the `str` job of `fixtures/zq-min-call-typed-runtime`
(`s: ${{ fromJSON(needs.pre.outputs.num) }}`). The callee declares `s: {type: string}` and prints
`toJSON(inputs.s)`.

| value | GitHub | lci | run |
|---|---|---|---|
| `${{ 3 }}` | `"3"` | `3` | 47719637160 |
| `${{ false }}` | `"false"` | `false` | 47719642366 |
| `${{ fromJSON(needs.pre.outputs.num) }}` | `"7"` | `7` | 47719947311 |
| `${{ needs.pre.outputs.flag == 'true' }}` (Linux only) | `"true"` | `true` | 47719631642 |
| `${{ needs.pre.outputs.missing }}` (null, Linux only) | `""` | `null` | 47719631642 |

`inputs.s == '3'` is true on both sides (loose comparison, zq-call-types-static). `toJSON` shows the difference.

Likely cause: `internal/planner/plan.go:554` `typedInput` returns `v` unchanged for a `string` input, and
`plan.go:532-533` returns null. GitHub converts the value to a string (null to `""`).

Duplicate check: none found (`string input number toJSON`, `call input type coercion`).

## 4. (low) `github.job` in a call's `with:` is the called job's id; GitHub gives an empty string

OS: both.

Minimal workflow (`fixtures/zq-min-call-gjob`): `with: {s: job=${{ github.job }}}`; the callee job `show`
prints `toJSON(inputs.s)`.

- Expected (GitHub, run 47719942711): `"job="`.
- Actual (lci): `"job=show"`. Also in zq-call-ctx (run 47719620354): `j|...` against `|...`.
  In the same probe, `strategy.job-total`, `strategy.fail-fast`, `strategy.job-index` and
  `strategy.max-parallel` are empty for a non-matrix call job on both sides (match). `vars.X || 'novar'`,
  `github.event_name`, `github.workflow` and `matrix.x || 'nomx'` match.

Likely cause: `internal/runner/runner.go:487` sets `base.Github.Job = workflow.OwnID(jb.j)` before the second
`CallContext` pass at `runner.go:511` (finding 1). That pass evaluates `with:` with the called job's
`github.job`.

Duplicate check: none found.

## Ruled out / matched

- `env.*` or `job.*` in a call's `with:`: GitHub startup failure (0 jobs), lci `config.workflow_invalid`
  `Unrecognized named-value: 'env'` / `'job'` (zq-bad-withenv 47719651719, zq-bad-withjob 47719657104). Match.
- Called workflow `env:` and `defaults.run.shell`: applied; caller workflow `env` not passed (`leaf_e=le|le`,
  `main_e=|unset`). `github.job` in the called job is its own id, `github.workflow` the caller's name,
  `github.event.inputs` is `null`. Match.
- Run-time `with:` from `needs` (`late` job), `if:` on a call job reading `needs`, a workflow_call output from
  a matrix called job with `max-parallel: 1` (`lw`: `o=k2`, `first=F`, `second=S`, so outputs of all legs
  merge and the last leg wins): match on Linux.
- Caller matrix: `matrix.v`, `strategy.job-index`, `strategy.job-total`, `strategy.fail-fast` in `with:`
  (`a-0-2-true`, `b-1-2-true`): match (Linux only; the callee is ubuntu-only). Call job with `permissions`/`concurrency`: runs, outputs match.
- Outputs through 2 and 3 levels (`jobs.<call>.outputs.x` in a workflow_call output): match apart from
  finding 1 values.
- `fromJSON('1.50')` into a number: `1.5` on both.
- Windows lci rows `pre ... skip:needs-skipped` and empty `needs.*` values: the `pre` job is ubuntu-only, and
  the Windows host skips it (ADR 0008 OS policy). Not a bug. The minimal fixtures give `pre` an OS matrix.
- Call-job rows (`main.yml/<call>: only in lci`) and `mx / j (a)` names (#37): known.
- `secrets: inherit` across 2 and 3 levels: not tested (no repo secret in these fixtures; lci has no
  automatic `GITHUB_TOKEN`, ADR 0034). zp-reuse-secrets covers one-level inherit.
- Not tested: `fail-fast` of a caller matrix with a failing leg (timing-dependent).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zq-call-map | 13 diffs (finding 1; ubuntu-only `pre` skipped; call rows) | 6 diffs (finding 1; call rows) | 47719615343 |
| zq-call-ctx | 2 diffs (finding 4; call row) | 2 diffs (same) | 47719620354 |
| zq-call-nest | 16 diffs (finding 1; ubuntu-only `pre`; call rows) | 12 diffs (finding 1; call rows) | 47719626122 |
| zq-call-types | 34 diffs (ubuntu-only `pre`; call rows) | 25 diffs (findings 2, 3; call rows) | 47719631642 |
| zq-call-types-static | 2 diffs (finding 3; call row) | 2 diffs (same) | 47719637160 |
| zq-call-types-static2 | 2 diffs (finding 3; call row) | 2 diffs (same) | 47719642366 |
| zq-call-matrix | 6 diffs (ubuntu-only callee; call rows) | 7 diffs (finding 1; #37 names; call rows) | 47719647236 |
| zq-bad-withenv | 1 (both reject: match) | 1 (same) | 47719651719 |
| zq-bad-withjob | 1 (both reject: match) | 1 (same) | 47719657104 |
| zq-min-call-with-twice | 2 diffs (finding 1; call row) | 2 diffs (same) | 47719936426 |
| zq-min-call-gjob | 2 diffs (finding 4; call row) | 2 diffs (same) | 47719942711 |
| zq-min-call-typed-runtime | 6 diffs (findings 2, 3; call rows) | 6 diffs (same) | 47719947311 |
