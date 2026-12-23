"""NU: writes findings/nu.md and findings/issues-nu.json from the fixtures.  python3 findings/nu_write.py"""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def src(fx, *names):
    out = []
    for n in names:
        t = open(f'{R}/fixtures/{fx}/.github/workflows/{n}').read().rstrip()
        out.append(f'# .github/workflows/{n}\n{t}')
    return '```yaml\n' + '\n---\n'.join(out) + '\n```'


def repro(fx, par='--parallel 4'):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json --os-policy strict --no-cache {par}
```'''


V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".'

I = []


def issue(key, fx, title, dup, *parts):
    I.append({'key': key, 'fx': fx, 'title': title, 'label': 'bug', 'dup': dup, 'body': '\n\n'.join(parts)})


issue('nu6', 'nu-min-nestedresult',
      'A called workflow behind a caller `if:` that is true: a nested call with one skipped job gets the result `skipped`, so the jobs that need it never run and lci is green; GitHub runs them',
      'none found. #66, #67 and #544 (closed) are about the result job of a call; none has a caller `if:` together with a nested call.',
      'Minimal workflow (fixture `nu-min-nestedresult`):',
      src('nu-min-nestedresult', 'pass.yml', '_release.yml', '_test.yml'),
      '`fail.yml` is `pass.yml` with `command: \'false\'`.',
      f'''**Expected (GitHub):** the skipped job `slow` does not count: `test` is `success` in `pass.yml` and `failure` in `fail.yml`.
- {U}51439656844 (`pass.yml`, conclusion `failure`): `release / publish` runs and fails; `release=failure, test success`.
- {U}51439656555 (`fail.yml`, conclusion `failure`): `release / rollback` runs, `release / announce` is skipped; `release=failure, test failure`.''',
      '''**Actual (lci):** `needs.test.result` is `skipped` in both files, and `gaps` is empty.
- `pass.yml`: `publish` is skipped (`skip:needs-skipped`), so its error is not found: `release=success, test skipped`, and `lci run --workflow pass.yml` ends with exit 0, `ok: true`. **False green.**
- `fail.yml`: `rollback` is skipped and `announce` runs after the failed test (`announce=ran, test is skipped`), although `unit` failed.
Without the line `if: github.event_name == 'push'` lci gives the GitHub values. The error needs three things that are common together: a caller `if:` that the plan can decide (also `if: success()`), a second call inside the called workflow, and one job of that call with a false `if:` (also when only `needs: x` + `if: always()` of the inner call has a skipped job above it). A caller `if:` with `always()`, or one that reads `needs` outputs, gives the right result.''',
      '**Likely cause:** `internal/workflow/call.go:expandCall` sets `c.If = andIf(caller.If, cj.If)` for every inner job, also for the job that stands for a nested call (`cj.Call.Result`), which has no `if:` of its own. `internal/planner/callif.go:JobIf` then evaluates that text for the result job as a plain `if:` with the implicit `success()`, over a graph that has the skipped job: false, so `internal/planner/plan.go` gives the plan status `skip` (`skip:if-false`) before any job ran, and the run keeps it. The caller `if:` is checked by `CallIf` already.',
      repro('nu-min-nestedresult'), V)

issue('nu1', 'nu-min-callconc',
      '`concurrency:` of a job that calls a reusable workflow is ignored: two calls of one group run at the same time and lci is green; GitHub queues or cancels a call',
      'the title of #196 (closed) names it, but the fix covers only the deadlock check and the `concurrency:` of the called workflow. #197 is about `--parallel 1`. No open issue found.',
      'Minimal workflow (fixture `nu-min-callconc`):',
      src('nu-min-callconc', '_deploy.yml', 'newest.yml', 'queue.yml'),
      f'**Expected (GitHub):** {U}51433419817 (`newest.yml`, conclusion `cancelled`): the call `new` cancels the running call `old`: `old / deploy` is cancelled and `needs.old.result` is `cancelled`. {U}51433419665 (`queue.yml`, conclusion `cancelled`): the calls run one after the other and one of the three is cancelled (`one_cancelled=true`).',
      '**Actual (lci):** all calls run at the same time to their end: `result=old success, new success`, `one_cancelled=false`, exit 0, `ok: true`, `gaps: []` (3 of 3 runs). This is a false green, and two deployments of one group overlap, which the group must prevent.',
      '**Likely cause:** `internal/runner/concurrency.go:legGroup` reads only `lr.j.Concurrency`, the group of the called job. The group of the calling job (`Call.Concurrency`) is read only in `callDeadlock` (#196). ADR 0113 has no such limit. The whole call is one entrant of the group: the group is taken before its first job starts and is free after its last job; with a matrix each leg of the call is one entrant (`nu-min-callconcmx`, ' + U + '51441987833: three legs of one group, one is cancelled; a group with `matrix.to` in its name cancels none; lci runs all six).',
      f'When a concurrency cancel stops a call, GitHub evaluates the other jobs of the call as cancelled: a job with `if: cancelled()` runs, a job with the default `if:` or `!cancelled()` is `cancelled`, not `skipped` ({U}51432198587, jobs `cx / any`, `cx / nxt`; {U}51432198580). See the separate issue on fail-fast for the same rule (key nu3).',
      repro('nu-min-callconc'), V)

