# Findings: prefix i (local actions and reusable workflows, in depth)

lci versions: Windows `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64)`; WSL `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4, same tree)`.

Steps to reproduce (all findings): from `D:\Coding\lci-difftest`, run `python harness/difftest.py all <fixture>`, then read `out/<fixture>/report.md`.
By hand: clone branch `fx/<fixture>` of sankalphs/lci-difftest and run `lci run --json --os-policy strict --no-cache`.



---

## 1. A `node20` action runs on Node 20; GitHub runners now force it onto Node 24

- OS: both
- Fixture: `i-min-node20` (also `i-js-io`, `i-js-exit`, `i-js-post`)

```yaml
# .github/actions/v20/action.yml
runs:
  using: node20
  main: main.js        # console.log(`DIFF::node_major=${process.versions.node.split(".")[0]}`)
# workflow
jobs:
  v:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/v20
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647069755): `node_major=24`. The log has `##[warning]Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: ./.github/actions/v20, actions/checkout@v4.` (changelog 2025-09-19 "deprecation of node 20 on GitHub Actions runners").
- Actual (lci): `node_major=20` on Windows and Linux. lci picks node 20 from its tool cache, with no warning.
- Likely cause: `internal/runner/action.go:418` `nodeMajor` and `actionNode` (action.go:426) use the major of `runs.using` as it is. ADR 0043 says "a node of the major of `runs.using`", which was right before the runner change. The runner now forces node20 actions onto Node 24 (see the warning above and the linked changelog for the opt-out). lci has no such mapping.
- Duplicate check: searched "node24 node20 forced", "Node.js 24 node20 action" on sankalphs/lci and Sathvikar01/lci: no match. #66 (Sathvikar01) is the earlier "use the major of runs.using" fix.

## 2. `GITHUB_ACTION_PATH` / `github.action_path` of a local action drop the `./` segment

- OS: both
- Fixture: `i-min-action-path` (also `i-comp-deep`: every level of a 3-level composite)

```yaml
# .github/actions/ap/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::ap_env=${GITHUB_ACTION_PATH#"$GITHUB_WORKSPACE"}"
# workflow step
      - uses: ./.github/actions/ap
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47646458950 and https://github.com/sankalphs/lci-difftest/actions/runs/47647470200): the path is the workspace joined with the `uses:` text as written: `/home/runner/work/x/x/./.github/actions/ap` on Linux, `D:\a\x\x\./.github/actions/ap` on Windows (mixed separators). The same for `github.action_path` and for nested composites (`/./.github/actions/l2`).
- Actual (lci): `<workspace>/.github/actions/ap` (Linux), `<workspace>\.github\actions\ap` (Windows). The path is cleaned.
- Impact: low. Scripts that compare or print the path, or build `${{ github.action_path }}/..` strings, see another text.
- Likely cause: `internal/runner/action.go:184` `dir := filepath.Join(root, filepath.FromSlash(a.Dir))`. `filepath.Join` cleans `./` and converts slashes. The runner does `Path.Combine(workspace, "./.github/actions/ap")` with no clean.
- Duplicate check: searched "action_path", "GITHUB_ACTION_PATH": only #687 and #726 (Sathvikar01, closed, other topics).

## 3. A node action inside a composite action gets no `GITHUB_ACTION_PATH`; GitHub gives it the composite's path

- OS: both
- Fixture: `i-min-node-in-composite-ap` (also `i-comp-js`)

```yaml
# .github/actions/wrap/action.yml
runs:
  using: composite
  steps:
    - uses: ./.github/actions/js     # node24; prints path.relative(GITHUB_WORKSPACE, GITHUB_ACTION_PATH) or "unset"
      with: { tag: nested }
