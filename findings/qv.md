# QV: server text of functions (job name, matrix) and reusable-workflow input typing

lci build: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. `internal/expr`, `internal/planner`,
`internal/act` and `internal/workflow/call.go`/`load.go` have no change between 138b83f2 and e363bbc7 (`git diff
--stat 138b83f2 e363bbc7 -- internal/` lists only cli, executor, runner cache/taskcache, shims, toolcache and
`internal/workflow/action.go`). Regression check: a Windows build of 5b2d0a9 (`lci run --json --os-policy host
--no-cache --parallel 1`) on every minimal fixture. GitHub: hosted runners, 2026-12-15.

Linux: `python harness/difftest.py all <fixture>` (WSL Ubuntu-26.04, `lci run --json --os-policy strict --no-cache
--parallel 1`). Windows: the fixtures are ubuntu-only (server-side values), so the Windows legs ran with
`lci run --json --os-policy host --no-cache --parallel 1` in a clone of the fixture branch (the harness `strict` run
skips every ubuntu job on Windows). All findings below show on both OSes.

## 1. Server `join()` (job name, matrix, job if:) evaluates its separator also for 0 or 1 items or a non-array: a failing separator fails the job on GitHub; lci runs it

- OS: both. main 138b83f2 and 5b2d0a9 give the same (old, not a regression).
- GitHub run (minimal): https://github.com/sankalphs/lci-difftest/actions/runs/49477656247 (conclusion `failure`);
  fuzz https://github.com/sankalphs/lci-difftest/actions/runs/49455519910 (`nm.yml`, jobs j03, j08, j09, j10).
- Minimal fixture: `qv-min-joinsep`

```yaml
on: push
jobs:
  one:
    name: "one [${{ join(fromJSON('[1]'), fromJSON('x')) }}]"
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::one=ran"
  str:
    name: "str [${{ join('ab', fromJSON('x')) }}]"
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::str=ran"
  mx:
    strategy:
      matrix:
        v: ["${{ join(fromJSON('[]'), fromJSON('x')) }}"]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::mx=ran"
  gate:
    if: join(fromJSON('[1]'), fromJSON('x')) == '1'
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::gate=ran"
  step:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          V: ${{ join(fromJSON('[1]'), fromJSON('x')) }}
        run: echo "DIFF::step=$V"
  sum:
    needs: [one, str, mx, gate]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::res=${{ needs.one.result }}-${{ needs.str.result }}-${{ needs.mx.result }}-${{ needs.gate.result }}"
```

