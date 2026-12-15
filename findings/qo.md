# QO: job-level expression fuzz (server-evaluated places: job if:, name:, strategy, timeout, concurrency, runs-on, environment, call with:, outputs)

lci build: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. `internal/expr`, `internal/planner`,
`internal/act/exprparser` and `internal/runner/leg.go` have no change between 138b83f2 and e363bbc7 (`git diff --stat`
is empty), so the line numbers below are the same on both. Regression check: a build of 5b2d0a9 (Windows `lci plan
--json` on one-job scratch repos, and one WSL `lci run --json --parallel 1` for finding 8). GitHub: hosted runners,
2026-12-15.

All lci runs: `lci run --json --parallel 1` through `python harness/difftest.py all <fixture>` (Windows host and WSL
Ubuntu-26.04).

Server discriminators used below: GitHub's server and runner give different results for these expressions (ADR 0024):
`0xFFFFFFFF > 0` (server true: hex is unsigned; runner false: -1), `contains(toJSON('<'), 'u003c')` (server true:
`toJSON` escapes `<`), `fromJSON('{"a":1,"A":2}').A == 1` (server true: the first case-variant key wins).

## 1. (main only) Server `startsWith()`/`endsWith()` (job if:, name:, matrix) compare in lower case; GitHub's server folds them like OrdinalIgnoreCase

- OS: both. main 138b83f2. 5b2d0a9 gives the GitHub result in all 30 cases below: regression.
- GitHub runs: minimal https://github.com/sankalphs/lci-difftest/actions/runs/49451614601 (jobs `swK`, `ewS`, `nm`);
  fuzz (matrix values) https://github.com/sankalphs/lci-difftest/actions/runs/49450472338.
- Expected (GitHub server):
  - true for `startsWith`/`endsWith` of `'Σ'`/`'ς'`, `'σ'`/`'ς'`, `'ϐ'`/`'β'`, `'µ'`/`'μ'`, `'ͅ'`/`'ι'`, `'ϑ'`/`'θ'`,
    `'ϕ'`/`'Φ'`, `'ϰ'`/`'κ'`, `'ẛ'`/`'ṡ'`, `'ᲀ'`/`'в'`;
  - false for `'İ'`/`'i'`, `'K'` (U+212A)/`'k'`, `'Ω'` (U+2126)/`'ω'`, `'Å'` (U+212B)/`'å'`, `'ẞ'`/`'ß'`.
- Actual (lci main): the opposite in all 30 of these cases (lower case: `'Σ'` → `σ` ≠ `ς`; `'K'` → `k`). 5b2d0a9 (runner
  fold) gives the GitHub value for all of them.
- Minimal fixture `qo-min-srvfold` (both OSes):
  - `swK` `if: ${{ startsWith('Ky', 'k') }}` (U+212A): GitHub skipped, lci success;
  - `ewS` `if: ${{ endsWith('xΣ', 'ς') }}`: GitHub success, lci skipped;
  - job name part `${{ startsWith('Σy', 'ς') }}`: GitHub `true`, lci `false`.
