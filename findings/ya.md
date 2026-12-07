# YA: context fields fuzz (github.*, runner.*, job.*, strategy.*, steps.*, needs.*, default env)

lci version: `0.0.0-dev+5b2d0a9` (Windows and WSL).

Method: `fixtures/ya-ctx/ctx.py` reads `toJSON(<context>)` from env vars and prints one `DIFF::` marker per key:
the value for keys that must be equal, else the shape (`sha40`, `digits`, `winpath`, `posix`, `empty`, `num`,
`bool`, `obj{keys}`, ...). It also prints default env var shapes (GITHUB_*, RUNNER_*, ACTIONS_*, CI), context vs env
equality (`github.X == GITHUB_X`, `runner.X == RUNNER_X`), and the event file vs `github.event`. About 90
expression cases test types and coercion of context values (`toJSON(github.run_number)`, `github.run_attempt == 1`,
`github.ref_protected == 'false'`, case-insensitive names, unknown keys).

## F1: Filters on `steps` and `needs` keep entries without the property (`null`/`""`), and `.*` after them gives the objects, not their values

- Severity: medium. `contains(needs.*.outputs.x, '')`, `join(steps.*.outputs.v, ',')` and `toJSON(...)` give other
  results than on GitHub, so an `if:` can take the other branch.
- OS: both (Windows and WSL). lci `0.0.0-dev+5b2d0a9`.
- Duplicate check: none. #65 is the order of `X.*` (also seen here: `+one` on Windows, `one+` on Linux, Go map order).
  #92 is `[*]`. `Sathvikar01/lci` #446 is a property read on an array without `.*`. m-fn found no diff because its
  filters read `fromJSON(...)` data; that path is correct.

Minimal workflow (`fixtures/ya-min-filter2/.github/workflows/f.yml`, shortened):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest   # matrix ubuntu-latest + windows-latest in the fixture
    outputs:
      x: one
    steps:
      - id: s1
        shell: bash
        run: echo "v=1" >> "$GITHUB_OUTPUT"
      - id: s2               # no outputs
        shell: bash
        run: echo none
      - shell: bash
        env:
          P1: ${{ toJSON(steps.*.outputs.v) }}
          P2: ${{ join(steps.*.outputs.v, '+') }}
          P3: ${{ toJSON(steps.*.nope) }}
          P4: ${{ toJSON(steps.*.outputs.*) }}
          P5: ${{ toJSON(fromJSON(toJSON(steps)).*.outputs.v) }}
          P6: ${{ contains(steps.*.outputs.v, '') }}
        run: for v in P1 P2 P3 P4 P5 P6; do echo "DIFF::$v=${!v}"; done
  b:
    runs-on: ubuntu-latest
    steps: [{run: echo b}]
  c:
    needs: [a, b]
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          N1: ${{ toJSON(needs.*.outputs.x) }}
          N2: ${{ join(needs.*.outputs.x, '+') }}
          N3: ${{ contains(needs.*.outputs.x, '') }}
          N4: ${{ toJSON(needs.*.outputs.*) }}
          N5: ${{ toJSON(needs.*.nope) }}
        run: for v in N1 N2 N3 N4 N5; do echo "DIFF::$v=${!v}"; done
