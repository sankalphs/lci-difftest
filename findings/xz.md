# XZ: differential fuzz of expression builtin functions and value formatting

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04).

Method:
- `findings/xz_gen.py` writes `xz-fuzz1`: 8839 cases in 10 workflow files, ubuntu-latest only.
  - Typed values come from literals, `fromJSON`, `env`, `steps.*.outputs`, `matrix`, `needs`, `github.event`, `strategy`, `runner`, `job` and filters (`needs.*.result`, `steps.*.outcome`, `matrix.arr.*`).
  - They are crossed with `contains` (3705), `startsWith`/`endsWith` (2992), `join` with 19 separators (513), `format` (225 + 38 risky), `toJSON` (138), compares (1088), `fromJSON` (44), and key-set probes of every context.
- `findings/xz_gen2.py` writes `xz-sites1`/`xz-sites2` and `xz-server2`.
  - One `format()` of 12 results where act alone differs from GitHub. It is printed at runner sites: step env, `run:` text, job env, workflow env, `GITHUB_ENV`, step `if:`, `working-directory`, `timeout-minutes`, composite `with:`/default/env/`if:`/output, job outputs, reusable `with:`/job env/outputs.
  - The same results at server sites: job `if:`, job `name:`, `strategy.matrix`, job `continue-on-error`.
  - 39 step `if:` conditions with status functions (case, names in strings, status calls inside functions).
  - `fromJSON` depth, surrogates, Unicode whitespace, big numbers, duplicate keys.
- Each value prints as `DIFF::<id>=<toJSON(expr)>`.
- Windows: `findings/xk_tool.py local <fx> windows all` (per file, `--os-policy all`). WSL: `xk_tool.py wsl` and the harness. Compare: `xk_tool.py cmp`.
- `findings/xz_missing.py` lists cases without a marker after a local pre-pass. `findings/xz_search.py` runs duplicate searches with retries.
- Result: all runner-side function results from every value source match GitHub, except the classes below and known issues. The minimal fixtures have `ubuntu-latest` and `windows-latest` legs, so they are also the windows-latest check.

## 1. Object filters on `steps`/`needs` entries are left to act: `steps.*.outputs.*` and `needs.*.outputs.*` give objects (not values), `steps.<id>.*` gives the object, `needs.*.result[0]` indexes the array

- OS: both
- Fixture: `xz-min-ctxfilter` (also `xz-min-flatten`, `xz-fuzz1` T114/T115, `xz-sites2` N008/N009/N038/N039)

```yaml
jobs:
  p:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    outputs:
      a: ${{ steps.w.outputs.a }}
      b: ${{ steps.w.outputs.b }}
    steps:
      - id: w
        shell: bash
        run: printf 'a=1\nb=2\n' >> "$GITHUB_OUTPUT"
  q:
    needs: p
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: x
        shell: bash
        run: printf 'a=1\nb=2\n' >> "$GITHUB_OUTPUT"
      - id: y
        shell: bash
        run: printf 'c=3\n' >> "$GITHUB_OUTPUT"
      - shell: bash
        env:
          STEPS_FLAT: ${{ join(steps.*.outputs.*, ',') }}
          NEEDS_FLAT: ${{ join(needs.*.outputs.*, ',') }}
          STEPS_HAS: ${{ contains(steps.*.outputs.*, '3') }}
          STEP_STAR: ${{ toJSON(steps.y.*) }}
          NEED_STAR: ${{ toJSON(needs.p.*) }}
          NEEDS_IDX: ${{ toJSON(needs.*.result[0]) }}
          STEPS_IDX: ${{ toJSON(steps.*.outcome[0]) }}
          JSON_FLAT: ${{ join(fromJSON('[{"o":{"a":"1","b":"2"}},{"o":{"c":"3"}}]').*.o.*, ',') }}
        run: |
          for k in STEPS_FLAT NEEDS_FLAT STEPS_HAS STEP_STAR NEED_STAR NEEDS_IDX STEPS_IDX JSON_FLAT; do
            echo "DIFF::$k=$(printf %s "${!k}" | tr -d '\n ')"
          done
```

