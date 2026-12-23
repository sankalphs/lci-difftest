# NU: second combination fuzz of whole workflows, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Issue 1 and issue 2 are false greens. None of the six is "(main only)".

Tools: `findings/nu_gen.py <fixture> <seed> [files] [twins]` (generator; `twins` adds to each workflow up to four copies of jobs with one mutation each), `findings/nu_oracle.py` (validity with `@actions/workflow-parser`), `findings/nu_check.sh` (load check), `findings/nu_cmp.py <fixture> [-v]` (ordered comparison, known differences taken out), `findings/nu_modes.py <fixture> [iso] [cache] [failed]`, `findings/nu_twins.py` (mutation twins), `findings/nu_meta.py <fixture> <t1|t2|t3>` (metamorphic check, lci against lci), `findings/nu_reduce.py` (automatic reducer), `findings/nu_old.sh` (run with 5b2d0a9), `findings/nu_write.py` (writes this file and `issues-nu.json`). Source `findings/nu_env.sh` first.

## 1. A called workflow behind a caller `if:` that is true: a nested call with one skipped job gets the result `skipped`, so the jobs that need it never run and lci is green; GitHub runs them

- Key nu6. OS: linux.
- Duplicate check: none found. #66, #67 and #544 (closed) are about the result job of a call; none has a caller `if:` together with a nested call.

Minimal workflow (fixture `nu-min-nestedresult`):

```yaml
# .github/workflows/pass.yml
name: pass
on: push
jobs:
  release:
    if: github.event_name == 'push'     # true; without this line lci is right
    uses: ./.github/workflows/_release.yml
    with: {command: 'true'}
  report:
    needs: release
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::release=${{ needs.release.result }}, test ${{ needs.release.outputs.test }}"
---
# .github/workflows/_release.yml
on:
  workflow_call:
    inputs: {command: {type: string, required: true}}
    outputs:
      test: {value: "${{ jobs.test.result }}"}
jobs:
  test:
    uses: ./.github/workflows/_test.yml
    with: {command: "${{ inputs.command }}"}
  publish:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::publish=ran"; exit 1        # a real error in the release job
  rollback:
    needs: test
    if: always() && needs.test.result == 'failure'
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::rollback=ran"
  announce:
    needs: test
    if: always() && !contains(needs.*.result, 'failure')
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::announce=ran, test is ${{ needs.test.result }}"
---
# .github/workflows/_test.yml
on:
  workflow_call:
    inputs: {command: {type: string, required: true}, slow: {type: boolean, default: false}}
jobs:
  unit:
    runs-on: ubuntu-latest
    steps: [{run: "${{ inputs.command }}"}]
  slow:
    if: inputs.slow
    runs-on: ubuntu-latest
    steps: [{run: echo slow}]
```

`fail.yml` is `pass.yml` with `command: 'false'`.

**Expected (GitHub):** the skipped job `slow` does not count: `test` is `success` in `pass.yml` and `failure` in `fail.yml`.
- https://github.com/sankalphs/lci-difftest/actions/runs/51439656844 (`pass.yml`, conclusion `failure`): `release / publish` runs and fails; `release=failure, test success`.
- https://github.com/sankalphs/lci-difftest/actions/runs/51439656555 (`fail.yml`, conclusion `failure`): `release / rollback` runs, `release / announce` is skipped; `release=failure, test failure`.

**Actual (lci):** `needs.test.result` is `skipped` in both files, and `gaps` is empty.
- `pass.yml`: `publish` is skipped (`skip:needs-skipped`), so its error is not found: `release=success, test skipped`, and `lci run --workflow pass.yml` ends with exit 0, `ok: true`. **False green.**
- `fail.yml`: `rollback` is skipped and `announce` runs after the failed test (`announce=ran, test is skipped`), although `unit` failed.
Without the line `if: github.event_name == 'push'` lci gives the GitHub values. The error needs three things that are common together: a caller `if:` that the plan can decide (also `if: success()`), a second call inside the called workflow, and one job of that call with a false `if:` (also when only `needs: x` + `if: always()` of the inner call has a skipped job above it). A caller `if:` with `always()`, or one that reads `needs` outputs, gives the right result.

