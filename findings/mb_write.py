"""Writes findings/issues-mb.json and findings/mb.md. python3 findings/mb_write.py"""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(os.path.dirname(D), 'fixtures')
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
VER = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
OLD = '5b2d0a9 behaves the same, so this is not "(main only)".'


def wf(fx, *names):
    return '\n---\n'.join('# .github/workflows/%s\n%s' % (n, open(os.path.join(F, fx, '.github/workflows', n)).read().rstrip()) for n in names)


def rep(fx, cmd, extra=''):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
{cmd}
```{extra}'''


I = []


def add(key, fx, title, body, dup, label='bug'):
    I.append(dict(key=key, fx=fx, title=title, body=body.strip(), label=label, dup=dup))


add('mb1', 'mb-min-order', 'Job `concurrency:`: when the running job of a group ends, the jobs and legs that it starts enter the group first on GitHub and cancel the one that waits; lci starts the waiting one, and the run is green (false green)', f'''
Minimal workflows (fixture `mb-min-order`, which has three equal copies of each):

```yaml
{wf('mb-min-order', 'chain1.yml', 'rollout1.yml')}
```

**Expected (GitHub):** `hotfix` waits for the group while the first deployment runs. When that one ends, GitHub first creates what it makes ready (the job `us` that needs it, or the next leg of the `max-parallel: 1` matrix). The new entrant replaces the waiting one, and only then the group is free. `hotfix` is `cancelled`, never starts, and the run is `cancelled`. 6 of 6 runs:
- `chain1` to `chain3`: {U}51461469504, {U}51461469475, {U}51461469467 (`us success, hotfix cancelled`)
- `rollout1` to `rollout3`: {U}51461469440, {U}51461469471, {U}51461469569 (`rollout success, hotfix cancelled`)

**Actual (lci):** `hotfix` starts when `eu` ends, and `us` waits for it: `us success, hotfix success`, exit 0, `ok: true`, `gaps: []` (3 of 3 runs, each with the six workflows).

The same rule in other forms (fixture `mb-order2`; `h` runs, `x` waits, `b` comes after `h`; lci values from 3 runs):

| case | GitHub | lci |
| --- | --- | --- |
| `b` needs `h`, `if: always()`, and `h` was cancelled by `x` (`cancel-in-progress: true`): the cleanup job of the old deployment cancels the new deployment | `h=cancelled b=success x=cancelled` {U}51463180719 | `x=success` |
| `b` needs `h`, `if: failure()` (a rollback), `h` fails | `x=cancelled` {U}51463180774 | `x=success` |
| a skipped job between `h` and `b` | `x=cancelled` {U}51463180830 | `x=success` |
| two jobs behind `h` in the group | `x=cancelled` {U}51463181076 | `x=success` |
| `x` waits in another workflow of the same push (group with `github.sha`, fixture `mb-t3`, `y1chain.yml` and `y2wait.yml`) | `x=cancelled` {U}51463778209, `h=success b=success` {U}51463778263 | `x=success` |
| a job without the group runs between `h` and `b` | `x=success` {U}51463180812 | the same |

**Likely cause:** `internal/runner/runner.go:schedule`: at the end of a leg `conc.release(d.lr)` moves the waiting leg to `conc.ready` before `legFinished` makes the next leg or the dependents ready, and the loop starts `conc.ready` first. The jobs that become ready must call `arrive` while the ended leg still counts as the holder.

{rep('mb-min-order', 'lci run --json --os-policy strict --no-cache --parallel 20')}

{VER}{OLD}
''', '#59, #101, #195, #196, #197 (closed) and #1196, #1216, #1219 (open) are about other rules of the groups.')

add('mb2', 'mb-min-mxresult', 'Matrix with a cancelled and a failed leg: on GitHub the leg that ends first without success gives `needs.<job>.result` (also for the jobs of a called workflow); lci always says `failure`, so after a time limit or a cancel `if: failure()` jobs run and `if: !failure()` jobs are skipped', f'''
Minimal workflow (fixture `mb-min-mxresult`):

```yaml
{wf('mb-min-mxresult', 'timeout-then-fail.yml')}
```

**Expected (GitHub):** leg `slow` is cancelled by its time limit after 1 minute, leg `bad` fails after 110 seconds. `needs.test.result` is `cancelled`, not `failure`:

| what ends first, then | GitHub `needs.test.result` | jobs that run | lci |
| --- | --- | --- | --- |
| time limit, then failure | `cancelled` {U}51461564755 | `not_failed` | `failure`: `on_failure`, `by_result` |
| concurrency cancel, then failure (`cancel-then-fail.yml`) | `cancelled` {U}51461564782 | `not_failed` | `failure`: `on_failure`, `by_result` |
| time limit, then a failure that fail-fast answers (`timeout-then-failfast.yml`) | `cancelled` {U}51461564727 | `not_failed` | `failure`: `on_failure`, `by_result` |
| failure, then time limit | `failure` {U}51461564774 | `on_failure`, `by_result` | the same |
| failure, then concurrency cancel | `failure` {U}51461564693 | `on_failure`, `by_result` | the same |
| failure, then fail-fast cancels the others | `failure` {U}51461564916 | `on_failure`, `by_result` | the same |

A leg that fails with `continue-on-error: true` does not count: failure (tolerated), then time limit, then failure gives `cancelled` ({U}51463778380, job `m`; lci: `failure`). The generated fixtures show the same in three more matrix jobs (for example {U}51458713783 job `e2`, {U}51460332324 job `m`, {U}51461853846 job `m`).

The same rule gives the result of a call of a reusable workflow (fixture `mb-callres`, {U}51465397509): job `slow` of the called workflow reaches its time limit, then job `bad` fails: `needs.<call>.result` is `cancelled` and a job with `if: failure()` is skipped; when `bad` fails first the result is `failure`. lci gives `failure` for both calls and runs the `if: failure()` job (3 of 3 runs).

**Actual (lci):** `needs.test.result` is `failure` in all six cases (3 of 3 runs). In the first three cases the `if: failure()` job runs, which GitHub skips, and the `if: ${{{{ !failure() }}}}` job, which GitHub runs, is skipped: an error in it is not found.

**Likely cause:** `internal/runner/runner.go:jobStatus` looks for a failed leg first and then for a cancelled one, and `callConclusion` does the same for the jobs of a call. They need the end order of the legs, which `jobRun.finished` and `LegResult.seq` already have. With `--parallel 1` the end order of lci is the order of the legs, which is not the one on GitHub.

{rep('mb-min-mxresult', 'lci run --json --os-policy strict --no-cache --parallel 20')}

{VER}{OLD}
''', '#696 (closed) is about `jobs.<id>.result` of a matrix call. No issue about the order of the legs.')

add('mb3', 'mb-min-group', 'Leg cache: the second `lci run` of a workflow with a job `concurrency:` group is green: the cancelled leg passes alone, and the gap `unsupported:concurrency-parallel-1` is gone, so `--require-parity` passes too (false green)', f'''
Minimal workflow (fixture `mb-min-group`):

```yaml
{wf('mb-min-group', 'w.yml')}
```

**Expected (GitHub):** {U}51458824607 (`cancelled`): one of the three legs is cancelled, `deploy=cancelled`. This is so in every run of the commit.

**Actual (lci), two runs one after the other on a clean tree:**

| command | first run | second run |
| --- | --- | --- |
| `lci run --parallel 6` | exit 1, `deploy (b)` `cancelled:concurrency`, `deploy=cancelled` | **exit 0**, `ok: true`, `gaps: []`, `deploy=success` |
| `lci run --require-parity` (default `--parallel 1`) | exit 4, gap `concurrency:w.yml/deploy` (#197) | **exit 0**, `ok: true`, `gaps: []` |

3 of 3 repeats; `--isolate --parallel 6` and `--hosted --parallel 6` (one try each) do the same. `lci status` then says `passed locally` for the commit, so running it again is enough to get a green result that GitHub never gives.

**Likely cause:** `internal/runner/runner.go:schedule` takes a cached leg (`cacheHit`, `cachedLeg`) before it evaluates the group: the leg does not enter its group (`conc.arrive`) and is not seen by `serial.note`. The gap itself is kept in `LegResult.concGap`, which the cache entry does not store. The gap `unsupported:concurrency-expression` is lost in the second run in the same way. A leg with a `concurrency:` group could stay out of the cache, or a cached leg could enter its group and keep the gap.

{rep('mb-min-group', '''lci run --json --parallel 6; echo "exit $?"; lci run --json --parallel 6; echo "exit $?"
git commit -q --allow-empty -m next
lci run --json --require-parity; echo "exit $?"; lci run --json --require-parity; echo "exit $?"''')}

The harness runs lci with `--no-cache`, so its report does not show this; use the commands by hand.

{VER}5b2d0a9 is green in the second run with `--parallel 6` too, so this is not "(main only)"; it has no gap for `--parallel 1` in any run (#197).
''', '#197 (closed) made the gap; #1131 (open) is about outputs of a matrix job in the second run.')

add('mb4', 'mb-min-group', '`--parallel 2` or more, but fewer slots than jobs: legs of one `concurrency:` group arrive one after the other, nothing is cancelled and lci gives no gap (false green); #197 covers only `--parallel 1`', f'''
Minimal workflow (fixture `mb-min-group`, `--parallel 2`):

```yaml
{wf('mb-min-group', 'w.yml')}
```

**Expected (GitHub):** {U}51458824607 (`cancelled`): one leg of `deploy` is cancelled, `deploy=cancelled`.

**Actual (lci, 3 of 3 runs each):**
- `--parallel 2`: `test` has one slot, the three legs of `deploy` take the other one after the other: `deploy=success`, exit 0, `ok: true`, `gaps: []`, also with `--require-parity`.
- `--parallel 3` and more: `deploy (b)` is `cancelled:concurrency`, exit 1.
- `--parallel 1`: exit 0 with the gap `unsupported:concurrency-parallel-1`.

So the result of the same commit depends on the number of slots, and only `--parallel 1` tells it. In a repository with many jobs the same happens with `--parallel 4` or `8`.

**Likely cause:** a leg joins its group only when it has a free slot (`internal/runner/runner.go:schedule`, ADR 0113), and `serialGroups` is made only for `parallel == 1`. A leg that is ready but has no slot could enter its group at once (a waiting leg needs no slot), or `serial.note` could also run when a leg was held back by the slot limit.

{rep('mb-min-group', '''lci run --json --os-policy strict --no-cache --parallel 2; echo "exit $?"
lci run --json --os-policy strict --no-cache --parallel 3; echo "exit $?"''')}

{VER}{OLD}
''', '#197 (closed): only `--parallel 1`.')

add('mb5', 'mb-min-ffwait', 'A matrix leg that waits for its `concurrency:` group is not cancelled by fail-fast until the group is free: the jobs behind the matrix start too late, and in about half of the runs the `if: always()` steps of the leg run although it never started', f'''
Minimal workflow (fixture `mb-min-ffwait`):

```yaml
{wf('mb-min-ffwait', 'w.yml')}
```

**Expected (GitHub):** {U}51460325458: `deploy (test)` fails, fail-fast cancels the waiting leg `deploy (prod)` at once (no step runs). `stop` starts and cancels `running`: `results=running cancelled, deploy failure, stop success`. The same in {U}51458242121.

**Actual (lci):**
- `deploy (prod)` stays in the group until `running` has ended after 90 seconds. Only then `deploy` is done and `stop` starts, with nothing left to stop: `results=running success, deploy failure, stop success` (3 of 3 runs).
- In about half of the runs (18 of 32 runs of a short form) the leg is then started with its cancelled context: the first step is `cancelled`, and the `if: always()` step runs: `cleanup=prod cancelled`. On GitHub the leg has no steps. A cleanup step that deletes or unlocks something runs for a deployment that never began.

**Likely cause:** `internal/runner/runner.go:legFinished` cancels `jb.ctx` and the legs that are not started, but a leg that waits in `concState` (`pending`) stays there and still counts in `jb.running`. When the group is free, `launch` starts it. `internal/runner/xgroup.go:holdGroup` then has a `select` over `t.granted` and `jobCtx.Done()`, both ready, so Go picks one at random; after `granted` the steps are evaluated.

{rep('mb-min-ffwait', 'lci run --json --os-policy strict --no-cache --parallel 6   # some times, for the cleanup step')}

{VER}{OLD}
''', '#216, #753 (closed) are about a leg that runs. No issue about a waiting leg.')

add('mb6', 'mb-min-mp1gap', '(main only) (low) Default `--parallel 1`: a matrix with `max-parallel: 1` and a `concurrency:` group gets the gap `unsupported:concurrency-parallel-1`, so `--require-parity` fails, although GitHub runs the legs one after the other and cancels none (false red)', f'''
Minimal workflow (fixture `mb-min-mp1gap`):

```yaml
{wf('mb-min-mp1gap', 'w.yml')}
```

**Expected (GitHub):** {U}51461655529 (`success`): the next leg is created when the one before has ended, so the legs never meet in the group. The same with `cancel-in-progress: false` and with a matrix from a job output: {U}51460819595, {U}51460819268.

**Actual (lci, 3 of 3 runs):** all legs pass as on GitHub, but `lci run --require-parity` ends with exit 4 and `gaps: [{{"id": "concurrency:w.yml/deploy", "reason": "unsupported:concurrency-parallel-1"}}]`. With `--parallel 4` there is no gap and exit 0.

**Likely cause:** `internal/runner/concurrency.go:serialGroups.note` takes every two legs of one job as a pair that GitHub may run at the same time. ADR 0113 says so for `max-parallel: 1` too, "which no GitHub run tested". Two legs of one job are no pair when `MaxParallel` is 1.

{rep('mb-min-mp1gap', 'lci run --json --os-policy strict --no-cache --require-parity; echo "exit $?"')}

{VER}5b2d0a9 has no such gap and ends with exit 0.
''', '#197 (closed) made the gap.')

add('mb7', 'mb-min-canceltmo', '(low) A job that `cancel-timeout-minutes` ends has no outputs on GitHub; lci still gives the outputs that were set before to the next jobs', f'''
Minimal workflow (fixture `mb-min-canceltmo`):

```yaml
{wf('mb-min-canceltmo', 'w.yml')}
```

**Expected (GitHub):** {U}51462174837: `deploy=cancelled []`, `quick=cancelled [https://preview.example.com]`. A job that ends within the limit keeps its outputs, also when it was cancelled. A job that GitHub ends because the limit is over does not send them. The same after a concurrency cancel: {U}51460819213.

**Actual (lci, 3 of 3 runs):** `deploy=cancelled [https://preview.example.com]`. A cleanup job with `if: always() && needs.deploy.outputs.url != ''` runs in lci and is skipped on GitHub.

**Likely cause:** `internal/runner/leg.go:runLeg` calls `r.jobOutputs(lr)` for every leg. When `endsJob` (`internal/runner/control.go`) gave the leg its end, the outputs must stay empty.

{rep('mb-min-canceltmo', 'lci run --json --os-policy strict --no-cache --parallel 6')}

{VER}5b2d0a9 gives the same outputs, so this is not "(main only)".
''', '#336 (closed) added the limit; the outputs were not compared there.')

EXTRA = open(os.path.join(D, 'mb_extra.md')).read() if os.path.exists(os.path.join(D, 'mb_extra.md')) else ''
json.dump([{k: v for k, v in x.items() if k != 'dup'} for x in I], open(os.path.join(D, 'issues-mb.json'), 'w'), indent=1, ensure_ascii=False)
o = ['# MB: timelines (what overlaps in time), lci main e0abca6', '', 'Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. mb1, mb3 and mb4 are false greens.', '',
     'Tools: `findings/mb_gen.py <fixture> <seed> [files] [kinds]` (generator), `findings/mb_hand1.py`, `mb_hand2.py` (hand-written timelines), `findings/mb_cmp.py <fixture>` (comparison per workflow), `findings/mb_modes.py <fixture> [kinds]` (other options of lci, sleeps / 10), `findings/mb_show.py <repo> <lci args>` (one run, short form), `findings/mb_write.py` (writes this file and `issues-mb.json`). Set the variables of `findings/mb_env.sh` first.', '']
for n, x in enumerate(I, 1):
    o += [f"## {n}. {x['title']}", '', f"- Key {x['key']}. OS: linux.", f"- Duplicate check: {x['dup']}", '', x['body'], '']
open(os.path.join(D, 'mb.md'), 'w').write('\n'.join(o) + '\n' + EXTRA)