- Old (5b2d0a9 and main): `startsWith('ſ', 's')`/`endsWith('ſ', 's')` are true on GitHub and false in both builds.
- `contains()` on two strings is lower case on GitHub too (`contains('Σ', 'ς')` false, #315): it matches. Only
  `startsWith`/`endsWith` differ.
- Repro: `python harness/difftest.py all qo-min-srvfold` (lci flags `run --json --parallel 1`).
- Minimal fixture: `qo-min-srvfold`
- Likely cause: `internal/expr/rewrite.go:1169-1173` `searchText` lower-cases all three functions for server (#315
  fix). With the runner's fold (the `foldText` values at `:1168`) for `startswith`/`endswith`, the 30 cases give the
  GitHub value; `'ſ'`/`'s'` needs a fold that maps `ſ` to `S` (upper invariant).
- Severity: medium (job if: and matrix values with non-ASCII letters; silent).

## 2. (main only) Server property lookup `fromJSON(...)['key']` misses keys that differ only by K/Ω/Å/ẞ forms; GitHub's server (and 5b2d0a9) finds them

- OS: both. main 138b83f2.
- GitHub runs: fuzz (matrix values) https://github.com/sankalphs/lci-difftest/actions/runs/49450472338; minimal
  https://github.com/sankalphs/lci-difftest/actions/runs/49451614601 (job `nm`, `pkS`).
- Expected (GitHub server, lookup of a one-key object):
  - `fromJSON('{"K":1}')['k']` (U+212A), `{"Ω":1}['ω']` (U+2126), `{"Å":1}['å']` (U+212B), `{"ẞ":1}['ß']`,
    `{"İ":1}['i']`: `1`;
  - `{"Σ":1}['ς']`, `{"ϐ":1}['β']`: null.
- Actual:
  - main: null for K, Ω, Å, ẞ (5b2d0a9: `1`, as GitHub: regression);
  - main and 5b2d0a9: null for İ, `1` for Σ and ϐ (old difference, the same code path).
- Minimal fixture `qo-min-srvfold` (both OSes): job name part `${{ toJSON(fromJSON('{"ẞ":1}')['ß']) }}`: GitHub `1`,
  lci `null`; job `pkS` `if: ${{ fromJSON('{"Σ":1}')['ς'] == 1 }}`: GitHub skipped, lci success.
- GitHub's server looks like it lower-cases the key: `K`→`k`, `Ω`→`ω`, but `Σ`→`σ` ≠ `ς`.
- Repro: `python harness/difftest.py all qo-min-srvfold`.
- Minimal fixture: `qo-min-srvfold`
- Likely cause: `internal/act/exprparser/interpreter.go:347` (map key) and `:307`/`:315` (struct field) use
  `ordinal.Equal`, the runner's OrdinalIgnoreCase (#239), also for server expressions. 5b2d0a9 found these keys
  (other fold).
- Severity: low-medium (needs a non-ASCII key with these letters).

## 3. Server `==`, `contains(array, x)` and `<` use the runner's ordinal fold; GitHub's server uses Unicode simple case folding

- OS: both. main 138b83f2 and 5b2d0a9 give the same (old).
- GitHub runs: minimal https://github.com/sankalphs/lci-difftest/actions/runs/49451614601; fuzz
  https://github.com/sankalphs/lci-difftest/actions/runs/49450472338, `<`: https://github.com/sankalphs/lci-difftest/actions/runs/49451640643.
- Expected (GitHub server): true for `'K' == 'k'` (U+212A), `'ſ' == 's'`, `'ſ' == 'S'`, `'Ω' == 'ω'` (U+2126),
  `'Å' == 'å'` (U+212B), `'ẞ' == 'ß'`; the same pairs in `contains(fromJSON('["k"]'), 'K')`; `'ſ' < 't'` true.
- Actual (lci): false for all.
- Minimal fixture `qo-min-srvfold` (both OSes): `eqK` `if: ${{ 'K' == 'k' }}`, `eqS` `if: ${{ 'ſ' == 's' }}`, `caK`
  `if: ${{ contains(fromJSON('["K"]'), 'k') }}`: GitHub success, lci skipped; job name part `${{ 'ſ' == 's' }}`:
  GitHub `true`, lci `false`.
- Repro: `python harness/difftest.py all qo-min-srvfold`.
- Minimal fixture: `qo-min-srvfold`
- Likely cause: `internal/expr/nullcmp.go:521`/`:531` (`coerced.equal`) use `foldText` (runner fold) also for server.
- Severity: low (rare letters).

## 4. Server `fromJSON()` (job if:, name:, matrix) accepts NaN, Infinity, hex, 1e400, comments and `undefined`; GitHub's server refuses them

- OS: both. main 138b83f2. 5b2d0a9 refuses the whole workflow file at plan time (`config.workflow_invalid`, `Invalid
  JSON`) for these cases, so it differs from GitHub too (GitHub fails or skips only the one job): not a clean
  regression.
- GitHub run (minimal): https://github.com/sankalphs/lci-difftest/actions/runs/49451624251; name fuzz
  https://github.com/sankalphs/lci-difftest/actions/runs/49450472565 and https://github.com/sankalphs/lci-difftest/actions/runs/49450472437.
- Expected (GitHub server), error texts: `Error from function 'fromJSON': Unexpected symbol: 'NaN'`, `Invalid number
  syntax: '0x10'` (also `1e400`, `-Infinity`, `9e9999`, `1E400`, `0x7FFFFFFFFFFFFFFF`), `Unexpected symbol:
  'Infinity'`/`'undefined'`, `/*x*/1` → `Unexpected end of input`; also `[NaN]`, `[1e400]`, `{"a":-Infinity}`. A job
  `if:` error skips the job; a job `name:` error fails it (no job is created); a matrix error fails the job (`Error
  when evaluating 'strategy'`).
- Expected (GitHub server), valid texts: `fromJSON('010')` is `10`; `fromJSON('//c\n1')` is `1`.
- Actual (lci main): all error texts are accepted (lenient reader), so the job runs; `fromJSON('010')` is `8`,
  `fromJSON('//c\n1')` is `"c"`.
- Minimal fixture `qo-min-srvjson` (both OSes):
  - `big` `if: ${{ fromJSON('1e400') > 0 }}`, `hex` `if: ${{ fromJSON('0x10') == 16 }}`: GitHub skipped, lci success;
  - `nan` `name: j ${{ toJSON(fromJSON('NaN')) }}`: GitHub failure, lci success (`j NaN`);
  - names `o ${{ fromJSON('010') }}`, `c ${{ toJSON(fromJSON('//c\n1')) }}`: GitHub `o 10`, `c 1`; lci `o 8`, `c "c"`.
- 5b2d0a9 refuses `fromJSON('010')` and `fromJSON('//c\n1')` at plan time too.
- Repro: `python harness/difftest.py all qo-min-srvjson`.
- Minimal fixture: `qo-min-srvjson`
- Likely cause: `internal/expr/rewrite.go:424` `fromJSONCall` reads with `exprparser.ReadLenientJSON`
  (`internal/act/exprparser/lenient.go:39`, the runner's Newtonsoft-like reader, #81) also for server. ADR 0024 lists
  the server JSON rules, but not a strict reader.
- Severity: medium (false green: a job that GitHub skips or fails runs in lci).

## 5. (main only) Server compare reads hex text above Int64 (`'0xFFFFFFFFFFFFFFFF' > 0`) as a number; GitHub's server compare is false

- OS: both. main 138b83f2. 5b2d0a9 gives false (as GitHub) for all three: regression.
- GitHub run (minimal): https://github.com/sankalphs/lci-difftest/actions/runs/49451632074 (job `h64`); fuzz
  https://github.com/sankalphs/lci-difftest/actions/runs/49451640643.
- Expected (GitHub server): `'0xffffffffffffffff' > 4294967296`, `'0x8000000000000000' > 0`,
  `'0xFFFFFFFFFFFFFFFF' > 0` are false (job skipped). `'0x7FFFFFFFFFFFFFFF' > 0` is true.
- Actual (lci main): all four are true. These cases do not show whether GitHub reads the text as no number or as a
  negative number; only that the compare is false.
- Minimal fixture `qo-min-srvnum` (both OSes): `h64` `if: ${{ '0xffffffffffffffff' > 4294967296 }}`: GitHub skipped,
  lci success.
- Repro: `python harness/difftest.py all qo-min-srvnum`.
- Minimal fixture: `qo-min-srvnum`
- Likely cause: `internal/expr/nullcmp.go:617` `parseServerNumber` uses `strconv.ParseUint(t[2:], base, 64)`; on
  the server, a compare with hex text above the Int64 maximum is false. Related open issue: #693 (octal text above Int32, same function); it
  does not cover hex.
- Severity: low.

## 6. Server compare reads out-of-range decimal text (`'1e309'`) and lower-case `'infinity'` as numbers; GitHub's server compare is false

- OS: both. main 138b83f2 and 5b2d0a9 give the same (old).
- GitHub runs: minimal https://github.com/sankalphs/lci-difftest/actions/runs/49451632074; fuzz
  https://github.com/sankalphs/lci-difftest/actions/runs/49451640643.
- Expected (GitHub server): false for `'1e1000' > 1`, `'-1e309' < -1e308`, `'1e309' > 1`, `'1.8e308' > 1`,
  `'infinity' > 1`, `'INFINITY' > 1`, `'-infinity' < 1`. Only the exact `'Infinity'`/`'+Infinity'` text is a number
  (`'Infinity' > 1e308` is true on both).
- Actual (lci): all true.
- Minimal fixture `qo-min-srvnum` (both OSes): `big` (`'1e1000' > 1`), `neg` (`'-1e309' < -1e308`), `low`
  (`'infinity' > 1e308`): GitHub skipped, lci success; `ctl` (`'Infinity' > 1e308`) matches.
- Repro: `python harness/difftest.py all qo-min-srvnum`.
- Minimal fixture: `qo-min-srvnum`
- Likely cause: `internal/expr/nullcmp.go:621` `parseServerNumber` falls back to the runner's `parseNumber`, which
  gives ±Inf for overflow and reads `infinity` in any case.
- Severity: low.

## 7. Server-evaluated job fields (strategy, timeout-minutes, concurrency, runs-on, environment, call with:/secrets:) use the runner's expression rules in lci

- OS: both. main 138b83f2. 5b2d0a9 has no server rules (no `Context.Server`) and no `case()`: not a regression.
- GitHub runs: probe https://github.com/sankalphs/lci-difftest/actions/runs/49449600562; minimal
  https://github.com/sankalphs/lci-difftest/actions/runs/49450448858; probe2 (call secrets, workflow_call outputs)
  https://github.com/sankalphs/lci-difftest/actions/runs/49450457532; workflow-level concurrency
  https://github.com/sankalphs/lci-difftest/actions/runs/49450457602.

| field | GitHub | lci main |
|---|---|---|
| `strategy.fail-fast: ${{ !D }}`, `max-parallel: ${{ case(D, 2, 3) }}`, printed `fail-fast`-`max-parallel` | `false-2` | `true-3` |
| `timeout-minutes: ${{ case(0xFFFFFFFF > 0, 5, 'x') }}` | job runs | job fails: `job timeout-minutes: the expression gives the string "x", not a number` |
| job `concurrency.group: ${{ case(D, 'qo-cg-t1', '') }}` | job runs | job fails: `concurrency: the group is empty` |
| workflow `concurrency.group: ${{ case(0xFFFFFFFF > 0, 'qo-p2-wfc', '') }}` | run goes | jobs `skip:if-false` |
| `runs-on: ${{ case(D, 'ubuntu-latest', 'windows-latest') }}` | Linux | `windows-latest` (WSL: `skip:os-mismatch`) |
| `environment: ${{ case(D, 'qo-env', <360-character name>) }}` | job runs | job fails: `Unable to create environment ...` |
| call `with:` `h: ${{ format('{0}', 0xFFFFFFFF) }}`, `t: ${{ toJSON('<') }}`, `k: ${{ fromJSON('{"a":1,"A":2}').A }}` | `4294967295`, `"<"`, `1` | `-1`, `"<"`, `2` |
| call `secrets:` `s: ${{ format('{0}', 0xFFFFFFFF) }}` (length printed) | `4294967295` (10) | `-1` (2) |

- Minimal fixture `qo-min-srvfields` (both OSes): jobs `ff`, `to`, `cg`, `roU`/`roW`, `call`: the rows above.
- Places that match (GitHub uses runner rules there too): job `outputs:`, `environment.url`, job
  `defaults.run.working-directory`. A `workflow_call` `outputs:` value uses server rules on GitHub
  (`ok|"<"|4294967295|false`); lci was not compared there (see finding 8).
- Repro: `python harness/difftest.py all qo-min-srvfields`.
- Minimal fixture: `qo-min-srvfields`
- Likely cause: these call sites use a context without `Server`: `internal/planner/plan.go:1089`/`:1216` `runsOn(...,
  ServerContext(lc))` (nulls `github.job`, #413, but keeps runner rules), `plan.go:1300` `RunTimeStrategy` and the
  plan-time strategy values, `internal/runner/leg.go:210` `jobMinutes`, `:220` `cancelMinutes`, `:224`
  `environmentName` (`control.go:251`), the concurrency group (`internal/runner/concurrency.go`), and the call
  `with:`/`secrets:` values. ADR 0024 names only `if:`, `name:`, `strategy.matrix` and job `continue-on-error`.
- Severity: medium (rare expressions, but each one changes a scheduling field or a call input without a warning; false
  red for timeout, concurrency and environment).

## 8. (main only) A `workflow_call` output whose value text contains a passed secret value is empty in lci; GitHub keeps it

- OS: Linux (the callee job runs on ubuntu-latest; the Windows leg skips it). main 138b83f2.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49451606100.
- Fixture (dummy literal secret `qo-dummy-0815` passed by `secrets: s:`; the callee job reads it):
  ```yaml
  # callee.yml (on: workflow_call)
      outputs:
        b:
          value: ${{ jobs.inner.outputs.x }}-qo-dummy-0815   # x: ok
        c:
          value: ${{ jobs.inner.outputs.y }}                 # y: ok-qo-dummy-0815
  ```
- Expected (GitHub): `b` = `ok-qo-dummy-0815` (the server builds the call output and does not mask it); `c` = `''` (the
  runner drops the job output `y`, which holds the secret, #175).
- Actual (lci main): `b` = `''`, `c` = `''`. 5b2d0a9: `b` = `ok-qo-dummy-0815` (as GitHub), `c` = `ok-qo-dummy-0815`.
  So main fixed `c` (#175) and broke `b`.
- Also (local check): with call `secrets: s: ${{ format('{0}', 0xFFFFFFFF) }}` (lci value `-1`), every call output whose
  text contains `-1` is empty in lci.
- Repro: `python harness/difftest.py all qo-min-calloutsec` (Linux leg).
- Minimal fixture: `qo-min-calloutsec`
- Likely cause: `internal/runner/leg.go:576` `evalOutputs` drops an output that the masker changes (`m.mask(v) != v`),
  also for the `on.workflow_call` outputs of a call job (`callOutputs`). GitHub drops secret job outputs on the runner
  (`jobOutputs`), not call outputs. Related closed issues: #175 (job outputs that hold a passed secret), #176.
- Severity: medium (the caller gets an empty output; false red or wrong value). A short secret (`-1`, `1`) can empty
  many outputs.

## 9. (low) A job `if:` whose text is a `${{ }}` string literal with a trailing blank, or with `${{` inside it, is read differently

- OS: both. main 138b83f2 and 5b2d0a9 give the same (old).
- GitHub runs: minimal https://github.com/sankalphs/lci-difftest/actions/runs/49452084908 (`trail.yml`),
  https://github.com/sankalphs/lci-difftest/actions/runs/49452083240 (`nested.yml`),
  https://github.com/sankalphs/lci-difftest/actions/runs/49452084987 (`ctl.yml`); fuzz li files
  https://github.com/sankalphs/lci-difftest/actions/runs/49450467169.
- Expected (GitHub):
  - `if: "${{ 'false' }} "`: the job is skipped (the folded text `false ` is read as the expression `false`);
  - `if: "${{ '${{ false }}' }}"`: the workflow file is invalid (`Unexpected symbol: '${{'`), no job.
- Actual (lci, both OSes): `trail` runs (success); `nested` is skipped (`skip:if-false`) and the run goes on.
- Control `if: "${{ false }} "` (`ctl.yml`) is skipped on both.
- Repro: `python harness/difftest.py all qo-min-litif`.
- Minimal fixture: `qo-min-litif`
- Severity: low (odd `if:` texts).

## Fixtures

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| qo-probe | all jobs ubuntu-latest (os-mismatch) | finding 7 (strategy, concurrency, timeout, runs-on, environment, call with:) | 49449600562 |
| qo-probe2 | os-mismatch | finding 7 (call secrets:, workflow concurrency), workflow_call outputs | 49450457532, 49450457602 |
| qo-min-srvfields | finding 7 | finding 7 | 49450448858 |
| qo-fz | matrix fuzz (861 cases), job if:, name, literal if: | findings 1-6, 9, comments #104, #574 | mx 49450472338, names 49450472565 / 49450472437, li 49450472631 / 49450472453 / 49450467169 |
| qo-fz2 | lost matrix cases rerun, `'ſ' < 't'`, number text | findings 3, 5, 6 | 49451640643 |
| qo-min-srvfold | findings 1-3 | findings 1-3 | 49451614601 |
| qo-min-srvjson | finding 4, comments #214, #594 | finding 4, comments #214, #594 | 49451624251 |
| qo-min-srvnum | findings 5, 6 | findings 5, 6 | 49451632074 |
| qo-min-calloutsec | os-mismatch | finding 8 | 49451606100 |
| qo-min-litif | finding 9, comment #104 | finding 9, comment #104 | 49452084927, 49452084987, 49452084908, 49452083240 |

## Comment candidates

- **#104** (checked on main 138b83f2): a job `if:` whose `${{ }}` literal folds to blank text (`if: "${{ ' ' }}"`, also
  `'\t'` and `'　'`) makes lci refuse the file (`config.workflow_invalid`: `unexpected end of input while parsing
  ...`); GitHub runs the job as with no `if:`. Fixture `qo-min-litif` `blank.yml`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49452084927 (success on both OSes); fuzz li00
  https://github.com/sankalphs/lci-difftest/actions/runs/49450472631. 5b2d0a9 refuses it too.
- **#574** (checked on main 138b83f2): a job whose `name:` expression fails on both sides (`format('{0:}', 1)`, a
  non-boolean `case()` predicate) is shown in lci with its legs `skipped skip:if-false` and the raw name text; GitHub
  creates no job. `needs.<job>.result` is `failure` on both. Fixture `qo-fz` `nm0.yml`/`nm1.yml` (runs
  https://github.com/sankalphs/lci-difftest/actions/runs/49450472565 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49450472437).
- **#214** (checked on main 138b83f2): in a server field the trailing comma is valid. Job `name: "t ${{ format('{0}',
  1,) }} (${{ matrix.os }})"` gives the job `t 1` on GitHub (success, `needs.tc.result` success); lci fails the job
  (`needs.tc.result` failure, legs shown `skip:if-false` with the raw name). The #214 fix (fail at run time, as the
  runner) fits steps, not server fields. Fixture `qo-min-srvjson` job `tc`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49451624251 (both OSes). 5b2d0a9 refuses the file at load.