**Likely cause:** `internal/workflow/call.go:expandCall` sets `c.If = andIf(caller.If, cj.If)` for every inner job, also for the job that stands for a nested call (`cj.Call.Result`), which has no `if:` of its own. `internal/planner/callif.go:JobIf` then evaluates that text for the result job as a plain `if:` with the implicit `success()`, over a graph that has the skipped job: false, so `internal/planner/plan.go` gives the plan status `skip` (`skip:if-false`) before any job ran, and the run keeps it. The caller `if:` is checked by `CallIf` already.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nu-min-nestedresult   # pushes fx/nu-min-nestedresult, runs lci, compares
# or by hand
git clone -q -b fx/nu-min-nestedresult https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nu-min-nestedresult
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. `concurrency:` of a job that calls a reusable workflow is ignored: two calls of one group run at the same time and lci is green; GitHub queues or cancels a call

- Key nu1. OS: linux.
- Duplicate check: the title of #196 (closed) names it, but the fix covers only the deadlock check and the `concurrency:` of the called workflow. #197 is about `--parallel 1`. No open issue found.

Minimal workflow (fixture `nu-min-callconc`):

```yaml
# .github/workflows/_deploy.yml
on:
  workflow_call:
    inputs: {to: {type: string, required: true}}
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::deploy=start ${{ inputs.to }}"; sleep 45; echo "DIFF::end=${{ inputs.to }}"
---
# .github/workflows/newest.yml
name: newest
on: push
jobs:
  old:
    uses: ./.github/workflows/_deploy.yml
    with: {to: old}
    concurrency: {group: "nu-n-${{ github.run_id }}", cancel-in-progress: true}
  wait:
    runs-on: ubuntu-latest
    steps: [{run: sleep 20}]
  new:
    needs: wait
    uses: ./.github/workflows/_deploy.yml
    with: {to: new}
    concurrency: {group: "nu-n-${{ github.run_id }}", cancel-in-progress: true}
  report:
    needs: [old, new]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::result=old ${{ needs.old.result }}, new ${{ needs.new.result }}"
---
# .github/workflows/queue.yml
name: queue
on: push
jobs:
  # three calls of one group: GitHub runs one, keeps one waiting and cancels the third
  a: {uses: ./.github/workflows/_deploy.yml, with: {to: a}, concurrency: "nu-q-${{ github.run_id }}"}
  b: {uses: ./.github/workflows/_deploy.yml, with: {to: b}, concurrency: "nu-q-${{ github.run_id }}"}
  c: {uses: ./.github/workflows/_deploy.yml, with: {to: c}, concurrency: "nu-q-${{ github.run_id }}"}
  report:
    needs: [a, b, c]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::one_cancelled=${{ contains(needs.*.result, 'cancelled') }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51433419817 (`newest.yml`, conclusion `cancelled`): the call `new` cancels the running call `old`: `old / deploy` is cancelled and `needs.old.result` is `cancelled`. https://github.com/sankalphs/lci-difftest/actions/runs/51433419665 (`queue.yml`, conclusion `cancelled`): the calls run one after the other and one of the three is cancelled (`one_cancelled=true`).

**Actual (lci):** all calls run at the same time to their end: `result=old success, new success`, `one_cancelled=false`, exit 0, `ok: true`, `gaps: []` (3 of 3 runs). This is a false green, and two deployments of one group overlap, which the group must prevent.

**Likely cause:** `internal/runner/concurrency.go:legGroup` reads only `lr.j.Concurrency`, the group of the called job. The group of the calling job (`Call.Concurrency`) is read only in `callDeadlock` (#196). ADR 0113 has no such limit. The whole call is one entrant of the group: the group is taken before its first job starts and is free after its last job; with a matrix each leg of the call is one entrant (`nu-min-callconcmx`, https://github.com/sankalphs/lci-difftest/actions/runs/51441987833: three legs of one group, one is cancelled; a group with `matrix.to` in its name cancels none; lci runs all six).

When a concurrency cancel stops a call, GitHub evaluates the other jobs of the call as cancelled: a job with `if: cancelled()` runs, a job with the default `if:` or `!cancelled()` is `cancelled`, not `skipped` (https://github.com/sankalphs/lci-difftest/actions/runs/51432198587, jobs `cx / any`, `cx / nxt`; https://github.com/sankalphs/lci-difftest/actions/runs/51432198580). See the separate issue on fail-fast for the same rule (key nu3).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nu-min-callconc   # pushes fx/nu-min-callconc, runs lci, compares
# or by hand
git clone -q -b fx/nu-min-callconc https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nu-min-callconc
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. `max-parallel` and fail-fast of a matrix that calls a reusable workflow work per called job, not per call: with `max-parallel: 1` all legs deploy before the first leg is verified

- Key nu2. OS: linux.
- Duplicate check: none found. #696, #724 and #796 (closed) are about results, `if:` and outputs of one leg of such a call. ADR 0086 gives the strategy of the caller to each called job; it names no limit.

A canary or ring rollout. Minimal workflow (fixture `nu-min-callseq`, a false red):

```yaml
# .github/workflows/_ring.yml
on:
  workflow_call:
    inputs: {ring: {type: number, required: true}, before: {type: string, required: true}}
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - if: inputs.before != ''
        uses: actions/download-artifact@v4
        with: {name: "ring-${{ inputs.before }}"}
      - run: echo "DIFF::deploy=${{ inputs.ring }} after [$(cat state 2>/dev/null)]"
  verify:
    needs: deploy
    runs-on: ubuntu-latest
    steps:
      - run: echo "ring ${{ inputs.ring }} ok" > state
      - uses: actions/upload-artifact@v4
        with: {name: "ring-${{ inputs.ring }}", path: state}
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  # ring 2 starts when ring 1 (deploy and verify) has ended
  rollout:
    strategy:
      max-parallel: 1
      matrix: {include: [{ring: 1, before: ''}, {ring: 2, before: '1'}]}
    uses: ./.github/workflows/_ring.yml
    with: {ring: "${{ matrix.ring }}", before: "${{ matrix.before }}"}