issue('nu2', 'nu-min-callseq',
      '`max-parallel` and fail-fast of a matrix that calls a reusable workflow work per called job, not per call: with `max-parallel: 1` all legs deploy before the first leg is verified',
      'none found. #696, #724 and #796 (closed) are about results, `if:` and outputs of one leg of such a call. ADR 0086 gives the strategy of the caller to each called job; it names no limit.',
      'A canary or ring rollout. Minimal workflow (fixture `nu-min-callseq`, a false red):',
      src('nu-min-callseq', '_ring.yml', 'w.yml'),
      'and fixture `nu-min-callmp` (jobs that GitHub never starts):',
      src('nu-min-callmp', '_rollout.yml', 'canary.yml', '_two.yml', 'otherjob.yml'),
      f'''**Expected (GitHub):** a leg of the matrix is one whole run of the called workflow.
- {U}51435323269 (`nu-min-callseq`): ring 2 starts after `deploy` and `verify` of ring 1: `deploy=2 after [ring 1 ok]`, the run is green.
- {U}51433569293 (`canary.yml`): `rollout (canary) / verify` fails; the calls for `eu` and `us` never start (no jobs for them).
- {U}51433569317 (`otherjob.yml`): `rollout (bad) / build` fails while `rollout (good) / migrate` runs: fail-fast cancels `migrate` (`migrate=undo good`).''',
      '''**Actual (lci):** `max-parallel` and fail-fast count the legs of each called job on their own (3 of 3 runs).
- `nu-min-callseq`: `deploy` of ring 2 runs before `verify` of ring 1: `actions/download-artifact` fails, exit 1. False red.
- `canary.yml`: `deploy=ran canary`, `deploy=ran eu`, `deploy=ran us`, then `verify` of canary fails. The rollout that the canary must stop is done in all regions.
- `otherjob.yml`: `migrate=done good`; the leg is `success` where GitHub has `cancelled`.
No gap is reported.''',
      '**Likely cause:** `internal/workflow/call.go` / `internal/planner/plan.go` copy the strategy of the caller to each called job (ADR 0086), and the scheduler in `internal/runner/runner.go` (the `jb.running < jb.pj.MaxParallel` test, and `legFinished` for fail-fast) works on one job. The slot and the fail-fast cancel belong to the leg of the call, over all its jobs.',
      repro('nu-min-callseq') + '\n\nThe same commands with `nu-min-callmp` show the other two.', V)

issue('nu3', 'nu-min-callff',
      'Matrix call leg cancelled by fail-fast: `if: cancelled()` jobs of the called workflow are skipped in lci and `!cancelled()` jobs run; on GitHub it is the other way round',
      'none found. #245, #246 and #463 (closed) are about `success()`/`failure()` over the ancestors; #724 is about the leg `if:` of a call after a failure.',
      'Minimal workflow (fixture `nu-min-callff`):',
      src('nu-min-callff', '_deploy.yml', 'w.yml'),
      f'''**Expected (GitHub):** {U}51433425814. Leg `bad` fails, fail-fast cancels leg `slow`. The rest of the call `rollout (slow)` is evaluated as cancelled:

| job of `rollout (slow)` | GitHub | lci |
| --- | --- | --- |
| `rollback` (`if: cancelled()`) | runs, `needs.deploy.result` is `cancelled` | skipped |
| `on_failure` (`if: failure() \\|\\| cancelled()`) | runs | skipped |
| `smoke` (default `if:`) | cancelled | skipped |
| `unless` (`if: !cancelled()`) | cancelled | **runs** |
| `report`: `join(needs.*.result, ' ')` | `cancelled success cancelled cancelled` | `cancelled skipped skipped success` |''',
      '**Actual (lci):** last column, 3 of 3 runs. The rollback job never runs, and a job that must not run after a cancel does. `gaps` is empty.',
      '**Likely cause:** `internal/planner/callif.go:LegIf`: the context of the leg (`internal/runner/runner.go:legBase`) gives the result `cancelled` of the needed leg, but nothing tells the job status functions that the call leg itself was cancelled, so `cancelled()` is false for every job. A leg whose call was cancelled needs `cancelled()` true, and the result `cancelled` for a job that this makes false. A single job with a cancelled need is no such case: there both sides give `skipped`, and a job timeout inside a call matches too (five generated files).',
      f'The error annotation differs as well: GitHub names the call leg, `The strategy configuration was canceled because "rollout.bad" failed`; lci names the called job, `"rollout/deploy.bad"` (`internal/runner/runner.go:legFinished`, `ff.leg`).',
      repro('nu-min-callff'), V)

