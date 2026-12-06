"""Build issues-y.json from the child Y findings (findings/y.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

case_body = f"""## Problem

Every workflow that calls `case()` fails to load in lci. GitHub runs it.

```yaml
on: push
jobs:
  green:
    strategy: {{matrix: {{os: [ubuntu-latest, windows-latest]}}}}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - run: echo "DIFF::green=ok"
  pick:
    strategy: {{matrix: {{os: [ubuntu-latest, windows-latest]}}}}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - env:
          MODE: ${{{{ case(runner.os == 'Windows', 'strict', 'lenient') }}}}
        run: |
          echo "DIFF::mode=$MODE"
          python -c "import os, sys; sys.exit(3 if os.environ['MODE'] == 'strict' else 0)"
        shell: bash
```

- Expected (GitHub, {R}47674723715): `green` passes on both OSes. `pick` prints `mode=lenient` and passes on Ubuntu; it prints `mode=strict` and fails with exit 3 on Windows.
- Actual (lci, Windows and WSL): exit 2, `config.workflow_invalid`, `.github/workflows/ci.yml:22: Unknown Property shell (column 9)`. No job runs. The whole workflow is refused, also the `green` job.

Scope (`lci plan`, one file per place): every place is refused. Step `if` (bare and `${{{{ }}}}`), `env`, `name`, `run`, `with`, `working-directory`, `timeout-minutes`, `continue-on-error`, `shell`; job `if`, `name`, `env`, `outputs`, `timeout-minutes`, `continue-on-error`, `concurrency`, `environment`, `defaults`, `strategy`, `runs-on`, `container`, `services`; workflow `env`, `run-name`, `concurrency`. Errors: `Unknown Function Call case` (job/workflow level) or `Unknown Property run/steps/shell` (step level). A `case()` in a local composite `action.yml` fails that step with `Unknown Function Call case`.

Likely cause: the act schema check in the loader has no `case` function (`nektos/act@v0.2.98/pkg/schema/schema.go:139-153`, `GetFunctions()`). The Sathvikar01/lci#377 fix (`7a83dc3`) added only the evaluator (`internal/expr/rewrite.go:361` `caseCall`). The loader refuses the call before evaluation.

## GitHub behavior to match after the fix

Fixture `y-case`, runs {R}47674731519 and {R}47675748612 (values in `out/y-case/gh.json`):

- The argument count is checked at parse time, also in a step with `if: false` and after `false &&`: 0-2 arguments give `Too few parameters supplied: 'case'` ({R}47674730215); 4 arguments give `Even number of parameters supplied, requires an odd number of parameters: 'case'` ({R}47674725496). `caseCall` defers these errors (`lazyError`), so after a loader-only fix an unreached bad call would pass in lci.
- A predicate that is not a boolean fails the job at run time (`case predicate must evaluate to a boolean value`): `1`, `0`, `'x'`, `'true'`, `''`, `null`, `fromJSON('{{}}')`, `env.FLAG`, a step output `'true'`. `caseCall` matches this.
- Evaluation is lazy: an unchosen value or later predicate with `fromJSON('{{')` is not evaluated.
- `hashFiles()` in a predicate works on GitHub (step `env` and `if`). lci's `evalArg` skips any argument with `hashFiles`, so `caseCall` leaves the call unrewritten; act has no `case`, so this probably still fails after a loader-only fix (not observed).
- Results keep their type: `toJSON` of an array/object result, `case(true, 1.50, 2)` is `1.5`, a `null` default is `null`. `CASE(` works.
- Status functions inside `case` in a step `if:` remove the implicit `success()`: `case(failure(), true, false)` and `case(always(), ...)` run after a failed step.

Related: Sathvikar01/lci#377 (closed; evaluator only)."""

