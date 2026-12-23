# PI: server expression rules against runner expression rules, lci main e0abca6

Linux only (Ubuntu 24.04 host). Expected values are measured on GitHub. Main question: does each field use the right set of rules
after ADR 0181, 0183 and 0184. Tools: `findings/pi_gen.py` (tables of cases, `val json srv ord ifs lim lazy ctx`),
`findings/pi_loc.py <fixture> [lci]` (local run without a push, also for old builds), `findings/pi_cmp.py <fixture>` (all markers side by
side), `findings/pi_write.py` (writes this file, `issues-pi.json` and `pi_c<N>.md`).


## 1. GitHub's server evaluates every argument of `case()`, `format()`, `contains()`, `startsWith()` and `endsWith()`; lci skips the ones it does not need, so `case(x == '', '[]', fromJSON(x))` in a matrix or job `if:` is green in lci and fails on GitHub

- Key pi1. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Same class as #830, which covered only `join()`. Minimal workflow (fixture `pi-min-eager`):

```yaml
on: push
jobs:
  scan:
    runs-on: ubuntu-latest
    outputs: {list: "${{ steps.s.outputs.list }}"}
    steps: [{id: s, run: 'echo "list=" >> "$GITHUB_OUTPUT"'}]  # nothing changed: no list
  build:
    needs: scan
    strategy: {matrix: {pkg: "${{ case(needs.scan.outputs.list == '', fromJSON('[\"all\"]'), fromJSON(needs.scan.outputs.list)) }}"}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::build=${{ matrix.pkg }}"'}]
  gate:
    needs: scan
    if: case(needs.scan.outputs.list == '', true, contains(fromJSON(needs.scan.outputs.list), 'api'))
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::gate=ran"'}]
  fmt:
    needs: scan
    if: format('x', fromJSON(needs.scan.outputs.list)) == 'x'
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::fmt=ran"'}]
  search:
    needs: scan
    if: "!contains(fromJSON('[]'), fromJSON(needs.scan.outputs.list))"
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::search=ran"'}]
  step:
    needs: scan
    runs-on: ubuntu-latest
    steps:
      - {run: 'echo "DIFF::step=$V"', env: {V: "${{ case(needs.scan.outputs.list == '', 'all', fromJSON(needs.scan.outputs.list)) }}"}}
  sum:
    needs: [build, gate, fmt, search, step]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::res=${{ needs.build.result }} ${{ needs.gate.result }} ${{ needs.fmt.result }} ${{ needs.search.result }} ${{ needs.step.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51245779163 (`failure`). `DIFF::res=failure skipped skipped skipped success`: the `build` matrix fails because `fromJSON('')` is evaluated also when `case()` does not choose it; the jobs `gate`, `fmt` and `search` do not run. The same `case()` in a step `env:` (job `step`, runner rules) works.

**Actual (lci):** `DIFF::res=success success success success success`, exit 0. All jobs run: a false green for a common guard against an empty output.

**Likely cause:** `internal/expr/rewrite.go`: `caseCall`, `formatCall` and `searchCall` always use the lazy rule of the runner. `joinCall` got a `server` branch in #830; these functions did not. `&&` and `||` are lazy on both sides and are right.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-eager   # pushes fx/pi-min-eager, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-eager https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-eager
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 behaves the same; 5b2d0a9 refuses `case()` at load, so this is not "(main only)".


## 2. `workflow_call` `outputs:` values are evaluated with the runner's expression rules; GitHub uses the server rules (duplicate JSON keys, hex, `toJSON` escapes, strict `fromJSON`)

- Key pi2. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #825 and #315. Minimal workflow (fixture `pi-min-callout`):

```yaml
# c.yml (called)
on:
  workflow_call:
    outputs:
      first: {value: "${{ fromJSON(jobs.a.outputs.cfg).env }}"}
      hex: {value: "${{ 0xFFFFFFFF }}"}
      esc: {value: "${{ contains(toJSON(jobs.a.outputs.html), 'u003c') }}"}
      num: {value: "${{ fromJSON('010') }}"}
      big: {value: "${{ '0xFFFFFFFFFFFFFFFF' > 0 }}"}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs: {cfg: '{"env":"prod","ENV":"dev"}', html: '<b>'}
    steps: [{run: echo x}]
