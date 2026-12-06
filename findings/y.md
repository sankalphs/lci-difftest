# Findings: prefix y (newer expression functions, runner context and env, newer workflow keys)

lci version: Windows `lci 0.0.0-dev+1bd0c06`, WSL build `bfbcbe4` (same tree).
Harness: `python harness/difftest.py all <fixture>`. Multi-file fixtures (`y-keys`, the `ar-*` files of `y-case`)
are compared per file with `python findings/y_files.py local <fixture> plan` (one workflow per temp repo, Windows,
`--os-policy all`) and `python findings/y_files.py gh <fixture>` (one GitHub run per file). #49 stops a whole
`lci run` at the first invalid file, so the harness `all` result is not used for these.
GitHub error texts come from the public run pages (`gh run view` does not print them).

## 1. Every workflow that uses `case()` is invalid in lci; GitHub runs it

- OS: both (loader; same error on Windows and WSL).
- lci version: 1bd0c06 / bfbcbe4.
- Minimal workflow (`fixtures/y-min-case`):

```yaml
on: push
jobs:
  green:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::green=ok"
  pick:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - env:
          MODE: ${{ case(runner.os == 'Windows', 'strict', 'lenient') }}
        run: |
          echo "DIFF::mode=$MODE"
          python -c "import os, sys; sys.exit(3 if os.environ['MODE'] == 'strict' else 0)"
        shell: bash
```

- Steps: `python harness/difftest.py all y-min-case` (or `lci plan --json` in a repo with this file).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47674723715): `green` succeeds on both.
  `pick` prints `mode=lenient` and passes on Ubuntu. It prints `mode=strict` and fails with exit 3 on Windows.
- Actual (lci, both OSes): exit 2, `config.workflow_invalid`, `.github/workflows/ci.yml:22: Unknown Property shell (column 9)`.
  No job runs.
- Scope (Windows `lci plan`, one file per place, `case(true, 'a', 'b')` or a boolean/number form):
  every place is invalid. This includes step `if` (bare and `${{ }}`), `env`, `name`, `run`, `with`,
  `working-directory`, `timeout-minutes`, `continue-on-error` and `shell`. It also includes job `if`, `name`, `env`,
  `outputs`, `timeout-minutes`, `continue-on-error`, `concurrency`, `environment`, `defaults`, `strategy`,
  `runs-on`, `container` and `services`. Workflow `env`, `run-name` and `concurrency` are invalid too.
  Errors are `Unknown Function Call case` (job/workflow level) or `Unknown Property run/steps/shell` (step level).
  A `case()` call in the steps of a local composite `action.yml` fails that step with
  `config.workflow_invalid: ...action.yml ... Unknown Function Call case`.
- Likely cause: the act schema check in the loader has no `case` function:
  `nektos/act@v0.2.98/pkg/schema/schema.go:139-153` (`GetFunctions()`, then `Unknown Function Call`).
  The #377 fix (`7a83dc3`) added only the evaluator (`internal/expr/rewrite.go:361` `caseCall`). The loader still
  refuses the call before evaluation.
- Duplicate check: Sathvikar01/lci#377 "Workflows that use the GitHub Actions case function fail to load" is
  CLOSED. Its fix does not cover loading: the bug is still present at 1bd0c06. No open issue.
