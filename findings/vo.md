# VO: generated expression cases in step env: (lci 5b2d0a9 vs GitHub)

Generators: `findings/vo_gen.py` (round 1, `vo_cases.json`), `findings/vo_gen2.py` (round 2, `vo_cases2.json`),
`findings/vo_gen3.py` (round 3, `vo_cases3.json`).
Local pre-run helper: `findings/vo_pre.py` (copy of yw_pre.py that keeps failed step errors).

## 1. A comparison inside an index or a `.*` receiver is decided by act's rules: `fromJSON('[10,20]')['_' < 'a' && 1.5 || 0.5]` is 20 (GitHub 10), and an `if:` gate on such an index skips the step

- OS: both (Windows and WSL Linux), lci 5b2d0a9.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48097912387 (`fixtures/vo-min-idxcmp`). Fuzz run:
  https://github.com/sankalphs/lci-difftest/actions/runs/48097494966 (`fixtures/vo-gen2`, 228 of 728 markers differ on each OS).
- Severity: medium. The value is wrong with no error. In `if:` it flips a gate (step skipped in lci, run on GitHub).

Minimal workflow (`fixtures/vo-min-idxcmp/.github/workflows/idx.yml`, one job, matrix ubuntu + windows):

```yaml
      - name: values
        env:
          A1: "=${{ '_' < 'a' }}"                                                  # control: false on both
          A2: "=${{ fromJSON('[10,20]')['_' < 'a' && 1.5 || 0.5] }}"
          A3: "=${{ fromJSON('[10,20]')['_' < 'a' && '1' || '0'] }}"
          A4: "=${{ fromJSON('{\"true\":\"T\",\"false\":\"F\"}')['_' < 'a'] }}"
          A5: "=${{ toJSON(('_' < 'a' && fromJSON('[{\"y\":1}]') || fromJSON('[{\"y\":2}]')).*.y) }}"
          A6: "=${{ fromJSON('[10,20]')[null != null && 1.5 || 0.5] }}"
          A7: "=${{ fromJSON('[10,20]')['+1' == 1 && 1.5 || 0.5] }}"
          A8: "=${{ fromJSON('[10,20]')['_' < 'a' && 1 || 0] }}"                 # control: integer index
          A9: "=${{ '+1' == 1 }}"                                                  # control: true on both
        run: for k in A1 A2 A3 A4 A5 A6 A7 A8 A9; do echo "DIFF::$k=[${!k}]"; done
      - name: gate
        if: fromJSON('[false,true]')['+1' == 1 && 1.5 || 0.5]
        run: echo "DIFF::gate=ran"
```

| marker | GitHub | lci |
|---|---|---|
| A1, A8, A9 (controls) | `=false`, `=10`, `=true` | same |
| A2 float index | `=10` | `=20` |
| A3 string index | `=10` | `=20` |
| A4 bool key into object | `=F` | `=T` |
| A5 `.*` receiver | `[2]` | `[1]` |
| A6 `null != null` | `=10` | `=20` |
| A7 `'+1' == 1` | `=20` | `=10` |
| gate step | runs | skipped (`skip:if-false`) |

Repro: `python harness/difftest.py all vo-min-idxcmp` (or put the workflow in any repo and run `lci run --json`).

Expected (GitHub): the comparison inside the brackets follows GitHub's compare rules, as it does outside the brackets (A1, A9).

Actual (lci): act's rules decide it: lower-case string order (`'_' < 'a'` true), a string operand evaluated as an
expression (`'+1' == 1` false, `'(1)' == 1` true), `null != null` true, and collection compares. In vo-gen2, every compare
where act differs from GitHub gave 13 wrong forms (the two collection compares 9 and 11): float index, `(b) && 1.5`, string index `'1'`/`'1.5'`, index
into `fromJSON(env.X)`, bool/number/`'1.5'` keys into objects, the index result inside `format()`, `== 20`, `contains()`,
and `.*` / `.*.y` / `join(X.*)` on a receiver chosen by `&&`/`||`. An integer index (A8) and a string key (`'a'`/`'b'`) match.

