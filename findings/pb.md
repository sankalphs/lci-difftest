# PB: background steps (`background`, `wait`, `wait-all`, `cancel`, `parallel`), lci main e0abca6

Linux only (Ubuntu 24.04 host). First sweep of ADR 0196. Expected values are measured on GitHub; the public source of actions/runner
(`BackgroundStepCoordinator.cs`, `StepsRunner.cs`) was read to choose cases and explains most of them.
Tools: `findings/pb_gen.py` (109 one-file-per-form cases, GitHub against `lci plan`), `findings/pb_show.py <fixture>` (side by side),
`findings/pb_write.py` (writes this file and issues-pb.json).

## 1. lci crashes (nil pointer panic) at `wait-all:` or the end of a `parallel:` group when a background step without an `id:` still runs

- Key pb1. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  parallel:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - run: sleep 1; echo "DIFF::a=ran"
          - run: sleep 1; echo "DIFF::b=ran"
      - run: echo "DIFF::after=ran"
# second file: `- background: true` / `run: sleep 2` (no id), then `- wait-all:`
```

**Expected (GitHub):** both workflows are green: https://github.com/sankalphs/lci-difftest/actions/runs/51239773584 and https://github.com/sankalphs/lci-difftest/actions/runs/51239773626.

**Actual (lci):** the whole lci process dies with exit code 2 and an empty stdout (no JSON, no result of the other jobs and workflows of the run):

```
panic: runtime error: invalid memory address or nil pointer dereference
[signal SIGSEGV: segmentation violation code=0x1 addr=0x18 pc=0x941762]
github.com/sankalphs/lci/internal/runner.bgName(...)
        internal/runner/background.go:210
github.com/sankalphs/lci/internal/runner.(*run).control(...)
        internal/runner/background.go:241
github.com/sankalphs/lci/internal/runner.(*run).runLeg(...)
        internal/runner/leg.go:385
```

Four of four runs of this fixture crashed. This is the form of the `parallel:` example in GitHub's docs (named steps without ids).

**Likely cause:** `internal/runner/background.go:control` prints `Wait for background step <name>` before `mergeBackground`; for a step without id `bgName` reads `b.sr.Name`, and `b.sr` is nil until the step has ended. A step that already ended does not crash, so a test with quick steps can pass. `b.lr.res`/`b.ps` or the slot result has the name.

With an `id:` on every background step the same workflows run (pb-sem4).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-noid   # pushes fx/pb-min-noid, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-noid https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-noid
lci run --json --os-policy strict --no-cache
```

## 2. Background steps: lci accepts `continue-on-error:` on a `wait:`, `wait-all:` or `cancel:` step, `parallel: []` and `wait: []`; GitHub refuses each file (false green)

- Key pb2. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: echo a}
      - {wait: a, continue-on-error: true}
      - run: echo "DIFF::ran=yes"
# one file per form; instead of the wait step: {wait-all: true, continue-on-error: true},
# {cancel: a, continue-on-error: true}, `parallel: []`, `wait: []`; control: `wait: a`
```

**Expected (GitHub):** each file fails on the push with 0 jobs; the control file runs:

| step | GitHub run |
|---|---|
| `wait: a` + `continue-on-error: true` | https://github.com/sankalphs/lci-difftest/actions/runs/51241073538 (`failure`, 0 jobs) |
| `wait-all: true` + `continue-on-error: true` | https://github.com/sankalphs/lci-difftest/actions/runs/51241070369 (`failure`, 0 jobs) |
| `cancel: a` + `continue-on-error: true` | https://github.com/sankalphs/lci-difftest/actions/runs/51241071997 (`failure`, 0 jobs) |
| `parallel: []` | https://github.com/sankalphs/lci-difftest/actions/runs/51241068541 (`failure`, 0 jobs) |
| `wait: []` | https://github.com/sankalphs/lci-difftest/actions/runs/51241075622 (`startup_failure`, 0 jobs) |
| control `wait: a` | https://github.com/sankalphs/lci-difftest/actions/runs/51241075673 (`success`) |

The same for `continue-on-error: false` (https://github.com/sankalphs/lci-difftest/actions/runs/51239577944) and `continue-on-error: ${{ true }}` (https://github.com/sankalphs/lci-difftest/actions/runs/51238961115, bare `wait-all:` https://github.com/sankalphs/lci-difftest/actions/runs/51239574407).

**Actual (lci):** `lci plan` and `lci run` accept all six files and every job is green.

**Likely cause:** `internal/act/schema/workflow_schema.json`: `wait-step`, `wait-all-step` and `cancel-step` list `continue-on-error` (copied from actions/languageservices, which does not match the server here); `parallel-steps` has no non-empty rule. `internal/workflow/steps.go` `parallel` returns nil for an empty group and `control` accepts an empty target list. ADR 0196 ("`continue-on-error` of the wait step applies") and the docs sentence on `wait-all` + `continue-on-error` do not hold on GitHub.

The runner source agrees: control steps get a constant `ContinueOnError = false` (`JobExtensionRunner.cs`). The annotation text of the refused files was not read (the run page is not reachable from this host; the API gives no annotation for a run without jobs). Wider set of 109 forms: `pb-bad1`, `pb-bad2`, `pb-bad3`, driver `findings/pb_gen.py`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-accept   # pushes fx/pb-min-accept, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-accept https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-accept
lci run --json --os-policy strict --no-cache
```

