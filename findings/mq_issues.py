#!/usr/bin/env python3
"""Writes findings/issues-mq.json."""
import json, os
R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
V = "**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not \"(main only)\".\n"
def clone(fx):
    return f"git clone -q --single-branch -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r\n"
I = []
def add(key, fx, title, body):
    assert len(title) <= 256, (key, len(title))
    I.append(dict(key=key, fx=fx, title=title, body=body + '\n' + V, label='bug'))

add('mq1', 'mq-min-calledid',
"`--job <caller>/<job>` runs nothing and is green when the called file has the name of the calling job (`checks:` uses `checks.yml`): lci reads it as `<workflow>/<job>` and takes the file that this event does not start (false green)",
f"""Minimal workflows (fixture `mq-min-calledid`):

```yaml
# .github/workflows/ci.yml
name: ci
on: push
jobs:
  checks:
    uses: ./.github/workflows/checks.yml
# .github/workflows/checks.yml
name: checks
on: workflow_call
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::lint=ok"
  unit:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::unit=ran"; exit 1      # planted bug
```

**Expected (GitHub):** {R}51500831209: `checks / unit` fails. `lci run` fails too and names the job `ci.yml/checks/unit`. ADR 0021 gives a called job the id `<caller>/<job>`, and `--job` takes `<id>`; `lci plan` prints this job as `job checks/unit`. So `lci run --job checks/unit` must run it and fail.

**Actual (lci):**

| Command | Exit | What ran |
|---|---|---|
| `lci run --job checks/unit` | **0**, `ok: true`, no warning | nothing: all three jobs are `skip:not-selected` |
| `lci plan --job checks/unit` | 0 | `0 of 3 jobs run` |
| `lci run --job ci.yml/checks/unit` | 1 | `checks / unit`, right |

The same with `--isolate`, and with `--hosted --require-parity`: exit 0, because a job that was not selected is no gap. After a full run, `lci logs checks/unit` and `lci trace --job checks/unit` do find `ci.yml/checks/unit`, so the commands do not agree on the meaning of this id.

When the called file also has `on: push`, another job runs in its place: with `test: uses: ./.github/workflows/test.yml` in `ci.yml`, `lci run --job test/unit` runs `test.yml/unit` (without the inputs of the call) and is green, while `ci.yml/test/unit` fails.

A calling job with the name of its file (or of its `name:`) is very common: `lint: uses: ./.github/workflows/lint.yml`. When the ids differ (`call:` uses `_c.yml`), `--job call/unit` works, so the same form is right in one repository and tests nothing in the next. An agent that fixes `checks / unit` and runs only this job reads `ok: true` with the bug still there.

**Likely cause:** `internal/planner/dag.go:resolveSelection` tries each `/` as the end of a workflow name, from the last one, and stops at the first match. `checks` matches the stem of `checks.yml`, which has a job `unit`, so the selection is `checks.yml/unit`. That file has only `workflow_call`, so nothing of it is planned. The whole text as a job id of a workflow comes last. Fix idea: take the matches of all splits that name a job which this event can start, or give `usage.ambiguous_job` when a workflow qualifier and a called job both match.

**Repro**

```sh
{clone('mq-min-calledid')}lci run --job checks/unit; echo "exit $?"          # exit 0, 0/3 jobs passed, 3 skipped
lci run --job ci.yml/checks/unit; echo "exit $?"   # exit 1, as GitHub
```
""")

