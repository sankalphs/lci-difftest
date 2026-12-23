# PQ: background steps, the open points of round PB, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. `findings/pq_write.py` writes this file, `issues-pq.json` and
`pq_c<N>.md`. Causes on the GitHub side come from the source of actions/runner (`BackgroundStepCoordinator`, `StepsRunner`, `ExecutionContext`).

## 1. `continue-on-error:` of a background step that reads the step's own outputs or GITHUB_ENV writes: GitHub does not see them and fails the job; lci tolerates the failure (false green)

- Key pq1. OS: linux.
- Duplicate check: none found. #628 (closed) is the foreground rule, pn2 is about `inputs` of a composite action.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-coe`):

```yaml
name: pq-min-coe
on: push
jobs:
  output:
    runs-on: ubuntu-latest
    steps:
      - id: lint
        background: true
        continue-on-error: ${{ steps.lint.outputs.soft == 'true' }}
        run: |
          echo "soft=true" >> "$GITHUB_OUTPUT"
          exit 1
      - wait: lint
      - run: echo "DIFF::next=ran"
      - if: always()
        run: echo "DIFF::lint=${{ steps.lint.outcome }}/${{ steps.lint.conclusion }} [${{ steps.lint.outputs.soft }}]"
  env:
    runs-on: ubuntu-latest
    steps:
      - id: lint
        background: true
        continue-on-error: ${{ env.SOFT == 'true' }}
        run: |
          echo "SOFT=true" >> "$GITHUB_ENV"
          exit 1
      - wait: lint
      - run: echo "DIFF::next=ran"
  parallel:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - id: lint
            continue-on-error: ${{ steps.lint.outputs.soft == 'true' }}
            run: |
              echo "soft=true" >> "$GITHUB_OUTPUT"
              exit 1
          - {id: ok, run: 'true'}
      - run: echo "DIFF::next=ran"
  foreground:
    runs-on: ubuntu-latest
    steps:
      - id: lint
        continue-on-error: ${{ steps.lint.outputs.soft == 'true' }}
        run: |
          echo "soft=true" >> "$GITHUB_OUTPUT"
          exit 1
      - run: echo "DIFF::next=ran"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51260996761: `output`, `env` and `parallel` are `failure`: the step is `failure/failure`, the wait fails and `next` does not run. `foreground` (control) is `success`.

**Actual (lci):** all four jobs are `success`, the step is `failure/success` and `next=ran`. Three of three runs.

**Likely cause:** `internal/runner/step.go:step` evaluates `continue-on-error` with the outputs and env writes of the step itself (#628), also for a step that runs in the background. On GitHub the outputs and env of a background step are deferred until a wait, and `continue-on-error` is evaluated before that, when the step ends. The rule of #628 is right for foreground steps only.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-coe   # pushes fx/pq-min-coe, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-coe https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-coe
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 2. `cancel:` of a background composite action: GitHub does not stop its inner step (a server stays up, the later inner steps can still run and the action can end `success`); lci stops it at once

- Key pq2. OS: linux.
- Duplicate check: none found. #871 is about a `run:` step whose child ignores the signal, #866 about the env and outputs of a background composite action.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-cancelcomp`):