# workflow
      - uses: ./.github/actions/js     # direct call
      - uses: ./.github/actions/wrap   # nested call
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647089163): the direct call prints `direct_ap=unset` (as #687 says). The nested call prints `nested_ap=.github/actions/wrap`: the node action inherits the `GITHUB_ACTION_PATH` of the composite that calls it.
- Actual (lci): `nested_ap=unset`.
- Likely cause: `internal/runner/action.go:479-480` (`runNode`): "GITHUB_ACTION_PATH is for composite actions only: a node action does not get it (#687)". The fix for #687 drops the variable also when `lr.frame != nil`. Run steps in a composite get `lr.frame.path` (`internal/runner/step.go:305-306`); a node main in a frame should get the same value.
- Duplicate check: #687 (Sathvikar01, closed) is the standalone case. No issue covers the nested case.

## 4. `needs.*` gives the needed jobs in a random order; GitHub uses the order of `needs:`

- OS: both
- Fixture: `i-min-needs-star-order` (also `i-reuse-graph`)

```yaml
jobs:
  zeta:  { ..., outputs: { v: zeta } }    # three jobs, each with output v = its name
  alpha: { ..., outputs: { v: alpha } }
  mid:   { ..., outputs: { v: mid } }
  after:
    needs: [mid, zeta, alpha]
    steps:
      - shell: bash
        run: echo "DIFF::needs_star=${{ join(needs.*.outputs.v, ',') }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647084962): `mid,zeta,alpha` on both OSes (the order of the `needs:` list). In `i-reuse-graph` (https://github.com/sankalphs/lci-difftest/actions/runs/47646771940), `join(needs.*.result, ',')` is also in `needs:` order.
- Actual (lci): the order changes from run to run. Six runs of the same commit on Windows gave `mid,zeta,alpha` 3 times, `alpha,mid,zeta` once, and `zeta,alpha,mid` twice. The harness run gave `alpha,mid,zeta` on Linux. In `i-reuse-graph`, Windows and Linux gave two different orders, and neither was the `needs:` order.
- Impact: only order-free uses (`contains(needs.*.result, 'failure')`) are safe. `join(needs.*.result, ',')` differs (i-reuse-graph), and so does any positional use (`needs.*.outputs.x[0]`, a `join` into a file name or cache key).
- Repeat: one harness run can match by chance (the second run 47647474215 matched). Run lci several times on one clone: `git clone -b fx/i-min-needs-star-order https://github.com/sankalphs/lci-difftest.git ns && cd ns && for i in 1 2 3 4 5 6; do lci run --json --os-policy strict --no-cache; done`, and read `DIFF::needs_star=` in the step logs.
- Likely cause: `internal/expr/rewrite.go:1154-1156` (`wildcards`): "A value that is not JSON data (a needs entry) is left to act". act then walks the needs Go map, whose order is random. Other objects use `filterStart` (rewrite.go:1388), which sorts the keys; that is not the GitHub order either for `needs`.
- Duplicate check: searched "needs.* order", "object filter order", "needs result order" on both repos. No match (#60 Sathvikar01 is about matrix legs that write the same output). Overlap: child g reported the same bug as `findings/g.md` finding 1 (`g-min-needs-order`); file one issue.

## 5. A call job skipped by `if: false` still lists the jobs of the called workflow

- OS: both
- Fixture: `i-min-skipped-call` (also `i-reuse-types` `skipcall`)

```yaml
jobs:
  skipcall:
    if: false
    uses: ./.github/workflows/callee.yml    # one job `inner` (os matrix)
  after:
    needs: skipcall
    if: always()
    ...
      - run: echo "DIFF::skipcall=${{ needs.skipcall.result }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647078821): one skipped job `skipcall`. The called workflow is not expanded. `needs.skipcall.result` is `skipped`.
- Actual (lci): `skipcall` (skipped) and also `skipcall / inner` (skipped, `skip:if-false`). With 2 called jobs (`i-reuse-types`) lci lists `skipcall / show` (`skip:if-false`) and `skipcall / second` (`skip:needs-skipped`), and `skipcall` itself gets `skip:needs-skipped`, not `skip:if-false`. `needs.skipcall.result` matches (`skipped`).
- Impact: low. Extra skipped jobs in the result and in `--per-job` lists.
- Likely cause: `internal/workflow/call.go` `expandJobs` expands a call before its `if:` is known; the called jobs take the caller's `if:` (call.go:14-17).
- Design note: ADR 0078 says the called jobs become `<job>/<called job>` with the caller's `if:`, so this listing may be by design. The orchestrator decides.
- Duplicate check: related to #39 (skipped matrix job expanded per leg) and #36 (failed call reported `skip:if-false`), but neither covers a call skipped by its own `if:`.

## 6. `X.*` on `inputs`, `env`, `matrix` and step outputs sorts the keys; GitHub keeps the declaration or write order

- OS: both
- Fixture: `i-star-order`
- Note: this may be the design of ADR 0117 ("a context that holds a decoded object still sort[s]"), which names `toJSON` key order. `X.*` order is not named there. The orchestrator decides. The `needs.*` case (finding 4) is random, not sorted, so it is a bug in any case.

```yaml
jobs:
  star:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest], zk: [z], ak: [a] } }
    runs-on: ${{ matrix.os }}
    env: { ZENV: zenv, AENV: aenv }
    steps:
      - id: mstep
        shell: bash
        run: |
          echo "v=mout" >> "$GITHUB_OUTPUT"
          echo "zo=1" >> "$GITHUB_OUTPUT"
          echo "ao=2" >> "$GITHUB_OUTPUT"
      - uses: ./.github/actions/ins      # composite, inputs zz, aa, mm (defaults z1, a1, m1): join(inputs.*, ',')
      - shell: bash
        run: |
          echo "DIFF::step_outputs_star=${{ join(steps.mstep.outputs.*, ',') }}"
          echo "DIFF::matrix_star=${{ join(matrix.*, ',') }}"
          echo "DIFF::job_env_star=${{ join(env.*, ',') }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647478704): `inputs_star=z1,a1,m1`, `job_env_star=zenv,aenv`, `matrix_star=ubuntu-latest,z,a`, `step_outputs_star=mout,1,2`. `join(steps.*.outputs.v)` is in step order (`zout,aout,mout`), and lci matches that one.