issue('nu4', 'nu-min-ctrsteps',
      '(low) In a job with `container:` or `services:`, GitHub\'s `steps` context has one more entry (outcome `success`) from the first step on, so `!contains(steps.*.outcome, \'success\')` skips a step that lci runs',
      'none found (`Initialize containers`, `steps.*`).',
      'Minimal workflow (fixture `nu-min-ctrsteps`):',
      src('nu-min-ctrsteps', 'w.yml'),
      f'**Expected (GitHub):** {U}51434475868. The `Initialize containers` step of the runner has an entry in `steps` with a random 32-digit hexadecimal id, no outputs, outcome and conclusion `success`. In `container` and `service`: `before=[success]`, and the step `nothing_passed` is skipped. In `host`: `before=[]`, `nothing_passed` runs.',
      '**Actual (lci):** `before=[]` and `nothing_passed=ran` in all three jobs. `toJSON(steps)`, `join(steps.*.outcome)` and `steps.*.conclusion` differ in the same way.',
      '**Likely cause:** the steps context (`internal/runner`, filled only by the steps of the workflow file). One entry with a random id before the first step, for a job with a container or services, gives the same values.',
      repro('nu-min-ctrsteps'), V)

issue('nu5', 'nu-min-cancelann',
      '(low) Annotations of a cancelled job: `Canceling since a higher priority waiting request for <group> exists` is missing for a concurrency cancel, and `The operation was canceled.` for a job timeout',
      '#99 (closed) added the texts for fail-fast and the time limit, not these two.',
      'Minimal workflow (fixture `nu-min-cancelann`):',
      src('nu-min-cancelann', 'w.yml'),
      f'''**Expected (GitHub):** {U}51435757100, error annotations:
- `running`: `Canceling since a higher priority waiting request for nu-a-51435757100 exists` and `The operation was canceled.`
- the one of `q1`, `q2`, `q3` that is cancelled while it waits: `Canceling since a higher priority waiting request for nu-b-51435757100 exists`
- `limit`: `The job has exceeded the maximum execution time of 1m0s` and `The operation was canceled.`''',
      '**Actual (lci):** `running`: only `The operation was canceled.`; the waiting job: none; `limit`: only `The job has exceeded the maximum execution time of 1m0s`.',
      '**Likely cause:** `internal/runner/output.go:canceled` leaves the job timeout out on purpose (its comment names run 47803291276, which showed no such error; job `limit` here and job `w00.yml/cx` of `nu-f1` do show it), and nothing calls `jobIssue` for `ReasonConcurrency` as `failFastCanceled` does for fail-fast (`internal/runner/leg.go`).',
      repro('nu-min-cancelann', '--parallel 8'),
      '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no `annotations` in its result and writes none of these texts in the logs, so this is not "(main only)".')

EXTRA = open(R + '/findings/nu_extra.md').read() if os.path.exists(R + '/findings/nu_extra.md') else ''
json.dump([{k: i[k] for k in ('key', 'fx', 'title', 'body', 'label')} for i in I], open(R + '/findings/issues-nu.json', 'w'), indent=1, ensure_ascii=False)
md = ['# NU: second combination fuzz of whole workflows, lci main e0abca6', EXTRA.split('<!--END-->')[0].strip()]
for n, i in enumerate(I, 1):
    md += [f"## {n}. {i['title']}", f"- Key {i['key']}. OS: linux.\n- Duplicate check: {i['dup']}", i['body']]
md += EXTRA.split('<!--END-->')[1:]
open(R + '/findings/nu.md', 'w').write('\n\n'.join(x.strip() for x in md if x.strip()) + '\n')
print(len(I), 'issues')