```

and fixture `nu-min-callmp` (jobs that GitHub never starts):

```yaml
# .github/workflows/_rollout.yml
on:
  workflow_call:
    inputs: {region: {type: string, required: true}}
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::deploy=ran ${{ inputs.region }}"
  verify:
    needs: deploy
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::verify=ran ${{ inputs.region }}"; exit ${{ inputs.region == 'canary' && 1 || 0 }}
---
# .github/workflows/canary.yml
name: canary
on: push
jobs:
  # one region after the other; the first failure stops the rollout
  rollout:
    strategy:
      max-parallel: 1
      matrix: {region: [canary, eu, us]}
    uses: ./.github/workflows/_rollout.yml
    with: {region: "${{ matrix.region }}"}
---
# .github/workflows/_two.yml
on:
  workflow_call:
    inputs: {region: {type: string, required: true}}
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - if: inputs.region == 'bad'
        run: sleep 40; exit 1
      - run: echo "DIFF::build=ok ${{ inputs.region }}"
  migrate:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: sleep 90; echo "DIFF::migrate=done ${{ inputs.region }}"
      - if: cancelled()
        run: echo "DIFF::migrate=undo ${{ inputs.region }}"
---
# .github/workflows/otherjob.yml
name: otherjob
on: push
jobs:
  # `build` of one leg fails while the other leg is in `migrate`: fail-fast cancels the whole leg
  rollout:
    strategy: {matrix: {region: [bad, good]}}
    uses: ./.github/workflows/_two.yml
    with: {region: "${{ matrix.region }}"}
```

**Expected (GitHub):** a leg of the matrix is one whole run of the called workflow.
- https://github.com/sankalphs/lci-difftest/actions/runs/51435323269 (`nu-min-callseq`): ring 2 starts after `deploy` and `verify` of ring 1: `deploy=2 after [ring 1 ok]`, the run is green.
- https://github.com/sankalphs/lci-difftest/actions/runs/51433569293 (`canary.yml`): `rollout (canary) / verify` fails; the calls for `eu` and `us` never start (no jobs for them).
- https://github.com/sankalphs/lci-difftest/actions/runs/51433569317 (`otherjob.yml`): `rollout (bad) / build` fails while `rollout (good) / migrate` runs: fail-fast cancels `migrate` (`migrate=undo good`).

**Actual (lci):** `max-parallel` and fail-fast count the legs of each called job on their own (3 of 3 runs).
- `nu-min-callseq`: `deploy` of ring 2 runs before `verify` of ring 1: `actions/download-artifact` fails, exit 1. False red.
- `canary.yml`: `deploy=ran canary`, `deploy=ran eu`, `deploy=ran us`, then `verify` of canary fails. The rollout that the canary must stop is done in all regions.
- `otherjob.yml`: `migrate=done good`; the leg is `success` where GitHub has `cancelled`.
No gap is reported.

**Likely cause:** `internal/workflow/call.go` / `internal/planner/plan.go` copy the strategy of the caller to each called job (ADR 0086), and the scheduler in `internal/runner/runner.go` (the `jb.running < jb.pj.MaxParallel` test, and `legFinished` for fail-fast) works on one job. The slot and the fail-fast cancel belong to the leg of the call, over all its jobs.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nu-min-callseq   # pushes fx/nu-min-callseq, runs lci, compares
# or by hand
git clone -q -b fx/nu-min-callseq https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nu-min-callseq
lci run --json --os-policy strict --no-cache --parallel 4
```