Likely cause: `internal/expr/expr.go` `evaluate`, rewrite order `wildcards`, `stringIndexes`, `arrayProperties`,
`funcCalls`, `floatIndexes`, `nullCompares`. `floatIndexes` (`internal/expr/rewrite.go:121`), `stringIndexes` (`:187`) and
`wildcards` evaluate the index or receiver with plain act (`eval`, not `sub`) and write the result into the source, so the
comparison is gone before `nullCompares` runs. An integer result is left in place (A8), so `nullCompares` still fixes it.

Duplicate check: not filed. Related: #467 (a comparison nested in a comparison operand), #213 (hashFiles text skips the
rewrites), Sathvikar01/lci#728 (closed: `floatIndexes` ran after `funcCalls`/`arrayProperties`; this is the same family:
rewrites that evaluate a part with plain act).

## 2. An index inside an index, or a `.*` receiver, that needs another lci rewrite is evaluated with plain act first: `fromJSON('[10,20]')[fromJSON('[0,1]')[1.5]]` is 10 (GitHub 20), `join(fromJSON('[[1,2],[3,4]]')[1.5].*, '-')` is '' (GitHub `3-4`)

- OS: both (Windows and WSL Linux), lci 5b2d0a9.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48098675742 (`fixtures/vo-min-nestidx`). Fuzz run:
  https://github.com/sankalphs/lci-difftest/actions/runs/48098349156 (`fixtures/vo-gen3`, 307 case markers: 107 differ on both OSes; 20 more were lost in lci chunk `c004` by #81 `fromJSON('1,')` and were rerun one per step in the local-only `fixtures/vo-gen3b`: 1 more finding-2 case, `toJSON(fromJSON('[[5],[6,7]]')[fromJSON(1)].*)`).
- Severity: medium. Wrong value with no error; in `if:` it flips a gate (step skipped in lci, run on GitHub).
- Same root cause as finding 1 (a rewrite evaluates a part with plain act, before the rewrites that part needs). The
  orchestrator may file 1 and 2 as one issue.

Minimal workflow (`fixtures/vo-min-nestidx/.github/workflows/nest.yml`, one job, matrix ubuntu + windows):

```yaml
      - name: values
        env:
          B1: "=${{ fromJSON('[0,1]')[1.5] }}"                                  # control: 1 on both
          B2: "=${{ fromJSON('[10,20]')[fromJSON('[0,1]')[1.5]] }}"
          B3: "=${{ fromJSON('[10,20]')[fromJSON('{\"1\":1}')[1]] }}"
          B4: "=${{ join(fromJSON('[[1,2],[3,4]]')[1.5], '-') }}"               # control: 3-4 on both
          B5: "=${{ join(fromJSON('[[1,2],[3,4]]')[1.5].*, '-') }}"
          B6: "=${{ join(fromJSON('[[1,2],[3,4]]')['1'].*, '-') }}"
          B7: "=${{ join(fromJSON('{\"1\":[3,4]}')[1].*, '-') }}"
          B8: "=${{ join(fromJSON('{\"a\":[1,2],\"A\":[3,4]}').a.*, '-') }}"
          B9: "=${{ join(fromJSON('{\"a\":[1,2],\"A\":[3,4]}').a, '-') }}"     # control: 3-4 on both
        run: for k in B1 B2 B3 B4 B5 B6 B7 B8 B9; do echo "DIFF::$k=[${!k}]"; done
      - name: gate
        if: contains(fromJSON('[[1,2],[3,4]]')[1.5].*, 3)
        run: echo "DIFF::gate=ran"
```

| marker | GitHub | lci |
|---|---|---|
| B1, B4, B9 (controls) | `=1`, `=3-4`, `=3-4` | same |
| B2 float index inside an index | `=20` | `=10` |
| B3 number key inside an index | `=20` | `=10` |
| B5 `X[1.5].*` | `=3-4` | `=` |
| B6 `X['1'].*` | `=3-4` | `=Array-Array` |
| B7 `obj[1].*` | `=3-4` | `=` |
| B8 case-variant key `.a.*` | `=3-4` | `=1-2` (random: see note) |
| gate step | runs | skipped (`skip:if-false`) |

