# XL findings: local actions (`uses: ./.github/actions/<x>`), action.yml metadata and inputs

lci version (both hosts): `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d29ff15b44fcfcb9d2f125b6fd0efc, 2026-12-06T21:12:29Z, go1.27.4)`.

Tools: `findings/xl_gen.py` (writes xl-fuzz1/xl-fuzz2), `findings/xl_tool.py` (per-file lci runs, GitHub
collection, compare), `findings/xl_brief.py <fx>` (compact diff), `findings/xl_mins.py` (writes the xl-min-*
fixtures), `findings/xl_one.py <fx> <wf>` (one file, step results).

Reproduce any xl-min fixture: `python harness/difftest.py all <fixture>` from `D:\Coding\lci-difftest`.

## 1. A `with:` key that is the empty string runs; GitHub refuses the workflow file (false green)

- OS: both. Fixture: `xl-min-emptykey` (also `xl-fuzz1` `with_emptykey.yml`).
- Minimal workflow (`.github/actions/e` is a node24 action with input `a`):

```yaml
name: emptykey
on: push
jobs:
  t:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/e
        env: { XL: e }
        with:
          "": x
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745020653): the run fails with no jobs:
  `Invalid workflow file: .github/workflows/with_emptykey.yml#L1 (Line: 16, Col: 11): Unexpected value ''`
  (text from the xl-fuzz1 run https://github.com/sankalphs/lci-difftest/actions/runs/47743497114, same file).
- Actual (lci, Windows and WSL): exit 0, `ok: true`, the job `t` passes on each host leg. No validation error.
- Likely cause: `internal/act/schema/schema.go:388-395`. The mapping check reads only `LooseValueType`; it never
  checks `LooseKeyType`. `step-with` in `internal/act/schema/workflow_schema.json:1896-1898` has
  `"loose-key-type": "non-empty-string"`, so an empty key passes.
- Same cause in action.yml (fixture `xl-min-emptykey2`, compared per file with
  `findings/xl_tool.py local|wsl|gh` and `xl_brief.py`, policy host, both hosts):
  - `inputs: {"": {description: d}}` in a node action
    (GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47746557728): GitHub fails the step,
    `action.yml (Line: 4, Col: 3): Unexpected value ''` / `Failed to load ...action.yml`, outcome `failure`.
    lci runs the action, outcome `success`.
  - a composite step with `with: {"": x}` (GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47746557768):
    GitHub `action.yml (Line: 8, Col: 9): Unexpected value ''`, outcome `failure`. lci runs it and only warns
    `Unexpected input(s) '', valid inputs are [a]`, outcome `success`.
  - step `env: {"": x}` (https://github.com/sankalphs/lci-difftest/actions/runs/47746556194): MATCH. Both refuse
    the file (lci: `env: Unexpected value ''`; env keys have their own check).
  - The action.yml `inputs` mapping also has `non-empty-string` keys in `internal/act/schema/action_schema.json`.
- Duplicates: none exact. Close: #162 (empty values pass: shell '', id '', uses '', ...; not empty keys),
  Sathvikar01/lci#864 (workflow_dispatch accepts an empty input identifier; same class).
- Worth an issue: yes (false green; small fix in the schema check).

## 2. `inputs` context keys are lower-cased; GitHub keeps the case of the `with:` key or the declared name

- OS: both. Fixture: `xl-min-inputcase` (also `xl-fuzz1` `inputs.yml`, 9 cases).
- Minimal workflow and action:

```yaml
# .github/actions/c/action.yml
name: c
description: d
inputs:
  My-Input: { description: d, default: dflt }
  foo: { description: d }
runs:
  using: composite
  steps:
    - shell: bash
      env: { J: "${{ toJSON(inputs) }}" }
      run: python -c "import os,json;print('DIFF::keys='+json.dumps(sorted(json.loads(os.environ['J']))))"
# .github/workflows/inputcase.yml (matrix ubuntu-latest + windows-latest)
      - uses: ./.github/actions/c
        with:
          FOO: a
          Zzz: b
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745009974): `DIFF::keys=["FOO", "My-Input", "Zzz"]`.
  A given input keeps the case of its `with:` key (`FOO`, also for the declared `foo`); a default keeps the
  declared case (`My-Input`, `CamelCase`, `Ünï`); an undeclared key keeps its case (`Zzz`).
- Actual (lci, both hosts): `DIFF::keys=["foo", "my-input", "zzz"]`.
- Same cause, smaller text difference: the `Unexpected input(s)` warning. GitHub (xl-fuzz1 run
  https://github.com/sankalphs/lci-difftest/actions/runs/47743505783): `Unexpected input(s) 'zzz', 'Zzz2', 'with key', 'a-b.c', valid inputs are ['foo', 'My-Input', ...]`
  (with: order, original case, names quoted, declaration order). lci: `Unexpected input(s) 'a-b.c', 'with key', 'zzz', 'zzz2', valid inputs are [2digit, camelcase, ...]`
  (sorted, lower case, not quoted). With no declared inputs GitHub prints `valid inputs are ['']`, lci `[]`.
- The values and the `INPUT_*` env names of node actions match (xl-fuzz1 `ienv` markers). Only the key case
  in `toJSON(inputs)` / object iteration and the warning text differ.
- Likely cause: `internal/runner/shim.go:86` (`in[strings.ToLower(k)]`), `internal/workflow/action.go:220`
  (`Name: strings.ToLower(name)`), warning text at `internal/runner/action.go:227-239`.
- Duplicates: none on sankalphs/lci. Close: Sathvikar01/lci#547 (case-sensitivity mismatches in checkout with:).
  #239 (unicode case fold) is a different cause.
- Worth an issue: yes, low.

## 3. Composite output declared without `value:` is set to ""; GitHub has no such key

- OS: both. Fixture: `xl-min-outnoval` (also `xl-fuzz2` `round2.yml` marker `r2outs`).

```yaml
# .github/actions/o/action.yml
name: o
description: d
outputs:
  x: { description: d }
  y: { description: d, value: yv }
runs:
  using: composite
  steps:
    - shell: bash
      run: echo hi
# workflow step (matrix ubuntu-latest + windows-latest)
      - id: o
        uses: ./.github/actions/o
      - shell: bash
        env: { J: "${{ toJSON(steps.o.outputs) }}" }
        run: python -c "import os,json;print('DIFF::outputs='+json.dumps(json.loads(os.environ['J']),sort_keys=True))"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745480551): `DIFF::outputs={"y": "yv"}`.
- Actual (lci, both hosts): `DIFF::outputs={"x": "", "y": "yv"}`.
- In xl-fuzz2 (https://github.com/sankalphs/lci-difftest/actions/runs/47745143573) the inner step also writes
  `x=fromstep` to GITHUB_OUTPUT: GitHub `toJSON(steps.r_outnoval.outputs)` is `{}`, lci has `x` (the marker shows
  `{` because lci's JSON has more than one line). `steps.<id>.outputs.x` is "" on both sides.
- Likely cause: `internal/workflow/action.go:223-225` keeps every declared output (`out.Value` ""), and
  `internal/runner/action.go:334` sets each one. GitHub skips outputs without a value.
- Duplicates: none. #233 (composite outputs see inner GITHUB_ENV) is a different cause.
- Worth an issue: yes, low.

## 4. `runs.using` is case-insensitive in lci; GitHub on Linux fails `using: Node24`

- OS: linux (Windows matches: GitHub Windows also runs `Node24`).
- Fixture: `xl-min-usingcase` (also `xl-fuzz1` `meta_mn_using_NODE24.yml`).

```yaml
# .github/actions/upper/action.yml
name: upper
description: d
runs:
  using: Node24
  main: index.js
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745005360): ubuntu leg step fails:
  `##[error]An error occurred trying to start process '/home/runner/actions-runner/cached/2.338.2/externals/Node24/bin/node' ... No such file or directory`
  (`DIFF::upper.outcome=failure`). The Windows leg runs it (case-insensitive file system), `success`.
- Actual (lci, WSL): the action runs, `DIFF::upper.ran=yes`, `DIFF::upper.outcome=success`.
- Likely cause: `internal/workflow/action.go:165` (`strings.ToLower(head.Runs.Using)`) and
  `internal/act/model/action.go:25`. GitHub accepts the value case-insensitively but uses the given text in the
  node path, so it fails only on Linux.
- Duplicates: none.
- Worth an issue: low (GitHub's behavior is a runner quirk; lci is more lenient on Linux only).

## 5. Absolute `runs.main` is joined under the action directory; GitHub runs the absolute path

- OS: linux (Windows not tested: an absolute Windows path writes outside the workspace on the host).
- Fixture: `xl-min-absmain` (also `xl-fuzz2` `round2_absmain.yml`).

```yaml
# .github/actions/abs/action.yml
name: abs
description: d
runs:
  using: node24
  main: /tmp/xlabs/x.js
# .github/workflows/absmain.yml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p /tmp/xlabs && echo 'console.log("DIFF::ran=yes")' > /tmp/xlabs/x.js
      - id: abs
        uses: ./.github/actions/abs
        continue-on-error: true
      - if: always()
        run: echo "DIFF::outcome=${{ steps.abs.outcome }}"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745473010): `DIFF::ran=yes`, `DIFF::outcome=success`.
- Actual (lci, WSL): node exits 1 (no `ran` marker), `DIFF::outcome=failure`.
- Likely cause: `internal/runner/action.go:519` (`filepath.Join(dir, filepath.FromSlash(script))` gives
  `<action dir>/tmp/xlabs/x.js`). GitHub uses `Path.Combine`, which keeps a rooted path. Pre/post scripts use the
  same call.
- Duplicates: none.
- Worth an issue: low (rare in real actions).

## 6. (low) Runner-made warnings for local actions missing: input `deprecationMessage`, `pre` not supported

- OS: both. Fixture: `xl-min-deprmsg` (also `xl-fuzz1` `meta_mn_depr.yml`, `meta_mn_pre.yml`).

```yaml
# .github/actions/d/action.yml
name: d
description: d
inputs:
  old: { description: d, deprecationMessage: "use new" }
  new: { description: d }
runs:
  using: node24
  main: index.js
# workflow step
      - uses: ./.github/actions/d
        with: { old: x }
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745015395, see
  `out/xl-min-deprmsg/annotations.md`): warning annotation `Input 'old' has been deprecated with message: use new`.
  `report.md` says MATCH because results and markers match; only the annotation differs.
- Actual (lci, both hosts): no warning. lci never reads `deprecationMessage` (no hit in `internal/`).
- Same group: a local node action with `runs.pre` (xl-fuzz1 `meta_mn_pre.yml`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47743506015). GitHub logs a `warning`
  ``pre` execution is not supported for local action from '<path>'`` (two lines). lci logs a `notice`
  `runs.pre is not run: GitHub does not support it for local actions`. Behavior (pre not run, main and post run) matches.
- Likely cause: `internal/workflow/action.go:220` (ActionInput has no deprecation field);
  pre notice in `internal/runner/action.go:385-387`.
- Duplicates: #99 (runner-made annotations missing) lists other runner warnings, not these two.
- Worth an issue: no; a comment on #99.

## Ruled out

- `c_wd.none` (xl-fuzz2) and `m_cstep_wd_expr.wd` (xl-fuzz1): the basename of the workspace is the temp
  directory of `xl_tool.py` (`xl-xxxx`), not `lci-difftest`. Tool artifact.
- `r_docker` (xl-fuzz2): docker action skipped by lci. ADR 0002.
- `with_exprkey` (xl-fuzz1, expression in a with: key): filed as #105.
- `with_objexpr` (xl-fuzz1, `a: ${{ github.event.repository.owner }}`): xl_tool's temp repo has no remote, so
  `repository.owner` is not an object locally. Under the harness clone (`xl-min-ccoe`, step `obj`) it matches:
  `DIFF::obj.o=failure/success` on GitHub and lci (`internal/runner/shim.go:79` refuses arrays/objects).
  GitHub also makes an `error` annotation (`A mapping was not expected`); lci has none (#99 family).
- Composite continue-on-error and failing steps (`xl-min-ccoe`, https://github.com/sankalphs/lci-difftest/actions/runs/47746973837,
  both hosts): all markers MATCH. Checked: inner `continue-on-error` step (`failure/success`, then `success()` step
  runs, `job.status` success), the output value from the step, the composite step outcome; a failing inner step
  (next step skipped, `failure()` and `always()` steps run), the caller with and without `continue-on-error`.
  The harness lists `failing exit codes GitHub=[3, 4, 4] lci=[]`: GitHub logs `Process completed with exit code N`
  for inner composite steps; lci's result has no inner-step exit codes. Results match; not a finding.
  (xl-fuzz2 `c_coe`/`c_fail` did not load on either side: the generator put `success()` in a composite `env:`.)
- `mn_using_node`, `mn_using_node18`, `mn_using_nodeX` (' node24 '), `mn_missing`, `mn_depr` (missing main file):
  outcome markers match (step fails on both); only the error text differs.
- `m_needs`, `c_coe`, `c_fail` and the `defaults` cases (needs/env/steps/vars/secrets/success()/always() in
  action.yml where GitHub does not allow them): both sides refuse the action. lci's text for an unknown
  context in a composite step's `if:` is `Failed to match container-runs: ... Unknown Property steps`
  (misleading; same family as #167, low).
- `with_arr`, `with_obj`, `with_nullwith`, `with_dup`, `with_lit_0b11`, fuzz1 `composite.yml` (duplicate id):
  both refuse the file. lci sometimes names the wrong line (`Unknown Property steps` at line 8); #167.
- Other with: literal types (number, bool, null, 1_000, .inf, .nan, dates, multi-line), defaults (string,
  number, bool, null, hex, multi-line, expression), required inputs, empty vs absent with:, action.yml vs
  action.yaml (both present), unknown keys, missing name/description, branding, pre-if/post-if variants,
  post after failure, composite shell per step, if: with inputs, env levels, working-directory,
  continue-on-error, 3-deep nesting, `./` paths inside a composite, github.action_path / GITHUB_ACTION_PATH
  at each level: MATCH.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xl-fuzz1 (68 files) | inputs.yml case diffs (#2), meta_mn_depr/pre warnings (#6), with_emptykey (#1), ruled-out artifacts | same + meta_mn_using_NODE24 (#4) |
| xl-fuzz2 (4 files) | round2 r2outs (#3), c_wd artifact | same + round2_absmain (#5), round2_docker (ADR 0002) |
| xl-min-usingcase | MATCH | 2 diffs (#4) |
| xl-min-inputcase | 1 diff (#2) | 1 diff (#2) |
| xl-min-deprmsg | MATCH (annotation diff, #6) | MATCH (annotation diff, #6) |
| xl-min-emptykey | only in lci (#1) | only in lci (#1) |
| xl-min-absmain | MATCH (no Windows leg) | 3 diffs (#5) |
| xl-min-outnoval | 1 diff (#3) | 1 diff (#3) |
| xl-min-ccoe | MATCH (exit-code list only, see Ruled out) | MATCH (same) |
| xl-min-emptykey2 (per file) | inkey, cwith: outcome failure vs success (#1); envkey MATCH | same |
