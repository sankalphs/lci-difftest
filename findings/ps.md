# PS: GitHub Actions features and changes of 2025 and 2026, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tools: `findings/ps_tool.py` (push, run, fetch, compare per workflow file), `findings/ps_gen1.py`, `ps_gen2.py`, `ps_gen_art.py` (fixtures), `findings/ps_write.py` (writes this file, `issues-ps.json`, `ps_c<N>.md`).

## 1. `concurrency` with `queue: max`: lci still cancels the waiting jobs, so deploy legs and the jobs after them never run; and a `queue:` expression that reads a context makes lci refuse the file

- Key ps1. OS: linux.
- Duplicate check: none for the queue itself. #295 (closed) made lci accept the key and says "How lci's local groups should treat `queue: max` was not tested here"; #724 (closed) is the combination with `cancel-in-progress`.

GitHub added `queue: max` to `concurrency`: waiting jobs of the group stay in the queue and run one after the other. lci accepts the key (#295) and then keeps the old rule, one waiting job per group.

Minimal workflow (fixture `ps-min-queuemax`, `deploy.yml`):

```yaml
on: push
jobs:
  deploy:
    strategy:
      matrix:
        region: [eu, us, ap, sa]
    runs-on: ubuntu-latest
    concurrency:
      group: ps-deploy-${{ github.run_id }}
      queue: max
    steps:
      - run: sleep 5; echo "DIFF::deployed=${{ matrix.region }}"
  announce:
    needs: deploy
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::announce=ran"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51264953613: all four `deploy` legs run in turn and succeed, `announce` runs, the run is green. The same file without `queue: max` (`single.yml`) ends `cancelled` with two of four legs run (https://github.com/sankalphs/lci-difftest/actions/runs/51264953456), as in lci. Separate jobs (one with `queue: ${{ 'max' }}`) and another matrix give the same result (fixture `ps-queue`, `mix.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/51264523711).

**Actual (lci):** two of the four legs end `cancelled` with reason `cancelled:concurrency`, `announce` is `skipped:needs-failed`, `lci run` exits 1 (false red; the same in 3 of 3 runs). `gaps` is empty, so nothing says that `queue: max` was not applied.

**Second problem, same key:** `dyn.yml` has

```yaml
    concurrency:
      group: ps-deployd-${{ github.run_id }}
      queue: ${{ github.ref == 'refs/heads/main' && 'single' || 'max' }}
```