The same commands with `nu-min-callmp` show the other two.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. Matrix call leg cancelled by fail-fast: `if: cancelled()` jobs of the called workflow are skipped in lci and `!cancelled()` jobs run; on GitHub it is the other way round

- Key nu3. OS: linux.
- Duplicate check: none found. #245, #246 and #463 (closed) are about `success()`/`failure()` over the ancestors; #724 is about the leg `if:` of a call after a failure.

Minimal workflow (fixture `nu-min-callff`):

```yaml
# .github/workflows/_deploy.yml
on:
  workflow_call:
    inputs: {region: {type: string, required: true}}
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: |
          if [ "${{ inputs.region }}" = bad ]; then sleep 20; exit 1; fi
          sleep 60
  rollback:
    needs: deploy
    if: cancelled()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::rollback=ran ${{ inputs.region }} deploy=${{ needs.deploy.result }}"
  on_failure:
    needs: deploy
    if: failure() || cancelled()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::on_failure=ran ${{ inputs.region }}"
  smoke:
    needs: deploy
    runs-on: ubuntu-latest
    steps: [{run: echo smoke}]
  unless:
    needs: deploy
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::unless=ran ${{ inputs.region }}"
  report:
    needs: [deploy, rollback, smoke, unless]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::results=${{ inputs.region }} ${{ join(needs.*.result, ' ') }}"
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  rollout:
    strategy: {matrix: {region: [bad, slow]}}
    uses: ./.github/workflows/_deploy.yml
    with: {region: "${{ matrix.region }}"}
  after:
    needs: rollout
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::rollout=${{ needs.rollout.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51433425814. Leg `bad` fails, fail-fast cancels leg `slow`. The rest of the call `rollout (slow)` is evaluated as cancelled:

| job of `rollout (slow)` | GitHub | lci |
| --- | --- | --- |
| `rollback` (`if: cancelled()`) | runs, `needs.deploy.result` is `cancelled` | skipped |
| `on_failure` (`if: failure() \|\| cancelled()`) | runs | skipped |
| `smoke` (default `if:`) | cancelled | skipped |
| `unless` (`if: !cancelled()`) | cancelled | **runs** |
| `report`: `join(needs.*.result, ' ')` | `cancelled success cancelled cancelled` | `cancelled skipped skipped success` |

**Actual (lci):** last column, 3 of 3 runs. The rollback job never runs, and a job that must not run after a cancel does. `gaps` is empty.

**Likely cause:** `internal/planner/callif.go:LegIf`: the context of the leg (`internal/runner/runner.go:legBase`) gives the result `cancelled` of the needed leg, but nothing tells the job status functions that the call leg itself was cancelled, so `cancelled()` is false for every job. A leg whose call was cancelled needs `cancelled()` true, and the result `cancelled` for a job that this makes false. A single job with a cancelled need is no such case: there both sides give `skipped`, and a job timeout inside a call matches too (five generated files).

The error annotation differs as well: GitHub names the call leg, `The strategy configuration was canceled because "rollout.bad" failed`; lci names the called job, `"rollout/deploy.bad"` (`internal/runner/runner.go:legFinished`, `ff.leg`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nu-min-callff   # pushes fx/nu-min-callff, runs lci, compares
# or by hand
git clone -q -b fx/nu-min-callff https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nu-min-callff
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. (low) In a job with `container:` or `services:`, GitHub's `steps` context has one more entry (outcome `success`) from the first step on, so `!contains(steps.*.outcome, 'success')` skips a step that lci runs

- Key nu4. OS: linux.
- Duplicate check: none found (`Initialize containers`, `steps.*`).

Minimal workflow (fixture `nu-min-ctrsteps`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  host:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::before=[${{ join(steps.*.outcome) }}]"
      - {id: t, run: exit 1}
      - if: always() && !contains(steps.*.outcome, 'success')
        run: echo "DIFF::nothing_passed=ran"
  container:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: echo "DIFF::before=[${{ join(steps.*.outcome) }}]"
      - {id: t, run: exit 1}
      - if: always() && !contains(steps.*.outcome, 'success')
        run: echo "DIFF::nothing_passed=ran"
  service:
    runs-on: ubuntu-latest
    services: {redis: {image: "redis:7-alpine"}}
    steps:
      - run: echo "DIFF::before=[${{ join(steps.*.outcome) }}]"
      - {id: t, run: exit 1}
      - if: always() && !contains(steps.*.outcome, 'success')
        run: echo "DIFF::nothing_passed=ran"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51434475868. The `Initialize containers` step of the runner has an entry in `steps` with a random 32-digit hexadecimal id, no outputs, outcome and conclusion `success`. In `container` and `service`: `before=[success]`, and the step `nothing_passed` is skipped. In `host`: `before=[]`, `nothing_passed` runs.

**Actual (lci):** `before=[]` and `nothing_passed=ran` in all three jobs. `toJSON(steps)`, `join(steps.*.outcome)` and `steps.*.conclusion` differ in the same way.

**Likely cause:** the steps context (`internal/runner`, filled only by the steps of the workflow file). One entry with a random id before the first step, for a job with a container or services, gives the same values.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nu-min-ctrsteps   # pushes fx/nu-min-ctrsteps, runs lci, compares
# or by hand
git clone -q -b fx/nu-min-ctrsteps https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nu-min-ctrsteps
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. (low) Annotations of a cancelled job: `Canceling since a higher priority waiting request for <group> exists` is missing for a concurrency cancel, and `The operation was canceled.` for a job timeout

- Key nu5. OS: linux.
- Duplicate check: #99 (closed) added the texts for fail-fast and the time limit, not these two.

Minimal workflow (fixture `nu-min-cancelann`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  running:            # cancelled while it runs
    runs-on: ubuntu-latest
    concurrency: {group: "nu-a-${{ github.run_id }}", cancel-in-progress: true}
    steps: [{run: sleep 90}]
  wait:
    runs-on: ubuntu-latest
    steps: [{run: sleep 15}]
  newer:
    needs: wait
    runs-on: ubuntu-latest
    concurrency: {group: "nu-a-${{ github.run_id }}", cancel-in-progress: true}
    steps: [{run: echo newer}]
  limit:              # cancelled by its time limit
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps: [{run: sleep 100}]
  # one of these three is cancelled while it waits
  q1: {runs-on: ubuntu-latest, concurrency: "nu-b-${{ github.run_id }}", steps: [{run: sleep 20}]}
  q2: {runs-on: ubuntu-latest, concurrency: "nu-b-${{ github.run_id }}", steps: [{run: sleep 20}]}
  q3: {runs-on: ubuntu-latest, concurrency: "nu-b-${{ github.run_id }}", steps: [{run: sleep 20}]}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51435757100, error annotations:
- `running`: `Canceling since a higher priority waiting request for nu-a-51435757100 exists` and `The operation was canceled.`
- the one of `q1`, `q2`, `q3` that is cancelled while it waits: `Canceling since a higher priority waiting request for nu-b-51435757100 exists`
- `limit`: `The job has exceeded the maximum execution time of 1m0s` and `The operation was canceled.`

**Actual (lci):** `running`: only `The operation was canceled.`; the waiting job: none; `limit`: only `The job has exceeded the maximum execution time of 1m0s`.

**Likely cause:** `internal/runner/output.go:canceled` leaves the job timeout out on purpose (its comment names run 47803291276, which showed no such error; job `limit` here and job `w00.yml/cx` of `nu-f1` do show it), and nothing calls `jobIssue` for `ReasonConcurrency` as `failFastCanceled` does for fail-fast (`internal/runner/leg.go`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nu-min-cancelann   # pushes fx/nu-min-cancelann, runs lci, compares
# or by hand
git clone -q -b fx/nu-min-cancelann https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nu-min-cancelann
lci run --json --os-policy strict --no-cache --parallel 8
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no `annotations` in its result and writes none of these texts in the logs, so this is not "(main only)".

## Generated files

| Fixture | Seed | Files | Jobs | Steps | `DIFF::` values | GitHub runs |
| --- | --- | --- | --- | --- | --- | --- |
| nu-f1 | 11 | 16 | 189 | 1268 | 1373 | 51430628493 to 51430629078 |
| nu-f2 | 22 | 16 | 224 | 1356 | 859 | 51432188386 to 51432188743 |
| nu-f3 | 33 | 16 | 235 | 1335 | 868 | 51432198528 to 51432198959 |
| nu-f4 | 44, twins | 13 | 271 | 2526 | 2859 | 51435561589 to 51435561774 |
| total | | 61 | 919 | 6485 | 5959 | |

In nu-f2 and nu-f3 a quoting error of the generator (`needs` printed with an unescaped `"` in `sed`) failed the first step of most jobs, on both sides, so these two files test mostly the failure paths. It is fixed in nu-f4. The generator changed after nu-f1 to nu-f3 were published: their seeds do not give the same files today.

