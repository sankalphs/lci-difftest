# Findings: prefix j (matrix in depth, job-level features, expression numbers and coercion)

lci versions: Windows `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64)`; WSL `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4062fdff3576ab3e6109373301aee273fb, 2026-12-06T10:21:13Z, go1.27.4, linux/amd64, buildinfo)` (same tree).

Steps to reproduce (all findings): from `D:\Coding\lci-difftest`, run `python harness/difftest.py all <fixture>`, then read `out/<fixture>/report.md`.
By hand: clone branch `fx/<fixture>` of sankalphs/lci-difftest and run `lci run --json --no-cache`.

---

## 1. Matrix `include` / `exclude` match values exactly; GitHub ignores case and converts types (`alpha` = `Alpha`, `'1.0'` = `1`, `''` = null)

- OS: both
- Fixture: `j-min-mx-loose-match`, `j-min-mx-loose2` (also `j-mx-exclude` jobs `typed`, `caseexc`; `j-mx-include` job `overwrite`)

```yaml
jobs:
  exc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        v: [Alpha, 2, keep]
        exclude:
          - v: alpha
          - v: '2'
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::exc_${{ matrix.v }}=${{ strategy.job-index }}/${{ strategy.job-total }}"
        shell: bash
  inc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        v: [1, Beta]
        include:
          - { os: ubuntu-latest, v: '1', extra: one }
          - { os: windows-latest, v: beta, extra: two }
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::inc_${{ matrix.v }}_${{ strategy.job-index }}=[${{ matrix.extra }}]${{ strategy.job-total }}"
        shell: bash
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653778163): `exc` has 2 legs (only `keep`): `exclude: v: alpha` removes `Alpha`, `v: '2'` removes the number `2`. `inc` has 4 legs: `{v: '1'}` extends the `(ubuntu-latest, 1)` leg (`extra=one`), `{v: beta}` extends `(windows-latest, Beta)` (`extra=two`). Also in `j-mx-exclude` (run 47648875964): `exclude: v: 'true'` removes the boolean `true`, and `v: 3` removes the string `'3'`.
  `j-min-mx-loose2` (https://github.com/sankalphs/lci-difftest/actions/runs/47661900664) shows which pairs match on GitHub (exclude value → matrix value):

  | exclude value | matrix value | GitHub removes it |
  |---|---|---|
  | `'1.0'` | `1` | yes |
  | `'0x2'` | `2` | yes |
  | `' 3 '` | `3` | yes |
  | `'True'` | `'TRUE'` | yes |
  | `'True'` | `true` (boolean) | no |
  | `'true'` | `true` (boolean) | yes (`j-mx-exclude`) |
  | `''` | `null` | yes |
  | `'X'` | `'x'` | yes |

  So strings match without case, and a string matches a number when it parses to the same number (as in `==`: hex, spaces). A string matches a boolean only as the exact text `true`/`false`. A string matches `null` when it is empty.
- Actual (lci): `exc` keeps 6 legs (`Alpha` and `2` stay). `inc` has 6 legs: the two include entries do not match, so lci adds the new legs `inc (ubuntu-latest, 1, one)` and `inc (windows-latest, beta, two)`, and the original legs have no `extra`.
- Likely cause: `internal/planner/matrix.go:279` `equal` uses `reflect.DeepEqual` on the values. `fits` (matrix.go:260) and `matchesAll` (matrix.go:269) call it. GitHub converts the include/exclude value before it compares (see the table). The exact rule for booleans is not clear from the data; the table is what a fix must reproduce.
- Duplicate check: searched "exclude matrix", "matrix include", "matrix case", "matrix value case", "exclude value" (limit 30) on both repos. Related, not the same: Sathvikar01#180 (exclude *key* names in another case), Sathvikar01#637 (`Include`/`Exclude` keywords in another case). No issue covers the values.

## 2. `exclude` that removes every combination skips the job; GitHub runs the job once with an empty matrix

- OS: both
- Fixture: `j-min-mx-allexcluded` (also `j-mx-empty`)

```yaml
jobs:
  gone_ubuntu:
    strategy:
      matrix:
        v: [1]
        exclude:
          - v: 1
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          echo "DIFF::gone_matrix=${{ matrix.v == null }}"
          echo "DIFF::gone_total=${{ strategy.job-total }}/${{ strategy.job-index }}"
  after_ubuntu:
    needs: gone_ubuntu
    if: always()
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: echo "DIFF::after=${{ needs.gone_ubuntu.result }}"
# (the same two jobs with windows-latest)
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47660391434): job `gone_ubuntu` runs once (no name suffix), `matrix.v` is null, `strategy.job-total=1`, `job-index=0`. `needs.gone_ubuntu.result=success`. When `runs-on` reads the matrix (`${{ matrix.os }}`), the job fails: run 47648884714 has the annotation "Error when evaluating 'runs-on' for job 'allgone'. (Line: 19, Col: 14): Unexpected value ''". Then `needs.allgone.result=failure` and the run fails.
- Actual (lci): the job is `skipped` with `skip:empty-matrix`. `needs.*.result=skipped`. The run exits 0, so a planted failure in that job, or the GitHub `runs-on` error, passes locally.
- Likely cause: `internal/planner/plan.go:794-796` (`len(combos) == 0` gives `ReasonEmptyMatrix`). ADR 0025 line 18 documents "No combination left → job `skip:empty-matrix`", but GitHub does not do this. The ADR needs a change: one leg with an empty matrix.
- Duplicate check: searched "empty-matrix", "empty matrix", "exclude all combinations", "exclude matrix" (limit 30) on both repos. Related, not the same: Sathvikar01#328 (`matrix: {}` with no vector; that one is a validation error on GitHub too).