```yaml
name: pq-min-cancelcomp
on: push
jobs:
  server:
    strategy: {fail-fast: false, matrix: {port: [18801, 18802, 18803]}}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: srv, background: true, uses: ./serve, with: {port: "${{ matrix.port }}"}}
      - run: for i in $(seq 100); do curl -s -o /dev/null http://127.0.0.1:${{ matrix.port }}/ && break; sleep 0.2; done
      - cancel: srv
      - run: |
          echo "DIFF::outcome=${{ steps.srv.outcome }}"
          curl -s -o /dev/null http://127.0.0.1:${{ matrix.port }}/ && echo "DIFF::server=up" || echo "DIFF::server=down"
          echo "DIFF::cleanup=$(cat "$RUNNER_TEMP/cleanup" 2>/dev/null || echo not-run)"
  short:                       # the inner step ends in the 7.5 s after the cancel
    strategy: {fail-fast: false, matrix: {n: [1, 2, 3]}}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: w, background: true, uses: ./work}
      - run: for i in $(seq 100); do [ -f "$RUNNER_TEMP/started" ] && break; sleep 0.2; done
      - cancel: w
      - run: echo "DIFF::w=${{ steps.w.outcome }} second=$(cat "$RUNNER_TEMP/second" 2>/dev/null || echo not-run)"
  run_step:                    # control: the same server as a run step
    runs-on: ubuntu-latest
    steps:
      - {id: srv, background: true, run: 'exec python3 -m http.server 18809 --bind 127.0.0.1 > "$RUNNER_TEMP/server.log" 2>&1'}
      - run: for i in $(seq 100); do curl -s -o /dev/null http://127.0.0.1:18809/ && break; sleep 0.2; done
      - cancel: srv
      - run: |
          echo "DIFF::outcome=${{ steps.srv.outcome }}"
          curl -s -o /dev/null http://127.0.0.1:18809/ && echo "DIFF::server=up" || echo "DIFF::server=down"
# serve/action.yml: composite; `exec python3 -m http.server`, then an `if: always()` step that writes "$RUNNER_TEMP/cleanup"
# work/action.yml: composite; `echo x > "$RUNNER_TEMP/started"; sleep 4`, then a step that writes "$RUNNER_TEMP/second"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51261009764

| job | GitHub (3 of 3 legs) | lci |
|---|---|---|
| `server` | `outcome=cancelled server=up` | `outcome=cancelled server=down` |
| `short` | `w=success second=ran` | `w=cancelled second=not-run` |
| `run_step` (control, 1 leg) | `outcome=cancelled server=down` | equal |

**Actual (lci):** see the table; three of three runs. The jobs are green on both sides, but a step that starts a new server on the same port, or that reads what the action writes, gets another result.

**Likely cause:** `internal/runner/background.go:control` stops the context of the whole composite step, so the running inner step gets SIGINT. On GitHub the cancel reaches only the token of the composite step; each inner step has its own token, which is linked to the job only. The cancel step waits 7.5 s for the action. If the action ends in that time, it keeps its own result (`short`); if not, it is marked `cancelled` while its inner step goes on.

With a longer first inner step (`pq-sem2`, job `c_cancelcomp`, 2 of 2 legs) the inner step still runs after the cancel step on GitHub, and later the next inner step and the `if: always()` inner step run too. In lci none of them runs, not even the `if: always()` one.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-cancelcomp   # pushes fx/pq-min-cancelcomp, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-cancelcomp https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-cancelcomp
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 3. `cancel:` of a background step that still waits for one of the 10 slots: on GitHub the cancel step is `cancelled`, the step has no outcome and is `success` after `wait-all:`; lci gives `cancelled`

- Key pq3. OS: linux.
- Duplicate check: none found. #870 is about the order in which the slots are given, #959 about a step that must be skipped.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-queued2`):

