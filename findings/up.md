# UP: expression evaluation edge cases, round 2

lci build: installed `lci 0.0.0-dev+5b2d0a9` on Windows and WSL (Ubuntu-26.04). Some checks also on a
local build of main (named "main" below, Windows only) where 5b2d0a9 still refuses the form (#82, #128).
Drivers: `findings/up_gen.py` (fixtures), `findings/up_tool.py` (xk_tool per-file runs, one lci run at a
time, `--parallel 1`), `findings/up_ghload.py` (scrapes GitHub's "Invalid workflow file" errors).

## 1. (main only) Number literals GitHub refuses at load run in lci: `1e400`, `1e309` and octal above Int32 (`0o20000000000`, `0o37777777777`) (false green)

- OS: both (checked on Windows with a local build of main 4e2d132b; 5b2d0a9 refuses every `0o` literal
  and every overflow literal, #82, so it matches GitHub by accident).
- GitHub (load error, no job runs):
  - `${{ 1e400 }}`: https://github.com/sankalphs/lci-difftest/actions/runs/48238598320 "Unexpected symbol: '1e400'".
  - `${{ 0o37777777777 }}`: https://github.com/sankalphs/lci-difftest/actions/runs/48238593323 "Unexpected symbol: '0o37777777777'".
  - `${{ 0o20000000000 }}`: https://github.com/sankalphs/lci-difftest/actions/runs/48238595176.
  - Also `1e309` (up-load1 x046, https://github.com/sankalphs/lci-difftest/actions/runs/48237006714,
    "Unexpected symbol: '1e309'"), `1e309 > 1e308` (x050, run 48237069051), `-1e400` (x041, run
    48237015641), `-1e309 < 0` (m4, run 48238596866).
  - Control: `0o17777777777` (Int32 max) loads and prints 2147483647
    (https://github.com/sankalphs/lci-difftest/actions/runs/48238600263). A hex literal with the top bit set
    (`0x80000000`, `0xFFFFFFFF`) loads on GitHub and prints -2147483648 / -1 in a step; lci main matches that.
- lci main: the workflow loads and the step prints `Infinity` (`1e400`, `1e309`), `-1` (`0o37777777777`) and
  `-2147483648` (`0o20000000000`); `1e309 > 1e308` is `true`. The run is green. (`-1e400` and `-1e309` stay
  refused, as on GitHub.)
- Minimal fixture: `fixtures/up-min-lit` (one file per literal: m1 `1e400`, m2 `0o37777777777`,
  m3 `0o20000000000`, m4 `-1e309 < 0`, m5 `0o17777777777` control):

  ```yaml
  on: push
  jobs:
    c:
      runs-on: ubuntu-latest
      steps:
        - env:
            V: '${{ 1e400 }}'      # also 1e309, 0o37777777777, 0o20000000000
          run: echo "DIFF::m1=[$V]"
  ```
- Repro: `python findings/up_tool.py local up-min-lit winmain all` with `UP_LCI=<main lci.exe>`, then
  `python findings/up_tool.py cmp up-min-lit windows,winmain`.
- Likely cause: `internal/expr/syntax.go` `actNumber` (about line 377): a decimal token that `ParseFloat`
  refuses as out of range goes to `parseNumber`, and `math.IsInf(f, 1)` returns `"Infinity", true`
  (comment ".NET reads an overflow as Infinity"); GitHub's lexer refuses the token. For octal,
  `internal/expr/nullcmp.go:587` `parseNumber` reads `0o` with `ParseUint(..., 8, 32)` and wraps it to
  int32 (right for `0x`, wrong for `0o`: GitHub accepts only `0o` values up to Int32 max). The comment at
  `internal/expr/syntax.go:356` ("An overflow such as 1e400 is the named value Infinity") and the unit test
  `internal/expr/expr_test.go:440` (`"0o37777777777": -1.0`) and `:450` (`"1e400": math.Inf(1)`) encode
  the wrong rule. ADR 0024 says `1e400` is Infinity only for `fromJSON`, where it is right (#81).
- Severity: low (false green for an odd literal).
- Duplicates: none. #82 (number literal forms) is closed and lists other forms; #81 is `fromJSON('1e400')`
  (there `Infinity` is right).

## 2. (main only) `github['Event_Name']`: a bracket key of github with `_` in another case is null (event_name, ref_name, run_number, event_path, server_url)

- OS: both (main build on Windows; the code path is the same on Linux). 5b2d0a9 gives the values (matches
  GitHub). Regression of the #530 fix (c13312fd).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48238600431 (fixture up-min-ghidx):
  `github['Event_Name']`, `github['EVENT_NAME']`, `github[format('{0}', 'EVENT_NAME')]` are `push`;
  `github['Ref_Name'] == github.ref_name`, `github['RUN_NUMBER'] == github.run_number`,
  `github['Event_Path'] == github.event_path`, `github['Server_URL'] == github.server_url` are `true`;
  the gated step `if: github['Event_Name'] == 'push'` runs. Also up-val2 P005 (run 48237592665).
- lci main: the first three are empty (null), the compares are `false`, and the gated step is skipped.
  `github['event_name']` (exact case), `github.Event_Name` and keys without `_` (`github['SHA']`,
  `github['Workflow']`, `github['Event']`) still work.
- Minimal fixture: `fixtures/up-min-ghidx`:

  ```yaml
  on: push
  jobs:
    c:
      runs-on: ubuntu-latest
      steps:
        - env:
            V: "${{ github['Event_Name'] }}"
          run: echo "DIFF::g1=[$V]"
        - if: github['Event_Name'] == 'push'
          run: echo 'DIFF::gate=ran'
  ```
- Repro: `UP_LCI=<main lci.exe> python findings/up_tool.py local up-min-ghidx winmain all`, then
  `python findings/up_tool.py cmp up-min-ghidx windows,winmain`.
- Likely cause: c13312fd (`internal/expr/envcase.go` `githubWhole`/`githubIndexes`) now leaves
  `github['NAME']` to act, and act's `getPropertyValue` (`internal/act/exprparser/interpreter.go:305-315`)
  compares the json tag with `jsonName == property` (case-sensitive), then the Go field name with
  `ordinal.Equal`; `Event_Name` matches neither `event_name` nor `EventName`, so it returns nil (#207).
  The dot form works because the parser lower-cases the property name.
- Severity: medium-low (a step or job gate on `github['Event_Name']`-style access flips; plain dot access is
  fine).
- Duplicates: none found (`github['`, `bracket case`, `event_name case`). Close to #530 (the fix that
  introduced it).

## 3. Job `if:`/`name:`/`strategy.matrix` (server rules): hex literals and strings are unsigned and `-0.0` is 0 on GitHub; lci wraps to Int32 (`if: 0xFFFFFFFF > 0` skips the job)

- OS: both; 5b2d0a9 on Windows and WSL, and main 4e2d132b on Windows (same result).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48239155430 (fixture up-min-srvnum):
  - job name `A ${{ 0xFFFFFFFF }} ${{ 0x80000000 }} ${{ -0.0 }} ${{ toJSON(-0.0) }} ${{ format('{0}', 0xFFFFFFFE) }}`
    is `A 4294967295 2147483648 0 0 4294967294`;
  - job `b` (`if: 0xFFFFFFFF == -1`) is skipped; jobs `c` (`if: 0xFFFFFFFF > 0`) and `d`
    (`if: format('{0}', -0.0) == '0'`) run;
  - `strategy.matrix.n: ${{ fromJSON(format('[{0}]', 0xFFFFFFFF)) }}` gives the leg `f (4294967295)`;
  - the same expressions in a step `env:` (runner) print `-1 -2147483648 -0 -0 -2`: lci matches that.
  - Strings too (https://github.com/sankalphs/lci-difftest/actions/runs/48239455747, fixture
    up-min-srvnum2): in a job `if:` the server reads `'0xFFFFFFFF'` as 4294967295 and `'0x100000000'` as
    4294967296, and `'0o37777777777'` is not -1. `'0xFFFFFFFF' == -1` and `'0o37777777777' == -1` skip the job;
    `'0xFFFFFFFF' == 4294967295`, `'0x80000000' > 0`, `'0x100000000' == 4294967296` run it;
    `startsWith(format('{0}', -0.0), '-')` skips and `toJSON(-0.0) == '0'` runs. lci (5b2d0a9 and main)
    gives the opposite for all 7 jobs. The step copies of the same compares match the runner on GitHub and
    lci (`-0.0 == 0` is true everywhere).
- lci: job name `A -1 -2147483648 -0 -0 -2`; `b` runs, `c` and `d` are skipped (`skip:if-false`), leg
  `f (-1)`. Exit 0 on both sides, but other jobs ran.
- Minimal fixture: `fixtures/up-min-srvnum`:

  ```yaml
  on: push
  jobs:
    c:
      if: 0xFFFFFFFF > 0          # GitHub runs the job; lci skips it
      runs-on: ubuntu-latest
      steps:
        - run: echo 'DIFF::c=ran'
    b:
      if: 0xFFFFFFFF == -1        # GitHub skips; lci runs
      runs-on: ubuntu-latest
      steps:
        - run: echo 'DIFF::b=ran'
  ```
- Repro: `python harness/difftest.py all up-min-srvnum`.
- Likely cause: `internal/expr/syntax.go` `numberLiterals`/`actNumber` rewrite every hex literal with the
  runner's Int32 wrap (`float64(int32(uint32(u)))` in `parseNumber`, `nullcmp.go:593`, which also converts
  strings in compares) and `-0` to `-0.0`, also when `Context.Server` is set (planner job `if:`, job name, matrix: `internal/planner/callif.go:205`
  and the other `Server` users). ADR 0024 lists the server's differences (#315: `toJSON` escapes, `format`
  specifier, case folding, duplicate JSON keys, big JSON ints, U+0085) but not these two.
- Severity: medium (a job gate on a hex literal or on `-0` flips; rare in real workflows).
- Duplicates: #315 (server rules, closed; does not cover number literals), #406 (runner `-0`; the
  server prints `0`), #82. None covers this.

## Fixtures

"main" = local build of main 4e2d132b, Windows only.

| fixture | windows (5b2d0a9) | linux (5b2d0a9) | main |
|---|---|---|---|
| up-val1 | not compared (published only; its GitHub runs give the `0o37777777777` load error, run 48236993761) | - | - |
| up-val2 (336 cases, 6 files, per file) | #81 (C029, F033), #82 (nf.yml), #65 (P071), #207 (P075, P082) | same | finding 2 (P005); else MATCH |
| up-load1 (51 lexer files, per file) | #82 (`!+1`, `-0x0`), ADR 0024 (`-Infinity`), #207 (`github.True`); 42 refusals match | same | finding 1 (x040, x046, x049, x050) |
| up-site1 (harness `all`) | finding 3 (job name), #65 (job outputs key order) | same | same |
| up-fn1 (case(), hashFiles, per file) | #128 (case() refused) | same | MATCH (46 cases, 5 arity load errors: wording only) |
| up-hash1 (harness `all`, 18 hashFiles cases of up-fn1) | MATCH | MATCH | - |
| up-min-lit (per file) | MATCH (all refused) | not run | finding 1 |
| up-min-ghidx | MATCH | not run | finding 2 |
| up-min-srvnum (harness `all`) | finding 3 | finding 3 | finding 3 |
| up-min-srvnum2 (per file) | finding 3 (7 job gates), #81 (s07 `fromJSON('0xFFFFFFFF')`) | same | finding 3 |

## Comment candidates

- **#82** (closed): on 5b2d0a9 the bare literals `NaN` and `Infinity` are also refused at load in some
  positions (`toJSON(Infinity)`, `NaN == ''`: "Unrecognized named-value: 'infinity'"), and `!+1` too. Fixed
  on main by 169d1b6b (the schema check skips `Infinity`/`NaN`); main matches GitHub for all of up-val2.
  Only worth a note if #82 is reopened.
- **#530** (closed): its fix c13312fd causes finding 2.
- **#315** (closed, server rules): finding 3 could also be a comment there (number literals and hex strings
  are one more server rule), but #315 is closed and its fix lists the server rules; a new issue is clearer.

## Notes

- On 5b2d0a9 one invalid workflow file stops the whole run (#49, fixed after the build by ADR 0135), and
  5b2d0a9 refuses the number literals `NaN`, `Infinity`, `0o17`, `1e+3` at load (#82, fixed on main in
  169d1b6b). So the value fixtures run lci one workflow file at a time (`up_tool.py`).
- `up_tool.py` (xk_tool cmp) merges the markers of both matrix legs and compares jobs by first word, so
  it does not compare step or job names: names were compared with `difftest.py all` (up-site1,
  up-min-srvnum).
- `fixtures/up-load1` was regenerated after publishing (only the marker line changed: newlines in the
  value are removed); values are scalars, so the published branch and the folder give the same markers.
- The fixtures/up-val1 folder was removed (superseded by up-val2: its markers cut multi-line `toJSON`
  values to the first line); the branch fx/up-val1 stays for its GitHub runs.
- Memory: free commit memory stayed between 2.8 and 5.5 GB; no waits were needed. WSL ran normally.
- GitHub's load error texts: `findings/up_ghload.py <fixture>` scrapes the run page (the API has no field);
  some pages (x006, x017, x020, x050, z4, m4) gave no text to the scraper, but the runs failed at load.

## Checked and matching

- up-val2 (GitHub runs 48237592760 cmp, 48237592617 fn, 48237592665 prop, lit, log, nf; 5b2d0a9 on both
  hosts and main on Windows): 336 value cases, each raw and through `toJSON`:
  - literals `0x1F`, `0x1f`, `0x7FFFFFFF`, `0x80000000` (-2147483648), `0xFFFFFFFF` (-1), `0xabcdef`, `1e3`,
    `1E3`, `1e-3`, `1e308`, `1e15`, `1e16`, 2^53+1, 18-digit ints, int32 edges, `0.1`, `0.30000000000000004`,
    `1.0`, `100.0`, `-1e3`, `-0.0`, string `''` escapes, `'A'`, `'\n'`, `'ß'`;
  - compares: hex vs strings, `0xFFFFFFFF == -1`, 2^53+1 vs 2^53 (number and string), NaN (all operators,
    `fromJSON('NaN')`), `Infinity`, null/''/0/false, case order (`'abc' < 'ABD'`), Turkish i/ı/İ, `'ß'` vs
    `'SS'`, array/object identity, booleans vs `'1'`/`'true'`, `' 1 '`, `'01'`, `'-0'`, `'0x0'`;
  - `&&`/`||`/`!` with arrays, objects, NaN, hex zero, `-0.0`, `'0'`, `' '`;
  - `format` (`{{}}`, `{{{0}}}`, `{0}{0}`, missing `{1}`, `{ 0 }`, numbers, arrays, null, number template),
    `join` (null, string, nested arrays, objects, number/NaN/hex/array separators), `contains`/`startsWith`/
    `endsWith` with numbers, null, mixed arrays, NaN, Turkish/ß folding;
  - property access: `github['event']['head_commit']['id']`, `github['EVENT']...`, `commits[-1]`, index on
    null/string/array `.length`, keys with `-`, `.`, space, `''`, number/boolean/null/hex/`1e3`/NaN/Infinity
    indexes on objects and arrays, `.*` on objects of objects, `env['A-B']`, `env.A-B`, `env['A.B']`,
    `matrix['os-name']`, `matrix.os-name`, `steps.nope.*` chains, skipped step, a later step, output keys with
    `-` and other case, `steps.o.outputs.x[0]`, `strategy['fail-fast']`, `runner['OS']`, `job['status']`.

- up-site1 (GitHub runs 48237839437 names, 48237839349 coe, 48237839317 tmo, 48237839455 job; 5b2d0a9 both
  hosts, main Windows): 29 step names with typed results (hex, `0xFFFFFFFF`, `1e3`, 2^53+1, `-0.0`, arrays,
  objects, null, booleans, whole-expression names, `matrix.os-name`, `steps.nope`), 25 step `if:` forms
  (hex zero, `-0.0`, `'0'`, empty array/object, null, `${{ }}` forms, `'' || 0x0`), 19 `with:` values into
  a local composite (raw, `toJSON(inputs.v)`, and an input default with `${{ 0xFFFFFFFF }}|${{ 1e3 }}`),
  9 `working-directory` values (`31`, `1000`, `-1`, `0.1`, `9.00719925474099E+15`, `1E+21`, `-0`, `zz`, `1`),
  10 step `continue-on-error` values (`${{ 0x1 }}`, `${{ 1e0 }}`, `${{ 0xFFFFFFFF }}`, `fromJSON('true')`,
  `-0.0`, `1`, `0`, `1 == 1`, `fromJSON('1')`, `0x0`), 7 step `timeout-minutes` values: all match.
  Job outputs `${{ 0xFFFFFFFF }}`, `${{ 1e3 }}`, 2^53+1, `${{ -0.0 }}` (`-0` on both), `0x0 || null`
  (dropped on both), `1 == 1`: values match (key order: #65).
- up-fn1 on main (GitHub run 48238729844): `case()` with boolean, non-boolean (step fails on both),
  nested, lazy branches (`case(true, 'a', fromJSON('x'))` is `a` on both), `CASE`, null results;
  `hashFiles` with 0 matches, 1, 2, 5 patterns, order, duplicates, `!` patterns, `''`, upper case name,
  absolute workspace path, `./`, `sub/../` (error on both), `/a.txt` (`''` on both); arity errors of
  `case`/`hashFiles()` refuse the file on both (wording differs: "Missing parameters for hashFiles
  expected >= 1 got 0" vs GitHub "Too few parameters supplied: 'hashFiles'").
- up-hash1 (GitHub run 48240344595; 5b2d0a9 on both hosts, legs compared per OS): the 18 hashFiles cases of
  up-fn1 (K029-K046) match, also `hashFiles('A.TXT')` and `hashFiles('/a.txt')` on each OS.
- up-load1: 42 of the 43 lexer forms that GitHub refuses are refused by 5b2d0a9 too (the other is `-0x0`, #82) (keyword case `True`/`NULL`/
  `Null`/`nan`, `0X1F`, `0xG`, `1e`, `0b101`, `-0o17`, `1.2.3`, `0x`, `-NaN`, `'abc'[0]`, `- 1`, `1e+`,
  `00x1`, `0o8`, `0x1F.a`, `1e3.5`, `0x1F[0]`, `+0x1F`, `.e1`, `1..2`, `--1`, `1-1`, `1 1`, `NaN[0]`,
  `Infinity.x`, `0o`, `TRUE == true`); `env.NULL`, `fromJSON('[1]')[0x1F]`, `!-1`, `1e-400`,
  `1e-400 == -0.0` load and match.

## Ruled out

- up-val2 on 5b2d0a9 (both hosts): `fromJSON('NaN') != fromJSON('NaN')` (C029) and
  `join(fromJSON('[NaN,Infinity]'))` (F033) fail the step: #81 (fromJSON NaN/Infinity; fixed on main).
  `nf.yml` (literals `NaN`, `Infinity`, `0o17`, `0o777`, `0o0`, `2.5E+2`) refused at load: #82.
- `steps.*.outcome` order (P071): lci sorts by step id, GitHub keeps step order: #65.
- `steps.o.nope`, `github.nope`, `github.True` give `""` in 5b2d0a9 (GitHub null): #207 (fixed on main).
- `github.event.head_commit.author.*`: author values are the scratch commit identity; the extra `""`
  (username) in lci is #207 style (GitHub has no username key for an unknown e-mail).
- up-load1: `-Infinity` and `- Infinity`: lci refuses `-Infinity` (ADR 0024 documents it); `!+1` refused
  on 5b2d0a9 (#82, `+1`); `-0x0` accepted on 5b2d0a9 (#82, `-0x10`).
