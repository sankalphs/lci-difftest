# Findings xp: workflow_dispatch / workflow_call inputs fuzz (GitHub vs lci)

lci versions: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`, WSL Ubuntu-26.04 `lci 0.0.0-20261206211229-5b2d0a9df5d2 (linux/amd64)`.
Method: `findings/xp_gen.py` writes the fixtures. Push runs use `python harness/difftest.py all <fixture>`.
Dispatch cases use `python harness/q_dispatch.py <fixture> findings/xp_cases_<n>.json [labels]`.
Known causes not reported again: #109 (number inputs typed), #110 (empty/missing inputs, `""` vs `null`),
#111 (`True`/`FALSE`, `yes`/`off` defaults), #158 (load-time refusals), #70/#182/#183/#184 (call input types).

## 1. workflow_dispatch input defaults and choice options: GitHub reads plain scalars with YAML 1.1 rules; lci uses its YAML 1.2 canonical text

- OS: both (Windows and WSL give the same values).
- lci: 5b2d0a9.
- Minimal fixture: `fixtures/xp-min-dispdef` (`s1: 017`, `s2: 1_000`, `s3: 1e3`, `s4: ON`, `c: {options: [yes, 1.0, x],
  default: yes}`). GitHub: `"15"`, `"1000"`, `"1e3"`, `"true"`, `"true"`; lci: `"17"`, `"1_000"`, `"1000"`, `"ON"`, `"yes"`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47753076462). `-f c=1.0` runs on GitHub
  (https://github.com/sankalphs/lci-difftest/actions/runs/47753076589); lci: `input c is choice: "1.0" is not one of yes, 1, x`.
- Fuzz workflows (`fixtures/xp-fuzz1/.github/workflows/xp-dd.yml` and `xp-dv.yml`, from `findings/xp_gen.py`), shape:
```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      s00: {type: string, default: 017}
      s01: {type: string, default: 0o17}
      s02: {type: string, default: 1_000}
      s03: {type: string, default: 1:30}
      s09: {type: string, default: 1e3}
      s10: {type: string, default: 1.0}
      s13: {type: string, default: 1.}
      s18: {type: string, default: ON}
      c: {type: choice, options: [007, yes, 0x10, 1.0, Off, 1_000, x y]}
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          V: ${{ toJSON(inputs.s00) }}|${{ toJSON(inputs.s01) }}|${{ toJSON(inputs.c) }}
        run: echo "DIFF::v=$V"
```
- Steps: `gh workflow run xp-dd.yml -R sankalphs/lci-difftest --ref fx/xp-fuzz1 -f case=dd-def`;
  `lci run --json --event workflow_dispatch --workflow xp-dd.yml`. Choice: `gh workflow run xp-dv.yml ... -f c=<v>`;
  `lci run --json --event workflow_dispatch --workflow xp-dv.yml --inputs '{"c":"<v>"}'`.
- Expected (GitHub, string defaults, run https://github.com/sankalphs/lci-difftest/actions/runs/47750236485),
  `toJSON(inputs.x)` and `toJSON(github.event.inputs.x)` are equal:

| default | GitHub | lci |
|---|---|---|
| `017` | `"15"` (YAML 1.1 octal) | `"17"` |
| `0o17` | `"0o17"` | `"15"` |
| `1_000` | `"1000"` | `"1_000"` |
| `1:30` | `"5400"` | `"1:30"` |
| `190:20:30` | `"685230"` | `"190:20:30"` |
| `1e3` | `"1e3"` | `"1000"` |
| `1.0` / `1.` | `"1.0"` / `"1.0"` | `"1"` / `"1"` |
| `0.0` | `"0.0"` | `"0"` |
| `-0` | `"0"` | `"-0"` (#60 class, negative zero in YAML) |
| `ON` / `Off` | `"true"` / `"false"` | `"ON"` / `"Off"` |
| `Null` / `NULL` | `null` (no default) | `""` (#110 class) |

  Number defaults (xp-fuzz2 `xp-dt2.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/47752446663, text of
  `github.event.inputs.x`): `017` GitHub `15` / lci `17`; `0o17` `0o17` / `15`; `1.` `1.0` / `1`; `1E3` `1E3` / `1000`;
  `0x1p4` `0x1p4` / `16` (and `inputs.n8 > 5` is `false` on GitHub, `true` in lci). `+12`, `.5`, `1_000` give the same text.
  Choice defaults from the same options: `yes` GitHub `"true"` / lci `"yes"`, `1.0` `"1.0"` / `"1"`, `Off` `"false"` / `"Off"`.
  Equal on both: `.inf`, `-.inf`, `.NaN` (`"Infinity"`, `"-Infinity"`, `"NaN"`), `+12`, `y`, `n`, `True`,
  `2001-12-14`, `0x1F` (`"31"`).