- GitHub reference behavior for the fix (`fixtures/y-case`, runs 47674731519 and the `ar-*` runs; the second
  `case.yml` run is in "Fixtures run"):
  - Argument count is checked when the workflow is parsed, also in a step with `if: false` and after `false &&`:
    - 0, 1 or 2 arguments: `Too few parameters supplied: 'case'` (e.g. run 47674730215, `ar-a2-skip`).
    - 4 arguments: `Even number of parameters supplied, requires an odd number of parameters: 'case'` (run 47674725496).
    - Not observed, from reading the code: `caseCall` defers these errors with `lazyError`. After a loader-only fix,
      an unreached bad call would then pass in lci.
  - A predicate that is not a boolean fails the job at run time:
    `The template is not valid. ... case predicate must evaluate to a boolean value`.
    This happens for `1`, `0`, `'x'`, `'true'`, `''`, `null`, `fromJSON('{}')`, `env.FLAG` (`'true'`), a step
    output `'true'`, and a later predicate `'str'` after `false`. It also happens in a step `if:` (`i_pred_*`).
    lci's `caseCall` matches this design.
  - Lazy evaluation: an unchosen value, default or later predicate with `fromJSON('{')` is not evaluated
    (`r_lazy_*` succeed). A non-boolean predicate after a true predicate is not checked (`r_pred_after_true` = `a`).
  - `hashFiles()` in a predicate works in step `env` and `if` (`r_hash`, `r_hash2`, `i_hash`). Not observed, from
    reading the code: lci's `evalArg` skips any argument with `hashFiles`, so `caseCall` leaves the call unrewritten.
    act has no `case`, so this case would probably still fail after a loader-only fix.
  - The server accepts `case()` in `run-name` and workflow `env`. My first `case.yml` had other errors (`+`, `runner` in job
    `env`), and the parse error listed only those.
  - The fixed `case.yml` runs on GitHub (run 47675748612).
    - Places that work: step `env`, `name`, `if` (bare and `${{ }}`), `with` (local composite),
      `working-directory`, `timeout-minutes` and `continue-on-error`. Also job `name`, `if`, `env`, `outputs`,
      `timeout-minutes`, `continue-on-error`, `runs-on`, `strategy.matrix` (via `fromJSON`) and `concurrency.group`,
      and workflow `env`.
    - Results keep their type: `toJSON` of an array/object result is the array/object, `case(true, 1.50, 2)` is
      `1.5`, and the `null` default is `null`. `CASE(`/`Case (` work, `matrix.case`/`env.case` are plain names, and
      `if: ${{ case(true, 'false', 'x') }}` runs (a non-empty string).
    - Status functions inside `case` in a step `if:` remove the implicit `success()`:
      `case(failure(), true, false)`, `case(always(), ...)` and `case(true, failure(), false)` run after a failed step.
      `case(success(), ...)` does not run.
    - These values are in `out/y-case/gh.json` (`vals U`/`vals W`) as a reference for the fix.

## 2. `concurrency.cancel-in-progress` that is not a boolean passes in lci; GitHub refuses the workflow

- OS: both (Windows `lci plan` and `lci run`; WSL `lci plan` via `findings/y_wsl_plan.sh` gives the same exit 0).
- Minimal workflows (`fixtures/y-keys/.github/workflows/k-conc-cip-*.yml`):

```yaml
on: push
concurrency:
  group: y-k-conc-yes-${{ github.sha }}
  cancel-in-progress: yes            # also: ${{ 'yes' }}  and  ${{ 1 }}
jobs:
  green:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
```

- Expected (GitHub):
  - `yes`: failure with no jobs, a workflow file issue (run 47674738041). The run page did not load its error text
    after two tries.
  - `${{ 'yes' }}`: `Invalid workflow file ... (Line: 5, Col: 23): Unexpected value 'yes'` (run 47674740553).
  - `${{ 1 }}`: no jobs, `evaluate plan concurrency: Error when evaluating 'concurrency'. ... Unexpected value '1'`
    (run 47674754082).
- Actual (lci): `lci plan` exit 0. `lci run` exit 0, and the job runs. This also holds for `cancel-in-progress: on` and for a job-level
  `concurrency` with `yes` or `${{ 'yes' }}`.