add('mq2', 'mq-min-skipcaller',
"`lci run --job <caller>` does not override `skip_jobs` for a reusable workflow call: the called jobs stay `skip:config`, exit 0, `ok: true`; a normal job, and `--job <caller>/<job>`, do run (false green)",
f"""Minimal workflows (fixture `mq-min-skipcaller`): two jobs that the user leaves out of the normal local run and starts by name.

```yaml
# .lci.yml
skip_jobs: [e2e, slow]
# .github/workflows/ci.yml
name: ci
on: push
jobs:
  e2e:
    uses: ./.github/workflows/e2e.yml
  slow:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::slow=ran"; exit 1      # planted bug
# .github/workflows/e2e.yml
name: e2e
on: workflow_call
jobs:
  browser:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::browser=ran"; exit 1      # planted bug
```

**Expected (GitHub):** {R}51501970560: `slow` and `e2e / browser` fail. ADR 0026: "`skip_jobs` (a job named by `--job` overrides it)".

**Actual (lci):**

| Command | Exit | Result |
|---|---|---|
| `lci run --job slow` | 1 | `slow` runs and fails: the override works |
| `lci run --job e2e` | **0**, `ok: true` | `e2e/browser` `skip:config`, `e2e` `skip:needs-skipped`: nothing ran |
| `lci run --job ci.yml/e2e/browser` | 1 | runs and fails |

The same with `--isolate` and `--hosted`. The only sign is `result.gaps` (`job:ci.yml/e2e/browser:skip:config`), so `--require-parity` stops with exit 4. The reason of `e2e` is wrong too: `skip:needs-skipped` in place of `skip:config`.

**Likely cause:** `internal/planner/plan.go` (the job switch, `case pj.Selected != SelectedJob && b.opt.Config.SkipsJob(...)`): the called jobs of a caller that `--job` names are pulled in as its needs (`selected: needs`), and `config.SkipsJob` matches them by the prefix `<caller>/`. A called job whose caller is named by `--job` must count as named, unless `skip_jobs` lists that called job itself.

**Repro**

```sh
{clone('mq-min-skipcaller')}lci run --job slow; echo "exit $?"    # exit 1
lci run --job e2e; echo "exit $?"     # exit 0, 0/3 jobs passed, 3 skipped
```
""")

add('mq3', 'mq-min-upstream',
"`lci run --workflow-run <id>` of a run narrowed with `--job`: the upstream conclusion is `success` though its other jobs never ran, a workflow with no selected job counts as `skipped`; the deploy jobs run and `lci status` says \"ready\" (false green)",
f"""Minimal workflows (fixture `mq-min-upstream`; job header lines left out):

```yaml
# ci.yml
name: CI
on: push
jobs:
  lint: {{ steps: [{{ run: echo ok }}] }}
  test: {{ steps: [{{ run: exit 1 }}] }}       # planted bug
# docs.yml
name: Docs
on: push
jobs:
  docs: {{ steps: [{{ run: exit 1 }}] }}       # planted bug
# deploy.yml
on: {{ workflow_run: {{ workflows: [CI], types: [completed] }} }}
jobs:
  deploy:
    if: github.event.workflow_run.conclusion == 'success'
# publish-docs.yml
on: {{ workflow_run: {{ workflows: [Docs], types: [completed] }} }}
jobs:
  publish:
    if: github.event.workflow_run.conclusion != 'failure'
```

**Expected (GitHub):** `CI` {R}51500453669 and `Docs` {R}51500453652: both end with `failure`, so `workflow_run.conclusion` is `failure` and neither `deploy` nor `publish` runs. (The conclusions are measured. The two `workflow_run` workflows themselves were not: GitHub starts them only from the default branch.)

**Actual (lci):**

| Upstream run | `deploy` | `publish` | Then `lci status` |
|---|---|---|---|
| `lci run` (exit 1) | `skip:if-false` | `skip:if-false` | `guard.no_jobs` |
| `lci run --job lint` (exit 0) | **runs, success** | **runs, success** | **`post   ready`** |

- The upstream run is `full: false`. Its record has `test` with `skip:not-selected`, but the replay gives `CI` the conclusion `success`.
- `Docs` had no selected job at all, and still becomes an upstream run with the conclusion `skipped`. After `lci run --workflow CI` there is no upstream run for `Docs`, which is right.
- The replay run is `full: true`. So `lci status` goes from `guard.partial_run` (after `--job lint`) to "ready", for a commit whose `test` and `docs` never ran in lci. A partial run looks like a full pass after one more command. (That a full run of another event than `push` counts for the commit is known, #224.)

There is no warning in any of the runs. The same with `--isolate` and `--hosted`.

**Likely cause:** `internal/cli/replay.go:upstreamRuns` counts only the statuses of the jobs of the record. It reads neither `rec.Full` nor the reason `skip:not-selected`. Fix idea: refuse a narrowed run as `--workflow-run`, or warn, leave out a workflow with no selected job, and make the replay run `full: false`.

**Repro**

```sh
{clone('mq-min-upstream')}lci run --job lint                                   # "run <id>" is in the last line
lci run --workflow-run <id>; echo "exit $?"          # exit 0: deploy and publish run
lci status --local                                   # post   ready
```
""")

