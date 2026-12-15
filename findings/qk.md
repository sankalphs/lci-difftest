# QK: expression fuzz (number to string, coercion, case(), object filters, property access)

lci build: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2 (`lci 0.0.0-dev+138b83f2`). There is no change in
`internal/expr` or `internal/act` between 138b83f2 and e363bbc7. Regression checks used a 5b2d0a9 build
(Windows legs). GitHub: hosted runners, 2026-12-15.

## 1. (main only) Object filter `.*` over fromJSON text with an object rounds numbers to 15 digits: contains() misses them, the largest double is Infinity

- OS: both (Windows and WSL Linux). main 138b83f2. 5b2d0a9 gives the GitHub values (regression).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49447461747 (fixture `qk-min-fltnum`) and
  https://github.com/sankalphs/lci-difftest/actions/runs/49448258675 (fixture `qk-min-fltnum2`, more forms). First seen
  in the fuzz fixture `qk-num` (run 49446855732, `n2.yml`, cases `N02X_jf` and `N02X_tjf`).
- Minimal fixture: `qk-min-fltnum`

```yaml
jobs:
  fltnum:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          A: "${{ join(fromJSON('{\"a\":1.7976931348623157e308}').*) }}"
          D: "${{ toJSON(contains(fromJSON('{\"a\":12345678901234567}').*, 12345678901234567)) }}"
          E: "${{ toJSON(contains(fromJSON('[[0.30000000000000004]]').*.*, 0.30000000000000004)) }}"
          F: "${{ toJSON(contains(fromJSON('{\"a\":0.30000000000000004}').*, 0.30000000000000004)) }}"
          G: "${{ toJSON(fromJSON('{\"a\":0.30000000000000004}').a == 0.30000000000000004) }}"
        run: for n in A D E F G; do echo "DIFF::$n=${!n}"; done
  gate:
    runs-on: ubuntu-latest
    steps:
      - name: planted failure behind a filter compare
        if: contains(fromJSON('{"a":0.30000000000000004}').*, 0.30000000000000004)
        run: exit 3
```

| case | GitHub | lci main 138b83f2 | lci 5b2d0a9 |
|---|---|---|---|
| A `join(fromJSON('{"a":1.7976931348623157e308}').*)` | `1.79769313486232E+308` | `Infinity` | `1.79769313486232E+308` |
| D `contains(fromJSON('{"a":12345678901234567}').*, 12345678901234567)` | `true` | `false` | `true` |
| E control: same without an object in the text (`[[...]]`, `.*.*`) | `true` | `true` | `true` |
| F `contains(fromJSON('{"a":0.30000000000000004}').*, 0.30000000000000004)` | `true` | `false` | `true` |
| G control: `fromJSON('{"a":0.30000000000000004}').a == 0.30000000000000004` | `true` | `true` | `true` |
| job `gate` (`if:` = case F, step `exit 3`) | failure | success (step skipped `skip:if-false`) | failure |

More forms (fixture `qk-min-fltnum2`, run 49448258675, main 138b83f2, both OSes):

| case | GitHub | lci |
|---|---|---|
| B1 `contains(fromJSON('[{"k":0.30000000000000004}]').*.k, 0.30000000000000004)` | `true` | `false` |
| B6 `contains(fromJSON('{"x":{"a":12345678901234567}}').*.a, 12345678901234567)` | `true` | `false` |
| B10 `contains(fromJSON('{"a":0.1234567890123456}').*, 0.1234567890123456)` (16 digits) | `true` | `false` |
| B7 `join(fromJSON('[{"k":1.7976931348623157e308}]').*.k)` | `1.79769313486232E+308` | `Infinity` |
| B8 `toJSON(fromJSON('{"a":[1.7976931348623157e308]}').a.*)` | `[1.79769313486232E+308]` | `[Infinity]` |
| B9 control `contains(fromJSON('{"a":0.1000000000000000055511151231257827}').*, 0.1)` | `true` | `true` |

- Expected (GitHub): the filter gives the numbers that `fromJSON` read (doubles). Only the final conversion to text uses
  15 digits (`1.79769313486232E+308`).