---
# main.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/c.yml
  sum:
    needs: call
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::first=${{ needs.call.outputs.first }}"
          echo "DIFF::hex=${{ needs.call.outputs.hex }}"
          echo "DIFF::esc=${{ needs.call.outputs.esc }}"
          echo "DIFF::num=${{ needs.call.outputs.num }}"
          echo "DIFF::big=${{ needs.call.outputs.big }}"
  prod:
    needs: call
    if: needs.call.outputs.first == 'prod'
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::prod=ran"'}]
---
# c2.yml, called by err.yml
on:
  workflow_call:
    outputs:
      x: {value: "${{ fromJSON(jobs.a.outputs.v) }}"}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs: {v: 'NaN'}
    steps: [{run: echo x}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51245766667 and https://github.com/sankalphs/lci-difftest/actions/runs/51245766605 (`err.yml`):

| output value | GitHub | lci |
|---|---|---|
| `fromJSON('{"env":"prod","ENV":"dev"}').env` | `prod` (first key wins), job `prod` runs | `dev`, job `prod` is skipped |
| `0xFFFFFFFF` | `4294967295` | `-1` |
| `contains(toJSON('<b>'), 'u003c')` | `true` | `false` |
| `fromJSON('010')` | `10` | `8` |
| `fromJSON('NaN')` (`err.yml`) | the call is `failure`, no output | the call is `success`, output `NaN` |

**Actual (lci):** the right column of the table.

**Likely cause:** `internal/runner/leg.go` `evalOutputs`, called by `callOutputs` (`internal/runner/runner.go`): the context is not passed through `planner.Server`. ADR 0183 lists the call outputs as "Not measured, so not changed"; this is the measurement. The values also still see `github.job` and `github.workspace` (fixture `pi-min-srvctx`, separate issue).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-callout   # pushes fx/pi-min-callout, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-callout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-callout
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 use the runner rules too, so this is not a regression.


## 3. Call `with:` and `secrets:`: `toJSON()` keeps `<`, `>` and `&` in lci; GitHub writes `\u003c`, `\u003e`, `\u0026` there as in every other server field

- Key pi3. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Correction of one row of #825. Minimal workflow (fixture `pi-min-withjson`):

```yaml
# c.yml (called)
on:
  workflow_call:
    inputs: {t: {type: string}, u: {type: string}, b: {type: boolean}}
    secrets: {s: {}}
jobs:
  p:
    if: inputs.b
    runs-on: ubuntu-latest
    steps:
      - env: {T: "${{ inputs.t }}", U: "${{ inputs.u }}", S: "${{ secrets.s }}"}
        run: |
          printf 'DIFF::t=%s\n' "$T"
          printf 'DIFF::u=%s\n' "$U"
          printf 'DIFF::s.length=%s\n' "${#S}"
---
# main.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/c.yml
    with:
      t: ${{ toJSON('<b>') }}
      u: msg ${{ toJSON('a & b') }}
      b: ${{ contains(toJSON('<b>'), 'u003c') }}
    secrets: {s: "${{ toJSON('<pi>') }}"}
  sum:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::call=${{ needs.call.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51245772627: `t` is `"\u003cb\u003e"`, `u` is `msg "a \u0026 b"`, the secret has 16 characters, and the boolean input is `true`, so the called job runs.

**Actual (lci):** `t` would be `"<b>"`, `u` `msg "a & b"`. The boolean input is `false`, so the called job is skipped and `DIFF::call=skipped`. U+0085 also differs: raw in the `toJSON` of a GitHub `with:`, `\u0085` in lci (fixture `pi-val`, https://github.com/sankalphs/lci-difftest/actions/runs/51244086591).

**Likely cause:** `internal/planner/plan.go` `callContext` sets `Context.RunnerJSON` for `with:`/`secrets:` on purpose (021e087, #825). The measurement behind it was wrong: it read a value that had been JSON-decoded once more. `RunnerJSON` can go.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-withjson   # pushes fx/pi-min-withjson, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-withjson https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-withjson
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 give the same as main, so this is not a regression.


## 4. Server `fromJSON` (matrix, job `if:`): lci refuses unquoted object names and text after the value, which GitHub accepts, and accepts raw control characters and a leading NBSP or form feed, which GitHub refuses

- Key pi4. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Minimal workflow (fixture `pi-min-srvjson`):

```yaml
on: push
jobs:
  src:
    runs-on: ubuntu-latest
    outputs:
      name: '{include: [{os: "ubuntu-latest"}]}'
      tail: '{"include": [{"os": "ubuntu-latest"}]} done'
      esc: "${{ steps.s.outputs.esc }}"
      nbsp: "${{ steps.s.outputs.nbsp }}"
    steps:
      - id: s
        run: |
          printf 'esc=["a\033[0m"]\n' >> "$GITHUB_OUTPUT"
          printf 'nbsp=\u00a0["a"]\n' >> "$GITHUB_OUTPUT"
  name:
    needs: src
    strategy: {matrix: "${{ fromJSON(needs.src.outputs.name) }}"}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::name=${{ matrix.os }}"'}]
  tail:
    needs: src
    strategy: {matrix: "${{ fromJSON(needs.src.outputs.tail) }}"}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::tail=${{ matrix.os }}"'}]
  esc:
    needs: src
    strategy: {matrix: {v: "${{ fromJSON(needs.src.outputs.esc) }}"}}
    name: esc
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::esc=ran"'}]
  nbsp:
    needs: src
    strategy: {matrix: {v: "${{ fromJSON(needs.src.outputs.nbsp) }}"}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::nbsp=ran"'}]
  step:
    needs: src
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::step=$V"', env: {V: "${{ fromJSON(needs.src.outputs.name).include[0].os }}"}}]
  sum:
    needs: [name, tail, esc, nbsp, step]
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::res=${{ needs.name.result }} ${{ needs.tail.result }} ${{ needs.esc.result }} ${{ needs.nbsp.result }} ${{ needs.step.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51245793491: `DIFF::res=success success failure failure success` for `name`, `tail`, `esc`, `nbsp`, `step`.

- `name`: `{include: [{os: "ubuntu-latest"}]}` (unquoted names) is a good matrix.
- `tail`: text after the value (`{...} done`; also `[1] x`, `null x`, `[]x`) is ignored.
- `esc`: a raw control character in a string (an ESC colour code from a tool, U+0001) fails the matrix.
- `nbsp`: a NBSP or form feed before the value fails the matrix.

**Actual (lci):** `DIFF::res=failure failure success success success`. `name` and `tail` fail with "Unexpected symbol" (false red); `esc` and `nbsp` run (false green). Also: JSON nested 65 deep is accepted by GitHub's server (101 deep is refused), lci refuses 65 (fixture `pi-json`, https://github.com/sankalphs/lci-difftest/actions/runs/51244092571, cases t69 and t70).

**Likely cause:** `internal/expr`: the server reader `serverJSONText` of 6abcb1a. It is stricter than GitHub for names and for text after the value, and it does not check control characters and white space.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-srvjson   # pushes fx/pi-min-srvjson, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-srvjson https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-srvjson
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). `name` and `tail` are new since 6abcb1a: 138b83f2 runs both. 5b2d0a9 fails them as well (it had no lenient reader), so this is not "(main only)" against 5b2d0a9.


## 5. `fromJSON(x)[0]` loses the key order: `toJSON(fromJSON(list)[0])` is sorted, and a matrix from an index or `case()` gives legs with their values in the wrong order (`(x64, 3.12)`; GitHub `(3.12, x64)`)

- Key pi5. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of the key-order fix of ADR 0117. Minimal workflow (fixture `pi-min-order`):

```yaml
on: push
jobs:
  plan:
    runs-on: ubuntu-latest
    outputs: {l: '[{"os":"ubuntu-latest","arch":"x64"}]', m: '[{"py":["3.12"],"arch":["x64"]}]', o: '{"py":["3.12"],"arch":["x64"]}'}
    steps: [{run: echo x}]
  t:
    needs: plan
    runs-on: ubuntu-latest
    steps:
      - env:
          IX: ${{ toJSON(fromJSON(needs.plan.outputs.l)[0]) }}
          CS: ${{ toJSON(case(true, fromJSON(needs.plan.outputs.o), null)) }}
          OK: ${{ toJSON(fromJSON(needs.plan.outputs.l)) }}
        run: |
          echo "DIFF::ix=$(echo $IX)"
          echo "DIFF::case=$(echo $CS)"
          echo "DIFF::ok=$(echo $OK)"
          echo "DIFF::key=$(printf %s "$IX" | sha256sum | cut -c1-12)"
  ix:
    needs: plan
    strategy: {matrix: "${{ fromJSON(needs.plan.outputs.m)[0] }}"}
    runs-on: ubuntu-latest
    steps: [{run: echo x}]
  cs:
    needs: plan
    strategy: {matrix: "${{ case(github.event_name == 'push', fromJSON(needs.plan.outputs.o), fromJSON('{}')) }}"}
    runs-on: ubuntu-latest
    steps: [{run: echo x}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51245785745: `DIFF::ix={ "os": "ubuntu-latest", "arch": "x64" }`, hash `cc4df65f5885`; the legs are `ix (3.12, x64)` and `cs (3.12, x64)`.

**Actual (lci):** `DIFF::ix={ "arch": "x64", "os": "ubuntu-latest" }`, hash `2a4cf28dbe34` (so a cache key made from it differs); the legs are `ix (x64, 3.12)` and `cs (x64, 3.12)`. `toJSON(fromJSON(list))` and `toJSON(case(...))` keep the order.

**Likely cause:** `internal/expr/rewrite.go`: `orderedJSON` returns for an index that is not a string (a number, a computed index), and `ValueOrder`/`ObjectKeys` do not look into `case()`. ADR 0117 documents only the sorted order of `toJSON` of a context object, not this one.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-order   # pushes fx/pi-min-order, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-order https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-order
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). The index part is the same on 5b2d0a9 and 138b83f2; 5b2d0a9 refuses the file of the fixture because of `case()`. Not a regression.


## 6. `concurrency:`, `timeout-minutes`, `strategy.fail-fast`/`max-parallel`, call `with:`, `workflow_call` input defaults and outputs still see `github.job` and `github.workspace`; on GitHub both are null there

- Key pi6. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #413. Minimal workflow (fixture `pi-min-srvctx`):

```yaml
# c.yml (called)
on:
  workflow_call:
    inputs:
      dir: {type: string}
      def: {type: string, default: "${{ github.workspace }}/def"}
    outputs:
      job: {value: "${{ github.job }}"}
      dir: {value: "${{ github.workspace }}/dist"}
jobs:
  p:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::with=${{ inputs.dir == '/dist' }}-${{ inputs.def == '/def' }}"
---
# main.yml
on: push
jobs:
  one:
    concurrency: {group: "pi-${{ github.run_id }}-${{ github.job }}", cancel-in-progress: true}
    runs-on: ubuntu-latest
    steps: [{run: sleep 40}]
  two:
    concurrency: {group: "pi-${{ github.run_id }}-${{ github.job }}", cancel-in-progress: true}
    runs-on: ubuntu-latest
    steps: [{run: sleep 40}]
  timeout:
    timeout-minutes: ${{ github.job == null && 5 || 'x' }}
    runs-on: ubuntu-latest
    steps: [{run: echo x}]
  strategy:
    strategy: {fail-fast: "${{ github.job != null }}", max-parallel: "${{ github.workspace == null && 2 || 1 }}", matrix: {k: [1, 2]}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::strategy${{ matrix.k }}=${{ strategy.fail-fast }}-${{ strategy.max-parallel }}"'}]
  call:
    uses: ./.github/workflows/c.yml
    with: {dir: "${{ github.workspace }}/dist"}
  sum:
    needs: [one, two, timeout, strategy, call]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::groups=${{ contains(needs.*.result, 'cancelled') }}"
          echo "DIFF::timeout=${{ needs.timeout.result }}"
          echo "DIFF::out=[${{ needs.call.outputs.job }}][${{ needs.call.outputs.dir == '/dist' }}]"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51246341901:

| field | GitHub | lci |
|---|---|---|
| `concurrency.group: ...-${{ github.job }}` in two jobs | same group: one job is cancelled (`groups=true`) | two groups, both run (`groups=false`) |
| `timeout-minutes: ${{ github.job == null && 5 \|\| 'x' }}` | `success` | `failure` |
| `fail-fast` / `max-parallel` | `false` / `2` | `false` / `1` |
| call `with:` and input default with `github.workspace` | `/dist`, `/def` (`true-true`) | the workspace path (`false-false`) |
| call outputs `github.job`, `github.workspace` | empty, `/dist` (`[][true]`) | `call`, the workspace path (`[call][false]`) |

The usual form is `concurrency: {group: "${{ github.workflow }}-${{ github.job }}"}`: `github.job` is empty there, so all jobs get the same group; lci gives each job its own.

**Actual (lci):** the right column of the table.

**Likely cause:** #413 added `planner.ServerContext`, but only for `if:`, `name`, `runs-on`, `continue-on-error` and `strategy.matrix`. Other fields use `planner.Server` alone: `internal/runner/concurrency.go` `groupName`/`cancelValue`, `internal/runner/control.go` `jobMinutes`/`cancelMinutes`, `fail-fast`/`max-parallel` and `callContext` in `internal/planner/plan.go`, `evalOutputs` in `internal/runner/leg.go`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-srvctx   # pushes fx/pi-min-srvctx, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-srvctx https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-srvctx
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 print the same as main, so this is not a regression.


## 7. `run-name:` is evaluated with the runner's rules: `fromJSON('NaN')`, `fromJSON('0x10')` or a failing argument that is not needed runs in lci; GitHub refuses the run at start

- Key pi7. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #315. Minimal workflow (fixture `pi-min-runname`):

```yaml
# nan.yml
name: nan
run-name: "r ${{ fromJSON('NaN') }}"
on: push
jobs: {t: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::nan=ran"}]}}
---
# hex.yml
name: hex
run-name: "r ${{ fromJSON('0x10') }}"
on: push
jobs: {t: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::hex=ran"}]}}
---
# lazy.yml
name: lazy
run-name: "r ${{ case(true, 'a', fromJSON('')) }}"
on: push
jobs: {t: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::lazy=ran"}]}}
---
# join.yml
name: join
run-name: "r ${{ join(null, fromJSON('')) }}"
on: push
jobs: {t: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::join=ran"}]}}
---
# text.yml
name: text
run-name: "r ${{ toJSON('<') }} ${{ 0xFFFFFFFF }}"
on: push
jobs: {t: {runs-on: ubuntu-latest, steps: [{run: "echo DIFF::text=ran"}]}}
```

**Expected (GitHub):** the first four files end with `startup_failure` and no job: `nan` https://github.com/sankalphs/lci-difftest/actions/runs/51246347463, `hex` https://github.com/sankalphs/lci-difftest/actions/runs/51246347392, `lazy` https://github.com/sankalphs/lci-difftest/actions/runs/51246347340, `join` https://github.com/sankalphs/lci-difftest/actions/runs/51246347338. `text` (https://github.com/sankalphs/lci-difftest/actions/runs/51246347478) runs with the title `r "\u003c" 4294967295`. Control `ctrl` with `fromJSON('010')`: https://github.com/sankalphs/lci-difftest/actions/runs/51246347465.

**Actual (lci):** all files run, exit 0: a false green for a workflow that never starts on GitHub.

**Likely cause:** `builder.runName` in `internal/planner/plan.go` and `RunName` in `internal/runner/event.go` evaluate the text without `planner.Server`. Every other field that GitHub evaluates before the runner starts has the server rules (#315, #825).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-runname   # pushes fx/pi-min-runname, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-runname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-runname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 runs all files too; 5b2d0a9 refuses `lazy.yml` because of `case()` and runs the others. Not a regression.


## 8. The 21000 limit of a workflow `run:` with an expression counts UTF-8 bytes on GitHub's server; lci counts UTF-16 units, so a script with about 7000 Japanese characters is refused on GitHub and green in lci

- Key pi8. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #835. Minimal workflow (fixture `pi-min-explen`):

```yaml
# cjk.yml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - run: |
          # 構築と試験を実行する。構築と試験を実行する。構築と試験を ... (7712 characters, 23112 UTF-8 bytes in this line)
          echo "DIFF::cjk=${{ github.event_name }}"
---
# u01.yml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - run: |
          # aaéééééééééééééééééééééééééé ... (10487 characters, 20960 UTF-8 bytes in this line)
          echo "DIFF::u01=${{ github.event_name }}"
```

**Expected (GitHub):** GitHub refuses `cjk` (https://github.com/sankalphs/lci-difftest/actions/runs/51245806400) and `u01` (https://github.com/sankalphs/lci-difftest/actions/runs/51245807690) on the push, 0 jobs. Just under the limit in bytes they run: `cok` https://github.com/sankalphs/lci-difftest/actions/runs/51245809959, `u00` https://github.com/sankalphs/lci-difftest/actions/runs/51245810234. The same text without an expression runs: `raw` https://github.com/sankalphs/lci-difftest/actions/runs/51245809818. For ASCII text the limit is the same in lci and on GitHub.

**Actual (lci):** all five files load and run, exit 0 (false green).

**Likely cause:** `internal/expr/template.go` `limits` uses `utf16Len` (7010f62). For fields of a workflow file the server counts bytes. The runner counts UTF-16 units: in an `action.yml`, a `run:` of about 20950 `é` works (fixture `pi-min-complen`), so the rule must depend on the side.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-explen   # pushes fx/pi-min-explen, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-explen https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-explen
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 also run the files that GitHub refuses, so this is not a regression.


## 9. Composite action: a `run:` with an expression over 21000 characters runs in lci; GitHub fails the step (the limit is checked only for workflow files)

- Key pi9. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #835. Minimal workflow (fixture `pi-min-complen`):

```yaml
# .github/actions/b/action.yml
name: b
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        # aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa ... (20958 characters, 20958 UTF-8 bytes in this line)
        echo "DIFF::acb=${{ github.event_name }}"
---
# .github/workflows/main.yml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: a, continue-on-error: true, uses: ./.github/actions/a}
      - {id: b, continue-on-error: true, uses: ./.github/actions/b}
      - {id: u, continue-on-error: true, uses: ./.github/actions/u}
      - run: echo "DIFF::res=${{ steps.a.outcome }} ${{ steps.b.outcome }} ${{ steps.u.outcome }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51245798995: `DIFF::res=success failure success`. Action `a` (21000 characters as one `format()` expression) runs, `b` (21001) fails, `u` (over 21000 UTF-8 bytes, under 21000 UTF-16 units) runs.

**Actual (lci):** `DIFF::res=success success success`.

**Likely cause:** `expr.LiteralAccess`, which calls `limits`, is called only from `internal/workflow/load.go`. `internal/workflow/action.go` does not check the values of an `action.yml`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-complen   # pushes fx/pi-min-complen, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-complen https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-complen
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 behave the same, so this is not a regression.


## 10. (low) Runner: the index of a null or a string is evaluated in lci: `github.event.nope[fromJSON('')]` fails the step; GitHub gives null without reading the index

- Key pi10. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Minimal workflow (fixture `pi-min-nullindex`):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - {id: s, run: 'echo "items=" >> "$GITHUB_OUTPUT"'}
      - env:
          A: ${{ github.event.nope[fromJSON(steps.s.outputs.items)] }}
          B: ${{ fromJSON('null')[fromJSON('')] }}
          C: ${{ fromJSON('"text"')[fromJSON('')] }}
        run: echo "DIFF::null=[$A][$B][$C]"
      - if: always() && fromJSON('{}').list[fromJSON(steps.s.outputs.items)] == null
        run: echo "DIFF::if=ran"
      - {if: always(), id: i, env: {V: "${{ fromJSON('[]')[fromJSON('')] }}"}, run: 'echo "DIFF::array=$V"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51246949609: `DIFF::null=[][][]` and `DIFF::if=ran`. Only the last step fails, because its receiver is an array. (That step is the control; it fails on both.)

**Actual (lci):** the first step fails with `Invalid JSON: Unexpected end when reading JSON. Position 0.`, the `if:` of the second one fails too, and neither line is printed (false red).

**Likely cause:** `internal/expr/rewrite.go` `floatIndexes`/`stringIndexes` leave the index to act, whose evaluator reads the index before it looks at the receiver. Only the runner is lazy here: in job `if:` and `strategy.matrix` GitHub evaluates the index and fails, as lci does (fixture `pi-lazy2`, https://github.com/sankalphs/lci-difftest/actions/runs/51245953644, and `pi-lazy`, https://github.com/sankalphs/lci-difftest/actions/runs/51245227871).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-nullindex   # pushes fx/pi-min-nullindex, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-nullindex https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-nullindex
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 fail the step too, so this is not a regression.


## 11. (low) Expression depth 50: GitHub adds one level for each open `||` and each open `&&` group; lci counts none, so 49 parentheses around `a || b` load in lci only

- Key pi11. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #836. Minimal workflow (fixture `pi-min-depthops`):

```yaml
# or49.yml: 49 parentheses
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - env: {V: "${{ (((((((((((((((((((((((((((((((((((((((((((((((((false || true))))))))))))))))))))))))))))))))))))))))))))))))) }}"}
        run: echo "DIFF::or49=$V"
---
# mix48.yml: 48 parentheses
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - env: {V: "${{ ((((((((((((((((((((((((((((((((((((((((((((((((false || true && 1 == 1)))))))))))))))))))))))))))))))))))))))))))))))) }}"}
        run: echo "DIFF::mix48=$V"
```

**Expected (GitHub):** refused on the push with 0 jobs, while one level less runs:

| shape, N parentheses around it | last that runs | first refused |
|---|---|---|
| `false \|\| true` | 48: https://github.com/sankalphs/lci-difftest/actions/runs/51245831299 | 49: https://github.com/sankalphs/lci-difftest/actions/runs/51245828805 |
| `false \|\| 1 == 1` | 48: https://github.com/sankalphs/lci-difftest/actions/runs/51245830725 | 49: https://github.com/sankalphs/lci-difftest/actions/runs/51245823658 |
| `false \|\| true && 1 == 1` | 47: https://github.com/sankalphs/lci-difftest/actions/runs/51245831169 | 48: https://github.com/sankalphs/lci-difftest/actions/runs/51245820142 |
| `false \|\| !false` | 47: https://github.com/sankalphs/lci-difftest/actions/runs/51245830805 | 48: https://github.com/sankalphs/lci-difftest/actions/runs/51245816927 |
| `1 == 1` (no level for a comparison) | 49: https://github.com/sankalphs/lci-difftest/actions/runs/51245830792 | - |

Nested `(false || (false || ...` is refused from 25 levels (https://github.com/sankalphs/lci-difftest/actions/runs/51245821762), nested `(false || true && (...` from 17 levels (https://github.com/sankalphs/lci-difftest/actions/runs/51245815117).

**Actual (lci):** 32 of the 33 files of the fixture load and run. lci refuses only `not49` (49 parentheses around `false || !false`), because it counts the `!`.

**Likely cause:** `internal/expr/template.go` `limits`: "A binary operator or a comma ends the ! operators and the chain", but it adds no level for the operator itself (43fc57a, #836).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-depthops   # pushes fx/pi-min-depthops, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-depthops https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-depthops
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 also run the files that GitHub refuses, so this is not a regression.


## 12. (low) `action.yml` keys are compared with the server's lower-case rule: composite `env:` `TEMP_K` + `TEMP_` with U+212A (Kelvin sign) is refused in lci and runs on GitHub; outputs `oΣ` + `oς` run in lci and are refused on GitHub

- Key pi12. OS: linux.
- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).

Rest of #851. Minimal workflow (fixture `pi-min-actkeys`):

```yaml
# .github/actions/a/action.yml (the second key ends with U+212A KELVIN SIGN)
name: a
runs:
  using: composite
  steps:
    - shell: bash
      env: {TEMP_K: 1, TEMP_K: 2}
      run: echo "DIFF::kelvin=$(env | grep -c '^TEMP_')"
---
# .github/actions/b/action.yml
name: b
outputs:
  oΣ: {value: 1}
  oς: {value: 2}
runs:
  using: composite
  steps: [{shell: bash, run: 'echo "DIFF::sigma=ran"'}]
---
# .github/workflows/main.yml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: a, continue-on-error: true, uses: ./.github/actions/a}
      - {id: b, continue-on-error: true, uses: ./.github/actions/b}
      - run: echo "DIFF::res=${{ steps.a.outcome }} ${{ steps.b.outcome }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51246955218: `DIFF::kelvin=2` and `DIFF::res=success failure`. The runner reads `action.yml` and compares keys in upper case: action `b` fails with `'oς' is already defined`.

**Actual (lci):** `DIFF::res=failure success`: action `a` fails with `config.workflow_invalid: 'TEMP_K' is already defined`, and action `b` prints `DIFF::sigma=ran`.

**Likely cause:** `internal/workflow/action.go` (the two "is already defined" checks) uses the same fold as workflow files. #841 and #851 made this split for matrix keys and for `env:`/`with:`/`outputs:` of a workflow, not for `action.yml`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pi-min-actkeys   # pushes fx/pi-min-actkeys, runs lci, compares
# or by hand
git clone -q -b fx/pi-min-actkeys https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pi-min-actkeys
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and 138b83f2 print the same, so this is not a regression.


## Fixtures

| fixture | what | linux | GitHub runs |
|---|---|---|---|
| `pi-ctx` | `github.*` runner values in server fields | 48 report lines differ | 51245723828 |
| `pi-if` | 113 typical conditions as job `if:`, step `if:` and boolean input | 17 report lines differ | 51244857378, 51244857362 |
| `pi-json` | 80+ JSON texts for `fromJSON` in matrix and steps | 58 report lines differ | 51244092571 |
| `pi-json2` | the same texts, steps with `if: always()` | 9 report lines differ | 51245947820 |
| `pi-key` | keys that differ only in case | 4 report lines differ | 51245873071 |
| `pi-lazy` | which arguments are evaluated (server and runner) | 44 report lines differ | 51245227871 |
| `pi-lazy2` | the same, steps with `if: always()` | 9 report lines differ | 51245953644 |
| `pi-lim` | 39 files at the length and depth limits | 7 report lines differ | 39 runs, first 51245091367 |
| `pi-min-actkeys` | finding pi12 | 3 report lines differ | 51246955218 |
| `pi-min-callout` | finding pi2 | 10 report lines differ | 51245766667, 51245766605 |
| `pi-min-complen` | finding pi9 | 2 report lines differ | 51245798995 |
| `pi-min-depthops` | finding pi11 | 10 report lines differ | 33 runs, first 51245830632 |
| `pi-min-eager` | finding pi1 | 11 report lines differ | 51245779163 |
| `pi-min-explen` | finding pi8 | 2 report lines differ | 51245809959, 51245810234, 51245809818, 51245807690, 51245806400 |
| `pi-min-negzero` | comment | 9 report lines differ | 51246943464 |
| `pi-min-nullindex` | finding pi10 | 3 report lines differ | 51246949609 |
| `pi-min-order` | finding pi5 | 6 report lines differ | 51245785745 |
| `pi-min-runname` | finding pi7 | 4 report lines differ | 51246347392, 51246347338, 51246347463, 51246347340, 51246347465, 51246347478 |
| `pi-min-skipout` | comment | 5 report lines differ | 51246716490 |
| `pi-min-srvctx` | finding pi6 | 11 report lines differ | 51246341901 |
| `pi-min-srvjson` | finding pi4 | 7 report lines differ | 51245793491 |
| `pi-min-withjson` | finding pi3 | 7 report lines differ | 51245772627 |
| `pi-ord` | key order | 20 report lines differ | 51244494772 |
| `pi-real1` | monorepo workflow with path filter and dynamic matrix | 6 report lines differ | 51245178205 |
| `pi-real2` | PR workflow with planted Go and Node bugs, matrix from outputs, release conditions, gate job | MATCH | 51246896105 |
| `pi-srv` | values in `with:`, `secrets:`, matrix, outputs, run-name | 30 report lines differ | 51244489036 |
| `pi-types` | typed inputs through two call levels | 9 report lines differ | 51246465707, 51246463563 |
| `pi-types2` | 46 values of the wrong or right type in five server fields | 21 report lines differ | 51246484531 |
| `pi-val` | 122 expressions in 8 fields | 33 report lines differ | 51244086591 |

## Comment candidates

- #36 (`pi_c36.md`): outputs of a call whose jobs are all skipped are still empty.
- #81 (`pi_c81.md`): four more texts that the runner's `fromJSON` accepts.
- #594 (`pi_c594.md`): negative zero in server fields.

## Notes

- Step `with:` key expression: `${{ format('M{0}','SG') }}` beside `msg` fails on GitHub ("'MSG' is already defined"); lci does not evaluate the key and runs the step (`pi-key`, https://github.com/sankalphs/lci-difftest/actions/runs/51245873071). #105 already has a comment that these keys are not evaluated.
- `types2` case ro02, `runs-on: ${{ needs.x.outputs.list }}` without `fromJSON`: GitHub waits for ever for a runner with the label `["ubuntu-latest"]` (run cancelled by hand, https://github.com/sankalphs/lci-difftest/actions/runs/51246484531); lci takes it as a custom label and runs on the host. That is the documented rule for unknown labels (ADR 0008, 0025), so it is not a finding. A `note` for a label that looks like a JSON array would help.
- The harness `gh.json` of `pi-if` misses skipped jobs after page 1 of the API; that fixture was compared with `gh api --paginate`.
- The report line counts above are not counts of bugs: one leg name that differs gives several lines.

## Checked and matching

- 113 conditions (typical release, branch, label, path filter and matrix conditions) as job `if:`, step `if:` and boolean call input: all but one (c076, `case()`, pi1).
- Number, comparison, `format`, `contains`, `join`, `hashFiles`-free string functions in job `env:`, job `outputs:`, step `env:`, composite values.
- `pi-real2`: every marker, leg name and job result, with the planted bugs (a Go panic, a JavaScript text sort) found on both.
- `pi-types2`: 45 of 46 type cases of `timeout-minutes`, `continue-on-error`, `max-parallel`, `fail-fast`, `runs-on`.
- `pi-types`: number and boolean inputs through two call levels, except the skipped call outputs (#36).
- Expression length for ASCII text, also the double count of quotes and braces; depth of calls, indexes, `!` and property chains.

## Ruled out

- Order of `needs`, `matrix` and other context objects in `toJSON`: documented (ADR 0117).
- `toJSON(github.<field that only the runner sets>)` null against `""`: #207.
- `github.repository_visibility`: needs the API, environment gap.
