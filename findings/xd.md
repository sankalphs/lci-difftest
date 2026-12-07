# XD: differential fuzz of the expression language

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04).

Method:
- `findings/xd_gen.py`: about 1050 hand-listed cases in `xd-fuzz1`. The cases cover literals, `==`/`<` across 60 typed values (260 random pairs), ordering and Unicode case, logic, property/index/filter, functions, interpolation, step `if:`, 40 run-time-risky steps, and operands with `hashFiles`.
- `xd-load1`: one workflow file for each of 147 load-risky cases (syntax, function case, templates with `}}`, depth).
- `findings/xd_gen2.py` (`xd-fuzz2`): 480 random fully-parenthesized expression trees (compare, `&&`/`||`/`!`, `contains`/`startsWith`/`endsWith`/`format`/`join`/`toJSON`, nesting up to 3 calls), plus 72 unparenthesized 3-operand compare chains.
- Each value is printed as `DIFF::<id>=<toJSON(expr)>`, with newlines shown as `\n`.
- Per-file helpers: `findings/xd_files.py` (lci `plan`/`run` per file, and GitHub conclusion plus markers per file) and `findings/xd_loadcmp.py`.
- Result: in about 1700 cases, the only diffs are the classes below and known issues. Matched classes are listed under "Checked and matching".

## 1. Comparison operators are right-associative and share one precedence level: `1 < 2 < 3` is false, `3 > 2 > 1` is true, `1 < 2 == true` is false

- OS: both
- Fixture: `xd-min-cmpchain` (also `xd-fuzz1` O047/O048/O051/O052; `xd-fuzz2` `u.yml`: 25 of 72 random chains differ)

```yaml
jobs:
  chain:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          LT: ${{ 1 < 2 < 3 }}
          GT: ${{ 3 > 2 > 1 }}
          EQ: ${{ 'a' == 'a' == true }}
          NE: ${{ 1 != 2 != 3 }}
          MIX: ${{ 1 < 2 == true }}
          PAREN: ${{ (1 < 2) < 3 }}
        run: |
          echo "DIFF::lt=$LT"
          echo "DIFF::gt=$GT"
          echo "DIFF::eq=$EQ"
          echo "DIFF::ne=$NE"
          echo "DIFF::mix=$MIX"
          echo "DIFF::paren=$PAREN"
      - name: if chain
        if: 3 > 2 > 1
        shell: bash
        run: echo "DIFF::if_3gt2gt1=ran"
```