- Actual (lci main): the filter items are numbers rounded to 15 significant digits. `0.30000000000000004` becomes
  `0.3` and `12345678901234567` becomes `12345678901234600`, so `contains()` against the real value is false. The
  largest double rounds up to `1.79769313486232E+308`, which is above the double range, so it reads back as `Infinity`
  (`join`, `toJSON`). A step or job `if:` that uses such a `contains()` is decided in the other way (the `gate` job
  above is a false green). Affected forms seen: `{..}.*`, `{..}.x.*`, `{..}.*.a` and `[{..}].*.k` with `contains`,
  `join` and `toJSON`. An `==` on one filter item cannot be written to compare: on GitHub `(X.*.k)[0]` indexes each
  item (#214), so it gives an array on both sides.
- Repro: `lci run --json` in a clone of the fixture branch `fx/qk-min-fltnum` (no other flags).
- Likely cause: `internal/expr/rewrite.go` `wildcards` (about line 1359) takes the receiver from `orderedJSON` to keep
  the key order (added in 77819778, "keep the key order of fromJSON data through (), ||, && and X.*"). `orderedJSON`
  returns `orderedNumbers(v)`, which writes each number as `json.Number(FormatNumber(f))` (G15 text, made for `toJSON`
  output). `wildcards` then marshals the items and replaces the filter with `fromJSON('<that JSON>')`, so the G15 text
  is read back as the item value. The receiver must keep the full double (for example `strconv.FormatFloat(f, 'g', -1, 64)`)
  and use G15 only for `toJSON` text.
- Only text that holds an object (`{`) takes this path: an array of arrays (case E) keeps the value.
- Severity: medium (wrong `if:` decisions and a false green for data with 16-17 significant digits; rare in real
  workflows).
- Duplicate check: no issue about filter number precision on sankalphs/lci or Sathvikar01/lci. Related closed issues:
  #65 (filter order) and #519 (matrix numbers rounded to 15 digits; that rounding is GitHub's matrix behavior, not
  the filter's).

## 2. A number literal with a leading zero in its exponent (`1e05`, `1e-05`, `1e00`, `1.5e-07`) refuses the workflow file; GitHub reads the number

- OS: both. main 138b83f2 and 5b2d0a9 (not a regression).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49447476860 (fixture `qk-min-exp`); fuzz fixture
  `qk-ld`: `1e-05` 49446897821, `1e05` 49446897549, `1.5e-07` 49446897637, `if: 1e-05 > 0` 49446897605.
- Minimal fixture: `qk-min-exp`

```yaml
jobs:
  exp:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          V: ${{ 1e-05 }}
        run: echo "DIFF::v=$V"
      - if: 1e05 == 100000
        run: echo "DIFF::gate=ran"
```

- Expected (GitHub): the file runs. `${{ 1e-05 }}` is `1E-05`, `${{ 1e05 }}` is `100000`, `${{ 1e00 }}` is `1`,
  `${{ 1.5e-07 }}` is `1.5E-07`, `${{ -1e-05 }}` is `-1E-05`, `toJSON(1e-05)` is `1E-05`, and `if: 1e05 == 100000` runs.
- Actual (lci): `config.workflow_invalid`, `exp.yml:19: Failed to parse: got unexpected character '5' while lexing
  character following number 1e0, expecting ''', '}', '(', ')', '[', ']', '.', '!', '<', '>', '=', '&', '|', '*', ',', ' '`.
  The workflow does not run (other workflow files still run, ADR 0135). The same happens in `if:` without `${{ }}`.
- Forms that work in lci: `1E+05` and `1e+00` (an exponent with `+` is rewritten), `1e-0` (a single `0`), and
  `fromJSON('1e-05')`.
- Repro: `lci run --json` (or `lci plan --json`) in a clone of `fx/qk-min-exp`.
- Likely cause: `internal/expr/syntax.go` `actNumberRE` (`([eE]-?[0-9]+)?`) says that actionlint lexes any exponent
  digits, so `actNumber` keeps `1e-05` as it is. actionlint's `ExprLexer.lexNum` (actionlint v1.7.7
  `expr_lexer.go`) takes a single `0` as the whole exponent and then fails on the next digit. The regex should refuse an
  exponent with a leading zero (`[eE]-?(0|[1-9][0-9]*)`), so that the literal is rewritten through `ParseFloat`, as for `1e+3`.
- Severity: low (whole file refused, a false red; such literals are rare).
- Duplicate check: #82 (closed) fixed `.5`, `5.`, `1e+3`, `007`, `0o17`, `+1`; the leading-zero exponent was not in
  it. No open issue.

## 3. (low) A string index after an object filter on arrays (`fromJSON('[[1,2],[3,4]]').*['1']`) gives `[]`; GitHub indexes each item (`[2,4]`)

- OS: both. main 138b83f2 and 5b2d0a9 (not a regression).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49447468921 (fixture `qk-min-fltidx`). First
  seen in `qk-mix` (run 49446863319, case `F057`).
- Minimal fixture: `qk-min-fltidx`

| case | GitHub | lci |
|---|---|---|
| A `toJSON(fromJSON('[[1,2],[3,4]]').*['1'])` | `[2, 4]` | `[]` |
| B `toJSON(fromJSON('[[1,2],[3,4]]').*[1])` | `[2, 4]` | `[2, 4]` |
| C `toJSON(fromJSON('[1,2]')['1'])` (no filter) | `2` | `2` |
| D `toJSON(fromJSON('[{"a":[1,2]}]').*.a['0'])` | `[1]` | `[]` |