## 3. Background steps: lci refuses files that GitHub runs: `background:` on a member of a `parallel:` group, and `wait:`/`cancel:` ids in another case or with blanks around them

- Key pb3. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - {id: a, background: true, run: 'sleep 3; echo x > "$RUNNER_TEMP/a"'}
          - {id: b, background: false, run: 'sleep 3; echo x > "$RUNNER_TEMP/b"'}
          - {id: c, run: 'sleep 1; ls "$RUNNER_TEMP"'}
      - run: echo "DIFF::end=${{ steps.a.outcome }} ${{ steps.b.outcome }} ${{ steps.c.outcome }}"
# fixture pb-min-case: background step `id: srv`, then `wait: SRV`, `wait: ' srv '`, `cancel: SRV`
```

**Expected (GitHub):** - `parallel:` members with `background: true` or `false` are accepted and all run at the same time, green: https://github.com/sankalphs/lci-difftest/actions/runs/51241074127 (step c does not see the files of a and b after 1 s). Also https://github.com/sankalphs/lci-difftest/actions/runs/51238995177 and https://github.com/sankalphs/lci-difftest/actions/runs/51238995020.
- `wait: SRV`, `wait: ' srv '`, `wait: [A]`, `cancel: SRV`, `cancel: ' a '` are accepted: https://github.com/sankalphs/lci-difftest/actions/runs/51239779541 (`pb-min-case`), https://github.com/sankalphs/lci-difftest/actions/runs/51239581977, https://github.com/sankalphs/lci-difftest/actions/runs/51239582001.
  The blanks are trimmed (`wait: ' srv '` waits). The other case passes the check but matches no step at run time: `wait: SRV` returns at once (`steps.srv.outcome` is still empty after it) and `cancel: SRV` stops nothing (the 20 s step ends `success`).

**Actual (lci):** `config.workflow_invalid`, exit 2, no job runs:
- `par.yml:8: 'background' is not allowed inside a parallel block. Steps in a parallel block are automatically run as background steps.`
- `case.yml:13: Step references unknown step ID 'SRV'`; the same for `' a '`.

**Likely cause:** `internal/workflow/steps.go`: `add` refuses `background` in a parallel group (rule of the languageservices converter, not of the server); `control` looks the id up in `sc.ids` with its exact text (no trim, case-sensitive). A `wait:` on another case should load; a note that it waits for nothing would help the user.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-parbg   # pushes fx/pb-min-parbg, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-parbg https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-parbg
lci run --json --os-policy strict --no-cache
```

## 4. `steps.<id>` of a `wait:`, `wait-all:` or `cancel:` step is empty on GitHub; lci gives it outcome and conclusion, so `if: steps.w.outcome == ...` decides otherwise

- Key pb4. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'exit 0'}
      - {id: w, wait: a}
      - {id: c, cancel: a}
      - {id: wa, wait-all: true}
      - run: echo "DIFF::w=[${{ steps.w.outcome }}/${{ steps.w.conclusion }}]"
      - if: steps.w.outcome == 'success'
        run: echo "DIFF::if_success=ran"
      - if: steps.w.conclusion != 'success'
        run: echo "DIFF::if_not_success=ran"
