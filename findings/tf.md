# TF findings: job `environment:` (forms, name/url expressions, vars/secrets precedence, reusable, matrix, concurrency)

lci build: 5b2d0a9 (Windows `lci`, WSL `~/.local/bin/lci`). Driver: `python findings/tf_tool.py all <fixture>` (one lci run
at a time, private `LCI_STATE_DIR`/`LCI_ACTIONS_DIR`/`DIFFTEST_WORK` under %TEMP%/tf-* and /tmp/tf-*; harness `all` runs the
Windows and WSL legs at the same time, so it was not used).

GitHub setup (all deleted at the end, see Notes): environments `tf-a` (var TF_V=env-a, TF_ONLY=only-a, secret
TF_S=dummy-env-a) and `tf-b` (var TF_V=env-b, secret TF_S=dummy-env-b); repo var TF_V=repo-v, TF_R=repo-only, repo secret
TF_S=dummy-repo. lci mirror: fixture `.lci.yml` `vars:` (repo values) and `secret_file: tf.secrets` (repo value). lci has no
per-environment vars/secrets (ARCHITECTURE.md:129), so only the repo level is mirrored.

## 1. Job `environment:` name expression that fails (fromJSON error, object, array) runs green in lci; GitHub fails the job before start ("Error when evaluating 'environment'")

- OS: both (Windows and WSL). lci 5b2d0a9. Main 4e2d132b still has it (see Likely cause).
- Minimal fixture: `fixtures/tf-min-envname` (both OS legs; GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48277797224:
  `mk` legs pass, no `x` job, `after` prints `x_result=failure`; lci exit 0 on Windows and WSL, `x` success, `x_result=success`).
  Literal form `fixtures/tf-err/.github/workflows/n-lit.yml`, run-time `n-needs.yml`:

```yaml
on: push
jobs:
  x:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    environment: ${{ fromJSON('{') }}          # n-needs.yml: ${{ fromJSON(needs.mk.outputs.bad) }}, bad = '{'
    steps:
      - shell: bash
        run: echo "DIFF::ran=1"
  after:                                         # n-needs.yml
    needs: x
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::x_result=${{ needs.x.result }}"
```

- Repro: `python findings/tf_tool.py all tf-min-envname` (or `lci run --json` in a clone of `fx/tf-min-envname`).
- Expected (GitHub): the run fails; job `x` is never created (no job, no steps; the run page shows
  `Error when evaluating 'environment' for job 'x'. .github/workflows/n-lit.yml (Line: 9, Col: 18): Error from function 'fromJSON': Expected string but encountered: 'EOF'. Located at line 1 position 2 within JSON.`);
  `needs.x.result` is `failure`.
  n-lit https://github.com/sankalphs/lci-difftest/actions/runs/48276172116 , n-needs (run-time value from `needs`)
  https://github.com/sankalphs/lci-difftest/actions/runs/48276172103 (`after` prints `DIFF::x_result=failure`).
- Actual (lci, both hosts): `x` runs its steps and passes (`DIFF::ran=1`), `after` prints `x_result=success`; only the
  documented environment warning is listed (`n-lit.yml/x uses environment ${{ fromJSON('{') }}: ...`), no gap: false green.
- More GitHub runs (fixture `tf-err2`), lci runs each job green on both hosts:
  - object name `${{ fromJSON('{"a":"tf-o"}') }}`: `Unexpected value 'a' ... Required property is missing: name` (GitHub reads
    an object as the mapping form) https://github.com/sankalphs/lci-difftest/actions/runs/48276950144 ;
  - array name: `A sequence was not expected` https://github.com/sankalphs/lci-difftest/actions/runs/48276950327 ;
  - one bad matrix leg (`${{ matrix.e == 'bad' && fromJSON('{') || 'tf-a' }}`, e: [good, bad]): GitHub creates NO leg of
    the job, also not the good legs; lci runs all four legs https://github.com/sankalphs/lci-difftest/actions/runs/48276950087 ;
  - job `continue-on-error: true` does not help: `needs.x.result` = `failure` https://github.com/sankalphs/lci-difftest/actions/runs/48276949991 ;
  - called job `environment: ${{ fromJSON(inputs.env) }}` (with `env: "{"`): same error for job `inner`
    https://github.com/sankalphs/lci-difftest/actions/runs/48276950027 .
  - `if: false` with the same bad name: both skip (match).
