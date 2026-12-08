# VP: expression rewrite paths VO did not test (lci 5b2d0a9 vs GitHub)

Generators: `findings/vp_gen1.py` (round 1, `vp_cases1.json`, fixture `vp-gen1b`), `findings/vp_min.py` (the three
minimal fixtures), compare tool `findings/vp_cmp.py <fixture> <cases.json>` (run with `PYTHONIOENCODING=utf-8`).
Area: parts that one lci rewrite evaluates with plain act (`operandKind` receivers in `floatIndexes`/`stringIndexes`,
the `wildcards` chain index, `nullCompares` operands, `structTruthy` chains, `envFix` indexes, `funcCalls` arguments,
parts that hold a lazy `format()` error), each holding a construct that needs another lci rewrite.
All three findings: the code is the same on main (`internal/expr/rewrite.go`, `expr.go` rewrite order unchanged), except
the compare form of finding 2 (see there).

## 1. The receiver of an index is typed by plain act: `('_' < 'a' && fromJSON('{"1":"o"}') || fromJSON('[3,4]'))[1]` is `Array` (GitHub 4)

- OS: both (Windows and WSL Linux), lci 5b2d0a9.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48102836103 (`fixtures/vp-min-opkind2`); first run without the composite: https://github.com/sankalphs/lci-difftest/actions/runs/48102433388.
  Fuzz run: https://github.com/sankalphs/lci-difftest/actions/runs/48101840402 (`fixtures/vp-gen1b`).
- Severity: medium. Wrong value with no error; a plain integer index, which no rewrite needs, also breaks. In `if:` and job
  `if:` it flips the gate (step and job skipped in lci, run on GitHub).

