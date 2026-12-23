# NI: copied starter workflows and deep nesting, lci main e0abca6

Linux only (Ubuntu 24.04 host). Old build for "(main only)": 5b2d0a9. Every issue below also exists in 5b2d0a9.

## ni1. Docker action `post-entrypoint`: `with:`, `env:`, input defaults and `runs.args`/`runs.env` keep the values of the main step, so a notify action with `status: ${{ job.status }}` posts `success` for a failed job

- Key ni1, fixture `ni-min-dockpost`. OS: linux.
- Duplicate check: `dd.py` and findings/issues-*.json: no match except the related issues named in the text.

The post step of a Docker action is not evaluated again when it runs. Node actions are right (#299, #385). Minimal workflow (fixture `ni-min-dockpost`):

```yaml
on: push
jobs:
  notify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/dock     # using: docker, entrypoint: main.sh, post-entrypoint: post.sh
        env: {S_ENV: 'env-${{ job.status }}'}
        with:
          status: ${{ job.status }}
          built: ${{ steps.build.outputs.v }}
      - id: build
        run: |
          echo "v=1.2" >> $GITHUB_OUTPUT
          exit 1
```

The post prints its first argument (`runs.args`), `INPUT_STATUS`, `INPUT_BUILT`, an input whose default is `${{ job.status }}`, `S_ENV`, and a value of `runs.env`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51396956220: `post=failure|failure|1.2|failure|env-failure|r-failure`. The same action inside a composite: `failure|failure|2|failure||r-failure`.

**Actual (lci):** `post=success|success||success|env-success|r-success`; inside a composite `success|success||success||r-success`. The control job with a node action (`notify-node`) is equal on both sides.

The job result does not change, but the action sends or stores the wrong status, and it does not see outputs of later steps.

**Likely cause:** `internal/runner/docker.go` registers the post without its step and action (`dockerPost` holds the image, entry point, args and env of the main step), so the second evaluation in `internal/runner/action.go:runStage` (`p.step != nil`) is never used for it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ni-min-dockpost   # pushes fx/ni-min-dockpost, runs lci, compares
# or by hand
git clone -q -b fx/ni-min-dockpost https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ni-min-dockpost
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Only Linux was tested.

## ni2. (low) `name:` of a job that calls a reusable workflow is evaluated with the contexts of the called job: `Release ${{ needs.plan.outputs.version }}` shows `Release `, or the output of a job in the called workflow that has the same id

- Key ni2, fixture `ni-min-callname`. OS: linux.
- Duplicate check: `dd.py` and findings/issues-*.json: no match except the related issues named in the text.

Minimal workflow (fixture `ni-min-callname`):

```yaml
# main.yml
on: push
jobs:
  plan:
    runs-on: ubuntu-latest
    outputs: {version: 1.4.2, envs: '["dev","prod"]'}
    steps: [{run: 'true'}]
  release:
    name: Release ${{ needs.plan.outputs.version }}
    needs: plan
    uses: ./.github/workflows/called.yml
  deploy:
    name: Deploy ${{ matrix.env }} ${{ needs.plan.outputs.version }}
    needs: plan
    strategy: {matrix: {env: '${{ fromJSON(needs.plan.outputs.envs) }}'}}
    uses: ./.github/workflows/called.yml
  nested:
    uses: ./.github/workflows/stage.yml   # job "Roll out to ${{ inputs.env }}" calls leaf.yml with env: pod-1.${{ inputs.env }}
    with: {env: staging}
# called.yml: job plan (outputs: {version: callee-9}) and job "job" with needs: plan
```

| job | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51398191757) | lci |
|---|---|---|
| release, called `plan` | `Release 1.4.2 / plan` | `Release  / plan` |
| release, called `job` | `Release 1.4.2 / job` | `Release callee-9 / job` |
| deploy, called `plan` | `Deploy dev 1.4.2 / plan`, `Deploy prod 1.4.2 / plan` | `Deploy   / plan` two times |
| nested | `nested / Roll out to staging / Apply pod-1.staging` | `nested / Roll out to pod-1.staging / Apply pod-1.staging` |

