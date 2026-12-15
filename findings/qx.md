# QX findings: matrix expansion rules and generated leg names

lci: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. `internal/planner`, `internal/expr` and
`internal/workflow/load.go` have no change from 138b83f2 to main e363bbc7, so every result below holds on e363bbc7.
5b2d0a9 (built in scratch) gives the same key-fold and name-cut results: no finding is "main only".

## 1. Matrix keys: lci matches keys with Unicode simple case folding (`ſ` = `s`, `ς` = `σ`, `İ` ≠ `i`); GitHub lower-cases them (`ſ` ≠ `s`, `ς` ≠ `σ`, `İ` = `i`)

- OS: both (Windows 138b83f2, WSL 138b83f2; 5b2d0a9 the same).
- GitHub's matrix dictionary compares keys after lower-casing. In GitHub runs: `K` (U+212A) = `k`, `ẞ` = `ß`,
  `Ω` (U+2126) = `ω`, `Å` (U+212B) = `å` and `İ` = `i` are one key; `ſ` and `s`, `ς` and `σ`, `ı` and `i` are
  different keys. lci uses `strings.EqualFold` (Unicode simple folding) for the axis keys and for include/exclude
  keys: it agrees for `K`, `ẞ`, `Ω`, `Å` and `ı`, but takes `ſ` = `s` and `ς` = `σ` as one key, and an include or
  exclude key `İ` as a key other than the axis `i`. (Two axis keys `i` and `İ` are refused on both sides: the
  generic YAML duplicate-key check at `internal/workflow/load.go:536` lower-cases, as GitHub does.)
- Expected (GitHub), minimal fixture `qx-min-keyfold`:
  - `axes.yml` `matrix: {s: [1], ſ: [2]}`: the file is valid, one leg `axes (1, 2)` with `{"s":1,"ſ":2}`.
    https://github.com/sankalphs/lci-difftest/actions/runs/49481735663
  - `inc.yml` job `incs` `{s: [1, 2], include: [{ſ: 1, z: a}]}`: `ſ` is a new key, so the entry goes into both legs
    (`{"s":1,"ſ":1,"z":"a"}`, `{"s":2,"ſ":1,"z":"a"}`). Job `inci` `{i: [1, 2], include: [{İ: 1, z: a}]}`: `İ` is
    the key `i`, so the entry goes only into leg `i: 1` (`{"i":1,"z":"a"}`, `{"i":2}`).
    https://github.com/sankalphs/lci-difftest/actions/runs/49481735546
  - `exi.yml` `{i: [1, 2], exclude: [{İ: 1}]}`: valid, one leg `exi (2)`.
    https://github.com/sankalphs/lci-difftest/actions/runs/49481735619
  - `exs.yml` `{s: [1, 2], exclude: [{ſ: 1}]}`: "workflow file issue", a failed run with no jobs (as for an
    exclude key that is not a matrix key). https://github.com/sankalphs/lci-difftest/actions/runs/49481733893
  - Same results for `σ`/`ς` (axis keys valid, include `ς` added to every leg) in the wider fixture `qx-fold`:
    `kf.yml` https://github.com/sankalphs/lci-difftest/actions/runs/49480588168, `inck.yml` job `ih`
    https://github.com/sankalphs/lci-difftest/actions/runs/49480588240. Refused on GitHub as duplicates (lci the
    same): `k`/`K`, `ß`/`ẞ`, `i`/`İ`, `ω`/`Ω`, `å`/`Å` (runs 49480573708, 49480575304, 49480578502, 49480584943,
    49480586329).
- Actual (lci, both OSes):
  - `axes.yml`: `config.workflow_invalid` ".github/workflows/axes.yml:7: strategy.matrix: 'ſ' is already defined"
    (`lci run`: the file is an invalid workflow, the run fails; false red). The same for `{σ: [1], ς: [2]}`.
  - `incs`: `{"s":1,"z":"a"}`, `{"s":2}` (merged into `s: 1` only). `inci`: `{"i":1,"z":"a","İ":1}`,
    `{"i":2,"z":"a","İ":1}` (added to both legs as a new key).
  - `exi.yml`: `config.expression_invalid` "job exi: matrix exclude key "İ" is not a matrix key" (false red).
  - `exs.yml`: runs one leg `exs (2)` green; GitHub refuses the file (false green).
- Repro: in a clone of `fx/qx-min-keyfold`, `lci run --json --no-cache --os-policy all --parallel 1` (or
  `lci plan --json`); keep one workflow file per run to see each verdict alone.
- Minimal fixture: `qx-min-keyfold`

  ```yaml
  on: push
  jobs:
    incs:
      runs-on: ubuntu-latest
      strategy:
        matrix: {s: [1, 2], include: [{ſ: 1, z: a}]}
      steps:
        - shell: bash
          env:
            M: ${{ toJSON(matrix) }}
          run: echo "DIFF::${{ github.job }}.${{ strategy.job-index }}=${{ strategy.job-total }}|$(printf '%s' "$M" | sed 's/^ *//' | tr -d '\n')"
  ```

