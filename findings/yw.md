# YW: expression functions and type coercion (lci vs GitHub)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04). Status: done (YW2 resumed the stopped YW run). Findings: 3.

Method:
- `findings/yw_gen.py` writes `yw-expr1` (2336 cases) and `yw-ld1`; `findings/yw_gen2.py` writes `yw-tpl1` and `yw-coe2`. `yw-sites1`/`yw-ifx1` were written by hand plus `findings/yw_ifloop.py` (case lists: `findings/yw_cases*.json`, `yw_ifs.json`, `yw_iff.json`, `yw_ifx.json`, `yw_sites.json`).
- XZ covered `toJSON(expr)` output and `==` compares on ubuntu-latest. YW aims at the gaps: raw `${{ }}` interpolation (no toJSON), `<` `<=` `>` `>=` `!=`, `!`, `&&`/`||` operands, strings that act's `coerceToNumber` evaluates as expressions, `null` vs `null`, Unicode order, `if:` forms, step `continue-on-error`/`timeout-minutes` expressions, `with:`, job outputs, template parsing. Every fixture has ubuntu-latest and windows-latest legs.
- Each case prints `DIFF::<id>=[<value>]`. Risky cases run one per step with `continue-on-error: true`; load-time cases one per workflow file.
- YW2 added `findings/yw_gen5.py` (yw-misc1), `yw_gen6.py` (yw-min-compif), `yw_gen7.py` (yw-misc2), `yw_cmp3.py` (GitHub vs per-file lci), `yw_wsl_pre2.sh` (WSL per-file runs from a dir). Logs `out_yw_6.log`..`out_yw_11.log`.
- Local runs: harness `all` (with `--parallel 1`), and `findings/yw_pre.py` per workflow file (Windows) / `findings/yw_wsl_pre.sh` (WSL). Compare: `findings/yw_cmp.py <fixture>`.

## 1. Composite action.yml with an if: that names an unknown value runs in lci; GitHub cannot load the action (no inner step runs)

- OS: both. lci 5b2d0a9 (Windows and WSL). Severity: low-medium (inner steps before the bad `if:` and `always()` steps run in lci, with their side effects; GitHub runs none of them). The step and job conclusions match.
- Minimal fixture `fixtures/yw-min-compif` (generator `findings/yw_gen6.py`), actions `bad` and `bad2`:

```yaml
# .github/actions/bad/action.yml
name: bad
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::bad_before=ran"
    - id: x
      if: ${{ 'x' }}          # bad2: if: nope.x
      shell: bash
      run: echo "DIFF::bad_x=ran"
    - if: always()
      shell: bash
      run: echo "DIFF::bad_always=ran"
# .github/workflows/compif.yml (part)
      - uses: actions/checkout@v4
      - id: bad
        continue-on-error: true
        uses: ./.github/actions/bad
```

