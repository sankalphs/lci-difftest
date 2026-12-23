# NX: a called reusable workflow as one unit, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. False greens: 1 to 6. nx1 and nx10 are already comments on closed issues (#205, #94); they are here because they are still open and no open issue has them. nx8 is "(main only)".

Tools: `findings/nx_gen.py <seed> <fixture> [files]` (generator: matrix calls and nested calls, random `needs`, `if:`, outputs, failures), `findings/nx_gcmp.py <fixture>` (compares a generated fixture, leg values cut from job names), `findings/nx_cmp.py <fixture> [-v]` (compares a fixture written by hand), `findings/nx_env.sh`.

## 1. A called job that asks for `id-token: write` runs green when the caller has no `permissions:`; GitHub refuses the workflow at start and runs no job

- Key nx1, fixture `nx-min-calloidc`. OS: Linux. lci version: main e0abca6.
- Duplicate check: ALREADY KNOWN as a comment of 2026-12-14 on #205 (closed; found by SE on 6a2dd183). It is still open on e0abca6 and no open issue holds it, so it is given here again for the case that a new issue is wanted.

The usual way to break OIDC publishing or cloud login: the job is moved to a reusable workflow, its `permissions:` go with it, and the caller gets none. Minimal workflow (fixture `nx-min-calloidc`):

```yaml
# .github/workflows/_publish.yml
on: workflow_call
jobs:
  publish:
    runs-on: ubuntu-latest
    permissions: {contents: read, id-token: write}     # for a cloud login or trusted publishing
    steps: [{run: "echo DIFF::publish=ran"}]
---
# .github/workflows/ci.yml
name: ci
on: push
jobs:
  test: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::test=ran"}]}
  publish:                                             # no `permissions:` here and none for the workflow
    needs: test
    if: github.ref == 'refs/heads/main'                # false here
    uses: ./.github/workflows/_publish.yml
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451164129: conclusion `startup_failure`, no job runs, not even `test`, also when the `if:` of the call is false. The default token of a repository never has `id-token`, whatever the repository setting is, so a call without a grant can never get it. The same (fixture `nx-perm`) for:

- the job alone, without `if:` (https://github.com/sankalphs/lci-difftest/actions/runs/51450811375)
- workflow-level `permissions: {id-token: write}` of the called file (https://github.com/sankalphs/lci-difftest/actions/runs/51450811232)
- a nested call (https://github.com/sankalphs/lci-difftest/actions/runs/51450811384)
- `packages: write` in a repository with the read-only default (https://github.com/sankalphs/lci-difftest/actions/runs/51450811320)

Controls that run on GitHub and in lci: the caller gives `id-token: write` (https://github.com/sankalphs/lci-difftest/actions/runs/51450811446) or `write-all` (https://github.com/sankalphs/lci-difftest/actions/runs/51450811215).

**Actual (lci):** `ok: true`, exit 0, `gaps: []`, no warning. `test` passes, and without the `if:` the called job runs too. This is a false green for a workflow that does not start on GitHub.

**Likely cause:** `internal/workflow/call.go:checkPermissions` returns at once when `grant` is nil. ADR 0086 says: with no `permissions:` in the caller job, its workflow and its own caller "the repository default applies, which lci does not know, so it is not checked (#205)". That is right for `contents` or `packages`, but `id-token` is `none` in every default, so a nil grant can be checked for this scope. A comment on #205 (closed) has the same case from 6a2dd183. For the other write scopes a coverage gap or a warning would say that the result depends on the repository setting.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-calloidc   # pushes fx/nx-min-calloidc, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-calloidc https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-calloidc
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. `concurrency:` of a called workflow: with three calls, a matrix call, a nested call or a second workflow, lci runs every call or cancels the wrong one; GitHub keeps one waiting call and cancels the older ones

- Key nx2, fixture `nx-min-calledgroup`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #196 (closed) covers two direct calls and the deadlock with the top workflow; #1196 is the group of the calling job. ADR 0113 lists nested and matrix calls as not checked, without a gap.

#196 gave two direct calls of one run their queue. The other forms are open. Minimal workflows (fixture `nx-min-calledgroup`):

```yaml
# .github/workflows/_deploy.yml
on:
  workflow_call:
    inputs: {to: {type: string, required: true}, env: {type: string, required: true}}
# one deployment of an environment at a time
concurrency: {group: "nx-dep-${{ github.run_id }}-${{ inputs.env }}", cancel-in-progress: false}
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps: [{run: "echo DIFF::deploy=ran ${{ inputs.to }}; date +%s; sleep 40; date +%s"}]
---
# .github/workflows/_release.yml
on:
  workflow_call:
    inputs: {to: {type: string, required: true}}
jobs:
  deploy: {uses: ./.github/workflows/_deploy.yml, with: {to: "${{ inputs.to }}", env: prod}}
---
# .github/workflows/three.yml
name: three
on: push
jobs:
  a: {uses: ./.github/workflows/_deploy.yml, with: {to: a, env: prod}}
  b: {uses: ./.github/workflows/_deploy.yml, with: {to: b, env: prod}}
  c: {uses: ./.github/workflows/_deploy.yml, with: {to: c, env: prod}}
  rep: {needs: [a, b, c], if: always(), runs-on: ubuntu-latest, steps: [{run: "echo 'DIFF::one_cancelled=${{ contains(needs.*.result, 'cancelled') }}'"}]}