GitHub runs it (https://github.com/sankalphs/lci-difftest/actions/runs/51264953514, success). lci refuses the file: `Unknown Property queue (column 7)` (`config.workflow_invalid`), so no job of the file runs.

**Likely cause:** `internal/runner/concurrency.go`: a group has one `running` and one `pending` leg, and a new leg replaces `pending`. `QueueMax` (`internal/workflow/types.go`) is read only in `cancelValue`, for the check of #724. `internal/workflow/load.go:dropQueue` takes out only a literal `single` or `max`; any other value reaches act's schema, which does not know the key. The workflow level (`internal/runner/wfconc.go`) uses `QueueMax` in the same way; read in the source, not measured.

ADR 0087 says "lci keeps its default queue of a group (one pending run); `max` is not modelled". So the first problem is a known limit in the ADR, but the run does not report it, and the result is a red run with jobs that never ran.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ps-min-queuemax   # pushes fx/ps-min-queuemax, runs lci, compares
# or by hand
git clone -q -b fx/ps-min-queuemax https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ps-min-queuemax
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 refuses the file (`Unknown Property queue`), so this is not "(main only)".

## 2. Expressions in service `command`/`entrypoint`, `environment.deployment` and `snapshot.if` are not checked, and `snapshot.version: '1.2'` passes: lci runs green, GitHub refuses the file

- Key ps2. OS: linux.
- Duplicate check: #129 (closed) covers a literal `deployment` value, a missing `name` and `snapshot.version: abc`; a comment there covers a valid `deployment` expression that gives no boolean. Names that are not allowed, syntax errors, service `command`/`entrypoint`, `snapshot.if` and `1`/`1.2` as version are not reported.

lci takes these newer keys out of the file before act's schema check, so their expressions are checked by nobody. A name that is not allowed there, a typo or a syntax error passes.

Minimal workflow (fixture `ps-min-stripped`, `svc-command.yml`; `secrets` is not available in a service `command`):

```yaml
on: push
jobs:
  db:
    if: github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis
        command: redis-server --requirepass ${{ secrets.REDIS_PASS }}
    steps:
      - run: echo hi
  unit:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
```

One file per other case:

```yaml
    environment: {name: ps-env, deployment: "${{ secrets.DEPLOY != '' }}"}                             # dep-secret.yml
    environment: {name: ps-env, deployment: "${{ github.event_nam != 'push' && notactx.x }}"}          # dep-typo.yml
    snapshot: {image-name: img, if: "secrets.X != ''"}                                                # snap-if.yml
    snapshot: {image-name: img, version: '1.2'}                                                       # snap-version.yml
```

**Expected (GitHub):** each file is an invalid workflow file: the run fails with no jobs.

| File | GitHub run |
|---|---|
| `svc-command.yml` | https://github.com/sankalphs/lci-difftest/actions/runs/51264959320 |
| `dep-secret.yml` | https://github.com/sankalphs/lci-difftest/actions/runs/51264963115 |
| `dep-typo.yml` | https://github.com/sankalphs/lci-difftest/actions/runs/51264965162 |
| `snap-if.yml` | https://github.com/sankalphs/lci-difftest/actions/runs/51264961083 |
| `snap-version.yml` | https://github.com/sankalphs/lci-difftest/actions/runs/51264967027 |

`dep-good.yml` (`deployment: ${{ github.ref_name == 'main' }}`) runs on both sides. In `svc-command.yml` the job `unit` is not related to the service, but GitHub does not run it either.

**Actual (lci):** `lci run` exits 0, `invalid_workflows` is empty and the jobs pass (false green). In `svc-command.yml` the job `db` is skipped by its `if:` and `unit` passes.

More refused values that lci runs green (fixtures `ps-load`, `ps-load2`):

- service `command`/`entrypoint`: unknown name (https://github.com/sankalphs/lci-difftest/actions/runs/51264622733), `runner.*` (https://github.com/sankalphs/lci-difftest/actions/runs/51264636467), syntax error (https://github.com/sankalphs/lci-difftest/actions/runs/51264632970);
- `deployment`: `env.*` (https://github.com/sankalphs/lci-difftest/actions/runs/51264608908), a function that is not allowed (https://github.com/sankalphs/lci-difftest/actions/runs/51264605332), syntax error (https://github.com/sankalphs/lci-difftest/actions/runs/51264619547);
- `snapshot.if`: unknown name (https://github.com/sankalphs/lci-difftest/actions/runs/51264209259), syntax error (https://github.com/sankalphs/lci-difftest/actions/runs/51264616187); an expression with an unknown name as `snapshot` (https://github.com/sankalphs/lci-difftest/actions/runs/51264638378);
- `snapshot.version`: `1` (https://github.com/sankalphs/lci-difftest/actions/runs/51264242546), an unquoted number (https://github.com/sankalphs/lci-difftest/actions/runs/51264614544), `1.x` (https://github.com/sankalphs/lci-difftest/actions/runs/51264612888). GitHub takes only `<number>.*`.

**Likely cause:** `internal/workflow/load.go`: `serviceOverrides` and `environmentDeployments` cut the value out of the text that act checks; `environmentDeployments` only looks for `${{`. `validSnapshot` accepts any scalar as `if` and as `image-name`. `snapshotVersionRE` is `^[0-9]+(\.|$)`; the runner's own rule is two parts, a number and `*`. The cut values need the expression check of their schema type (allowed contexts and functions).

A `deployment` expression that is valid but gives no boolean (`${{ github.ref_name }}`) is already reported in a comment on #129 and is not counted here.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ps-min-stripped   # pushes fx/ps-min-stripped, runs lci, compares
# or by hand
git clone -q -b fx/ps-min-stripped https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ps-min-stripped
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. `github.artifacts` and `github.artifacts_list` are empty in lci; a background step's `GITHUB_ARTIFACTS` entry is missing until the `wait`; an entry `app/` for a file passes

- Key ps3. OS: linux.
- Duplicate check: none for these. #688 (closed) added the files; #593 and #94 (closed) are the same kind of gap for `github.env`, `github.path` and `github.output`.

Three differences in the artifact declaration files (ADR 0119). Fixture `ps-min-artctx` (`app` is a small committed file):

```yaml
on: push
jobs:
  context:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: echo app >> "${{ github.artifacts }}"
      - run: echo "DIFF::list=$(cat "${{ github.artifacts_list }}")"
  background:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {id: build, background: true, run: 'echo app >> "$GITHUB_ARTIFACTS"'}
      - run: sleep 4
      - run: echo "DIFF::before_wait=$(cat "$GITHUB_ARTIFACTS_LIST")"; grep -q '"app"' "$GITHUB_ARTIFACTS_LIST"
      - wait: build
  slash:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: echo app/ >> "$GITHUB_ARTIFACTS"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51264965251

- `context`: success. The two context properties hold the paths, equal to `$GITHUB_ARTIFACTS` and `$GITHUB_ARTIFACTS_LIST`; the list has the subject `app`.
- `background`: success. The list of a later foreground step has `app` when the background step has ended, before the `wait`.
- `slash`: failure. `app/` is not a file.

**Actual (lci):**

- `context`: failure. `${{ github.artifacts }}` is empty, so the step is `echo app >> ""` and fails (false red). A script that only reads the list gets an empty path.
- `background`: failure. The list is `{"version":1,"subjects":[]}` before the `wait` (false red; the same in 3 of 3 runs).
- `slash`: success (false green).

In the realistic workflow `ps-real2` (https://github.com/sankalphs/lci-difftest/actions/runs/51265423900) the job `parallel` is green on GitHub and red in lci because of `${{ github.artifacts }}`.

**Likely cause:**

1. The github context gets `env`, `path`, `output`, `state` and `step_summary` for each step but not these two. ADR 0119 lists this under "Not done".
2. ADR 0196 merges the artifacts of a background step at the `wait`, together with its outputs and environment. On GitHub outputs and environment wait, declared artifacts do not.
3. `internal/runner/artifacts.go:fileSubject` joins the path with `filepath.Join`, which drops the trailing slash.

All other forms that were tried match (31 forms in fixture `ps-art`, https://github.com/sankalphs/lci-difftest/actions/runs/51264513479: `file://`, `oci://`, CRLF, CR, BOM, blanks, links, conflicts, missing files, quotes, `=`, other schemes).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ps-min-artctx   # pushes fx/ps-min-artctx, runs lci, compares
# or by hand
git clone -q -b fx/ps-min-artctx https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ps-min-artctx
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no `GITHUB_ARTIFACTS` support and refuses `wait`, so this is not "(main only)".

## 4. (low) Composite `outputs.*.value` sees another github context: `github.action_status` is `success` (GitHub: empty) and `github.action` is empty (GitHub: the id of the calling step)

- Key ps4. OS: linux.
- Duplicate check: #536 (closed) is `github.action_path` only; #414 (closed) is `github.action` in job outputs; #533 (closed) introduced `action_status` for the timeout case.

Follow-up to #536, which fixed `github.action_path` in the same place. GitHub evaluates the outputs in the context of the calling step.

Fixture `ps-min-compout`, `ok/action.yml`:

```yaml
name: ok
outputs:
  status: {value: "${{ github.action_status }}"}
  action: {value: "${{ github.action }}"}
  path: {value: "${{ github.action_path }}"}
  name: {value: "${{ format('{0}-{1}', github.action, github.job) }}"}
runs:
  using: composite
  steps:
    - {shell: bash, run: echo hi}
```

Workflow (`bad` is the same action with `run: exit 1`):

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {id: good, uses: ./ok}
      - {id: bad, uses: ./bad, continue-on-error: true}
      - uses: ./ok
      - run: |
          echo "DIFF::good=[${{ steps.good.outputs.status }}] [${{ steps.good.outputs.action }}] [${{ steps.good.outputs.path }}] [${{ steps.good.outputs.name }}]"
          echo "DIFF::bad=[${{ steps.bad.outputs.status }}] [${{ steps.bad.outputs.action }}] [${{ steps.bad.outputs.path }}]"
      - {if: "steps.good.outputs.status == 'success'", run: 'echo "DIFF::gate=ran"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51264971204: `good=[] [good] [] [good-j]`, `bad=[] [bad] []`, and the last step is skipped.

**Actual (lci):** `good=[success] [] [] [-j]`, `bad=[success] [] []`, and the last step runs. The failed action also reports `status` = `success`, so a step or job that is gated on such an output runs in lci and is skipped on GitHub. An output that uses `github.action` as an id or file name is empty in lci.

The realistic workflow `ps-real2` (https://github.com/sankalphs/lci-difftest/actions/runs/51265423900) shows it too: the step with `if: steps.s.outputs.id == 's'` runs on GitHub and is skipped in lci.

**Likely cause:** `internal/runner/action.go` (`composite`): `cc.Github.Extra["action_status"]` is set for each inner step and is still set when the outputs are evaluated, and `github.action` of the calling step is not put back; only `ActionPath` is (#536).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ps-min-compout   # pushes fx/ps-min-compout, runs lci, compares
# or by hand
git clone -q -b fx/ps-min-compout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ps-min-compout
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives the same values for `status` and `action`, so this is not "(main only)".

## 5. `runs-on: ubuntu-slim`: GitHub cancels the job after 15 minutes, also with `timeout-minutes: 30`; lci has no such limit and passes

- Key ps5. OS: linux.
- Duplicate check: none (`ubuntu-slim`, `15 minutes`, `maximum execution time`).

Minimal workflow (fixture `ps-min-slim15`):

```yaml
on: push
jobs:
  long:
    runs-on: ubuntu-slim
    timeout-minutes: 30
    steps:
      - run: echo "DIFF::start=ok"
      - run: sleep 1000
      - run: echo "DIFF::end=ok"
      - if: always()
        run: echo "DIFF::status=${{ job.status }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51265419540: the job starts at 06:24:19 and is stopped at 06:39:33. Annotation: `The job has exceeded the maximum execution time of 15m0s`. The step `sleep 1000` is cancelled, the next step is skipped, the `always()` step prints `cancelled`, and the job and the run end `cancelled`. The larger `timeout-minutes` does not help. The docs give the same limit for single-CPU runners.

**Actual (lci):** the job runs for about 17 minutes and passes, exit 0 (false green). `gaps` is empty and the plan has no note for the job.

**Likely cause:** `internal/planner/os.go` knows `ubuntu-slim` only as a hosted Linux label. The job timeout in `internal/runner` comes from `timeout-minutes` or the default, not from the label. The limit could be the smaller of the job timeout and 15 minutes for this label, or at least a note when `timeout-minutes` is over 15. A local machine has another speed than the one-CPU runner, so a job near the limit can differ in both directions.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ps-min-slim15   # pushes fx/ps-min-slim15, runs lci, compares
# or by hand
git clone -q -b fx/ps-min-slim15 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ps-min-slim15
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not run with 5b2d0a9, so "(main only)" is not claimed.

## Comment candidates

- #157: `findings/ps_c157.md`
- #724: `findings/ps_c724.md`
- #58: `findings/ps_c58.md`

## What matched

- Permission names and levels: `artifact-metadata`, `attestations`, `id-token`, `models`, `code-quality`, `drives`, `copilot-requests`, `vulnerability-alerts`; unknown names and wrong levels are refused on both sides.
- `case()` (values, too few parameters, in `run-name`, step name, `runs-on`, `continue-on-error`, `if:`, `env:`, action input default), anchors on jobs and steps, workflow `description`, `cache-mode` (values, wrong values, expression, `ACTIONS_CACHE_MODE`).
- 25 `workflow_dispatch` inputs pass and 26 are refused; 10 called levels pass; 50 unique called workflows pass and 51 are refused.
- `on.schedule` with `timezone` (all forms but `Local`), new event names and activity types, `image_version`.
- `environment` with `deployment: false` or a valid expression, `concurrency.queue` literals and wrong values, keys that a calling job must not have (`environment`, `snapshot`, `timeout-minutes`), container `command` refused.
- `job.check_run_id` and `job.workflow_*`, node20 actions on node 24, `github.action_path` in nested composites in foreground and background steps, `cancel:`, `parallel:` and `wait:` in the realistic workflows.
- 29 of 31 `GITHUB_ARTIFACTS` forms. Of the other two, `one.txt/` is in finding 3 and `/etc/hostname` differs only because the host file differs.

## Differences that are not reported

- `snapshot:` with a valid value: GitHub ends with `startup_failure`, "not supported for personal repositories": platform limit of the test account.
- `GITHUB_ACTOR`, the id names, `ImageOS`, `ImageVersion`, `RUNNER_GROUP`, `runner.environment` = `self-hosted`: documented (ADR 0032, 0085). The image variables of the hosted runner are not set by lci.
- `github` context keys: lci also has `action_path` (outside an action), `job_name`, `runner_perflog` and `runner_tracking_id`, all empty. Only a dump of the context shows them.
- `ps-real1`, leg `rollout (eu)`: which leg gets the group first is a race on GitHub (fail-fast then cancels the others). `rollout`, `report` and the run have the same result.
- `ps-queue` `max.yml` and `single.yml` have a YAML mistake of mine; both sides refuse them. `mix.yml` has the results.
- `windows-11-vs2026-arm` is in the runner-images README and not in lci's label table, and `macos-14` is there although the image is retired. Both jobs are skipped by the OS policy on Linux, so there is no effect here. Read in the plan and the source, not run on GitHub.
- "differs" in the table for `ps-nest`, `svc-ok.yml`, `call-queue.yml`, `case-num.yml` and `svc-cmd.yml` comes from the compare tool (a calling job counted as a job, `skipped` against `success` for a file with only skipped jobs).

## Not verified

- Error texts of refused files: the GitHub run pages are not reachable from here (environment gap); "refused" means a failed run with no jobs.
- `queue: max` between workflow runs and the limit of 100 waiting jobs; schedules that really fire; `merge_group` and dispatch events (push only); macOS, Windows and arm jobs; lockfiles (ADR 0194) and OIDC tokens.
- Run-time behaviour of service `command`/`entrypoint` and of `container:` jobs: other children have it. The service cases here are load-time checks with jobs that do not run.

## Fixture runs

`REFUSED` = the run has no jobs. `lci` is the result of the file in `lci run`.

| Fixture | File | Result | GitHub run |
|---|---|---|---|
| `ps-load` | `call-env.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264256994 |
| `ps-load` | `call-in-choice.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264259036 |
| `ps-load` | `call-in-depr.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264231261 |
| `ps-load` | `call-queue.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273161 |
| `ps-load` | `call-snap.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264233958 |
| `ps-load` | `call-to.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264264967 |
| `ps-load` | `case-2.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264236458 |
| `ps-load` | `case-num.yml` | differs; GitHub skipped | https://github.com/sankalphs/lci-difftest/actions/runs/51264273096 |
| `ps-load` | `cron-L.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264203182 |
| `ps-load` | `cron-every1.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272830 |
| `ps-load` | `cron-feb30.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273106 |
| `ps-load` | `ctr-cmd.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264250853 |
| `ps-load` | `desc-expr.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264211763 |
| `ps-load` | `desc-job.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264213758 |
| `ps-load` | `desc-map.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264205365 |
| `ps-load` | `desc-root.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272873 |
| `ps-load` | `desc-step.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264261039 |
| `ps-load` | `disp-25.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273013 |
| `ps-load` | `disp-26.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264222795 |
| `ps-load` | `disp-badname.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273088 |
| `ps-load` | `disp-depr.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273179 |
| `ps-load` | `disp-optdup.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272740 |
| `ps-load` | `disp-optempty.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273029 |
| `ps-load` | `disp-optenv.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273187 |
| `ps-load` | `disp-optnone.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272835 |
| `ps-load` | `disp-optstr.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273119 |
| `ps-load` | `env-depexpr.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273212 |
| `ps-load` | `env-depnull.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264224631 |
| `ps-load` | `env-depstr.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264263007 |
| `ps-load` | `job-unk-cachemode.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264270387 |
| `ps-load` | `on-depreview.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264226706 |
| `ps-load` | `on-imgver-key.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273092 |
| `ps-load` | `on-imgver-list.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272828 |
| `ps-load` | `on-imgver-map.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273170 |
| `ps-load` | `on-imgver-type.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273229 |
| `ps-load` | `on-issue-dep.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264228722 |
| `ps-load` | `on-issues-new.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273260 |
| `ps-load` | `on-mg-both.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264201053 |
| `ps-load` | `on-mg-type.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273068 |
| `ps-load` | `on-pr-comment.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264217235 |
| `ps-load` | `on-review-thread.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264247001 |
| `ps-load` | `on-stacked.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273211 |
| `ps-load` | `on-sub-issues.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264219110 |
| `ps-load` | `perm-agents-read.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264221122 |
| `ps-load` | `perm-artifact-metadata-write.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272868 |
| `ps-load` | `perm-code-quality-write.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273132 |
| `ps-load` | `perm-copilot-requests-read.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264215590 |
| `ps-load` | `perm-copilot-requests-write.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272778 |
| `ps-load` | `perm-drives-read.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272732 |
| `ps-load` | `perm-metadata-read.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264248923 |
| `ps-load` | `perm-vulnerability-alerts-read.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273436 |
| `ps-load` | `perm-vulnerability-alerts-write.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264206921 |
| `ps-load` | `perm-workflows-write.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264238626 |
| `ps-load` | `queue-cipexpr.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264273118 |
| `ps-load` | `queue-expr.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273087 |
| `ps-load` | `queue-nogroup.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264240492 |
| `ps-load` | `queue-num.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264266694 |
| `ps-load` | `snap-ifbad.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264209259 |
| `ps-load` | `snap-iffail.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264276078 |
| `ps-load` | `snap-iffalse.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264278290 |
| `ps-load` | `snap-ifsteps.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264284481 |
| `ps-load` | `snap-plain.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264280798 |
| `ps-load` | `snap-v1.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264242546 |
| `ps-load` | `snap-v12.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264268482 |
| `ps-load` | `snap-v2.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264286728 |
| `ps-load` | `snap-vbig.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264282597 |
| `ps-load` | `svc-cmd.yml` | differs; GitHub skipped | https://github.com/sankalphs/lci-difftest/actions/runs/51264272900 |
| `ps-load` | `svc-cmdexpr.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264255088 |
| `ps-load` | `svc-cmdlist.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264252802 |
| `ps-load` | `svc-health.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264244869 |
| `ps-load` | `tz-coyhaique.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272881 |
| `ps-load` | `tz-est5.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272743 |
| `ps-load` | `tz-factory.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273126 |
| `ps-load` | `tz-local.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264272927 |
| `ps-load` | `tz-zulu.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264273131 |
| `ps-load2` | `cm-expr.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264629748 |
| `ps-load2` | `cm-lit.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264642121 |
| `ps-load2` | `cm-top.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264642131 |
| `ps-load2` | `dep-env.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264608908 |
| `ps-load2` | `dep-func.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264605332 |
| `ps-load2` | `dep-litstr.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264639953 |
| `ps-load2` | `dep-matrix.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264642183 |
| `ps-load2` | `dep-nosuch.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264607206 |
| `ps-load2` | `dep-refname.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264642233 |
| `ps-load2` | `dep-secrets.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264617933 |
| `ps-load2` | `dep-syntax.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264619547 |
| `ps-load2` | `q-litbad.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264611131 |
| `ps-load2` | `q-litup.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264642079 |
| `ps-load2` | `q-nosuch.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264628090 |
| `ps-load2` | `q-runbad.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264642264 |
| `ps-load2` | `q-secrets.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264634715 |
| `ps-load2` | `qw-cip.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264642127 |
| `ps-load2` | `qw-nosuch.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264624471 |
| `ps-load2` | `snap-ifenv.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264645784 |
| `ps-load2` | `snap-ifsecrets.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264626516 |
| `ps-load2` | `snap-ifsyntax.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264616187 |
| `ps-load2` | `snap-nameexpr.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264638378 |
| `ps-load2` | `snap-v01.yml` | differs; GitHub startup_failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264644031 |
| `ps-load2` | `snap-v1x.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264612888 |
| `ps-load2` | `snap-vexpr.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264631252 |
| `ps-load2` | `snap-vnum.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264614544 |
| `ps-load2` | `snap-vstar.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264621201 |
| `ps-load2` | `svc-nosuch.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264622733 |
| `ps-load2` | `svc-ok.yml` | differs; GitHub skipped | https://github.com/sankalphs/lci-difftest/actions/runs/51264642172 |
| `ps-load2` | `svc-runner.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264636467 |
| `ps-load2` | `svc-syntax.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264632970 |
| `ps-ctx` | `ctx.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264508300 |
| `ps-art` | `art.yml` | differs; GitHub failure | https://github.com/sankalphs/lci-difftest/actions/runs/51264513479 |
| `ps-queue` | `max.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264521373 |
| `ps-queue` | `mix.yml` | differs; GitHub failure | https://github.com/sankalphs/lci-difftest/actions/runs/51264523711 |
| `ps-queue` | `single.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264519479 |
| `ps-min-queuemax` | `deploy.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264953613 |
| `ps-min-queuemax` | `dyn.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264953514 |
| `ps-min-queuemax` | `single.yml` | differs; GitHub cancelled | https://github.com/sankalphs/lci-difftest/actions/runs/51264953456 |
| `ps-min-stripped` | `dep-good.yml` | match; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264969319 |
| `ps-min-stripped` | `dep-secret.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264963115 |
| `ps-min-stripped` | `dep-string.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264969248 |
| `ps-min-stripped` | `dep-typo.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264965162 |
| `ps-min-stripped` | `snap-if.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264961083 |
| `ps-min-stripped` | `snap-version.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264967027 |
| `ps-min-stripped` | `svc-command.yml` | differs; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51264959320 |
| `ps-min-artctx` | `w.yml` | differs; GitHub failure | https://github.com/sankalphs/lci-difftest/actions/runs/51264965251 |
| `ps-min-compout` | `w.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51264971204 |
| `ps-min-slim15` | `w.yml` | differs; GitHub cancelled | https://github.com/sankalphs/lci-difftest/actions/runs/51265419540 |
| `ps-nest` | `eleven.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51266129567 |
| `ps-nest` | `ten.yml` | differs; GitHub success | https://github.com/sankalphs/lci-difftest/actions/runs/51266129577 |
| `ps-nest` | `uniq50.yml` | differs; GitHub skipped | https://github.com/sankalphs/lci-difftest/actions/runs/51266129625 |
| `ps-nest` | `uniq51.yml` | match; GitHub failure (REFUSED) | https://github.com/sankalphs/lci-difftest/actions/runs/51266128836 |
| `ps-real1` | `release.yml` | differs; GitHub failure | https://github.com/sankalphs/lci-difftest/actions/runs/51265419572 |
| `ps-real2` | `ci.yml` | differs; GitHub failure | https://github.com/sankalphs/lci-difftest/actions/runs/51265423900 |

## Filing (orchestrator)
- ps1-ps5 filed. ps1 and ps3 were rewritten in issues-ps.json to lead with the parts that no ADR documents (`queue: max` is ADR 0087, `github.artifacts` is "Not done" in ADR 0119); `ps_write.py` still makes the first version. Comments on #157, #724, #58.