- Expected (GitHub): an index after a filter applies to each item; a string index on an array item is read as a number,
  as without a filter (case C).
- Actual (lci): a string-literal index after a filter is taken as a property name for every item; array items have
  no properties, so the result is `[]`.
- Repro: `lci run --json` in a clone of `fx/qk-min-fltidx`.
- Likely cause: `internal/expr/rewrite.go` `wildcards`: the case `[` String `]` calls `pickProperty(in, name)` for every
  item. Array items need `indexItems` (as for any other bracket, which already converts a string with `parseNumber`).
- Severity: low.
- Duplicate check: related closed issues #214 (`(X.*.name)[1]` per item), #311 (index per item on steps/needs
  filters) and Sathvikar01/lci#793 (a number index after `.*` applies to each item; fixed). None has a string-literal
  index on array items: that case still goes to the property-name branch.

## Fixtures

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| qk-num (2162 cases: 46 numbers x 4 sources x 6 sinks, 15 array sinks, matrix items, run: text, step if:) | 4 diffs: finding 1 (`N02X_jf`, `N02X_tjf`), comment #519 (`N02M_raw`, `N02M_tj`) | same | n1 49446855720, n2 49446855732, n3 49446855892 |
| qk-mix (320 cases: coercion, filters, property access, case(), 26 risky one per step) | 1 diff: finding 3 (`F057`) | same | 49446863319, 49446863322 |
| qk-ld (48 files, one load-time case each, ubuntu only) | (no ubuntu legs on Windows) | 9 diffs: finding 2 (6 env literals, 3 `if:` files) | 48 runs, for example 49446897821 |
| qk-min-fltnum | finding 1 + false green `gate` | same | 49447461747 |
| qk-min-fltnum2 | finding 1 (B1, B6, B7, B8, B10; B9 matches) | same | 49448258675 |
| qk-min-fltidx | finding 3 | same | 49447468921 |
| qk-min-exp | finding 2 | same | 49447476860, 49447476922 |
| qk-min-mxmax | comment #519 | same | 49447484885 |