add('mq4', 'mq-min-rerunpart',
"`lci run --rerun last` after `lci run --job lint` gives attempt 2 to jobs and whole workflows that never ran: `if: github.run_attempt == 1` jobs are skipped, the run is `full: true` and `lci status` says \"ready\" (low, false green)",
f"""Minimal workflows (fixture `mq-min-rerunpart`):

```yaml
# ci.yml
name: ci
on: push
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::lint_attempt=$GITHUB_RUN_ATTEMPT"
  test:
    if: github.run_attempt == 1
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::test_attempt=$GITHUB_RUN_ATTEMPT"; exit 1      # planted bug
# e2e.yml
name: e2e
on: push
jobs:
  e2e:
    if: github.run_attempt == 1
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::e2e_attempt=$GITHUB_RUN_ATTEMPT"; exit 1       # planted bug
```

**Expected (GitHub):** in attempt 1 every job runs: `test` fails ({R}51500825204/attempts/1) and `e2e` fails ({R}51500825183/attempts/1). In attempt 2 ("Re-run all jobs") both are skipped. A second attempt without a first one does not exist on GitHub. ADR 0108: "A workflow that did not run in it is a new run: next number, attempt 1."

**Actual (lci):**

| First run | then `lci run --rerun last` |
|---|---|
| `lci run --job lint` | exit 0, `full: true`; `ci.yml` and **`e2e.yml` are attempt 2**; `test` and `e2e` `skip:if-false`; `lci status`: **`post   ready`** |
| `lci run --workflow ci --job lint` | exit 1: `e2e.yml` is attempt 1 and `e2e` fails, as ADR 0108 says; `test` is still `skip:if-false` |

So `test` and `e2e` have failed on GitHub, never ran in lci, and the commit is ready to post, without a warning. The same with `--isolate` and `--hosted`.

Two points:

1. `lci run --job lint` counts a run number for `e2e.yml`, of which no job was selected (`result.workflow_runs` lists it), so the rerun takes it as "ran before".
2. A rerun of a narrowed run is not narrowed. The jobs that were not selected have no earlier attempt, but see `github.run_attempt == 2`.

**Likely cause:** `internal/cli/cmd_run.go:claimRunNumbers` counts each workflow with plan status `run`, also when all its jobs are `skip:not-selected`; `selectRerun` does not look at `full` of the run. Fix idea: do not count a workflow with no selected job, and let `--rerun` of a narrowed run keep its selection (then the result is `full: false`), or refuse it with a hint.

**Repro**

```sh
{clone('mq-min-rerunpart')}lci run --job lint
lci run --rerun last; echo "exit $?"      # exit 0, test and e2e skip:if-false
lci status --local                        # post   ready
```
""")