```

**Expected (GitHub):** `w=[/]`, `steps.c == null` and `steps.wa == null` are true, `if_success` is skipped, `if_not_success` runs: https://github.com/sankalphs/lci-difftest/actions/runs/51241079863. After a failed wait the outcome is empty too (https://github.com/sankalphs/lci-difftest/actions/runs/51239767080, job `j_double_wait_fail`).

**Actual (lci):** `w=[success/success]`, `if_success` runs, `if_not_success` is skipped. After a failed wait lci gives `failure`.

**Likely cause:** `internal/runner/leg.go` (step loop): after `r.control` the result is stored with `lr.ctx.Steps[ps.ID] = stepContext(...)` as for a normal step. GitHub keeps no steps context entry for a control step.

Effect: a report step such as `if: steps.w.outcome == 'failure'` works in lci and never runs on GitHub.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-ctlid   # pushes fx/pb-min-ctlid, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-ctlid https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-ctlid
lci run --json --os-policy strict --no-cache
```

## 5. A skipped background step (`if:` false, also in a `parallel:` group) has no `steps.<id>` entry on GitHub, also after its wait; lci gives outcome `skipped`

- Key pb5. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: fg, if: false, run: echo no}
      - {id: bg, if: false, background: true, run: echo no}
      - wait: bg
      - run: echo "DIFF::o=fg[${{ steps.fg.outcome }}] bg[${{ steps.bg.outcome }}] null=${{ steps.bg == null }}"
      - if: steps.bg.outcome == 'skipped'
        run: echo "DIFF::fallback=ran"
      - if: steps.bg.conclusion != 'skipped'
        run: echo "DIFF::use_result=ran"
```

**Expected (GitHub):** `fg[skipped] bg[] null=true`; `fallback` is skipped, `use_result` runs: https://github.com/sankalphs/lci-difftest/actions/runs/51241085873. Job `par` of the same run: a skipped member of a `parallel:` group gives `[]`.

**Actual (lci):** `fg[skipped] bg[skipped] null=false`; `fallback` runs, `use_result` is skipped; `par` gives `[skipped]`.

**Likely cause:** `internal/runner/background.go:mergeBackground` stores `stepContext` for every result. On GitHub a step that is skipped is completed before it reaches the background coordinator, and its deferred outcome is never written to the steps context. The same holds for a background step that is skipped after an earlier failure.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-skipped   # pushes fx/pb-min-skipped, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-skipped https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-skipped
lci run --json --os-policy strict --no-cache
```

## 6. Wait after `cancel:`: a `wait:` that includes a cancelled step ends `cancelled` and the job goes on even when another awaited step failed; `wait-all:` ignores a step that a `cancel:` already took. lci fails the wait and skips the next steps

- Key pb6. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  cancelled_and_failed:
    runs-on: ubuntu-latest
    steps:
      - {id: srv, background: true, run: 'exec sleep 60'}
      - {id: bad, background: true, run: exit 4}
      - run: sleep 2
      - cancel: srv
      - wait: [srv, bad]
      - run: echo "DIFF::next=ran ${{ job.status }}"
  waitall_after_cancel_of_failed:
    runs-on: ubuntu-latest
    steps:
      - {id: bad, background: true, run: exit 4}
      - run: sleep 2
      - cancel: bad
      - wait-all:
      - run: echo "DIFF::next=ran ${{ job.status }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51241091520
- `cancelled_and_failed`: the wait step is `cancelled`, the next step runs (`next=ran success`), the job is red at the end.
- `waitall_after_cancel_of_failed`: `wait-all` is `success`, the next step runs (`next=ran success`), the job is red at the end.
- `wait_cancelled` (only the cancelled step): the wait step is `cancelled`, the job is green.

**Actual (lci):** - `cancelled_and_failed`: the wait step is `failure`, the next step is skipped (`skip:previous-failure`).
- `waitall_after_cancel_of_failed`: `wait-all` is `failure`, the next step is skipped.
- `wait_cancelled`: the wait step is `success`.
The job results are the same.

