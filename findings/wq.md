# WQ: expression string functions and comparison semantics

lci version: 5b2d0a9 (`lci 0.0.0-dev+5b2d0a9`, Windows and WSL Ubuntu-26.04). Source causes are cited at 5b2d0a9 and
checked again at HEAD f12488c8: findings 1, 2 and 4 have the same code there; finding 3 changed (see its section).

## 1. A comparison whose operand holds another comparison skips lci's GitHub compare: act's lower-case string order and expression-evaluating number coercion decide it (`(1 == 1) == '+1'` is false, `if:` gates and exit codes flip)

- OS: both. Severity: medium (silent wrong `if:` / values; a planted red job is green in lci).
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/48004178100, both OSes; minimal: see below):

  | expression | GitHub | lci |
  |---|---|---|
  | `(1 == 1) == '+1'` | true | false |
  | `((1 == 1) && 0.5) == '.5'` | true | false |
  | `((1 == 1) && '_') < 'a'` | false | true |
  | `((1 == 1) && 'Σ') == 'ς'` / `(1 == 2 \|\| 'Σ') == 'ς'` | true | false |
  | `((1 == 1) && 5) == '(5)'` | false | true |
  | `((1 == 1) && 0) == 'strategy.job-index'` (leg 0) | false | true |
  | `format('{0}{1}', 1 == 1, '_') < 'truea'` | false | true |
  | `!(1 == 2) == '+1'`, `(1 == 2 \|\| '+1') == 1` | true | false |
  | `(1 < 2 && '1.') == 1`, `(1 < 2 && '007') == 7` | true | false |
  | `contains(format('{0}', (1 == 1) == '+1'), 'true')` | true | false |
  | step `if: (matrix.shard > 0 && steps.cov.outputs.delta) > 0` with `delta=+2` (wq-min-gate) | runs | skipped |
  | `(strategy.job-total > 0 && 'Σ') == 'ς'` (wq-min-gate) | true | false |
  | job `if: (1 == 1) == '+1'` | runs | skipped |
  | `run: exit ${{ (1 == 2 \|\| 'Σ') == 'ς' && 1 \|\| 0 }}` | exit 1 (red) | exit 0 (green) |

  The same compares without an inner comparison (`true == '+1'`, `'_' < 'a'`, `'Σ' == 'ς'`, `0 == 'strategy.job-index'`) match.
- Actual (lci): the values in the table. `false green` for the planted job.
- Cause: `internal/expr/nullcmp.go` `nullCompares` (5b2d0a9 line 52, HEAD line 50) replaces a comparison only when
  neither operand holds another comparison (`hasCompare(ts[first:i]) || hasCompare(ts[i+1:end])` → `continue`), and
  `compareResult` replaces only pairs with a string, null, object or array. An inner compare of numbers/booleans
  (`1 == 1`, `matrix.n > 0`, `strategy.job-total > 0`) is never replaced (`github.run_number > 0` is: lci's
  `github.run_number` is a string, so that inner compare is replaced and the outer one then is too), so the outer compare stays in the text and act evaluates
  it: `internal/act/exprparser/interpreter.go` `compareValues` lower-cases strings (`strings.ToLower`, byte order: `_` < `a`,
  `Σ`→`σ` ≠ `ς`) and `coerceToNumber` evaluates the string as an expression (`'+1'`, `'.5'` fail → NaN; `'(5)'`,
  `'strategy.job-index'`, `'1.'`/`'007'` …). The fork fixes Sathvikar01/lci#443 (string evaluated as an expression) and
  Sathvikar01/lci#448 (lower-case order) apply only to compares that nullCompares replaces.
  Fix idea: after a pass, replace an innermost compare of any kind with its GitHub result (compareValues handles all kinds),
  so every outer compare becomes replaceable.
- Minimal fixture `wq-min-nestcmp`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48015826360: N1, N2, N3, N5,
  job `jobif` and job `sigma` (GitHub red, lci green) differ on both OSes; N4 differs on the Linux leg (job-index 0). The C1-C4
  controls (same compares without the inner comparison) match.
- Realistic gate `wq-min-gate`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48016752112: the planted
  release step `if: '(matrix.shard > 0 && steps.cov.outputs.delta) > 0'` (coverage delta `+2`) runs on GitHub and is
  skipped in lci on both OSes; the control `if: steps.cov.outputs.delta > 0` runs on both; `g3` with `github.run_number > 0`
  as the inner compare matches (string run_number, see Cause).

