# Findings q: workflow_dispatch / repository_dispatch (GitHub vs lci)

lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4062fd` (same tree).
Dispatch cases ran with `harness/q_dispatch.py <fixture> harness/q_cases_*.json [labels]`: it calls
`gh workflow run <wf> --ref fx/<fixture> --json` (or the REST API with `"via_api": true`), finds the run by
its run-name (`q <case>`), and runs `lci run --json --os-policy strict --no-cache --event workflow_dispatch
--workflow <wf> --inputs @<file>` in a clone of the branch on Windows and in WSL. Then it compares the
results the same way as `difftest.py compare`. Reports: `out/<fixture>--<case>/report.md`.
All findings below are on both Windows and Linux. q-inputs, q-shape, q-oddef, `empty.yml` and `yes.yml` print
`toJSON(...)` through `env:`, so quotes survive. `num.yml`, `req.yml` and `noin.yml` print inline, so bash
removes the quotes (`0|0|0`).

## 1. Number dispatch inputs become numbers in lci; GitHub keeps the given text as a string

- OS: both
- Minimal workflow (`fixtures/q-min-dispatch/.github/workflows/num.yml`):
```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      case: {type: string, default: num}
      n: {type: number, default: 1.0}
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::n=${{ toJSON(inputs.n) }}|${{ github.event.inputs.n }}|${{ inputs.n || 'falsy' }}"
  red-when-truthy:
    if: inputs.n
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::ran=${{ inputs.n }}"
          exit 1
```
- Steps: `gh workflow run num.yml -R sankalphs/lci-difftest --ref fx/q-min-dispatch -f case=num-0 -f n=0`;
  locally `lci run --json --event workflow_dispatch --workflow num.yml --inputs '{"n":"0"}'`.
- Expected (GitHub): `inputs.n` and `github.event.inputs.n` are both the string text, unchanged.
  - n=`0`: `inputs.n || 'falsy'` = `0` (the string "0" is truthy) and `red-when-truthy` runs and fails:
    https://github.com/sankalphs/lci-difftest/actions/runs/47667129662
  - n=`007`: `007|007|007`: https://github.com/sankalphs/lci-difftest/actions/runs/47667129649
  - default `1.0`: `1.0|1.0|1.0`: https://github.com/sankalphs/lci-difftest/actions/runs/47667130278
  - q-inputs (toJSON in env): n=`007` gives `toJSON(inputs.n)` = `"007"`. n2=`1.0` gives `"1.0"`. Default
    `1.50` gives `"1.5"`. `" 7 "` gives `" 7 "`. `.5`, `+5` and `1_000` are kept as given.
    The YAML default `1e3` gives `"1e3"`, `007` gives `"7"` and `0x10` gives `"16"`.
    n=`1e3` gives `"1e3"`, and n2=`-0` gives `"-0"` (lci: `1000` and `0`, run 47668009732).
    Runs: 47667211453 (typed), 47667211407 (spaced), 47667212883 (plus), 47667259778 (under),
    47666845576 (q-oddef defaults).
- Actual (lci): `inputs.n` is a float and `github.event.inputs.n` is that float as text.
  - n=`0` gives `0|0|falsy`, and `red-when-truthy` is skipped (`skip:if-false`). The red job becomes green.
  - `007` gives `7`, `1.0` gives `1`, `" 7 "` gives `7`, `.5` gives `0.5`, `+5` gives `5`, `1_000` gives `1000`.
  - The default `1e3` gives `1000`, and `toJSON(inputs.n)` is `7` (not `"007"`).
  - The same happens with matrix values: `q-shape` `cnt=0` with `fromJSON(format('[{0}]', inputs.cnt || 2))` gives a
    leg `0` on GitHub and leg `2` in lci (https://github.com/sankalphs/lci-difftest/actions/runs/47666756566).
- Equal on both, for the values tested (`007`, `1.0`, `1.5`, `+5`, ` 7 `, `Infinity`): `inputs.n > 5` and
  `inputs.n == 1.5` give the same result, because the string is converted for the comparison.
- Likely cause: `internal/planner/inputs.go:75-80` (`dispatchValue` uses `ParseFloat` and returns a float),
  `internal/planner/plan.go:579-583` (`inputDefault` parses the number default), and
  `internal/runner/event.go:67-70` (`github.event.inputs` = `expr.ToString` of the typed value). ADR 0106 says
  "`inputs.<name>` has the typed value (boolean, number or string)". On GitHub, only booleans are typed.
- Duplicates: none found. Related: Sathvikar01/lci#656 (input types/defaults pass planning), #763. Close but
  different: sankalphs/lci#82 (number literals in expressions, not dispatch inputs).

## 2. lci refuses number dispatch inputs that GitHub accepts (`Infinity`, `NaN`, `0x10`, `abc`)

- OS: both
- Minimal workflow: `num.yml` above.
- Steps: `gh workflow run num.yml -R sankalphs/lci-difftest --ref fx/q-min-dispatch -f case=num-inf -f n=Infinity`;
  `lci run --json --event workflow_dispatch --workflow num.yml --inputs '{"n":"Infinity"}'`.
- Expected (GitHub): GitHub does not check the text of a number input. The run starts with `inputs.n` = that string:
  - `Infinity`: https://github.com/sankalphs/lci-difftest/actions/runs/47667129639 (and 47666639502)
  - `NaN`: https://github.com/sankalphs/lci-difftest/actions/runs/47666639586
  - `0x10`: https://github.com/sankalphs/lci-difftest/actions/runs/47667211341
  - `abc`: https://github.com/sankalphs/lci-difftest/actions/runs/47668153153 and a raw REST call,
    https://github.com/sankalphs/lci-difftest/actions/runs/47667458145 (`n=abc|abc|abc`)
- Actual (lci): exit 2, `usage.flag_value`, `.github/workflows/num.yml: input n is number: "Infinity" is not a number`.
  No job runs. The same happens for `NaN`, `0x10` and `abc`.
- Likely cause: `internal/planner/inputs.go:75-80`. Sathvikar01/lci#763 added the non-finite refusal.
- Duplicates: Sathvikar01/lci#763 (closed; it made lci refuse `Infinity`/`NaN`). This is the opposite
  direction. No open match.

## 3. An empty dispatch input value is a given value in lci; GitHub treats it as not given

- OS: both
- Minimal workflow (`fixtures/q-min-dispatch/.github/workflows/empty.yml`, `req.yml`):
```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      case: {type: string, default: empty}
      s: {type: string, default: hello}
      c: {type: choice, options: [a, b], default: b}
      e: {type: string, default: ''}
      nd: {type: string}
      ev: {type: environment}
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    env:
      V: ${{ toJSON(inputs.s) }}|${{ toJSON(inputs.c) }}|${{ toJSON(inputs.e) }}|${{ toJSON(inputs.nd) }}|${{ toJSON(inputs.ev) }}
    steps:
      - shell: bash
        run: echo "DIFF::inputs=$V"