Minimal workflow (`fixtures/vp-min-opkind2/.github/workflows/vp.yml`, one job, matrix ubuntu + windows; the fixture also
has the same cases in `with:` of a local composite action and in the action's own `env:`/`if:`):

```yaml
env:
  E1: "1"
jobs:
  vp:
    steps:
      - name: values
        env:
          K0: "=${{ fromJSON('[3,4]')[1] }}"                                                 # control: 4 on both
          KC: "=${{ '_' < 'a' }}"                                                             # control: false on both
          K1: "=${{ ('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1] }}"
          K2: "=${{ ('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))['1'] }}"
          K3: "=${{ ('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[env.E1] }}"
          K4: "=${{ ('_' < 'a' && fromJSON('{\"true\":\"o\"}') || fromJSON('[3,4]'))[true] }}"
          K5: "=${{ ('+1' == 1 && fromJSON('{\"1.5\":\"o\"}') || fromJSON('[3,4]'))[1.5] }}"
          K6: "=${{ (null != null && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1] }}"
        run: for k in K0 KC K1 K2 K3 K4 K5 K6; do echo "DIFF::$k=[${!k}]"; done
      - name: gate g1
        if: ('_' < 'a' && fromJSON('{"1":"o"}') || fromJSON('[3,4]'))[1] == 4
        run: echo "DIFF::if.g1=ran"
  if-j1:
    if: ('_' < 'a' && fromJSON('{"1":"o"}') || fromJSON('[3,4]'))[1] == 4
    steps:
      - run: echo "DIFF::job.j1=ran"
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| K0, KC (controls) | `=4`, `=false` | same |
| K1 `[1]`, K2 `['1']`, K3 `[env.E1]`, K4 `[true]`, K6 `[1]` | `=4` | `=Array` |
| K5 `[1.5]` (object on GitHub) | `=o` | `=` |
| step `if:` g1, g2; job `if:` j1 | run | skipped |
| composite `with:` WK1-WK6, action `env:` A1 | as K1-K6 (`=4`, `=o`) | as K1-K6 (`=Array`, `=`) |
| action step `if:` (same gate) | runs | skipped |

Repro: `python harness/difftest.py all vp-min-opkind2`.

Expected (GitHub): the receiver is the array `[3,4]` (`'_' < 'a'` is false, `'+1' == 1` true, `null != null` false), so
`[1]`, `['1']`, `[env.E1]` and `[true]` give 4, and `[1.5]` on the object gives `o`.

Actual (lci): `floatIndexes` and `stringIndexes` call `operandKind` (`internal/expr/rewrite.go:210`), which evaluates the
receiver with plain act (`eval`). act decides the comparison by its own rules (lower-case order, string operand evaluated
as an expression, `null != null` true), so the receiver looks like the object: `floatIndexes` writes `[1]` as `['1']`
(the object rule, `:129`); `nullCompares` then fixes the comparison and act reads `['1']` of the array (a property of each
item: `Array`). For K5 the receiver looks like an array, and `[1.5]` becomes `[1]` on the object (null).
The same happens when the receiver holds another construct that only a later rewrite fixes (vp-gen1b, all on both OSes):
- a `job` / `steps.<id>` object (act takes it as false, see finding 3): `(steps.st && fromJSON('{"1":"o"}') || fromJSON('[10,20]'))[env.E1]`
  is `` (GitHub `o`), `(job && fromJSON('[10,20]') || fromJSON('{"1":"o"}'))[env.E1]` is `Array` (GitHub 20);
- an index in the receiver that needs a rewrite (`operandKind` gets act's null and skips the receiver):
  `fromJSON('[[1,2],[3,4]]')[1.5][env.E1]` is `Array` (GitHub 4), also with `[true]` and `fromJSON('[[1,2],[3,4],]')[1]`;
  `fromJSON('[{"1":"o"},[10,20]]')[fromJSON('[0,1]')['1']][env.E1]` is `Array` (GitHub 20), also with inner
  `[env.E1]`, case-variant key `.a`, `[0,1,]` and `["0","1",]` (8 cases). Inner indexes that act reads as null and
  `floatIndexes` maps to 0 (`[1.5]`, `[true]`, `{"1":1}[1]`) give item 0 instead: that is #523 (see Comment candidates).

vp-gen1b counts (forms `(x && obj || arr)[i]` and `(x && arr || obj)[i]`, `i` in `[1.5]`, `[true]`, `[null]`, `[env.E1]`; x
in 9 compares/function bools and 5 struct forms, 6 forms x 14 inners): 53 of 84 cases differ on each OS; every compare where act differs from GitHub and every
`job`/`steps.<id>` form. With a plain receiver the same indexes match.

Duplicate check: not filed. Same family as #522 (a comparison inside the index, or a `.*` receiver) and #523 (a nested
index), but here the part is the receiver of an index, and the wrong kind breaks an index that needs no rewrite at all
(`[1]`). The orchestrator may file it as a comment on #522 instead. Related, closed: Sathvikar01/lci#728, Sathvikar01/lci#792.

## 2. A `format()` that GitHub never evaluates turns off lci's index rewrites around it: `fromJSON('[10,20]')[true || format('{', 1)]` is empty (GitHub 20)

- OS: both (Windows and WSL Linux), lci 5b2d0a9.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48102851081 (`fixtures/vp-min-lazy2`); first run: https://github.com/sankalphs/lci-difftest/actions/runs/48102445517.
  Fuzz run: https://github.com/sankalphs/lci-difftest/actions/runs/48101840402 (`vp-gen1b` group `L`, 13 of 32 cases differ).
- Severity: low to medium. Needs a bad `format()` template (`{`, `{0:x}`, `{1}` with one argument) in a branch that is not
  evaluated. Wrong value with no error; flips `if:` gates.

Minimal workflow (`fixtures/vp-min-lazy2/.github/workflows/vp.yml`):

```yaml
      - name: values
        env:
          L0: "=${{ fromJSON('[10,20]')[true || false] }}"                                  # control: 20 on both
          L1: "=${{ fromJSON('[10,20]')[true || format('{', 1)] }}"
          L2: "=${{ fromJSON('[10,20]')[(true || format('{', 1)) && 1.5] }}"
          L3: "=${{ fromJSON('{\"1.5\":\"o\"}')[(true || format('{', 1)) && 1.5] }}"
          L4: "=${{ fromJSON('[10,20]')[(true || format('{0:x}', 1)) && 1.5] }}"
          L5: "=${{ ((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]'))[true][0] }}"
          L6: "=${{ ((true || format('{', 1)) && 'a') > '_' }}"
          L7: "=${{ ((true || false) && 'a') > '_' }}"                                     # control: false on both
        run: for k in L0 L1 L2 L3 L4 L5 L6 L7; do echo "DIFF::$k=[${!k}]"; done
      - name: gate g1
        if: fromJSON('[false,true]')[true || format('{', 1)]
        run: echo "DIFF::if.g1=ran"
  if-j1:
    if: fromJSON('[false,true]')[true || format('{', 1)]
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| L0, L7 (controls) | `=20`, `=false` | same |
| L1, L2, L4 | `=20` | `=` |
| L3 | `=o` | `=` |
| L5 | `=3` | `=` |
| L6 | `=false` | `=true` |
| step `if:` g1, g2; job `if:` j1 | run | skipped |
| composite `with:` WL1-WL6, action `env:` A1 (= L1) | as L1-L6 | as L1-L6 |
| action step `if:` (= g1) | runs | skipped |

Repro: `python harness/difftest.py all vp-min-lazy2`.

Expected (GitHub): `format('{', 1)` is in a branch that `||`/`&&` does not evaluate, so it is no error and has no effect;
the index is `true` (item 1) or `1.5` (item 1, or key `1.5` of an object).

Actual (lci): `funcCalls` writes a bad `format()` as `lazyError` (`internal/expr/rewrite.go:392`), the text
`hashFiles('<lci:lazy-error>', '...')`, so that it fails only when evaluated (Sathvikar01/lci#444). The rewrites after
`funcCalls` skip every part that contains `hashFiles` (`skipEval`, `:298`): `floatIndexes` leaves the index (act reads a
bool or float index as null, so the result is empty), `operandKind` gives Invalid (L5), and on
5b2d0a9 `nullCompares` skips the operand (L6: act's lower-case order). The user wrote no `hashFiles`.
Still on main: yes for the index forms (main `skipEval` still matches a `hashFiles(` call, and `lazyError` writes one);
the compare form L6 is likely fixed on main (main `compareOperand` evaluates `hashFiles` operands, the #213 fix).

Duplicate check: not filed. Related, closed: #213 (a `hashFiles` text the user wrote skips the rewrites; here the text
comes from lci itself), Sathvikar01/lci#444 (lazy format errors; its fix added `lazyError`).

## 3. `job` and `steps.<id>` are still falsy where a rewrite reads them before `structTruthy`: `fromJSON('[10,20]')[!!steps.st]` is 10 (GitHub 20)

- OS: both (Windows and WSL Linux), lci 5b2d0a9. Still on main: yes (same rewrite order).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48102861942 (`fixtures/vp-min-struct2`); first run: https://github.com/sankalphs/lci-difftest/actions/runs/48102455567.
  Fuzz run: https://github.com/sankalphs/lci-difftest/actions/runs/48101840402 (`vp-gen1b` groups `B.*.t1-t5`, `T`).
- Severity: medium. Wrong value with no error; flips step and job `if:` gates (job `if:` with `needs.<id>`).

Minimal workflow (`fixtures/vp-min-struct2/.github/workflows/vp.yml`; step `st` is a run step with an id):

```yaml
      - name: values
        env:
          S0: "=${{ steps.st && 'Y' || 'N' }}"                                              # control: Y on both
          S1: "=${{ fromJSON('[10,20]')[!!steps.st] }}"
          S2: "=${{ fromJSON('[10,20]')[!steps.st] }}"
          S3: "=${{ (steps.st && 'a') == 'A' }}"
          S4: "=${{ (job && '+1') == 1 }}"
          S5: "=${{ (job && fromJSON('[10,20]') || fromJSON('{\"1\":\"o\"}'))[env.E1] }}"
          S6: "=${{ toJSON((job && fromJSON('[[1,2]]') || fromJSON('[[3,4]]')).*) }}"
          S9: "=${{ toJSON(fromJSON('[[10,20],[30,40]]').*[steps.st && 1 || 0]) }}"
        run: for k in S0 S1 S2 S3 S4 S5 S6 S9; do echo "DIFF::$k=[${!k}]"; done
      - name: gate g1
        if: fromJSON('[false,true]')[!!steps.st]
        run: echo "DIFF::if.g1=ran"
      - name: gate g3
        if: (job && 'a') == 'A'
        run: echo "DIFF::if.g3=ran"
  if-j1:
    needs: up
    if: fromJSON('[false,true]')[!!needs.up]
```

| marker | GitHub | lci (both OSes) |
|---|---|---|
| S0 (control) | `=Y` | same |
| S1 / S2 | `=20` / `=10` | `=10` / `=20` |
| S3, S4 | `=true` | `=false` |
| S5 | `=20` | `=Array` |
| S6 | `[[1,2]]` | `[[3,4]]` |
| S9 | `[20,40]` | `[10,30]` |
| step `if:` g1, g3; job `if:` j1 | run | skipped |
| composite `with:` WS1-WS6, WS9 | as S1-S6, S9 | as S1-S6, S9 |
| action `env:` `fromJSON('[10,20]')[!!job]`, `(job) && 'Y' || 'N'`, action `if:` | `=20`, `=Y`, runs | same (match) |

Repro: `python harness/difftest.py all vp-min-struct2`.

Expected (GitHub): every object is truthy (the Sathvikar01/lci#701 rule that lci already has for a plain
`steps.st && ...`, S0).

Actual (lci): `structTruthy` (`internal/expr/rewrite.go:1518`) wraps a struct context in `fromJSON(toJSON(...))`, but it
runs last in `rewrite` (`internal/expr/expr.go:250`). The passes before it evaluate their part with plain act, where a
struct is false: `floatIndexes` (index `!!steps.st`, S1/S2), `stringIndexes`/`operandKind` (receiver, S5), `wildcards`
(receiver S6, chain index S9) and `nullCompares` (operands S3/S4), and they write act's result into the source.
Inside a composite action, `job` matches (A1/A2): there `jobWhole` replaces `job` with a fromJSON literal first.

Duplicate check: not filed. Related, closed: Sathvikar01/lci#701 (the struct-truthiness fix this extends). Same family
as #522 (a part evaluated with plain act before the rewrite it needs), with a context object instead of a comparison:
the orchestrator may file it as a comment on #522.

## 4. (low) `structTruthy` does not wrap a context in parentheses with a property after it: `(steps).st && 'Y' || 'N'` and `(steps)['st'] && 'Y' || 'N'` are `N` (GitHub `Y`)

- OS: both (Windows and WSL Linux), lci 5b2d0a9. Still on main: yes (same matcher).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48102861942 (`fixtures/vp-min-struct2`, markers S7, S8,
  WS7, WS8); fuzz run https://github.com/sankalphs/lci-difftest/actions/runs/48101840402 (`vp-gen1b` T.00, T.04).
- Severity: low. Only the value of `&&`/`||` differs; a bare gate `if: (steps).st && true` and job `if: (needs).up && true`
  run on both (lci's final truthiness takes the struct as true).

Minimal workflow (same fixture as finding 3):

```yaml
        env:
          S0: "=${{ steps.st && 'Y' || 'N' }}"          # control: Y on both
          S7: "=${{ (steps).st && 'Y' || 'N' }}"        # GitHub Y, lci N
          S8: "=${{ (steps)['st'] && 'Y' || 'N' }}"     # GitHub Y, lci N
```

Matching shapes (vp-gen1b): `(steps.st) && ...`, `(job) && ...`, `!(job)`, `steps['st'] && ...`, `(true && steps.st)`.

Actual (lci): `structTruthy` starts a chain only at an identifier (`internal/expr/rewrite.go:1529`) and `chainEnd` stops at
the `)`, so in `(steps).st` the chain is `steps` (a map, not wrapped) and `.st` after the paren is never wrapped; act
takes the struct `steps.st` as false.

Duplicate check: not filed. Related, closed: Sathvikar01/lci#701. Not part of #522/#523 (no rewrite order involved).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vp-gen1 (first try) | GitHub and lci both refuse the workflow: env keys `EC` and `ec` in one mapping (`'ec' is already defined`): match | same |
| vp-gen1b (558 cases: 14 bool-slot forms x 14 inners, 9 number-slot x 8, 7 string-slot x 7, 12 collection-slot x 10, 32 lazy-format, 43 struct shapes, 21 case-variant env, 39 controls) | 182 diffs: findings 1-3, comment candidates, #522/#523 references | 180 diffs (E.07 and B8-type random value match) |
| vp-min-opkind (no checkout: composite fails on GitHub) | finding 1 in env, step if, job if | same |
| vp-min-lazy (no checkout) | finding 2 in env, step if, job if | same |
| vp-min-struct (no checkout) | finding 3 in env, step if, job if | same |
| vp-min-opkind2 | finding 1: K1-K6, WK1-WK6, act.A1, if.g1, if.g2, act.if, job.j1; controls match | same |
| vp-min-lazy2 | finding 2: L1-L6, WL1-WL6, act.A1, if.g1, if.g2, act.if, job.j1; controls match | same |
| vp-min-struct2 | finding 3: S1-S9, WS1-WS9, if.g1, if.g3, job.j1; action `job` cases and controls match | same |

GitHub runs: vp-gen1 https://github.com/sankalphs/lci-difftest/actions/runs/48101595842 (startup failure, as lci),
vp-gen1b 48101840402, vp-min-opkind 48102433388, vp-min-lazy 48102445517, vp-min-struct 48102455567, vp-min-opkind2 48102836103, vp-min-lazy2 48102851081, vp-min-struct2 48102861942.

## Comment candidates

- **#522** (comparison inside an index): also in the index that follows a `.*` filter. `wildcards` evaluates that index
  with plain act (`internal/expr/rewrite.go:1210`): `toJSON(fromJSON('[[10,20],[30,40]]').*['_' < 'a' && 1 || 0])` is
  `[20,40]` (GitHub `[10,30]`); also `&& 1.5 || 0.5`, every compare where act differs (b1-b4, b8, b9 of vp-gen1b) and
  funcCalls bools: `.*[startsWith(fromJSON('[1]'), 'arr') && 1 || 0]` `[20,40]` (GitHub `[10,30]`),
  `.*[contains('Σ', 'ς') && 1 || 0]` `[10,30]` (GitHub `[20,40]`). Run https://github.com/sankalphs/lci-difftest/actions/runs/48101840402, both OSes.
- **#523** (index that needs another rewrite, evaluated by plain act): also (a) in the index after a `.*` filter:
  `toJSON(fromJSON('[[10,20],[30,40]]').*[fromJSON('[0,1]')[1.5]])` `[10,30]` (GitHub `[20,40]`), `.*[fromJSON('[0,1]')['1']]`
  and `.*[fromJSON('[0,1]')[env.E1]]` `[]`, `.*[fromJSON('{"a":0,"A":1}').a]` `[10,30]`, `.*[fromJSON('[0,1,]')[1]]` `[30,40]`,
  `.*[format('{0}', fromJSON('[0,1]')[1.5])]` `[10,30]`; (b) a computed string index that needs `funcCalls`:
  `fromJSON('[10,20]')[fromJSON('{"a":"0","A":"1"}').a]` is 10, `fromJSON('[10,20]')[fromJSON('["0","1",]')[1]]` is
  `Array`, `fromJSON('[10,20]')[format('{0}', fromJSON('[0,1]')[1.5])]` is 10 (GitHub 20; `stringIndexes` runs before
  `funcCalls`); (c) Windows only, an `env[...]` index: `env[fromJSON('["EC","ec"]')[1.5]]` is `` (GitHub `lower`; Linux
  matches because `envFix` evaluates env indexes with all rewrites).; (d) inside the receiver of another index:
  `fromJSON('[{"1.5":"o"},[10,20]]')[fromJSON('[0,1]')[1.5]][1.5]` is `o` (GitHub 20; the inner index becomes 0), also
  with outer `[true]`/`[env.E1]`, inner `[true]`/`{"1":1}[1]`, and string inners `format('{0}', ...[1.5])`,
  `fromJSON('{"a":"0","A":"1"}').a`, `fromJSON('["0","1"]')[1.5]` (12 cases; a 13th, inner `('_' < 'a' && '0' || '1')`, is #522). Run 48101840402.

## Notes

- The vp-min-* fixtures have several jobs per OS (`up`, `vp`, one `if-j*` job per job-`if:` case, `planted-red`): the job
  `if:` cases needed one job each and `needs.up` for the struct case.
- Not tested: `githubWhole` (needs github extra fields), `jobServices` (services, no Docker), `stepsCancelled` (a
  cancelled step), `jobWhole` outside a composite, `.*` filters as the inner construct, `case()` (refused at load on 5b2d0a9).
- Local folders `fixtures/vp-gen1`, `vp-min-opkind`, `vp-min-lazy`, `vp-min-struct` are deleted (replaced by vp-gen1b and
  the `*2` fixtures); their branches `fx/vp-*` stay. `out/vp-min-*.r1` hold the first (no-checkout) runs.
- No secrets, repository variables or environments were created.

- GitHub needs `actions/checkout` before a local composite action; lci does not (its workspace is the repo, ADR 0040).
  The first vp-min-* runs had no checkout, so their composite steps failed on GitHub only: not a finding (known design).
- `vp-gen1b` lost one solo case in lci only: `((true || format('{', 1)) && fromJSON('[1]')) == fromJSON('[1]')` fails the
  lci step with `Compare not implemented for types: left: slice, right: slice` (GitHub `false`). This is the compare form
  of finding 2 (nullCompares skips a `hashFiles` operand; #213 fix on main evaluates it).
- `B8`-type random pick (#523): `toJSON(fromJSON('{"a":[1,2],"A":[3,4]}').a.*)` was `[1,2]` on Windows and `[3,4]` on Linux.

## Checked and matching

- `funcCalls` and `arrayProperties` arguments (evaluated with all rewrites, `sub`): `format('{0}', x)`, `contains(x, 4)`,
  `toJSON(x)`, `x['1']`, `x[1]` and `x && 'Y'` for every inner whose receiver is not chosen by a compare/struct; the compare
  inner `(x) == true` (`cp`), `x == '1'`, `x == 1` and `env[format('E{0}', x)]` for every number/string inner.
- `envFix` on Linux: computed keys into case-variant env (`EC` workflow, `ec` job): `env[format('{0}', 'ec')]`,
  `env[('_' < 'a') && 'EC' || 'ec']`, `env[fromJSON('{"a":"EC","A":"ec"}').a]`, `(env).ec`, `fromJSON(toJSON(env))['EC']`,
  `toJSON(fromJSON(toJSON(env)).ec)`, `env[steps.st && 'ec' || 'EC']` (21 cases, both OSes).
- `structTruthy` shapes that match: `steps.st && ...`, `(steps.st) && ...`, `steps['st']`, `!(job)`, `!!steps.st`,
  `!steps['ST']`, `(github) && ...`, `!github`, `toJSON(!job)`, `steps.st.outputs`, `(true && steps.st)`, `strategy`,
  `runner`, `matrix`, `github.event`, `steps`, `needs`, `format('{0}', steps.st && 'Y' || 'N')`,
  `contains(steps.st && 'Y' || 'N', 'Y')`, `steps.st == steps.st`, `(!steps.st) == false`.
- Lazy format: index `&& '1'` / `&& env.E1` (stringIndexes runs before funcCalls), `.*` receiver, `[1.5][0]` on a
  receiver with the lazy text, `toJSON('<')`, `fromJSON(... && '{"a":0,"A":1}').a`, `contains('Σ','ς')`, `join`/`contains`
  of an object, `format('{0}', object)`.
- Number formatting: `format('{0}', fromJSON('0.99999999999999994'))` and `join(fromJSON('["1"]'), fromJSON('[]'))` as
  indexes match.

## Ruled out

- `vp-gen1` refused on both sides (case-variant env keys in one mapping): match.
- Composite steps missing on GitHub in the first vp-min-* runs: no checkout (see Notes).