- Reproduce: `python harness/difftest.py all yw-min-compif`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47969752773, both OSes): the `bad` step fails with `##[error].../.github/actions/bad/action.yml (Line: 9, Col: 11): Unrecognized named-value: 'x'. Located at position 1 within expression: x` and `Failed to load .../action.yml`. No inner step runs: `bad_before`, `bad_always` absent. Same for `bad2` (`nope.x`).
- Actual (lci, Windows and WSL): the action loads. `bad_before=ran`, the `if:` step fails at run time, `bad_always=ran` (same for `bad2`). Step outcome failure on both sides.
- Also seen in yw-comp1 (https://github.com/sankalphs/lci-difftest/actions/runs/47969339681): `if: FALSE`, `if: False`, `if: abc def`, `if: a.b`, `if: ${{ 'x' }}`; action `cf` has a failing `exit 3` step before the bad `if:` that runs in lci only.
- In a workflow file lci already refuses the same `if:` forms at load (yw-ifx1, matches GitHub).
- Likely cause: `internal/workflow/action.go` (`LoadAction`, ~line 160-184) only unwraps the step `if:` literals (`unwrapIfs`); it does not check the names in composite step expressions as the workflow loader does (`internal/workflow/load.go` ~385, schema "Unknown Variable Access"). The run-time error then follows #300's path.
- Duplicate check: #300 (an `if:` that fails at run time inside a composite does not stop the composite) is close but different: there GitHub runs the earlier inner steps; here GitHub refuses the whole action.yml at load and runs no inner step. #293 is workflow-level literals. Searched `composite if`, `action.yml invalid`, `composite action.yml if`, `Unrecognized named-value` in sankalphs/lci and Sathvikar01/lci: no other match. Could also be a comment on #300.
- Main: `internal/workflow/action.go` has no commit after 5b2d0a9; cause still present on main `3a15f9f7` (code read, not run). File:line references are main's.

## 2. Composite step if: with whitespace around ${{ }} is trimmed in lci; GitHub reads it as a string template and runs the step

- OS: both. lci 5b2d0a9. Severity: medium (a step that GitHub runs is skipped in lci, inside composite actions only).
- Minimal fixture `fixtures/yw-min-compif`, action `ws`:

```yaml
# .github/actions/ws/action.yml
runs:
  using: composite
  steps:
    - id: a
      if: "${{ false }} "
      shell: bash
      run: echo "DIFF::ws_trail=ran"
    - id: b
      if: " ${{ false }}"
      shell: bash
      run: echo "DIFF::ws_lead=ran"
    - id: c
      if: |
        ${{ false }}
      shell: bash
      run: echo "DIFF::ws_block=ran"
    - id: f
      if: "${{ failure() }} "
      shell: bash
      run: echo "DIFF::ws_failure=ran"
```

- Reproduce: `python harness/difftest.py all yw-min-compif`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47969752773, both OSes): `ws_trail`, `ws_lead`, `ws_block`, `ws_failure` run (outcome success): the runner reads the value as a template with text around `${{ }}`, its result (`"false "`, `"false\n"`) is a non-empty string, so it is true. The same `if: "${{ false }} "` on a workflow step is skipped on GitHub (control `wf_trail`, and yw-sites1 IF10/IF11): the server trims workflow `if:` values, the runner does not trim composite ones. `>-` folded (no trailing newline) is skipped on both.
- Actual (lci, Windows and WSL): the four steps are skipped.
- Likely cause: `internal/expr/expr.go:161` `EvalIf` does `strings.TrimSpace(cond)` before `wholeExpression`, for workflow and composite steps alike. For composite steps the untrimmed value with text around `${{ }}` should go to `evalIfTemplate`.
- Duplicate check: searched `composite if`, `if whitespace`, `if trim`, `trailing space if`, `composite if template` in sankalphs/lci and Sathvikar01/lci; #104 is about empty/blank `if:` (refused at load); Sathvikar01#165 (closed) kept spaces around `${{ }}` in `env:` interpolation, a different site. No match.
- Main: `EvalIf` (`internal/expr/expr.go`) still trims on main `3a15f9f7` (no change to that line after 5b2d0a9; code read, not run).

## 3. Number literal -0 in an expression is +0 in lci; GitHub keeps negative zero ("-0", startsWith(-0, '-') true)

- OS: both. lci 5b2d0a9. Severity: low-medium (a check on the text of a value differs; the planted step below fails on GitHub and passes in lci, so the job conclusion differs).
- Minimal fixture `fixtures/yw-min-negzlit`:

```yaml
on: push
jobs:
  nz:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::z00=[${{ -0 }}]"
          echo "DIFF::z04=[${{ format('{0}', -0) }}]"
          echo "DIFF::z06=[${{ startsWith(-0, '-') }}]"
          echo "DIFF::z08=[${{ toJSON(-0) }}]"
          echo "DIFF::z11=[${{ join(fromJSON('[1,2]'), -0) }}]"
      - name: planted check
        shell: bash
        run: test "${{ format('{0}', -0) }}" = "0"
```