```

Steps: `python harness/difftest.py all ya-min-filter2` (or `lci run --json` in a repo with this file, then
`lci logs a`).

| case | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/47778742341) | lci (Windows and Linux) |
|---|---|---|
| P1 `toJSON(steps.*.outputs.v)` | `["1"]` | `["1",null]` |
| P2 `join(steps.*.outputs.v, '+')` | `1` | `1+` (Linux) / `+1` (Windows) |
| P3 `toJSON(steps.*.nope)` | `[]` | `["",""]` |
| P4 `toJSON(steps.*.outputs.*)` | `["1"]` | `[{"v":"1"},{}]` |
| P5 `fromJSON(toJSON(steps)).*.outputs.v` | `["1"]` | `["1"]` (match) |
| P6 `contains(steps.*.outputs.v, '')` | `false` | `true` |
| N1 `toJSON(needs.*.outputs.x)` | `["one"]` | `["one",null]` |
| N2 `join(needs.*.outputs.x, '+')` | `one` | `one+` / `+one` |
| N3 `contains(needs.*.outputs.x, '')` | `false` | `true` |
| N4 `toJSON(needs.*.outputs.*)` | `["one"]` | `[{"x":"one"},{}]` |
| N5 `toJSON(needs.*.nope)` | `[]` | `["",""]` |

- Expected (GitHub): a filter picks a property only from the items that have it; `.*` on a filtered array of
  objects gives their values.
- Actual (lci): every item gives a value (`null` for a missing map key, `""` for a missing struct field), and a
  second `.*` returns the objects unchanged.
- First seen in `ya-filt` (`F04`, `F05`) and `ya-min-filter` (`FH`, `FI`, `NA`, `NB`); generic `fromJSON` filters
  (`FA`-`FL`: missing keys, nested `.*`, mixed items) match GitHub.
- Likely cause: lci's own filter code (`internal/expr/rewrite.go:1388` `filterStart`, `:1423` `flattenItems`,
  `:1442` `pickProperty`) handles only JSON data (`map[string]any`, `[]any`, `map[string]string`). `steps`
  (`map[string]*StepResult`) and `needs` (structs) are "not JSON data", so the expression falls back to act's
  `internal/act/exprparser/interpreter.go:304-316` (slice branch appends every `getPropertyValue` result, also
  `nil`) and `:329-342` (map branch, Go map order). The struct branch (`:270-271`) gives `""` for a missing field.
  A `.*` after a filter (`evaluateArrayDeref`, `:242`) does not flatten.

## F2: (low) `github.workflow` / `GITHUB_WORKFLOW` keep blanks around the workflow `name`, and a non-string `name` is canonicalized

- OS: both. lci `0.0.0-dev+5b2d0a9`.
- Duplicate check: none for the workflow name. Related, other fields: #204 (step/job name edge cases, trailing
  spaces), #258 (number filter pattern canonicalized), #284 (hex/octal), #283 (YAML source text).

Minimal workflow (`fixtures/ya-min-wfname`, one file per case):

```yaml
name: "  ya  sp  "          # other files: "\tya tab\t", 123.0, 0x1F, True, 1e3, 007
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: echo "DIFF::sp=[$GITHUB_WORKFLOW]|[${{ github.workflow }}]"
```

| name | GitHub | lci (Windows and Linux) | GitHub run |
|---|---|---|---|
| `"  ya  sp  "` | `ya  sp` | `  ya  sp  ` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318724 |
| `"\tya tab\t"` | `ya tab` | `\tya tab\t` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318783 |
| `123.0` | `123.0` | `123` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318788 |
| `0x1F` | `0x1F` | `31` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318947 |
| `True` | `True` | `true` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318751 |
| `1e3` | `1e3` | `1000` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318701 |
| `007` | `007` | `7` | https://github.com/sankalphs/lci-difftest/actions/runs/47778318818 |

- Match: `name: ''` (path, `ya-wn-empty`), `'007'` quoted, plain trailing blanks, `"a\nb"`, and no `name:`.
- Expected (GitHub): the scalar's source text, trimmed. Actual (lci): the decoded value, not trimmed.
- Impact: `concurrency: group: ${{ github.workflow }}-...` and scripts that read `GITHUB_WORKFLOW` see another
  text. Low.
- Likely cause: `internal/workflow/load.go:450` takes `aw.Name` from act's decoded model (no trim, and the YAML
  scalar is decoded as a typed value first).
- First seen in `ya-wn-num` (`123.0`) and `ya-wn-space`.

## Comment on #207: `toJSON(steps.<id>.<unknown>)` and `toJSON(github.action_path)` are `""`; GitHub gives `null`

New evidence for #207 (same struct-field cause). Fixture `ya-ctx`, job `ctx`, both OSes.

```yaml
      - id: ok
        shell: bash
        run: echo "o=1" >> "$GITHUB_OUTPUT"
      - shell: bash
        run: |
          echo 'DIFF::a=${{ toJSON(steps.ok.nope) }}'
          echo 'DIFF::b=${{ toJSON(github.action_path) }}'
```

- GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/47777308408): `a=null`, `b=null`
  (`toJSON(github)` in a run step has no `action_path` key).
- lci: `a=""`, `b=""` (`toJSON(github)` has `action_path: ""`, also `job_name`, `runner_perflog`, `runner_tracking_id`).
- These match GitHub (`null`): `steps.nope`, `steps.ok.outputs.nope`, `runner.nope`, `strategy.nope`, `needs.nope`,
  `inputs.nope`, `vars.nope`, `env.nope`, `github.event.nope`, `secrets.NOPE`, `github.run_number.foo`.
- Likely cause: as #207, `internal/act/exprparser/interpreter.go` `getPropertyValue` struct branch (StepResult and
  GithubContext are structs).