**Likely cause:** `internal/runner/background.go:control`: (1) the result of a wait is failure when any target failed; GitHub merges the results of the targets and `cancelled` wins over `failure` (only `failure` changes the job status); (2) a `cancel:` step does not set `b.waited`, so a later `wait-all:` takes the step again; on GitHub a cancelled or waited step is complete for `wait-all`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-waitcancel   # pushes fx/pb-min-waitcancel, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-waitcancel https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-waitcancel
lci run --json --os-policy strict --no-cache
```

## 7. GITHUB_ENV/GITHUB_PATH of background steps: GitHub merges in the order of the `wait:` list and merges again at a second `wait:`/`cancel:`; lci uses the step order and merges once (another value wins)

- Key pb7. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  wait_order:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'echo "X=a" >> "$GITHUB_ENV"; echo /tmp/pa >> "$GITHUB_PATH"'}
      - {id: b, background: true, run: 'echo "X=b" >> "$GITHUB_ENV"; echo /tmp/pb >> "$GITHUB_PATH"'}
      - wait: [b, a]
      - run: echo "DIFF::x=$X $(echo "$PATH" | cut -f1-2 -d:)"
  second_wait:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'echo "X=a" >> "$GITHUB_ENV"; echo /tmp/pa >> "$GITHUB_PATH"'}
      - wait: a
      - run: echo "X=fg" >> "$GITHUB_ENV"; echo /tmp/pfg >> "$GITHUB_PATH"
      - wait: a
      - run: echo "DIFF::x2=$X $(echo "$PATH" | cut -f1-2 -d:)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51241870186

| job | GitHub | lci |
|---|---|---|
| `wait_order` | `a /tmp/pa:/tmp/pb` | `b /tmp/pb:/tmp/pa` |
| `second_wait` | `a /tmp/pa:/tmp/pfg` | `fg /tmp/pfg:/tmp/pa` |
| `cancel_after_wait` (`wait: a`, X=fg, `cancel: a`) | `a` | `fg` |

**Actual (lci):** see the table; all jobs are green on both sides, the values differ.

**Likely cause:** `internal/runner/background.go:control` walks `lr.bg` (start order), not `s.TargetSteps`; `mergeBackground` returns at once when `b.merged` is set, GitHub writes the deferred env, path and outputs again at each wait or cancel that names the step.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-mergeorder   # pushes fx/pb-min-mergeorder, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-mergeorder https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-mergeorder
lci run --json --os-policy strict --no-cache
```

## 8. Background composite action: GITHUB_ENV, GITHUB_PATH and outputs reach the job at once on GitHub (no wait), and its inner steps see later writes of the job; lci holds both back until the wait

- Key pb8. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: comp, background: true, uses: ./act}   # step 1 writes TOOL_HOME, a path and output v; then waits for a file
      - run: for i in $(seq 60); do [ -f "$RUNNER_TEMP/one" ] && break; sleep 0.5; done; sleep 1
      - run: |
          echo "DIFF::before_wait=env[$TOOL_HOME] path[$(echo "$PATH" | grep -c /tmp/comppath)]"
          echo "FG=yes" >> "$GITHUB_ENV"
      - run: touch "$RUNNER_TEMP/go"; sleep 4      # the last inner step prints $FG
      - run: echo "DIFF::done_before_wait=out[${{ steps.comp.outputs.v }}] outcome[${{ steps.comp.outcome }}]"
      - wait: comp
```

**Expected (GitHub):** `before_wait=env[set] path[1]`, `inner_sees_fg=[yes]`, `done_before_wait=out[comp] outcome[]`: https://github.com/sankalphs/lci-difftest/actions/runs/51241104268.

**Actual (lci):** `before_wait=env[] path[0]`, `inner_sees_fg=[]`, `done_before_wait=out[] outcome[]`. After the wait both sides agree.

**Likely cause:** `internal/runner/background.go:forBackground` gives the composite action a private copy of the leg env, paths and steps. On GitHub only the direct writes of a background step are deferred; the inner steps of a composite action write to the job env and path, and the composite outputs go to the steps context when the action ends. The docs say that these are only available after a wait, so the GitHub behavior may change.

JS actions and `run:` steps in the background are deferred on both sides (pb-sem3, jobs `h3_env_fg`, `o_js_posts`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-composite   # pushes fx/pb-min-composite, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-composite https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-composite
lci run --json --os-policy strict --no-cache
```

## 9. An error before a background step starts (expression error in `env:`, `if:` or `run:`, missing `working-directory`) fails the job at once on GitHub and skips the next steps; lci goes on until the wait

- Key pb9. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  env:
    runs-on: ubuntu-latest
    steps:
      - {id: b, background: true, env: {Q: "${{ fromJSON(github.ref) }}"}, run: echo hi}
      - run: echo "DIFF::next=ran"
      - wait: b
  wdir:
    runs-on: ubuntu-latest
    steps:
      - {id: b, background: true, working-directory: nope, run: echo hi}
      - run: echo "DIFF::next=ran"
      - wait: b