So one caller has several names in the result, and the legs of a run-time matrix caller cannot be told apart. The results of the jobs are right, and `lci run --failed` still picks the right leg in this fixture.

**Likely cause:** `internal/planner/matrix.go:calledLegName`: without a context of the caller it uses that of the called job (`if callerC == nil { callerC = c }`), and the prefix is interpolated with it. Related: #886 (matrix values of the called job are lost), #775.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ni-min-callname   # pushes fx/ni-min-callname, runs lci, compares
# or by hand
git clone -q -b fx/ni-min-callname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ni-min-callname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Only Linux was tested.

## ni3. Leg cache: the second run changes the outputs of a matrix job (and of a matrix call): a tolerated failed leg runs again, ends after the cached legs, and its output wins

- Key ni3, fixture `ni-min-cacheout`. OS: linux.
- Duplicate check: `dd.py` and findings/issues-*.json: no match except the related issues named in the text.

Minimal workflow (fixture `ni-min-cacheout`; the fixture also has the same as a matrix call):

```yaml
on: push
jobs:
  plain:
    strategy: {fail-fast: false, max-parallel: 1, matrix: {v: [1, 2, 3]}}
    continue-on-error: ${{ matrix.v == 1 }}
    runs-on: ubuntu-latest
    outputs: {o: 'v${{ matrix.v }}'}
    steps: [{run: 'exit ${{ matrix.v == 1 && 1 || 0 }}'}]
  use:
    needs: plain
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::o=${{ needs.plain.result }}|${{ needs.plain.outputs.o }}"'}]
```

**Expected (GitHub):** `success|v3`, the leg that ends last wins: https://github.com/sankalphs/lci-difftest/actions/runs/51398784313. This does not change from run to run.

**Actual (lci):** no file changes between the runs:

| run | plain | matrix call |
|---|---|---|
| `lci run`, first | `success\|v3` | `success\|v3` |
| `lci run`, second and third | `success\|v1` | `success\|v1` |
| `lci run --no-cache` | `success\|v3` | `success\|v3` |

It is the same with `--isolate` and `--isolate --parallel 2`: the first isolated run gives `v3`, the next ones `v1`. The value now comes from the failed leg, and the run is green. A failed leg is never cached, so this happens on every run after the first one.

**Likely cause:** the outputs of matrix legs are merged by end time. A cached leg has the end time of its first run (ADR 0037 stores it to order the outputs of cached matrix legs); a leg that runs again gets the time of now and is always the last.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ni-min-cacheout   # pushes fx/ni-min-cacheout, runs lci, compares
# or by hand
git clone -q -b fx/ni-min-cacheout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ni-min-cacheout
lci run --json --os-policy strict   # DIFF::o=success|v3|success|v3
lci run --json --os-policy strict   # DIFF::o=success|v1|success|v1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Only Linux was tested.

## ni4. Composite action: a step whose `if:` is false fails when its `env:` cannot be evaluated (`if: inputs.list != ''` with `env: ${{ fromJSON(inputs.list)[0] }}`); GitHub skips it (false red)

- Key ni4, fixture `ni-min-compenvif`. OS: linux.
- Duplicate check: `dd.py` and findings/issues-*.json: no match except the related issues named in the text.

Minimal workflow (fixture `ni-min-compenvif`):