```yaml
on: push
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - id: cov
        run: echo 'delta=+2' >> "$GITHUB_OUTPUT"
      - env:
          N1: '${{ (1 == 1) == ''+1'' }}'              # GitHub true, lci false
          N2: '${{ ((1 == 1) && ''_'') < ''a'' }}'      # GitHub false, lci true
          N3: '${{ (1 == 2 || ''Σ'') == ''ς'' }}'       # GitHub true, lci false
        run: echo "$N1 $N2 $N3"
  sigma:
    runs-on: ubuntu-latest
    steps:
      - run: 'exit ${{ (1 == 2 || ''Σ'') == ''ς'' && 1 || 0 }}'   # GitHub red, lci green
```
- Reproduce: `lci run --json` in a repo with this workflow; compare with the GitHub run.
- Duplicate check: sankalphs/lci "comparison", "compare", "nested comparison": #212 (associativity, fixed), #213 (hashFiles
  operand) — different trigger, same family (rewrite skipped). Fork: Sathvikar01/lci#443, Sathvikar01/lci#448 (closed, the
  non-nested case).

## 2. Unicode case pairs newer than the runner's tables match in lci (Go 1.27 = Unicode 17): `==`, `<`, contains/startsWith/endsWith, property lookup and fromJSON key merge

- OS: both (Linux: Unicode 16 supplementary + 17 pairs; Windows: also the Unicode 16 BMP pairs). Severity: low (exotic letters).
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48004178100):

  | pair | ubuntu-latest | windows-latest | lci (both) |
  |---|---|---|---|
  | U+0264 `ɤ` / U+A7CB `Ɤ` (Unicode 16, BMP); also U+A7CD/A7CC, U+1C8A/1C89, U+A7DB/A7DA, U+019B/A7DC | equal | **not equal** | equal |
  | U+10D70 / U+10D50 (Garay, Unicode 16) | **not equal** | **not equal** | equal |
  | U+16EBB / U+16EA0 (Beria Erfe, Unicode 17) | **not equal** | **not equal** | equal |
  | Vithkuqi, Deseret, Osage, Old Hungarian, Warang Citi, Medefaidrin, Adlam, Georgian, U+A7C0/A7C1, U+A7D0/A7D1, U+2C2F/2C5F | equal | equal | equal (match) |

  For a "not equal" pair GitHub gives: `==` false, `<`/`>` by code point, `contains('x'+lo+'y', UP)`, `startsWith`,
  `endsWith`, `contains(fromJSON('["UP"]'), lo)` false, `fromJSON('{"lo":1}')['UP']` null, and
  `toJSON(fromJSON('{"lo":1,"UP":2}'))` keeps both keys. lci: true / not ordered / 1 / one key `{"lo": 2}`.
- Job-level `if: 'ɤ' == 'Ɤ'` (server side) runs on GitHub on both OSes, as in lci: the server's tables are new.
- Cause: `internal/expr/nullcmp.go` `ordinalUpper` (5b2d0a9 :453) / `internal/ordinal/ordinal.go` `Upper` (HEAD) use Go's
  `unicode.ToUpper` (Unicode 17.0.0 in go1.27.4). Likely runner side (not observed directly): .NET's OrdinalCasing maps BMP
  characters with the host ICU (`u_toupper`; the windows-latest ICU looks older than Unicode 16) and supplementary
  characters with a fixed list that lacks Garay and Beria Erfe. GitHub itself differs by OS for the Unicode 16 BMP pairs,
  so only the Garay and Beria Erfe pairs differ from lci on every runner. Used by searchText, compareValues, getPropertyValue (`ordinal.Equal`) and mergedJSON.
- Minimal fixture `wq-min-ucase`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48015834658: Garay/Beria Erfe
  cases E2-E6, E8 differ on both OSes, U+0264/U+A7CB (E1) only on Windows; controls `é`/`É` and Deseret match.
- Duplicate check: #239 (low, Go EqualFold orbit: Kelvin, long s, ẞ, Å; a different cause, fixed with ordinal.Upper); fork
  Sathvikar01/lci#584, Sathvikar01/lci#919, Sathvikar01/lci#920 (closed). Could be filed as a comment on #239.

## 3. (low) Object filters break object identity: `contains(needs.*, needs.a)`, `contains(steps.*, steps.s)`, `contains(github.event.*, github.event.repository)` and `contains(github.event.commits.*.author, github.event.commits[0].author)` are false (GitHub true)

- OS: both. Severity: low.
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48004178100): GitHub compares objects by
  instance; a filter `X.*` returns the same instances that `X.name` reads, so the four `contains` calls are true.
