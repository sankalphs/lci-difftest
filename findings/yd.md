# YD: context fields, part 2 (runner.*, default env vars, dispatch, job/steps/needs)

lci version: `0.0.0-dev+5b2d0a9` (Windows `lci version`; WSL lci = 5b2d0a9 per BRIEF).

Method: first a triage of every remaining `ya-ctx` diff (push runs 47777308408 / 47777308365, dispatch runs
47777643608 `ya-ctx--yd1` and 47777643799 `ya-ctx--yd2`), then the new fixture `yd-env` for the gaps.

## Triage of ya-ctx (push + dispatch): all diffs are known or design

| ya-ctx diff (both OS unless noted) | verdict |
|---|---|
| `GITHUB_ACTOR`, `GITHUB_TRIGGERING_ACTOR`, `GITHUB_ACTOR_ID`, `GITHUB_REPOSITORY_ID`, `GITHUB_REPOSITORY_OWNER_ID`, `GITHUB_RETENTION_DAYS`, `GITHUB_ACTION_REPOSITORY`, `GITHUB_ACTION_REF`, `GITHUB_BASE_REF`, `GITHUB_HEAD_REF`, `ACTIONS_ORCHESTRATION_ID` unset | #58 and its comment (unset runner vars); ADR 0032/0085 (no identity without `--hosted`) |
| `github.actor`, `triggering_actor`, `actor_id`, `repository_id`, `repository_owner_id` empty; `event.sender` missing; `pusher.name == actor` | ADR 0085 (offline, no `--hosted`) |
| `RUNNER_TRACKING_ID`, `ACTIONS_RUNNER_ACTION_ARCHIVE_CACHE`, `ACTIONS_RUNNER_RETURN_JOB_RESULT_FOR_HOSTED`, `AGENT_TOOLSDIRECTORY`, `ImageOS`, `ImageVersion` unset | runner internals / hosted image variables (#68 for ImageOS) |
| `runner.environment` / `RUNNER_ENVIRONMENT` = `self-hosted` | design, ADR 0082 (`--hosted` gives `github-hosted`) |
| `toJSON(github)` lacks `artifact_cache_size_limit`, `repositoryUrl`, `repository_visibility`, `artifacts*`, `output`, `state`, `step_summary`, `secret_source`; has `action_path`, `job_name`, `runner_perflog`, `runner_tracking_id` | #94, #207 (key sets). Values in `run:` checked again in `yd-env` (see below) |
| `github.retention_days` `""` (GitHub `"90"`) | same gap as `GITHUB_RETENTION_DAYS` (#58 comment); see `yd-env` |
| `github.token` empty | #272 |
| `job.check_run_id`, `job.workflow_*` missing; `job.container`/`job.services` `{}` | #94 |
| `strategy.max-parallel` 0 vs 2 | #34 |
| `eq.env` / `eq.path` (`github.env` in step `env:`) | #59 |
| `toJSON(steps.ok.nope)`, `toJSON(github.action_path)` `""` | #207 (YA comment) |
| key order (`toJSON(env)`, `toJSON(steps.sk)`, dispatch `inputs`) | design, ADR 0117 |
| dispatch `inputs.n` number vs GitHub string | #109 |
| `event.head_commit.author/committer` has `username: ""` | ruled out earlier: `findings/e.md:177` (ADR 0085 synthetic payload). `internal/runner/event.go:170` |
| Windows `per.pwd_shape` `posix` vs `msys` | environment: the harness work dir is under `%TEMP%` (`C:\Users\...\Temp\lci-difftest-work`), which Git bash mounts as `/tmp`; GitHub's is `D:\a` = `/d/a` |
| ya-comp Windows `GITHUB_ACTION_PATH` tail `\.github\actions\c` vs `/./.github/actions/c` | #63 (path cleaned) |

Dispatch (`ya-ctx--yd1`, `--yd2`): `github.event` keys `{inputs,ref,repository,workflow}` (no `sender`, ADR 0085),
`event_name`, `ref`, `ref_name`, `ref_type`, `event.workflow`, `GITHUB_WORKFLOW_REF`, event file = context, and
`event.inputs` with defaults for omitted inputs all match. Only the known input type (#109) and order differ.

## 1. `permissions: id-token: write` gives no OIDC request variables, and lci reports no gap (OIDC steps fail only at run time)

- OS: both. lci `0.0.0-dev+5b2d0a9`. Severity: enhancement / contract gap, same class as #272 and #161: lci goes
  red where GitHub is green (not a false green), and the result does not say why.
- Evidence: fixture `yd-min-oidc`, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47801747058:
  job `oidc` success on ubuntu and windows (`url=set|token=set`, `gettoken=ok`). lci (Windows and WSL): job
  `failure`, `url=|token=`, step `as core.getIDToken` exit 1. Job `noperm` (no `id-token`): unset on both sides
  (match). Also in `yd-env` job `oidc` (run 47800672073): the variables are set on GitHub in a run step and in a
  local node20 action, unset in lci.
- lci gives no note: raw `lci plan --json` and `lci run --json` in a scratch repo with only the job below have
  `gaps: []`, `warnings: []`, and no `id-token`/`permission` text; `lci schema` has no gap or note code for it.
- Minimal workflow (`fixtures/yd-min-oidc/.github/workflows/oidc.yml`, shortened):

```yaml
on: push
jobs:
  oidc:
    permissions:
      id-token: write
      contents: read
    runs-on: ubuntu-latest   # matrix ubuntu-latest + windows-latest in the fixture
    steps:
      - shell: bash
        run: echo "DIFF::url=${ACTIONS_ID_TOKEN_REQUEST_URL:+set}|token=${ACTIONS_ID_TOKEN_REQUEST_TOKEN:+set}"
      - name: as core.getIDToken
        shell: bash
        run: |
          if [ -z "$ACTIONS_ID_TOKEN_REQUEST_URL" ]; then
            echo "Unable to get ACTIONS_ID_TOKEN_REQUEST_URL env variable"
            exit 1
          fi
          echo "DIFF::gettoken=ok"
```

- Steps: `python harness/difftest.py all yd-min-oidc`, or `git clone -b fx/yd-min-oidc
  https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Expected (GitHub): both variables are set, so `core.getIDToken()` works (aws-actions/configure-aws-credentials
  `role-to-assume`, google-github-actions/auth, azure/login OIDC, keyless signing, npm provenance).
- Actual (lci): both unset; such a step fails with the toolkit error above and `lci run --json` shows only a plain
  step failure.
- Likely cause: `internal/runner/env.go` (runner variables) has no `ACTIONS_ID_TOKEN_REQUEST_*`; no ADR covers
  `permissions` / OIDC (`grep -i "id-token\|oidc" docs/` finds nothing). `permissions: id-token` is only parsed
  (`internal/act/schema/workflow_schema.json:1303`).
- Suggestion: report a gap (or a `result` note) for a job with `id-token: write`, as #272 does for `github.token`.
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search "OIDC"`, `"id-token"`,
  `"ACTIONS_ID_TOKEN_REQUEST_URL"`: none (only #293, a literal `id-token: ${{ 'read' }}` load check). Sathvikar01/lci
  `"OIDC"`, `"id-token"`, `"getIDToken"`: none. Related: #272 (github.token empty), #161 (no toolkit runtime vars).

## 2. Comment on #94: `${{ github.output }}`, `github.state`, `github.step_summary`, `github.secret_source` and `github.retention_days` are empty in `run:`

- OS: both. Fixture `yd-env`, job `Rt-Job_x`, first run step (expressions inside `run:`, not `env:`, so #59 does
  not apply). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47800672073.

```yaml
      - shell: bash
        run: |
          echo "DIFF::out=$([ '${{ github.output }}' = "$GITHUB_OUTPUT" ] && echo y || echo n)"
          echo "DIFF::ss=${{ github.secret_source }}|rd=${{ github.retention_days }}"
```

| expression | GitHub | lci (Windows and WSL) |
|---|---|---|
| `github.output == $GITHUB_OUTPUT` | `true` | `false` (`github.output` is `""`) |
| `github.state == $GITHUB_STATE` | `true` | `false` |
| `github.step_summary == $GITHUB_STEP_SUMMARY` | `true` | `false` |
| `github.env`, `github.path` in `run:` | equal to the env var | equal (match) |
| `github.secret_source` | `Actions` | `""` |
| `github.retention_days` | `90` | `""` |

- Impact: low. `echo "x=1" >> "${{ github.output }}"` writes to an empty path in lci (bash error) but works on GitHub.
- Likely cause: `internal/runner/step.go:668` puts only `env` and `path` of the step's files into `github.Extra`;
  `output`, `state`, `step_summary` are not added. `retention_days` (`internal/act/model/github_context.go:36`) and
  `secret_source` are never filled.
- Duplicate check: #94 problem 2 names `repositoryUrl`, `repository_visibility`, `artifact_cache_size_limit` only;
  #59 is `github.env/path` in step `env:`. Searches `"github.output"`, `"secret_source"`: none. Suggest a comment on #94.

## Comment on #58: `GITHUB_ACTION_REPOSITORY` / `GITHUB_ACTION_REF` unset (GitHub `""`) also in local node and composite actions

- `yd-env` (run 47800672073), both OS: in a local node20 action (`n1.has.*`, `o1.has.*`) and in a local composite
  step (`cp.repo`, `cp.ref`), GitHub has both variables defined and empty; lci leaves them unset. The `#58` comment
  already lists them for run steps. `github.action_repository` / `action_ref` (context) are `""` on both (match).

## Other yd-env diffs: known

| diff | verdict |
|---|---|
| composite inner steps `GITHUB_ACTION`/`github.action` = `__self` on GitHub (also nested, also with `id:`); lci the inner id or `__run_N`, and later job run steps renumbered (`__run_3` vs `__run_7`; pwsh/cmd steps `__run_5`/`__run_6` vs `__run_9`/`__run_10`) | #33 (same cause, renumbering named there) |
| local node action without id: GitHub `__self_2`, lci unset | #130 |
| `ACTIONS_RUNTIME_URL`, `ACTIONS_RUNTIME_TOKEN`, `ACTIONS_CACHE_URL`, `ACTIONS_RESULTS_URL`, `ACTIONS_CACHE_SERVICE_V2` unset in a local node action | #161 (its analysis names the missing runner variables; local actions have the same gap) |
| Windows `HOME` set in pwsh/cmd (GitHub unset) | environment: the Windows host has `HOME=C:\Users\...` in its own environment (ADR 0032: host env is inherited) |
| Windows pwsh env var name `PATH` (GitHub `Path`) | cosmetic: Windows env names ignore case (ADR 0032); `$env:Path`, cmd, node and python read it the same |

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| `yd-env` | 41 marker diffs: findings 1, 2, comment #58; rest #33, #130, #161, environment | 37 marker diffs: same, no Windows-only rows | https://github.com/sankalphs/lci-difftest/actions/runs/47800672073 |
| `ya-ctx` (YA's, push, re-triaged) | all known/design (table above) | same | 47777308408, 47777308365 |
| `yd-min-oidc` | 1 job diff (oidc): finding 1; noperm MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/47801747058 |
| `ya-ctx--yd1`, `ya-ctx--yd2` (dispatch, `q_dispatch.py`) | known only (#109, ADR 0085/0117) | same | 47777643608, 47777643799 |

## Checked and matching

- `runner.os`, `runner.arch`, `RUNNER_OS`/`RUNNER_ARCH` (bash, pwsh, cmd), `runner.temp` = `RUNNER_TEMP`,
  `runner.tool_cache` = `RUNNER_TOOL_CACHE`, `runner.name` = `RUNNER_NAME`, `runner.debug` null, `RUNNER_DEBUG` unset.
- `RUNNER_TEMP`, `RUNNER_TOOL_CACHE`, `RUNNER_WORKSPACE`, `HOME`: existing, absolute, writable, outside
  `GITHUB_WORKSPACE` (both OS; Windows `TEMP`/`TMP`/`USERPROFILE` too). A file in `RUNNER_TEMP` stays for later
  steps of the job (`a.keep`) and is gone in the next job (YA `ya-tmp`).
- File-command files at step start: all five exist, are files, size 0, absolute, distinct, under `RUNNER_TEMP`;
  a new set per step (YA `per.*`).
- `GITHUB_JOB` / `github.job` for job id `Rt-Job_x` (case kept), `GITHUB_ACTION` for run steps (`__run`, id, `__run_2`)
  before any composite step, `GITHUB_ACTION_PATH` unset in run steps, set (with `action.yml`) in composite and
  nested composite steps; `github.action_path` = `GITHUB_ACTION_PATH` in composite.
- Same variable set (presence) in bash, pwsh and cmd on Windows; pwsh on Linux.
- Default env shapes (YA): `CI`, `GITHUB_ACTIONS`, `GITHUB_EVENT_NAME`, `GITHUB_REF*`, `GITHUB_REPOSITORY*`,
  `GITHUB_SERVER_URL`/`API_URL`/`GRAPHQL_URL`, `GITHUB_RUN_*`, `GITHUB_WORKFLOW_REF`/`SHA`, `GITHUB_WORKSPACE`,
  `GITHUB_EVENT_PATH` file = `github.event`, `RUNNER_*` presence (except `RUNNER_TRACKING_ID`, `RUNNER_ENVIRONMENT`).
- workflow_dispatch: event keys (without `sender`), `ref*`, `event.workflow`, workflow ref, inputs with defaults.
- Job timeout (`timeout-minutes: 1`, `sleep 100`): job `cancelled`; `needs.to.result` = `cancelled`,
  `contains(needs.*.result, 'cancelled')` true, step `if: cancelled()` / `if: failure()` in the `always()` job do not
  run; jobs with `if: failure()` and `if: cancelled()` on it are skipped; a plain dependent is skipped and
  `needs.plain.result` = `skipped`. Same on both OS.
- `job.status` after a failed step, `steps.<id>.outcome/conclusion` with `continue-on-error`, `needs.<id>.result`
  for an `if: false` job and a `continue-on-error` job (YA).

## Ruled out

- `${{ cancelled() }}` in `run:`: lci refuses the file at load; GitHub too (m-avail `always_run.yml`). Not a diff.
- `github.ref_protected: true`: needs a protected branch (main). Not tested; the `false` case matches.
- `github.event.before/after` on a fast-forward push and `head_commit` fields: covered by findings e/k/zu (#119,
  #168, #187).
- `runner.environment` `self-hosted`: ADR 0082. Windows `PWD` `/tmp/...`: harness work dir under `%TEMP%`.
- Actor/ids/sender empty: ADR 0085 (no `--hosted`).
- `head_commit.author/committer.username: ""` (GitHub: no key for the unlinked harness email): already ruled out in
  `findings/e.md:177` (ADR 0085).