---
# .github/workflows/matrix.yml
name: matrix
on: push
jobs:
  m:
    strategy: {matrix: {to: [a, b, c]}}
    uses: ./.github/workflows/_deploy.yml
    with: {to: "${{ matrix.to }}", env: prod}
  rep: {needs: m, if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::m=${{ needs.m.result }}"}]}
---
# .github/workflows/nested.yml
name: nested
on: push
jobs:
  a: {uses: ./.github/workflows/_release.yml, with: {to: a}}
  b: {uses: ./.github/workflows/_release.yml, with: {to: b}}
  c: {uses: ./.github/workflows/_release.yml, with: {to: c}}
  rep: {needs: [a, b, c], if: always(), runs-on: ubuntu-latest, steps: [{run: "echo 'DIFF::one_cancelled=${{ contains(needs.*.result, 'cancelled') }}'"}]}
```

and which call is cancelled with `cancel-in-progress: true` (fixture `nx-min-callcancel`):

```yaml
# .github/workflows/_deploy.yml
on:
  workflow_call:
    inputs: {to: {type: string, required: true}, secs: {type: number, required: true}}
concurrency: {group: "nx-cc-${{ github.run_id }}", cancel-in-progress: true}
jobs:
  deploy: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::start=${{ inputs.to }}; sleep ${{ inputs.secs }}; echo DIFF::end=${{ inputs.to }}"}]}
  unlock: {needs: deploy, if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::unlock=${{ inputs.to }} ${{ needs.deploy.result }}"}]}
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  old: {uses: ./.github/workflows/_deploy.yml, with: {to: old, secs: 60}}
  build: {runs-on: ubuntu-latest, steps: [{run: sleep 20}]}
  new: {needs: build, uses: ./.github/workflows/_deploy.yml, with: {to: new, secs: 5}}
  rep: {needs: [old, new], if: always(), runs-on: ubuntu-latest, steps: [{run: "echo 'DIFF::r=${{ needs.old.result }} ${{ needs.new.result }}'"}]}
```

| case | GitHub | lci |
|---|---|---|
| `three.yml`: three calls of one group | one runs, one waits, one is cancelled: https://github.com/sankalphs/lci-difftest/actions/runs/51449739467 (`cancelled`, `one_cancelled=true`) | the three run one after the other, `one_cancelled=false` |
| `matrix.yml`: the call has a matrix | the same: https://github.com/sankalphs/lci-difftest/actions/runs/51449739274 (`needs.m.result` is `cancelled`) | the three legs run at the same time, `m=success` |
| `nested.yml`: the group is in a workflow one level down | the same: https://github.com/sankalphs/lci-difftest/actions/runs/51449739363 | the three run at the same time, `one_cancelled=false` |
| `nx-min-callcancel`: a newer call, `cancel-in-progress: true` | the newer call wins: the running `old / deploy` is cancelled, `new` runs, `r=cancelled success`: https://github.com/sankalphs/lci-difftest/actions/runs/51450800274 | the newer call is cancelled, the old one runs on: `r=success cancelled` |
| `nx-min-callnewest`: two workflows call one file, `cancel-in-progress: true` | the older run is cancelled (https://github.com/sankalphs/lci-difftest/actions/runs/51449765687), the newer call deploys (https://github.com/sankalphs/lci-difftest/actions/runs/51449764798) | the newer call is cancelled (`cancelled:concurrency`), the old one deploys |

**Actual (lci):** exit 0, `ok: true`, `gaps: []` for `nx-min-calledgroup`: a false green, and deployments of one environment overlap in `matrix.yml` and `nested.yml`. In the two `cancel-in-progress` cases the deployment that must win is the one that lci cancels, and lci exits 1.

**Likely cause:** `internal/runner/wfconc.go:callReady`: `call.Matrix` returns early; the loop `for call.Parent != nil` goes to the outermost call, so the `WorkflowConcurrency` of a nested call is not read; `callHolders` knows one holder and no waiting entrant, so a third call is not cancelled; with `cancelRunning` it marks the arriving call as cancelled, not the holder. A call of another workflow is seen, but no other lci process, and a call does not enter `concState`/`xGroups` as a job or a workflow does. ADR 0113 says "Nested calls ... are not checked: no GitHub run tested them": the runs above test them.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-calledgroup   # pushes fx/nx-min-calledgroup, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-calledgroup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-calledgroup
lci run --json --os-policy strict --no-cache --parallel 6
# the same with fx/nx-min-callcancel and fx/nx-min-callnewest
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). The results are the same in 3 of 3 runs of lci main. 5b2d0a9 is wrong in each case too, so this is not "(main only)"; in the two `cancel-in-progress` cases it runs both calls to the end and is green.

## 3. Concurrency deadlock inside a run: a nested called workflow, a called job or a calling job whose group is held by a workflow around it runs green in lci; GitHub fails it

- Key nx3, fixture `nx-min-calldeadlock`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #195 and #196 (closed) cover job against its own workflow and direct call against the top workflow. ADR 0113 names these cases as not tested.

`${{ github.workflow }}-${{ github.ref }}` is the same text in every called file of a run, because `github.workflow` names the top workflow. Files that are used alone and also called often have it. Minimal workflows (fixture `nx-min-calldeadlock`):

```yaml
# .github/workflows/_lint.yml
on: {workflow_call: {}, workflow_dispatch: {}}
concurrency: {group: "${{ github.workflow }}-${{ github.ref }}", cancel-in-progress: true}
jobs:
  lint: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::lint=ran"}]}
---
# .github/workflows/_ci.yml
on: {workflow_call: {}, workflow_dispatch: {}}
jobs:
  lint: {uses: ./.github/workflows/_lint.yml}
  test: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::test=ran"}]}
---
# .github/workflows/_cig.yml
on: {workflow_call: {}, workflow_dispatch: {}}
concurrency: {group: "${{ github.workflow }}-${{ github.ref }}", cancel-in-progress: true}
jobs:
  lint: {uses: ./.github/workflows/_lint.yml}
---
# .github/workflows/_job.yml
on: workflow_call
jobs:
  deploy: {runs-on: ubuntu-latest, concurrency: "${{ github.workflow }}-${{ github.ref }}", steps: [{run: "echo DIFF::deploy=ran"}]}
---
# .github/workflows/_ci2.yml
on: workflow_call
jobs:
  test: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::test=ran"}]}
---
# .github/workflows/top.yml
name: top
on: push
concurrency: {group: "${{ github.workflow }}-${{ github.ref }}", cancel-in-progress: true}
jobs:
  ci: {uses: ./.github/workflows/_ci.yml}
---
# .github/workflows/middle.yml
name: middle
on: push
jobs:
  ci: {uses: ./.github/workflows/_cig.yml}
---
# .github/workflows/topjob.yml
name: topjob
on: push
concurrency: {group: "${{ github.workflow }}-${{ github.ref }}", cancel-in-progress: true}
jobs:
  d: {uses: ./.github/workflows/_job.yml}
---
# .github/workflows/caller.yml
name: caller
on: push
concurrency: {group: "${{ github.workflow }}-${{ github.ref }}", cancel-in-progress: true}
jobs:
  test: {uses: ./.github/workflows/_ci2.yml, concurrency: "${{ github.workflow }}-${{ github.ref }}"}
```

| file | the group is in | GitHub | lci |
|---|---|---|---|
| `top.yml` | top workflow and nested called workflow | `failure`, `lint` never runs: https://github.com/sankalphs/lci-difftest/actions/runs/51449747542 | green |
| `middle.yml` | called workflow and the workflow that it calls | `failure`, `lint` never runs: https://github.com/sankalphs/lci-difftest/actions/runs/51449747955 | green |
| `topjob.yml` | top workflow and called job | `failure`, `d / deploy` fails with no step: https://github.com/sankalphs/lci-difftest/actions/runs/51449747864 | green |
| `caller.yml` | top workflow and calling job | `failure`, no job: https://github.com/sankalphs/lci-difftest/actions/runs/51449747606 | green |

A called job with the group of its own called workflow fails on GitHub too (https://github.com/sankalphs/lci-difftest/actions/runs/51446609078, fixture `nx-conc`, file `c10selfdead.yml`). Control: the calling job and the called workflow have one group: GitHub runs it (https://github.com/sankalphs/lci-difftest/actions/runs/51446609139), lci too.

**Actual (lci):** `ok: true`, exit 0, `gaps: []`, all jobs run. False green for a workflow that fails on every push.

**Likely cause:** `internal/runner/concurrency.go:deadlock` compares the group of a leg with the group of its workflow only when the job is not a called one, and `callDeadlock` looks at the direct call of the top workflow only (and the called job against the calling job). ADR 0113: "Nested calls, and a called job whose group is the group of the top workflow, are not checked: no GitHub run tested them." The rule on GitHub is: an entrant whose group is held by any workflow or call that contains it is a deadlock.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-calldeadlock   # pushes fx/nx-min-calldeadlock, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-calldeadlock https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-calldeadlock
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. A called workflow whose `concurrency:` group is empty, or whose `cancel-in-progress:` is the string `'true'`, runs green in lci; GitHub fails the call and runs none of its jobs

- Key nx4, fixture `nx-min-calledbadgroup`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #291, #524, #654 (closed) are about job groups and the group of the top workflow; none has a called workflow.

Minimal workflow (fixture `nx-min-calledbadgroup`):

```yaml
# .github/workflows/_d.yml
on:
  workflow_call:
    inputs: {env: {type: string, default: ''}, cancel: {type: string, default: ''}}
concurrency: {group: "${{ inputs.env }}", cancel-in-progress: "${{ inputs.cancel }}"}
jobs:
  deploy: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::deploy=ran"}]}
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  noenv: {uses: ./.github/workflows/_d.yml}
  text: {uses: ./.github/workflows/_d.yml, with: {env: "nx-t-${{ github.run_id }}", cancel: 'true'}}
  after: {needs: [noenv, text], if: always(), runs-on: ubuntu-latest, steps: [{run: "echo 'DIFF::r=${{ needs.noenv.result }} ${{ needs.text.result }}'"}]}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51449755879 (`failure`): both calls fail, no `deploy` job runs, `r=failure failure`.

**Actual (lci):** both `deploy` jobs run, `r=success success`, exit 0, `ok: true`, `gaps: []`. False green.

**Likely cause:** `internal/runner/wfconc.go:evalCallGroup` returns an empty `callGroup{}` (no group) for every error of `groupName` and `cancelValue` and for an empty group, without a failure and without a gap. The group of a job and of a top workflow fail with `setup.concurrency` for the same values (#291, #524).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-calledbadgroup   # pushes fx/nx-min-calledbadgroup, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-calledbadgroup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-calledbadgroup
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. A job `concurrency:` group and a workflow (or called workflow) group with the same name do not see each other in lci; on GitHub they are one group

- Key nx5, fixture `nx-min-onegroup`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #195 (closed) is one job inside its own workflow. No issue is about groups across a job and another workflow; ADR 0113 states the separation without a GitHub run.

Minimal workflows (fixture `nx-min-onegroup`), for example a deploy workflow and a job of another workflow that deploys to the same place:

```yaml
# .github/workflows/w-workflow.yml
name: w-workflow
on: push
concurrency: nx-one-${{ github.sha }}      # the group of the whole workflow
jobs:
  deploy: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::start=workflow; sleep 60; echo DIFF::end=workflow"}]}
---
# .github/workflows/w-job.yml
name: w-job
on: push
jobs:
  build: {runs-on: ubuntu-latest, steps: [{run: sleep 20}]}
  deploy:                                      # the same group, for one job
    needs: build
    concurrency: {group: "nx-one-${{ github.sha }}", cancel-in-progress: true}
    runs-on: ubuntu-latest
    steps: [{run: "echo DIFF::start=job; sleep 5; echo DIFF::end=job"}]
```

**Expected (GitHub):** the job of `w-job.yml` cancels the running workflow `w-workflow.yml`: https://github.com/sankalphs/lci-difftest/actions/runs/51449773442 (`cancelled`, only `start=workflow`), https://github.com/sankalphs/lci-difftest/actions/runs/51449773476 (`success`). The same with other fixtures: a workflow group against a job group of another workflow (https://github.com/sankalphs/lci-difftest/actions/runs/51447688807 `cancelled`, https://github.com/sankalphs/lci-difftest/actions/runs/51447688936), a called workflow against another workflow (`nx-conc2`: https://github.com/sankalphs/lci-difftest/actions/runs/51447688941 `cancelled`, https://github.com/sankalphs/lci-difftest/actions/runs/51447688826), and inside one run a called workflow's group against two jobs with that group (`nx-conc`, `c9mixed.yml`: https://github.com/sankalphs/lci-difftest/actions/runs/51446608991, one entrant is cancelled).

**Actual (lci):** both run to the end at the same time (`end=workflow`, `end=job`), exit 0, `ok: true`, `gaps: []` (3 of 3 runs). False green, and the two deployments overlap.

**Likely cause:** the key of a group has the prefix `job:` or `workflow:` (`internal/runner/concurrency.go:legGroup`, `internal/runner/wfconc.go:wfGroup`), and the groups of called workflows are in a third table (`callHolders`). ADR 0113 gives the reason "so a run does not wait for itself"; on GitHub a run that would wait for itself is a deadlock failure (#195), and all other entrants share the name.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-onegroup   # pushes fx/nx-min-onegroup, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-onegroup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-onegroup
lci run --json --os-policy strict --no-cache --parallel 6
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. `jobs.*` in an output of a reusable workflow also lists the jobs of nested calls in lci: `!contains(jobs.*.result, 'skipped')` gives another value, so a deploy job is skipped and lci is green

- Key nx6, fixture `nx-min-jobsstar`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #311 (closed) is `jobs.*.outputs.x` with missing outputs. No issue about nested jobs in `jobs.*`.

Minimal workflow (fixture `nx-min-jobsstar`):

```yaml
# .github/workflows/_checks.yml
on:
  workflow_call:
    outputs:
      complete: {value: "${{ !contains(jobs.*.result, 'skipped') }}"}
      results: {value: "${{ join(jobs.*.result) }}"}
      count: {value: "${{ toJSON(jobs.*.result) }}"}
jobs:
  lint: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::lint=ran"}]}
  suite: {uses: ./.github/workflows/_suite.yml}
---
# .github/workflows/_suite.yml
on:
  workflow_call:
    inputs: {slow: {type: boolean, default: false}}
jobs:
  unit: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::unit=ran"}]}
  slow: {if: inputs.slow, runs-on: ubuntu-latest, steps: [{run: "echo slow"}]}
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  checks: {uses: ./.github/workflows/_checks.yml}
  deploy:
    needs: checks
    if: needs.checks.outputs.complete == 'true'
    runs-on: ubuntu-latest
    steps: [{run: "echo DIFF::deploy=ran; exit 1"}]      # the error of the deploy job
  report:
    needs: checks
    runs-on: ubuntu-latest
    steps: [{run: "echo 'DIFF::r=${{ needs.checks.outputs.complete }} ${{ needs.checks.outputs.results }}'"}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51450365825 (`failure`): `jobs` holds only the jobs of the called file (`lint`, `suite`). `r=true success,success`; `deploy` runs and fails.

**Actual (lci):** `jobs.*` also has `suite/unit` and `suite/slow`: `r=false success,success,skipped,success`. `deploy` is skipped, exit 0, `ok: true`, `gaps: []`. This is a false green. `contains(jobs.*.result, 'failure')`, `join(jobs.*.result)` and `toJSON(jobs.*.result)` read the same list. Every generated workflow with a nested call and `join(jobs.*.result)` shows it, for example `w04.yml` of `nx-gen1` (https://github.com/sankalphs/lci-difftest/actions/runs/51449145682: GitHub 3 values, lci 13).

**Likely cause:** `internal/workflow/call.go:jobsToNeeds` turns `jobs` into `needs` of the row that stands for the call, and that row needs every expanded job below it, also `suite/unit`, whose need key stays in `needs.*`. Only the keys of the called file itself must be visible.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-jobsstar   # pushes fx/nx-min-jobsstar, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-jobsstar https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-jobsstar
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 7. Matrix call: the outputs of the call mix job outputs of different legs (and lci can take another leg as the last); GitHub evaluates them per leg, the last leg wins

- Key nx7, fixture `nx-min-callmxout`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #696 (closed): `jobs.<id>.result` per leg; #796 (closed): `inputs` per leg. The job outputs were left out.

Minimal workflow (fixture `nx-min-callmxout`):

```yaml
# .github/workflows/_build.yml
on:
  workflow_call:
    inputs: {target: {type: string, required: true}}
    outputs:
      target: {value: "${{ inputs.target }}"}
      image: {value: "${{ jobs.image.outputs.digest }}"}
      signed: {value: "${{ jobs.sign.result }}"}
      signature: {value: "${{ jobs.sign.outputs.sig }}"}
jobs:
  image:
    runs-on: ubuntu-latest
    outputs: {digest: "${{ steps.s.outputs.digest }}"}
    steps:
      # the image of `api` takes longer
      - {id: s, run: "sleep ${{ inputs.target == 'api' && 20 || 1 }}; echo digest=sha-${{ inputs.target }} >> $GITHUB_OUTPUT"}
  sign:
    if: inputs.target == 'api'
    runs-on: ubuntu-latest
    outputs: {sig: "${{ steps.s.outputs.sig }}"}
    steps: [{id: s, run: "echo sig=sig-${{ inputs.target }} >> $GITHUB_OUTPUT"}]
  scan:
    runs-on: ubuntu-latest
    steps: [{run: "sleep ${{ inputs.target == 'web' && 45 || 1 }}"}]
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  build:
    strategy: {matrix: {target: [api, web]}}
    uses: ./.github/workflows/_build.yml
    with: {target: "${{ matrix.target }}"}
  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: "echo 'DIFF::deploy=${{ needs.build.outputs.target }} image ${{ needs.build.outputs.image }}, signed ${{ needs.build.outputs.signed }} [${{ needs.build.outputs.signature }}]'"
      - run: test 'sha-${{ needs.build.outputs.target }}' = '${{ needs.build.outputs.image }}'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51448524914 (`success`): the outputs are those of the leg that ends last (`web`), with the job outputs of this leg: `web image sha-web, signed skipped [sig-api]` (an output that is empty for the last leg keeps the value of the leg before).

**Actual (lci):** `web image sha-api, signed skipped [sig-api]`: the input and `jobs.<id>.result` are those of leg `web`, but `jobs.image.outputs.*` is that of leg `api`. The deploy job stops, exit 1 (false red). With a workflow that does not check the pair, the wrong image is deployed and lci is green. In a generated workflow `${{ jobs.b.outputs.o || inputs.s }}` gives `ja-v1` from another leg where GitHub gives `v2` (fixture `nx-gen1`, `w03.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/51449145914).

A second cause gives another "last" leg: in lci a called job starts only when all legs of the called jobs that it needs have ended; on GitHub each leg of the call goes on alone. Fixture `nx-min-legbarrier` (leg `fast`: build 0 s, test 20 s; leg `slow`: build 90 s, test 0 s): on GitHub `test` of `fast` starts 74 seconds before `build` of `slow` ends, and the output is that of `slow` (https://github.com/sankalphs/lci-difftest/actions/runs/51452771211); in lci with `--parallel 6` both `test` jobs start when `build` of `slow` has ended, and the output is that of `fast`. A generated workflow shows it too (`nx-gen2`, `w04.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/51449154571: GitHub gives leg `v2`, lci `v1`).

**Likely cause:** `internal/runner/runner.go:lastCallLeg` puts the leg's own `Result` in `c.Needs` (#696) and the leg's `with:` in `Inputs` (#796), but leaves `Outputs`, which are merged over all legs of the job. The outputs of the call must be evaluated once per leg with that leg's outputs, and the values that are not empty merged in the order in which the legs end.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-callmxout   # pushes fx/nx-min-callmxout, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-callmxout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-callmxout
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 is wrong too, with other values (` image sha-api, signed success [sig-api]`), so this is not "(main only)".

## 8. (main only) `timeout-minutes: ${{ inputs.x }}` in a workflow that is called with a matrix fails the call: "the expression gives the value "", not a number"; GitHub runs it

- Key nx8, fixture `nx-min-mxtimeout`. OS: Linux. lci version: main e0abca6.
- Duplicate check: none found; #752 (closed) is the change that brought the check.

Minimal workflow (fixture `nx-min-mxtimeout`), a common form of a reusable test workflow:

```yaml
# .github/workflows/_test.yml
on:
  workflow_call:
    inputs:
      python: {type: string, required: true}
      timeout: {type: number, default: 10}
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: ${{ inputs.timeout }}
    steps: [{run: "echo DIFF::test=ran ${{ inputs.python }} ${{ inputs.timeout }}"}]
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  test:
    strategy: {matrix: {python: ["3.12", "3.13"]}}
    uses: ./.github/workflows/_test.yml
    with: {python: "${{ matrix.python }}"}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51449714388: both legs run. Also when the caller gives the value (https://github.com/sankalphs/lci-difftest/actions/runs/51446616113), and without a matrix (https://github.com/sankalphs/lci-difftest/actions/runs/51446616063, where lci is right).

**Actual (lci):** no leg runs, `test` fails, exit 1: `job timeout-minutes: the expression gives the value "", not a number`. `cancel-timeout-minutes` goes through the same code. This is a false red, and the call cannot be run with lci at all.

**Likely cause:** the check that came with #752 in `internal/runner/runner.go:startJob` evaluates the field with `planner.LegContext(r.legBase(jb, l), ...)`. For a matrix call `legBase` gives the caller's inputs. The loop for `continue-on-error` just above wraps this in `planner.CallLegContext(..., jb.j.Call)`, which maps the inputs of the call; the timeout loop does not.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-mxtimeout   # pushes fx/nx-min-mxtimeout, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-mxtimeout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-mxtimeout
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 runs both legs as GitHub does, so this is "(main only)".

## 9. A `with:` value of a call that fails at plan time (one matrix leg without the key) stops the whole `lci run` with exit 2; GitHub fails only that leg and runs the rest

- Key nx9, fixture `nx-min-withstop`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #847 (closed) is the same for `strategy`, #298 for `if:`, #49 for an invalid file, #639 (closed) for a missing input of a call. None is about `with:` of a call.

Minimal workflow (fixture `nx-min-withstop`):

```yaml
# .github/workflows/_test.yml
on:
  workflow_call:
    inputs:
      name: {type: string, required: true}
      experimental: {type: boolean, default: false}
jobs:
  test:
    runs-on: ubuntu-latest
    steps: [{run: "echo DIFF::test=ran ${{ inputs.name }} ${{ inputs.experimental }}"}]
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  test:
    strategy:
      fail-fast: false
      matrix: {include: [{name: stable, experimental: false}, {name: nightly, experimental: true}, {name: minimal}]}   # `minimal` has no `experimental`
    uses: ./.github/workflows/_test.yml
    with: {name: "${{ matrix.name }}", experimental: "${{ matrix.experimental }}"}
---
# .github/workflows/lint.yml
name: lint
on: push
jobs:
  lint:
    runs-on: ubuntu-latest
    steps: [{run: "echo DIFF::lint=ran; exit 1"}]     # an error in another workflow
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51449722982: the legs `stable` and `nightly` run, the call of `minimal` fails, conclusion `failure`. The other workflow runs and shows its own error: https://github.com/sankalphs/lci-difftest/actions/runs/51449723040. The same for a call without a matrix: only that call fails, the other jobs of the workflow run (fixture `nx-bad`: https://github.com/sankalphs/lci-difftest/actions/runs/51448147534, https://github.com/sankalphs/lci-difftest/actions/runs/51448147424).

**Actual (lci):** exit 2, `config.expression_invalid`: `job test/test: with.experimental: Unexpected value '': the expression gives null, not a boolean`. No job of any workflow runs, so the error in `lint.yml` stays hidden, and a `with:` error that comes at run time (from `needs`) fails only its call in lci too.

**Likely cause:** the planner returns the error of `CallContext`/`CallLegContext` as an error of the whole plan (ADR 0078). For `strategy` the same was changed in #847: the error becomes a failure of that job.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-withstop   # pushes fx/nx-min-withstop, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-withstop https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-withstop
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 runs the other workflow and the good legs, but also runs the leg `minimal` with the value `false`, where GitHub fails it; so 5b2d0a9 is wrong too, but it does not stop the run.

## 10. `job.workflow_repository`, `job.workflow_sha`, `job.workflow_ref` and `job.workflow_file_path` are empty in a job of a called workflow of another repository

- Key nx10, fixture `nx-min-remotejobwf`. OS: Linux. lci version: main e0abca6.
- Duplicate check: ALREADY KNOWN as a comment of 2026-12-14 on #94 (closed; found on 6a2dd183). It is still open on e0abca6 and no open issue holds it, so it is given here again for the case that a new issue is wanted.

These keys are the way for a shared workflow to check out its own repository at its own commit. Minimal workflow (fixture `nx-min-remotejobwf`; the called file is on the branch `fx/nx-sharedlib`):

```yaml
# .lci.yml
remote_actions: true
---
# .github/workflows/w.yml
name: w
on: push
jobs:
  call: {uses: sankalphs/lci-difftest/.github/workflows/_shared.yml@fx/nx-sharedlib}
```

```yaml
# .github/workflows/_shared.yml
on: workflow_call
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::wf=${{ job.workflow_repository }} ${{ job.workflow_ref }} ${{ job.workflow_file_path }} ${{ job.workflow_sha != '' && job.workflow_sha != github.sha }}"
      - {uses: actions/checkout@v4, with: {repository: "${{ job.workflow_repository }}", ref: "${{ job.workflow_sha }}"}}
      - run: bash scripts/check.sh
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51449731101: `wf=sankalphs/lci-difftest sankalphs/lci-difftest/.github/workflows/_shared.yml@refs/heads/fx/nx-sharedlib .github/workflows/_shared.yml true`; the checkout gets the commit of the shared repository and its script runs. The ref in the value is the full `refs/heads/...` name also when `uses:` has the short one, and `workflow_sha` is the commit of the called file.

**Actual (lci, `remote_actions: true`):** `wf=   false`: all four are empty. `actions/checkout` with an empty `repository:` and `ref:` takes the caller's repository, so `scripts/check.sh` is not there and the job fails, exit 1 (false red).

A checkout of another repository can be a coverage gap in lci (`unsupported:checkout-other-repo`); the empty values are wrong without a checkout too.

**Likely cause:** `internal/runner/env.go:jobWorkflow` returns an empty `JobWorkflow` when `j.Call.Repo` is set; the comment says "A workflow of another repository (ADR 0093) leaves the keys empty: no GitHub run shows them". The run above shows them; a comment on #94 (closed) has the same from 6a2dd183.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-remotejobwf   # pushes fx/nx-min-remotejobwf, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-remotejobwf https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-remotejobwf
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 11. A call that fails before a job of it starts (empty run-time matrix, bad `timeout-minutes`, `concurrency` or nested `with:` value) has no outputs on GitHub; lci still maps them

- Key nx11, fixture `nx-min-callfailout`. OS: Linux. lci version: main e0abca6.
- Duplicate check: the all-skipped call without outputs is a known finding of NK (nk1); this is the failed call.

Minimal workflow (fixture `nx-min-callfailout`):

```yaml
# .github/workflows/_c.yml
on:
  workflow_call:
    inputs: {list: {type: string, default: '["x"]'}, n: {type: number, default: 1}, code: {type: number, default: 0}, g: {type: string, default: g}}
    outputs: {ver: {value: "${{ jobs.a.outputs.v }}"}, const: {value: c}, r: {value: "${{ jobs.a.result }} ${{ jobs.m.result }}"}}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs: {v: "${{ steps.s.outputs.v }}", list: "${{ steps.s.outputs.list }}"}
    steps: [{id: s, run: "echo v=1.2 >> $GITHUB_OUTPUT; echo 'list=${{ inputs.list }}' >> $GITHUB_OUTPUT"}]
  m:
    needs: a
    strategy: {matrix: {v: "${{ fromJSON(needs.a.outputs.list) }}"}}
    runs-on: ubuntu-latest
    steps: [{run: "echo DIFF::m=ran; exit ${{ inputs.code }}"}]
---
# .github/workflows/_d.yml
on:
  workflow_call:
    inputs: {n: {type: string, default: ""}, g: {type: string, default: g}, tm: {type: string, default: "5"}}
    outputs: {ver: {value: "${{ jobs.a.outputs.v }}"}, r: {value: "${{ jobs.a.result }} ${{ jobs.m.result }}"}}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs: {v: "${{ steps.s.outputs.v }}"}
    steps: [{id: s, run: "echo v=1.2 >> $GITHUB_OUTPUT"}]
  m:
    needs: a
    runs-on: ubuntu-latest
    timeout-minutes: ${{ fromJSON(inputs.tm) }}
    concurrency: ${{ inputs.g }}
    steps: [{run: "echo DIFF::m=ran"}]
---
# .github/workflows/_t.yml
on:
  workflow_call:
    outputs: {ver: {value: "${{ jobs.a.outputs.v }}"}, r: {value: "${{ jobs.a.result }} ${{ jobs.in.result }}"}}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs: {v: "${{ steps.s.outputs.v }}"}
    steps: [{id: s, run: "echo v=1.2 >> $GITHUB_OUTPUT"}]
  in: {needs: a, uses: ./.github/workflows/_c.yml, with: {n: "${{ needs.a.outputs.v }}"}}
---
# .github/workflows/_w.yml
on:
  workflow_call:
    inputs: {list: {type: string, default: '["x"]'}}
    outputs: {ver: {value: "${{ jobs.in.outputs.ver }}"}, r: {value: "${{ jobs.o.result }} ${{ jobs.in.result }}"}}
jobs:
  o: {runs-on: ubuntu-latest, steps: [{run: "true"}]}
  in: {uses: ./.github/workflows/_c.yml, with: {list: "${{ inputs.list }}"}}
---
# .github/workflows/o1.yml
name: o1
on: push
jobs:
  ok: {uses: ./.github/workflows/_c.yml}
  fail: {uses: ./.github/workflows/_c.yml, with: {code: 1}}
  empty: {uses: ./.github/workflows/_c.yml, with: {list: "[]"}}
  nojson: {uses: ./.github/workflows/_c.yml, with: {list: "nope"}}
  group: {uses: ./.github/workflows/_d.yml, with: {g: ""}}
  tmo: {uses: ./.github/workflows/_d.yml, with: {tm: '"x"'}}
  nest: {uses: ./.github/workflows/_w.yml, with: {list: "[]"}}
  badwith: {uses: ./.github/workflows/_t.yml}
  rep:
    needs: [ok, fail, empty, nojson, group, tmo, nest, badwith]
    if: always()
    runs-on: ubuntu-latest
    env: {N: "${{ toJSON(needs) }}"}
    steps:
      - run: |
          echo "$N" | python3 -c 'import json,sys; [print("DIFF::"+k+"="+v["result"]+" "+json.dumps(v["outputs"],sort_keys=True)) for k,v in json.load(sys.stdin).items()]'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51449706421. `ok` and `fail` (a step fails) have all outputs. The six calls in which a job cannot be created (`empty`, `nojson`, `group`, `tmo`, `nest`, `badwith`) have the result `failure` and `outputs: {}`, also the constant output.

**Actual (lci):** all of them have the outputs, for example `empty=failure {"const": "c", "r": "success failure", "ver": "1.2"}`. A job such as `if: always() && needs.build.outputs.version != ''` runs in lci, and GitHub skips it.

**Likely cause:** `internal/runner/runner.go:startJob` calls `callOutputs` for each call that ended with `failure`. A called job that failed before its first step for `setup.*` or `config.expression_invalid` must leave the outputs of the call, and of the calls around it, empty.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-callfailout   # pushes fx/nx-min-callfailout, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-callfailout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-callfailout
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives no outputs for any failed call: it is right for `empty`, `nojson` and `nest`, wrong for `fail`, and it runs `group` and `badwith`.

## 12. A workflow that a newer run cancels (`cancel-in-progress: true`): the jobs with `if: always()` or `if: cancelled()` run on GitHub, lci cancels them, so the cleanup job never runs

- Key nx12, fixture `nx-min-wfcancel`. OS: Linux. lci version: main e0abca6.
- Duplicate check: #1194 is fail-fast of a matrix call; #1196 mentions the rule for a call that a group cancels. None is about the whole workflow.

Minimal workflow (fixture `nx-min-wfcancel`):

```yaml
# .github/workflows/first.yml
name: first
on: push
concurrency: {group: "nx-wfc-${{ github.ref }}", cancel-in-progress: true}
jobs:
  deploy: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::deploy=start; sleep 90"}]}
  unlock: {needs: deploy, if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::unlock=${{ needs.deploy.result }}"}]}
  rollback: {needs: deploy, if: cancelled(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::rollback=ran"}]}
  onfail: {needs: deploy, if: failure(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::onfail=ran"}]}
  next: {needs: deploy, runs-on: ubuntu-latest, steps: [{run: "echo DIFF::next=ran"}]}
  call: {uses: ./.github/workflows/_d.yml}
  late: {needs: deploy, if: always(), uses: ./.github/workflows/_d2.yml}
---
# .github/workflows/_d.yml
on: workflow_call
jobs:
  deploy: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::deploy=start; sleep 90"}]}
  always: {needs: deploy, if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::always=${{ needs.deploy.result }}"}]}
  rollback: {needs: deploy, if: cancelled(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::rollback=ran"}]}
---
# .github/workflows/_d2.yml
on: workflow_call
jobs:
  plain: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::plain=ran"}]}
  always: {if: always(), runs-on: ubuntu-latest, steps: [{run: "echo DIFF::always=ran"}]}
```

(On GitHub `second.yml` of the fixture starts a job with the same group after 30 seconds.)

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51449782989 (`cancelled`): `deploy` is cancelled while it runs. Then `unlock` runs (`unlock=cancelled`), `rollback` runs, `onfail` and `next` are cancelled. In the call: `call / always` and `call / rollback` run. The call `late` with `if: always()` runs, with all its jobs.

**Actual (lci):** start `lci run --workflow first` twice, 8 seconds apart. The first run is cancelled by the second one, as it should be, but `unlock`, `rollback`, `call / always`, `call / rollback` and both jobs of `late` end `cancelled:concurrency` and never start. A workflow with a cleanup job (release a lock, delete a preview, stop a machine) leaves things behind, and the cleanup job is never tested.

**Likely cause:** `internal/runner/wfconc.go:cancelWorkflow` ends every job that did not start with `cancelJob`. On GitHub a cancel ends the running jobs and evaluates the `if:` of the others with `cancelled()` true: a job with `always()` or `cancelled()` starts, the others are `cancelled`. #1194 is the same rule for the legs of a matrix call. ADR 0113 states the lci behaviour ("its other jobs end `cancelled:concurrency`").

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nx-min-wfcancel   # pushes fx/nx-min-wfcancel, runs lci, compares
# or by hand
git clone -q -b fx/nx-min-wfcancel https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nx-min-wfcancel
lci run --json --os-policy strict --no-cache --workflow first --parallel 4 & sleep 8
lci run --json --os-policy strict --no-cache --workflow first --parallel 4; wait
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". 3 of 3 runs of lci main.

## Fixtures

| fixture | what | result |
|---|---|---|
| nx-min-calloidc, nx-min-calledgroup, nx-min-callcancel, nx-min-callnewest, nx-min-calldeadlock, nx-min-calledbadgroup, nx-min-onegroup, nx-min-jobsstar, nx-min-callmxout, nx-min-legbarrier, nx-min-mxtimeout, nx-min-withstop, nx-min-remotejobwf (with nx-sharedlib), nx-min-callfailout, nx-min-wfcancel | the findings | differ, see above |
| nx-gen1 (seed 1, 10 files), nx-gen2 (seed 2, 12 files), nx-gen3 (seed 77, 16 files) | generated matrix and nested calls | results and `if:` match, but for these known or new differences: nx6, nx7, the outputs of an all-skipped call (nk1), `needs.*` in an `if:` (#960), and which leg of a plain matrix ends last (timing) |
| nx-perm | permissions of a call without a grant | nx1; the two controls match |
| nx-conc, nx-conc2 | 13 + 8 concurrency forms with calls | nx2 to nx5; match: calling job and called workflow with one group, a matrix call with `matrix` in the group, calls that `needs:` orders |
| nx-leg, nx-leg2 | fields of a called job that read inputs of a matrix call | nx8, nx9; `container`, `defaults.run`, `concurrency`, `env`, `if`, outputs, nested matrix match |
| nx-res | results and outputs of calls from the results of their jobs, status functions | match except nx7, nx11 and nk1 |
| nx-in, nx-bad | typed inputs, late and bad `with:` values | match except nx9, nx11 |
| nx-sec | secrets: explicit, `inherit`, nested, missing | conclusions match; the called job that misses a secret is `failure` on GitHub, `skipped` in the lci list (a comment on #574 has it) |
| nx-ctx, nx-lib | `github.*`, `job.*`, names, remote called workflow, `./` in it | match except nx10, `toJSON(matrix)` (`{}` for `null`, comment on #71) and `./action` without checkout (shared workspace, by design) |
| nx-art | artifacts and caches between calls | match; see "Not a finding" |
| nx-depth | 9 and 10 levels | match |
| nx-keys | 18 caller keys and 28 `on.workflow_call` forms with empty or odd values | match except `default: "5"` for a number and `default: "true"` for a boolean, known (px1) |
| nx-both | a file with `push` and `workflow_call`, inputs on both ways, names of nested and matrix calls | match except `strategy.max-parallel` (nx_c34.md), the name of a nested caller (known, #1130) and a `paths:` filter on the first push of a branch (documented in ADR 0023) |
| nx-cli (not published) | `--job <call>`, `--job <call>/<job>`, `--failed`, leg cache after a change of the called file only, `lci status` | as expected |
| nx-min-artifactfirst, nx-min-defaulttype, nx-star, nx-star2, nx-min-needsstar | not findings, see below | - |

Local checks without GitHub: `--isolate --parallel 3` against the default for nx-min-jobsstar, nx-cli and nx-leg2 (the same); `lci plan` against `lci run` for nx-gen1 (a job that the plan skips is skipped in the run, 142 jobs).

## Not a finding

- Two artifacts with one name from two jobs: a download by name gave the first one on GitHub in one run (nx-min-artifactfirst, https://github.com/sankalphs/lci-difftest/actions/runs/51451172254) and the second one in the next push. The artifact with the higher id wins, and the ids do not always grow with time. The choice of lci (the newest) is fair, as #85 says.
- nx-star, nx-star2, nx-min-needsstar (indirect needs in `needs.*` of a job `if:`; found by the generator in `w13.yml` of nx-gen3): known as #960, nothing new.
- nx-min-defaulttype (string default for a boolean or number input): known as px1.

## Not verified

- Which of two calls GitHub cancels when both arrive at the same moment with `cancel-in-progress: true`.
- A depth of 11 levels; `workflow_dispatch` or `schedule` callers; private remote repositories; `packages: write` without a grant in a repository with the permissive default.
- A concurrency group that a second lci process holds for a called workflow.
- `--isolate` for the generated fixtures: the run was longer than the time limit.
- The cancel of a workflow (nx12) was started in lci with two processes, on GitHub with a job of another workflow.

## Rule slips

- `.lci.yml` of nx-min-remotejobwf sets `remote_actions: true`; the called file is in our own repository.
- nx-min-artifactfirst, nx-min-defaulttype and nx-min-needsstar were published before I found that they are not new; nx-both was published twice (the first one had a doubled `name:` key).
- A search through all of /tmp/lci-slots (read only) ran for two minutes and was stopped by its task id.
- Some commands ran up to two minutes (the target was about one minute).
- None of the other rules was broken as far as I know.

## Filing (orchestrator)
- nx2 #1216, nx3 #1217, nx4 #1218, nx5 #1219, nx6 #1220, nx7 #1221, nx8 #1222, nx9 #1223, nx11 #1224, nx12 #1225.
- nx1 and nx10 are comments on the closed #205 and #94, nx_c34 on #34; all three still happen. Every fixture was repeated on e0abca6 and 5b2d0a9.