- Actual: the four `contains` give false. `contains(needs.*.outputs, needs.a.outputs)`,
  `contains(github.event.commits, github.event.commits[0])` and `needs.a == needs.a` match.
- Likely cause, at 5b2d0a9 (`internal/expr/rewrite.go`):
  - `wildcards` (:1157) rewrites a filter over JSON data (`github.event.*`, `commits.*.author`) to a fromJSON literal of the
    filtered array: new objects, so `containsItem` / `sameInstance` (:1051, :1073, pointer compare) never matches.
  - `needs.*` / `steps.*` entries are not JSON data at 5b2d0a9 (`filterStart` :1388 refuses act's structs) and are left to
    act, which copies each struct entry; `sameInstance` has no case for a struct, so it is false. Their `.outputs` maps are
    shared, which fits the match of `contains(needs.*.outputs, needs.a.outputs)`.
  - HEAD (after d45a980d, the #311 fix) builds `needs`/`steps` entries as new JSON maps in `contextEntry` (`stringValues`
    copies outputs), so on HEAD all four likely stay false and the `.outputs` control may become false too (not run on HEAD).
  - I1/I2 touch the same code as #311 (values of `steps`/`needs` filters), but #311 is about values, not identity.
- Minimal fixture `wq-min-ident`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48015842867: I1-I4 differ on
  both OSes; controls C1-C3 match. I5 (`github.event.commits[0] == github.event.head_commit`: GitHub false, lci true) also
  differs, but only because lci lists HEAD alone there (#119 fallback): `internal/runner/event.go:188` `headCommit` returns
  `[]any{head}`, one Go map for both, and `compareResult` compares pointers.
- Duplicate check: sankalphs/lci "instance", "contains": none; fork Sathvikar01/lci#660 (closed: contains with collections;
  added sameInstance), Sathvikar01/lci#658, Sathvikar01/lci#410. None for filters.

## 4. (low) A commit message that holds U+001E (record separator) is cut at the first U+001E in `github.event.commits[*].message`

- OS: both. Severity: low (U+001E in a commit message is rare; the text after it is lost silently).
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48015816700, fixture `wq-msg2`, fast-forward push of
  4 commits): `commits[0].message` is `record<U+001E>separator inside`, `commits[1].message` is
  `two<U+001E><U+001E>separators<LF><LF>body<U+001E>line`; `contains(github.event.commits.*.message, 'record')` false.
- Actual (lci): `record` and `two`; `contains(..., 'record')` true; `contains(join(github.event.commits.*.message, '|'),
  'separator')` false. The commit count and ids match: the cut parts are dropped.
- Cause: `internal/git/git.go` push log (5b2d0a9 :531-538, HEAD :531-543): `git log --format=...%B%x1e`, then
  `strings.Split(out, "\x1e")`; the first piece of a split message keeps all NUL fields and is used, the other pieces have
  too few fields and are skipped. A NUL-free unique terminator (e.g. `%x00%x00` or `-z`) avoids it.
- Repro: `python findings/wq_pub.py wq-msg2` (commits with `--cleanup=verbatim`, first commit pushed, then fast-forward),
  then `python harness/u_pub.py win wq-msg2` / `linux`, `python harness/difftest.py gh wq-msg2` / `compare`.
- Minimal fixture `wq-min-rs` (same publish, `python findings/wq_pub.py wq-min-rs`), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48016729174: `m0`, `m1` (hex of `commits[0/1].message`) and `k1`
  differ on both OSes; the commit count matches.
- Duplicate check: sankalphs/lci "commit message", "separator": #119, #434 (list length), none for message text; fork
  Sathvikar01/lci#20, Sathvikar01/lci#704 (other payload fields).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wq-cmp1 | YAML error in my step name (fixture bug; GitHub refused too) | same |