- Likely cause: `internal/workflow/load.go:1257` (`strings.EqualFold` for the YAML duplicate-key check),
  `internal/planner/matrix.go:124` (the same for a matrix expression) and `internal/planner/matrix.go:46-56`
  `foldKey` (include/exclude key lookup and `combo.set`). GitHub's rule looks like an ordinal compare of the
  lower-cased keys (as #820 notes for the server property lookup), the rule that `load.go:536` already uses for
  YAML duplicate keys.
- Severity: low (needs one of these letters in a matrix key), but it turns valid files into invalid ones and back.
- Duplicates: #239 (closed: runner-side names, command names, stop tokens, OrdinalIgnoreCase) and #468 (closed:
  newer Unicode pairs) are other fields with other rules. #820 (open) is the server property lookup, #821 (open)
  server `==`. #229 (closed) is case-duplicate keys in a fromJSON matrix (ASCII). Nothing for matrix key folding.

## Fixtures

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| qx-fold (27 files, per-file lci runs) | matrix-key fold; #821, #226, #204 comment data; 52 legs match (see Checked) | same (plan of the 8 differing files only) | 49480588055 (ctl) and the run ids in the text; refused files: dc 49480583332, dd 49480576934, eb 49480580102, ec 49480581768, ka 49480573708, kc 49480575304, ke 49480578502, kg 49480584943, kh 49480586329 |
| qx-min-keyfold | matrix-key fold (4 of 4 files differ) | same | 49481735663, 49481735546, 49481735619, 49481733893 |
| qx-min-valfold | #821 comment (3 of 3 jobs differ) | same | 49481742590 |
| qx-min-nullpat | #226 comment (3 of 3 jobs differ) | same | 49481750168 |
| qx-min-namebytes | #204 comment (3 of 3 names differ) | same | 49481759200 |

## Comment candidates

- **#821** (checked on main 138b83f2): matrix `include`/`exclude` value matching has the same fold difference.
  GitHub's server matches matrix values with simple case folding: `exclude: [{v: K}]` (U+212A KELVIN SIGN) removes
  the leg `v: k`, `exclude: [{v: ſ}]` removes `v: s`, `include: [{v: K, z: m}]` merges into the leg `v: k`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49481742590, fixture `qx-min-valfold`). Also
  `exclude: [{v: ẞ}]` removes `ß`, `Å` (U+212B) removes `å`, `Ω` (U+2126) removes `ω`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49480588114, fixture `qx-fold` `vals.yml`). `ı`/`i` and
  `İ`/`i` do not match, `ς`/`σ` match (lci the same). lci (Windows and Linux) keeps every one of these legs, and the
  include adds a third leg `ink (K, m)`. Cause: `internal/expr/nullcmp.go:629` `MatrixEqual` calls
  `coerceTypes(l, r, false)` and `coerced.equal` uses `foldText` (the runner's ordinal fold), so a fix of #821 for
  server `==` must also reach `MatrixEqual`. Note: GitHub folds matrix keys in another way: it lower-cases keys, so
  `ſ` and `s` are two keys (an axis `{s: [1], ſ: [2]}` is valid) but match as values; keys and values need two
  rules.
- **#226** (checked on main 138b83f2): a `null` inside an object or array pattern also matches a missing key or a
  missing array item on GitHub. `{a: [{k: 1}, {j: 1}], exclude: [{a: {k: ~}}]}` removes the leg `{j: 1}`;
  `{a: [[1, 2], [1]], exclude: [{a: [1, ~]}]}` removes the leg `[1]`; `{a: [{k: 1}, {j: 1}], include: [{a: {k: ~},
  z: m}]}` merges `z: m` into the leg `{j: 1}` (2 legs)
  (https://github.com/sankalphs/lci-difftest/actions/runs/49481750168, fixture `qx-min-nullpat`). lci (Windows and
  Linux) keeps 2 legs for both excludes and makes a third leg `inc (m)` with `{"a":{"k":null},"z":"m"}` for the
  include. Cause: `internal/planner/matrix.go:321-353` `matches`: a pattern key that the value lacks (`!ok`) and an
  array shorter than the pattern (`len(vt) < len(pt)`) give false; GitHub compares the missing item as null.
  `{k: ''}` and `{k: 0}` against `{k: ~}` match on both. Not tested: patterns `''`, `0` or `false` against a
  missing key or item.
- **#204** (checked on main 138b83f2): GitHub's 100 limit for a text job name counts UTF-8 bytes, not characters. A
  name over 100 bytes is cut to the most whole characters that fit in 97 bytes, plus `...`. `name:` of 51 `é`
  (102 bytes) gives 48 `é` + `...` (99 bytes); a matrix leg `name:` of 49 `é` with `v: [x]` (`... (x)`, 102 bytes)
  gives the same 48 `é` + `...`; 99 `a` + U+1F600 (103 bytes) gives 97 `a` + `...`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49481759200, fixture `qx-min-namebytes`). In `qx-fold`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49480588170): 60 x U+1F600 gives 24 x U+1F600 + `...`;
  96 `a` + 3 x U+1F600 gives 96 `a` + `...`; 60 x `e`+U+0301 gives 32 pairs + `e` + `...`; a leg value of 50 x
  U+1F600 is cut inside the suffix. lci (Windows and Linux) counts runes (`internal/planner/matrix.go:710`
  `cutJobName`): none of the three minimal names is cut, and `a`x96 + 3 x U+1F600 becomes 96 `a` + U+1F600 + `...`.
  Effect: names with non-ASCII letters (accents, CJK, emoji) of 34-100 characters differ from GitHub's names (and
  from the names that required checks and `--job` see).