- Steps: `python harness/difftest.py all xd-min-cmpchain`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737203252): `lt=true`, `gt=false`, `eq=true`, `ne=true`, `mix=true`, `paren=true`. The step `if: 3 > 2 > 1` is skipped. GitHub reads the operators left to right, and `<`/`>`/`<=`/`>=` bind tighter than `==`/`!=`. So `1 < 2 == true` is `(1 < 2) == true`.
- Actual (lci): `lt=false`, `gt=true`, `eq=false`, `ne=false`, `mix=false`, `paren=true`, and the `if: 3 > 2 > 1` step runs. lci reads `a op b op c` as `a op (b op c)`, for all six operators at one level: `1 < 2 < 3` = `1 < (2 < 3)` = `1 < true` = `1 < 1`.
- Two levels, not one: `xd-fuzz1` O045 `0 == 1 < 2` is `false` on GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/47734178989). With one left-associative level it would be `(0 == 1) < 2` = `true`. So a fix must use two levels, with relational operators over equality. lci gives `false` here only by chance (right-associative).
- More from the fuzz (`xd-fuzz2` run https://github.com/sankalphs/lci-difftest/actions/runs/47737198146): `0 > 'b' >= null` (GitHub true, lci false) and `false <= '1' > 1` (GitHub false, lci true). The 480 fully-parenthesized trees all match, so the cause is only the grouping.
- Likely cause: the parser is actionlint's `ExprParser.parseCompareBinOp` (`github.com/rhysd/actionlint@v1.7.7/expr_parser.go:259-290`). It parses the right operand with a recursive `parseCompareBinOp()`, so the six operators share one right-recursive level. act's interpreter (`internal/act/exprparser/interpreter.go:84` `Evaluate`, via `actionlint.NewExprParser`) evaluates that tree. `internal/expr/nullcmp.go:52` skips a compare whose operand holds another compare, so no rewrite corrects it. A fix needs a left-associative loop with two levels (relational over equality), as in the runner's parser. Upstream actionlint v1.7.12 (latest) and main still have the same recursive `parseCompareBinOp`, so a version bump does not fix it. The fix belongs in lci's parser or in a rewrite.
- Impact: a condition such as `if: steps.a.outputs.n < 10 == false` or `a == b == c` silently gives the other result. This affects `if:`, so steps and jobs run or skip differently.
- Duplicate check: searched "associative", "chained comparison", "1 < 2 < 3" on sankalphs/lci and Sathvikar01/lci, and "precedence" on Sathvikar01/lci: no match. Searched "comparison associativity", "operator precedence expression", "1 < 2 < 3" on nektos/act and rhysd/actionlint: no match.

## 2. An operand that contains the text `hashFiles` skips lci's GitHub-compat rewrites: act's own compare, coercion and `toJSON` are used (`'_' < 'a'`, `'.5' == 0.5`, `'(2)' == 2`, `1e+21`, array compare error)

- OS: both
- Fixture: `xd-min-hfoperand` (also `xd-fuzz1` K000/K001/K006/K010/K048/K058, R020/R021)

```yaml
jobs:
  hf:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          UNDERSCORE: ${{ (hashFiles('nope/**') || '_') < 'a' }}
          TEXT: ${{ 'hashfiles_' < 'hashfilesa' }}
          PLAIN: ${{ 'files_' < 'filesa' }}
          PAREN: ${{ (hashFiles('nope/**') || '(2)') == 2 }}
          HALF: ${{ (hashFiles('nope/**') || '.5') == 0.5 }}
          BIG: ${{ toJSON(hashFiles('nope/**') || 1e21) }}
        run: |
          echo "DIFF::underscore=$UNDERSCORE"
          echo "DIFF::text=$TEXT"
          echo "DIFF::plain=$PLAIN"
          echo "DIFF::paren=$PAREN"
          echo "DIFF::half=$HALF"
          echo "DIFF::big=$BIG"
      - id: arr
        continue-on-error: true
        shell: bash
        env:
          ARR: ${{ (hashFiles('nope/**') || fromJSON('[]')) == fromJSON('[]') }}
        run: echo "DIFF::arr=$ARR"
      - name: after
        if: always()
        shell: bash
        run: echo "DIFF::arr_outcome=${{ steps.arr.outcome }}"
```

- Steps: `python harness/difftest.py all xd-min-hfoperand`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737209673): `underscore=false`, `text=false`, `plain=false`, `paren=false`, `half=true`, `big=1E+21`, `arr=false`, `arr_outcome=success`. The job passes.
- Actual (lci): `underscore=true`, `text=true`, `plain=false` (same strings without the word "hashfiles" are right), `paren=true`, `half=false`, `big=1e+21`. The `arr` step fails with `step env ARR: expression "...": Compare not implemented for types: left: slice, right: slice`, and the job fails.
- More from `xd-fuzz1` (https://github.com/sankalphs/lci-difftest/actions/runs/47734178989): K048 `toJSON(hashFiles(..) || 1e21)` gives `1e+21`. R021 `(hashFiles(..) || fromJSON('{}')) < fromJSON('{}')` also fails in lci (run 47734179217), where GitHub gives `false`. K047, a key order case, belongs to finding 3: the same sort happens without hashFiles.
- Likely cause:
  - `internal/expr/rewrite.go:298` `skipEval` returns true for any part whose text contains "hashfiles", in any case and also inside a string literal. Then `nullCompares` (`internal/expr/nullcmp.go:100` `compareOperand`), `funcCalls`/`evalArg` (`rewrite.go:422`) and `wildcards` leave the expression to act.
  - act's `compareValues` (`internal/act/exprparser/interpreter.go:384-425`) compares strings with `strings.ToLower` and byte order, where GitHub uses OrdinalIgnoreCase, an upper-case compare (so `_` sorts after letters).
  - `coerceToNumber` (`interpreter.go:427-457`) evaluates the string as an expression. So `'(2)'` gives 2, `'.5'` fails and gives NaN, and a string such as `'github.run_attempt'` reads a context.
  - It returns an error for two arrays or two objects (`interpreter.go:422`).
  - act's `toJSON` writes Go's float form `1e+21`.
- Impact: `hashFiles(...)` is common in `if:`. A condition such as `hashFiles('x') == ''` is right, but any mixed-type or object operand beside it gets act's results. The text test also hits string literals that only contain the word (`TEXT` above). Not tested: a context value that holds the word. skipEval reads the source text, so a value probably does not trigger it.
- Duplicate check: searched "hashFiles operand", "skipEval" on both repos, "coerce" on sankalphs/lci, and "hashFiles compare" on both repos: no match. Sathvikar01#561 (closed) names `skipEval` only as one reason that `wildcards` stops; it is not about compares or coercion. Sathvikar01#345/#167 are hashFiles patterns. ADRs: 0088 covers hashFiles paths only; no ADR names skipEval.

## 3. (low, ADR 0117 limitation) A fromJSON object loses its JSON key order unless it is written directly as `toJSON(fromJSON(...))`: parentheses, `||`/`&&` and `.*` give sorted keys

- OS: both
- Fixture: `xd-min-jsonorder2` (also `xd-fuzz2` T218, `xd-fuzz1` P053/P068/K047)

```yaml
env:
  OBJ: '{"b":1,"a":2}'
jobs:
  jo:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          DIRECT: ${{ toJSON(fromJSON(env.OBJ)) }}
          PAREN: ${{ toJSON((fromJSON(env.OBJ))) }}
          OR: ${{ toJSON(false || fromJSON(env.OBJ)) }}
          AND: ${{ toJSON(true && fromJSON(env.OBJ)) }}
          STAR: ${{ join(fromJSON(env.OBJ).*, ',') }}
        run: |
          for k in DIRECT PAREN OR AND STAR; do echo "DIFF::$k=$(printf %s "${!k}" | tr -d '\n ')"; done
```

- Steps: `python harness/difftest.py all xd-min-jsonorder2`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737575723): `DIRECT`, `PAREN`, `OR` and `AND` are all `{"b":1,"a":2}`. `STAR` is `1,2`.
- Actual (lci): `DIRECT={"b":1,"a":2}` (right), but `PAREN`, `OR` and `AND` are `{"a":2,"b":1}`, and `STAR=2,1`. In `xd-fuzz1` (https://github.com/sankalphs/lci-difftest/actions/runs/47734179060), `fromJSON(env.DOC).obj.*` lists the values in byte order of the keys, where GitHub uses the JSON order.
- Design note: ADR 0117 (`docs/decisions/0117-parity-fixes-batch-8.md`, the #588 fix) says `toJSON(fromJSON(text))` keeps the order, and "Other ways to reach an object (a context that holds a decoded object) still sort." So the sort is a documented limitation. The ADR names only contexts, not parentheses, `||`/`&&` or `.*` on fromJSON data. This is low; the orchestrator can decide between a comment on #65 and no report.
- Likely cause: `internal/expr/rewrite.go:482` `orderedJSON` keeps the order (#588) only when the `toJSON` argument starts with the `fromJSON(` token. Any wrapper falls back to act's Go map. `wildcards` (`rewrite.go:1176-1180`, `filterStart`) walks the decoded map in sorted key order.
- Duplicate check: #65 covers `X.*` order for contexts (`needs.*` random; `inputs`/`env`/`matrix`/step outputs sorted). Its text says "a needs entry is not JSON data", which suggests that JSON data is handled. This shows that fromJSON data is sorted too. Suggest a comment on #65 for the `.*` part. Searched "key order fromJSON" on both repos: #80 (matrix job names), Sathvikar01#588 (closed, the fix above), #728, #585. None covers parentheses or `||`.

## 4. (low) An index after a parenthesized filter is applied to the whole array: `(X.*.name)[1]` gives `"y"`; GitHub applies it to each item and gives `[]`

- OS: both
- Fixture: `xd-min-parenfilter` (also `xd-fuzz1` P074/P075)

```yaml
env:
  DOC: '[{"name":"x"},{"name":"y"}]'
jobs:
  pf:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          PAREN: ${{ toJSON((fromJSON(env.DOC).*.name)[1]) }}
          PLAIN: ${{ toJSON(fromJSON(env.DOC).*.name[1]) }}
          VIA_JSON: ${{ toJSON(fromJSON(toJSON(fromJSON(env.DOC).*.name))[1]) }}
          COMMIT: ${{ toJSON((github.event.commits.*.id)[0]) == '[]' }}
        run: |
          echo "DIFF::paren=$(printf %s "$PAREN" | tr -d '\n ')"
          echo "DIFF::plain=$(printf %s "$PLAIN" | tr -d '\n ')"
          echo "DIFF::via_json=$VIA_JSON"
          echo "DIFF::commit_is_empty_array=$COMMIT"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737214812): `paren=[]`, `plain=[]`, `via_json="y"`, `commit_is_empty_array=true`. Parentheses do not end the filter. GitHub keeps the filtered array as a filter result, and `[1]` indexes each item, which is a string, so nothing remains.
- Actual (lci): `paren="y"` and `commit_is_empty_array=false`, because lci gives the first commit id. `plain` and `via_json` match.
- Likely cause: `internal/expr/rewrite.go:1172` `receiverStart`/`wildcards` stops at the `(`. act then indexes the array normally. GitHub's evaluator marks a filter result, and a later index or property applies per item, also through parentheses.
- Note: GitHub's result is surprising, and few workflows rely on it. Low priority. A user who writes `(github.event.commits.*.message)[0]` gets a value in lci and `[]` (empty in `if:`) on GitHub.
- Duplicate check: searched "filter index", "wildcard index" on both repos, and "parenthes filter" on Sathvikar01/lci. Close match: Sathvikar01#793 (closed), "An array index after `.*` indexes the full projection instead of each item". Its fix covers `X.*.name[1]` (`plain` matches), not the parenthesized form. So this is an incomplete fix of #793. #92 (`[*]`) is different.

## 5. (low) Expressions that GitHub's server parser accepts but the runner rejects make the whole workflow invalid in lci; GitHub fails only that step (`0x100000000`, trailing comma in a call)

- OS: both (Windows per-file `plan`. In WSL, the harness run `out/xd-min-rtparse/linux.json` shows `config.workflow_invalid` too)
- Fixture: `xd-min-rtparse` (two files; per-file compare with `findings/xd_files.py`. Also `xd-load1` L005, X083)

```yaml
name: trailcomma
on: push
jobs:
  good:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::trailcomma_good=ran"
  bad:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::trailcomma_before=ran"
      - env:
          V: ${{ format('{0}', 1,) }}
        run: echo "DIFF::trailcomma_v=$V"
  skipped:
    if: false
    runs-on: ubuntu-latest
    steps:
      - env:
          V: ${{ format('{0}', 1,) }}
        run: echo "DIFF::trailcomma_skipped=$V"
```

(`hexbig.yml` is the same with `${{ 0x100000000 }}`.)

- Steps: `python harness/difftest.py all xd-min-rtparse`, then `python findings/xd_files.py gh xd-min-rtparse` and `python findings/xd_files.py local xd-min-rtparse plan`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737220601 and https://github.com/sankalphs/lci-difftest/actions/runs/47737220572):
  - The workflow is valid. `good` passes, and `skipped` is skipped.
  - In `bad`, the first step passes. The env step fails at run time with "The template is not valid ... Unexpected symbol: ')'. Located at position 17 within expression: format('{0}', 1,)". For hexbig, the error is "Unexpected symbol: '0x100000000'".
- Actual (lci): exit 2, `config.workflow_invalid`. The messages are `trailcomma.yml:20: Failed to parse: unexpected token ")" while parsing variable access, function call, ...` and `hexbig.yml:20: Failed to parse: parsing invalid integer literal "0x100000000": strconv.ParseInt ... value out of range`. No job runs, including the `if: false` job and the independent `good` job, and with #49 the other workflows do not run either.
- Likely cause: `internal/workflow/load.go:381-392` (checked: it refuses on a "Failed to parse" or "Unrecognized named-value" message) parses every `${{ }}` at load and refuses the file on a parse error. GitHub's load-time check is more lenient in these two cases (hex overflow past 32 bits, trailing comma). The runner's parser rejects them only when the step is evaluated. Most other syntax errors are refused at load on both sides (`xd-load1`: 71 of 78 lci refusals are GitHub refusals too; the other 7 are this finding, #82, and X018, for which GitHub made no run).
- Duplicate check: #49 (one invalid file stops the run) is the blast radius, not this cause. #82 covers number literals that lci refuses and GitHub evaluates; here GitHub fails too, only later. #134 is size/depth limits. Searched "trailing comma", "hex overflow", "0x100000000" on both repos: only #81/Sathvikar01#921 (fromJSON trailing commas, a different place). Sathvikar01#442 (closed) fixed decimal literals above 2147483647, not hex. GitHub's runner rejects hex above 32 bits too, but only at run time.

## Known issues seen again (not reported)

- #82, number literals. GitHub evaluates `${{ Infinity }}`, `${{ NaN }}` and `${{ -Infinity }}` (prints `Infinity`, `NaN`, `-Infinity`; `xd-load1` X002/X003/X004, runs 47734281953, 47734281789, 47734283010), and lci refuses them at load (`Unrecognized named-value: 'infinity'`). Also `01.5`, GitHub `1.5` (X069). These are not in the #82 list: suggest a comment on #82.
- #81: `fromJSON('1,2')` (trailing data) fails in lci (F179); `toJSON(fromJSON('1e309'))`, GitHub `"Infinity"` (R033).
- #93: `toJSON` of U+0085 (H019).
- #207: `github.<unknown>` (also `github.event_name-x`, `github._a`, `github.a_b`, `job.steps`) is `""`, GitHub `null`.
- #134: 50 nested parentheses and 30 nested `!(` are refused by GitHub, run in lci (X087/X088).
- #34: `strategy.*` last value `max-parallel` 0 vs 1 (X103).
- Design: `hashFiles('.github/workflows/*.yml') != ''` is `false` on GitHub without checkout, `true` in lci (F186). The lci workspace is the repository (ADR 0040).

## Checked and matching (no finding)

- Literals: hex (up to `0xFFFFFFFF`), exponents, `1E3`, large/small numbers and G15 output, `-0.0`, `''` escapes, Unicode strings (hex bytes compared), `TOJSON`/`fromjson` function case, `Github.sha`/`GITHUB.event_name` context case.
- 260 random typed `==`/`!=`/`<`/`>`/`<=`/`>=` pairs, and about 190 hand-picked ones:
  - Unicode case: `ß`/`ẞ`, Kelvin sign, `ı`, `İ`, `ſ`, `µ`, `ς`, `ǅ`, Deseret.
  - UTF-16 vs code point order: `'😀' < 'ｚ'`, `'' < '😀'` all match.
  - Numeric strings, NaN strings, precision (`0.30000000000000004` vs `0.3`, `9007199254740993`), arrays/objects by reference, null vs `''`/0/false.
- Logic: `&&`/`||` operand values, `!` on every type, short-circuit of failing `fromJSON`/`format` on the dead side, deep chains.
- Properties: case-insensitive keys, `['a.b']`, `['']`, `['*']`, numeric/boolean/null/float/string indexes on arrays and objects, out-of-range and negative indexes, index on strings/null, nested `.*` filters (except findings 3 and 4), `steps.<id>` case.
- Functions: about 150 `contains`/`startsWith`/`endsWith`/`format`/`join`/`toJSON`/`fromJSON`/`hashFiles` cases, including big numbers in `DOCBIG` (`12345678901234567890`, `9223372036854775807`), format specifier errors, `{0:}`.
- 20 format/fromJSON error cases fail on both sides.
- Interpolation (`v-${{ x }}`) and whole-expression env values: numbers, null, arrays/objects.
- Step `if:`: status functions in compares, truthiness of every type, `${{ }}` in `if:`.
- Templates (`xd-load1` Y*): `}}`, `${{` and `{` inside strings, `$${{`, newlines/tabs inside `${{ }}`, adjacent expressions, `${ {`.
- 480 random fully-parenthesized expression trees (`xd-fuzz2` t1/t2): all match except T218 (finding 3).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xd-fuzz1 | diffs: findings 1-4, known #81/#93, design F186 | same |
| xd-load1 (147 files, per-file) | 129 of 147 same; diffs: finding 5, #82, #207, #134, #34 | not run per file (same loader) |
| xd-fuzz2 | diffs: finding 1 (u.yml), finding 3 (T218) | same |
| xd-min-cmpchain | diffs (finding 1) | diffs (finding 1) |
| xd-min-hfoperand | diffs (finding 2) | diffs (finding 2) |
| xd-min-parenfilter | diffs (finding 4) | diffs (finding 4) |
| xd-min-rtparse | lci refuses both files (finding 5) | lci refuses |
| xd-min-jsonorder | MATCH (both sides failed the step: an array in `env:`; fixture bug, renamed) | MATCH |
| xd-min-jsonorder2 | diffs (finding 3) | diffs (finding 3) |

GitHub runs:
- xd-fuzz1: fn 47734179073, lit 47734179036, logic 47734179004, ifs 47734178875, interp 47734179259, cmp 47734178931, ord 47734178989, prop 47734179060, risky 47734179217.
- xd-fuzz2: t1 47737198127, t2 47737198128, u 47737198146.
- xd-load1: per file in `out/xd-load1/files-gh.json`.