```yaml
name: pq-min-queued2
on: push
jobs:
  cancel_step:
    strategy: {fail-fast: false, matrix: {n: [1, 2, 3]}}
    runs-on: ubuntu-latest
    steps:
      - {id: s1, background: true, run: 'exec sleep 20'}     # ... and the same for s2 to s10
      - run: sleep 2                 # the ten steps hold all slots
      - {id: extra, background: true, run: 'echo "DIFF::extra=started"'}      # waits for a free slot
      - run: sleep 1
      - {name: stop extra, cancel: extra}
      - run: echo "DIFF::after_cancel=[${{ steps.extra.outcome }}]"
      - wait-all:
      - run: echo "DIFF::after_wait_all=[${{ steps.extra.outcome }}]"
      - if: steps.extra.outcome == 'success'
        run: echo "DIFF::if_success=ran"
      - if: steps.extra.outcome == 'cancelled'
        run: echo "DIFF::if_cancelled=ran"
  job_timeout:
    timeout-minutes: 1
    runs-on: ubuntu-latest
    steps:
      - {id: s1, background: true, run: 'exec sleep 90'}     # ... and the same for s2 to s10
      - run: sleep 2                 # the ten steps hold all slots
      - {id: extra, background: true, run: 'echo "DIFF::extra=started"'}
      - wait-all:
      - if: always()
        run: echo "DIFF::extra_outcome=[${{ steps.extra.outcome }}] s1=[${{ steps.s1.outcome }}]"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51262671283, 3 of 3 legs of `cancel_step`: `after_cancel=[]`, `after_wait_all=[success]`, `if_success=ran`; `extra` never starts (conclusion null in the API) and the step `stop extra` is `cancelled`. The job is `success`. `job_timeout`: `extra_outcome=[]`.

**Actual (lci):** `after_cancel=[cancelled]`, `after_wait_all=[cancelled]`, `if_cancelled=ran`, and `stop extra` is `success`. Three of three runs. `job_timeout`: `extra_outcome=[skipped]`.

**Likely cause:** `internal/runner/background.go:startBackground` (`case <-ctx.Done()`) gives the step the result `cancelled`. On GitHub the wait for a slot is outside the code that sets the result, so the step ends without one: the cancel step itself ends as cancelled, and the next wait takes the missing result as success.

The GitHub behavior looks like a defect of the runner, but a later `if: steps.extra.outcome == 'success'` runs there for a step that never started. The same in `pq-sem4` (https://github.com/sankalphs/lci-difftest/actions/runs/51261729993, job `g_queued`, 3 of 3 legs; in `h_queuedtmo` the queued steps are `success` after a second wait, `skipped` in lci).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-queued2   # pushes fx/pq-min-queued2, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-queued2 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-queued2
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 4. A background step that writes `http_proxy` and `HTTP_PROXY` to GITHUB_ENV: GitHub keeps one variable (first name, last value); lci keeps both

- Key pq4. OS: linux.
- Duplicate check: none found.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-envcase`):

```yaml
name: pq-min-envcase
on: push
jobs:
  background:
    runs-on: ubuntu-latest
    steps:
      - id: proxy
        background: true
        run: |
          echo "http_proxy=http://lower.invalid" >> "$GITHUB_ENV"
          echo "HTTP_PROXY=http://upper.invalid" >> "$GITHUB_ENV"
          echo "::notice::done"
      - wait: proxy
      - run: |
          echo "DIFF::lower=[$http_proxy]"
          echo "DIFF::upper=[$HTTP_PROXY]"
  two_steps:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'echo "no_proxy=a" >> "$GITHUB_ENV"'}
      - {id: b, background: true, run: 'echo "NO_PROXY=b" >> "$GITHUB_ENV"'}
      - wait: [a, b]
      - run: echo "DIFF::two=[$no_proxy] [$NO_PROXY]"
  foreground:
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "http_proxy=http://lower.invalid" >> "$GITHUB_ENV"
          echo "HTTP_PROXY=http://upper.invalid" >> "$GITHUB_ENV"
      - run: |
          echo "DIFF::lower=[$http_proxy]"
          echo "DIFF::upper=[$HTTP_PROXY]"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51261003269: `background` gives `lower=[http://upper.invalid] upper=[]`. `two_steps` gives `two=[a] [b]` and `foreground` gives both values, as in lci.

**Actual (lci):** `background` gives `lower=[http://lower.invalid] upper=[http://upper.invalid]`. Three of three runs.

**Likely cause:** `internal/runner/background.go:mergeBackground` replays `cp.envWrites` with names in their exact case. GitHub stores the deferred env of a background step in a dictionary that ignores case, also on Linux, so two names that differ only in case are one entry until the wait. It is per step: names of two background steps do not meet.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-envcase   # pushes fx/pq-min-envcase, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-envcase https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-envcase
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 5. GITHUB_PATH of a background step: a directory that is already in the list moves every later directory in lci at the wait; GitHub moves only that directory (another tool runs)

- Key pq5. OS: linux.
- Duplicate check: #865 is about the order of several background steps and a second wait; its fix does not cover this. #431 and #124 (closed) are foreground duplicates.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-pathmove`):

```yaml
name: pq-min-pathmove
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: |
          for d in one two three; do
            mkdir -p "$RUNNER_TEMP/$d"
            printf '#!/bin/sh\necho %s\n' $d > "$RUNNER_TEMP/$d/tool"; chmod +x "$RUNNER_TEMP/$d/tool"
          done
          echo "$RUNNER_TEMP/one" >> "$GITHUB_PATH"
          echo "$RUNNER_TEMP/two" >> "$GITHUB_PATH"
      - id: setup                       # adds a directory that is already in the list
        background: true
        run: rm "$RUNNER_TEMP/one/tool"; echo "$RUNNER_TEMP/one" >> "$GITHUB_PATH"
      - run: echo "$RUNNER_TEMP/three" >> "$GITHUB_PATH"
      - run: echo "DIFF::before=$(tool)"
      - wait: setup
      - run: |
          echo "DIFF::after=$(tool)"
          echo "DIFF::order=$(echo "$PATH" | tr ':' '\n' | grep "^$RUNNER_TEMP/" | xargs -n1 basename | tr '\n' ' ')"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51261738953: `after=three`, `order=one three two`.

**Actual (lci):** `after=two`, `order=one two three`. Three of three runs. Before the wait both give `three`.

**Likely cause:** `internal/runner/background.go:mergeBackground` keeps the common start of the two path lists and adds all following entries of the copy again. When the background step moves `one` to the end of the list, `two` follows the common start as well and is added again, before the directory of the foreground step gets its place. GitHub adds only the paths that the background step wrote. A list of the paths written by the step, as `envWrites` for env, would be enough.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-pathmove   # pushes fx/pq-min-pathmove, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-pathmove https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-pathmove
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 6. (low) Fail-fast cancel with background steps: lci writes `The strategy configuration was canceled ...` once per background step, and `The operation was canceled.` for each cancelled background step; GitHub writes the first once and the second never

- Key pq6. OS: linux.
- Duplicate check: #99 and #694 (closed) are about the foreground annotation.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-ffannot`):