- **#594** (checked on main 138b83f2): `-0.0` from `fromJSON` is not 0 under server rules. Job `name: "z ${{
  fromJSON('-0.0') }} (...)"` gives `z 0` on GitHub and `z -0` in lci (5b2d0a9: the same `-0`, local plan). Fixture `qo-min-srvjson` job `neg`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49451624251 (both OSes).

## Notes

- Finding 7 is in the area of closed #315 (the same class as the `run-name` comment there). It names new fields and
  a new cause, so it is written as a finding; it can also go to #315 as a comment.
- Findings 1 and 5 are regressions of the #315/#594 server-rule work. Finding 2 is a regression of the #239 fix
  (51fb27a4, runner OrdinalIgnoreCase for names), which also applies to server lookups. 5b2d0a9 had no server rules and
  was right by chance for these cases.
- `environment: qo-env` was deleted after the runs, with its 3 deployments.
- The harness hides a skipped GitHub job whose `runs-on` is an expression (empty labels). All case jobs use a literal
  `runs-on` and a collector job `sum` prints `needs.<id>.result`.
- Unicode-letter cases in `pk` lookups for `ſ`/`s` and `µ`/`μ` were planned locally only (no GitHub run); they are not
  used above.

## Checked and matching

- 861 matrix (server) cases: number text, `toJSON` characters, `format`, safe JSON, QK coercion, object filters,
  property access, `case()`, except the cases in findings 1-6.