# also jobs `if` (if: fromJSON(github.ref)) and `run` (run: echo ${{ fromJSON(github.ref) }})
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51241110453: in all four jobs the step after the background step is skipped. The wait step is `success` for `env` and `if` (the step never became a background step; `steps.b.outcome` stays empty, https://github.com/sankalphs/lci-difftest/actions/runs/51239767080 jobs `m_env_error`, `m2_if_error`) and `failure` for `run` and `wdir`.

**Actual (lci):** in all four jobs `DIFF::next=ran` (a deploy or publish step would run) and the wait step is `failure`; `steps.b.outcome` is `failure`. The job is red on both sides.

**Likely cause:** `internal/runner/background.go:startBackground` runs all of `r.step` in the goroutine and nothing looks at the result before the wait. GitHub evaluates `if:` and `env:` before it starts the step and reads a result that is there when the start returns. A process that starts and then fails (`exit 3`) does not change the job before the wait on either side.

Job `with` of the fixture is no evidence (its `path:` is not supported by the checkout shim).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-experr   # pushes fx/pb-min-experr, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-experr https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-experr
lci run --json --os-policy strict --no-cache
```

## 10. Job timeout with background steps: GitHub cancels a running background step with `if: always()` and does not start a new one; lci lets both run. The wait step is `cancelled` on GitHub, `success` in lci

- Key pb10. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  running:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - {id: al, background: true, if: always(), run: 'exec sleep 75'}
      - wait: al
      - if: always()
        run: echo "DIFF::al=${{ steps.al.outcome }}"
  after:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - run: exec sleep 100
      - {id: al, background: true, if: always(), run: 'echo "DIFF::cleanup=ran"'}
      - wait: al
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51241115582 (both jobs `cancelled`)
- `running`: the background step is `cancelled` at the timeout, the wait step is `cancelled`, `al=cancelled`.
- `after`: the cleanup step never runs (no log, conclusion null in the API); the wait step is `success`.

**Actual (lci):** both jobs `cancelled:timeout`, but
- `running`: the step runs to its end (75 s), step and wait are `success`, `al=success`;
- `after`: `DIFF::cleanup=ran`.

**Likely cause:** `internal/runner/background.go:startBackground` derives the context of the step from `lr.afterCancel` and `r.step` then applies the foreground rule (an `always()` step survives the cancel). On GitHub a background step is linked to the job token, whatever its `if:` is; only a foreground step is checked again. `control` reports success for a wait that the job timeout interrupts.

Not tested: a cancel by a user or by a concurrency group (same token on GitHub).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-always   # pushes fx/pb-min-always, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-always https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-always
lci run --json --os-policy strict --no-cache
```

## 11. Post steps of background actions run in another order: GitHub uses the reverse start order, lci registers the post when the step is merged

- Key pb11. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: a, name: A, background: true, uses: ./js, with: {name: A, secs: 3}}
      - {id: b, name: B, uses: ./js, with: {name: B, secs: 0}}
      - wait: a
```

**Expected (GitHub):** `Post B`, `Post A` (then `Post Run actions/checkout@v4`), marker `order=BA`: https://github.com/sankalphs/lci-difftest/actions/runs/51241122548. With A and C in the background and B between them: C, B, A (https://github.com/sankalphs/lci-difftest/actions/runs/51239767080, job `o_js_posts`).

**Actual (lci):** `Post A`, `Post B`, marker `order=AB`; the wider case gives C, A, B.

**Likely cause:** `internal/runner/background.go:mergeBackground` appends the posts of the step to `lr.posts` at the wait. GitHub pushes the post of an action before its main script starts (`ActionRunner.RunAsync`). #199 fixed the same rule for foreground steps.

Effect: a post that needs the state of an action started earlier (login/logout, cache save, server stop) sees another order.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-posts   # pushes fx/pb-min-posts, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-posts https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-posts
lci run --json --os-policy strict --no-cache
```

## 12. More than 10 background steps: lci gives the 10 slots in random order, so steps 11-14 can start before steps 1-10; GitHub starts them in step order

- Key pb12. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: s1, background: true, run: sleep 5}      # s1 .. s10 the same
      # ...
      - {id: s11, background: true, run: 'echo -n "11 " >> "$RUNNER_TEMP/order"; sleep 2'}   # s11 .. s14
      - run: sleep 2; echo "DIFF::early=[$(cat "$RUNNER_TEMP/order" 2>/dev/null)]"
      - wait-all:
```

**Expected (GitHub):** `early=[]`: steps 11-14 start when the first ten end: https://github.com/sankalphs/lci-difftest/actions/runs/51241127923. Also https://github.com/sankalphs/lci-difftest/actions/runs/51239767080 (job `p_slots`: step 11 starts 6 s after steps 1-10).

**Actual (lci):** `early=[11 14 12 13 ]`. Start times (s) of steps 1-14 in three more runs: steps 6, 7, 9 at 2.1 and 13 at 5.0; step 10 at 2.1, 11, 13, 14 at 5.0; step 10 at 2.0, 11-13 at 5.0, 14 at 0.0. Each run differs.

**Likely cause:** `internal/runner/background.go:startBackground`: every goroutine sends to `lr.bgSlots` itself, so the Go scheduler decides who gets a slot (the newest goroutine often runs first). Take the slot (or a ticket) in the leg loop, in step order.

Effect: with 11 or more background steps the server that is declared first can wait for a slot while the last step already runs; results change from run to run.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-slots   # pushes fx/pb-min-slots, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-slots https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-slots
lci run --json --os-policy strict --no-cache
```

## 13. (low) `cancel:` of a bash step whose child does not end on SIGINT: after the 7.5 s grace GitHub drops the outputs and env it wrote and goes on while the process still lives; lci waits for its end and keeps them

- Key pb13. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  server:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: srv
        background: true
        run: |
          echo "url=http://127.0.0.1:18791" >> "$GITHUB_OUTPUT"
          echo "SRV=1" >> "$GITHUB_ENV"
          python3 srv.py
      - run: for i in $(seq 50); do [ -f "$RUNNER_TEMP/up" ] && break; sleep 0.2; done
      - cancel: srv
      - run: echo "DIFF::out=[${{ steps.srv.outputs.url }}] env=[$SRV] ${{ steps.srv.outcome }}"