# req.yml: inputs: { case: {type: string, default: req}, r: {type: string, required: true} }
```
- Steps: `gh workflow run empty.yml -R sankalphs/lci-difftest --ref fx/q-min-dispatch -f case=empty-given -f s= -f c=`;
  `lci run --json --event workflow_dispatch --workflow empty.yml --inputs '{"s":"","c":""}'`.
- Expected (GitHub): an empty value is the same as no value, so the default applies.
  - `s=""`, `c=""` give `"hello"|"b"|null|null|null`: https://github.com/sankalphs/lci-difftest/actions/runs/47667165219
  - boolean `flag=""` runs with the default (`false`): https://github.com/sankalphs/lci-difftest/actions/runs/47667270279
  - number `n2=""` (no default) gives `null`: https://github.com/sankalphs/lci-difftest/actions/runs/47666639511
  - choice `pick=""` gives the default `"beta"`: https://github.com/sankalphs/lci-difftest/actions/runs/47666639662
  - `s=""` via the raw REST API gives `"hello"`: https://github.com/sankalphs/lci-difftest/actions/runs/47666638518
  - A required input given as `""` is refused: `POST .../workflows/req.yml/dispatches {"inputs":{"r":""}}` gives
    HTTP 422 `Required input 'r' not provided` (no run).
- Actual (lci):
  - choice `c=""`: exit 2 `input c is choice: "" is not one of a, b`. Boolean `""` and number `""` are also refused
    (`is not true or false`, `is not a number`).
  - string `s=""` alone stays `""` (not `"hello"`): case s-only, `""|"b"|""|""|""` vs GitHub
    `"hello"|"b"|null|null|null` (https://github.com/sankalphs/lci-difftest/actions/runs/47668153201).
  - required `r=""`: the run starts and passes, with `inputs.r` = `""`.
- Likely cause: `internal/planner/inputs.go:30` (`given[in.Name]` counts an empty string as a value).
- Duplicates: none found. Related: Sathvikar01/lci#764 (explicit empty default).

## 4. A dispatch input with no value and no default is `""` in lci; GitHub gives `null`

- OS: both
- Minimal workflow: `empty.yml` above (inputs `e` with `default: ''`, `nd` string without default, `ev` environment).
  Also q-inputs: `pick2` choice without default, `n2` number without default.
- Steps: `gh workflow run empty.yml -R sankalphs/lci-difftest --ref fx/q-min-dispatch -f case=empty-def`;
  `lci run --json --event workflow_dispatch --workflow empty.yml --inputs '{"case":"empty-def"}'`.
- Expected (GitHub): `inputs.x` and `github.event.inputs.x` are both `null` for `e` (default `''`), `nd`, and `ev`:
  `"hello"|"b"|null|null|null`. Run: https://github.com/sankalphs/lci-difftest/actions/runs/47667129702.
  In q-inputs (https://github.com/sankalphs/lci-difftest/actions/runs/47667211329), `pick2` gives `null|null`
  and `n2` gives `null|null`.
- Actual (lci): `"hello"|"b"|""|""|""` for both contexts. `pick2` gives `""|""`. `n2` gives `inputs` `null`,
  but `github.event.inputs.n2` gives `""`.
- Likely cause: `internal/planner/plan.go:575-586` (`inputDefault` returns `in.Default`, `""`, for string,
  choice and environment), and `internal/runner/event.go:68-70` (`expr.ToString(nil)` = `""` in `github.event.inputs`).
  ADR 0106 says "A choice input with no default and no value is the empty string". On GitHub (API dispatch) it is `null`.
  ADR 0032 ("inputs (defaults as strings)") covers the payload text, but not `null` vs `""` in the typed `inputs` context.
- Duplicates: none found. Related: Sathvikar01/lci#764.

## 5. `github.event.inputs` is `{}` in lci for a dispatch workflow without inputs; GitHub gives `null`

- OS: both
- Minimal workflow (`fixtures/q-min-dispatch/.github/workflows/noin.yml`):
```yaml
on: [push, workflow_dispatch]
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::event_inputs=${{ toJSON(github.event.inputs) }}|${{ github.event.inputs == null }}"
```
- Steps: `gh workflow run noin.yml -R sankalphs/lci-difftest --ref fx/q-min-dispatch`;
  `lci run --json --event workflow_dispatch --workflow noin.yml`.
- Expected (GitHub): `null|true`. Run: https://github.com/sankalphs/lci-difftest/actions/runs/47667170361
  (also q-shape noinputs.yml, https://github.com/sankalphs/lci-difftest/actions/runs/47666756563). `toJSON(inputs)` is `{}` on both.
- Actual (lci): `{}|false`.
- Likely cause: `internal/runner/event.go:67` (`in := map[string]any{}` is set even when the workflow declares no inputs).
- ADR 0032 says the synthetic workflow_dispatch payload has `ref`, `inputs` ("defaults as strings") and `repository`.
  It does not say that `inputs` is `{}` without declared inputs. The orchestrator decides if this is design.
- Duplicates: none found.

## 6. Boolean dispatch input `True`/`FALSE` is accepted by lci; GitHub refuses it

- OS: both
- Minimal workflow: `fixtures/q-inputs/.github/workflows/q.yml` (`flag: {type: boolean, default: false}`).
- Steps: `echo '{"ref":"fx/q-inputs","inputs":{"flag":"True"}}' | gh api --method POST repos/sankalphs/lci-difftest/actions/workflows/q.yml/dispatches --input -`;
  `lci run --json --event workflow_dispatch --workflow q.yml --inputs '{"flag":"True","b2":"FALSE"}'`.
- Expected (GitHub): HTTP 422 `Provided value 'True' for input 'flag' not in the list of allowed values` (no run).
  Only `true`/`false` (or the JSON booleans) are accepted. `yes` gets the same 422.
- Actual (lci): the run starts with `inputs.flag` = `true` and `inputs.b2` = `false` (`strings.EqualFold`).
- Likely cause: `internal/planner/inputs.go:67-73`. Sathvikar01/lci#547 made this case-insensitive, but the dispatch API is case-sensitive.
- Duplicates: Sathvikar01/lci#547 (closed) caused this. No report of the opposite.

## 7. A string input default `yes`/`off` is `"yes"`/`"off"` in lci; GitHub gives `"true"`/`"false"`

- OS: both
- Minimal workflow (`fixtures/q-min-dispatch/.github/workflows/yes.yml`):
```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      case: {type: string, default: yes-def}
      sy: {type: string, default: yes}
      soff: {type: string, default: off}
      sx: {type: string, default: 0x10}
      s7: {type: string, default: 007}
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    env:
      EY: yes
      V: ${{ toJSON(inputs.sy) }}|${{ toJSON(inputs.soff) }}|${{ toJSON(inputs.sx) }}|${{ toJSON(inputs.s7) }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::defaults=$V"
          echo "DIFF::env=$EY"
```
- Steps: `gh workflow run yes.yml -R sankalphs/lci-difftest --ref fx/q-min-dispatch -f case=yes-def`;
  `lci run --json --event workflow_dispatch --workflow yes.yml --inputs '{"case":"yes-def"}'`.
- Expected (GitHub): `"true"|"false"|"16"|"7"`: https://github.com/sankalphs/lci-difftest/actions/runs/47667171156.
  GitHub reads an unquoted `yes`/`off` input default as a YAML 1.1 boolean. The env value `yes` stays `yes` on
  both sides, so this applies only to input defaults. q-oddef also shows `sb: {type: string, default: yes}` = `"true"`.
- Actual (lci): `"yes"|"off"|"16"|"7"`.
- Likely cause: `internal/workflow/load.go:1460` (`in.Default = scalar(...)` keeps the raw text of `yes`/`off`).
- Duplicates: none found.

## 8. `on.repository_dispatch.types: ~` (null) makes lci reject the workflow; GitHub accepts it

- OS: both
- Minimal workflow (`fixtures/q-rd-null/.github/workflows/rd.yml`):
```yaml
on:
  push:
  repository_dispatch:
    types: ~
jobs:
  green:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::cp=${{ toJSON(github.event.client_payload) }}|${{ github.event.action }}"
  red:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: python tests/test_calc.py   # planted failure
```
- Steps: `python harness/difftest.py all q-rd-null`.
- Expected (GitHub): the file is valid. The push runs `green` (success) and `red` (failure):
  https://github.com/sankalphs/lci-difftest/actions/runs/47666517710
- Actual (lci): exit 2, `config.workflow_invalid`,
  `.github/workflows/rd.yml:5: on.repository_dispatch.types: must be a list of nonempty activity types`. No job runs.
  `types: []` and `types: [1, true]` match GitHub (q-rd-empty, q-rd-num).
- Likely cause: `internal/workflow/events.go:79-84` (a `!!null` scalar fails the `SequenceNode` check).
- Duplicates: Sathvikar01/lci#860 (mapping/misspelled key) and #884 (scalar types), both closed. Their fixes
  added this rule, and it now also refuses null. No match for null.

## 9. Gap: `repository_dispatch` cannot be run or replayed

- OS: both
- Workflow: `on: repository_dispatch: types: [q-rd]`. One job prints `github.event.action`, `client_payload.n`
  (`1.0`), `.z` (`null`), `.a.b` (nested), and `join(.list, ',')`.
- Steps: `lci run --json --event repository_dispatch` gives `usage.flag_value` (`flag --event wants one of push,
  pull_request, workflow_dispatch, workflow_run`). `lci run --json --event-file ev.json` with
  `{"action":"go","client_payload":{...}}` gives `usage.flag_value` (`wants a payload with a pull_request or
  workflow_run object`).
- Expected (GitHub): `action=q-rd|repository_dispatch|refs/heads/main`, `cp=1|null|deep|1,x,true`.
  Run: https://github.com/sankalphs/lci-difftest/actions/runs/47666543697. This used a temporary workflow on
  `main`, which was removed after the run (main has no `.github/workflows`).
- Actual (lci): the run cannot start. No ADR lists repository_dispatch as out of scope.
- Likely cause: `internal/workflow/filter.go:33` (`Events`) and `internal/cli/replay.go:99`.
- Duplicates: none found. This is a feature gap, not a wrong result. Similar gap: sankalphs/lci#48 (`on: create` not run).

## Ruled out / matched

- Matched: required input missing (`Required input 'rs' not provided` vs lci `is required and has no default`).
  Also matched: undeclared input (`Unexpected inputs provided` vs lci refusal), choice not in options (`Beta`),
  boolean `yes`, and typed booleans (`inputs.flag` boolean, `github.event.inputs.flag` string, `&&`/`||`, `if:`).
  `inputs` under `push` (`{}`, every key `null`, `github.event.inputs` `null`), `github.event.workflow`,
  `github.event.ref`, `runs-on: ${{ inputs.runner }}`, the matrix from `fromJSON(inputs.oses)`, job
  `continue-on-error: ${{ !inputs.strict }}`, boolean defaults `'true'`/`True`, and the `github.event.inputs`
  text of the defaults `'3'`/`0x10`/`007` all match. Only the `inputs` type differs (F1).
- Design (ADR 0106): `environment` inputs take any string. GitHub refuses an environment that does not exist
  (422 `Provided environment 'prod' does not exist in the repository`).
- Not lci: a JSON number for a number input in the REST API gives 422 `Invalid value for input 'n'`, but lci
  `--inputs` takes JSON numbers by design (its own format). The `gh workflow run --json` client refuses JSON booleans.
- `run-name`: lci does not evaluate `run-name`, so there is no lci value to compare (it was used only to find GitHub runs).
- Known #39: `gated-str` (if: `github.event.inputs.flag`, false on push) is skipped per leg in lci and once on GitHub.
- Artifacts: q-rd-empty and q-rd-num Windows `red` were cancelled by fail-fast on GitHub (no `fail-fast: false`).
  q-shape `node-red` exit 127 on WSL comes from no node in WSL without setup-node (environment).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| q-inputs (push) | 1 diff (#39) | 1 diff (#39) |
| q-shape (push) | MATCH | MATCH |
| q-oddef (push) | MATCH | MATCH |
| q-rd-null (push) | diffs (F8) | diffs (F8) |
| q-rd-empty (push) | fail-fast artifact | MATCH |
| q-rd-num (push) | fail-fast artifact | MATCH |
| q-min-dispatch (push) | MATCH | MATCH |
| q-inputs dispatch: defaults, empty, typed, spaced, plus, under | diffs (F1, F4) | diffs (F1, F4) |
| q-inputs dispatch: inf, nnan, hex | diffs (F2) | diffs (F2) |
| q-inputs dispatch: nempty, flagempty, pickempty, api-es | diffs (F3) | diffs (F3) |
| q-inputs dispatch: cased | diff (F6, GitHub 422) | diff (F6) |
| q-inputs dispatch: cased2 (go planted failure, 1e3, -0) | diffs (F1, F4); job results match | same |
| q-inputs dispatch: pickcase, undecl, flagyes | MATCH (both refuse) | MATCH |
| q-inputs dispatch: jsontyped | n/a (gh client refuses JSON booleans) | n/a |
| q-shape dispatch: s-defaults | diffs (F1, F4) | diffs (F1, F4) |
| q-shape dispatch: s-cnt0 | diffs (F1, matrix leg) | diffs (F1) |
| q-shape dispatch: s-win | design (environment, ADR 0106) | same |
| q-shape dispatch: s-win2 (runs-on/matrix/continue-on-error from inputs) | diffs (F1, F4) only | MATCH (Windows-only matrix) |
| q-shape dispatch: ni | diff (F5) | diff (F5) |
| q-shape dispatch: r-none, r-nob | MATCH (both refuse) | MATCH |
| q-shape dispatch: r-empty | diff (F3) | diff (F3) |
| q-shape dispatch: r-all | diff (F1) | diff (F1) |
| q-oddef dispatch: o-defaults | diffs (F1, F7) | diffs (F1, F7) |
| q-min-dispatch dispatch: num-0, num-def, num-007 | diffs (F1) | diffs (F1) |
| q-min-dispatch dispatch: num-inf, num-abc | diff (F2) | diff (F2) |
| q-min-dispatch dispatch: empty-def | diff (F4) | diff (F4) |
| q-min-dispatch dispatch: empty-given, s-only, req-empty | diffs (F3) | diffs (F3) |
| q-min-dispatch dispatch: noin | diff (F5) | diff (F5) |
| q-min-dispatch dispatch: yes-def | diff (F7) | diff (F7) |
| repository_dispatch probe (GitHub only, temp workflow on main) | gap (F9) | gap (F9) |