- Likely cause: there is no type check of `cancel-in-progress` at load (act's schema takes a string). At run time,
  `internal/runner/control.go:144` `boolValue` returns an error for these values. `internal/runner/wfconc.go:59` and
  `concurrency.go:79` then seem to treat it as a coverage gap (ADR 0113), not as a failure.
- Duplicate check: none. Related class: #106 (`continue-on-error: yes/on` accepted).

## 3. `permissions: models: write` passes in lci; GitHub refuses it (`models` is read or none)

- OS: both (loader; Windows and WSL `lci plan` give the same result).
- Minimal workflow (`k-perm-models-write.yml`): `permissions: {models: write, contents: read}` with one job.
- Expected (GitHub, run 47674736759): `Invalid workflow file ... Unexpected value 'write'`.
- Actual (lci): plan and run pass (exit 0). The same happens in a job-level `permissions: {models: write}`.
  `models: admin` is refused by both sides.
- Likely cause: act's schema (v0.2.98, `pkg/schema/workflow_schema.json:1311`) gives `models` the type
  `permission-level-any`. `internal/workflow/load.go:1103`
  `newPermissions` covers only the scopes that act lacks.
- Matched (not reported): `models: read/none`, `attestations: read/write/none`, `id-token: write/none`
  (`read` refused by both), `artifact-metadata: read/write`, `code-quality: read`, `copilot-requests: write`
  (`read` refused by both), `vulnerability-alerts: read` (`write` refused by both), `drives: read`, an unknown
  scope (refused by both), job-level `models: read` and `id-token: write`.
- Duplicate check: none (`permissions models`).

## 4. `environment` with a non-boolean `deployment` expression, or with no `name`, passes in lci; GitHub refuses it

- OS: both (loader; Windows and WSL `lci plan` give the same result).
- Minimal workflows:

```yaml
    environment:
      name: y-env
      deployment: ${{ 'nope' }}     # k-dep-exprstr.yml
---
    environment:
      deployment: false             # k-dep-noname.yml (no name)
```

- Expected (GitHub):
  - `k-dep-exprstr`: `Invalid workflow file ... Unexpected value 'nope'` (run 47674730849).
  - `k-dep-noname`: `Invalid workflow file ... (Line: 7, Col: 7): Required property is missing: name` (run 47674752476).
- Actual (lci): plan and run pass. `environment: {url: ...}` and `environment: {}` without `name` also pass
  `lci plan`. I did not run those two on GitHub.
- Likely cause: `internal/workflow/load.go:880` `environmentDeployments`:
  - It lets any value with `${{` pass ("an expression is evaluated later") and then removes the key, so the value is never checked.
  - After the key is removed, the environment mapping has no `name`, and nothing requires one.
- Matched: `deployment: false/True` and `${{ github.ref == 'x' }}` (valid on both). Flow form and `url` + `deployment` are valid on both.
  `'false'`, `no`, `~` and `0` are refused by both.
- Duplicate check: Sathvikar01/lci#373 (closed; `deployment: false` was refused, which is now fixed). No other match.

## 5. `secrets: Inherit` (not lower case) is refused by lci; GitHub accepts it and passes all secrets

- OS: both (loader; Windows and WSL `lci plan` give the same result).
- Minimal workflow (`k-inh-upper.yml`):

```yaml
jobs:
  call:
    uses: ./.github/workflows/called.yml
    secrets: Inherit
```

- Expected (GitHub, run 47674754089): valid. `call / inner` succeeds.
- Actual (lci): exit 2, `k-inh-upper.yml:15: Expected a mapping got scalar (column 14)`. `INHERIT` gives the same.
- Likely cause: act's schema has `"constant": "inherit"` (`workflow_schema.json:1503`), and act's
  `Job.InheritSecrets()` (`pkg/model/workflow.go:266`) decodes the scalar for an exact compare. lci uses that result at
  `internal/workflow/load.go:549`.
- Matched: `secrets: inherit` (valid; the called job runs) and `secrets: inherit` on a job without `uses` (refused by
  both). A required called secret and no `secrets:` key: refused by both (GitHub `startup_failure`). A required
  called secret with `inherit`: see finding 8.
- Duplicate check: none (`secrets inherit`: only nested-call leaks #542/#626, closed).
- Severity: low.

## 6. (low) `snapshot.version` is not checked; GitHub needs `{major-version}.*`

- OS: both (loader; Windows and WSL `lci plan` give the same result).
- Minimal workflow (`k-snap-verbad.yml`): job with `snapshot: {image-name: y-img, version: abc}`.
- Expected (GitHub, run 47674744190):
  `Invalid workflow file ... (Line: 7, Col: 7): Expected format '{major-version}.*' Actual 'abc'`.
- Actual (lci): plan passes. `validSnapshot` (`internal/workflow/load.go:1146`) accepts any non-empty text and then
  removes the key.
- Notes: a valid `snapshot` gives `startup_failure` on GitHub ("`snapshot` is not supported for personal
  repositories", runs 47674765637 and 47674757183). This is a platform limit, not compared.
  Bad shapes (unknown key, no `image-name`, empty) are refused by both. `snapshot: 5` and `snapshot: ${{ ... }}`
  pass lci and get the same personal-repository `startup_failure` on GitHub, so their validity is not known.
- Duplicate check: Sathvikar01/lci#811 (closed, snapshot blocked planning). No match for the version format.

## 7. A local node action step without `id` gets no `GITHUB_ACTION`; GitHub sets `__self`, `__self_2`, ...

- OS: both.
- Minimal workflow (`fixtures/y-min-ghaction`): a local `node20` action that prints `process.env.GITHUB_ACTION`.

```yaml
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/n          # no id
        with: {tag: node_noid_1}
      - uses: ./.github/actions/n          # no id
        with: {tag: node_noid_2}
      - id: named
        uses: ./.github/actions/n
        with: {tag: node_id}
      - run: echo "DIFF::run_noid=$GITHUB_ACTION"
        shell: bash
```

- Steps: `python harness/difftest.py all y-min-ghaction`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47675741721):
  `node_noid_1=__self` and `node_noid_2=__self_2`. Both sides match for `node_id=named` and `run_noid`.
- Actual (lci, Windows and WSL): `node_noid_1=<unset>` and `node_noid_2=<unset>`. The variable is not in the process env.
  `y-runenv` shows the same: `js_GITHUB_ACTION` GitHub `set`, lci `unset`.
- Likely cause: `internal/runner/action.go:480-482` sets `files["GITHUB_ACTION"]` only when `ns.id != ""`. A step
  without `id` gets nothing. Run steps use `lr.actionName` (`leg.go:410`), which gives `__run`.
- Duplicate check:
  - sankalphs/lci#33 (OPEN) covers `github.action` of a local action (`__run_N`, not `__self`), not the missing env var.
  - Sathvikar01/lci#128 "Local JavaScript actions do not receive GITHUB_ACTION" is CLOSED. Its fix covers only steps
    with an `id`.
  - A fix for #33 should also set this variable.

## 8. A called workflow's required secret is not checked under `secrets: inherit`: lci passes, GitHub fails the called job

- OS: both (`internal/workflow/call.go`; checked with Windows `lci run`, the same loader in WSL).
- Minimal workflow (`k-inh-req.yml` + `called-req.yml`; the repository has no secret `Y_NEEDED`):

```yaml
# called-req.yml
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
# k-inh-req.yml
jobs:
  call:
    uses: ./.github/workflows/called-req.yml
    secrets: inherit
```

- Expected (GitHub, run 47674753953): `call / inner` fails with
  `Error when evaluating 'secrets'. .github/workflows/k-inh-req.yml (Line: 14, Col: 11): Secret Y_NEEDED is required,
  but not provided while calling.`
- Actual (lci, no `--secret`): `call/inner` succeeds and `result.missing_secrets` is `[]`. Without `secrets:`, both sides
  refuse the workflow (`k-inh-req-none`).
- Likely cause: `internal/workflow/call.go:181-183` returns early when `j.InheritSecrets` is set, before the
  required-secret loop at `:189-193`. At run time, nothing checks the required secret against the secrets that lci has.
- Duplicate check: none (`required secret inherit`, `secret is required`). Sathvikar01/lci#626 (closed) is about
  `missing_secrets` for nested calls.

## 9. (low) lci has no debug mode: `runner.debug`, `RUNNER_DEBUG` and the `runner.debug` key are never set

- OS: both.
- Workflow: `fixtures/y-runenv`, job `dbg` and `envnames` (prints `toJSON(runner)` keys, `runner.debug`, `RUNNER_DEBUG`).
- Expected (GitHub, the same run rerun with debug logging: https://github.com/sankalphs/lci-difftest/actions/runs/47674737652/attempts/2):
  - `runner.debug` is `1`, `RUNNER_DEBUG=1` in run steps, and `toJSON(runner)` has the keys
    `arch,debug,environment,name,os,temp,tool_cache,workspace`.
  - GitHub also turns this on with a secret or variable `ACTIONS_STEP_DEBUG`/`ACTIONS_RUNNER_DEBUG` = `true`. That
    was not tested, because the repo is shared.
  - Attempt 1 (no debug) matches lci: no `debug` key, `RUNNER_DEBUG` unset.
- Actual (lci): no flag sets debug. `lci run --secret ACTIONS_STEP_DEBUG,ACTIONS_RUNNER_DEBUG` with both set to `true`
  (local, Windows) still gives `runner.debug` empty and `RUNNER_DEBUG` unset. Scripts and actions (`core.isDebug()`)
  that branch on debug cannot be tested locally.
- Likely cause: there is no debug handling (`grep -ri "RUNNER_DEBUG\|ACTIONS_STEP_DEBUG" internal docs` finds nothing).
- Duplicate check: none (`debug`). This may be an enhancement; the orchestrator can decide.

## Ruled out (not reported)

- `y-runenv` (`--hosted`), env names in run steps, a node action, a composite action, and an `id-token: write` job:
  - Runner internals or services that lci does not have (ADR 0032/0082/0085). GitHub sets `ACTIONS_ORCHESTRATION_ID`,
    `ACTIONS_RUNNER_ACTION_ARCHIVE_CACHE`, `ACTIONS_RUNNER_RETURN_JOB_RESULT_FOR_HOSTED` and `RUNNER_TRACKING_ID`.
    In node actions it also sets `ACTIONS_RUNTIME_TOKEN/URL`, `ACTIONS_RESULTS_URL`, `ACTIONS_CACHE_URL`,
    `ACTIONS_CACHE_SERVICE_V2` and `ACTIONS_CACHE_MODE`. With `id-token: write` it sets
    `ACTIONS_ID_TOKEN_REQUEST_URL/TOKEN` (no OIDC provider locally). lci sets none of these.
  - `GITHUB_RETENTION_DAYS` is unset in lci: same as `github.retention_days` (m.md, design).
  - `GITHUB_HEAD_REF`/`GITHUB_BASE_REF` unset: #58. `GITHUB_ACTION_REF`/`GITHUB_ACTION_REPOSITORY` unset where
    GitHub has empty: trivial (c.md).
  - `GITHUB_ACTOR`, `GITHUB_TRIGGERING_ACTOR`, `GITHUB_ACTOR_ID`, `GITHUB_REPOSITORY_ID` and
    `GITHUB_REPOSITORY_OWNER_ID` are unset in the harness runs. `internal/runner/env.go:263-271` sets them only when the
    identity lookup gives a value, and the harness clone had none. This is environment, not compared further.
  - Windows `temp_in_runner_workspace_parent` False under `--hosted`: the runner layout is Linux/macOS only (ADR 0083).
- Matched in `y-runenv` (both OSes):
  - `toJSON(runner)` keys (`arch,environment,name,os,temp,tool_cache,workspace`; no `debug` key without debug).
  - `runner.*` equals `RUNNER_*`, and `CI` and `GITHUB_ACTIONS` are `true`.
  - `RUNNER_TEMP` entries at job start (`G.py,_github_workflow,_runner_file_commands`), and the workspace is empty at
    job start. A file in `RUNNER_TEMP` does not leak to the next job, and the tool cache exists.
  - Job `env:` `ACTIONS_STEP_DEBUG`/`ACTIONS_RUNNER_DEBUG: 'true'` does not turn on debug on either side
    (`runner.debug` empty, `RUNNER_DEBUG` unset).
- Debug mode: see finding 9.
- `snapshot` on GitHub: personal repositories refuse it (`startup_failure`). This is a platform limit.
- `workflow_dispatch` input type `environment`: covered by q.md (ADR 0106).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| y-case (case.yml, risky.yml, 15 `ar-*` files) | lci exit 2 (finding 1; #49) | lci exit 2 (finding 1) | first 47674729080 (my errors), fixed 47675748612; risky 47674731519 / 47675748615; `ar-*` 47674716217..47674731572 |
| y-min-case | lci exit 2 (finding 1) | lci exit 2 (finding 1) | 47674723715 |
| y-keys (51 one-job files, per file with `findings/y_files.py`) | validity: 38 match, 8 diffs (findings 2-6); 5 valid-shape `snapshot` files are personal-repo `startup_failure` (not compared). Job results (`lci run` per file) of the 24 files valid on both sides: 23 match (ignoring job-name noise: matrix `mx (true)` vs `mx`, the lci caller entry `call`), `k-inh-req` differs (finding 8) | `lci plan` per file for the 8 diff files: same as Windows (`y_wsl_plan.sh`) | 51 runs, `out/y-keys/files-gh.json` |
| y-runenv (`--hosted`) | design and internal diffs only (see Ruled out) + `js_GITHUB_ACTION` (finding 7) | same | 47674737652 (attempt 2 with debug: finding 9) |
| y-min-ghaction | 2 diffs (finding 7) | 2 diffs (finding 7) | 47675741721 |