The first runs of qk-num/qk-mix (49446314041 etc.) had fixture errors: `3.0517578125e-05` in the tables (finding 2,
lci refused the files) and the literal `1e400` (GitHub refuses it too, #592). The tables were fixed and run again.

## Comment candidates

- **#519** (checked on main 138b83f2): the largest double as a matrix value differs. With
  `matrix: {n: [1.7976931348623157e308]}`, a step on GitHub sees the string `Infinity`: `${{ matrix.n }}` is
  `Infinity`, `toJSON(matrix.n)` is `"Infinity"` (a string, with quotes), and `matrix.n == 'Infinity'` is true.
  It looks as if GitHub rounds the number to 15 digits (`1.79769313486232E+308`), which is above the double range.
  lci gives the number `1.79769313486232E+308` for both, and the compare is false. GitHub run 49447484885 (fixture
  `qk-min-mxmax`, both OSes); first seen in `qk-num` (`N02M_raw`, `N02M_tj`). Low.

## Notes

- Finding 2 could also go as a comment on #82 (closed, number literal forms). It is a form that #82 did not list, and
  the cause is a different regex, so it is written as a new finding.
- Finding 1 was introduced by 77819778 (`git log -S` on the `orderedJSON` call in `wildcards`); 5b2d0a9 gives the
  GitHub values on all 7 cases and fails the `gate` job as GitHub does.
- WSL ran for every fixture (Ubuntu-26.04, `~/.local/bin/lci` 138b83f2). The 5b2d0a9 comparison ran on Windows legs only
  (`qk-min-fltnum`, `qk-min-fltidx`, `qk-min-exp`); the expression code is the same on both OSes.
- In `qk-mix`, 17 risky cases (`X0xx`) have no value marker on any side: their step fails on GitHub and in lci; the
  outcome markers (`X0xxo`) match. In `qk-ld`, 24 files are refused by both sides (GitHub run `failure`, no job; lci
  `config.workflow_invalid`).
- Not covered: job-level `if:`/`name:` (server rules, #594/#693/#315 area), and `-0`, `1e400` and hex literals in the
  new sinks (`-0` is #406, `1e400` is #592/#686).
- Not filed (documented design): `toJSON` key order of objects reached through an index (`fromJSON('[{"b":1,"a":2}]')[0]`)
  is ADR 0117 ("other ways to reach an object still sort"); the tables use single-key objects to avoid it.

## Checked and matching

- Number to string (qk-num, both OSes): 46 numbers (`5e-324`, `2.2250738585072014e-308`, `1.7976931348623157e308`
  except finding 1 / #519, `1e21`, `1E21`, `1e+21`, `7e22`, `1e-7`, `1e-5`, `0.0001`, `0.00001234`, `2.5e-5`, G15 edges
  `999999999999999.9`, `99999999999999.99`, `0.9999999999999999`, `1.0000000000000002`, `0.30000000000000004`,
  `9007199254740993`, `12345678901234567890`, int32/uint32 edges, exact binary ties at the 16th digit
  `100000000000000.5`, `123456789012344.5`, `10000000000000.25`, `1000000000000.125`, `-100000000000000.5`,
  `999999999999999.5`, a 34-digit `0.1`) x sources (literal, `fromJSON` scalar, array item, object property) x sinks
  (raw, `format`, `toJSON`, `contains(x, 'E')`, `case(true, x, 0)`, `format('{0}', x) == x`); array sinks (`toJSON`
  of `[v]`, `{"k":v}`, `[{"k":v}]`, filter `.*.k`, `join` with 1 and 2 items and default separator, a number as `join`
  separator, `contains` with number and text needle, `'v' == v`, `'v' < v`, `format` of `(X.*.k)[0]`,
  `toJSON(case(...))`); matrix items (raw and `toJSON`); run: text `a${{ x }}b`; 138 step `if:` cases
  (`format == toJSON`, `toJSON` of an array against a format template, `'v' == fromJSON('v')`). G15 ties round the
  same way on both.
- Coercion (qk-mix C, 91 cases): `'1E+21' == 1e21`, `' 1e21 '`, `'1E-07'`, `'4.94065645841247E-324' == 5e-324`,
  `'2e-324'`, `'1e309'`, `'0x'`, `''`/`' '`/`'-'`/`'\t'` vs numbers, `'1_000'`, `'1,000'`, `'0b11'`, `'0O17'`, `'017'`,
  `'0x1p4'`, `'+.5'`, `'-.5'`, `'12abc'`, Arabic-Indic digits, `fromJSON('"0x1F"')`, `fromJSON('" 31 "')`, `true` vs
  `'1.0'`/`'2'`, `null` vs numbers, `format('{0}', 1e21) == 1e21`, `toJSON(1e21) == 1e21`, `'True' == true`.
- Object filters (qk-mix F, 99 cases): arrays of arrays (`.*`, `.*.*`, `.*.a`, `.*.*.a`), objects of objects, filters on
  null/string/number/boolean/`[]`/`{}`, index after a filter (`[0]`, `[1]`, `[1.5]`, `[-1]`, `[true]`, `[1]` on object
  items, `['a']`, `['A']`, computed `[format(...)]`), `(X.*.a)[1]`, `.length` after a filter, `join`/`format`/`contains`
  on filter results (numbers, strings, arrays as items, `null` items), `==` and `!`/`&&`/`||` on filter results, filters
  on `case()` and `(true && X)` receivers, `toJSON(fromJSON(toJSON(filter)))`, mixed item types. Only `F057` differs
  (finding 3).
- Property access (qk-mix P, 53 cases): `.a`/`['x']`/`[0]`/`.length` on numbers, booleans, strings, null and arrays;
  number/boolean/null/float/`5e-324`/`1e21` keys and indexes on objects and arrays, string indexes `' 0'`, `'0x1'`,
  `'1e0'`, `'1.5'`, `'-0'`, `strategy.job-index.x`, `job.status.x`, `runner.os.length`.
- `case()` (qk-mix K, 60 cases; X, 26 risky cases one per step): numbers as values (`1e21`, `5e-324`, `0x1F`, `1.0`,
  `0.1`, `0.30000000000000004`), nested case in predicates and values, 5 and 7 arguments, case as index, receiver,
  `join`/`contains`/`startsWith` argument, `Case` spelling, strings with `,` and `)`, non-boolean predicates (string,
  number, null, array, `env` string, `'x' || true`, a later non-boolean predicate after a true one) and their step
  outcomes, lazy unreached values.
- Load time (qk-ld, 39 other cases): `case(true, 'a')`, `case(true, 'a', false, 'b')` (also in an unreached branch and
  nested), literal non-boolean predicates `case(1, ...)`, `case('x', ...)`, `case(null, ...)`, `case(0x1, ...)`, trailing
  comma, `true['x']`, `true.x`, `(1).a`, `null['a']`, `'abc'.*`, `(true)['x']`, `(null).a`, `true.*`, `1e21.x`,
  `(1e21).x`, `'a'[0]`, `(0x1F).a`, `1_000`, `0b1`, `0B1`, `0O17`, `+.5e1`, `1e1_0`, `.5e-3`, `5.e-3`, `1E+05`,
  `1e+00`, `1e-0`, `fromJSON('1e-05')`: lci refuses or runs each file as GitHub does.

## Ruled out

- `1e400` as a literal in the first qk-mix table: GitHub refuses it too (#592); fixture error.