```yaml
name: pq-min-ffannot
on: push
jobs:
  t:
    strategy: {matrix: {k: [fails, servers]}}
    runs-on: ubuntu-latest
    steps:
      - if: matrix.k == 'fails'
        run: sleep 15; exit 1
      - {id: a, background: true, run: 'exec sleep 101'}
      - {id: b, background: true, run: 'exec sleep 102'}
      - {id: c, background: true, run: 'exec sleep 103'}
      - wait: [a, b, c]
  foreground:                  # control
    strategy: {matrix: {k: [fails, sleeps]}}
    runs-on: ubuntu-latest
    steps:
      - if: matrix.k == 'fails'
        run: sleep 15; exit 1
      - run: exec sleep 104
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51261014245: leg `t (servers)` has one annotation: `The strategy configuration was canceled because "t.fails" failed`. The control `foreground (sleeps)` has this one and `The operation was canceled.`

**Actual (lci):** `t (servers)` has six annotations: each text three times, once per background step. `foreground` is equal to GitHub. Three of three runs. With five background steps it is five times (`pq-cancel`, job `ff_full`).

**Likely cause:** `internal/runner/leg.go:failFastCanceled` tests `lr.failFastNoted`, but each background step has its own copy of it (`background.go:forBackground`), and the merge comes too late. `internal/runner/output.go:canceled` writes the second text also for background `run:` and node steps; GitHub does this only for foreground steps and for the inner step of a composite action. The second text is also too much after a job timeout and after a cancel by a concurrency group (`pq-cancel`, https://github.com/sankalphs/lci-difftest/actions/runs/51259304243).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-ffannot   # pushes fx/pq-min-ffannot, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-ffannot https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-ffannot
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 7. (low) A background step whose annotation message is cut inside a surrogate pair does not fail the job in lci; GitHub fails it, as for a foreground step (false green)

- Key pq7. OS: linux.
- Duplicate check: #712 (closed) is the foreground case. ph has other open points of the same rule (outputs, 50th annotation), not this one.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-surrogate`):