Minimal fixtures, checked on GitHub: nu-min-nestedresult, nu-min-callconc, nu-min-callconcmx, nu-min-callseq, nu-min-callmp, nu-min-callff, nu-min-ctrsteps, nu-min-cancelann. nu-min-nestedresult was pushed twice (first form did not show the difference: its run is not used).

## What matched

- Everything in the table that is not in issues 1 to 6 or in the list of known differences: outputs up and values down through three levels of calls, `secrets: inherit` and mapped dummy secrets, three levels of composite actions with posts and equal step ids, heredoc, large and Unicode values, several background writers, `case()`, anchors, `strategy` from outputs, `job.workflow_*`, job time limits (alone and in a call), fail-fast and concurrency cancels of plain jobs with their steps, posts and `needs`, artifacts and caches between jobs, containers and a redis service.
- Mutations: 48 twins in nu-f4 (a copy of a job with one changed operator, function, id, key, `needs` or step order). 22 change a value on GitHub and in lci in the same way, 24 change nothing on both sides, 2 differ only by the known `steps` entries of wait steps.
- Modes (lci against its own harness run, values compared): nu-f1 `--isolate --parallel 3` 1376, default mode with the cache twice 1376 each, `--failed` 1376; nu-f4 `--isolate --parallel 3` 2858, default mode with the cache twice 2858 and 2843, `--failed` 2843. All differences are the race of a skipped background step (pn4), run-made cache keys, and `cx` jobs whose cancel came later because all slots were busy or, with `--failed`, did not come because the passed job `cy` is not run again; and one job that lost its fixed service port to its twin (pu12, known). The second run of a red fixture has no cached job (all jobs ran again with equal values); a full hit was seen with nu-min-callconc (13 of 13 cached, 0 s).
- Metamorphic check on nu-f4, lci against lci, no GitHub run (a change that keeps the meaning must keep every value): `if: github.event_name == 'push'` on every job and step without `if:` (2858 values), `if: success()` in the same places (2858), each workflow called by a new one-job workflow behind a true `if:` (2823). The differences are issue 1, which each of the three shows (in the third, whole jobs after the call are lost), the pn4 race, and `github.workflow_ref == job.workflow_ref`, which is false inside a call.

