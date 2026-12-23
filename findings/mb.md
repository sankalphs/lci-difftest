# MB: timelines (what overlaps in time), lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. mb1, mb3 and mb4 are false greens.

Tools: `findings/mb_gen.py <fixture> <seed> [files] [kinds]` (generator), `findings/mb_hand1.py`, `mb_hand2.py` (hand-written timelines), `findings/mb_cmp.py <fixture>` (comparison per workflow), `findings/mb_modes.py <fixture> [kinds]` (other options of lci, sleeps / 10), `findings/mb_show.py <repo> <lci args>` (one run, short form), `findings/mb_write.py` (writes this file and `issues-mb.json`). Set the variables of `findings/mb_env.sh` first.

## 1. Job `concurrency:`: when the running job of a group ends, the jobs and legs that it starts enter the group first on GitHub and cancel the one that waits; lci starts the waiting one, and the run is green (false green)

- Key mb1. OS: linux.
- Duplicate check: #59, #101, #195, #196, #197 (closed) and #1196, #1216, #1219 (open) are about other rules of the groups.

Minimal workflows (fixture `mb-min-order`, which has three equal copies of each):

```yaml
# .github/workflows/chain1.yml
name: chain1
on: push
jobs:
  build: {runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: sleep 20}]}
  eu: {runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "mb-chn1-${{ github.run_id }}", steps: [{run: sleep 45}]}
  us: {needs: eu, runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "mb-chn1-${{ github.run_id }}", steps: [{run: sleep 10}]}
  hotfix:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: mb-chn1-${{ github.run_id }}
    steps:
      - run: echo "DIFF::hotfix=ran"; sleep 10
  report:
    needs: [us, hotfix]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::results=us ${{ needs.us.result }}, hotfix ${{ needs.hotfix.result }}"
---
# .github/workflows/rollout1.yml
name: rollout1
on: push
jobs:
  build: {runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: sleep 20}]}
  rollout:                       # one region after the other
    strategy: {max-parallel: 1, matrix: {region: [eu, us]}}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: mb-ord1-${{ github.run_id }}
    steps:
      - run: echo "DIFF::rollout=${{ matrix.region }}"; sleep 45
  hotfix:                        # waits for the group while the first region is deployed
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: mb-ord1-${{ github.run_id }}
    steps:
      - run: echo "DIFF::hotfix=ran"; sleep 10
  report:
    needs: [rollout, hotfix]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::results=rollout ${{ needs.rollout.result }}, hotfix ${{ needs.hotfix.result }}"
```

**Expected (GitHub):** `hotfix` waits for the group while the first deployment runs. When that one ends, GitHub first creates what it makes ready (the job `us` that needs it, or the next leg of the `max-parallel: 1` matrix). The new entrant replaces the waiting one, and only then the group is free. `hotfix` is `cancelled`, never starts, and the run is `cancelled`. 6 of 6 runs:
- `chain1` to `chain3`: https://github.com/sankalphs/lci-difftest/actions/runs/51461469504, https://github.com/sankalphs/lci-difftest/actions/runs/51461469475, https://github.com/sankalphs/lci-difftest/actions/runs/51461469467 (`us success, hotfix cancelled`)
- `rollout1` to `rollout3`: https://github.com/sankalphs/lci-difftest/actions/runs/51461469440, https://github.com/sankalphs/lci-difftest/actions/runs/51461469471, https://github.com/sankalphs/lci-difftest/actions/runs/51461469569 (`rollout success, hotfix cancelled`)

**Actual (lci):** `hotfix` starts when `eu` ends, and `us` waits for it: `us success, hotfix success`, exit 0, `ok: true`, `gaps: []` (3 of 3 runs, each with the six workflows).

The same rule in other forms (fixture `mb-order2`; `h` runs, `x` waits, `b` comes after `h`; lci values from 3 runs):