- Actual (lci): `a1,m1,z1`, `aenv,zenv`, `a,ubuntu-latest,z`, `2,mout,1` (sorted by key).
- Likely cause: `internal/expr/rewrite.go:1388` `filterStart` sorts the keys of `map[string]any` and `map[string]string`. The contexts are Go maps, so the declaration order is lost before the filter.
- Duplicate check: searched "object filter order", "needs.* order" on both repos: no match. ADR 0117 / #588 cover `toJSON` key order only.

## 7. A literal expression of the wrong type in `with:` of a reusable call passes; GitHub rejects the workflow

- OS: both
- Fixtures: `i-min-call-strnum`, `i-min-call-strbool` (also `i-reuse-badexprnum`, `i-reuse-badexprbool`)

```yaml
# callee.yml: on.workflow_call.inputs: need (string, required), num (number, default 1), flag (boolean, default false)
jobs:
  call:
    uses: ./.github/workflows/callee.yml
    with:
      need: x
      num: ${{ '12' }}        # i-min-call-strnum
      # flag: ${{ 'true' }}   # i-min-call-strbool
```

- Expected (GitHub): startup failure, no job runs.
  - https://github.com/sankalphs/lci-difftest/actions/runs/47647795293: `The workflow is not valid. .github/workflows/caller.yml (Line: 8, Col: 12): Unexpected value '12'`
  - https://github.com/sankalphs/lci-difftest/actions/runs/47647801415: `The workflow is not valid. .github/workflows/caller.yml (Line: 8, Col: 13): Unexpected value 'true'`