Repro: `python harness/difftest.py all vo-min-nestidx`.

Actual (lci), from vo-gen3: an inner index that needs `floatIndexes`/`stringIndexes` (`[1.5]`, `[true]`, `['1']`,
`[env.E1]`, `[' 1 ']`, `['0x1']`, number or bool key into an object, `[0.5].a`, `[0][1.5]`) gives null to the outer
index, and the outer index becomes `[0]` (B2, B3; also `X[Y][Y]` and `== 20` forms). A `.*` receiver with such an index
gives `[]` (act null) or act's per-item property (`['1'].*` = `[[null,null],[null,null]]`). A receiver whose
`fromJSON` text needs `funcCalls` (case-variant keys B8, trailing comma `[...,]`, collection compares in `&&`/`||`) is read
by act: B8 takes act's `a`, and `fromJSON(format('[{0}]', toJSON(X))).*.*` keeps act's unflattened `[[3,4]]`.
B8 is not stable in lci: 20 copies of the B8 expression in one local Windows step gave `=1-2` 15 times and `=3-4` 5
times (`fixtures/vo-gen3b`, `findings/vo_pre_win3b.json`); in vo-gen3 `contains(... .a.*, 3)` was false on Linux and true
on Windows. act decodes the object into a Go map, so its pick between `a` and `A` follows map order. GitHub gave `3-4`.