| case | GitHub | lci |
| --- | --- | --- |
| `b` needs `h`, `if: always()`, and `h` was cancelled by `x` (`cancel-in-progress: true`): the cleanup job of the old deployment cancels the new deployment | `h=cancelled b=success x=cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51463180719 | `x=success` |
| `b` needs `h`, `if: failure()` (a rollback), `h` fails | `x=cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51463180774 | `x=success` |
| a skipped job between `h` and `b` | `x=cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51463180830 | `x=success` |
| two jobs behind `h` in the group | `x=cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51463181076 | `x=success` |
| `x` waits in another workflow of the same push (group with `github.sha`, fixture `mb-t3`, `y1chain.yml` and `y2wait.yml`) | `x=cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51463778209, `h=success b=success` https://github.com/sankalphs/lci-difftest/actions/runs/51463778263 | `x=success` |
| a job without the group runs between `h` and `b` | `x=success` https://github.com/sankalphs/lci-difftest/actions/runs/51463180812 | the same |

**Likely cause:** `internal/runner/runner.go:schedule`: at the end of a leg `conc.release(d.lr)` moves the waiting leg to `conc.ready` before `legFinished` makes the next leg or the dependents ready, and the loop starts `conc.ready` first. The jobs that become ready must call `arrive` while the ended leg still counts as the holder.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-order   # pushes fx/mb-min-order, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-order https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-order
lci run --json --os-policy strict --no-cache --parallel 20
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. Matrix with a cancelled and a failed leg: on GitHub the leg that ends first without success gives `needs.<job>.result` (also for the jobs of a called workflow); lci always says `failure`, so after a time limit or a cancel `if: failure()` jobs run and `if: !failure()` jobs are skipped

- Key mb2. OS: linux.
- Duplicate check: #696 (closed) is about `jobs.<id>.result` of a matrix call. No issue about the order of the legs.

Minimal workflow (fixture `mb-min-mxresult`):

```yaml
# .github/workflows/timeout-then-fail.yml
name: timeout-then-fail
on: push
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        include: [{k: bad, secs: 110, code: 1, limit: 5}, {k: slow, secs: 150, code: 0, limit: 1}]
    runs-on: ubuntu-latest
    timeout-minutes: ${{ matrix.limit }}
    steps:
      - run: sleep ${{ matrix.secs }}; exit ${{ matrix.code }}
  on_failure: {needs: test, if: "failure()", runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: "echo DIFF::on_failure=ran"}]}
  not_failed: {needs: test, if: "${{ !failure() }}", runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: "echo DIFF::not_failed=ran"}]}
  by_result: {needs: test, if: "always() && needs.test.result == 'failure'", runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: "echo DIFF::by_result=ran"}]}
  report:
    needs: test
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::test=${{ needs.test.result }}"
```

**Expected (GitHub):** leg `slow` is cancelled by its time limit after 1 minute, leg `bad` fails after 110 seconds. `needs.test.result` is `cancelled`, not `failure`:

| what ends first, then | GitHub `needs.test.result` | jobs that run | lci |
| --- | --- | --- | --- |
| time limit, then failure | `cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51461564755 | `not_failed` | `failure`: `on_failure`, `by_result` |
| concurrency cancel, then failure (`cancel-then-fail.yml`) | `cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51461564782 | `not_failed` | `failure`: `on_failure`, `by_result` |
| time limit, then a failure that fail-fast answers (`timeout-then-failfast.yml`) | `cancelled` https://github.com/sankalphs/lci-difftest/actions/runs/51461564727 | `not_failed` | `failure`: `on_failure`, `by_result` |
| failure, then time limit | `failure` https://github.com/sankalphs/lci-difftest/actions/runs/51461564774 | `on_failure`, `by_result` | the same |
| failure, then concurrency cancel | `failure` https://github.com/sankalphs/lci-difftest/actions/runs/51461564693 | `on_failure`, `by_result` | the same |
| failure, then fail-fast cancels the others | `failure` https://github.com/sankalphs/lci-difftest/actions/runs/51461564916 | `on_failure`, `by_result` | the same |

A leg that fails with `continue-on-error: true` does not count: failure (tolerated), then time limit, then failure gives `cancelled` (https://github.com/sankalphs/lci-difftest/actions/runs/51463778380, job `m`; lci: `failure`). The generated fixtures show the same in three more matrix jobs (for example https://github.com/sankalphs/lci-difftest/actions/runs/51458713783 job `e2`, https://github.com/sankalphs/lci-difftest/actions/runs/51460332324 job `m`, https://github.com/sankalphs/lci-difftest/actions/runs/51461853846 job `m`).

The same rule gives the result of a call of a reusable workflow (fixture `mb-callres`, https://github.com/sankalphs/lci-difftest/actions/runs/51465397509): job `slow` of the called workflow reaches its time limit, then job `bad` fails: `needs.<call>.result` is `cancelled` and a job with `if: failure()` is skipped; when `bad` fails first the result is `failure`. lci gives `failure` for both calls and runs the `if: failure()` job (3 of 3 runs).

**Actual (lci):** `needs.test.result` is `failure` in all six cases (3 of 3 runs). In the first three cases the `if: failure()` job runs, which GitHub skips, and the `if: ${{ !failure() }}` job, which GitHub runs, is skipped: an error in it is not found.

**Likely cause:** `internal/runner/runner.go:jobStatus` looks for a failed leg first and then for a cancelled one, and `callConclusion` does the same for the jobs of a call. They need the end order of the legs, which `jobRun.finished` and `LegResult.seq` already have. With `--parallel 1` the end order of lci is the order of the legs, which is not the one on GitHub.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-mxresult   # pushes fx/mb-min-mxresult, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-mxresult https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-mxresult
lci run --json --os-policy strict --no-cache --parallel 20
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. Leg cache: the second `lci run` of a workflow with a job `concurrency:` group is green: the cancelled leg passes alone, and the gap `unsupported:concurrency-parallel-1` is gone, so `--require-parity` passes too (false green)

- Key mb3. OS: linux.
- Duplicate check: #197 (closed) made the gap; #1131 (open) is about outputs of a matrix job in the second run.

Minimal workflow (fixture `mb-min-group`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps: [{run: sleep 40}]
  deploy:
    # one deployment at a time: GitHub runs one, keeps one waiting and cancels the third
    strategy: {fail-fast: false, matrix: {to: [a, b, c]}}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: "mb-dep-${{ github.ref }}"
    steps:
      - run: echo "DIFF::deploy=${{ matrix.to }}"; sleep 15
  report:
    needs: deploy
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::deploy=${{ needs.deploy.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51458824607 (`cancelled`): one of the three legs is cancelled, `deploy=cancelled`. This is so in every run of the commit.

**Actual (lci), two runs one after the other on a clean tree:**

| command | first run | second run |
| --- | --- | --- |
| `lci run --parallel 6` | exit 1, `deploy (b)` `cancelled:concurrency`, `deploy=cancelled` | **exit 0**, `ok: true`, `gaps: []`, `deploy=success` |
| `lci run --require-parity` (default `--parallel 1`) | exit 4, gap `concurrency:w.yml/deploy` (#197) | **exit 0**, `ok: true`, `gaps: []` |

3 of 3 repeats; `--isolate --parallel 6` and `--hosted --parallel 6` (one try each) do the same. `lci status` then says `passed locally` for the commit, so running it again is enough to get a green result that GitHub never gives.

**Likely cause:** `internal/runner/runner.go:schedule` takes a cached leg (`cacheHit`, `cachedLeg`) before it evaluates the group: the leg does not enter its group (`conc.arrive`) and is not seen by `serial.note`. The gap itself is kept in `LegResult.concGap`, which the cache entry does not store. The gap `unsupported:concurrency-expression` is lost in the second run in the same way. A leg with a `concurrency:` group could stay out of the cache, or a cached leg could enter its group and keep the gap.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-group   # pushes fx/mb-min-group, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-group https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-group
lci run --json --parallel 6; echo "exit $?"; lci run --json --parallel 6; echo "exit $?"
git commit -q --allow-empty -m next
lci run --json --require-parity; echo "exit $?"; lci run --json --require-parity; echo "exit $?"
```