```yaml
name: pq-min-surrogate
on: push
jobs:
  background:
    runs-on: ubuntu-latest
    steps:
      - {id: b, background: true, shell: python, run: 'print("::warning::" + "a" * 4095 + chr(0x1F600) + "b")'}
      - wait: b
      - run: echo "DIFF::next=ran"
  foreground:
    runs-on: ubuntu-latest
    steps:
      - {shell: python, run: 'print("::warning::" + "a" * 4095 + chr(0x1F600) + "b")'}
      - run: echo "DIFF::next=ran"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51261744479: both jobs are `failure`.

**Actual (lci):** `background` is `success`, `foreground` is `failure`. Three of three runs.

**Likely cause:** `internal/runner/annotation.go:annotated` sets `loneSurrogate` in the result of the leg copy that the background step has; `internal/runner/background.go:mergeBackground` merges `annKept`, `annOmitted` and `noCache` of the copy, but not `loneSurrogate`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-surrogate   # pushes fx/pq-min-surrogate, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-surrogate https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-surrogate
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## 8. (low) The limit of 50 annotations per job does not hold for background steps that run at the same time: lci keeps up to 10 for each of them

- Key pq8. OS: linux.
- Duplicate check: #203 (closed) added the limit.

Background steps (#701, ADR 0196). Minimal workflow (fixture `pq-min-anncap`):

```yaml
name: pq-min-anncap
on: push
jobs:
  background:
    runs-on: ubuntu-latest
    steps:
      - {id: b1, background: true, run: 'for i in $(seq 10); do echo "::notice::b1-$i"; done'}
      - {id: b2, background: true, run: 'for i in $(seq 10); do echo "::notice::b2-$i"; done'}
      - {id: b3, background: true, run: 'for i in $(seq 10); do echo "::notice::b3-$i"; done'}
      - {id: b4, background: true, run: 'for i in $(seq 10); do echo "::notice::b4-$i"; done'}
      - {id: b5, background: true, run: 'for i in $(seq 10); do echo "::notice::b5-$i"; done'}
      - {id: b6, background: true, run: 'for i in $(seq 10); do echo "::notice::b6-$i"; done'}
      - {id: b7, background: true, run: 'for i in $(seq 10); do echo "::notice::b7-$i"; done'}
      - wait-all:
  foreground:                  # control
    runs-on: ubuntu-latest
    steps:
      - {id: b1, run: 'for i in $(seq 10); do echo "::notice::b1-$i"; done'}
      - {id: b2, run: 'for i in $(seq 10); do echo "::notice::b2-$i"; done'}
      - {id: b3, run: 'for i in $(seq 10); do echo "::notice::b3-$i"; done'}
      - {id: b4, run: 'for i in $(seq 10); do echo "::notice::b4-$i"; done'}
      - {id: b5, run: 'for i in $(seq 10); do echo "::notice::b5-$i"; done'}
      - {id: b6, run: 'for i in $(seq 10); do echo "::notice::b6-$i"; done'}
      - {id: b7, run: 'for i in $(seq 10); do echo "::notice::b7-$i"; done'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51262430036: 50 annotations in `background` and 50 in `foreground` (check run annotations API).

**Actual (lci):** `background` has 70 annotations in `result.json`, `foreground` has 50. The same in `pq-sem5` (73 lines written by 8 steps: 72 in lci, 50 on GitHub).

**Likely cause:** `internal/runner/annotation.go` counts with `lr.res.annKept`; each background step starts with a copy of the counter (`background.go:forBackground`), and the counters are added only at the wait.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pq-min-anncap   # pushes fx/pq-min-anncap, runs lci, compares
# or by hand
git clone -q -b fx/pq-min-anncap https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pq-min-anncap
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.

## Fixtures

| fixture | purpose | linux | GitHub runs |
|---|---|---|---|
| `pq-cancel` | cancel by fail-fast, job timeout and concurrency with server, trap, node, composite, failed and done background steps; job outputs | comment on #868, pq6 | 51259304243 |
| `pq-sem2` | matchers, env case, more than 10 steps, posts, cancel of node and composite actions, bad file commands, shells, timeouts | pq2, pq4, comment on #872 | 51259415593 |
| `pq-sem3` | PATH order, masks, stop-commands, `__run_N`, `steps.*` order, remote node action with pre and post, surrogate | pq2, pq5, pq7 | 51260778781 |
| `pq-sem4` | composite context while two composites run, same action three times in `parallel:`, call outputs and masks, killed server, daemon, queued steps | pq3; daemon that holds the output: known, #871/#944 | 51261729993 |
| `pq-sem5` | annotation limit, two uploads of one artifact name, two saves of one cache key, multi-line env, PATH in GITHUB_ENV | pq8 | 51262135738 |
| `pq-sem6` | timeout texts | comment on #872 | 51263135040 |
| `pq-real2` | python and node servers, called matrix workflow, readiness composite, planted test bug, artifacts and cache in the background; `--isolate --parallel 4` | equal; leg names of a called matrix: known, pg1 | 51259750602 |
| `pq-real3` | `parallel:` checkout, setup-node, setup-python, then `npm ci` and venv in parallel; `--isolate --parallel 2` | equal | 51260786121 |
| `pq-min-coe` | pq1 | differs | 51260996761 |
| `pq-min-cancelcomp` | pq2 | differs | 51261009764 |
| `pq-min-queued2` | pq3 | differs | 51262671283 |
| `pq-min-envcase` | pq4 | differs | 51261003269 |
| `pq-min-pathmove` | pq5 | differs | 51261738953 |
| `pq-min-ffannot` | pq6 | differs | 51261014245 |
| `pq-min-surrogate` | pq7 | differs | 51261744479 |
| `pq-min-anncap` | pq8 | differs | 51262430036 |

## Comment candidates

- #868 (`pq_c868.md`): the same after a fail-fast cancel and a concurrency cancel.
- #872 (`pq_c872.md`): two more timeout texts.

## Checked, equal to GitHub

- Cancel by fail-fast, job timeout and concurrency: states, outputs and env of the background steps, traps, node posts, processes gone, `needs` of the next job.
- File commands: outputs, env and path of queued, failed and timed-out steps, multi-line env, `PATH=` in GITHUB_ENV together with GITHUB_PATH, foreground and background writes of one name, bad lines, NODE_OPTIONS.
- Problem matchers added or removed while other steps run, stop-commands, masks, 10 notices per step, `GITHUB_ACTION` numbers, order of `steps.*`.
- Composites: `github.action_path`, inputs, inner step ids and outputs while two composites or three uses of one action run at the same time.
- Node actions with pre, main and post in the background, `cancel:` of a node action with a SIGINT handler, posts with `success()`/`failure()`.
- Shells (python, sh, perl, unknown), `defaults.run.working-directory`, a background server killed by TERM, KILL or INT, a daemon with redirected output, job `continue-on-error`.
- Two uploads of one artifact name (one fails), two saves of one cache key.

## lci only (compared with a fresh lci run that itself matches GitHub)

- Leg cache and `task_cache`: a hit gives the outputs, annotations and `needs` values of a leg with background, cancelled and tolerated steps; a leg with a background cache or upload step is not cached.
- `--failed` runs a job again that failed at its implicit wait. `--isolate` gives the same results. `lci logs` and `lci trace` have the right numbers, times and logs.
- `reuse: [npm-ci]` with `npm ci` in the background: reused in the second run, run again after `node_modules` was removed.
- Ctrl-C during background steps, one of which ignores INT and TERM: exit 130 after 10 s, no process left, all steps `cancelled:interrupted`.
- 3 legs with 60 steps each, `--parallel 3`, six runs: no crash, no lost env, path or output.

## Not verified

- Implicit wait during a fail-fast cancel: in `pq-cancel` `ff_impl` the sibling was already done, so nothing was cancelled. PB has the job timeout.
- Order of the step summaries (GitHub does not give them out), a cancel by a user, `lci watch`.
- pq2: what a cancel of a composite does when its inner step is a node action.
- Nothing was tested on Windows or WSL.

## Auxiliary branches to delete

`fx/pq-lib` (remote action of `pq-sem3`), `fx/pq-sem1` (YAML error of mine, now `pq-sem2`), `fx/pq-real` (steps without id, lci stops with #859; now
`pq-real2`), `fx/pq-min-queued` (`extra` could take a slot in lci, #870; now `pq-min-queued2`). Remote deletes are refused on this host.

## Filing (orchestrator)
- pq1-pq8 filed (pq3 as low: it looks like a defect of the GitHub runner). pq3 and pq6 need `--parallel 4` by hand. Comments on #868 and #872.