```yaml
# .github/actions/targets/action.yml
inputs: {list: {description: JSON list of targets, default: ''}}
runs:
  using: composite
  steps:
    - id: f
      if: inputs.list != ''
      shell: bash
      env: {FIRST: "${{ fromJSON(inputs.list)[0] }}"}
      run: echo "first=$FIRST" >> $GITHUB_OUTPUT
    - if: failure()
      shell: bash
      env: {MSG: "${{ fromJSON(steps.f.outputs.report).message }}"}
      run: echo "$MSG"
    - {shell: bash, run: 'echo "DIFF::next=ran"'}
# workflow: job no-list calls it without `list`, job with-list with '["web", "api"]'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51400044783: the jobs `no-list` and `with-list` are green (the run is red only because of the control job `job-level`). The steps with a false `if:` are skipped, `next=ran`, outcome `success`.

**Actual (lci):** both jobs fail, `next` does not run. `no-list`: `step 1 ... failed: step env FIRST: expression "fromJSON(inputs.list)[0]": Invalid JSON: unexpected end of JSON input`. `with-list` fails at the `if: failure()` step. An inner `uses:` step with such an `env:` is the same.

A job step (not in a composite) with a false `if:` and a bad `env:` does fail on GitHub; lci matches there (job `job-level`). Only the composite case is different.

**Likely cause:** `internal/runner/step.go`, `case envFail != nil && (err != nil || !ok)`: the comment says "A step that does not run fails for its env: error, as before". This is the job-step rule. In a composite the runner only drops the `env:` (#716), and the error counts only when the step runs. For a false `if:` the step has to be skipped.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ni-min-compenvif   # pushes fx/ni-min-compenvif, runs lci, compares
# or by hand
git clone -q -b fx/ni-min-compenvif https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ni-min-compenvif
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Only Linux was tested.

## ni5. Post step inside a composite action: the `env:` of the composite step keeps the values of the main step (`JOB_STATUS: ${{ job.status }}` is `success` in the post of a failed job)

- Key ni5, fixture `ni-min-comppostenv`. OS: linux.
- Duplicate check: `dd.py` and findings/issues-*.json: no match except the related issues named in the text.

Rest of #299. Minimal workflow (fixture `ni-min-comppostenv`):

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/notify    # composite: uses ./hook, with: {status: "${{ env.JOB_STATUS }}"}, env: {OWN: "own-${{ env.JOB_STATUS }}"}
        env:
          JOB_STATUS: ${{ job.status }}
          IMAGE: ${{ steps.build.outputs.image }}
      - uses: ./.github/actions/hook      # node action with a post, same env:
        env:
          JOB_STATUS: ${{ job.status }}
          IMAGE: ${{ steps.build.outputs.image }}
      - id: build
        run: |
          echo "image=web:7" >> $GITHUB_OUTPUT
          exit 1
```

The post prints `JOB_STATUS|IMAGE|INPUT_STATUS|OWN`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51400054087: `post-in-composite=failure|web:7|failure|own-failure`.

**Actual (lci):** `post-in-composite=success||success|own-success`. The post of the direct call is right (`failure|web:7`).

**Likely cause:** `internal/runner/action.go`: `p.frameEnv = maps.Clone(lr.frame.env)` is the evaluated env from the time of the main step, and `runStage` uses it as it is. GitHub evaluates the `env:` of the outermost composite step again when the post runs. #960 is about the same field (it also holds the env of the inner `uses:` steps); one fix can cover both.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ni-min-comppostenv   # pushes fx/ni-min-comppostenv, runs lci, compares
# or by hand
git clone -q -b fx/ni-min-comppostenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ni-min-comppostenv
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Only Linux was tested.

## Comment candidate

- `findings/ni_c908.md` for #908: on main `--failed` is also falsely green for every matrix job of a called workflow (cause #886).

## Seen again, known or by design (not reported)

- #960: posts with the `env:` of an inner `uses:` step (`ni-fuzz2`, `ni-fuzz4`, `ni-fuzz8`, `ni-fuzzc2`).
- #1008: a `docker://` image under `if: false` in a composite (`ni-innerload`, job `dockpull`).
- A matrix call of a workflow that has its own matrix or nested calls: documented gap (ADR 0086), `ni-call2`, `ni-call3`.
- ADR 0117: `toJSON(steps.x.outputs)` has sorted keys in lci; GitHub keeps the order of the declaration (`ni-fuzz5`, `ni-fuzz8`, `ni-fuzzc2`).
- Shared mode (ADR 0040): the CMake multi-platform starter fails in lci (`Release, clang`), because the `build/` folder of the first leg stays. `--isolate` is equal to GitHub. The same mode explains the second checkout and changed actions in `ni-dyn2`, and `check-dist` in `ni-tmpl`.
- GITHUB_ACTION_PATH of a node action in a composite in a container job: `/.github` in lci, `/./.github` on GitHub (low, same folder).
- `actions/cache` `fail-on-cache-miss` error text is different (low). The annotation `Can't find 'action.yml'` is missing in lci (`ni-dyn2`).
- .NET problem matcher columns, tool versions of the host (eslint, Maven java banner): known.