- Steps: `python harness/difftest.py all xz-min-ctxfilter`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47778116381), on both legs:
  - `STEPS_FLAT=1,2,3`, `NEEDS_FLAT=1,2`, `STEPS_HAS=true`;
  - `STEP_STAR=[{"c":"3"},"success","success"]` (the values of the step entry);
  - `NEED_STAR=["success",{"a":"1","b":"2"}]`;
  - `NEEDS_IDX=[]` and `STEPS_IDX=[]` (the index applies to each string item, so nothing remains);
  - `JSON_FLAT=1,2,3`.
- Actual (lci, Windows and WSL):
  - `STEPS_FLAT=Object,Object`, `NEEDS_FLAT=Object`, `STEPS_HAS=false`: the second `.*` is not applied, and the items stay objects;
  - `STEP_STAR={"outputs":{"c":"3"},"conclusion":"success","outcome":"success"}` and `NEED_STAR={"outputs":{...},"result":"success"}`: the object itself, not its values;
  - `NEEDS_IDX="success"` and `STEPS_IDX="success"`: the first item of the array.
  - `JSON_FLAT=1,2,3` is right: the same filters on JSON data work.
- Also seen: in the Windows pre-pass the two legs of `xz-min-flatten` gave `toJSON(steps.*.outputs)` in two different orders: `[{"c":"3"},{"a":"1","b":"2"}]` and `[{"a":"1","b":"2"},{"c":"3"}]`. So `steps.*` is random like `needs.*` (#65 names only `needs.*` as random).
- Likely cause: `internal/expr/rewrite.go:1388` `filterStart` (and `flattenItems`/`pickProperty`/`indexItems` after it) takes only `[]any`, `map[string]any`, `map[string]string` and scalars. A step entry or a needs entry is an act struct (`steps.<id>`, `needs.<id>`), so `filterStart` returns `ok=false`. `wildcards` (`rewrite.go:1157`) then leaves the filter to act, which does not flatten, returns the struct for `X.*`, and indexes the array.
- Impact: `contains(steps.*.outputs.*, 'x')` and `join(needs.*.outputs.*)` are natural ways to search all outputs. They silently give `false`/`Object` in lci. `needs.*.result[0]` gives a value where GitHub gives an empty array.
- Duplicate check: Sathvikar01#561 (closed) "filterStart skips map[string]string contexts" fixed env/vars/outputs maps, not the struct entries: this is an incomplete fix. #65 is only the order. #214 (XD finding 4) is an index after a parenthesized filter on JSON data, a different path. Searched "flatten", "needs.*.outputs", "object filter", "steps.*.outputs", "outputs.*" on both repos: no other match.

## 2. `fromJSON` accepts JSON nested deeper than 64 levels; GitHub fails with "The reader's MaxDepth of 64 has been exceeded" (false green)

- OS: both
- Fixture: `xz-min-jsondepth` (also `xz-sites1`/`xz-sites2` `json.yml`: arrays and objects at depth 65, 66, 100 and 1000)

```yaml
env:
  D64: '[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[1]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]'
  D65: '[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[1]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]'
jobs:
  depth:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - name: depth 64
        shell: bash
        env:
          V: ${{ toJSON(fromJSON(env.D64)) != '' }}
        run: echo "DIFF::depth64=$V"
      - name: depth 65
        id: d65
        continue-on-error: true
        shell: bash
        env:
          V: ${{ toJSON(fromJSON(env.D65)) != '' }}
        run: echo "DIFF::depth65=$V"
      - name: outcome
        if: always()
        shell: bash
        run: echo "DIFF::depth65_outcome=${{ steps.d65.outcome }}"
```

- Steps: `python harness/difftest.py all xz-min-jsondepth`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47778098052): depth 64 passes (`true`). The depth 65 step fails, `depth65_outcome=failure`, on both legs. Error (from `xz-sites2`, run https://github.com/sankalphs/lci-difftest/actions/runs/47777593972): `The template is not valid. .github/workflows/json.yml (Line: 117, Col: 26): The reader's MaxDepth of 64 has been exceeded. Path '[0][0]...'`. Objects (`{"a":{"a":...}}`) are refused at the same depth.
- Actual (lci): every depth passes (`depth65=true`, `depth65_outcome=success`), also 1000.
- Likely cause:
  - `internal/act/exprparser/functions.go:163-172` `fromJSON` calls `json.Unmarshal` with no depth limit.
  - `internal/expr/rewrite.go:711` `readJSON` (`orderedJSON`/`mergedJSON`) has no limit either.
  - The runner reads with Newtonsoft and `MaxDepth = 64`. The check needs a depth count: more than 64 nested arrays or objects is an error.
- Impact: low in practice. A workflow that builds deep JSON (for example a recursive config) passes locally and fails on GitHub.
- Duplicate check: searched "MaxDepth", "fromJSON depth", "nesting depth JSON" on both repos: no match. #134 is the expression depth/length limit, not JSON data. #81 is lenient JSON syntax (the other direction).

## 3. (low) `fromJSON` with an exact duplicate key and a case-variant key: `{"a":1,"A":2,"a":3}` gives `a=3`; GitHub gives 2

- OS: both
- Fixture: `xz-min-dupkeys` (also `xz-sites1`/`xz-sites2` `dup_three`, `dup2_*`)

```yaml
env:
  D1: '{"a":1,"A":2,"a":3}'
  D2: '{"A":1,"a":2,"A":3}'
  D3: '{"x":{"a":1,"A":2,"a":3}}'
jobs:
  dup:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          V1: ${{ fromJSON(env.D1).a }}
          V2: ${{ fromJSON(env.D2).a }}
          J1: ${{ toJSON(fromJSON(env.D1)) }}
          J2: ${{ toJSON(fromJSON(env.D2)) }}
          J3: ${{ toJSON(fromJSON(env.D3).x) }}
          SIMPLE: ${{ fromJSON('{"a":1,"A":2}').a }}
          EXACT: ${{ fromJSON('{"a":1,"a":2}').a }}
        run: |
          for k in V1 V2 J1 J2 J3 SIMPLE EXACT; do echo "DIFF::$k=$(printf %s "${!k}" | tr -d '\n ')"; done
```

- Steps: `python harness/difftest.py all xz-min-dupkeys`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47778124066): `V1=2`, `V2=2`, `J1={"a":2}`, `J2={"A":2}`, `J3={"a":2}`, `SIMPLE=2`, `EXACT=2`.
  - Newtonsoft first builds a JObject: an exact duplicate replaces the value at the first position, so the keys are `a=3`, then `A=2`.
  - The runner then merges keys that differ only in case, in that order, so the last case variant wins: `A=2`.