| wq-cmp2 (301 cases, 8 job ifs) | diffs: finding 1 (A, j01, j02, j05, planted), finding 2 (U01-U07), finding 3 (I16, I21, I23-I25) | diffs: finding 1, finding 2 (U06, U07), finding 3 |
| wq-msg1 (7 verbatim commit messages, new branch) | diffs: commits list = HEAD only (#119) | same |
| wq-msg2 (U+001E in messages, fast-forward push) | diffs: finding 4 | diffs: finding 4 |
| wq-min-nestcmp | diffs: finding 1 | diffs: finding 1 |
| wq-min-ucase | diffs: finding 2 (E1-E6, E8) | diffs: finding 2 (E2-E6, E8) |
| wq-min-ident | diffs: finding 3 (+ I5, #119 fallback) | diffs: finding 3 (+ I5) |
| wq-min-gate | diffs: finding 1 (publish step, g1, g2) | diffs: finding 1 |
| wq-min-rs | diffs: finding 4 | diffs: finding 4 |

## Comment candidates

- **#239** (Unicode case folding): finding 2 can be a comment there instead of a new issue: the same helpers, a second cause
  (Unicode table version: Go 17 vs the runner's ICU / .NET surrogate list).

## Notes

- wq-cmp2 A14 used an ASCII `K`, not the Kelvin sign: no test of Kelvin there (#239 covers it).
- Windows legs: bash `${#v}` counts bytes differently, so hex-length prefixes of non-ASCII values differ between the OS
  legs, not between GitHub and lci.

## Checked and matching

- Finding 1 controls: `(github.run_number > 0 && steps.s.outputs.delta) > 0` (wq-cmp2 A09, wq-min-gate g3) matches: lci's
  `github.run_number` is a string, so the inner compare is replaced. Also A07, A12, A13, A22-A28, A31, A32 match.

- wq-cmp2 S group: `!'' == 'a'` false, `!'a' != 'b'` true, `'a' == !''` false (operand scoping right), `('a' || 'b') == 'A'`,
  `('' || 0 || null) == ''`, `(null && 'x') == ''`, `format('{0}', null == '')`, `join(…, 'Σ') == '_ςa'`,
  `startsWith(github.ref, 'REFS/HEADS/FX/WQ')`, `endsWith(github.repository, 'LCI-DIFFTEST')`, `github.ref_name == 'FX/WQ-CMP2'`,
  `'1.10.0' >= '1.9'` false, `'v2' > 'V10'` true, `'release_1' < 'releaseA'` false, `'ß' == 'SS'` false, `'ß' == 'ẞ'` false,
  `contains('STRASSE', 'ß')` false, `'ǆ' == 'ǅ'` true, `'ǅ' == 'Ǆ'` true, `'ΐ' == 'Ϊ́'` false, `'ﬀ' == 'FF'` false,
  `startsWith('İstanbul', 'i')` false, `contains('a<U+00AD>', 'a')` true, `µ` vs `Μ` true, `ς < σ` false, `ẞ < ß` false.
- N group (string → number): `'infinity'`, `'+Infinity'`, `'-INFINITY'`, U+001C/U+001F/U+200B/U+FEFF/U+180E/U+0085/U+3000/
  NBSP/U+2028/NUL around digits, `'0X10'`, `'0o37777777777'`, `'0o40000000000'`, `'1.e1'`, `'1e1000000000000'`, `'3e-324'`,
  `'2e-324'`, `'0xFFFFFFFF'`, `'0x0000000010'`, `'+.5'`, `'1e'`, `'.'`, `'-'`, `'+'`, `'∞'`, `'-nan'`, `'1d'`, `'0x'`, `'0o'`,
  `'0b1'`, `'-0x10'`, string order of number-like strings: all match.
- I group: `contains(fromJSON(env.J), fromJSON(env.J)[0])` false, `contains(needs.*.outputs, needs.a.outputs)` true,
  `contains(steps.*.outputs, steps.s.outputs)` true, `contains(github.event.commits, github.event.commits[0])` true,
  `contains(github.event.commits.*.message, …)` (element equality, case-insensitive), `contains(needs.*.result, 'SUCCESS')`,
  `contains(steps.*.conclusion, 'Success')`, `github.event.repository == github.event.repository`, `needs.a == needs.a`.
- Commit messages kept verbatim by GitHub (trailing CR/LF dropped, leading blank lines, trailing spaces, CRLF inside,
  U+001E inside, no final newline): head_commit.message matches in lci.
- Job-level `if:` with `startsWith(github.ref, 'REFS/HEADS/FX/')`, `'+1' == 1`, `'ɤ' == 'Ɤ'`, Vithkuqi pair,
  `contains(github.event.commits, github.event.commits[0])`: match.
- Planted gates: branch guard `startsWith(github.ref, 'refs/heads/FX/WQ')` (case-insensitive, runs on both), version gate
  `'1.10.0' >= '1.9'` (string compare, skipped on both): match.

## Ruled out

- `github.event.commits[0] == github.event.head_commit` (finding 3, I5) differs only while lci lists HEAD alone (#119
  fallback); with a fast-forward push lci builds separate maps.
- wq-msg1/wq-cmp2 `commits` = HEAD only, `M_count`, `M_c*`: the new-branch commit list (#119).