## Notes

- Placement: the value fold is put on open #821 because it has the same cause (`foldText`, the runner fold, in a
  server-side compare), although #821 names only `==`, `contains` and `<`. The #226 (null pattern against a missing
  key/item) and #204 (100 limit in UTF-8 bytes) items are rules that those issue texts do not name; they could also
  be new issues.
- Windows lci runs were outside the harness (per workflow file, `--os-policy all --parallel 1 --no-cache`, since the
  fixtures are ubuntu-only). The `qx-fold` WSL pass was `lci plan` for the 8 files with differences; the minimal
  fixtures ran with `lci run` in WSL.

- The harness keys GitHub jobs by display name, so two legs with the same name (`pf (1)`, `pg (1)`, `obj (1)`, and
  two names that GitHub cuts to the same text) show as one job in `gh.json`. Per-job logs in `out/<fx>/gh-<id>.log`
  have every marker; `gh run view --job <id> --log` returns the log of the first job with that name, so read them
  through the harness copy.
- `toJSON(matrix)` key order differs in many cases (lci sorts). That is ADR 0117 ("toJSON of a context still sorts
  its keys"); all comparisons above ignore key order.
- lci runs were per workflow file in scratch repos (plan and `run --json --no-cache --os-policy all --parallel 1`),
  because `lci plan` refuses the whole repository for one invalid file (ADR 0135) and several cases are invalid on
  one side.
- `qx-fold` `nd` (60 x U+1F600 + ` (x)`) was not seen in `gh.json` for the same name-collision reason; its job
  `152322809164` shows 24 x U+1F600 + `...`.

## Checked and matching

- Axis keys refused on both as duplicates: `k`/`K` (U+212A), `ß`/`ẞ`, `i`/`İ`, `ω`/`Ω` (U+2126), `å`/`Å`
  (U+212B); YAML include entry `{x: p, X: q}` and object value `{n: p, N: q}` ("already defined"). Accepted on both:
  `i`/`ı`.
- Include keys `K`, `ẞ`, `Ω`, `Å` merge into the axis `k`, `ß`, `ω`, `å`; `ı` is a new key on both. Exclude keys `K`
  and `ẞ` fold on both; `ı` refused on both.
- Value fold: `ı`/`i` and `İ`/`i` no match, `ς`/`σ` match, on both.
- Case-duplicate keys below the top of a fromJSON matrix (GitHub keeps the first): include entry
  `{"a":1,"x":"first","X":"second"}`, `{"x":"p","a":2,"X":"q"}`, exclude entry `{"a":1,"A":2}`, object values
  `{"n":"first","N":"second"}` as a vector item and from a vector expression: same legs, names and values.
- Key order through other expressions (`fromJSON(..) || fromJSON('{}')`, `false || fromJSON(..)`,
  `fromJSON(format(..))`, `fromJSON(..).inner`, `fromJSON(toJSON(fromJSON(..)))`, an object vector from
  `fromJSON(..) || 'x'`, include from fromJSON with nested objects): same leg names (`(1, 2)` in JSON order).
- Include keys in another case than the axis (`OS` axis, `os` include): spelling in `toJSON(matrix)`, name order
  (`sc (b, 1, 2)`), merge.
- Patterns: scalar `x` against object and string values, scalar `1` against `[1]` and `1`, `{k: ''}`/`{k: 0}`
  against `{k: ~}` (both excluded: job runs once with `matrix` null), object/array include patterns that match.
- Names: whitespace-only value `' '` (`na ( )`), NBSP value, NBSP-padded text name (trimmed), `${{ 'a' }}${{ 'b' }}`
  (`ab`, no suffix). (ASCII names over 100 characters: older waves, not run here.)

## Ruled out

- `toJSON(matrix)` key order: ADR 0117.
- `.inf`/`.nan` matrix values: not tested (a GitHub run with `.inf` hangs 45 minutes, see older findings).