- Job `if:` truthiness (42 cases) and `if:` forms (10 cases); `if: "${{ false }} "`.
- Risky format strings fail on both (`The following format string is invalid: {0:x}`); risky `case()` predicates fail
  on both (`case predicate must evaluate to a boolean value`).
- Job `outputs:` (runner rules on GitHub): `toJSON('<')`, `0xFFFFFFFF`, `contains('Σ', 'ς')`, case-variant keys,
  `1.50`, `1e21`, `0.30000000000000004`, `-0.0`, `case(false, 1, 2.50)`, `join` over a filter, `123456789012345678`,
  `1e-7`, `[1,2][1] == '2'`, `format('{0}', 0.1)` (key order of `toJSON(needs.x.outputs)` differs: ADR 0117).
- `environment.url` uses the runner rules on GitHub, as lci (deployment `environment_url`
  `https://example.com/v/"<"/-1/true/1.5/1E+21`).
- Job `defaults.run.working-directory` (both fail on a missing directory).
- Job `continue-on-error: ${{ contains(toJSON('<'), 'u003c') }}` (server true) continues on both; non-boolean values
  (`fromJSON('1')`, `format('{0}', true)`, `fromJSON('1.0')`, `fromJSON('"true"')`) fail on both.
- A `workflow_call` job output that holds the passed secret (`c` in finding 8) is dropped on both.
- Server `contains()` on two strings (lower case) matches.
- `'0x7FFFFFFFFFFFFFFF' > 0` and `'Infinity' > 1e308` match.

## Ruled out

- `'1\u0000' == 1` in a matrix: lci refuses the file (control character); open #687 covers it.
- Octal text above Int32 in a job `if:`: open #693.
- Key order of `toJSON(needs.x.outputs)`: ADR 0117.
- `pkW` in `qo-min-srvfold` used a Greek Omega (U+03A9), not the Ohm sign; it matches and is not used.
- Workflow and job `env:` values: not observed (the probe step failed on both sides).
