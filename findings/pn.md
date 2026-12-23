# PN: whole-workflow combination fuzz, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tools: `findings/pn_gen.py <fixture> <seed> [files]` (generator of
valid workflows: job graph, matrix, calls, concurrency, step features, local actions, artifacts, background steps, `cache-mode`, `permissions`),
`findings/pn_run.py` (push, run, fetch logs in parallel), `findings/pn_cmp.py <fixture> [-v]` (ordered comparison with the known differences taken
out), `findings/pn_ann.py` (annotations), `findings/pn_write.py` (writes this file, `issues-pn.json` and `pn_c<N>.md`).

## 1. Job `if:`: on GitHub `needs` also holds the indirect needs (the needs of the needed jobs), so `always() && !contains(needs.*.result, 'failure')` skips a job that lci runs

- Key pn1. OS: linux.
- Duplicate check: none found. #245, #246 and #463 (closed) are about `success()`/`failure()`, which already see all ancestors. lci commit 98c9851 made the needs of a called job direct-only on purpose; its test has no GitHub run as evidence for the `if:`.

Minimal workflow (fixture `pn-min-needsfilter`):

```yaml
on: push
jobs:
  a: {runs-on: ubuntu-latest, outputs: {o: oa}, steps: [{run: exit 1}]}
  s: {if: false, runs-on: ubuntu-latest, steps: [{run: echo s}]}
  b: {needs: [a, s], if: always(), runs-on: ubuntu-latest, outputs: {o: ob}, steps: [{run: echo b}]}
  no_failure:                       # GitHub: skipped, lci: runs
    needs: b
    if: always() && !contains(needs.*.result, 'failure')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::ran=yes"'}]
  failure:                          # GitHub: runs, lci: skipped
    needs: b
    if: always() && contains(needs.*.result, 'failure')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::ran=yes"'}]
  outputs:                          # GitHub: runs, lci: skipped
    needs: b
    if: always() && contains(needs.*.outputs.o, 'oa')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::ran=yes"'}]
# skipped.yml: a fails, b (needs: a) is skipped, and jobs with `needs: b` use
# contains(needs.*.result, 'failure'), contains(toJSON(needs), 'failure'), needs['a'].result == 'failure'
# (GitHub: run, lci: skipped) and join(needs.*.result, ',') == 'skipped' (GitHub: skipped, lci: runs)
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51254994784 (`passed.yml`) and https://github.com/sankalphs/lci-difftest/actions/runs/51254994806 (`skipped.yml`). In a job `if:` (also the `if:` of a job that calls a workflow) the `needs` context has every job above, with result and outputs. `no_failure` is skipped; `failure`, `outputs` and `needs['a'].result == 'failure'` are true although `a` is not in `needs:`.

**Actual (lci):** the `needs` of a job `if:` has only the direct needs: `no_failure` runs (a deploy guard that GitHub closes is open: false green), `failure`, `skipped`, `outputs`, `contains`, `json` and `direct` are skipped with `skip:if-false` (a report or rollback job never runs).

**Likely cause:** `internal/runner/runner.go` (`Needs` of the job `if:` context, built from the direct needs) and `internal/planner/plan.go` / `internal/planner/callif.go:Scoped` (`c.Needs` only for `own` / `direct`). `Context.Graph` already has all of them for `success()` and `failure()`; the `if:` needs the same set.

Limits, measured in https://github.com/sankalphs/lci-difftest/actions/runs/51255177975 (`pn-needsscope`): only the `if:` sees them. The job `name:`, matrix, job `continue-on-error`, the `with:` of a call and everything in the steps see the direct needs, as lci does. Inside a called workflow the `if:` sees the jobs above it in that workflow, not the needs of the caller. A caller sees a call as one job, not its called jobs.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-needsfilter   # pushes fx/pn-min-needsfilter, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-needsfilter https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-needsfilter
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. `continue-on-error: ${{ inputs.x }}` on a step that uses a composite action: GitHub reads the inputs of the action, not of the workflow, and fails the job; lci tolerates the failure (false green)

- Key pn2. OS: linux.
- Duplicate check: none found. #297 (closed) fixed the same thing for `steps` only.

Minimal workflow (fixture `pn-min-coeinputs`):

```yaml
# .github/workflows/_called.yml
on:
  workflow_call:
    inputs: {soft: {type: boolean, default: true}}