add('mq5', 'mq-min-narrowfail',
"`lci run --failed` and `--rerun last` do not keep `--isolate` or `--hosted` of the failed run: with nothing fixed, the failed job passes in the shared work tree, exit 0; after `--rerun last` `lci status` says \"ready\" (false green)",
f"""Minimal workflow (fixture `mq-min-narrowfail`): a file that a build makes and git ignores is there on the developer's machine only.

```yaml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 src/app.py       # imports src/version.py, which .gitignore names
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 -m py_compile src/app.py
```

**Expected (GitHub):** {R}51500442984/attempts/1: `build` fails (no module `version`). "Re-run failed jobs" without a change fails again: {R}51500442984/attempts/2.

**Actual (lci):** same commit, clean tree, `src/version.py` is on the disk:

| Command | Exit | `build` |
|---|---|---|
| `lci run --isolate` | 1 | failure, as on GitHub |
| `lci run --failed` | **0** | **success** (`workspace: shared`) |
| `lci run --hosted` | 1 | failure |
| `lci run --failed` | **0** | **success** |
| `lci run --hosted` | 1 | failure |
| `lci run --rerun last` | **0**, `full: true` | **success**, and `lci status --local` says `post   ready` |

No warning says that the rerun uses another mode. The user chose `--isolate` or `--hosted` to be nearer to GitHub, lci found the bug, and the command that is made to test the fix says that it is fixed. `--failed` and `--rerun` do take over the event, the inputs, the tag and the pull request of that run, so it is natural to expect the mode too. The help text of both flags does not say that it is lost. `lci run --failed --isolate` is right.

Related: #1251 (the hint after a failure loses `--event`) and #1200 (`--failed` takes an older cached pass). This one needs no cache and no hint.

**Likely cause:** `internal/cli/cmd_run.go:restoreRunEvent` restores the event source and the inputs only. `result.json` has `workspace` and `strict` of the run, but `selectFailed` and `selectRerun` do not read them. Fix idea: take the mode of that run when no mode flag is given, or at least warn "run <id> was isolated; this rerun is not".

**Repro**

```sh
{clone('mq-min-narrowfail')}echo 'VERSION = "1"' > src/version.py      # ignored by git; the tree stays clean
lci run --isolate; echo "exit $?"          # exit 1
lci run --failed; echo "exit $?"           # exit 0
lci run --hosted; echo "exit $?"           # exit 1
lci run --rerun last; echo "exit $?"       # exit 0
lci status --local                         # post   ready
```
""")

