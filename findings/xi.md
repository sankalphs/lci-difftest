# XI: differential fuzz of `strategy.matrix` expansion

lci version: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., go1.27.4, windows/amd64, ldflags)`; WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2 (5b2d0a9df5d2..., go1.27.4, linux/amd64, buildinfo)`.

Method:
- `findings/xi_gen.py` (`xi-fuzz1`): 95 hand-listed "safe" cases, 25 jobs per file (`s00`-`s03.yml`), and 32 "risky" cases, one file each (`r00`-`r31.yml`). The cases cover axes of every type, duplicates, include, exclude, fromJSON, expressions, names and max-parallel.
- `findings/xi_gen2.py` (`xi-fuzz2`, seed 20261207): 150 random matrices (`q00`-`q05.yml`). Each has 1-3 keys in random YAML order, 0-2 excludes and 0-3 includes built from existing combos (same values plus a new key, one changed value, only new keys, a key an earlier include added, a subset). Also `x00.yml` (fail-fast with `max-parallel: 1` and a failing leg, `matrix.A` reads, a `max-parallel`/`fail-fast` expression) and `w00.yml` (windows-latest legs).
- Every leg prints `DIFF::<case>.<job-index>=<job-total>|<github.job>|<toJSON(matrix)>`, and in round 2 also `toJSON(strategy)`. `findings/xi_tool.py` compares legs by job-index: count, total, matrix value (key order ignored by ADR 0117, types kept), display name from the jobs API, and conclusion. lci runs once per workflow file (`--os-policy all`, so the Windows host runs the ubuntu-latest legs too), so that a refused file does not hide the others (#49). GitHub's error text for refused runs comes from the run page (`xi_tool.py errs`).
- `findings/xi_triage.py` filters known classes (#34 max-parallel 0; #38 and #80 object/array/empty values in names).
- `findings/xi_mins.py`: the `xi-min-mx-*` fixtures, one workflow file per job. All are ubuntu-latest legs, run by `xi_tool.py` on both hosts (the harness `all` uses `--os-policy strict`, and a second `--os-policy` is refused).
- Steps to reproduce any fixture: `python harness/difftest.py publish <fx>`, `python findings/xi_tool.py local <fx> windows`, `python findings/xi_tool.py wsl <fx>`, `python findings/xi_tool.py gh <fx>`, `python findings/xi_triage.py <fx> windows|linux`.
- Result: Windows and Linux lci give the same diffs in every fixture. About 340 cases and 1,000 GitHub legs. Besides the known issues, there are the 7 classes below.

## 1. Matrix include/exclude compare object and array values as patterns on GitHub (subset of object keys, case-insensitive keys, array prefix; `{}` and `[]` match all); lci needs equal values

- OS: both
- Fixture: `xi-min-mx-partial` (one file per job). Also `xi-fuzz1` c034, c038, c054, c058, c064, c070, c071.

`fixtures/xi-min-mx-partial/.github/workflows/exc_obj.yml`, as pushed. Every xi-min-mx-* file has this step. Only the job id and the `matrix:` line change.

```yaml
name: exc_obj
on: push
jobs:
  exc_obj:
    strategy:
      fail-fast: false
      matrix: {cfg: [{k: 1, j: 2}, {k: 2}], exclude: [{cfg: {k: 1}}]}
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          M: ${{ toJSON(matrix) }}
        run: |
          printf 'DIFF::%s=%s|%s|%s\n' "${{ github.job }}.${{ strategy.job-index }}" "${{ strategy.job-total }}" "${{ github.job }}" "$(printf '%s' "$M" | sed 's/^ *//' | tr -d '\r\n')"
```

Other files (the `matrix:` line):
```yaml
      matrix: {cfg: [{k: 1, j: 2}, {k: 2}], include: [{cfg: {k: 1}, extra: partial}]}   # inc_obj.yml
      matrix: {a: [[1, 2], [2], [3]], exclude: [{a: [1]}]}                             # exc_arr_prefix.yml
      matrix: {cfg: [{k: 1}, {k: 2}], v: [a, b], exclude: [{cfg: {}, v: a}]}           # exc_emptyobj.yml
      matrix: {cfg: [{k: x}, {k: y}], exclude: [{cfg: {K: x}}]}                         # exc_objcase.yml
```

- Expected (GitHub): an include or exclude value matches a matrix value when it is a pattern of it:

  | file | pattern | GitHub | lci | run |
  |---|---|---|---|---|
  | exc_obj | `{k: 1}` vs `{k: 1, j: 2}` | excluded (1 leg) | kept (2 legs) | https://github.com/sankalphs/lci-difftest/actions/runs/47740300580 |
  | inc_obj | include `{cfg: {k: 1}, extra}` | merged into `{k: 1, j: 2}` (2 legs) | new leg `{cfg: {k: 1}}` (3 legs) | https://github.com/sankalphs/lci-difftest/actions/runs/47740300548 |
  | exc_nested | `{k: {m: 1}}` vs `{k: {m: 1, n: 2}}` | excluded | kept | https://github.com/sankalphs/lci-difftest/actions/runs/47740300553 |
  | exc_objcase | `{K: x}` vs `{k: x}` | excluded | kept | https://github.com/sankalphs/lci-difftest/actions/runs/47740300579 |
  | exc_emptyobj | `{cfg: {}, v: a}` | removes every `v: a` leg | removes none | https://github.com/sankalphs/lci-difftest/actions/runs/47740300586 |
  | exc_arr_prefix | `[1]` vs `[1, 2]` | excluded (`[2]` stays) | kept | https://github.com/sankalphs/lci-difftest/actions/runs/47740300605 |
  | exc_arr_empty | `{a: [], v: a}` | removes every `v: a` leg | removes none | https://github.com/sankalphs/lci-difftest/actions/runs/47740300655 |
  | exc_arr_objs | `[{k: 1}]` vs `[{k: 1, j: 2}]` | excluded | kept | https://github.com/sankalphs/lci-difftest/actions/runs/47740300589 |
  | inc_arr_prefix | include `{a: [1], extra}` | merged into `[1, 2]` | new leg | https://github.com/sankalphs/lci-difftest/actions/runs/47740300720 |
  | exc_json | fromJSON matrix, `{k: 1}` | excluded | kept | https://github.com/sankalphs/lci-difftest/actions/runs/47740300610 |

  These match on both sides (GitHub does not match them either): `[2]` vs `[1, 2]` (exc_arr_elem, so element-wise by index, not "contains"), `[2, 1]` vs `[1, 2]` (exc_arr_order), `[1, 2]` vs `[1]` (exc_arr_longer), `{k: 1, x: 9}` vs `{k: 1}` (exc_super). So the rule is recursive. An object pattern matches when each of its keys (without case) matches the value's key. An array pattern matches when each of its elements matches the element at the same index. Not tested: whether scalars inside a pattern use the loose rule of #78 (case, number text).
- Actual (lci): `equal` uses `reflect.DeepEqual`. Excluded legs run, and include entries add new legs instead of extending legs (the new leg lacks the original's other keys, so a step that reads them gets ''). The job-total and the job-index of each later leg change too.
- Likely cause: `internal/planner/matrix.go:279` `equal` (called by `fits` at matrix.go:260 and `matchesAll` at matrix.go:269). A fix is a recursive pattern match: object keys by `foldKey`, arrays by index prefix, scalars as in #78.
- Duplicate check: searched "matrix object partial", "exclude object", "include object" on sankalphs/lci and Sathvikar01/lci. Nearest: #78 (scalar values: case and type), #38 (object values in names). Neither covers object/array matching. This could be added to #78, but it is its own rule (structure, not coercion).

## 2. An expression in a matrix sequence that gives an array is spliced into the sequence on GitHub; lci keeps it as one nested value, and refuses it in an include/exclude list (exit 2)

- OS: both
- Fixture: `xi-min-mx-splice` (one file per job). Also `xi-fuzz1` c082.

The files are as in finding 1 (same step), with these `matrix:` lines:

```yaml
      matrix: {a: [0, "${{ fromJSON('[1, 2]') }}", 3]}                                                    # axis_mid.yml
      matrix: {a: [x], include: ["${{ fromJSON('[{\"a\":\"x\",\"e\":1},{\"a\":\"y\",\"e\":2}]') }}"]}   # inc_list.yml
```

- Expected (GitHub):

  | file | matrix | GitHub | lci | run |
  |---|---|---|---|---|
  | axis_mid | `a: [0, ${{ fromJSON('[1, 2]') }}, 3]` | 4 legs: 0, 1, 2, 3 | 3 legs: 0, `[1,2]`, 3 | https://github.com/sankalphs/lci-difftest/actions/runs/47740311970 |
  | axis_one | `a: [${{ fromJSON('[1]') }}, x]` | `1`, `x` | `[1]`, `x` | https://github.com/sankalphs/lci-difftest/actions/runs/47740312013 |
  | axis_empty | `a: [${{ fromJSON('[]') }}, 5]` | 1 leg: `5` | 2 legs: `[]`, `5` | https://github.com/sankalphs/lci-difftest/actions/runs/47740312017 |
  | axis_nested | `a: [[${{ fromJSON('[1, 2]') }}, 9], [x]]` | `[1, 2, 9]` | `[[1, 2], 9]` | https://github.com/sankalphs/lci-difftest/actions/runs/47740312028 |
  | inc_value | `include: [{a: x, v: [${{ fromJSON('[1, 2]') }}]}]` | `v = [1, 2]` | `v = [[1, 2]]` | https://github.com/sankalphs/lci-difftest/actions/runs/47740311979 |
  | inc_list | `include: [${{ fromJSON('[{...},{...}]') }}]` | 2 legs: `(x)` with e=1, `(y, 2)` | exit 2: `matrix include entry is a list, want an object` | https://github.com/sankalphs/lci-difftest/actions/runs/47740311943 |
  | exc_list | `exclude: [${{ fromJSON('[{"a":"x"},{"a":"y"}]') }}]` | 1 leg: `z` | exit 2: `matrix exclude entry is a list, want an object` | https://github.com/sankalphs/lci-difftest/actions/runs/47740312089 |

  These match: an expression that gives an object (axis_obj) or a string `'[1,2]'` (axis_str) stays one element.
- Actual (lci): see the table. For inc_list and exc_list, lci refuses the workflow at load, so with #49 the whole `lci run` stops. GitHub runs it.
- Likely cause: `internal/planner/matrix.go:342-351` (`evalValue`, the `[]any` case) puts each element's result in place. GitHub's template reader inserts the items of an array that a sequence item's expression gives (it splices). `objectList` (matrix.go:314-319) then refuses a list entry. A fix splices the result in `evalValue` when a sequence element is an expression string that gives an array.
- Duplicate check: searched "matrix flatten", "matrix sequence expression array", "include entry list" on both repos: no match. #105 (expressions in matrix keys) is about keys, not values.

## 3. `Include` / `Exclude` / `INCLUDE` (not lowercase) are plain matrix vectors on GitHub; lci takes them as the include/exclude keywords (since Sathvikar01#637)

- OS: both
- Fixture: `xi-min-mx-keyword` (one file per job). Also `xi-fuzz1` r18 and c072 (fromJSON `"Include"`).

The files are as in finding 1 (same step). `yaml_Include.yml` has this `matrix:` line:

```yaml
      matrix: {v: [x], Include: [{v: y}]}
```

- Expected (GitHub):

  | file | GitHub | lci | run |
  |---|---|---|---|
  | yaml_Include `{v: [x], Include: [{v: y}]}` | 1 leg `yaml_Include (x, y)`, matrix `{"v":"x","Include":{"v":"y"}}` | 2 legs `(x)`, `(y)` | https://github.com/sankalphs/lci-difftest/actions/runs/47740305878 |
  | yaml_Exclude `{v: [x, y], Exclude: [{v: x}]}` | 2 legs `(x, x)`, `(y, x)`, each with key `Exclude` | 1 leg `(y)` | https://github.com/sankalphs/lci-difftest/actions/runs/47740305988 |
  | yaml_INCLUDE_only `{INCLUDE: [{v: y}, {v: z}]}` | 2 legs, matrix `{"INCLUDE":{"v":"y"}}` / `{"INCLUDE":{"v":"z"}}` | 2 legs, matrix `{"v":"y"}` / `{"v":"z"}` | https://github.com/sankalphs/lci-difftest/actions/runs/47740306048 |
  | json_Include `fromJSON('{"v":["x"],"Include":[{"v":"y"}]}')` | 1 leg `(x, y)` | 2 legs | https://github.com/sankalphs/lci-difftest/actions/runs/47740305831 |
  | json_EXCLUDE `fromJSON('{"v":["x","y"],"EXCLUDE":[{"v":"x"}]}')` | 2 legs | 1 leg | https://github.com/sankalphs/lci-difftest/actions/runs/47740305876 |
  | yaml_lower_include (control) | 2 legs | 2 legs (match) | https://github.com/sankalphs/lci-difftest/actions/runs/47740305914 |

  So only the lowercase `include`/`exclude` are keywords. The other key matching ignores case (`foldKey`, #340), but these two words do not.
- Actual (lci): see the table. A legitimate key such as `Exclude` or `Include` (or a matrix from JSON data with such a key) changes the legs, and job names, totals and values differ.
- Likely cause: `internal/workflow/load.go:669` (`switch strings.ToLower(name)`, "#637: include and exclude ignore case") and `internal/planner/matrix.go:80-91` (the same for a matrix expression). Both came from Sathvikar01#637 (closed). That issue cited only source code and gave no GitHub run. These runs show the reverse, so the fix should go back to an exact `include`/`exclude` match.
- Duplicate check: Sathvikar01#637 is the opposite claim (closed, fixed). No sankalphs/lci issue. Searched "matrix Include case", "Include Exclude keyword".

## 4. `exclude: [{}]` (YAML or fromJSON) makes lci skip the job as an empty matrix (green); GitHub refuses the workflow. fromJSON `include: [{}]` also passes in lci

- OS: both
- Fixture: `xi-min-mx-emptyfilter` (`exc_yaml.yml`, `exc_json.yml`, `inc_json.yml`, each with a planted `exit 1`). Also `xi-fuzz1` r26, r27, r24 (r23 is the YAML `include: [{}]` of #162).

`fixtures/xi-min-mx-emptyfilter/.github/workflows/exc_yaml.yml`, as pushed:

```yaml
name: exc_yaml
on: push
jobs:
  exc_yaml:
    strategy:
      matrix: {a: [x], exclude: [{}]}
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          M: ${{ toJSON(matrix) }}
        run: |
          echo "DIFF::exc_yaml_ran=$(printf '%s' "$M" | tr -d '\r\n ')"
          exit 1
```
`exc_json.yml` has `matrix: ${{ fromJSON('{"a":["x"],"exclude":[{}]}') }}`. `inc_json.yml` has `matrix: ${{ fromJSON('{"a":["x"],"include":[{}]}') }}`.

- Expected (GitHub, xi-min-mx-emptyfilter):
  - exc_yaml: "Invalid workflow file: .github/workflows/exc_yaml.yml (Line: 6, Col: 34): Matrix exclude filter must not be empty". No jobs. https://github.com/sankalphs/lci-difftest/actions/runs/47741307558
  - exc_json: "Error when evaluating 'strategy' for job 'exc_json'. (Line: 6, Col: 15): Matrix exclude filter must not be empty". https://github.com/sankalphs/lci-difftest/actions/runs/47741309300
  - inc_json: "Error when evaluating 'strategy' for job 'inc_json'. (Line: 6, Col: 15): Matrix include mapping does not contain any values". https://github.com/sankalphs/lci-difftest/actions/runs/47741309323
- Actual (lci, both hosts, xi-min-mx-emptyfilter): exc_yaml and exc_json exit 0. The job is `skipped` with `skip:empty-matrix`, so the planted `exit 1` never runs and the run is green. inc_json runs one leg `inc_json (x)` (matrix `{"a":"x"}`). It fails only from the planted `exit 1`.
- Expected (GitHub, xi-fuzz1, the same errors):
  - r26 `exclude: [{}]`: "Invalid workflow file: .github/workflows/r26.yml (Line: 7, Col: 34): Matrix exclude filter must not be empty". No jobs. https://github.com/sankalphs/lci-difftest/actions/runs/47739133535
  - r27 `fromJSON('{"a":[1],"exclude":[{}]}')`: "Error when evaluating 'strategy' for job 'r27'. (Line: 7, Col: 15): Matrix exclude filter must not be empty". https://github.com/sankalphs/lci-difftest/actions/runs/47739139293
  - r24 `fromJSON('{"a":[1],"include":[{}]}')`: "Error when evaluating 'strategy' for job 'r24'. (Line: 7, Col: 15): Matrix include mapping does not contain any values". https://github.com/sankalphs/lci-difftest/actions/runs/47739139717
- Actual (lci, xi-fuzz1): r26 and r27 exit 0, with the job `skipped` and `skip:empty-matrix`. r24 runs one leg `r24 (1)` (success).
- Likely cause: `internal/planner/matrix.go:269` `matchesAll` gives true for an empty pattern. Then `plan.go` skips the job (as in #79). `objectList` (matrix.go:298) does not check for empty entries for either list. The YAML `include: [{}]` is already in #162. A fix refuses an empty entry in both lists, for YAML and for expression results.
- Duplicate check: #162 covers YAML `include: [{}]` only. Suggest a comment on #162 for `exclude: [{}]` (YAML and fromJSON) and fromJSON `include: [{}]`. Searched "exclude filter empty": no match.

## 5. (low) The name of a leg that include adds: GitHub lists the entry's matrix-vector keys first (in entry order), then its other keys; lci uses the entry order

- OS: both
- Fixture: `xi-min-mx-incname` (n1-n9). Also 18 random cases in `xi-fuzz2` (q002, q006, q010, q016, q018, q027, q037, q047, q050, q056, q076, q103, q106, q123, q126, q127, q132, q145) and `xi-fuzz1` c050.

The files are as in finding 1 (same step). `n1.yml` has this `matrix:` line:

```yaml
      matrix: {b: [1], a: [2], include: [{z: 9, a: 5, b: 6}]}
```

- Expected (GitHub): `n1 (5, 6, 9)`, so `a`, `b` (vector keys, in entry order, not matrix order), then `z`. https://github.com/sankalphs/lci-difftest/actions/runs/47740319336. Also n5 `{a: [x], include: [{c: 1}, {c: 2, a: q}]}` gives `n5 (q, 2)` (https://github.com/sankalphs/lci-difftest/actions/runs/47740319332). n9 `{d: 4, c: 2, a: q}` gives `(q, 4, 2)`. A key that an earlier include added is not a vector key (n3/n5). An include-only matrix has no vector keys, so the entry order stays (n8, xi-fuzz1 c026: matches).
- Actual (lci): `n1 (9, 5, 6)`, `n5 (2, q)`, `n9 (4, 2, q)`: the plain entry order.
- Likely cause: `internal/planner/matrix.go:179-197` builds the new combo's `order` from `includeKeys[i]` (entry order). `legName` (matrix.go:442) prints `cb.order`. A fix puts the keys of `vals` first (entry order), then the others.
- Impact: display names only, but required status checks and `lci` job selection by name use them.
- Duplicate check: #80 is the fromJSON include order (sorted vs JSON order). This is the YAML include rule for a new combination. A comment on #80 would also fit.

## 6. (low) A fromJSON matrix with two keys that differ only in case: GitHub keeps the first value; lci keeps the last

- OS: both
- Fixture: `xi-min-mx-dupkey` (d1-d3). Also `xi-fuzz1` r07.
- Minimal: `matrix: ${{ fromJSON('{"a":[1],"A":[2]}') }}`.
- Expected (GitHub): 1 leg `d1 (1)`, matrix `{"a":1}`. d2 `{"A":[1],"a":[2]}` gives `{"A":1}`. d3 `{"a":[1],"b":[3],"A":[2]}` gives `(1, 3)`. Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47740330877, https://github.com/sankalphs/lci-difftest/actions/runs/47740330814, https://github.com/sankalphs/lci-difftest/actions/runs/47740330778
- Actual (lci): `d1 (2)` `{"a":2}`, `d2 (2)` `{"A":2}`, `d3 (2, 3)`.
- Control (xi-min-mx-emptyfilter `expr_dupkey.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/47741309552): in a plain expression, GitHub gives `toJSON(fromJSON('{"a":1,"A":2}'))` = `{"a":2}`. It also gives `fromJSON('{"Color":"red","color":"blue"}').Color` = `blue`. lci gives the same on both hosts. So Sathvikar01#585 (the later value wins and the first spelling stays) is right for expressions. Only the matrix differs: GitHub's strategy reader keeps the first value there.
- Likely cause: `internal/expr/rewrite.go:688` `mergedJSON` (#585) runs for the matrix expression too. Then `expandMatrixAt` (`internal/planner/matrix.go:71-120`) sees one key with the later value. A fix is matrix-only: in `expandMatrixAt`, keep the first value of a case-duplicate key (for example from `expr.ObjectKeys` order). The YAML form (`{os: [a], OS: [b]}`) is refused on both sides (match).
- Duplicate check: Sathvikar01#340 (YAML case duplicates, fixed), Sathvikar01#485 (duplicate keys first/last wins in YAML). No issue for fromJSON matrix values.

## 7. (low) `name: ${{ 'Lit' }}` (a name that is only one string literal) gets the matrix suffix on GitHub; lci gives no suffix

- OS: both
- Fixture: `xi-min-mx-namelit` (l1-l9). Also `xi-fuzz1` c088.
- Expected (GitHub): l1 `name: ${{ 'Lit' }}` with `a: [x, y]` gives `Lit (x)`, `Lit (y)`. https://github.com/sankalphs/lci-difftest/actions/runs/47740325237. Each of these gives no suffix on both sides (match): `A ${{ 'b' }}`, `${{ format('F{0}', 1) }}`, `${{ 1 }}`, `${{ github.event_name }}`, `${{ 'L' }}-${{ github.event_name }}`, `${{ true && 'T' }}`, `${{ toJSON('j') }}`.
- Actual (lci): `Lit` for both legs (two legs with the same name).
- Likely cause: `internal/planner/matrix.go:436` (`legName`: any `${{` means no suffix). GitHub folds a template that is a single string literal to a literal name first.
- Duplicate check: #204 (low name edge cases) has no matrix suffix case. Suggest a comment on #204.

## Known issues seen again (not new)

- #34 `strategy.max-parallel` 0 when not set: all 150 random cases (623 `toJSON(strategy)` diffs). GitHub gives the leg count.
- #38 object/array values in names: GitHub writes their scalars (`{"k":[1,{"z":null}]}` → `1`; `{}`, `[]`, `[[]]` → nothing; `[1,2]` → `1, 2`). xi-fuzz1 c007-c010, c033, c035-c037, c055-c057, c082; r29 `{a: [[]]}` → `r29`.
- #80 empty/null values in names (`c011 ()`, `c039 (, n)`); fromJSON include key order (c067).
- #79 exclude removes all: GitHub runs 1 leg with `matrix` null and `job-total` 1; lci skips (xi-fuzz1 r11 via fromJSON; xi-fuzz2 q009, q011, q060, q079, q121).
- #78 loose scalar matching: new data. `exclude: {a: false}` also removes `a: 0` (xi-fuzz2 q035, https://github.com/sankalphs/lci-difftest/actions/runs/47740014654: GitHub 5 legs, lci 6).
- #65 `matrix.*` order (x00 k01, k03).
- #204 names over 100 chars (c091).
- #162 YAML `include: [{}]` (r23).

## Checked and matching

- Product order (first key slowest), job-index/job-total, and duplicates (`[x, x, y]` gives 3 legs; `[1, "1", 1.0]` stays 3 legs with types kept). Number, bool, null, Unicode and punctuation values (`"a, b"`, `")"`), YAML 1.1 forms, odd key names (`node-version`, `a.b`, `"1"`), and keys `os` + `OsName`.
- Include: full match plus a new key, partial match, overwrite of an original value gives a new leg, no match, include-only, the GitHub docs example (fruit/animal/color/shape), a later include that overwrites or matches a key an earlier include added, a second include against an include-added combo (not merged), duplicate entries, null, and include key case (`{A: x}` merges into `a: x`).
- Exclude: partial, full, no match, exclude before include, null, overlapping, re-adding an excluded combo by include, and exclude key case.
- fromJSON matrices with include/exclude, key order, numbers, `${{ }}` text in data not evaluated again (#583), and axis/include/exclude from expressions.
- Expressions in values (`github.ref`, `${{ 3 }}` typed number, `${{ true }}`, `${{ null }}`, concatenation).
- Names: `name: Build` gives `Build (x, 1)`, `name: B-${{ matrix.a }}`, include-extended legs keep the original name.
- Refusals with the same verdict (lci exit 2, GitHub no jobs): empty vector (YAML, fromJSON, expression), fromJSON array/null/`{}`/scalar vector/`include: []`/include as object/include entry a number, exclude key not in matrix, `{os, OS}`, scalar vector, `include: []`, only `exclude`, a string include entry, `b: ${{ fromJSON('{"k":1}') }}`.
- Fail-fast with `max-parallel: 1` and a failing leg (default, true, false, and with an include-added leg): the same leg conclusions (later legs `cancelled`). `max-parallel: 300`, and `max-parallel`/`fail-fast` from expressions.
- windows-latest legs (`w00.yml`: os axis with include/exclude per os, `windows-2025`, a Windows path value): the same with `--os-policy all` on both hosts. With `--os-policy strict` on the Windows host, the windows legs keep the full-matrix job-index/job-total (1, 2 of 4).

## Fixtures run

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| xi-fuzz1 (127 cases, 36 files, 252 legs) | findings 3, 4, 6, 7 + known (#38, #79, #80, #162, #204); 1, 2 by c034/c082 | same | s00 https://github.com/sankalphs/lci-difftest/actions/runs/47739139363, s01 47739139380, s02 47739139294, s03 47739139624, r00-r31 (see out/xi-fuzz1/xi-gh.json) |
| xi-fuzz2 (150 random + x00 + w00) | finding 5 + known (#34, #38, #65, #78, #79, #80) | same | q00 https://github.com/sankalphs/lci-difftest/actions/runs/47740014759, q01 47740014654, q02 47740014703, q03 47740014591, q04 47740014641, q05 47740014604, x00 47740014695, w00 47740014686 |
| xi-min-mx-partial (14 files) | 10 diffs (finding 1), 4 match | same | listed in finding 1 |
| xi-min-mx-keyword (6 files) | 5 diffs (finding 3), control match | same | listed in finding 3 |
| xi-min-mx-splice (9 files) | 7 diffs (finding 2), 2 match | same | listed in finding 2 |
| xi-min-mx-incname (9 files) | 8 diffs (finding 5), n8 match | same | n1 https://github.com/sankalphs/lci-difftest/actions/runs/47740319336 |
| xi-min-mx-namelit (9 files) | 1 diff (finding 7), 8 match | same | l1 https://github.com/sankalphs/lci-difftest/actions/runs/47740325237 |
| xi-min-mx-dupkey (3 files) | 3 diffs (finding 6) | same | listed in finding 6 |
| xi-min-mx-emptyfilter (4 files) | 3 diffs (finding 4); expr_dupkey match | same | listed in findings 4 and 6 |

Tools: `findings/xi_gen.py`, `findings/xi_gen2.py`, `findings/xi_mins.py`, `findings/xi_tool.py`, `findings/xi_triage.py`.