## Fixtures

| fixture | what | GitHub run | result |
|---|---|---|---|
| ni-call1 | my YAML error, renamed to ni-call3 | - | not run |
| ni-call10 | 10 levels of calls | https://github.com/sankalphs/lci-difftest/actions/runs/51397713018 | ni2, #908/#886 |
| ni-call2 | nested calls with nested matrix | https://github.com/sankalphs/lci-difftest/actions/runs/51395745259 | documented gap |
| ni-call3 | as ni-call2 | https://github.com/sankalphs/lci-difftest/actions/runs/51396235211 | documented gap |
| ni-call4 | nested calls, contexts, permissions, secrets | https://github.com/sankalphs/lci-difftest/actions/runs/51396939757 | ni2 |
| ni-call5 | nested calls, failure at each level, matrix calls | https://github.com/sankalphs/lci-difftest/actions/runs/51396948696 | ni3 on the second run |
| ni-cancel | fail-fast cancel in a composite 5 deep | https://github.com/sankalphs/lci-difftest/actions/runs/51396277829 | equal |
| ni-cf1 | random nested calls (`findings/ni_call_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399888581 | equal |
| ni-cf2 | random nested calls (`findings/ni_call_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399895614 | equal except the names (#886) |
| ni-cf3 | random nested calls (`findings/ni_call_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399906185 | equal |
| ni-cf4 | random nested calls (`findings/ni_call_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399912241 | equal |
| ni-cmake | starter C/C++, CMake single and multi, Makefile | https://github.com/sankalphs/lci-difftest/actions/runs/51395773415 https://github.com/sankalphs/lci-difftest/actions/runs/51395773400 https://github.com/sankalphs/lci-difftest/actions/runs/51395773284 https://github.com/sankalphs/lci-difftest/actions/runs/51395773375 | shared mode: known difference; isolated: equal |
| ni-comp1 | composites 9 deep, node and docker posts | https://github.com/sankalphs/lci-difftest/actions/runs/51395752513 | ni1 |
| ni-comp2 | same in a container job | https://github.com/sankalphs/lci-difftest/actions/runs/51397699068 | ni1 |
| ni-debug | debug and rerun contexts | https://github.com/sankalphs/lci-difftest/actions/runs/51396287199 | equal |
| ni-docker | starter Docker image (no push) | https://github.com/sankalphs/lci-difftest/actions/runs/51396250157 | equal |
| ni-docs | examples of the GitHub docs | https://github.com/sankalphs/lci-difftest/actions/runs/51398216545 | equal |
| ni-dup | duplicate-legs with a matrix read in an action | - | by hand in lci only: right |
| ni-dyn2 | generated, changed, deleted actions, second checkout | https://github.com/sankalphs/lci-difftest/actions/runs/51396242497 | equal with --isolate |
| ni-fuzz1 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399289286 | equal |
| ni-fuzz2 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399301091 | #960 |
| ni-fuzz3 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399314952 | equal |
| ni-fuzz4 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399646518 | #960 |
| ni-fuzz5 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399656573 | ni4, ADR 0117 |
| ni-fuzz6 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51399666043 | equal |
| ni-fuzz7 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51400510997 | equal |
| ni-fuzz8 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51400521428 | #960, ADR 0117 |
| ni-fuzz9 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51400534580 | equal |
| ni-fuzzc1 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51401700976 | equal |
| ni-fuzzc2 | random composites (`findings/ni_nest_gen.py`) | https://github.com/sankalphs/lci-difftest/actions/runs/51401709767 | #960, ADR 0117 |
| ni-go | starter Go | https://github.com/sankalphs/lci-difftest/actions/runs/51395268409 | equal; fail-fast timing only |
| ni-innerload | composite with a skipped bad inner action | https://github.com/sankalphs/lci-difftest/actions/runs/51401465279 | #1008 only |
| ni-java | starter Maven, Gradle, .NET | https://github.com/sankalphs/lci-difftest/actions/runs/51396268393 https://github.com/sankalphs/lci-difftest/actions/runs/51396268452 https://github.com/sankalphs/lci-difftest/actions/runs/51396268286 | equal except matcher columns |
| ni-min-cacheout | minimal | https://github.com/sankalphs/lci-difftest/actions/runs/51398784313 | ni3 (run lci twice) |
| ni-min-callname | minimal | https://github.com/sankalphs/lci-difftest/actions/runs/51398191757 | ni2 |
| ni-min-compenvif | minimal | https://github.com/sankalphs/lci-difftest/actions/runs/51400044783 | ni4 |
| ni-min-comppostenv | minimal | https://github.com/sankalphs/lci-difftest/actions/runs/51400054087 | ni5 |
| ni-min-dockpost | minimal | https://github.com/sankalphs/lci-difftest/actions/runs/51396956220 | ni1 |
| ni-node | starter Node matrix, npm publish (publish off) | https://github.com/sankalphs/lci-difftest/actions/runs/51395260366 https://github.com/sankalphs/lci-difftest/actions/runs/51395260430 | equal; eslint exit code differs (host has eslint) |
| ni-pages | static Pages without deploy | https://github.com/sankalphs/lci-difftest/actions/runs/51398206851 | equal |
| ni-php | starter PHP, Ruby, manual workflow | https://github.com/sankalphs/lci-difftest/actions/runs/51396258885 https://github.com/sankalphs/lci-difftest/actions/runs/51396258736 https://github.com/sankalphs/lci-difftest/actions/runs/51396259085 | equal |
| ni-py | starter Python app, package, publish (publish off) | https://github.com/sankalphs/lci-difftest/actions/runs/51395251765 https://github.com/sankalphs/lci-difftest/actions/runs/51395251731 https://github.com/sankalphs/lci-difftest/actions/runs/51395251682 | equal |
| ni-readme | README examples of the official actions | https://github.com/sankalphs/lci-difftest/actions/runs/51397689453 https://github.com/sankalphs/lci-difftest/actions/runs/51397689611 | equal |
| ni-rust | starter Rust | https://github.com/sankalphs/lci-difftest/actions/runs/51395277589 | equal |
| ni-tmpl | javascript-action template (check-dist, ci) | https://github.com/sankalphs/lci-difftest/actions/runs/51397678587 https://github.com/sankalphs/lci-difftest/actions/runs/51397678560 | equal |

All fixtures were compared in the shared mode with `--no-cache`. These were also run twice in the shared mode with the leg cache, twice with `--isolate`, and with `--isolate --parallel 2`: ni-py, ni-node, ni-go, ni-rust, ni-cmake, ni-docker, ni-php, ni-java, ni-tmpl, ni-readme, ni-pages, ni-docs, ni-call4, ni-call5, ni-call10, ni-comp1, ni-comp2, ni-dyn2, ni-innerload, ni-cf3, ni-cf4, ni-fuzz1, ni-fuzz3, ni-fuzz6, ni-fuzzc1 (ni-cancel sets its own `--parallel`). New differences: ni3 only. #1028 shows on the second isolated run of the container fixtures (ni-comp2, ni-fuzzc1). The second shared run keeps files of the first run (design). ni-debug and the other random fixtures: harness run only.

## Not verified

- GitHub reruns and debug logging (`ACTIONS_STEP_DEBUG`) on GitHub: not allowed or not possible from here; only the lci side was read.
- Call depth above 10 levels, and permission or secret errors at start-up of deep calls.
- Steps that need a host the proxy refuses.

## Filing (orchestrator)
- ni1-ni5 are #1129-#1133, comment on #908. All repeated on e0abca6 and 5b2d0a9. ni2: on 5b2d0a9 only the names of `release` and `nested` can be compared, the run-time matrix call fails there.