- Actual (lci): `V1=3`, `V2=3`, `J1={"a":3}`, `J2={"A":3}`, `J3={"a":3}`. `SIMPLE` and `EXACT` match.
- Likely cause: `internal/expr/rewrite.go:711-741` `readJSON` merges each key into the earlier entry in text order, so the last occurrence wins. A fix first applies exact duplicates in place, then the case merge.
- Duplicate check: the case merge is the fix of Sathvikar01#585 (closed); this is an incomplete fix. #229 is the server-side matrix rule (first wins), see finding 5. Searched "duplicate key", "case-dup" on both repos: no other match.

## 4. (low) `fromJSON` integers above the 64-bit range: GitHub truncates toward zero when it makes a double, lci rounds to nearest (`18446744073709551615` is `1.84467440737095E+19` on GitHub)

- OS: both
- Fixture: `xz-min-bigint` (also `xz-sites1`/`xz-sites2` `n_u64`, `big_*`)

```yaml
jobs:
  big:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          U64: ${{ fromJSON('18446744073709551615') }}
          U64_EQ: ${{ fromJSON('18446744073709551615') == 18446744073709551616 }}
          P63: ${{ fromJSON('9223372036854777855') == fromJSON('9223372036854775808') }}
          P63_LIT: ${{ fromJSON('9223372036854777855') == 9223372036854777856 }}
          NEG: ${{ fromJSON('-9223372036854777855') == -9223372036854777856 }}
          LONGMAX: ${{ fromJSON('9223372036854775807') == 9223372036854775807 }}
          LIT: ${{ 18446744073709551615 == 18446744073709551616 }}
          DEC: ${{ fromJSON('18446744073709551615.0') == 18446744073709551616 }}
        run: |
          for k in U64 U64_EQ P63 P63_LIT NEG LONGMAX LIT DEC; do echo "DIFF::$k=${!k}"; done
```