```

**Expected (GitHub):** `out=[] env=[] cancelled`: https://github.com/sankalphs/lci-difftest/actions/runs/51241140448. In `pb-real` a server started this way still answers right after the cancel step (`down={"sum": 0}`): https://github.com/sankalphs/lci-difftest/actions/runs/51241062537.

**Actual (lci):** `out=[http://127.0.0.1:18791] env=[1] cancelled`; the server is down after the cancel step.

**Likely cause:** `internal/runner/background.go:control` waits without a limit for the end of the step (`mergeBackground`) and merges its files. On GitHub the cancel step waits 7.5 s, marks the step cancelled and merges what is there; the file commands are read only when the process has ended (SIGKILL comes later). By the runner source a later `wait:` of the step brings the values (not measured).

Same on both sides: the cancel takes 7.5 s or more, SIGINT and SIGTERM reach only bash (the Python child sees no signal), a `trap ... INT` that exits keeps its outputs and env (pb-sem4, job `a_trap`). A real workflow that needs the port or the files of the server right after `cancel:` is red on GitHub and green in lci.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-cancelsig   # pushes fx/pb-min-cancelsig, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-cancelsig https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-cancelsig
lci run --json --os-policy strict --no-cache
```

## 14. (low) Step names of background control steps: `Parallel group` (lci `Wait for parallel steps`), no expression evaluation in the name of a wait step, no `Wait for all background steps` step, another timeout message

- Key pb14. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.
- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - {id: p, run: echo p}
      - name: join ${{ github.event_name }}
        wait: p
      - {id: t, background: true, run: echo tail}
```

**Expected (GitHub):** step list of https://github.com/sankalphs/lci-difftest/actions/runs/51241134167: `Run echo p`, `Parallel group`, `format('join {0}', github.event_name)`, `Run echo tail`, `Wait for all background steps`. The last step is added when a background step has no wait, wait-all or cancel; it is red when such a step failed (https://github.com/sankalphs/lci-difftest/actions/runs/51239767080, job `l_implicit_fail`).
Annotation of a background step that times out: `The background step 'Run sleep 200' has timed out after 1 minutes.` (same run, job `g_timeout`).

**Actual (lci):** `Run echo p`, `Wait for parallel steps`, `join push`, `Run echo tail`; no step for the implicit wait (a job that fails there has no red wait step); annotation `The action 'Run sleep 200' has timed out after 1 minutes.`

**Likely cause:** `internal/workflow/types.go` `ParallelWaitName`; `internal/runner/background.go:waitAllBackground` writes no step result; `internal/runner/annotation.go`/`step.go` for the timeout text. Display only.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pb-min-names   # pushes fx/pb-min-names, runs lci, compares
# or by hand
git clone -q -b fx/pb-min-names https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pb-min-names
lci run --json --os-policy strict --no-cache
```

## Fixtures

| fixture | linux |
|---|---|
| pb-sem1 | GitHub refuses the file (`continue-on-error` on wait steps, pb2); lci crashes (pb1) |
| pb-sem2 | GitHub ran 18 jobs; lci crashes (pb1) |
| pb-sem3 (22 jobs, pb-sem1 without the refused jobs, ids added) | diffs pb4-pb9, pb11, pb12 |
| pb-sem4 (18 jobs, pb-sem2 with ids) | diffs pb4, pb5, pb10, pb13, pb14 |
| pb-real (Python server in background + Node test, Go build/vet/test in parallel, setup-node + setup-go in parallel) | planted failures match; diff pb13 (server still up after cancel) |
| pb-bad1, pb-bad2, pb-bad3 (109 files) | 93 match, 16 differ: pb2 (9 files), pb3 (7 files) |
| pb-min-noid | pb1 |
| pb-min-accept | pb2 |
| pb-min-parbg, pb-min-case | pb3 |
| pb-min-ctlid | pb4 |
| pb-min-skipped | pb5 |
| pb-min-waitcancel | pb6 |
| pb-min-mergeorder | pb7 |
| pb-min-composite | pb8 |
| pb-min-experr | pb9 |
| pb-min-always | pb10 |
| pb-min-posts | pb11 |
| pb-min-slots | pb12 |
| pb-min-cancelsig | pb13 |
| pb-min-names | pb14 |

## Checked and matching

- Outcome/conclusion after the wait: failed `failure/failure`; `continue-on-error: true` `failure/success`, wait green; step `timeout-minutes`
  `failure/failure`, wait red; cancelled `cancelled/cancelled`, also with `continue-on-error: true`, job green.
- Before the wait `steps.<id>` is empty and `job.status` is `success` after a background failure; `success()` steps run, `failure()` steps do not.
- `cancel:` of a finished, skipped, waited or non-background step, `wait:` of a non-background step, `wait-all:` without background steps: green.
- Second `wait:` of a failed step fails again; `wait-all:` after it is green. A failed step that no wait takes fails the job at its end; job
  outputs read outputs and outcome of such a step, also through a reusable workflow.
- A background step does not see later GITHUB_ENV writes of the job; its own writes win over earlier foreground writes at the wait.
- `add-mask` and `stop-commands` in a background step (mask applies to the foreground at once, stop-commands does not).
- `parallel:`: all members finish when one fails, next step skipped, `if: always()` member runs after a failure, `continue-on-error` and `if:` on
  members, matrix values, `uses:` members (setup-node and setup-go both add to PATH), more than 10 members, ids usable by a later wait/cancel.
- `background`, `parallel` and `wait-all` inside a composite action fail the action step on both sides.
- `cancel:` with `trap ... INT`: SIGINT first, outputs and env kept; a step that ignores SIGINT gets SIGTERM; a step that ignores both is `cancelled`.
- JS action in the background: outputs, state and post (post also runs after `cancel:`).
- Job timeout with a normal background step, a running foreground step or only the implicit wait: job `cancelled`, step `cancelled`.
- Load refusals that match (examples): `background: 'true'`/`yes`/`1`/`${{ true }}`, `if:`/`env:`/`timeout-minutes:`/`shell:` on a wait step, `wait-all: false`/`''`,
  `wait:` a later, unknown, own or `__` id, `name:`/`id:`/`if:` on a `parallel:` step, nested `parallel:`, `wait`/`cancel` in a group, duplicate ids over groups.

## Notes, not filed

- A `cancel:` of a step that waits for a slot: when a slot becomes free within the 7.5 s grace GitHub still starts the step (its echo is in the log) and marks it
  `cancelled` (pb-sem3, job `q_cancel_queued`); lci does not start it. The result is the same.
- One SHA can show several failed runs per refused file on GitHub (up to 3 seen here); the cause is not known.
- Auxiliary branch left over: fx/pb-min-merge (broken YAML; replaced by pb-min-mergeorder). The proxy of this host refuses branch deletes (git push and API), so it must
  be deleted from another host. No tags.