## 3. Include entries of a `fromJSON` matrix put their keys in sorted order in the job name; GitHub uses the JSON order

- OS: both
- Fixture: `j-min-mx-dyn-include-order` (also `j-mx-dyn` jobs `incm`, `objm`)

```yaml
jobs:
  gen:
    strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    outputs:
      m: ${{ steps.g.outputs.m }}
    steps:
      - id: g
        shell: bash
        run: echo 'm={"include":[{"os":"ubuntu-latest","k":"a"},{"os":"windows-latest","k":"b"}]}' >> "$GITHUB_OUTPUT"
  use:
    needs: gen
    strategy:
      matrix: ${{ fromJSON(needs.gen.outputs.m) }}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::k=${{ matrix.k }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653783689): job names `use (ubuntu-latest, a)` and `use (windows-latest, b)`.
- Actual (lci): `use (a, ubuntu-latest)` and `use (b, windows-latest)`. A YAML `include:` keeps its order. The keys of a `fromJSON` matrix keep the JSON order too (#588). Only the include entries are sorted.
- Likely cause: `internal/planner/matrix.go:128` sets `includeKeys = nil` for a matrix expression, so `matrix.go:179` uses `sortedKeys(inc)`. `expr.ObjectKeys` (used for the top keys at matrix.go:93) could give the order of each include object too.
- ADR check: ADR 0025, 0084 and 0117 do not mention the order of include keys.
- Duplicate check: searched "job name matrix", "matrix include", "include order", "include key order" on both repos. Related: #65 (`X.*` order), Sathvikar01#588 (JSON key order; fixed for the top-level keys). Not the include entries.

## 4. An empty-string or null matrix value adds `, ` to the job name; GitHub leaves the value out

- OS: both
- Fixture: `j-min-mx-empty-name` (also `j-mx-types` jobs `scal`, `scal2`)

```yaml
jobs:
  emptystr:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
        x: ['', a]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::x_${{ strategy.job-index }}=[${{ matrix.x }}]"
  nullval:   # the same with x: [null, a]
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653790710): `emptystr (ubuntu-latest)` and `nullval (ubuntu-latest)`. `~` gives the same name.
- Actual (lci): `emptystr (ubuntu-latest, )` and `nullval (ubuntu-latest, )`.
- Likely cause: `internal/planner/matrix.go:456` in `legName` appends `expr.ToString(v)` also when the value is `""` or nil.
- ADR check: ADR 0025 has no rule for empty values in names.
- Duplicate check: searched "job name matrix", "matrix name empty", "null matrix" on both repos: #38 (object/array values) is the nearest. No issue covers empty or null values.