## Known differences seen again (no new comment)

#862 and #863 (names and ids of wait, cancel and parallel steps in `steps`), pn4 (skipped background step and cancel), pk1 (`job.status` empty in a default step name), #960 (indirect needs in a job `if:`; one mutation hit it, `w10.yml` job `j5m` of nu-f4), `Post Run <composite>` rows.

Very low, not filed: on a cache miss lci sets the output `cache-matched-key` of `actions/cache` to an empty text and GitHub does not set it (visible only in `toJSON(steps)`). A called job of a matrix call that the plan skips is one row with the raw expression in lci and one skipped row for each leg on GitHub.

## Not verified

- `snapshot:` (GitHub refuses it for this account), `queue: max` with more than two waiting jobs, Windows.
- nu-f2 and nu-f3 in the modes `--isolate`, cache and `--failed` (stopped after the quoting error was found; nu-f1 and nu-f4 ran instead).
- The automatic reducer (`nu_reduce.py`) was used for issue 1 only; the others were reduced by hand.
- The deployment environment `nu-env` was made by jobs with `environment:`. The API path is refused here, so it could not be listed or deleted.

## Notes for the next run

`nu_cmp.py`, `nu_twins.py`, `nu_modes.py` and `nu_meta.py` read the work folder of the last harness run; that folder is removed, so run `python3 harness/linux_host.py linux <fixture>` first. `out/nu-*` has the GitHub logs, `linux.json` and the text of each comparison.

## Filing (orchestrator)
- nu6 #1195, nu1 #1196, nu2 #1197, nu3 #1194, nu4 #1198, nu5 #1199. All repeated on e0abca6; nu1, nu2 (callseq), nu3 and nu6 also on 5b2d0a9.
- nu-m1 and nu-m2 were not published and are not in main.