- Likely cause: 5b2d0a9 never evaluates `environment:` (`internal/workflow/load.go:1716` `environmentName` keeps the raw
  text; the name is used only for the warning in `internal/cli/cmd_run.go:935` `environmentWarnings`). Main 4e2d132b
  evaluates the name only for the 255-character check of #296 (`internal/runner/control.go:212` `environmentName`) and
  returns nil when `expr.Interpolate` fails ("A name whose expression cannot be evaluated is not checked here"), so the
  job still runs. Fix: fail the leg with GitHub's text when the name expression fails or gives a non-string.
- Severity: medium (false green; a deploy job whose environment comes from a bad `needs`/`inputs` value passes locally).
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci ("environment", "Error when evaluating", "environment
  expression"). Related: #296 (name length, closed, fixed on main), #392 (run-time job `if:` error, other key).

## 2. Job `environment.url` expression that fails (bad fromJSON, steps output, object) passes in lci; GitHub fails the job after its steps ("Failed to evaluate environment url")

- OS: both. lci 5b2d0a9. Main 4e2d132b still has it (lci never reads `url`).
- Minimal fixture: `fixtures/tf-min-envurl` (`fail-fast: false`; GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48277804696:
  `x (ubuntu-latest)` and `x (windows-latest)` both `failure` with the two errors, `x_result=failure`; lci exit 0 on Windows
  and WSL, `x` success). Variants in `fixtures/tf-err`: `u-lit.yml`, `u-steps.yml`, `u-obj.yml`:

```yaml
on: push
jobs:
  x:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    environment:
      name: tf-u
      url: ${{ fromJSON('{') }}      # u-steps: ${{ fromJSON(steps.s.outputs.bad) }}; u-obj: ${{ steps }}
    steps:
      - shell: bash
        run: echo "DIFF::ran=1"
  after:
    needs: x
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::x_result=${{ needs.x.result }}"
```

- Repro: `python findings/tf_tool.py all tf-min-envurl` (GitHub creates environment `tf-u`; delete it after a rerun).
- Expected (GitHub): every step runs and passes, then the job fails at its end with two error annotations:
  `The template is not valid. .github/workflows/u-lit.yml (Line: 11, Col: 12): Error reading JObject from JsonReader. Path '', line 1, position 1.`
  and `Failed to evaluate environment url` (u-obj: `A mapping was not expected`). The other matrix leg is cancelled
  (fail-fast), `needs.x.result` is `failure`.
  u-lit https://github.com/sankalphs/lci-difftest/actions/runs/48276172063 , u-steps
  https://github.com/sankalphs/lci-difftest/actions/runs/48276172073 , u-obj
  https://github.com/sankalphs/lci-difftest/actions/runs/48276171985 .
- Actual (lci, both hosts): `x` passes, `after` prints `x_result=success`; no gap, no annotation: false green.
- With job `continue-on-error: true` (tf-err2 `u-coe.yml`): GitHub job `failure`, run `success`, `needs.x.result=success`
  https://github.com/sankalphs/lci-difftest/actions/runs/48276950036 ; lci job `success` (only the job conclusion differs).
  A job that fails in a step and has a bad url (`u-fail.yml`): failure on both. An unset `steps.nope.outputs.u` url gives
  `''` and passes on both (`u-empty.yml`).
- Likely cause: `internal/workflow/load.go:1716` `environmentName` keeps only `name:` of the mapping; `url` is dropped and
  never evaluated (5b2d0a9 and main 4e2d132b `load.go:2366`). Fix: evaluate `environment.url` after the last step (with
  `steps`, `job`, `runner`, `env` contexts) and fail the job with GitHub's two errors when it fails or gives a non-string.
- Severity: medium (false green; low frequency).
- Duplicate check: none ("environment url", "Failed to evaluate environment"). The url warning of a non-http url is #99
  (see Comment candidates).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| tf-env (GitHub run 48276163177) | diffs: environment-level vars/secrets (documented, Ruled out) | same; plus `planted (ubuntu)` cancelled by fail-fast on GitHub (only the host leg runs in lci) |
| tf-err (11 workflows) | n-lit / n-needs: finding 1; u-lit / u-steps / u-obj: finding 2; n-pad vars (documented) | same |
| tf-err2 (7 workflows) | n-obj / n-arr / n-mx / n-coe / n-call: finding 1; u-coe: finding 2 | same |
| tf-min-envname (run 48277797224) | finding 1 (x only in lci, success) | finding 1 (+ `x_result` failure vs success) |
| tf-min-envurl (run 48277804696) | finding 2 (x failure vs success) | finding 2 |
| tf-forms (run 48277812979) | `TF-A`: GitHub uses env `tf-a` (vars env-a), lci repo-v (documented); `tf-ünï`, `tf-${{ github.ref_name }}`: MATCH | same |

All lci runs on 5b2d0a9 with `--no-cache --parallel 1 --os-policy strict` (harness `local.py`).

## Comment candidates

- **#99** (runner-made annotations missing, open): `environment.url: not a url` gives a GitHub warning annotation
  `Environment URL 'not a url' is not a valid http(s) URL, so it will not be shown as a link in the workflow graph.`
  (tf-env job `urlbad`, run https://github.com/sankalphs/lci-difftest/actions/runs/48276163177); lci gives nothing. Job
  results match (success).

## Notes

- Cleanup done 2026-12-09: 44 deployments in `tf-*` environments (made inactive, then deleted); environments `tf-a`, `tf-b`,
  `tf-u`, `tf-c\u0001x` (API shows `tf-c^Ax`; delete URL `tf-c%01x`), `tf-n\nx` (`tf-n%0Ax`), `tf-ünï`, `tf-fx/tf-forms`
  (with their vars and secrets); repo vars `TF_V`, `TF_R`; repo secret `TF_S`. Checked after: no `tf-*` environment or
  deployment, no `TF_*` var or secret. Local: %TEMP%/tf-state, tf-actions, tf-work and WSL /tmp/tf-* deleted.
- To rerun tf-env / tf-forms on GitHub: create `tf-a`/`tf-b` with the vars and secrets above and repo `TF_V`/`TF_R`/`TF_S`
  first (`gh api -X PUT repos/sankalphs/lci-difftest/environments/tf-a`, `gh variable set TF_V --env tf-a -b env-a`, ...),
  then delete them and every environment the run creates (see list above).
- Not tested: environment protection rules / reviewers / wait timers (documented gap); `environment.url` with `job.status`.

- Main 4e2d132b (read with `git show`, not run): finding 1 still there (`internal/runner/control.go:212` skips a name whose
  expression fails, and only checks length); finding 2 still there (`internal/workflow/load.go:2366` keeps only `name`).
- GitHub's workflow list showed the tf-env run as `envwin`: an older `env.yml` of another branch registered that name
  (GitHub keys workflows by path). `github.workflow` is not affected; not lci.
- GitHub created environments from names with control characters (`tf-c\u0001x`, `tf-n\nx`) and ran the jobs; lci runs
  them too (match). Their names were kept as written (list API shows `tf-c^Ax`, `tf-n\nx`).
- The lci warning names a called job's environment as the raw expression (`env.yml/call/inner uses environment ${{
  inputs.env }}`): cosmetic, already noted in findings/yo.md.

## Checked and matching

- `environment: tf-a`, `{name: tf-b, url: https://example.com/${{ matrix.os }}}`, `tf-${{ matrix.env }}` in a matrix,
  `environment` + job `concurrency`, a called job with `environment: ${{ inputs.env }}` + `secrets: inherit`: all run and
  pass on both sides (only env-level values differ, see Ruled out). `github.event_name`, `job.status` under an environment:
  same.
- Repo-level values under an environment in lci: `vars.TF_V`/`vars.TF_R` = `.lci.yml` value, `secrets.TF_S` = secret-file
  value, `vars.TF_ONLY` (env only) = `''`. Each job that runs with `environment:` gets the documented warning (also mapping
  form, matrix, called job).
- `url: ${{ steps.s.outputs.u }}` (valid), `url: not a url` (job result), unset steps output url: success on both.
- Names `tf-ünï` (unicode) and `tf-${{ github.ref_name }}` (= `tf-fx/tf-forms`, GitHub creates it): run on both with repo
  values. `TF-A` is environment `tf-a` on GitHub (names ignore case); lci: documented gap.
- Name `${{ '   ' }}` (blank), `' tf-a '` (padded; GitHub trims and uses tf-a), names with U+0001 / newline: success on both.
- Bad name + job `if: false`: skipped on both. Job with a failing step + bad url: failure on both.

## Ruled out

- Environment-level vars and secrets (and their precedence over repo values) are not applied in lci: GitHub `env-a`/`env-b`,
  `only-a`, env secret; lci repo values. Documented: ARCHITECTURE.md:129 (Sathvikar01/lci#72), a warning per job.
- `planted (ubuntu-latest)` cancelled on GitHub, failure in lci: fail-fast race on GitHub; lci `--os-policy strict` runs only
  the host leg.
- `call` caller job "only in lci": lci lists the calling job as a job of its own; GitHub has no such job (harness pairing), not a diff.
- Caller job with `environment:` + `uses:`: refused by both (findings/yb.md b11-b20). Name/url context availability and
  load-time refusals (`secrets`, `env`, `steps` in a name): XV/WO, match. Name > 255: #296.