- Expected (GitHub, choice options `[007, yes, 0x10, 1.0, Off, 1_000, x y]`): the options are
  `7, true, 16, 1.0, false, 1000, x y`.
  - Accepted (run starts): `c=7` 47750290864, `c=16` 47750301252, `c=true` 47750295663, `c=1.0` 47750345368,
    `c=false` 47750346586, `c=1000` 47750348580.
  - HTTP 422 `Provided value '<v>' for input 'c' not in the list of allowed values`: `007`, `yes`, `0x10`, `1`, `Off`, `1_000`.
- Actual (lci): the options are `7, yes, 16, 1, Off, 1_000, x y`.
  - lci refuses `true`, `1.0`, `false` and `1000` (exit 2, `usage.flag_value`, `input c is choice: "true" is not one of
    7, yes, 16, 1, Off, 1_000, x y`). GitHub runs them.
  - lci runs `yes`, `1`, `Off` and `1_000`. GitHub refuses them (422).
- Likely cause: `internal/workflow/scalar.go:30-110` (`canonScalar`/`plainLiteral`: the YAML 1.2 core rewrite of
  plain scalars, correct for `env:`/`with:`/`run:`) is also used for `on.workflow_dispatch.inputs.*.default` and
  `options`, read at `internal/workflow/load.go:1459` and `:1463`. GitHub reads the dispatch input declarations with
  other rules: YAML 1.1 booleans (`on/off/yes`) and octal (`017`), `_` digit separators and base-60 `a:b`
  (with GitHub's own factors), and it keeps the text of floats (`1e3`, `1.0`) but not of `-0`.
- Duplicates: #111 covers only `yes`/`off` string defaults (problem 2). This extends it to octal, `_`, base-60, float
  text, `-0`, and choice options (accept/refuse in both directions). Sathvikar01/lci#479, #552 (canonScalars) are about
  other fields. Suggest a comment on #111, or a new issue for the choice options.

## 2. Dispatched caller: a call `with:` value that reads a caller input is `null` in lci when the callee has no input of that name (#182 root cause)

- OS: both.
- Minimal fixture: `fixtures/xp-min-callname` (`xp-cn.yml` -> `xp-cn-callee.yml`, made by `findings/xp_gen.py`). Shape:
```yaml
# .github/workflows/xp-cn.yml (also on: push, a case input and run-name)
on:
  workflow_dispatch:
    inputs:
      s: {type: string, default: sdef}
      x: {type: string, default: xdisp}
jobs:
  c:
    uses: ./.github/workflows/xp-cn-callee.yml
    with:
      q: ${{ inputs.s }}
      r: lit-${{ inputs.s }}
      p: ${{ inputs.q }}       # the caller has no input q
      x: from-with             # the caller also has a dispatch input x (default xdisp)
# .github/workflows/xp-cn-callee.yml (the show job has an ubuntu/windows matrix)
on:
  workflow_call:
    inputs:
      q: {type: string}
      r: {type: string}
      p: {type: string}
      x: {type: string}
jobs:
  show:
    runs-on: windows-latest
    steps:
      - shell: bash
        env: {V: "${{ toJSON(inputs) }}"}
        run: echo "DIFF::v=$V" | tr -d '\n'
```
- Steps: `gh workflow run xp-cn.yml -R sankalphs/lci-difftest --ref fx/xp-min-callname -f case=cn-def`;
  `lci run --json --event workflow_dispatch --workflow xp-cn.yml`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47753029767): `q` = `"sdef"`,
  `r` = `"lit-sdef"`, `p` = `""`, `x` = `"from-with"`. Also the caller's `inputs` are read In xp-fuzz1 `c1` (`cb: ${{ inputs.flag || false }}`,
  `cs: ${{ inputs.s }}`, caller defaults `flag: true`, `s: '007'`), the callee gets `cb: true`, `cs: "007"`:
  https://github.com/sankalphs/lci-difftest/actions/runs/47750396891 . With `-f flag=false -f s=x`: `cs: "x"`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47750398246).
  On push, the same fixture gives `q`/`p` = `""` on GitHub and `null` in lci (#184).
- Actual (lci, Windows and WSL): `q` = `null`, `r` = `"lit-"`, `p` = `"sdef"`. `p` proves the cause: the raw `${{ inputs.q }}`
  is evaluated again on the called scope, where `q` already has its planned value `"sdef"`. `github.event.inputs.s` in a
  `with:` works (checked locally). In xp-fuzz1: `cb: false`, `cs: null`, on both hosts.
  `github.event.inputs.s` works. When the callee input has the same name as the caller input
  (`fixtures/xp-min-callin`, `s: ${{ inputs.s }}`), lci gives the right value, because the callee scope then has that name.
- Likely cause: the same as #182. The run-time call context evaluates the raw `with:` text again on the called
  scope: `internal/runner/runner.go:511` (`planner.CallContext(base, jb.j.Call, true)`, where `base.Inputs` are already the
  callee's planned inputs) and `internal/planner/plan.go:359-411` (`callContext` evaluates `with:` on `caller := *Scoped(c, ...)`).
  On the called scope, `inputs` are the callee's inputs, so a caller input with another name is `null`.
- Duplicates: #182 (same root, push example `x-${{ inputs.s }}` -> `x-x-`). This is a more common and worse form:
  every dispatch input passed to a reusable workflow under another name is lost, with no error. Suggest a comment on
  #182. Closed and related: Sathvikar01/lci#138 and #267 (`github.event.inputs` in a callee and in `with:`), which work now.

## 3. (low) A called workflow under a dispatched caller: GitHub's `inputs` also holds the caller's dispatch inputs

- OS: both.
- Minimal workflow: `fixtures/xp-min-callin` (`xp-ci.yml` with dispatch inputs `s`, `b`, `x` and `case`, which calls
  `xp-ci-callee.yml` with `s` and `b`; the callee declares only `s` and `b`).
- Steps: `gh workflow run xp-ci.yml -R sankalphs/lci-difftest --ref fx/xp-min-callin -f case=ci-def`;
  `lci run --json --event workflow_dispatch --workflow xp-ci.yml`.
- Expected (GitHub): in the callee, `toJSON(inputs)` = `{"s": "sdef", "b": true, "case": "ci-def", "x": "xdef"}`, and
  `inputs.x` = `"xdef"`. A declared call input wins over a dispatch input of the same name: `xp-min-callname`
  (dispatch `x: xdisp`, `with: x: from-with`) gives `x` = `"from-with"`, and the callee `inputs` also holds `s` and `case`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47753029767).
  Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47752058126 , 47752058191 (given values), 47750396891
  (xp-fuzz1: `flag` is a boolean, `n` is the string `"2.5"`).
- Actual (lci): `{"b": true, "s": "sdef"}`. `inputs.x` and `inputs.case` are `null`.
- Likely cause: `internal/planner/plan.go:384-411` (`callContext` sets `c.Inputs` to the declared call inputs only).
- Duplicates: none. This GitHub behavior is not documented. A workflow that reads an undeclared dispatch input in a
  callee works on GitHub only. Low priority.

## 4. Consequences of #109 (number dispatch inputs are typed in lci): false greens and a crash

All on both hosts. GitHub keeps a number dispatch input as a string. lci makes it a float.
- `timeout-minutes: ${{ inputs.t || 7 }}` with `t: {type: number, default: 5}` (`fixtures/xp-min-tmo`): GitHub fails
  the job before it starts: `Error when evaluating 'timeout-minutes' for job 'tmo'. .github/workflows/xp-tmo.yml
  (Line: 13, Col: 22): Unexpected value '5'`, and the run fails (the job has no check run; the error is a run
  annotation, shown on the web page only). Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47752127836
  (default), 47752127949 (`-f t=3`), 47750354774 (xp-fuzz1 `xp-ctx.yml`). lci runs the job and it passes.
  `${{ fromJSON(inputs.t) }}` works on both (xp-fuzz2 `xp-ctx2.yml`, 47751913456).
- A number dispatch input passed to a number call input (xp-fuzz1 `c2: with: cn: ${{ inputs.n }}`): GitHub
  `evaluate reusable workflow inputs: .github/workflows/xp-call.yml (Line: 21, Col: 11): Unexpected value '2.5'`. No
  `c2` job runs and the run fails: https://github.com/sankalphs/lci-difftest/actions/runs/47750396891 . lci runs `c2`
  and its callee job, green. (#183 is the run-time `'7'` from `needs`; here the string comes from the dispatch.)
- `n: {type: number, default: Infinity}` and `toJSON(inputs.n)` in a step `env:` (xp-fuzz1 `xp-inf.yml`): GitHub
  `"Infinity"` (https://github.com/sankalphs/lci-difftest/actions/runs/47750236468). lci fails the step:
  `expression "toJSON(inputs.ni)": Cannot convert value to JSON. Cause: json: unsupported value: +Inf` (false red).
  `${{ inputs.ni }}` alone gives `Infinity` on both.
- Likely cause: `internal/planner/inputs.go:75-80` and `internal/planner/plan.go:575-586` (#109).
- Suggest: add these as a comment on #109 (they show why the type matters).

## 5. (low) Quoted typed defaults with spaces or another case: boolean `'False'`/`' true'` (GitHub 422, lci runs with `false`); number `' 7 '` (GitHub `" 7 "`, lci `null`)

- OS: both.
- Minimal workflow (`fixtures/xp-min-boolsp`):
```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      b: {type: boolean, default: ' true'}
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env: {V: "${{ toJSON(inputs.b) }}"}
        run: echo "DIFF::b=$V"
```
- Steps: `gh workflow run xp-boolsp.yml -R sankalphs/lci-difftest --ref fx/xp-min-boolsp`;
  `lci run --json --event workflow_dispatch --workflow xp-boolsp.yml`.
- Expected (GitHub): the push run passes (the file is valid), but a dispatch that does not give `b` gets HTTP 422
  `Provided value ' true' for input 'b' not in the list of allowed values` (no run). The same for `default: 'False'`
  (xp-fuzz2 `xp-dt2.yml`: `Provided value 'False' for input 'b3' not in the list of allowed values`). With `-f b=true`
  it runs: https://github.com/sankalphs/lci-difftest/actions/runs/47752180237 . Unquoted `True`/`TRUE` work (YAML booleans).
- Actual (lci): the run starts. `' true'` gives `inputs.b` = `false` (not `true`), and `'False'` gives `false`.
- Likely cause: `internal/workflow/call.go:523-530` (`literalFits` trims and folds case, so the file check passes) and
  `internal/planner/plan.go:577-578` (`inputDefault`: `strings.EqualFold(" true", "true")` is false).
- Duplicates: #111 problem 1 (`True`/`FALSE` given at dispatch) is the given-value side. Searches `boolean default`,
  `number default`, `default trim` (both repos): no match; Sathvikar01/lci#547 made booleans case-insensitive. Suggest a comment on #111.
- Number part: `n6: {type: number, default: ' 7 '}` (xp-fuzz2 `xp-dt2.yml`, dispatched with `-f b3=false`):
  GitHub `toJSON(inputs.n6)` = `" 7 "`, `github.event.inputs.n6` = `" 7 "`, `inputs.n6 > 5` = `true`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47752446663). lci: `null`, `""`, `false`: the default is lost.
  `literalFits` trims the text, so the file passes, but `inputDefault` runs `strconv.ParseFloat(" 7 ")`, which fails, and returns `nil`
  (`internal/planner/plan.go:579-583`).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xp-fuzz1 (push) | known only: #184 (`cs` null vs `""`), ADR 0117 key order; `pwd` marker masked by GitHub (`pwd=` log scrub) | same |
| xp-r-0b101 (push, string default `0b101`) | MATCH (both refuse) | MATCH |
| xp-r-exprdef (push, dispatch default `${{ github.ref }}`) | MATCH (both refuse) | MATCH |
| xp-lim26 (push, 26 dispatch inputs) | MATCH (both refuse) | MATCH |
| xp-r-sexa (push, number default `1:30`) | lci refuses, GitHub runs: #158 class (zf F10) | same |
| xp-fuzz1 dispatch dd-def | F1 (YAML 1.1 string defaults), #110 (`Null` -> `""`) | same |
| xp-fuzz1 dispatch dt-def | GitHub 422 (`' true'` boolean default), lci runs: F5 | same |
| xp-fuzz1 dispatch inf-def | F4 (toJSON of +Inf fails the step) | same |
| xp-fuzz1 dispatch req-none / req-all | MATCH (both refuse) / #109 only | same |
| xp-fuzz1 dispatch dv-def, dv-odd, dv-expr, dv-nl | #109, #110, ADR 0117 key order only. Odd names (`a.b`, `1abc`, `-x`, `my input`, `Über`, `kebab-Case`) via `inputs['a.b']` match; `${{ github.ref }}` as a value stays text on both | same |
| xp-fuzz1 dispatch dv-lcase, dv-ucase, dv-uml | MATCH: GitHub 422 `Unexpected inputs provided` (name lookup is case-sensitive), lci refuses | same |
| xp-fuzz1 dispatch dv-btrim (`b=" true"`) | MATCH (both refuse) | same |
| xp-fuzz1 dispatch dv-c-* (12 choice values) | F1 (8 of 12 differ: 4 refused only by lci, 4 accepted only by lci); `7`, `16` match; `007`, `0x10` both refuse | same |
| xp-fuzz1 dispatch ctx-def, ctx-f | F4 (timeout-minutes from a number input) | same |
| xp-fuzz1 dispatch call-def, call-f | F2, F3, F4 (number into call input) | same |
| xp-fuzz1 dispatch callee-direct | n/a: GitHub 404 (a workflow without push is not registered on the default branch) | n/a |
| xp-fuzz1 dispatch both-direct, both-x | key order only (dispatch declarations win on a direct dispatch; call declarations not used) | same |
| xp-fuzz2 (push) | MATCH | MATCH |
| xp-fuzz2 dispatch dt2-def, dt2-c3-* | GitHub 422 (`'False'` default): F5 | same |
| xp-fuzz2 dispatch dt2-b3 | F1 (number/choice defaults), F5 (`' 7 '`), #109, #110 | same |
| xp-fuzz2 dispatch ctx2-def / ctx2-f | #109 only / MATCH (inputs in workflow env, concurrency, job name, defaults.run, job/step env, step if, outputs, local action with:, job if) | same |
| xp-min-callin (push) | #184 (`s` null vs `""`) | same |
| xp-min-callin dispatch ci-def, ci-given | F3 | same |
| xp-min-tmo (push) | MATCH | MATCH |
| xp-min-tmo dispatch tmo-def, tmo-3 | F4 | same |
| xp-min-boolsp (push) | MATCH | MATCH |
| xp-min-boolsp dispatch bsp-def / bsp-true | F5 (GitHub 422) / key order only | same |
| xp-min-callname (push) | #184 (`q`, `p` null vs `""`) | same |
| xp-min-callname dispatch cn-def | F2, F3 | same |
| xp-min-dispdef (push) | MATCH | MATCH |
| xp-min-dispdef dispatch dd2-def, dd2-c-1p0 | F1 | same |

## Ruled out / matched

- Undeclared input names, other-case names (`myin` for `MyIn`, `KEBAB-CASE`, `über` for `Über`): GitHub 422 `Unexpected
  inputs provided`, lci refuses. Both are case-sensitive.
- 26 inputs: both refuse the file (GitHub: push run with no jobs). 25 inputs (xp-dd) run on both.
- String default `0b101` and a dispatch default `${{ github.ref }}`: both refuse the file.
- Number default `1:30`: GitHub accepts, lci refuses at load: #158 class (zf F10).
- `inputs` on a push run (`{}`, keys `null`) and dispatch defaults not applied on push: match (also q.md).
- Workflow with dispatch and call declarations of one name (`xp-both.yml`): direct dispatch uses the dispatch
  declarations on both; called with `x: 8`, `x` is the number 8 on both.
- `run-name` with inputs: lci does not evaluate run-name (q.md), not compared.
- `pwd=` in a log line is masked as `***` by GitHub (xp-fuzz1 push), so that marker was renamed in xp-fuzz2.