- Steps: `python harness/difftest.py all xz-min-bigint`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47778132294): `U64=1.84467440737095E+19`, `U64_EQ=false`, `P63=true`, `P63_LIT=false`, `NEG=false`, `LONGMAX=true`, `LIT=true`, `DEC=true`.
  - An integer above the `long` range becomes a BigInteger in Newtonsoft. Its conversion to double drops the low bits (truncation), so `9223372036854777855` becomes 2^63.
  - A decimal point (`DEC`) and expression literals (`LIT`) round to nearest.
- Actual (lci): `U64=1.84467440737096E+19`, `U64_EQ=true`, `P63=false`, `P63_LIT=true`, `NEG=true`. `LONGMAX`, `LIT` and `DEC` match.
- Likely cause: `internal/act/exprparser/functions.go:170` `json.Unmarshal` to float64 (round to nearest). `rewrite.go:544` `orderedNumbers` (`json.Number.Float64`) does the same. A fix truncates an integer token outside the int64/uint64 range toward zero, to 53 bits.
- Impact: very low (ids above 2^63 are rare). The printed value and equality differ.
- Duplicate check: searched "big integer", "truncat", "18446744073709551615" on both repos: no match. Sathvikar01#442/#733 are expression literals above int32; #82 is literal syntax. XD's `12345678901234567890` matched because both rules give the same G15 text there.

## 5. Expressions that GitHub evaluates on the server (job `if:`, job `name:`, `strategy.matrix`, job `continue-on-error`) follow the server's rules; lci uses the runner's rules everywhere (`toJSON` escapes `<`, `>`, `&` on GitHub)

- OS: both
- Fixture: `xz-min-servertojson` (also `xz-server2`: one job per expression with the server value `matrix.v`, the runner value in step env, and a job `if:`; `xz-sites2`: jobs `b`, `call`, `nm`, `mx`)

```yaml
jobs:
  m:
    name: m (${{ matrix.os }})
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        v: ["${{ toJSON('<&>') }}"]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          V: ${{ matrix.v }}
          R: ${{ toJSON('<&>') }}
        run: |
          echo "DIFF::matrix_v_${{ runner.os }}=$V"
          echo "DIFF::step_env_${{ runner.os }}=$R"
  ifjob:
    if: toJSON('<&>') == '"<&>"'
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::ifjob_${{ runner.os }}=ran"
  coe:
    continue-on-error: ${{ contains(toJSON('<'), 'u003c') }}
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: exit 1
  after:
    needs: coe
    if: always()
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::coe_result_${{ runner.os }}=${{ needs.coe.result }}"
  nm:
    name: n-${{ toJSON('<&>') }} (${{ matrix.os }})
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::nm_${{ runner.os }}=ran"
```

- Steps: `python harness/difftest.py all xz-min-servertojson`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47778106364), on both legs:
  - `matrix_v="<&>"`, but `step_env="<&>"` (the runner does not escape);
  - `ifjob` is skipped;
  - `coe` gets `continue-on-error: true`, so `coe_result=success` and the run passes;
  - the job name is `n-"<&>" (...)`.