add('mq6', 'mq-min-plannum',
"(low) `lci plan` always uses `github.run_number` 1: from the second run on it names the wrong jobs and matrix legs (`if true` for a job that `lci run` skips, the other way round, and fewer legs)",
f"""Minimal workflow (fixture `mq-min-plannum`):

```yaml
name: num
on: push
jobs:
  first:
    if: github.run_number == 1
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::first=ran in $GITHUB_RUN_NUMBER"
  later:
    if: github.run_number != 1
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::later=ran in $GITHUB_RUN_NUMBER"
  shards:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        shard: ${{{{ fromJSON(github.run_number == 1 && '[1]' || '[1, 2]') }}}}
    steps:
      - run: echo "DIFF::shard=${{{{ matrix.shard }}}} of ${{{{ strategy.job-total }}}}"
```

A real form is a job for every tenth run: `if: endsWith(github.run_number, '0')`.

**Expected (GitHub):** first push {R}51501522099: `first` and `shards (1)`. Second push {R}51501669034: `later`, `shards (1)` and `shards (2)`; `first` is skipped. `lci run` does the same in its first and second run. `lci plan` must show what the next `lci run` does.

**Actual (lci):** after one `lci run`:

| | `first` | `later` | legs of `shards` |
|---|---|---|---|
| `lci plan` | run, `if true` | `skip:if-false`, `if false` | 1 |
| the next `lci run` | `skip:if-false` | success | 2 |

The plan gives a definite answer (`if_result: true`), not `deferred`, and no note.

**Likely cause:** the plan is built with run number 1 when there is no other (`internal/planner/plan.go`, `Options.RunNumbers`). `internal/cli/cmd_run.go:claimRunNumbers` builds the plan again with the real number, but only for `run` ("plan does not count"). `plan` need not count: it can read the counter and use the next number, or mark such a condition as `deferred`.

**Repro**

```sh
{clone('mq-min-plannum')}lci run
lci plan      # run job first if true, skip job later, 1 leg of shards
lci run       # first skipped, later and 2 legs of shards run
```
""")
add('mq7', 'mq-min-callmaxpar',
"(low) `strategy.max-parallel` is 0 in a called job when the caller has a matrix; GitHub gives 1 (as without a matrix): `if: strategy.max-parallel == 1` is false, and `xargs -P 0` or `make -j` gets no limit",
f"""Minimal workflows (fixture `mq-min-callmaxpar`):

```yaml
# ci.yml
name: ci
on: push
jobs:
  call:
    strategy:
      matrix:
        app: [web]
    uses: ./.github/workflows/build.yml
  plain:
    uses: ./.github/workflows/build.yml
# build.yml
name: build
on: workflow_call
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::strategy=${{{{ toJSON(strategy.max-parallel) }}}} total=${{{{ strategy.job-total }}}} index=${{{{ strategy.job-index }}}} ff=${{{{ strategy.fail-fast }}}}"
      - run: seq 4 | xargs -P ${{{{ strategy.max-parallel }}}} -n 1 echo
      - if: strategy.max-parallel == 1
        run: echo "DIFF::one=yes"
```

**Expected (GitHub):** {R}51502854213: both `call (web) / build` and `plain / build` print `strategy=1 total=1 index=0 ff=true`, and the last step runs.

**Actual (lci):** `plain / build` is right. `call (web) / build` prints `strategy=0 total=1 index=0 ff=true`: the last step is skipped, and `xargs -P 0` starts all processes at once. The same with `--isolate` and `--hosted`, and with `--job call`.

**Likely cause:** `internal/planner/plan.go` (`callLeg`, line 719) writes `"max-parallel": float64(0)` for the strategy of the one job. `LegContext` changes 0 to the number of legs (#34); this second place was left out.

**Repro**

```sh
{clone('mq-min-callmaxpar')}lci run
lci logs ci.yml/call/build --step 1      # DIFF::strategy=0 ...
lci logs ci.yml/plain/build --step 1     # DIFF::strategy=1 ...
```
""")
add('mq8', 'mq-callrerun',
"(low) `lci run --rerun last --failed` with a matrix that calls a reusable workflow: the later jobs of a call that passed completely run again (a second deploy); GitHub keeps them from the first attempt",
f"""Minimal workflows (fixture `mq-callrerun`; the call for `p` passes, `unit` of the call for `q` fails in attempt 1):

```yaml
# ci.yml
name: ci
on: push
jobs:
  mx:
    strategy: {{ fail-fast: false, matrix: {{ m: [p, q] }} }}
    uses: ./.github/workflows/_c.yml
    with: {{ t: "${{{{ matrix.m }}}}" }}
  end:                                   # needs: mx, if: always()
# _c.yml, jobs (runs-on and outputs left out)
  first:
  unit:
    needs: first
    steps:
      - run: test "${{{{ inputs.t }}}}$GITHUB_RUN_ATTEMPT" != q1
  tail:                                  # stands for a deploy
    needs: unit
    if: always()
    steps:
      - run: echo "DIFF::tail=${{{{ needs.unit.result }}}} ${{{{ needs.unit.outputs.o }}}} attempt $GITHUB_RUN_ATTEMPT"
```

**Expected (GitHub, measured with "Re-run failed jobs"):** {R}51503828458/attempts/2

**Actual (lci):** `lci run`, then `lci run --rerun last --failed`:

| Job | GitHub | lci |
|---|---|---|
| `mx (p) / unit` | kept from attempt 1 | kept (`success:cached`) |
| **`mx (p) / tail`** | **kept: `attempt 1`** | **runs again: `attempt 2`** |
| `mx (q) / unit`, `mx (q) / tail`, `end` | run in attempt 2 | run in attempt 2 |

(`first` runs again too in lci, for `p` and `q`. That is #1296.)

The same with `--isolate` and `--hosted`. With `deploy (staging)` passed and `deploy (production)` failed in its tests, the rerun deploys staging a second time. A publish step that refuses an existing version then fails (false red).

**Design:** ADR 0097 says "A job below one that runs again runs whole". For a normal matrix this is right: such a job needs all legs. In a matrix of calls, each called job needs only the job of its own leg (ADR 0086: "a called job reads the result and outputs of the same leg of the jobs it needs"), so the rule is too wide there.

**Likely cause:** `internal/cli/cmd_run.go:keptLegs`: `below(j.Key)` looks at the job key only and drops all kept legs of a job below. For a called job under the same matrix caller it can look at the leg: keep leg i when leg i of every needed job of the same call is kept.

**Repro**

```sh
{clone('mq-callrerun')}lci run; echo "exit $?"                             # exit 1: unit of leg q
lci run --rerun last --failed; echo "exit $?"       # exit 0
lci logs ci.yml/mx/tail --leg 0                     # DIFF::tail=success p-1/1 attempt 2
```
""")
add('mq9', 'mq-min-planlocal',
"(low) `lci plan` marks a local action that an earlier step makes as `unsupported:local-action-missing`, but `lci run` runs it, as GitHub does; after a run in the shared work tree the same plan says `run`",
f"""Minimal workflow (fixture `mq-min-planlocal`, `.gitignore` has `gen/`):

```yaml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p "$GITHUB_WORKSPACE/gen/act"
          printf 'name: g\\ndescription: g\\nruns:\\n  using: composite\\n  steps:\\n    - {{ shell: bash, run: "echo DIFF::gen=ran; exit 1" }}\\n' > gen/act/action.yml
      - uses: ./gen/act
```

**Expected (GitHub):** {R}51504891460: the action runs, and here fails. `lci run` does the same in default mode, with `--isolate` and with `--hosted`. `lci plan` must say that the step will run, or that this is not known yet.

**Actual (lci):**

```text
$ lci plan
      unsupported (unsupported:local-action-missing) 2. Run ./gen/act
summary: 1 of 1 jobs run, ... 1 steps run, 0 shimmed, 0 skipped, 1 unsupported
$ lci run          # exit 1, the action ran
$ lci plan         # the same commit; gen/ is still on the disk, git ignores it
      run 2. Run ./gen/act [composite]
```

"unsupported" reads as "lci cannot do this step", and `docs/agents.md` asks the reader to check `lci plan --json` for skipped and unsupported parts. The usual forms are an action from `actions/checkout` with `path:` or `repository:` (`uses: ./tools/act`), from a submodule, or a generated one. When the action is really missing, the word is wrong as well: `lci run` then fails the step, as GitHub does.

**Likely cause:** `internal/planner/steps.go` gives `ReasonLocalActionMissing` with status `unsupported` when the folder is not there at plan time. `internal/runner/step.go` knows better ("a step before it may have made it") and looks again. The plan has `if_result: deferred` for conditions of the same kind, but nothing for this case.

**Repro**

```sh
{clone('mq-min-planlocal')}lci plan      # unsupported (unsupported:local-action-missing) 2. Run ./gen/act
lci run       # exit 1: the action ran and failed
lci plan      # run 2. Run ./gen/act [composite]
```
""")
I[7]['body'] = I[7]['body'].replace('5b2d0a9 behaves the same, so', '5b2d0a9 runs every leg of every job again there, so')
I[6]['body'] = I[6]['body'].replace('5b2d0a9 behaves the same, so', '5b2d0a9 gives 0 for both jobs, so')
I[1]['body'] = I[1]['body'].replace('5b2d0a9 behaves the same, so', '5b2d0a9 behaves the same (there `--require-parity` is green too), so')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'issues-mq.json')
json.dump(I, open(out, 'w'), indent=1, ensure_ascii=False)
print([(i['key'], len(i['title'])) for i in I])
