# WM: workflow_dispatch inputs and the event payload

lci 0.0.0-dev+5b2d0a9 (Windows and WSL Ubuntu-26.04). Prior coverage: q.md (#109-#111), xp.md (#260, #261),
wb.md (#416, #422). WM looked at what those did not cover: the payload file (key names and JSON types),
block-scalar and escaped defaults, odd values (CR/LF, NUL, unicode, quotes and `${{ }}`, 60k/70k chars),
`required: true` with an empty default, environment inputs with a real environment, push-run guards and
expression plants (`inputs.count + 1`, a half-wrapped `if:`, a string input compared with `false`).

Dispatch runs use `harness/q_dispatch.py` (unchanged) with case files `findings/wm_cases_*.json`.

## 1. A required dispatch input with `default: ''` can be omitted in lci; GitHub refuses the dispatch (422)

- OS: both. lci 5b2d0a9.
- Minimal workflow (`fixtures/wm-min-reqdef/.github/workflows/req.yml`):
```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      case: {type: string, default: req}
      tag: {type: string, required: true, default: ''}
jobs:
  release:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::tag=${{ toJSON(inputs.tag) }}"
```
- Steps: `gh workflow run req.yml -R sankalphs/lci-difftest --ref fx/wm-min-reqdef`;
  `lci run --json --event workflow_dispatch --workflow req.yml`.
- Expected (GitHub): `HTTP 422: Required input 'tag' not provided`; no run starts. An empty default is no
  default on GitHub (q.md F4: `default: ''` reads `null`). First seen in wm-disp2 case wm-req-def (input `r`,
  same 422 text with `'r'`).
- Actual (lci, Windows and Linux): exit 0, `ok: true`; both legs pass and print `DIFF::tag=` (the
  `toJSON` text `""` collapses inside the bash double quotes; `null` would print `null`), so `inputs.tag` = `""`.
- Likely cause (same line at 5b2d0a9 and at main f12488c8, so still present): `internal/planner/inputs.go:32`: `in.Required && in.Default == "" && !in.HasDefault`. The
  `HasDefault` test came from Sathvikar01/lci#764 ("an explicit empty default is a default"), which is the
  opposite of GitHub.
- Duplicates: none. Related: #317 (same class for `workflow_call`, a non-empty default), #110 (a required
  input given as `""` runs), Sathvikar01/lci#764 (closed; the fix made this).
- Severity: medium (false green: a release workflow that needs a value runs with `""`; lci also gives no error
  where GitHub refuses the dispatch).
- Minimal confirmation (wm-min-reqdef): case rq-def, GitHub `HTTP 422: Required input 'tag' not provided`
  (no run); lci exit 0, `release` legs pass with `tag=""` on Windows and Linux. Controls match: rq-given
  (`tag=v2`) https://github.com/sankalphs/lci-difftest/actions/runs/47999845251; ctl.yml (`required: true`
  with `default: v1` and boolean `default: false`, nothing given) runs on GitHub with `v1|false`, as lci:
  https://github.com/sankalphs/lci-difftest/actions/runs/47999845315. So only the empty default differs.
  The push run of req.yml gives `tag=null` on both (https://github.com/sankalphs/lci-difftest/actions/runs/47999700093).

## 2. (low) lci accepts dispatch inputs that GitHub refuses as too large (HTTP 422 `inputs are too large`)

- OS: both. lci 5b2d0a9.
- Workflow: `fixtures/wm-disp2/.github/workflows/wm.yml` (string input `s`); minimal: `fixtures/wm-min-big`.
- Minimal workflow (`fixtures/wm-min-big/.github/workflows/big.yml`): push + workflow_dispatch, string inputs
  `case`, `s1`, `s2` (defaults `big`, `a`, `b`); one step prints the lengths of `s1`/`s2` from the payload.
- Steps (case b2): `python -c "import json;print(json.dumps({'case':'b2','s1':'x'*65533}))" > in.json`;
  `gh workflow run big.yml -R sankalphs/lci-difftest --ref fx/wm-min-big --json < in.json`;
  `lci run --json --parallel 1 --event workflow_dispatch --workflow big.yml --inputs @in.json`.
  Or: `python harness/q_dispatch.py wm-min-big findings/wm_cases_big.json`.
- Expected (GitHub): `HTTP 422: inputs are too large.`, no run. 60000 chars is accepted:
  https://github.com/sankalphs/lci-difftest/actions/runs/47999239475 (payload `s` has 60000 chars).
- Actual (lci): exit 0, the run starts and passes with the 70000-char value.
- Likely cause: no size check in `internal/cli/cmd_plan.go:141` `parseInputs` or `internal/planner/inputs.go:23`
  `DispatchInputs` (same at 5b2d0a9 and main f12488c8).
- Severity: low (lci runs a dispatch that GitHub never starts; values this large are rare).
- Duplicates: none. Related: #134 (other GitHub size limits).
- Minimal confirmation (wm-min-big, inputs `case`, `s1`, `s2`): b1 `s1` = 65000 chars (inputs JSON about
  65022 bytes) runs on GitHub, `len=65000|1`, as lci: https://github.com/sankalphs/lci-difftest/actions/runs/47999903523.
  b2 (`s1` 65533 chars), b3 (65534) and b4 (`s1`, `s2` 33000 each: the sum counts) get HTTP 422
  `inputs are too large.` on GitHub; lci runs and passes all three on Windows and Linux. Measured bracket: the
  given values summing to 65002 chars pass; 65535 chars (b2) are refused. The limit is on all inputs together
  (b4: two values of 33000), not per input. The exact rule (characters of values or of the JSON body) is not
  measured.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wm-disp1 (push) | MATCH: both refuse wm.yml (my YAML error: `name: ... (planted bug: ...)`); renamed to wm-disp2 | same |
| wm-arith (push, `${{ inputs.count + 1 }}`) | MATCH: both refuse the file (GitHub 0 jobs, lci `config.workflow_invalid` unexpected '+') | same |
| wm-guard (push) | MATCH | MATCH |
| wm-guard dispatch guard-def, guard-f | #39 only (`deploy-str` skipped per leg) | same |
| wm-disp2 (push) | ADR 0085 only (`sender` absent) | same |
| wm-disp2 dispatch wm-def, wm-typed, wm-crlf, wm-uni, wm-quote, wm-long60, wm-req-given, wm-env-def, wm-env-given | ADR 0085 only (`sender`) | same |
| wm-disp2 dispatch wm-long70 | F2 (GitHub 422) | F2 |
| wm-disp2 dispatch wm-req-def | F1 (GitHub 422) | F1 |
| wm-min-reqdef (push) | MATCH | MATCH |
| wm-min-reqdef dispatch rq-def | F1 (GitHub 422) | F1 |
| wm-min-reqdef dispatch rq-given, ctl-def | MATCH | MATCH |
| wm-min-big (push) | MATCH | MATCH |
| wm-min-big dispatch b1 | MATCH | MATCH |
| wm-min-big dispatch b2, b3, b4 | F2 (GitHub 422) | F2 |
| wm-disp2 dispatch wm-nul | #123 (fixed after 5b2d0a9 by aacebc92) | same |

## Comment candidates

- **#317** (reusable required input with a default): F1 is the workflow_dispatch side. If the orchestrator
  prefers one issue for "required + default", F1 can be a comment there; GitHub differs per trigger
  (dispatch: only an empty default fails, with HTTP 422 before a run; call: any default fails at startup).

## Notes

- The harness push run and every dispatch run used `--parallel 1`.
- Environment `wm-env` was created on sankalphs/lci-difftest for env.yml and deleted at the end.

## Checked and matching

GitHub dispatch runs (wm-disp2): wm-def https://github.com/sankalphs/lci-difftest/actions/runs/47999180764,
wm-typed 47999180749, wm-crlf 47999180819, wm-uni 47999180743, wm-quote 47999180691, wm-long60 47999239475,
wm-req-given 47999241035, wm-env-def 47999241832, wm-env-given 47999281803; push runs 47999020909,
47999020886, 47999020901. Guard: 47999507705 (def), 47999507988 (dry_run=false), push 47998809354.

- Payload file of a dispatch run: top-level keys `inputs/object ref/string repository/object workflow/string`
  (+ `sender` on GitHub only, ADR 0085). Every `inputs` value is a JSON string on both (boolean `"true"`,
  number `"5"`), `ref` = `refs/heads/fx/wm-disp2`, `workflow` = `.github/workflows/wm.yml`,
  `repository.full_name` match. Push payload keys match except `sender`.
- Defaults: block scalar `|` (`"line1\nline2\n"`), folded `>-` (`"a b"`), folded `>` with a blank line
  (`"a\nb\n"`), double-quoted escapes (`"tab\there é"`), single-quoted spaces (`"  pad  "`): same in
  `inputs`, `github.event.inputs` and the payload.
- Values: CR/LF/lone CR (`a\r\nb\rc\n`), unicode (`é😀 U+2028 U+00A0`), quotes/backticks/`$(id)`/`${{ github.sha }}`/`%0A`
  stay text, in the payload and through `env:`; 60000 chars in the payload and in `env:` (Windows too).
- Expressions: `inputs.b == 'true'` false, `inputs.b == true`, `format('{0}', inputs.b)`, `inputs.B` /
  `github.event.inputs.B` / `inputs.DRY_RUN` (case-insensitive lookup), `!github.event.inputs.b` (string
  `"false"` is truthy), `inputs.dry_run == false`, `github.event.inputs.dry_run == 'false'`, `inputs.c == 'RED'`
  (case-insensitive), `contains(inputs.c, 'E')`, `$((n+1))` from `${{ inputs.n }}`: all match, given and default.
- Guards: `if: inputs.dry_run == false` runs on push (`null == false` is true) on both; `if: ${{ inputs.dry_run }} == false`
  always runs on both; `if: github.event.inputs.dry_run == false` never runs on dispatch on both (string vs
  boolean), runs on push on both.
- `${{ inputs.count + 1 }}`: both refuse the file (no `+` operator).
- Boolean given as `1`: GitHub 422 `Provided value '1' for input 'b' not in the list of allowed values`
  (gh workflow run on fx/wm-disp2), lci exit 2 `input b is boolean: "1" is not true or false`. `yes`, `True`
  are in q.md / #111.
- Not rerun (q.md / xp.md matched them): `runs-on: ${{ inputs.runner }}`, matrix from `fromJSON(inputs.oses)`,
  job `continue-on-error: ${{ !inputs.strict }}` (q.md "Ruled out / matched", q-shape s-win2);
  `concurrency.group`, job name, workflow/job/step `env:`, step and job `if:`, local action `with:` (xp.md
  ctx2-f); `fromJSON(inputs.n)` and other number uses differ only by #109 (xp.md F4).
- Environment input: default `wm-env` and given `wm-env` (existing environment) give `"wm-env"` on both.

## Ruled out

- `sender` missing from the lci payload: ADR 0085 (identity only with `--hosted` and a token).
- NUL in a dispatch value (`x\u0000y`, via REST): GitHub cuts the `env:` value at the NUL (`"x"`), the payload
  keeps `"x\u0000y"`. lci 5b2d0a9 cannot start the step; reproduced locally on Windows:
  `##[error]shell bash at C:\Program Files\Git\bin\bash.exe could not start: exec: environment variable contains NUL`.
  Without an `env:` value (req.yml, `r` = `x\u0000y`) lci runs green; not dispatched on GitHub. This is #123
  (closed): the fix aacebc92 (`cutNUL` on every step env, `internal/executor/local.go:209`) is on main after 5b2d0a9.
- Case-different / undeclared names, choice outside options, boolean `yes`/`True`, number forms, empty values,
  26 inputs, run-name: covered by q.md / xp.md (#109, #110, #111, #260, #292).