valid_body = f"""lci accepts these workflow values; GitHub refuses the workflow. One case goes the other way (problem 5). All are load-time checks (Windows and WSL `lci plan` give the same result). Fixture `y-keys`, one workflow file per case.

## Problem 1: `concurrency.cancel-in-progress` that is not a boolean

```yaml
on: push
concurrency:
  group: y-k-conc-yes-${{{{ github.sha }}}}
  cancel-in-progress: yes            # also: ${{{{ 'yes' }}}}  and  ${{{{ 1 }}}}
jobs:
  green:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
```

- Expected (GitHub): `yes`: workflow file issue, no jobs ({R}47674738041). `${{{{ 'yes' }}}}`: `Invalid workflow file ... (Line: 5, Col: 23): Unexpected value 'yes'` ({R}47674740553). `${{{{ 1 }}}}`: no jobs, `Error when evaluating 'concurrency'. ... Unexpected value '1'` ({R}47674754082).
- Actual (lci): `lci plan` exit 0; `lci run` exit 0 and the job runs. Same for `on` and for job-level `concurrency` with `yes` / `${{{{ 'yes' }}}}`.
- Likely cause: no type check at load (act's schema takes a string). `internal/runner/control.go:144` `boolValue` errors at run time, but `internal/runner/wfconc.go:59` and `concurrency.go:79` treat that as a coverage gap (ADR 0113), not a failure. Related class: #106.

## Problem 2: `permissions: models: write`

`permissions: {{models: write, contents: read}}` (workflow or job level).

- Expected (GitHub, {R}47674736759): `Invalid workflow file ... Unexpected value 'write'` (`models` is `read` or `none`).
- Actual (lci): plan and run pass. (`models: admin` is refused by both.)
- Likely cause: act's schema (`workflow_schema.json:1311`) gives `models` the type `permission-level-any`; `internal/workflow/load.go:1103` `newPermissions` covers only the scopes act lacks. Matched: `id-token`, `copilot-requests`, `vulnerability-alerts`, `attestations`, unknown scopes.

## Problem 3: `environment` with a non-boolean `deployment` expression, or with no `name`

```yaml
    environment:
      name: y-env
      deployment: ${{{{ 'nope' }}}}     # k-dep-exprstr.yml
---
    environment:
      deployment: false             # k-dep-noname.yml (no name)
```

- Expected (GitHub): `Invalid workflow file ... Unexpected value 'nope'` ({R}47674730849); `(Line: 7, Col: 7): Required property is missing: name` ({R}47674752476).
- Actual (lci): plan and run pass. `environment: {{url: ...}}` and `environment: {{}}` also pass `lci plan` (not run on GitHub).
- Likely cause: `internal/workflow/load.go:880` `environmentDeployments` lets any `${{{{` value pass and then removes the key, so the value is never checked, and nothing requires `name`. Related: Sathvikar01/lci#373.

## Problem 4 (low): `snapshot.version` format not checked

Job with `snapshot: {{image-name: y-img, version: abc}}`.

- Expected (GitHub, {R}47674744190): `Invalid workflow file ... (Line: 7, Col: 7): Expected format '{{major-version}}.*' Actual 'abc'`.
- Actual (lci): plan passes. `validSnapshot` (`internal/workflow/load.go:1146`) accepts any non-empty text.

## Problem 5 (low, reverse): `secrets: Inherit` refused

```yaml
jobs:
  call:
    uses: ./.github/workflows/called.yml
    secrets: Inherit                # also INHERIT
```

- Expected (GitHub, {R}47674754089): valid; `call / inner` passes.
- Actual (lci): exit 2, `k-inh-upper.yml:15: Expected a mapping got scalar (column 14)`.
- Likely cause: act's schema has `"constant": "inherit"` and `Job.InheritSecrets()` compares exactly; lci uses it at `internal/workflow/load.go:549`."""

ghaction_body = f"""## Problem

A step that uses a local JavaScript action and has no `id` gets no `GITHUB_ACTION` env var. GitHub sets `__self`, then `__self_2`, ...

```yaml
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/n          # node20 action: prints process.env.GITHUB_ACTION
        with: {{tag: node_noid_1}}
      - uses: ./.github/actions/n          # no id
        with: {{tag: node_noid_2}}
      - id: named
        uses: ./.github/actions/n
        with: {{tag: node_id}}
      - run: echo "DIFF::run_noid=$GITHUB_ACTION"
        shell: bash
```

- Expected (GitHub, {R}47675741721): `node_noid_1=__self`, `node_noid_2=__self_2`.
- Actual (lci, Windows and WSL): both `<unset>` (not in the process env). `node_id=named` and `run_noid` match.
- Likely cause: `internal/runner/action.go:480-482` sets `files["GITHUB_ACTION"]` only when `ns.id != ""`. Run steps use `lr.actionName` (`leg.go:410`).

Related: #33 (open; `github.action` value of local actions). A fix for #33 should also set this variable. Sathvikar01/lci#128 (closed) fixed only steps with an `id`."""

