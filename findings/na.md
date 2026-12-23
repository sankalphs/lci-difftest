# NA: expression results in bulk with a local oracle, lci main e0abca6

Linux only (Ubuntu 24.04 host). The oracle is npm `@actions/expressions` 0.3.62, changed to the rules of the runner; it is only a filter: each difference below is measured on GitHub.
Tools in `findings/na_fuzz/`: `gen.py` (seeded typed generator), `syn.py` (operator chains, blanks, line breaks), `oracle.mjs` + `naeval.go.txt` (evaluators: the package in a folder of its own, and a small `cmd/` program in a copy of lci),
`cmp.py` (compare), `meta.py` (the same value through `hashFiles`, `&&`, `||`, `case()`), `wf.py`/`wfs.py` (fixtures: runner places, server places), `agg.py` (numbers, characters), `jtext.py` (JSON-like texts), `valtypes.py` (values of each type in each step field), `places.py` (contexts as input), `res.py`/`vdiff.py`/`jres.py` (compare a GitHub run with lci), `write.py` (writes this file).

## 1. (main only for `&&`) An object filter that `&&`, `||` or `case()` returns loses its filter: `contains((cond && needs.*.outputs || fromJSON('[]')).image, 'web-7')` is false, so a gate job is skipped (GitHub: true)

- Key na1, fixture `na-min-filterop`. OS: linux.
- Duplicate check: none found. #214 (parentheses around a filter) and #805 (properties and indexes of arrays) are other forms of the same function; all closed.

Minimal workflow (fixture `na-min-filterop`):