The harness runs lci with `--no-cache`, so its report does not show this; use the commands by hand.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 is green in the second run with `--parallel 6` too, so this is not "(main only)"; it has no gap for `--parallel 1` in any run (#197).

## 4. `--parallel 2` or more, but fewer slots than jobs: legs of one `concurrency:` group arrive one after the other, nothing is cancelled and lci gives no gap (false green); #197 covers only `--parallel 1`

- Key mb4. OS: linux.
- Duplicate check: #197 (closed): only `--parallel 1`.

Minimal workflow (fixture `mb-min-group`, `--parallel 2`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps: [{run: sleep 40}]
  deploy:
    # one deployment at a time: GitHub runs one, keeps one waiting and cancels the third
    strategy: {fail-fast: false, matrix: {to: [a, b, c]}}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: "mb-dep-${{ github.ref }}"
    steps:
      - run: echo "DIFF::deploy=${{ matrix.to }}"; sleep 15
  report:
    needs: deploy
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::deploy=${{ needs.deploy.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51458824607 (`cancelled`): one leg of `deploy` is cancelled, `deploy=cancelled`.

**Actual (lci, 3 of 3 runs each):**
- `--parallel 2`: `test` has one slot, the three legs of `deploy` take the other one after the other: `deploy=success`, exit 0, `ok: true`, `gaps: []`, also with `--require-parity`.
- `--parallel 3` and more: `deploy (b)` is `cancelled:concurrency`, exit 1.
- `--parallel 1`: exit 0 with the gap `unsupported:concurrency-parallel-1`.

So the result of the same commit depends on the number of slots, and only `--parallel 1` tells it. In a repository with many jobs the same happens with `--parallel 4` or `8`.

**Likely cause:** a leg joins its group only when it has a free slot (`internal/runner/runner.go:schedule`, ADR 0113), and `serialGroups` is made only for `parallel == 1`. A leg that is ready but has no slot could enter its group at once (a waiting leg needs no slot), or `serial.note` could also run when a leg was held back by the slot limit.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-group   # pushes fx/mb-min-group, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-group https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-group
lci run --json --os-policy strict --no-cache --parallel 2; echo "exit $?"
lci run --json --os-policy strict --no-cache --parallel 3; echo "exit $?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. A matrix leg that waits for its `concurrency:` group is not cancelled by fail-fast until the group is free: the jobs behind the matrix start too late, and in about half of the runs the `if: always()` steps of the leg run although it never started

- Key mb5. OS: linux.
- Duplicate check: #216, #753 (closed) are about a leg that runs. No issue about a waiting leg.

Minimal workflow (fixture `mb-min-ffwait`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  running:                       # an older deployment to prod
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: mb-prod-${{ github.run_id }}
    steps:
      - run: sleep 90; echo "DIFF::running=went on to its end"
  build: {runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: sleep 15}]}
  deploy:                        # leg prod waits for its group, leg test fails
    needs: build
    strategy: {matrix: {env: [prod, test]}}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: mb-${{ matrix.env }}-${{ github.run_id }}
    steps:
      - run: echo "DIFF::start=${{ matrix.env }}"; sleep 5; test ${{ matrix.env }} = prod
      - if: always()
        run: echo "DIFF::cleanup=${{ matrix.env }} ${{ job.status }}"
  stop:                          # stops the deployment that still runs
    needs: deploy
    if: failure()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: {group: "mb-prod-${{ github.run_id }}", cancel-in-progress: true}
    steps:
      - run: echo "DIFF::stop=ran"
  report:
    needs: [running, deploy, stop]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::results=running ${{ needs.running.result }}, deploy ${{ needs.deploy.result }}, stop ${{ needs.stop.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51460325458: `deploy (test)` fails, fail-fast cancels the waiting leg `deploy (prod)` at once (no step runs). `stop` starts and cancels `running`: `results=running cancelled, deploy failure, stop success`. The same in https://github.com/sankalphs/lci-difftest/actions/runs/51458242121.

**Actual (lci):**
- `deploy (prod)` stays in the group until `running` has ended after 90 seconds. Only then `deploy` is done and `stop` starts, with nothing left to stop: `results=running success, deploy failure, stop success` (3 of 3 runs).
- In about half of the runs (18 of 32 runs of a short form) the leg is then started with its cancelled context: the first step is `cancelled`, and the `if: always()` step runs: `cleanup=prod cancelled`. On GitHub the leg has no steps. A cleanup step that deletes or unlocks something runs for a deployment that never began.

**Likely cause:** `internal/runner/runner.go:legFinished` cancels `jb.ctx` and the legs that are not started, but a leg that waits in `concState` (`pending`) stays there and still counts in `jb.running`. When the group is free, `launch` starts it. `internal/runner/xgroup.go:holdGroup` then has a `select` over `t.granted` and `jobCtx.Done()`, both ready, so Go picks one at random; after `granted` the steps are evaluated.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-ffwait   # pushes fx/mb-min-ffwait, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-ffwait https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-ffwait
lci run --json --os-policy strict --no-cache --parallel 6   # some times, for the cleanup step
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. (main only) (low) Default `--parallel 1`: a matrix with `max-parallel: 1` and a `concurrency:` group gets the gap `unsupported:concurrency-parallel-1`, so `--require-parity` fails, although GitHub runs the legs one after the other and cancels none (false red)

- Key mb6. OS: linux.
- Duplicate check: #197 (closed) made the gap.

Minimal workflow (fixture `mb-min-mp1gap`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  deploy:                        # one region after the other
    strategy: {max-parallel: 1, matrix: {region: [eu, us, asia]}}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    concurrency: {group: "mb-mp1-${{ github.ref }}", cancel-in-progress: true}
    steps:
      - run: echo "DIFF::deploy=${{ matrix.region }}"; sleep 5
  report:
    needs: deploy
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::result=${{ needs.deploy.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51461655529 (`success`): the next leg is created when the one before has ended, so the legs never meet in the group. The same with `cancel-in-progress: false` and with a matrix from a job output: https://github.com/sankalphs/lci-difftest/actions/runs/51460819595, https://github.com/sankalphs/lci-difftest/actions/runs/51460819268.

**Actual (lci, 3 of 3 runs):** all legs pass as on GitHub, but `lci run --require-parity` ends with exit 4 and `gaps: [{"id": "concurrency:w.yml/deploy", "reason": "unsupported:concurrency-parallel-1"}]`. With `--parallel 4` there is no gap and exit 0.

**Likely cause:** `internal/runner/concurrency.go:serialGroups.note` takes every two legs of one job as a pair that GitHub may run at the same time. ADR 0113 says so for `max-parallel: 1` too, "which no GitHub run tested". Two legs of one job are no pair when `MaxParallel` is 1.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-mp1gap   # pushes fx/mb-min-mp1gap, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-mp1gap https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-mp1gap
lci run --json --os-policy strict --no-cache --require-parity; echo "exit $?"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no such gap and ends with exit 0.

## 7. (low) A job that `cancel-timeout-minutes` ends has no outputs on GitHub; lci still gives the outputs that were set before to the next jobs

- Key mb7. OS: linux.
- Duplicate check: #336 (closed) added the limit; the outputs were not compared there.

Minimal workflow (fixture `mb-min-canceltmo`):

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    cancel-timeout-minutes: 1
    outputs: {url: "${{ steps.up.outputs.url }}"}
    steps:
      - id: up
        run: echo "url=https://preview.example.com" >> $GITHUB_OUTPUT
      - run: sleep 100
      - if: always()
        run: sleep 100          # still runs when cancel-timeout-minutes is over
  quick:                        # the same without the second limit
    runs-on: ubuntu-latest
    timeout-minutes: 1
    outputs: {url: "${{ steps.up.outputs.url }}"}
    steps:
      - id: up
        run: echo "url=https://preview.example.com" >> $GITHUB_OUTPUT
      - run: sleep 100
  report:
    needs: [deploy, quick]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: echo "DIFF::deploy=${{ needs.deploy.result }} [${{ needs.deploy.outputs.url }}]"
      - run: echo "DIFF::quick=${{ needs.quick.result }} [${{ needs.quick.outputs.url }}]"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51462174837: `deploy=cancelled []`, `quick=cancelled [https://preview.example.com]`. A job that ends within the limit keeps its outputs, also when it was cancelled. A job that GitHub ends because the limit is over does not send them. The same after a concurrency cancel: https://github.com/sankalphs/lci-difftest/actions/runs/51460819213.

**Actual (lci, 3 of 3 runs):** `deploy=cancelled [https://preview.example.com]`. A cleanup job with `if: always() && needs.deploy.outputs.url != ''` runs in lci and is skipped on GitHub.

**Likely cause:** `internal/runner/leg.go:runLeg` calls `r.jobOutputs(lr)` for every leg. When `endsJob` (`internal/runner/control.go`) gave the leg its end, the outputs must stay empty.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mb-min-canceltmo   # pushes fx/mb-min-canceltmo, runs lci, compares
# or by hand
git clone -q -b fx/mb-min-canceltmo https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mb-min-canceltmo
lci run --json --os-policy strict --no-cache --parallel 6
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives the same outputs, so this is not "(main only)".


## Measured GitHub facts

| Question | GitHub | Run | lci |
| --- | --- | --- | --- |
| Matrix leg cancelled by a job in its `concurrency:` group: does fail-fast stop the other legs? | no | 51458242048, 51458242131 | the same |
| Matrix leg cancelled by its `timeout-minutes`: does fail-fast stop the other legs? | no | 51458242187 | the same |
| Job with `continue-on-error: true` that is cancelled (time limit, newer job, replaced while it waits) | `needs.<id>.result` is `cancelled`, a job with the default `if:` is skipped, the run is `cancelled` | 51458241982, 51458242083, 51458242076, 51458242434 | the same |
| Job behind a cancelled job: `cancelled()`, `failure()`, `!cancelled()`, `always()` | false, false, true, true | the same runs | the same |
| Does a leg that waits in its group count for `max-parallel`? | yes | 51458241960 (start times) | the same |
| Fail-fast: does it start when the step fails or when the leg ends (long `always()` step)? | when the leg ends | 51458242045 | the same |
| Fail-fast: leg with `continue-on-error` that fails, leg that waits for a `max-parallel` slot, leg with `continue-on-error` that runs | no cancel; cancelled; cancelled | 51458242192 | the same |
| Fail-fast and a leg that waits in a concurrency group | cancelled at once, no step runs | 51458242121, 51460325458 | mb5 |
| `needs.<id>.result` of a matrix with failed and cancelled legs | the leg that ends first without success | 51461564755, 51461564782, 51461564774, 51461564693, 51463778380 | mb2 |
| `needs.<call>.result` of a called workflow with a cancelled and a failed job | the job that ends first without success | 51465397509 | mb2 |
| A job ends: do its dependents or the waiting entrant get the group? | the dependents and next legs enter first | 51461469504, 51461469440, 51463180719 | mb1 |
| `max-parallel: 1` with one group for all legs, with and without `cancel-in-progress` | no leg is cancelled | 51460819595, 51460819268, 51461655529 | right; mb6 for the gap |
| Holder cancelled while it has a long `always()` step; a third job arrives in that time | the third one replaces the waiting one, and starts after the cleanup | 51460819578 | the same |
| Does time in the group count for `timeout-minutes`? | no | 51460819212 | the same |
| Outputs of a cancelled leg (set before the cancel, or in an `always()` step after it) | they reach `needs` | 51458242076, 51458241982 | the same |
| Outputs of a job that `cancel-timeout-minutes` ends | none | 51462174837, 51460819213 | mb7 |
| Composite action with a step `timeout-minutes`, inner `always()` / `cancelled()` / `failure()` steps, `continue-on-error`; step limit then job limit | see run | 51460819293 | the same |
| Job with `container:` and `services:` cancelled by a newer job | later `always()` and `cancelled()` steps run in the container | 51460819403 | the same, no container is left |
| Four workflows of one push with one workflow group, no `cancel-in-progress` | two succeed, two are cancelled (which ones changes) | 51458818149, 51458817992, 51458818260, 51458818050 | two and two |
| Three workflows, one group, `cancel-in-progress: true` | one succeeds, two are cancelled | 51458818171, 51458818089, 51458818134 | the same |
| Group from `github.head_ref \|\| github.run_id`, or with `github.workflow` | no cancel | 51458818055, 51458818002 | the same |
| Job groups across three workflows of one push (runs, waits, newer) | the waiting job is cancelled, the other two succeed | 51463778207, 51463778292, 51463778298 | the same |
| Three jobs with one `environment:` at the same time, no `concurrency:` | they run at the same time | 51460819173 | the same |
| Run with a failed job and a cancelled job | the run is `cancelled` or `failure`; in the measured runs the first one that `continue-on-error` does not tolerate decides | 51463180774 (`failure`), 51461853643 (`cancelled`) | lci has no run conclusion, exit 1 in both |

## Fixtures

| Fixture | Seed | Files | GitHub |
| --- | --- | --- | --- |
| mb-g1 | 11 | 9 | matched, but `w00conc`, `w03conc` (events too close: first version of the generator) |
| mb-g2 | 22 | 12 | matched, but mb1 and mb2 in `w05mix` |
| mb-g3 | 333 | 16 | matched, but mb2 in `w09mix` |
| mb-g4 | 4444 | 14 | matched, but mb2 in `w00conc`, `w01mix`, `w13conc`, #945 in `w03tmo`, and an entrant that came while the cleanup of the older one was running (`w00conc`, `w02conc`, `w07conc`) or legs that came at the same time (`w08mix`): another order on GitHub, no finding |
| mb-t1, mb-t2, mb-t3 | by hand | 11, 12, 8 | see the table |
| mb-wf1 | by hand | 13 | workflow groups |
| mb-order2 | by hand | 7 | forms of mb1 |
| mb-callres | by hand | 2 | mb2 for a call |

Minimal: mb-min-order, mb-min-mxresult, mb-min-group, mb-min-ffwait, mb-min-mp1gap, mb-min-canceltmo. The generator changed after mb-g1, mb-g2 and mb-g3 were published: their seeds do not give the same files today.

## What matched

- Everything in the table without an mb key, and the rest of the generated files: 3 to 5 entrants with and without `cancel-in-progress` (literal and from an expression), groups from matrix values, needs outputs and `github.*`, step results, `job.status`, `steps.<id>.outcome` / `conclusion`, job outputs, posts of a node action, composite actions, cleanup steps after a time limit.
- lci with other options on mb-g1, mb-g2 and mb-g3 (sleeps / 10, `findings/mb_modes.py`): `--isolate` gives the values of the default mode; second run with the cache and `--parallel 2` / `3` differ only by mb3, mb4 and mb5, and by legs that end at the same moment.
- A leg that ends at the moment of the cancel (32 runs of a workflow with 10 pairs, the arrival moved in steps of 20 ms around the end of the running leg): each leg is `success` or `cancelled`, the newer legs and the last job always run, no run hangs, no process is left.
- Three lci processes with one job group: running, waiting, newer: the waiting one is cancelled; with `cancel-in-progress: true` only the newest one passes (GitHub does this for three pushes; not measured here).
- Default mode (`--parallel 1`) on mb-g1 and mb-g2: each workflow that is `cancelled` with free slots and green there has the gap `unsupported:concurrency-parallel-1`; no other silent green workflow.
- `--failed` after a run with a cancelled leg runs that leg only and keeps the others.

## Known differences seen again (no new comment)

#945 (an `always()` step that reaches its own `timeout-minutes` after the job was cancelled: `cancelled` on GitHub, `failure` in lci: mb-g2 `w03tmo`, `w07tmo`; mb-g3 `w03tmo`, `w11tmo`), #868 (background step with `always()` after a concurrency cancel: mb-t2 `w06bg`), #985 (`queue: max`, not tested again), #1225.

## Not verified

- mb1 between two pushes (a job of the older run against a waiting job of the newer run): needs two pushes, not run.
- mb2 for a matrix of reusable calls.
- The default `cancel-timeout-minutes` of 5 minutes.
- Windows.
- `mb-t2/w10env.yml` uses the environment `nu-env` of an earlier child; no new environment was made.

## GitHub leftovers and rule slips

- Branches: `fx/mb-t1`, `fx/mb-t2`, `fx/mb-t3`, `fx/mb-g1` to `fx/mb-g4`, `fx/mb-wf1`, `fx/mb-order2`, `fx/mb-callres`, `fx/mb-min-*`. No tags, no other branches.
- One helper script was for some minutes in the scratchpad root instead of dt/mb (removed).
- One API path (`/environments`) was refused by the proxy; not tried again.

## Filing (orchestrator)
- mb1-mb7 are #1235-#1241. Repeated on e0abca6 and 5b2d0a9 (also mb-order2 and mb-callres); not repeated: `--isolate` and `--hosted` of mb3, the two-workflow form of mb1 (mb-t3).