inherit_body = f"""## Problem

```yaml
# .github/workflows/called-req.yml
on:
  workflow_call:
    secrets:
      Y_NEEDED:
        required: true
jobs:
  inner:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
# .github/workflows/k-inh-req.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/called-req.yml
    secrets: inherit
```

The repository has no secret `Y_NEEDED`; run lci with no `--secret`.

- Expected (GitHub, {R}47674753953): `call / inner` fails: `Error when evaluating 'secrets'. .github/workflows/k-inh-req.yml (Line: 14, Col: 11): Secret Y_NEEDED is required, but not provided while calling.`
- Actual (lci): `call/inner` passes and `result.missing_secrets` is `[]`. A green run that GitHub fails. (Without a `secrets:` key, both sides refuse the workflow.)
- Likely cause: `internal/workflow/call.go:181-183` returns early when `j.InheritSecrets` is set, before the required-secret loop at `:189-193`. Nothing checks the required secret against the secrets lci has at run time. It should at least appear in `missing_secrets`.

Related: Sathvikar01/lci#626 (closed; `missing_secrets` for nested calls)."""

debug_body = f"""## Problem

lci has no way to run a job in debug mode. `runner.debug`, `RUNNER_DEBUG` and the `debug` key of `runner` are never set, so scripts and actions that branch on debug (`core.isDebug()`, `if: runner.debug == '1'`) cannot be tested locally.

```yaml
    steps:
      - run: |
          echo "DIFF::runner_debug=${{{{ runner.debug }}}}"
          echo "DIFF::RUNNER_DEBUG=${{RUNNER_DEBUG:-unset}}"
        shell: bash
```

- Expected (GitHub, rerun with debug logging, {R}47674737652/attempts/2): `runner.debug` is `1`, `RUNNER_DEBUG=1` in run steps, and `toJSON(runner)` has the key `debug`. GitHub also turns it on with a secret or variable `ACTIONS_STEP_DEBUG` / `ACTIONS_RUNNER_DEBUG` = `true` (not tested here). Attempt 1 (no debug) matches lci.
- Actual (lci): no flag sets it. `lci run --secret ACTIONS_STEP_DEBUG,ACTIONS_RUNNER_DEBUG` with both `true` still gives an empty `runner.debug` and no `RUNNER_DEBUG`.
- Likely cause: no debug handling (`grep -ri "RUNNER_DEBUG\\|ACTIONS_STEP_DEBUG" internal docs` finds nothing).

Suggestion: honor `ACTIONS_STEP_DEBUG` / `ACTIONS_RUNNER_DEBUG` from `--secret`/`--var`, or add a `--debug` flag."""

issues = [
    {'key': 'y1-case-load', 'fx': 'y-min-case',
     'title': 'Every workflow that calls case() is refused at load (Unknown Function Call case); GitHub runs it',
     'body': case_body},
    {'key': 'y2-load-validation', 'fx': 'y-keys',
     'title': 'Workflow validation gaps: non-boolean cancel-in-progress, models: write, environment deployment expression / no name, snapshot.version pass in lci; secrets: Inherit refused',
     'body': valid_body},
    {'key': 'y7-github-action-noid', 'fx': 'y-min-ghaction',
     'title': 'Local JavaScript action step without id gets no GITHUB_ACTION env var; GitHub sets __self, __self_2',
     'body': ghaction_body},
    {'key': 'y8-inherit-required-secret', 'fx': 'y-keys',
     'title': 'secrets: inherit skips the called workflow required-secret check: lci passes, GitHub fails the called job',
     'body': inherit_body},
    {'key': 'y9-debug-mode', 'fx': 'y-runenv', 'label': 'enhancement',
     'title': 'No debug mode: runner.debug / RUNNER_DEBUG never set, ACTIONS_STEP_DEBUG / ACTIONS_RUNNER_DEBUG ignored',
     'body': debug_body},
]
json.dump(issues, open('issues-y.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