## 5. `fromJSON` rejects text that GitHub's Newtonsoft reader takes: NaN, Infinity, comments, unquoted keys, single quotes, hex, leading zeros, trailing data, numbers beyond the double range

- OS: both
- Fixture: `j-min-fromjson-lenient` (full list in `j-expr-json`, also `j-expr-cmp` `n13`/`n25`, `j-expr-fmt` `fj_1e400`)

```yaml
steps:
  - id: nan
    if: always()
    continue-on-error: true
    shell: bash
    run: echo "DIFF::nan=${{ fromJSON('NaN') }}"
  - id: unq
    if: always()
    continue-on-error: true
    shell: bash
    run: echo "DIFF::unquoted=${{ fromJSON('{a:1}').a }}"
  - id: big
    if: always()
    continue-on-error: true
    shell: bash
    run: echo "DIFF::overflow=${{ fromJSON('1e400') }}"
  - id: two
    if: always()
    continue-on-error: true
    shell: bash
    run: echo "DIFF::two_values=${{ fromJSON('1 2') }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653802975 and https://github.com/sankalphs/lci-difftest/actions/runs/47648943686): all steps pass. `NaN`, `1` (unquoted key), `Infinity` (1e400), `1` (only the first value of `1 2`). From `j-expr-json`, `toJSON(fromJSON(x))`: `Infinity` and `-Infinity`; `{"a":1} // c` gives `{"a":1}`; `/* c */ 1` gives `"c"` (Newtonsoft returns the comment token itself, not `1`, so a fix must not simply drop comments); `{'b': 2}` and `'s'` (single quotes); `[01]` gives `[1]`; `0x10` gives `16`; `.5` gives `0.5`; `undefined` gives `""`. `'1e400' == fromJSON('1e400')` is `true`. Only `tRue` fails on GitHub.