- Reproduce: `python harness/difftest.py all yw-min-negzlit`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47970648584, both OSes): `-0`, `-0`, `true`, `-0`, `1-02`; `contains(-0, '-')` true; the planted check fails (job red). GitHub reads every number literal as a double, so `-0` is negative zero.
- Actual (lci, Windows and WSL): `0`, `0`, `false`, `0`, `102`, `contains` false; the planted check passes (job green).
- Matching: `-0.0`, `-0e0`, `format('{0}', -0.0)`, `toJSON(-0.0)`, `fromJSON('-0.0')` print `-0` on both; `-0 == 0` true on both; `[-0]` index works on both. Same results in yw-misc2 (`format('{0}', -0)`, `startsWith(-0, '-')`).
- Likely cause: act's parser (actionlint lexer) reads `-0` as an `IntNode` with the Go int 0, which has no sign (`internal/act/exprparser/interpreter.go:131`); `-0.0` is a `FloatNode` and keeps it. An integer literal of zero with a `-` sign needs float64 negative zero.
- Duplicate check: #60 (closed; fix `fe3ccda3` after 5b2d0a9) is the opposite direction: `fromJSON('-0')` and YAML `-0` must be 0, and its fix touches only fromJSON/YAML. #82 (number literal forms) does not list `-0`. Searched `negative zero`, `-0 literal`, `IntNode` in sankalphs/lci and Sathvikar01/lci: only #60.
- Main: #82's fix `169d1b6b` (after 5b2d0a9) rewrites number literals in `internal/expr/syntax.go` `actNumber`, but `-0` matches `actNumberRE` and passes `ParseInt` unchanged, so act still reads the int 0: cause appears still present on main `3a15f9f7` (code read, not run). Note for the fixer: GitHub's rule differs by source: JSON integer `-0` is 0 (#60), expression literal `-0` is -0 (this finding).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| yw-expr1 (2336 cases, 6 files) | diffs: #65 (5 `.*` order on objects), #81 (9 lenient `fromJSON`) | same |
| yw-sites1 (61 `if:` forms, 36 `if:` after failure, `with:` 20, job outputs 15, gates, coe, tmo) | match, except coe legs (GitHub job-name collision `'true'`/`true`; redone in yw-coe2) and #202 step names | same |
| yw-ifx1 (15 `if:` forms, per file) | diffs: #104 comment (blank `if:` forms) | same |
| yw-ld1 (18 load-time expressions, per file) | match | match |
| yw-tpl1 (58 safe + 7 risky template cases, 38 parser cases one per file) | diffs: #82 (`${{ 1. }}`, `${{ 00 }}`); TR001 was a harness artifact (no origin remote) | same |
| yw-coe2 (step `continue-on-error` values) | GitHub refused the file: `continue-on-error: ${{ 'true' }}` (#293 comment); redone in yw-coe3 | same |
| yw-coe3 (step `continue-on-error` values, unique leg names) | MATCH | MATCH |
| yw-jif1 (job `if:` forms, YAML literal numbers in env/matrix, job names) | diffs: #39 (`j14` skipped matrix job), `.inf`/`.NaN` matrix legs (GitHub runner crash, see Notes) | same |
| yw-objtpl1 (objects/arrays in text templates) | diffs: `job.services` (#94), `github.event.sender` (ADR 0085, no API identity) | same |
| yw-comp1 (`if:` forms and values inside local composite actions) | diffs: finding 1 (bad `if:` in action.yml), finding 2 (whitespace around `${{ }}`) | same |
| yw-min-compif (minimal for findings 1, 2; run 47969752773) | diffs: findings 1, 2 | same |
| yw-misc1 (174 cases in one file) | refused at load on both (GitHub: no annotation; lci: `case()` #128 with a misleading `Unknown Property run` line). Redone as yw-misc2 | same |
| yw-misc2 (151 cases, 5 files: format index forms and env templates, short-circuit, indexes, functions, toJSON/fromJSON; `findings/yw_gen7.py`, cases `findings/yw_misc2_cases.json`) | whole-fixture run stops at plan on `if: fromJSON('x') && false` (#298); per file (`yw_pre.py`, without that step; `findings/yw_cmp3.py`): diffs finding 3 (`-0` literal) and #60 (`join` of `fromJSON` `-0`) | same |
| yw-min-negzlit (minimal for finding 3; run 47970648584) | diffs: finding 3 | same |

GitHub runs: yw-expr1 47884941792, 47884941563, 47884941980, 47884941945, 47884941557, 47884941714. yw-sites1 47884953135, 47884952626, 47884952807, 47884953374, 47884952743. yw-ifx1 / yw-ld1: one run per file (`out/<fx>/gh.json`).

## Comment candidates

- **#104** (`if: ''` rejected): GitHub also runs the step (as `success()`) for `if: ' '` (blank), `if: ${{ '' }}` and `if: ${{ ' ' }}`. lci refuses the file at load: `Failed to parse: unexpected end of input ...`. Cause: `internal/workflow/load.go` `unwrapIfLiterals` turns `${{ '<text>' }}` into `<text>`; an empty/blank result is then parsed as an expression. Runs: ifx12 https://github.com/sankalphs/lci-difftest/actions/runs/47884984305, ifx13 https://github.com/sankalphs/lci-difftest/actions/runs/47884984446, ifx14 https://github.com/sankalphs/lci-difftest/actions/runs/47884984087 (all success, step ran).

- **#293** (literal expressions not type-checked at load): the step-level form too. `continue-on-error: ${{ 'true' }}` on a step: GitHub refuses the file, `(Line: 63, Col: 28): Unexpected value 'true'`, no jobs: https://github.com/sankalphs/lci-difftest/actions/runs/47887023314 (`fixtures/yw-coe2`, job `direct`, step `a`). lci loads it and runs the step (the string `'true'` does not continue; job red), on Windows and WSL. #293 lists the job-level `continue-on-error` and step `timeout-minutes` only.

- **#300** (alternative home for finding 1): if the orchestrator prefers one issue for composite `if:` errors, finding 1 is the load-time form (GitHub runs no inner step at all).

- Note on #104: inside a composite action, the same empty forms (`''`, `' '`, `${{ '' }}`, `${{ ' ' }}`) run as `success()` on GitHub and in lci (yw-min-compif `em1`-`em4`): lci's gap is in workflow files only.

## Notes

- On GitHub, a step whose `env:` expression fails is a failure even with `continue-on-error: true`, and the job fails. GitHub evaluates `env:` of later steps before their `if:`: a later step with a bad `env:` shows `failure`, one with a good `env:` shows `skipped`. lci does the same.
- `.inf` / `.NaN` matrix values (yw-jif1 m11/m12): GitHub red, lci green. Every GitHub leg fails with "The hosted runner lost communication with the server" (no steps), run https://github.com/sankalphs/lci-difftest/actions/runs/47887980969 (both OSes). lci runs the legs (`${{ matrix.v }}` = `Infinity`, `NaN`). Looks like a GitHub runner fault (NaN/Infinity in the matrix context), not reported as an lci bug; the orchestrator may decide.
- lci 5b2d0a9 still refuses every file that calls `case()` (#128, fixed later on main in `aeef119b`): `case()` semantics were not compared (cases dropped from yw-misc2). In a step `env:` the error text is `Unknown Property run (column 9)` on the `run:` line; in `run:` it is `Unknown Function Call case`.
- `if: ${{ '<word>' }}` is the condition `<word>` on GitHub (`${{ 'x' }}`, `${{ 'False' }}`, `${{ 'FALSE' }}`, `${{ 'a.b' }}` refuse the file; `${{ 'null' }}` is skipped; `${{ 'success()' }}` runs). lci matches (`unwrapIfLiterals`).

## Checked and matching

- Raw interpolation of 106 values in `env:` (numbers `1.0`, `1e15`..`1e22`, `1e-4`..`1e-7`, big ints, `0.30000000000000004`, `fromJSON` floats, booleans, null, hashFiles no match ''), `format('<{0}>', n)` of 40 numbers, `join` of number arrays, `contains`/`startsWith`/`endsWith` on numbers.
- `==` of 35 string forms × 12 right sides (`'0x10'`, `' 1 '`, `'1e3'`, `'+1'`, `'.5'`, `'1.'`, `'NaN'`, `'Infinity'`, `'1_000'`, `'0b1'`, `'0o7'`, `'010'`, Arabic digit, NBSP); 11 × 11 values × `==`/`<`/`>=`; 42 string/mixed pairs × 6 operators (case, `'_'` vs `'a'`, `'10'` vs `'9'`, arrays/objects by reference).
- Strings that look like expressions (`'(1)'`, `'1 && 2'`, `'strategy.job-index'`, `'fromJSON(''16'')'` ...) × 10 compares: lci gives NaN like GitHub (act's `coerceToNumber` evaluates the text, but lci's rewrites stop it).
- `null` vs `null` from 6 sources × 5 operators; null vs `false`/`''`/`0`/`[]`/`{}`; Unicode order and case (emoji vs U+FFFD, `µ`/`ž`, Kelvin, long s, dotless i, `ǅ`) × `<` `>` `==` `contains` `startsWith`.
- `!`/`!!` of 17 values; `&&`/`||` of 13 × 13 values (operands returned, arrays/objects); 20 chains.
- 121 function cases (`contains` on arrays/objects/null, `format` escapes `{{ }}`, index 10/11, extra args, `join` non-array/null/nested, `toJSON` key order/escapes/floats, `fromJSON` forms), 54 filter/index cases (`.*` on arrays, nested `*.*`, `x['0']`, `[true]`, `[1.9]`, out of range, property on a string value, filters on null).
- Runtime errors (40 risky cases): same steps fail; values interpolate the same.
- Load-time errors (18): wrong arity, `'abc'.length`, `null.x`, `true[0]` refuse the file on both; `format('{0}{1}', 'a')`, `format('}')`, `format('{0}')` fail the step on both.
- `if:` forms: 61 without failure, 36 after a failed step (implicit `success()`, templates with text, block scalars, quoting, `!cancelled()`, `format('{0}', failure())`).
- `timeout-minutes: ${{ matrix.t }}` for `'5'`, `'1.5'`, `'abc'`, `true`, `''`, `' 2 '`, `'0x10'`, `'1e1'`, `null`, `2.5`, `'0.01'`, `false`: all run.
- `with:` into a composite (20 values incl. `1.0`, `0x10`, `yes`, `~`, `${{ 1e21 }}`), job outputs (15 incl. number-like step outputs).

- Template parsing (yw-tpl1, per file): `}}`, `${{`, `{`, `}` inside string literals and `format()` results; text and `}}`/`{{` around expressions; `$${{ 1 }}`; block scalars over several lines with `${{` and `}}` on their own lines; function and context names in any case (`FROMJSON`, `ToJson`, `GITHUB.event_name`, `ENV.NUM`, `github['EVENT_NAME']`); `${{ }}`, nested `${{ ${{ 1 }} }}`, unclosed `${{`, `#` inside, `"x"`, `` `x` ``, `${{{ 1 }}`, `1_000`, `- 1`, `success()` in `env:` (all refuse the file on both). Objects/arrays inside text (`x${{ fromJSON('{}') }}`) give `Object`/`Array` on both.
- yw-misc2 (GitHub runs 47970248790, 47970248929, 47970248827, 47970248921, 47970248927; every case step `if: always()`): `format` with `{+1}`, `{-0}`, `{-1}`, `{ 0}`, `{0 }`, `{00}`, `{}`, `{0:x}`, `{0:}`, `{256}`, `a}b`, `}{0}`, `{{0}`, `{0}}`, Arabic-digit index, as literals and from `env:` (non-literal template), object/array/null/number templates, unused bad argument; short-circuit with a failing unused operand (`false && fromJSON('x')`, `true || fromJSON('x') < 1`, `false && format('{9}', 1)`, `false && hashFiles('[')`, `false && contains(fromJSON('x'), 1)` ...) in `env:`, and in `if:` (only `i00`-`i03` are clean compares: lci stops the whole run at plan time on `if: fromJSON('x') && false` (#298), so the local run dropped that step and the later `if:` steps ran after a different history); array/object indexes `[-1]`, `['-1']`, `[' 1 ']`, `[1e0]`, `[0x1]`, `[2147483648]`, `[-1.5]`, `[0.99999]`, `[true]`, `[null]`, `['A']`, `env['n']`; `contains`/`join`/`startsWith` coercion (`'0x10'` vs 16, `' 1 '` vs 1, separators null/array/true/1.50); `toJSON` of U+2028, lone surrogate, emoji, U+007F-U+00A0, `<>&'`, `\/`, nested key order: all match except finding 3 and #60.
- Composite step `if:` forms (yw-comp1 `ci`, 41 forms; yw-min-compif): `'false'`, `${{ 'false' }}`, `${{ false }} == true`, `${{ false }}${{ false }}`, `>-` folded `${{ false }}`, `" false "`, `env.F`/`inputs.f` (string `'false'`), `${{ fromJSON('[]') }}`, `'0x10' == 16`, empty forms `''`, `' '`, `${{ '' }}`, `${{ ' ' }}` (all four run as `success()` on both): match. Only the whitespace forms of finding 2 differ.

## Ruled out

- `x${{ job.services }}y`: GitHub `xy` (null), lci `xObjecty` (`{}`): #94.
- `x${{ github.event.sender }}y`: GitHub `xObjecty`, lci `xy`: lci fills `sender` only from the API identity (ADR 0085); harness runs have none.
- yw-jif1 `j14` (`if: vars.NOPE`, matrix job): one skipped job on GitHub, one per leg in lci: #39.

- #65 / ADR 0117: `fromJSON(obj).*` order (P007-P013).
- #81: `fromJSON('01')`, `'''a'''`, `'1 2'`, `'1.'`, `'0x10'`, `'Infinity'`, `'NaN'`, `'.5'`, `'1e400'`.
- #202: default step names keep raw `${{ }}`.
- #82: `${{ 1. }}` (GitHub 1) and `${{ 00 }}` (GitHub 0) refuse the file in lci (tp031 https://github.com/sankalphs/lci-difftest/actions/runs/47887044867, tp032 https://github.com/sankalphs/lci-difftest/actions/runs/47887044699); #82 already lists `5.` and `007`.
- `x${{ github.event.repository.owner }}` gave `x` in a per-file run: `yw_pre.py` made repos without an `origin` remote, so the payload had no owner. Fixed (origin added); not a bug.