Likely cause: `internal/expr/expr.go` `evaluate` rewrite order. `floatIndexes` scans brackets left to right and
evaluates the outer index with plain act (`internal/expr/rewrite.go:121`); act gives null for the inner float/bool/number
index, and `floatIndexes` maps null to index 0 (`:134`, the Sathvikar01/lci#791 rule). `wildcards` (`rewrite.go:1157`) runs first of all
rewrites and reads the receiver with plain `eval`, before `stringIndexes`, `funcCalls` and `floatIndexes`.

Duplicate check: not filed. Related, closed: Sathvikar01/lci#728 (`floatIndexes` after `funcCalls`/`arrayProperties`),
Sathvikar01/lci#561 (wildcards rewrite gaps), Sathvikar01/lci#585 (case-only duplicate keys). #313 is the exact-duplicate
key rule, not this order.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vo-gen1 (4431 cases: wrapped atoms, flat and wrapped compares, compares in calls, function compositions, operator text, index/property, spacing/case, precedence) | 1 diff: `toJSON(fromJSON(obj).*)` order (#65 / ADR 0117) | same |
| vo-gen2 (728 cases: 28 compares x 26 index/filter forms) | 228 diffs: finding 1 | 228 diffs: finding 1 |
| vo-min-idxcmp | diffs: finding 1 (A2-A7, gate) | same |
| vo-gen3 (307 cases: 21 inner indexes x 7 outer forms, 16 receivers x 10 forms; 3 whole-collection env steps) | 107 diffs: finding 2; chunk c004 (20 cases) lost to #81 `fromJSON('1,')` | 107 + 1 (B8-type random value): finding 2; same lost chunk |
| vo-gen3b (local-only, not published: the 20 lost cases one per step + 20 B8 copies; Windows lci vs vo-gen3 GitHub log) | 1 diff: finding 2; 7 `fromJSON('1,')` cases fail (#81); B8 random | not run |
| vo-min-nestidx | diffs: finding 2 (B2, B3, B5-B8, gate) | same |

GitHub runs: vo-gen1 https://github.com/sankalphs/lci-difftest/actions/runs/48096902436, vo-gen2 48097494966,
vo-min-idxcmp 48097912387, vo-gen3 48098349156, vo-min-nestidx 48098675742.

## Comment candidates

- **#81** (`fromJSON` strict): a top-level trailing comma, `fromJSON('1,')`, gives `1` on GitHub (vo-gen3 case `V85F19E9`,
  run https://github.com/sankalphs/lci-difftest/actions/runs/48098349156, both OSes); lci fails the step with
  `Invalid JSON: invalid character ',' after top-level value`. `fromJSONText` patches only a comma inside `[...]`/`{...}`.
  Close to the `fromJSON('1 2')` case already in #81.

## Notes

- With 150 steps, the harness step list for the GitHub job is partial (`None` conclusions, empty list on ubuntu): the GitHub
  API step list, not lci. All 4431 (vo-gen1) and 728 (vo-gen2) markers were in both GitHub job logs.
- A whole `env:` expression that gives an array or object fails the lci step: `step env X: an array or object is not a
  string; use toJSON`. GitHub fails these steps too (vo-gen3 `W.o=failure,failure,failure` on both): match. The
  generators put `=` before each `${{ }}`, so collections print as `Array`/`Object`.
- Status: 3 fuzz rounds + 2 minimal fixtures. Not done: compares or index rewrites inside the receiver of `floatIndexes`'
  `operandKind` (`(cmp && obj || arr)[1.5]`), `structTruthy` parts, and `envFix` (Linux computed env keys); they are the
  same plain-act pattern and likely give more cases of findings 1/2.

## Checked and matching

- vo-gen1 (4430 of 4431 markers match on both OSes): 17 wrappers (`(x)`, `!x`, `!!x`, `x || null`, `null || x`, `true && x`,
  `x && true`, `fromJSON(toJSON(x))`, `format('{0}', x)`, `join(x)`, `fromJSON(format('[{0}]', toJSON(x)))[0]`, object built
  by `format` then `.k` / `['K']`, `FROMJSON ( TOJSON ( x ) )`, `Format ( '{0}' , x )`, `((x))`) of 59 atoms (null, booleans,
  numbers incl. `0x10`, `1e3`, `2147483648`; strings `''`, `' 1 '`, `'0x10'`, `'1e3'`, `'Infinity'`, `'NaN'`, `'TRUE'`,
  `'01'`; env values; `fromJSON` scalars and collections); 500 flat and 800 wrapped compares; 300 compares inside
  `format`/`toJSON`/`contains`/`join` separators/`startsWith`/`!`/`&&`/`||`; 400 function compositions; 19 strings holding
  operator or function text in 15 positions (`env[...]`, object keys, `format` templates); 11 sources x 53 index/property
  forms (`['0']`, `[-1]`, `[1.5]`, `[true]`, `[null]`, `['a.b']`, `.*.y` on mixed arrays, `[1 == 1]`, `[format(...)]`,
  `[env.ESP]`, `.length`, `[2147483648]`); 34 spacing/name-case forms; 25 precedence forms.
- vo-gen2: compares that act and GitHub decide alike (`'0x10' == 16`, `' 1 ' == 1`, `'1e3' == 1000`, `'true' == true`,
  `'1 + 1' == 2`, `'!0' == true`, `'a' < 'B'`, `'abc' == 'ABC'`, `1 == 1`) in every form; every compare in `env[...]`,
  `github[...]`, `strategy[...]`, `matrix[...]`, struct truthiness forms, integer index and string-key forms.
- vo-gen3: every inner index alone and as `toJSON(...)` (except the nested `[[1.5]]` form); every receiver alone, with
  `join(R, '-')`, `toJSON(R)`, `contains(R, 3)`, `R[1]`, `R[0.5]`, `R['1']` (except receiver r15, which nests an index);
  `fromJSON(format('[{0},{1}]', 3, 4))` and `fromJSON(toJSON(...))` receivers in all forms; `fromJSON(1)` and
  `fromJSON('[0,1,]')[1]` as an index in every form except the `.*` form (vo-gen3b, local Windows vs the vo-gen3 GitHub log).

## Ruled out

- Brief items not generated again because earlier sweeps cover them (XZ, YW, WQ): `format()` with `{{`/`}}`/`{0:x}`/missing
  or extra args, `'abc'[0]` and other literal indexes (load error on both), `hashFiles` with no match, `NaN`/`1E400`
  via `fromJSON` (#81), `-0` (#60, #406), `" "` (#123), duplicate keys (#313), deep nesting (#312), big ints (#314).

- vo-gen1 `VC99D54C` `toJSON(fromJSON('{...}').*)`: value order (#65 / ADR 0117).