- Actual (lci): every case above fails the step with `Invalid JSON: ...` (for example `invalid character 'N' looking for beginning of value`). Trailing commas pass (#921 fix). Not compared (lci skipped those steps after the earlier failures, see Ruled out): `' 1 '` (GitHub `1`), `{"a":1,"a":2}` (GitHub `{"a":2}`), `"\u00e9"`, `{"A":1,"a":2}` (GitHub `{"A":2}`), `null`.
- Likely cause: `internal/expr/rewrite.go:641` `fromJSONText` patches only the trailing comma before Go's `encoding/json` decodes the text. The runner reads with Newtonsoft `JToken.ReadFrom` (FromJson.cs), which takes these extended forms. A number out of the float64 range gives a Go decode error; Newtonsoft gives Infinity.
- Duplicate check: searched "fromJSON", "fromJSON NaN", "NaN", "Infinity", "fromJSON comment", "Newtonsoft" (limit 30) on both repos. Related, not the same: Sathvikar01#921 (trailing commas, fixed), #166 (non-string argument), #585 (case-only duplicate keys). #60 (negative zero) is a different value.

## 6. Number literals that GitHub accepts (`.5`, `5.`, `1e+3`, `007`, `0o17`, `+1`) make the workflow invalid

- OS: both
- Fixture: `j-min-num-literals` (one file per literal in `j-expr-lit`)

```yaml
jobs:
  lit:
    strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::lits=${{ .5 }}|${{ 1e+3 }}|${{ 007 }}|${{ 0o17 }}|${{ +1 }}|${{ 5. }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653809117): the job passes. The `j-expr-lit` runs (for example https://github.com/sankalphs/lci-difftest/actions/runs/47648938813) give the values: `.5`=`0.5`, `1e+3`=`1000`, `007`=`7`, `0o17`=`15`, `+1`=`1`, `5.`=`5`.
- Actual (lci): exit 2, `config.workflow_invalid`. For example `Failed to parse: unexpected token "." ...` (`.5`), `got unexpected character '+' while lexing exponent part of float number` (`1e+3`), `... character following number 0` (`007`, `0o17`), `... while lexing fraction part of float number` (`5.`). Because of #49, the other workflows do not run either.
- Likely cause: expressions are parsed by act's `exprparser`, which uses the actionlint lexer and adds the "Failed to parse" prefix. `internal/workflow/load.go:382-392` only picks that message as the error. `internal/expr/rewrite.go:33` `numberLiterals` rewrites only integer literals, and it returns the source unchanged when `actionlint.LexExpression` fails, so these forms never reach a rewrite. The runner's lexer reads a number token and parses it with .NET rules (`ExpressionUtility.ParseNumber`: octal `0o`, leading `.`, trailing `.`, `e+`, leading zeros, `+`).
- Duplicate check: searched "number literal", "hex", "leading zero", "octal", "exponent", "number lexer" (limit 30) on both repos. Related: Sathvikar01#442 (integers above 2147483647, fixed). No issue covers these forms.

## 7. `${{ -0x10 }}` is accepted and gives `-16`; GitHub rejects the workflow

- OS: both
- Fixture: `j-min-lit-hexneg` (file `hexneg.yml`; `tiny.yml` in the same fixture matches)

```yaml
jobs:
  lit:
    strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::hexneg=${{ -0x10 }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653814174): workflow file error: "Unexpected symbol: '-0x10'. Located at position 1 within expression: -0x10". No job runs.
- Actual (lci): the job passes and prints `hexneg=-16`.
- Likely cause: the same lexer gap as finding 6, in the other direction: lci reads `-` plus a hex literal as a negative number. The runner rejects a sign before a hex literal.
- Duplicate check: searched "hex", "number literal" on both repos: no match.

## 8. A fractional job `timeout-minutes` is used as is; GitHub truncates it to whole minutes (`0.4` sets no 24 s limit, `1.5` acts as 1 minute)

- OS: both
- Fixture: `j-min-job-timeout-frac` (also `j-job-timeout` job `frac`)

```yaml
jobs:
  lit04:
    timeout-minutes: 0.4
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          sleep 35
          echo "DIFF::lit04_done=1"
  expr04:
    timeout-minutes: ${{ matrix.t }}    # t: [0.4], same steps
  lit15:
    timeout-minutes: 1.5
    steps:
      - shell: bash
        run: |
          sleep 70
          echo "DIFF::lit15_done=1"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653819307): `lit04` and `expr04` pass after 35 s, so 0.4 is no 24-second limit. `lit15` is `cancelled` 66 s into the 70 s sleep (`##[error]The operation was canceled.`, job 13:14:35 to 13:15:44), so the limit is below 1.5 minutes: 1 minute plus GitHub's cancel delay.
- Actual (lci): `lit04` and `expr04` are `cancelled` (`cancelled:timeout`) after 24 s. `lit15` passes after 70 s.
- Likely cause: `internal/runner/leg.go:145` calls `minutes` (`internal/runner/control.go:61`), which keeps the fraction. For steps, `stepMinutes` (control.go:77) already truncates (ADR 0086). The job timeout needs the same cast. ADR 0086 line 25 says "A job `timeout-minutes` is not changed" and ADR 0035 line 15 allows a fraction: GitHub contradicts both. A value that truncates to 0 had no 24 s limit (the job ran 37 s); the exact limit then (probably the 360-minute default) is not measured.
- Duplicate check: searched "timeout-minutes", "fractional timeout", "job timeout fraction" (limit 30) on both repos. Related, not the same: Sathvikar01#685 (string expression), #462 (overflow). ADR 0086 covers steps only.

## 9. A non-boolean job `continue-on-error` fails only its own legs; GitHub fails the whole job before any leg runs (minor)

- OS: both
- Fixture: `j-min-coe-nonbool` (first seen in `j-mx-types` job `coe`)

```yaml
jobs:
  coe:
    continue-on-error: ${{ matrix.x }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        x: [true, 1, 0, 'yes']
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: exit 1
  after:
    needs: coe
    if: always()
    runs-on: ${{ matrix.os }}
    strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
    steps:
      - shell: bash
        run: echo "DIFF::coe_result=${{ needs.coe.result }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47653824581): the job has no legs at all, including the `true` leg. The annotation is "Error when evaluating 'continue-on-error' for job 'coe'. .github/workflows/n.yml (Line: 5, Col: 24): Unexpected value '1'". `needs.coe.result=failure`.
- Actual (lci): the legs `1`, `0` and `yes` fail with `job continue-on-error: the expression gives the number "1", not a boolean`, and the `true` leg runs its steps (`failure:continue-on-error`). `needs.coe.result=failure` is the same, but lci runs the steps of the `true` leg. GitHub runs no step.
- Likely cause: `internal/runner/leg.go:149` evaluates `boolValue` (`control.go:144`) per leg at leg start. GitHub evaluates it for every leg when it expands the job, and one bad value fails the job.
- Duplicate check: searched "continue-on-error", "job continue-on-error", "continue-on-error matrix" (limit 30) on both repos. Related: Sathvikar01#238 (string expression for a step). No issue covers the job-level matrix case.

---

## Ruled out (not reported)

- `j-mx-types` leg `.inf`: GitHub never starts these legs. Both OSes fail after 45 minutes with "The hosted runner lost communication with the server" (run 47648894835). lci runs the leg and prints `Infinity`. GitHub is broken here, so lci gives no useful match. Do not run `.inf` matrix values again: each leg costs 45 runner minutes.
- `j-mx-excinc` (`exclude:` key that only `include:` adds) and `j-mx-binint` (YAML `0b11`): GitHub rejects the workflow too (runs 47648878777, 47648899444). Same result.
- Expression errors in a `continue-on-error` step (`j-min-coe-expr-error`, run 47653797213): GitHub fails the step and also the job (later steps are `skipped`). A skipped step whose `env:` has a bad expression is `failure` on GitHub too. lci matches. The skipped steps in `j-expr-json` come from finding 5 plus this GitHub rule.
- `j-job-feat` and `j-job-mask` on Windows: `bad (windows-latest)` and `consumer (windows-latest)` are `cancelled` on GitHub because the Ubuntu leg failed first (fail-fast). The Windows host runs only Windows legs (ADR 0008), so nothing cancels them.
- `j-mx-dyn` and `j-job-timeout` on Windows: `gen` runs only on `ubuntu-latest`, so it is `skip:os-mismatch` (ADR 0008) and the dependent jobs are skipped.
- Skipped matrix jobs listed per leg (`if_cancelled`, `on_cancel`, `on_failure`, `plain_dep`): #39. GitHub shows each as one unexpanded `skipped` job (runs 47648910125, 47648921283), and lci skips every leg, so the results match.
- Workflow conclusion with a failed `continue-on-error: true` job as the only failure (`j-min-coe-conclusion`, run 47661906002): GitHub run `success`, job `failure`, `needs.flaky.result=success`. lci exit 0, the same job result. MATCH.
- Matched, no diff: runs-on as a list and as `labels:`, `environment:` with name and url, job `continue-on-error: true` (result and outputs), `if: cancelled()` and `!cancelled()`, job outputs with `::add-mask::` values (exact, inner, late mask, composed, env), timed-out job result `cancelled`, timeout from `fromJSON(needs...)`, fail-fast with a `continue-on-error` experimental leg, last writer of a matrix job output (also with a failed leg), `strategy.job-index`/`job-total` for include/exclude/include-only/dynamic matrices, YAML 1.2 scalars (`010`, `0o10`, `1_000`, `yes`, `12:30`, `True`, `~`), number formatting (G15, `1E+21`, `1.5E-07`, `4.94065645841247E-324`, `0xFFFFFFFF`), `format`/`toJSON`/`join` of floats, every coercion and comparison in `j-expr-cmp` (OrdinalIgnoreCase on `_`/`[`/`` ` ``, non-ASCII case, NaN comparisons, `&&`/`||` operand values, index edge cases).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| j-mx-include | 6 diffs (finding 1) | 2 diffs (finding 1) | 47648867960 |
| j-mx-exclude | 6 diffs (finding 1) | 6 diffs (finding 1) | 47648875964 |
| j-mx-excinc | lci exit 2 (GitHub also invalid: same) | same | 47648878777 |
| j-mx-empty | 2 diffs (finding 2) | 2 diffs (finding 2) | 47648884714 |
| j-mx-dyn | 14 diffs (ADR 0008 os-mismatch) | 4 diffs (finding 3) | 47648889789 |
| j-mx-types | 12 diffs (finding 4, 9; `.inf` ruled out) | 12 diffs (same) | 47648894835 |
| j-mx-binint | lci exit 2 (GitHub also invalid: same) | same | 47648899444 |
| j-mx-ff | MATCH | MATCH | 47648904860 |
| j-job-feat | 4 diffs (fail-fast host noise, #39) | 1 diff (#39) | 47648910125 |
| j-job-mask | 1 diff (fail-fast host noise) | MATCH | 47648915675 |
| j-job-timeout | 9 diffs (finding 8; ADR 0008) | 7 diffs (finding 8; #39) | 47648921283 |
| j-expr-fmt | 1 diff (finding 5) | 1 diff (finding 5) | 47648928027 |
| j-expr-cmp | 2 diffs (finding 5) | 2 diffs (finding 5) | 47648932789 |
| j-expr-lit | lci exit 2 (findings 6, 7; #49) | same | 47648938813 and 7 more |
| j-expr-json | 41 diffs (finding 5) | 41 diffs (finding 5) | 47648943686 |
| j-min-mx-loose-match | 6 diffs (finding 1) | 6 diffs (finding 1) | 47653778163 |
| j-min-mx-dyn-include-order | 2 diffs (finding 3) | 2 diffs (finding 3) | 47653783689 |
| j-min-mx-empty-name | 4 diffs (finding 4) | 4 diffs (finding 4) | 47653790710 |
| j-min-coe-expr-error | MATCH | MATCH | 47653797213 |
| j-min-fromjson-lenient | 5 diffs (finding 5) | 5 diffs (finding 5) | 47653802975 |
| j-min-num-literals | 2 diffs: lci exit 2 (finding 6) | same | 47653809117 |
| j-min-lit-hexneg | 1 diff (finding 7; tiny matches) | 1 diff (same) | 47653814174, 47653815307 |
| j-min-job-timeout-frac | 9 diffs (finding 8) | 9 diffs (finding 8) | 47653819307 |
| j-min-coe-nonbool | 4 diffs (finding 9) | 4 diffs (finding 9) | 47653824581 |
| j-min-mx-loose2 | 15 diffs (finding 1) | 14 diffs (finding 1) | 47661900664 |
| j-min-coe-conclusion | MATCH | MATCH | 47661906002 |
| j-min-mx-allexcluded | 6 diffs (finding 2) | 6 diffs (finding 2) | 47660391434 (first try 47660277073: my YAML error, ignore) |