- Actual (lci): the run passes (exit 0 on Windows and Linux). `call / show` runs and succeeds. This is a false green: `lci push` would post success for a commit that GitHub cannot run.
- Likely cause: `internal/workflow/call.go:520-525` `literalFits` returns true for every value that contains `${{`. GitHub folds an expression with no context (a literal) before the run and checks its type: a string into `number` or `boolean` fails. A number into `string` is fine (`strnum: ${{ 3 }}` in `i-reuse-types` ran on GitHub).
- Related, smaller: `flag: ${{ 1 }}` (`i-min-call-numbool`, https://github.com/sankalphs/lci-difftest/actions/runs/47647806763) and `num: ${{ true }}` (`i-min-call-boolnum`, https://github.com/sankalphs/lci-difftest/actions/runs/47647811805) fail on GitHub at run time (run `failure`, `evaluate reusable workflow inputs: .github/workflows/caller.yml (Line: 8, Col: 13): Unexpected value '1'`). lci also fails (exit 2, `config.expression_invalid`), but its error says `.github/workflows/caller.yml:18`. The caller has 8 lines; 18 is the line of job `show` in `callee.yml`.
- Runtime values (`num: ${{ needs.pre.outputs.s }}` with `abc`, `flag: ${{ needs.pre.outputs.t }}` with `yes`, `i-reuse-runtime-badnum`, https://github.com/sankalphs/lci-difftest/actions/runs/47647817068): GitHub fails both calls; `needs.<call>.result` is `failure|failure` in lci too. Only the call-job rows differ (#36).
- Duplicate check: searched "reusable input type expression", "Unexpected value", "literalFits" on both repos. Close match: Sathvikar01#683 (closed) "Computed reusable-workflow inputs bypass the declared type" (`${{ 123 }}` and `${{ 'bogus' }}` into a boolean). Its fix now rejects a number into a boolean and a non-numeric string, but a string that looks like the type (`'12'` into number, `'true'` into boolean) still passes, while GitHub rejects every string. Also the fix rejects at plan time with exit 2, where GitHub rejects only literals at startup and the rest at run time. #68 (Sathvikar01) is the plain-literal check.

## 8. A called job under a caller matrix gets the caller's `strategy` (`job-total`, `fail-fast`); GitHub gives it its own

- OS: both
- Fixture: `i-reuse-callmatrix2` (the harness does not compare these markers because of the #37 names; read by hand)

```yaml
# caller.yml
jobs:
  call:
    strategy:
      fail-fast: false
      matrix: { os: [ubuntu-latest, windows-latest], n: [1, 2] }
    uses: ./.github/workflows/callee.yml
    with: { os: ${{ matrix.os }}, n: ${{ matrix.n }} }
  callok:
    strategy:
      matrix: { os: [ubuntu-latest, windows-latest] }
    uses: ./.github/workflows/callee.yml
    with: { os: ${{ matrix.os }}, n: 3 }
# callee.yml: job inner, no strategy, runs-on: ${{ inputs.os }}
      - run: echo "DIFF::inner_${{ inputs.n }}=${{ github.job }}|${{ toJSON(matrix) }}|${{ strategy.job-total }}|${{ strategy.fail-fast }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47647482689, job logs): `inner_1=inner|null|1|true`, `inner_2=inner|null|1|true`, `inner_3=inner|null|1|true`. The called job has no strategy, so it is one job with the default `fail-fast: true`, and `matrix` is null.
- Actual (lci, Windows and Linux): `inner_1=inner|{}|4|false`, `inner_2=inner|{}|4|false`, `inner_3=inner|{}|2|true`. The called job sees the caller's `job-total` and `fail-fast`. `matrix` is `{}`, not `null`.
- Impact: `strategy.job-total`, `strategy.job-index` and `strategy.fail-fast` in a callee are wrong. `needs.<call>.result` and outputs match.
- Likely cause: `internal/workflow/call.go:345-346`: `if call.Matrix { c.Strategy = caller.Strategy }`. The caller's strategy is copied to the called job to expand the legs, so the called job's `strategy` context comes from the caller.
- Duplicate check: #37 is the job name under a caller matrix, not the contexts. Searched "job-total reusable", "strategy caller matrix called job": no match.

## Ruled out (not reported)

- Exit-code lists (`failing exit codes`): GitHub logs `Process completed with exit code N` for a failed run step inside a composite, and lci's result has no top-level exit code for it (i-comp-deep, i-comp-misc). For node actions GitHub logs no exit-code line, while lci records the code (i-js-exit, i-js-post). Harness noise; outcomes, conclusions and step lists match.
- Call-job rows (`caller.yml/<call>: only in lci`, `<call> / <job>` names under a caller matrix): known #36 (failed call reported `skip:if-false`) and #37 (name under caller matrix). Skipped called jobs per leg (`failcall / never (os)`): #39.
- A caller matrix whose callee job has its own `strategy` is not expanded (`unsupported:reusable-workflow`, i-reuse-callmatrix). Declared in `internal/workflow/call.go:20-24` (`matrixCallable`) and listed as a gap, so `post`/`push` refuse success (ADR 0090). A supported caller matrix (i-reuse-callmatrix2): `needs` results and outputs match; the callee markers are not compared by the harness (#37 names), and a check by hand gives finding 8.
- Static bad calls (missing required input, `num: abc`, `flag: 'yes'`, undeclared input, missing required secret): GitHub `startup_failure` (message not read), lci `config.workflow_invalid` with the GitHub-style message. Match (the only "diff" is lci error vs 0 GitHub jobs).
- `pre:` of a local node action is not run on GitHub and not in lci (ADR 0043). Match.
- i-min-needs-star-order second run (47647474215) matched by chance; the order is random (finding 4).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| i-js-io | 2 diffs (finding 1) | 2 diffs (finding 1) | 47646454965 |
| i-js-exit | 2 diffs (exit-code noise) | 2 diffs (same) | 47646755267 |
| i-js-post | 1 diff (exit-code noise) | 1 diff (same) | 47646759253 |
| i-comp-deep | 13 diffs (finding 2; exit-code noise) | 13 diffs (same) | 47646458950 |
| i-comp-js | 4 diffs (finding 3) | 4 diffs (finding 3) | 47646763988 |
| i-comp-misc | 1 diff (exit-code noise) | 1 diff (same) | 47647044520 |
| i-reuse-types | 5 diffs (finding 5; call rows) | 5 diffs (same) | 47646462797 |
| i-reuse-graph | 10 diffs (finding 4; #36/#39 rows) | 10 diffs (same) | 47646771940 |
| i-reuse-callmatrix | 7 diffs (declared gap) | 7 diffs (same) | 47647049709 |
| i-reuse-callmatrix2 | 8 diffs (#36/#37 rows; finding 8 by hand) | 8 diffs (same) | 47647482689 |
| i-reuse-noreq | 1 (both reject: match) | 1 (same) | 47647438414 |
| i-reuse-badnum | 1 (both reject: match) | 1 (same) | 47647443464 |
| i-reuse-badbool | 1 (both reject: match) | 1 (same) | 47647448724 |
| i-reuse-undecl | 1 (both reject: match) | 1 (same) | 47647452602 |
| i-reuse-badsecret | 1 (both reject: match) | 1 (same) | 47647456528 |
| i-reuse-badexprnum | 6 diffs (finding 7) | 6 diffs (same) | 47647461232 |
| i-reuse-badexprbool | 1 diff (finding 7: other line rejected) | 1 diff (same) | 47647465531 |
| i-reuse-runtime-badnum | 4 diffs (#36 rows only) | 4 diffs (same) | 47647817068 |
| i-star-order | 4 diffs (finding 6) | 4 diffs (same) | 47647478704 |
| i-min-node20 | 1 diff (finding 1) | 1 diff | 47647069755 |
| i-min-action-path | 2 diffs (finding 2) | 2 diffs | 47647470200 (first try 47647074003) |
| i-min-node-in-composite-ap | 1 diff (finding 3) | 1 diff | 47647089163 |
| i-min-needs-star-order | MATCH (by chance) | MATCH (first run 47647084962: 1 diff, finding 4) | 47647474215 |
| i-min-skipped-call | 1 diff (finding 5) | 1 diff | 47647078821 |
| i-min-call-strnum | 2 diffs (finding 7) | 2 diffs | 47647795293 |
| i-min-call-strbool | 2 diffs (finding 7) | 2 diffs | 47647801415 |
| i-min-call-numbool | 1 diff (finding 7, wrong line) | 1 diff | 47647806763 |
| i-min-call-boolnum | 1 diff (finding 7, wrong line) | 1 diff | 47647811805 |

Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.
Harness note: `git push` of a fixture branch and `git clone` / `gh api` failed at random several times (exit 1 / 128); a retry worked each time.