- Expected (GitHub): jobs `one`, `str` and `mx` are not created ("Error when evaluating 'name' for job 'one'.
  .github/workflows/j.yml (Line: 5, Col: 11): Error from function 'fromJSON': Unexpected symbol: 'x'. Located at line
  1 position 1 within JSON.", the same for `str` and "Error when evaluating 'strategy' for job 'mx'"); `gate` is
  skipped ("evaluate job template if: Error when evaluating 'if' for job 'gate'"); `res=failure-failure-failure-skipped`,
  run `failure`. The step (runner) gives `step=1` (the runner does not evaluate the separator, Sathvikar01/lci#579).
- Actual (lci, Windows and Linux): the jobs run with the names `one [1]` and `str [ab]`, `gate` runs,
  `res=success-success-success-success`, exit 0 (false green). `step=1` matches.
- Fuzz (fixture `qv-fz`): the same for `join(fromJSON('{}'), fromJSON('x'))` (j08). With two or more items
  (`join(fromJSON('[1,2]'), fromJSON('x'))`, j04) both fail.
- Repro: `python harness/difftest.py all qv-min-joinsep` (Linux); Windows: `lci run --json --os-policy host --no-cache
  --parallel 1` in a clone of `fx/qv-min-joinsep`.
- Likely cause: `internal/expr/rewrite.go:1088` `joinCall` drops the separator of a non-array or an array of 0 or 1
  items without evaluating it (the runner rule of Sathvikar01/lci#579) also with `Context.Server`; GitHub's server
  evaluates both arguments first. ADR 0024 does not list it.
- Severity: low (needs a separator that fails; false green).
- Duplicate check: Sathvikar01/lci#579 (closed; the runner rule that lci applies here), Sathvikar01/lci#248 (join of
  objects), #822 (server `fromJSON` leniency, open; another server-rule gap). No issue about the server `join()`.

## 2. Call `number` input of 16-17 digits: lci rounds a plain `with:` number also for the callee job `if:` (GitHub: full value) and keeps an expression value in steps (GitHub: rounded)

- OS: both. main 138b83f2 and 5b2d0a9 give the same (old, not a regression).
- GitHub run (minimal): https://github.com/sankalphs/lci-difftest/actions/runs/49477665694; fuzz
  https://github.com/sankalphs/lci-difftest/actions/runs/49455529162 (`call.yml`: jobs `call / ifj`, `mid / leaf / ifj`,
  marker `Q_n10`).
- Minimal fixture: `qv-min-callbig`

```yaml
# .github/workflows/c.yml
on:
  workflow_call:
    inputs:
      n: {type: number}
jobs:
  gate:
    if: inputs.n == 12345678901234567
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::gate_${{ github.job }}=ran"
  step:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          EQ: ${{ inputs.n == 12345678901234567 }}
          R: ${{ inputs.n == 12345678901234600 }}
        run: echo "DIFF::eq=$EQ" && echo "DIFF::rounded=$R"
# .github/workflows/main.yml
on: push
jobs:
  plain:
    uses: ./.github/workflows/c.yml
    with:
      n: 12345678901234567
  expr:
    uses: ./.github/workflows/c.yml
    with:
      n: ${{ 12345678901234567 }}
```

| job | GitHub | lci (Windows and Linux) |
|---|---|---|
| `plain / gate` (server `if:`) | runs (`gate_gate=ran`) | skipped (`skip:if-false`) |
| `plain / step` `eq` / `rounded` | `false` / `true` | `false` / `true` |
| `expr / gate` | runs | runs |
| `expr / step` `eq` / `rounded` | `false` / `true` | `true` / `false` |

- Expected (GitHub): the server (callee job `if:`) sees the full double for both forms; every step sees the value
  rounded to 15 significant digits (`1.23456789012346E+16`), as for matrix numbers (#519).
- Actual (lci): the plain YAML number is rounded at load for every place (server and steps); an expression value keeps
  the full double for every place.
- The same through two levels: caller `with: {n: 12345678901234567}` to a middle workflow that passes
  `n05: ${{ inputs.n }}` to the callee: GitHub runs the callee job `if: inputs.n05 == 12345678901234567`
  (`mid / leaf / ifj`), lci skips it (fixture `qv-call`).
- Repro: `python harness/difftest.py all qv-min-callbig` (Linux); Windows: `lci run --json --os-policy host --no-cache
  --parallel 1` in a clone of `fx/qv-min-callbig`.
- Likely cause: `internal/workflow/load.go:2382` `withText` writes a plain `with:` number as `expr.FormatNumber` (G15
  text), which `internal/planner/plan.go:554` `typedInput` parses back (rounded) for all uses;
  `plan.go:551` `typedExpression` keeps the full double. GitHub keeps the full value in the server context of the
  callee and rounds when it sends the inputs to the runner (#519 fixed this for matrix values only).
- Severity: low (needs 16-17 significant digits in a number input; a callee `if:` or step `==` flips).
- Duplicate check: #519 (closed, matrix values in steps); #803 (filter numbers, open). No issue for call inputs.

## Fixtures

| fixture | windows (host policy) | linux (harness) | GitHub runs |
|---|---|---|---|
| qv-fz (`mx.yml`: 42 join + 35 conversion/toJSON cases as matrix text and step text; `nm.yml`: 52 name jobs (needs outputs, strategy, matrix, multi-line/blank names, whole-expression names, 11 risky join cases, github field kinds); `lg.yml`: 24 default leg names) | finding 1 (j03, j08-j10); notes G1, x8, lg_7 | same | nm 49455519910, mx 49455519844, lg 49455519970 |
| qv-call (call.yml: 66 typed inputs, 2-level pass-through, callee name/matrix/if sinks; r1-r9, ra, rb one call each) | finding 2; comments #825 rows, #184, #183, #639 | same (lci run on a copy without r1, r2, r4, r5, r6: they stop the whole run, see #639 comment) | call 49455529162; r1 49455529253, r2 49455529334, r3 49455529243, r4 49455529210, r5 49455529345, r6 49455529270, r7 49455529337, r8 49455529297, r9 49455529349, ra 49455529279, rb 49455529124 |
| qv-min-joinsep | finding 1 | finding 1 | 49477656247 |
| qv-min-callbig | finding 2 | finding 2 | 49477665694 |
| qv-min-callneg0 | comment #184 | comment #184 | 49477674930 |
| qv-min-calldef | comment #183 | comment #183 | 49477683072 |
| qv-min-callstop | comment #639 | comment #639 | ok 49477692607, bad 49477692450 |

## Comment candidates

- **#639** (checked on main 138b83f2): a call whose literal `with:` expression has the wrong type still stops the
  whole run. `bad.yml` calls a callee with `n: {type: number}` and `with: {n: "${{ fromJSON('\"5\"') }}"}`; `ok.yml`
  is another workflow (one job, planted `exit 3`). GitHub runs both workflows: `bad.yml` fails only the call job at run
  time ("evaluate reusable workflow inputs: .github/workflows/bad.yml (Line: 7, Col: 10): Unexpected value '5'"), its
  other job `other` runs, and `ok` fails (runs
  https://github.com/sankalphs/lci-difftest/actions/runs/49477692450 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49477692607). lci main (Windows and WSL) runs no workflow:
  exit 2, `config.expression_invalid` ".github/workflows/bad.yml:4: job call/show: with.n: Unexpected value '5': the
  expression gives a string, not a number". 5b2d0a9 ran every workflow (and the call green). The same stop happens for
  `${{ null }}` into a number or boolean input, `${{ fromJSON('[1]') }}` and `${{ fromJSON('{}') }}` into a string
  input (GitHub: "Unexpected value ''", "A sequence was not expected", "A mapping was not expected", runs 49455529334,
  49455529210, 49455529345, 49455529270, each a run-time failure of the call job). A missing required input (GitHub
  startup_failure) is refused per file, as the #639 fix intends. Fixture `qv-min-callstop` (`fx/qv-min-callstop`).
- **#183** (checked on main 138b83f2): a callee input `default:` expression with a run-time value of the wrong type
  still runs. Callee `inputs: {h: {type: number, default: '${{ github.run_attempt }}'}}`, caller passes nothing.
  GitHub fails the call job: "evaluate reusable workflow inputs: sankalphs/lci-difftest/.github/workflows/c.yml@<sha>
  (Line: 5, Col: 34): Unexpected value '1'"; `needs.call.result` is `failure`, run `failure`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49477683072). lci (main 138b83f2 and 5b2d0a9, Windows and
  WSL) runs the call green (`needs.call.result` = `success`, exit 0). The `with:` form is fixed; the default path is
  not (`internal/planner/plan.go:554` sends a default to `typedInput`, which accepts the text `1`). Fixture
  `qv-min-calldef`.
- **#184** (checked on main 138b83f2): a string input from `${{ fromJSON('-0') }}` is `"0"` in lci; GitHub gives
  `"-0"`. Callee `inputs: {a: {type: string}, b: {type: string}}`, caller `a: ${{ fromJSON('-0') }}`, `b: ${{ -0 }}`,
  callee prints `toJSON(inputs.a)`/`toJSON(inputs.b)`: GitHub `"-0"` / `"-0"`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49477674930); lci main `"0"` / `"-0"` (Windows and WSL);
  5b2d0a9 `0` / `0` (numbers). So `b` is fixed and `a` keeps a sign loss. Fixture `qv-min-callneg0`. Low.

## Notes

- Call `with:` values with hex (`${{ 0xFFFFFFFF }}` gives `4294967295` on GitHub, `-1` in lci for number and string
  inputs, also in the callee matrix text) are open #825 (call `with:` uses runner rules); not repeated.
- A called job's default matrix name longer than 100 characters is cut on GitHub (`call / mxj (... <4294967...`) and
  not in lci: open #775.
- `join(needs.src.outputs.*, '|')` in a job name: GitHub `true|0x10|<&>é😀|1.50|a"b\c` (not the output declaration
  order), lci sorts the keys: key order of a context (ADR 0117, #65); not a finding.
- `github.repository_id`, `repository_owner_id`, `actor_id` are empty in lci without the API (ADR 0085), so the
  kind probe `g1`/`G1` differs there; design.
- `lg (1)` from `+1` in `lg.yml` is `skip:os-covered` on the Windows host-policy run (same values as the `1.0` leg;
  ADR 0008 `host` groups legs that differ only in `runs-on` keys; these two legs have equal values). Linux (strict) runs
  both and matches GitHub, which runs both.
- Finding 1 is in the area of closed #315 (server rules); it names a new function rule, so it is written as a finding.
- Finding 2 is one cause with two effects (rounding at load instead of when the inputs go to the runner); it can
  also be split in two issues.
- The `-0` text: GitHub's server writes `fromJSON('-0')` as `0` in a matrix value (`qo-fz` case js06), but a string
  call input from it is `"-0"`. lci gives `"0"`, so the #184 comment is about the input conversion, not #825.
- The kind probe `case(x == null, 'N', ...)` also gives `N` for `false`; only used as a coarse type check.
- The GitHub step markers of `qv-call` were compared per job (callee jobs of different caller files print the same
  keys).

## Checked and matching

- Server `join()` (matrix text `"<${{ e }}>"` and step text, 42 cases, both OSes): items null/true/false/numbers
  (`1.0`, `1e21`, `0.1`, `1e-7`, `1.50`, 17 digits), objects and arrays as items (`Object`, `Array`), separators
  number/`1.5`/`true`/`null`/`''`/`<&>`/`0xFFFFFFFF`/`1e21`/`0.1`/`fromJSON('null')`/`fromJSON('true')`/
  `format(...)`, object/array separators (default `,`), non-array first argument (`'abc'`, `1.50`, `true`, `null`,
  objects), empty and all-null arrays, nested arrays, filters `.*.a` and `{..}.*` (case-variant keys), multi-byte
  separators.
- Implicit text conversion (35 cases): arrays/objects (`Array`/`Object`), null, booleans, `1.0`, `1e21`, `0.1`,
  `1e-7`, 17 digits, `fromJSON('1.50')`, `||`/`&&` with collections; `toJSON` of nested and empty `[]`/`{}`,
  key order from `fromJSON`, keys with `\`/`"`/`<`/`&`, `é`/emoji, `\u001f`/`\u007f`, `\b\f\n\r\t`, `\/`,
  U+2028/U+2029, `'`, null/true/negative exponent members, `1E2`/`1e+2`/`100.0`.
- Job names: `toJSON(needs.src.outputs.a)` (`<&>é😀` escaped as `<&>`), quote/backslash output,
  `join(needs.*.outputs.b)`, `needs.src.outputs.b == 1.5`, hex text `== 16`, `'true' == true`,
  `toJSON(needs.src.result)`; `toJSON(strategy)` with and without a matrix, `join(strategy.*)`, single strategy
  fields; `toJSON(matrix)` with `<é`; `toJSON(matrix.b)` of `1.50`; multi-line names (`toJSON` of an array, `\n`,
  `\t`, `\r`), inner blanks, NBSP/U+2028; whole-expression names `1.50`, `1e21`, `true`, `0.1`, 17 digits, `1e-7`,
  `false`; risky join separators `{}`/`[]`/`["x"]` on two items (default `,`), object/array items with `-`, and
  `fromJSON('x')` separator on two items (both fail).
- Default leg names: YAML `1e21`, `1.0`, `-0`, `0.10`, `0x10`, `0o17`, `.5`, `+1`, 17 digits, `True`, `'a  b'`, `1E2`,
  `0.30000000000000004`, `5e-324`; `fromJSON` items `1e21`, `1.0`, `0.1`, 17 digits, `true`, `<é>`, `1.5e-7`,
  `-1.5`, `100.0`, `a"b`; `toJSON(matrix.v)` in steps.
- Call input typing (`qv-call`, 66 inputs, both OSes): string inputs from plain `1.0`, `1e3`, `-0`, `-0.0`, `0.1`,
  `1e21`, `1E21`, `.5`, `+1`, 17 and 30 digits, `5e-324`, `0.30000000000000004`, `1.50`, `True`, `TRUE`, `false`,
  `''`, and from expressions `1.0`, `1e21`, `-0`, `fromJSON('5')`, 17 digits, `fromJSON('0.30000000000000004')`,
  `1 == 1`, `fromJSON('1e-7')`, `format('{0}', 1.50)`, `github.run_attempt`, `toJSON(fromJSON('[1]'))`, `''`,
  `fromJSON('1.50')`, `fromJSON('true')`; number inputs from the same forms plus `2147483648`, `9007199254740993`,
  `1e300`, `0x10`, `${{ 0x10 }}`; boolean inputs from `fromJSON('true')`, `1 == 1`, `!0`, `TRUE`, `False`,
  `'a' == 'A'`, `fromJSON('false')`, `!fromJSON('[]')`. `toJSON(inputs.x)` and compares (`== 1e21`, `== -0`,
  `== 5e-324`, string `"1E+21" == 1e21`) match, except finding 2, #825 and the #184 comment.
- Callee server sinks: job name `cj [...]` with typed inputs, matrix text of number/string/boolean inputs.
- Two-level pass-through (number to number and number to string).
- `${{ null }}` into a string input (`""`), `${{ github.ref_protected }}` into a boolean, a 30-digit plain number into
  a number input: run on both. Missing required input with no default: refused per file on both (GitHub
  startup_failure "Input x is required, but not provided while calling").
- A callee default `'${{ inputs.a }}-x'` gives `"-x"` on both (inputs are empty while defaults are evaluated).

## Ruled out

- Plain `with:` strings into typed inputs (`'5'` into number; `'true'`, `'True'`, `1`, `'yes'` into boolean): #70
  and its comments (last checked on main 6a2dd183, fixtures `sv-lit`, `sv-dflt`); not rerun here.
- Run-time wrong-typed `with:` values (`'7'` into number, null into boolean, object into string): #183 (fixed for
  `with:`; the default path is the #183 comment above).

- `concurrency.group` text: not readable; the expression rules there are open #825.
- `toJSON` characters, `format()` and number text in server matrix values: covered by QO (`qo-fz`), not repeated.
