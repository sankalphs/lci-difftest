# Findings: prefix i (local actions and reusable workflows, in depth)

lci versions: Windows `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64)`; WSL `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4, same tree)`.

Steps to reproduce (all findings): from `D:\Coding\lci-difftest`, run `python harness/difftest.py all <fixture>`, then read `out/<fixture>/report.md`.
By hand: clone branch `fx/<fixture>` of sankalphs/lci-difftest and run `lci run --json --os-policy strict --no-cache`.

(Sections are added below as fixtures finish.)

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
- Likely cause: `internal/runner/action.go:418` `nodeMajor` and `actionNode` (action.go:426) use the major of `runs.using` as it is. ADR 0043 says "a node of the major of `runs.using`", which was right before the runner change. The runner now maps node20 to node24 (opt-out env `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION=true`). lci has no `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24` / opt-out handling (grep finds none).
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
- Impact: `join(needs.*.result)`, `contains(needs.*.result, ...)` are fine, but any positional use (`needs.*.outputs.x[0]`, `join` into a file name or cache key) is not stable.
- Likely cause: `internal/expr/rewrite.go:1154-1156` (`wildcards`): "A value that is not JSON data (a needs entry) is left to act". act then walks the needs Go map, whose order is random. Other objects use `filterStart` (rewrite.go:1388), which sorts the keys; that is not the GitHub order either for `needs`.
- Duplicate check: searched "needs.* order", "object filter order", "needs result order" on both repos. No match (#60 Sathvikar01 is about matrix legs that write the same output).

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