```yaml
on: push
jobs:
  api:
    runs-on: ubuntu-latest
    outputs: {image: api-1, tags: '["v1","latest"]'}
    steps: [{run: echo x}]
  web:
    runs-on: ubuntu-latest
    outputs: {image: web-7, tags: '["v7"]'}
    steps: [{run: echo x}]
  t:
    needs: [api, web]
    runs-on: ubuntu-latest
    env:
      MATRIX: '[{"name":"api","deps":["go","make"]},{"name":"web","deps":["node"]}]'
    steps:
      - env:
          A: ${{ join((github.event_name == 'push' && needs.*.outputs || fromJSON('[]')).image, ' ') }}
          B: ${{ join((fromJSON('null') || fromJSON(env.MATRIX).*).name, ' ') }}
          C: ${{ join(case(github.event_name == 'push', fromJSON(env.MATRIX).*, fromJSON('[]').*).name, ' ') }}
          D: ${{ toJSON((true && fromJSON(env.MATRIX).*.deps)[0]) }}
          E: ${{ join((true && fromJSON(env.MATRIX).*.deps).*, ' ') }}
          F: ${{ join((needs.*.outputs).image, ' ') }}
        run: |
          echo "DIFF::and=$A"
          echo "DIFF::or=$B"
          echo "DIFF::case=$C"
          echo "DIFF::index=$(echo $D)"
          echo "DIFF::star=$E"
          echo "DIFF::control=$F"
      - if: contains((github.event_name == 'push' && needs.*.outputs || fromJSON('[]')).image, 'web-7')
        run: echo "DIFF::gate=ran"
  srv:
    needs: [api, web]
    if: contains((github.event_name == 'push' && needs.*.outputs || fromJSON('[]')).image, 'web-7')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::srv=ran"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51279013230. The value of `X.*` stays a filtered array when `&&`, `||` or `case()` returns it, so a property after the parentheses is read from each item: `and=api-1 web-7`, `or=api web`, `case=api web`, `index=[ "go", "node" ]`, `star=go make node`, `gate=ran`, and the job `srv` runs.

**Actual (lci):** `and`, `or` and `case` are empty, `index=[ "go", "make" ]` (the first item, not the first entry of each item), `star=Array Array`; the step `gate` and the job `srv` are skipped (`skip:if-false`), exit 0. Parentheses alone work: `(needs.*.outputs).image` (`control`) is right.

It happens in steps and in the fields that GitHub's server evaluates. All three realistic workflows of this round hit it: in `na-real2` (https://github.com/sankalphs/lci-difftest/actions/runs/51379491901) the release gate runs on GitHub and finds a missing changelog entry, in lci the gate is skipped and the run is green; in `na-real1` (https://github.com/sankalphs/lci-difftest/actions/runs/51379477980) a plan step prints an empty list and the build matrix does not run; in `na-real3` (https://github.com/sankalphs/lci-difftest/actions/runs/51379503305) a list of folders is empty.

**Likely cause:** `internal/expr/rewrite.go:wildcards`. It replaces `X.*` with a plain `fromJSON('[...]')` literal and continues the chain only over parentheses that hold the filter alone (`(X.*).name`, #214). With an operator or `case()` between the filter and the closing parenthesis the literal is an ordinary array for `arrayProperties` (its `.name` is null), for an index and for the next `.*`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all na-min-filterop   # pushes fx/na-min-filterop, runs lci, compares
# or by hand
git clone -q -b fx/na-min-filterop https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/na-min-filterop
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). On 5b2d0a9 (without the two `case()` lines, which it refuses) `and`, `gate` and `srv` are as on GitHub, so these are main only; `or`, `index` and `star` are wrong there too.

## 2. A part of an expression that calls `hashFiles()` gets none of lci's GitHub rules: `fromJSON(format('{"os":"{0}","lock":"{1}"}', runner.os, hashFiles('lock'))).*` is the object, not its values (cache key `Object`, wrong `if:`)

- Key na2, fixture `na-min-hashcall`. OS: linux.
- Duplicate check: #213 (closed) is the same function `skipEval`, for compares and `toJSON`; the filter, index, join, key case and key order forms are not in it and still fail.

Minimal workflow (fixture `na-min-hashcall`):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{cfg: {small: [1, 2], none: [9]}}]}}
    env: {PATHS: '{"go":"go.sum","js":"none.lock"}'}
    steps:
      - uses: actions/checkout@v4
      - env:
          A: ${{ join(fromJSON(format('{{"os":"{0}","lock":"{1}"}}', runner.os, hashFiles('none.lock'))).*, '-') }}
          B: ${{ join(fromJSON(format('[{{"n":"go","h":"{0}"}},{{"n":"js"}}]', hashFiles('none.lock'))).*.n, '-') }}
          C: ${{ join(matrix.cfg[hashFiles('go.sum') != '' && 'small' || 'none'].*, ' ') }}
          D: ${{ toJSON(fromJSON(format('{{"os":"{0}","arch":"x","lock":"{1}"}}', runner.os, hashFiles('none.lock')))) }}
          E: ${{ toJSON(fromJSON(format('["{0}"]', hashFiles('none.lock'))).nope) }}
          F: ${{ join(fromJSON(format('{{"Lock":"a","lock":"{0}"}}', hashFiles('none.lock')))) }}
          G: ${{ join(fromJSON(format('{{"os":"{0}","lock":"{1}"}}', runner.os, '')).*, '-') }}
          H: ${{ fromJSON(format('{{"Lock":"a","lock":"b{0}"}}', hashFiles('none.lock'))).LOCK }}
          I: ${{ toJSON(fromJSON(format('[[1,2],["{0}"]]', hashFiles('none.lock'))).*[0]) }}
          J: ${{ toJSON(fromJSON(format('[1.5,"{0}"]', hashFiles('none.lock')))[0.5]) }}
          K: ${{ toJSON(fromJSON(format('{{"1":"one{0}"}}', hashFiles('none.lock')))[1]) }}
          L: ${{ join(fromJSON(format('["a","b{0}"]', hashFiles('none.lock'))), fromJSON('[]')) }}
          M: ${{ fromJSON(format('["a","b{0}"]', hashFiles('none.lock')))[env.IDX] }}
          IDX: '1'
        run: |
          for k in A B C D E F G H I J K L M; do echo "DIFF::$k=$(echo ${!k})"; done
      - if: contains(fromJSON(format('{{"go":"{0}","js":"{1}"}}', hashFiles('go.sum'), hashFiles('none.lock'))).*, '')
        run: echo "DIFF::missing-lock=ran"
```

**Expected (GitHub)** and **actual (lci)**, https://github.com/sankalphs/lci-difftest/actions/runs/51279020439:

| marker | GitHub | lci |
|---|---|---|
| A `join(fromJSON(format(..hashFiles..)).*, '-')` | `Linux-` | `Object` |
| D `toJSON(fromJSON(format(..)))` | keys in the order of the text | keys sorted |
| E `.nope` of an array | `null` | `[ null ]` |
| F `join()` of an object | empty | `Object` |
| H keys that differ in case, `.LOCK` | `b` (the last) | `a` or `b`, changes from run to run |
| I `.*[0]` | `[ 1, "" ]` | `[ 1, 2 ]` |
| K `[1]` on an object with the key `1` | `"one"` | `null` |
| L `join(list, fromJSON('[]'))` | `a,b` | `aArrayb` |
| M `[env.IDX]`, null there (a step does not see its own `env:`) | `a` | empty |
| step `if: contains(fromJSON(..hashFiles..).*, '')` | runs | skipped |
| `fromJSON(format('["a","b{0}"]', hashFiles('no')))[env.I]` with `I: '1'` in the job `env:` | `b` | step fails: "an array or object is not a string" |

The last row is from fixture `na-min-hashindex` (https://github.com/sankalphs/lci-difftest/actions/runs/51380257365), where the same two indexes without `hashFiles` are right in lci. B, C, G and J agree. Without `hashFiles()` in the part (marker G) lci is right.

So a cache key that is built this way is the text `Object` for every lock file (a stale cache hit, false green), and a guard for a missing lock file does not run. The realistic workflow `na-real3` (https://github.com/sankalphs/lci-difftest/actions/runs/51379503305) has it: the step "Every package with a lock" runs in lci although one lock is missing (GitHub skips it).

**Likely cause:** `internal/expr/rewrite.go:skipEval` returns true for each part that calls `hashFiles`, to avoid a second walk of the workspace; then `wildcards`, `arrayProperties`, `floatIndexes`, `stringIndexes`, `joinCall`, `fromJSONCall` and `orderedJSON` leave the part to act. #213 is the same place for a compare and for `toJSON` (fixed there). A fix for all: evaluate each `hashFiles(...)` call once, before the rewrites, and put its result into the text as a literal, where it is certain to be evaluated.

A random test (each scalar in a generated expression replaced by the same value through `hashFiles`) changes the result of 12.5 % of the expressions (5,983 of 47,622); all that were read fall into the rows above.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all na-min-hashcall   # pushes fx/na-min-hashcall, runs lci, compares
# or by hand
git clone -q -b fx/na-min-hashcall https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/na-min-hashcall
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has the same results except G (`-Linux`) ; H changes from run to run, so it is not main only.

## 3. A job with an infinite or NaN number in its contexts (`matrix: {tol: [0.5, .inf]}`, `.nan`, a call input `limit: .inf`) runs green in lci; on GitHub the runner is lost and the job fails after about 45 minutes

- Key na3, fixture `na-min-matrixinf`. OS: linux.
- Duplicate check: none found ("infinity", ".inf", "nan", "1e400" with "matrix"). #822 is about `fromJSON` on the server, #592 about literals that GitHub refuses.

Minimal workflow (fixture `na-min-matrixinf`):

`.github/workflows/main.yml`:

```yaml
on: push
jobs:
  test:
    strategy: {fail-fast: false, matrix: {tol: [0.5, .inf, .nan, '.inf', '${{ Infinity }}']}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::leg${{ strategy.job-index }}=${{ matrix.tol }}"'}]
  nested:
    strategy: {matrix: {cfg: [{max: -.inf}]}}
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::nested=${{ matrix.cfg.max }}"'}]
  call:
    uses: ./.github/workflows/c.yml
    with: {limit: .inf}
  after:
    needs: [test, nested, call]
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::results=${{ join(needs.*.result, '' '') }}"'}]
```

`.github/workflows/c.yml`:

```yaml
on: {workflow_call: {inputs: {limit: {type: number}}}}
jobs:
  c:
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::call=${{ inputs.limit }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51379785657. `test (0.5)` and `test (.inf)` (the string) end in a few seconds. The legs with a number that is not finite (`.inf`, `.nan`, `${{ Infinity }}`), `nested` (`-.inf` inside an object) and `call / c` (a number input) do nothing: at the last check, about 4 minutes later, they were still "in progress" (a normal leg takes 3 seconds; the same legs of `na-inf` hung for at least 17 minutes). In the two older runs named below, which have ended, such a leg is `failure` after 45 minutes, without a log, with the annotation

> The hosted runner lost communication with the server. Anything in your workflow that terminates the runner process, starves it for CPU/Memory, or blocks its network access can cause this error.

It is not a random failure of a runner: https://github.com/sankalphs/lci-difftest/actions/runs/51281120348 (ended; `na-s2`, a matrix with `${{ Infinity }}`; the repeat https://github.com/sankalphs/lci-difftest/actions/runs/51377374312 hangs in the same leg), https://github.com/sankalphs/lci-difftest/actions/runs/51281114445 (ended; `na-places`, `.inf`, `-.INF`, `.nan`) and https://github.com/sankalphs/lci-difftest/actions/runs/51376956895 (`na-inf`: only the legs `inf`, `ninf`, `nan` and `over`, which is `1e400`, hang; the legs with a date, a large integer, a list and an object passed).

**Actual (lci):** all jobs are green in about a second, with no gap or warning (`DIFF::leg1=Infinity`, `leg2=NaN`, `nested=-Infinity`, `call=Infinity`, `results=success success success`): false green for a workflow that costs 45 minutes per leg on GitHub.

**Likely cause:** nothing checks for it: `internal/planner/matrix.go` (matrix values) and the reader of call inputs keep the number. GitHub sends the contexts to the runner as JSON, which has no such number; the guess is that the runner cannot read the job message (not verified, GitHub gives no log). lci could report a gap or an error that names the value; quotes (`'.inf'`) are the way out. A number in a step `env:`, `with:` or an expression result is a string there and works on GitHub.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all na-min-matrixinf   # pushes fx/na-min-matrixinf, runs lci, compares
# or by hand
git clone -q -b fx/na-min-matrixinf https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/na-min-matrixinf
lci run --json --os-policy strict --no-cache
```
A GitHub run of it takes about 45 minutes.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 runs the `.inf`, `.nan` and `1e400` legs green too (`na-inf`), so this is not a regression.

## 4. (main only for `working-directory`) (low) Blanks around a literal `working-directory:` or `shell:` of a composite action step, and around `working-directory: ${{ ' app ' }}` in a workflow, are trimmed; GitHub fails the step (false green)

- Key na4, fixture `na-min-litexpr`. OS: linux.
- Duplicate check: #332 (closed) asked for the trim in workflow files; #455 (closed) is the evaluated `shell:`. Neither looks at composite actions or folded literals.

Minimal workflow (fixture `na-min-litexpr`):

`.github/workflows/main.yml`:

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: wd, continue-on-error: true, working-directory: "${{ ' app ' }}", run: cat WHERE}
      - {id: plain, continue-on-error: true, working-directory: ' app ', run: cat WHERE}
      - {id: env, env: {V: "${{ ' v ' }}"}, run: 'echo "DIFF::wf_env=[$V]"'}
      - {id: c, uses: ./.github/actions/c}
      - run: 'echo "DIFF::wf_wd=${{ steps.wd.outcome }}"; echo "DIFF::wf_plain=${{ steps.plain.outcome }}"; echo "DIFF::act_out=[${{ steps.c.outputs.o }}]"'
```

`.github/actions/c/action.yml`:

```yaml
name: c
outputs:
  o: {value: "${{ ' v ' }}"}
runs:
  using: composite
  steps:
    - {id: wd, continue-on-error: true, shell: bash, working-directory: "${{ ' app ' }}", run: cat WHERE}
    - {id: sh, continue-on-error: true, shell: "${{ ' bash ' }}", run: 'true'}
    - {id: plain, continue-on-error: true, shell: bash, working-directory: ' app ', run: cat WHERE}
    - {id: env, shell: bash, env: {V: "${{ ' v ' }}"}, run: 'echo "DIFF::act_env=[$V]"'}
    - {id: runx, shell: bash, run: "${{ ' echo \"DIFF::act_run=ran\"' }}"}
    - {shell: bash, run: 'echo "DIFF::act_wd=${{ steps.wd.outcome }}"; echo "DIFF::act_shell=${{ steps.sh.outcome }}"; echo "DIFF::act_plain=${{ steps.plain.outcome }}"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51280740394: `act_wd=failure`, `act_plain=failure`, `act_shell=failure`, `wf_wd=failure`; only the plain literal of a workflow step is trimmed (`wf_plain=success`).

**Actual (lci):** all five are `success`.

**Likely cause:** `internal/runner/step.go:workingDirShown` trims each value without `${{` (the fix of #332). That is right for a literal in a workflow file. It is not right in a composite action (`lr.frame != nil`), and not for an expression of one string literal, which the loader has already folded into its text (`foldLiterals`), so the `${{` is gone. `shell:` goes through `internal/shell/command.go:Resolve`, which trims; `ResolveValue` (#455) knows the rule for expressions only.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all na-min-litexpr   # pushes fx/na-min-litexpr, runs lci, compares
# or by hand
git clone -q -b fx/na-min-litexpr https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/na-min-litexpr
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 fails the three `working-directory` steps as GitHub does (it also failed `wf_plain`, #332), so that part is main only. `act_shell` is `success` there too.

## Comment candidates

- `na_c917.md`: `.*` after an index, `case()` or a path behind parentheses is sorted too.
- `na_c81.md`: more JSON text that the runner accepts (`{"a": ,}`).
- `na_c406.md`: `-0` returned by `&&`/`||` is still `0`.

## Realistic workflows

| fixture | planted bugs | result |
|---|---|---|
| `na-real1` (matrix from a script) | `matrix.svc.py == 3.10` with a number: prints `3.1`, two legs fail | GitHub: found. lci: the plan job fails before it (na1) |
| `na-real2` (release gate with version strings) | no changelog entry for the version without `-rc.1` | GitHub: gate fails. lci: gate skipped, run green (na1) |
| `na-real3` (monorepo filter) | the package `ui` has no lock file | found on both; `dirs` empty (na1), `all_locked` runs and `locks` wrong (na2) |

## Matched

- Local: about 600,000 generated expressions with the runner rules and 240,000 with the server rules, then 480,000 more with each without filters and `hashFiles`, 60,000 operator chains with blanks and line breaks. Left after na1, na2, #917 and #406: only #913 (arguments that GitHub evaluates eagerly) and #963 (K sign) on the server.
- GitHub, runner places (`na-r1`, `na-r2`, 3,170 expressions in step `env`, `run`, composite `with`/`env`/`outputs.value`/inner `if`, step `if`, job `outputs`, job `env`): equal, except `github.event.repository.private`/`topics` (null in lci: environment, needs the API).
- GitHub, server places (`na-s1`, `na-s2`, matrix `include`, call `with`, `workflow_call` outputs, workflow `env`, job `if`, job `name`): equal except the key order of `toJSON(matrix.x)` (ADR 0117), `<` in a call output (#914) and the lost runner (na3).
- Numbers and characters (`na-agg`): 6,000 JSON numbers, 1,500 literals, 1,500 number texts with four compares, 5,419 pairs of letters for `==`/`startsWith`/`contains`, 2,000 `<`, about 14,000 characters through `toJSON`/`fromJSON`, on runner and server: only #963.
- Values of 33 kinds in `continue-on-error`, `timeout-minutes`, `working-directory`, `env`, `run`, `name`, `if`, composite `with`/`outputs`, job `outputs`, call `outputs` (`na-types`): equal except na4 and #406.
- `na-places`: 44 kinds of YAML scalars as matrix values and a matrix from a job output, 15 odd output names, 23 typed call inputs with defaults, `strategy`/`job`/`runner`/`github.event`/`vars`, each with 20 operations: 2,326 of 2,327 markers equal (the other one is an effect of the harness, see below); also `run-name`, `concurrency`, `runs-on`, `timeout-minutes`, job `continue-on-error`, container `image`/`env`/`options`, `defaults.run`, `strategy` from expressions, and a matrix whose legs are all excluded.

## Ruled out or not verified

- `na-places`, markers `V_b_1`/`V_b_2`: four legs run on both sides, three with the same name; the harness keeps one of them. No difference.
- `hashFiles` patterns were not repeated (PM did 3,400 against `@actions/glob`).
- Not run: `workflow_dispatch` inputs (push events only), services from expressions, environment `url`.
- na3: why the runner is lost (no log exists), and the end of the minimal run and of `na-inf` (still in progress at the last check; two older runs with the same values ended as failure).
- Linux only.

## Filing (orchestrator)
- na1 #1068, na2 #1069, na4 #1070; comments on #917 and #81. na_c406 not posted (repeats the comment that is there). na3 #1082, filed after run 51379785657 ended (all five legs failed after 45 minutes). na2 H: `a` in 5 of 8 runs on main, 8 of 8 on 5b2d0a9.