jobs:
  comp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {id: s, uses: ./.github/actions/c, continue-on-error: "${{ inputs.soft }}"}   # composite, `run: exit 1`
      - run: echo "DIFF::next=ran ${{ inputs.soft }}"
      - {if: always(), run: 'echo "DIFF::s=${{ steps.s.outcome }}/${{ steps.s.conclusion }}"'}
# .github/workflows/w.yml
on: push
jobs:
  call: {uses: ./.github/workflows/_called.yml}
  after:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::call=${{ needs.call.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51256521983 (`failure`). `s=failure/failure`, the next step is skipped, `call=failure`. The runner evaluates `continue-on-error` after the action ran, in the scope of the action, where `inputs.soft` is null: `The template is not valid. ... Unexpected value ''` and `The step failed and an error occurred when attempting to determine whether to continue on error.`

Other jobs of the same run, all `failure` on GitHub and green in lci:

- `same_name`, `same_true`: the action has an input `soft` too; GitHub reads that one (`inputs.soft == true` is false; `${{ inputs.soft }}` is the string `'true'`, which is refused).
- `nested`: the same for a composite inside a composite: `continue-on-error: ${{ inputs.soft == 'true' }}` reads the inner action.

A node action (`node`) and a `run:` step (`run_step`) with the same expression are tolerated on both sides.

**Actual (lci):** `next=ran true`, `s=failure/success`, `call=success`, exit 0: a dry-run or soft-fail switch works in lci and never works on GitHub. Found in a realistic pipeline (`pn-real2`, https://github.com/sankalphs/lci-difftest/actions/runs/51255946572: `continue-on-error: ${{ inputs.dry-run }}` on a smoke test action).

**Likely cause:** `internal/runner/step.go`, before `boolValue(s.ContinueOnError, &c)`: for a composite step only `c.Steps` is replaced with `sr.actionSteps` (#297). `c.Inputs` must be the action's inputs too (`cc.Inputs` in `internal/runner/action.go:composite`). The runner also drops `secrets` and `needs` in that scope; that part is from the lci code, not measured here.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-coeinputs   # pushes fx/pn-min-coeinputs, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-coeinputs https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-coeinputs
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. Background steps: on GitHub a `wait:`, `cancel:` or `parallel:` step has a `steps` entry under its display name; with the `name:` of a background step's id it changes that step's outcome, and it counts in `steps.*.outcome`

- Key pn3. OS: linux.
- Duplicate check: #862 (open) is about the entry under the `id:`; it says that GitHub keeps no entry at all, which this shows to be incomplete.

Background steps (#701, ADR 0196), next to #862. Minimal workflow (fixture `pn-min-ctlname`):

```yaml
name: pn-min-ctlname
on: push
jobs:
  coe:
    runs-on: ubuntu-latest
    outputs: {url: "${{ steps.build.outputs.url }}"}
    steps:
      - {id: build, background: true, continue-on-error: true, run: 'echo "url=u1" >> "$GITHUB_OUTPUT"; exit 3'}
      - {name: build, wait: build}
      - run: echo "DIFF::build=[${{ steps.build.outcome }}/${{ steps.build.conclusion }}/${{ steps.build.outputs.url }}]"
      - if: steps.build.outcome == 'failure'
        run: echo "DIFF::fallback=ran"
  ok:
    runs-on: ubuntu-latest
    outputs: {url: "${{ steps.build.outputs.url }}"}
    steps:
      - {id: build, background: true, run: 'echo "url=u1" >> "$GITHUB_OUTPUT"'}
      - {name: Build, wait: build}
      - run: echo "DIFF::build=[${{ steps.build.outcome }}/${{ steps.build.outputs.url }}]"
  cancel:
    runs-on: ubuntu-latest
    steps:
      - {id: server, background: true, run: 'exec sleep 60'}
      - run: sleep 1
      - {name: server, cancel: server}
      - run: echo "DIFF::server=[${{ steps.server.outcome }}]"
  use:
    needs: [coe, ok]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::urls=[${{ needs.coe.outputs.url }}] [${{ needs.ok.outputs.url }}]"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51253406437: job `coe` gives `build=[success/success/u1]` and `fallback` is skipped: the wait step named `build` overwrites the outcome of the step with id `build` (its outputs stay). Job `cancel` gives `server=[success]`.

The entries, from `pn-min-ctlentry` (https://github.com/sankalphs/lci-difftest/actions/runs/51253237960), `toJSON(steps)`: `a`, `my wait`, `Cancel`, `p`, `Parallel group`, `q`, `b`, `Wait`, `Wait for all`, each control step with outcome and conclusion `success`. The `id:` of the control step is not used (#862). In job `gate` there `!contains(steps.*.outcome, 'success')` is false, because the entry `Cancel` is `success`.

**Actual (lci):** `build=[failure/success/u1]`, `fallback=ran`; `server=[cancelled]`; in `pn-min-ctlentry` the entries are `a`, `b`, `p`, `q` and `w` (the id), and `nothing_passed=ran`.

**Likely cause:** `internal/runner/leg.go` (step loop) stores the result of `r.control` under `ps.ID`. GitHub stores it under the display name of the control step (`Wait`, `Wait for all`, `Cancel`, `Parallel group` or its `name:`). A fix of #862 that only removes the entry leaves this difference.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-ctlname   # pushes fx/pn-min-ctlname, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-ctlname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-ctlname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 4. A background step that must be skipped (`if: false`, or after a failed step) and is then the target of `cancel:` is sometimes `cancelled` instead of `skipped` in lci (race)

- Key pn4. OS: linux.
- Duplicate check: none found. #863 and #867 (open) have the same root (`if:` is evaluated in the goroutine) with other effects.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pn-min-bgcancelrace`):

```yaml
name: pn-min-bgcancelrace
on: push
jobs:
  j:
    strategy: {matrix: {n: [1, 2, 3, 4, 5, 6, 7, 8]}}
    runs-on: ubuntu-latest
    steps:
      - {id: srv, if: false, background: true, run: 'exec sleep 60'}
      - cancel: srv
      - if: steps.srv.outcome == 'cancelled'
        run: echo "DIFF::cancelled=yes"
  after_failure:
    strategy: {fail-fast: false, matrix: {n: [1, 2, 3, 4, 5, 6, 7, 8]}}
    runs-on: ubuntu-latest
    steps:
      - run: exit 1
      - {id: srv, background: true, run: 'exec sleep 60'}
      - cancel: srv
      - if: always() && steps.srv.outcome == 'cancelled'
        run: echo "DIFF::cancelled=yes"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51253231675: the background step is `skipped` in all 16 legs and no leg prints `cancelled=yes`.

**Actual (lci):** the result changes from run to run. Three runs in a row: `cancelled` in 3, 1 and 6 of 8 legs of `j` and in 3, 2 and 3 of 8 legs of `after_failure`; in those legs the step `if: steps.srv.outcome == 'cancelled'` runs. An `if:` that tests this outcome, and `toJSON(steps)`, are not deterministic.

**Likely cause:** `internal/runner/background.go:startBackground`: `if:` is evaluated in the goroutine (`r.step`), after a `select` between a free slot and `ctx.Done()`. When `cancel:` stops the context first, or both are ready, the step gets `StatusCancelled` and its `if:` is never read. GitHub decides `if:` before the step goes to the background. Evaluating `if:` in the step loop also covers #863 and part of #867.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-bgcancelrace   # pushes fx/pn-min-bgcancelrace, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-bgcancelrace https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-bgcancelrace
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 5. (low) Post step of a node action two composite actions deep: lci adds the `env:` of the inner `uses:` step; GitHub evaluates the post only with the `env:` of the outermost composite step and of the action step itself

- Key pn5. OS: linux.
- Duplicate check: none found. #299 and #385 (closed) made the post use the contexts of the outermost composite; the env of the middle step was not covered.

Minimal workflow (fixture `pn-min-nestpostenv`):

```yaml
# .github/workflows/w.yml
on: push
env: {A: job, B: job, C: job}
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: ./.github/actions/outer, env: {A: step}}
# .github/actions/outer/action.yml
runs:
  using: composite
  steps:
    - {uses: ./.github/actions/inner, env: {B: outer}}
# .github/actions/inner/action.yml
runs:
  using: composite
  steps:
    - {uses: ./.github/actions/node, env: {C: inner}, with: {tag: "in-inner-${{ env.A }}"}}
# .github/actions/node: main.js and post.js print A, B and C
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51255509648: `main.in-inner-step=step outer inner`, `post.in-inner-step=step job inner`: in the post `B` is the job value.

**Actual (lci):** `post.in-inner-step=step outer inner`. The main step and the posts one composite deep (`in-outer`, `in-inner-job`, `direct`) are equal on both sides.

**Likely cause:** `internal/runner/action.go:nodeAction`: `p.frameEnv = maps.Clone(lr.frame.env)` is the merged env of all frames around the action; for the post GitHub has only the env of the outermost composite step (the scope that `compositeScope` already gives for `steps` and `inputs`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-nestpostenv   # pushes fx/pn-min-nestpostenv, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-nestpostenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-nestpostenv
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. (low) No error annotation for a step that fails before it starts (expression error, missing `working-directory`, missing local action), and the exit code is lost when the step also wrote a bad file command line

- Key pn6. OS: linux.
- Duplicate check: none found. #99 (closed) added other runner-made annotations; #204 (closed) the display name warning for an explicit `name:`.

Minimal workflow (fixture `pn-min-tmplannot`):

```yaml
name: pn-min-tmplannot
on: push
jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - {id: list, run: 'echo "list=" >> "$GITHUB_OUTPUT"'}
      - run: echo "${{ fromJSON(steps.list.outputs.list) }}"
  env:
    runs-on: ubuntu-latest
    steps:
      - {run: echo hi, env: {LIST: "${{ fromJSON('') }}"}}
  if:
    runs-on: ubuntu-latest
    steps:
      - {run: echo hi, if: "fromJSON(env.NOPE)"}
  with:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: ./.github/actions/c, with: {v: "${{ fromJSON('') }}"}}
  composite:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: ./.github/actions/c, with: {v: ''}}
  timeout:
    runs-on: ubuntu-latest
    steps:
      - {run: echo hi, timeout-minutes: "${{ fromJSON(env.NOPE || 'x') }}"}
  coe:
    runs-on: ubuntu-latest
    steps:
      - {run: exit 1, continue-on-error: "${{ fromJSON(env.NOPE || 'x') }}"}
  wdir:
    runs-on: ubuntu-latest
    steps:
      - {run: echo hi, working-directory: no/such}
  file_command:
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "bad line" >> "$GITHUB_OUTPUT"
          exit 4
  noaction:
    runs-on: ubuntu-latest
    steps:
      - {uses: ./.github/actions/nope}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51254013275, error annotations per job:

| job | GitHub | lci |
|---|---|---|
| `run`, `composite` | `The template is not valid. <file> (Line, Col): ...`, and a warning `Encountered an error when evaluating display name ...` | none |
| `env`, `if`, `with` | `The template is not valid. ...` | none |
| `wdir` | `An error occurred trying to start process '/usr/bin/bash' with working directory '<workspace>/no/such'. No such file or directory` | none |
| `noaction` | `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '<workspace>/.github/actions/nope'. Did you forget to run actions/checkout before running your local action?` | none |
| `coe` | `The template is not valid. ...`, `The step failed and an error occurred when attempting to determine whether to continue on error.`, `Process completed with exit code 1.` | only the last one |
| `file_command` | `Invalid format 'bad line'`, `Unable to process file command 'output' successfully.`, `Process completed with exit code 4.` | the first two; `Process completed with exit code 4.` and the exit code are missing |

**Actual (lci):** see the table. The conclusions are equal. `result.annotations` has no entry for these failed steps; the message is only in `failures[].error`.

**Likely cause:** `internal/runner/step.go`: these errors return through `sr.Error` and never reach `lr.annotate`/`issue`. The `timeout-minutes` error (job `timeout`) does make its two annotations, so the same call is missing for the others. For `file_command` the annotation at `Process completed with exit code %d.` is skipped when the file commands gave an error. The text after `The template is not valid.` can stay lci's own (as in ADR 0136).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-tmplannot   # pushes fx/pn-min-tmplannot, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-tmplannot https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-tmplannot
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 7. (low) Name of a skipped job: GitHub does not evaluate a `name:` with an expression (`after ${{ github.event_name }}`); lci shows `after push`, or the text in another form

- Key pn7. OS: linux.
- Duplicate check: none found. #39 and #204 (closed) are about the matrix values and the caller row of a skipped job.

Minimal workflow (fixture `pn-min-skipname`):

```yaml
name: pn-min-skipname
on: push
jobs:
  deploy:
    name: deploy to ${{ github.event_name }} ${{ github.ref_type == 'tag' && 'prod' || 'dev' }}
    if: false
    runs-on: ubuntu-latest
    steps: [{run: echo no}]
  fail: {runs-on: ubuntu-latest, steps: [{run: exit 1}]}
  after:
    name: after ${{ github.event_name }}
    needs: fail
    runs-on: ubuntu-latest
    steps: [{run: echo no}]
  mx:
    name: mx ${{ matrix.a || 'x' }}
    if: false
    strategy: {matrix: {a: [1, 2]}}
    runs-on: ubuntu-latest
    steps: [{run: echo no}]
  ran:
    name: ran ${{ github.event_name }}
    runs-on: ubuntu-latest
    steps: [{run: echo yes}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51254019645, the names of the three skipped jobs:

| job | GitHub | lci |
|---|---|---|
| `after` (skipped because `fail` failed) | `after ${{ github.event_name }}` | `after push` |
| `deploy` (`if: false`) | `deploy to ${{ github.event_name }} ${{ (((github.ref_type == 'tag') && 'prod') \|\| 'dev') }}` | `deploy to ${{ github.event_name }} ${{ github.ref_type == 'tag' && 'prod' \|\| 'dev' }}` |
| `mx` (`if: false`, matrix) | `mx ${{ (matrix.a \|\| 'x') }}` | `mx ${{ matrix.a \|\| 'x' }}` |

**Actual (lci):** see the table. Only the name differs; a tool that joins lci jobs with GitHub check runs by name does not find these.

**Likely cause:** `internal/planner/plan.go` evaluates the leg name (`legName`) before it is known that the job is skipped, and `internal/runner/runner.go` keeps that name when the job is skipped at run time. For the form of the text: `expr.TemplateText` (used for step names, ADR 0136) already writes GitHub's parentheses.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pn-min-skipname   # pushes fx/pn-min-skipname, runs lci, compares
# or by hand
git clone -q -b fx/pn-min-skipname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pn-min-skipname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Fixtures

| fixture | purpose | linux | GitHub runs |
|---|---|---|---|
| `pn-f1` | generated, seed 101: 30 workflows | 217 jobs; 216 without a difference other than annotations. pn4 | 51252324650 to 51252325626 (30 runs) |
| `pn-f2` | generated, seed 202: 34 workflows | 232 jobs, 7 differ: skipped call outputs (#36), #863, GitHub cancel race; annotations pn6 | 51253134492 to 51253135041 (34 runs) |
| `pn-f3` | generated, seed 303: 38 workflows | 269 jobs, 3 differ: pn4, #863; annotations pn6 | 51253844614 to 51253845587 (38 runs) |
| `pn-f4` | generated, seed 404: 36 workflows | 283 jobs, 23 differ: pn1, pn5, #863, GitHub cancel race and its fail-fast, and two files of the generator that shared a concurrency group (no bug) | 51254278917 to 51254279442 (36 runs) |
| `pn-f5` | generated, seed 505: 38 workflows | 272 jobs, 4 differ: pn4, GitHub cancel race, one post row (note below); annotations pn6 | 51255917661 to 51255918258 (38 runs) |
| `pn-real1` | CI, release and e2e pipelines with planted failures | 27 jobs, results equal; 3 differ only in default step names (#938) | 51252719232, 51252719029, 51252718873 |
| `pn-real2` | multi-service pipeline and quality gate with planted failures | 20 jobs, 2 differ: pn2 | 51255946367, 51255946572 |
| `pn-needsscope` | which fields see indirect needs | pn1 | 51255177975 |
| `pn-needsrunson` | `runs-on`, `env`, `outputs` with `needs.*`; cancel of `exec sleep` | `needs.*` equal; GitHub cancel race | 51256764759 |
| `pn-min-needsfilter` | pn1 | differs | 51254994784, 51254994806 |
| `pn-min-coeinputs` | pn2 | differs | 51256521983 |
| `pn-min-ctlname` | pn3 | differs | 51253406437 |
| `pn-min-ctlentry` | pn3 | differs | 51253237960 |
| `pn-min-bgcancelrace` | pn4 | differs (race) | 51253231675 |
| `pn-min-nestpostenv` | pn5 | differs | 51255509648 |
| `pn-min-tmplannot` | pn6 | differs | 51254013275 |
| `pn-min-skipname` | pn7 | differs | 51254019645 |
| `pn-min-callskipout` | outputs of a call whose jobs are all skipped | differs; known, #36 | 51254006217 |
| `pn-min-cancelrace` | cancel of sleep, server, trap | GitHub race, comment on #871 | 51257000560 |
| `pn-min-postwith` | post step when `with:`/`env:` cannot be evaluated | MATCH | 51256528629 |

"Differ" leaves out annotation counts and the differences that `pn_cmp.py` normalizes: key order in `toJSON` (ADR 0117), the caller row of a call
(ADR 0136), names of skipped jobs (pn7), control step entries (pn3), empty post rows of composites, and jobs in which GitHub's own cancel race shows.

## Comment candidates

- #862 (`pn_c862.md`): the entry exists under the display name.
- #871 (`pn_c871.md`): GitHub's `cancel:` of a bare `sleep` sometimes ends as `failure` and fails the job. A note, not a bug in lci.

## Notes

- Outputs of a call whose called jobs are all skipped (`pn-min-callskipout`, https://github.com/sankalphs/lci-difftest/actions/runs/51254006217) are empty in lci: known, #36 has a comment of today. New detail: for a matrix caller GitHub lists `legs (false) / scan`, lci `legs / scan` (#886 is the same for legs that run).
- A node action whose `with:` cannot be evaluated gets a failed post row on GitHub (`pn-f5` w02, job `j3`); lci has no such row. The job fails on both sides. With `continue-on-error: true` the results are equal (`pn-min-postwith`).
- GitHub shows an empty `Post Run <composite>` row for a composite that holds a local action; lci shows none (display only).

## Not verified

- pn1: whether `runs-on`, `timeout-minutes` and `concurrency` see indirect needs was tested in one job (`pn-needsrunson`); only `runs-on` gave an observable result (direct needs only).
- pn2: `secrets`, `needs` and `github.action_path` in the same scope.
- pn3: a display name that differs from the id only in case, after a failed step.
- Nothing was tested on Windows.

## Filing (orchestrator)
- pn1, pn2, pn4-pn7 filed. pn3 is the same `steps` entry as the open #862, so it went there as a comment (`pn_c862.md`).
- `pn_c871.md` not posted: it describes a race of GitHub, not an lci difference.