- Actual (lci, Windows and WSL): `matrix_v="<&>"`, `ifjob` runs, `coe_result=failure` and the run fails (exit 1), and the job name is `n-"<&>" (...)`.
- More server-side differences from `xz-server2` (https://github.com/sankalphs/lci-difftest/actions/runs/47778139795). The server value is `matrix.v`; GitHub's runner value and lci (all sites) are the right-hand values:

| expression | GitHub server (matrix, job `if:`/name) | GitHub runner = lci |
|---|---|---|
| `toJSON(fromJSON('{"<":">"}'))`, `toJSON(fromJSON('["&"]'))` | `<`, `>`, `&` in keys and values | raw `<`, `>`, `&` |
| `format('{0:}', 1)` | error: the matrix job `s19` is not created, the run fails, the job `if:` `i19` is skipped | `1` |
| `contains('Σ', 'ς')` | `false` | `true` |
| `fromJSON('18446744073709551615') == 18446744073709551616` | `true` (rounds) | runner `false` (finding 4), lci `true` |
| `toJSON(fromJSON('"\u0085"'))` | raw U+0085 | runner `"\u0085"` (#93); lci raw |
| `fromJSON('{"A":1,"a":2}').A`, `fromJSON('{"a":1,"A":2,"a":3}').A` | `1` (first wins; #229 for matrix) | runner `2`; lci `2` / `3` |

  The other 22 expressions give the same value on both sides: number forms, `Object`, `join`, `'_' < 'a'`, trailing comma, `.*`, key order, U+2028, `'`, `\"/`.
- `xz-sites2` (https://github.com/sankalphs/lci-difftest/actions/runs/47777593890) shows the user-visible effect. A job `if:` and a called-workflow job `if:` that compare a `toJSON(...)` result with the runner text are skipped on GitHub and run in lci (jobs `b`, `call / cj`, `callout`).
- Likely cause: lci has one evaluator with the runner's rules. `internal/expr/rewrite.go:1089` `toJSONCall` sets `SetEscapeHTML(false)`, and the server paths use it too: `internal/planner/callif.go:20` `JobIf`/`plan.go:695` (job `if:`), `internal/planner/matrix.go:337` (matrix), `internal/runner/runner.go:622` (job name), `internal/runner/control.go:150` (job `continue-on-error`). A fix needs a server mode in `expr.Context` for these sites: HTML-escaping `toJSON`, first-wins case keys, `{0:}` refused, invariant lower-case compare in `contains`/`startsWith`/`endsWith`.
- Impact: `toJSON` in a job `if:` or `continue-on-error` gives the other result: a job runs or is skipped, or a run is red or green, differently. Job names that hold `toJSON` differ (job matching by name).
- Duplicate check: #229 covers only the case-duplicate keys in a fromJSON matrix (the same server rule; suggest that this finding names it as one part). Searched "u003c", "toJSON escape", "matrix toJSON escape", "job if toJSON", "server-side", "format specifier", "final sigma" on both repos: no match. #93 is the runner's U+0085 escape.

## Comments for existing issues

- **#81** (lenient `fromJSON`): GitHub's runner also accepts Unicode whitespace between tokens and raw control characters inside strings. lci fails each case with `Invalid JSON`. Runs https://github.com/sankalphs/lci-difftest/actions/runs/47776550384 and https://github.com/sankalphs/lci-difftest/actions/runs/47777593972 (`json.yml`).
  - Whitespace: `fromJSON(' 1')`, `'1　'`, `'\u000b1'`, `'\u000c1'`, and a NUL after the value all give `1`. A BOM (`'﻿1'`) fails on both sides.
  - Raw control characters: `fromJSON('"<TAB>"')` gives `"\t"`, a raw LF gives `"a\nb"`, a raw NUL gives `"a\u0000b"`.
  - `fromJSON(env.HX)` with `0x10` gives `16`; #81 already lists this.
- **#65** (`X.*` order): `steps.*` is random too. The two legs of `xz-min-flatten` in one Windows run gave `steps.*.outputs` in two orders. #65 names only `needs.*`.

## Ruled out / known (not reported)

- Push payload `github.event.repository` has only `full_name`, `name`, `default_branch`, `owner.login/name` in lci. `private`, `fork`, `topics` and `owner.type` are null, so `contains`/`format` on them differ (`xz-fuzz1` C2084, M044, P044, P066, Q003). This is design: ADR 0085 reads the repository from the API only with `--hosted` and a token (`internal/runner/event.go:40` `basePayload`).
- #65 / ADR 0117 order: `matrix.obj.*`, `toJSON(matrix)`, `toJSON(matrix.obj)`, `steps.o.outputs.*`, `needs.p.outputs.*` (declaration order on GitHub, sorted in lci); `fromJSON(...).*` (XD finding 3).
- #94/#207: `toJSON(github)`, `toJSON(job)`, `toJSON(job.*)` key sets. #34: `toJSON(strategy.*)` max-parallel. #33: `github.action` in a composite (`comp_env_i` vs `comp_env_c`).
- #81: `1e400`, `-1e400`, `[1e400]`, `{"a":1e400}` (`Infinity`), `0x10`.
- #212: `'_' < 'a' == false` parses right-associatively (a generator bug; fixed in round 2).
- `runner.os` differs on the Windows host under `--os-policy all` (expected).

## Checked and matching (no finding)

- `contains`/`startsWith`/`endsWith`: 62 primitive values from 10 sources × 47 needles, 13 arrays × 47, 20 objects/contexts × 9. Number-to-text (G15, `1.50` strings), booleans, null, `' 1 '`, `0x10` strings, case folding, collections as either argument, arrays from `needs.*`/`steps.*` (single level), `matrix.arr.*`.
- `join`: 27 first arguments (arrays from every source, strings, numbers, booleans, null, objects, contexts) × 19 separators (none, `''`, multi-char, numbers, booleans, null, arrays, objects, contexts, step outputs).
- `format`: every value as `{0}`, pairs `{1}|{0}`, templates from `env`/step outputs/matrix/fromJSON, non-string templates, 38 risky templates (`{0:x}`, `{0,5}`, `{0:}`, `{255}`, `{256}`, `{+0}`, `{00}`, unbalanced braces, unused failing args).
- `toJSON` of every value; number lists (`1e21`, `1e-7`, `5e-324`, big ints); escapes (`<>&'\/`, C1 controls, U+2028/2029, non-BMP, ESC); nested empty containers.
- `fromJSON` of every string-like source; failing `fromJSON` (15 risky); lone surrogates (`\ud800` equals `\udbff` and U+FFFD on both sides; halves of a pair do not match by `startsWith`); `-1e-400`; `1.0e0`; `0.1e1`; int64 min.
- Compares of every source value with 16 right-hand values (string/number coercion through step outputs, env, matrix and needs).
- Index and property: `matrix.arr[1.5]`, `['0']`, `[-1]`, key case, `steps.o.outputs.j[0]`, index by step output/matrix/env values.
- Runner sites (12 discriminators at 20 sites): all match.
- 39 status-function `if:` conditions after a failed step (`ALWAYS()`, `Failure()`, `'always()' != ''`, status calls inside `format`/`toJSON`/`join`/`fromJSON`, `job.status` case): all match.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xz-fuzz1 (8839 cases, xk_tool per file) | diffs: payload (design), #65/ADR 0117 order, #81, #94, finding 1 (T114/T115), runner.os | same without runner.os |
| xz-sites1 | diffs: finding 2, 3, 4, #81; sites job failed on GitHub (no checkout for the local action, fixture bug, fixed in sites2) | same |
| xz-sites2 | diffs: findings 1-5, #33, #34, #81, #94 | same |
| xz-server2 (31 server-side expressions) | not run (ubuntu-only, harness strict) | diffs: finding 5 |
| xz-min-flatten | (strict: legs skipped; xk_tool pre-pass shows the same values as linux) | diffs: finding 1 |
| xz-min-ctxfilter | diffs: finding 1 | diffs: finding 1 |
| xz-min-jsondepth | diffs: finding 2 | diffs: finding 2 |
| xz-min-dupkeys | diffs: finding 3 | diffs: finding 3 |
| xz-min-bigint | diffs: finding 4 | diffs: finding 4 |
| xz-min-servertojson | diffs: finding 5 | diffs: finding 5 |

GitHub runs:
- xz-fuzz1: contains 47776543740, starts 47776543632, format 47776543629, tojson 47776543721, probe 47776543781, fromjsonr 47776543604 (others in `out/xz-fuzz1/xk-gh.json`).
- xz-sites1: 47776550397, 47776550522, 47776550384. xz-sites2: json 47777593972, server 47777593980, serverif 47777594088, sites 47777593890.
- xz-server2: 47778139795. Minimal fixtures: as in each section.
