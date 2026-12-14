# QA: local actions (`uses: ./path`) and their metadata file

lci build: main 138b83f2 (Windows `lci`, WSL `~/.local/bin/lci`). Regression check: a 5b2d0a9 build on the Windows clones of
`qa-min-deprtype` and `qa-min-author` gives the same result as main, so neither finding is "(main only)".

Method: the runner's own reader (`actions/runner` `src/Runner.Worker/ActionManifestManager.cs`, `ActionRunner.cs` and
`action_yaml.json`) was compared with `internal/workflow/action.go` and `internal/runner/action.go`. Every case has its
own action directory, `continue-on-error: true` and an `always()` outcome step, so a load failure does not hide markers.

## 1. action.yml input `deprecationMessage` that is a number, boolean, sequence or mapping runs in lci; GitHub fails the step at action load (false green)

- OS: both (Windows and WSL). lci: main 138b83f2 (5b2d0a9 the same). Severity: medium (a broken action is green
  locally; on GitHub every step that uses it fails, also when the input is not given).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49326767314 (minimal), also
  https://github.com/sankalphs/lci-difftest/actions/runs/49326089862 (`qa-meta1`, cases `dm_num`, `dm_bool`, `dm_seq`,
  `dm_map`, `dm_numw`).
- Minimal fixture: `qa-min-deprtype` (one action per case; `str` is the control with `deprecationMessage: '5'`).

```yaml
# .github/actions/num/action.yml   (same for: true, [a], {a: b})
name: a
description: d
inputs:
  old:
    description: d
    deprecationMessage: 5
runs:
  using: node24
  main: index.js
# .github/workflows/t.yml (step)
- id: num
  continue-on-error: true
  uses: ./.github/actions/num
  env: { QA_CASE: num }
```

- Repro: `lci run --json --parallel 1` in a clone of branch `fx/qa-min-deprtype` (Windows or WSL).
- Expected (GitHub, both OSes): the step fails before node starts. `DIFF::num.outcome=failure`, no `ran` marker. Log:
  `##[error]System.ArgumentException: Unexpected type 'NumberToken' encountered while reading 'input deprecationMessage'. The type 'StringToken' was expected.`
  then `##[error]Failed to load <workspace>/./.github/actions/num/action.yml`. The other cases give `BooleanToken`,
  `SequenceToken` and `MappingToken`. `deprecationMessage: '5'` (quoted) runs.
- Actual (lci, both hosts): the action runs, `DIFF::num.ran=yes`, `outcome=success`, run `ok: true`. With
  `with: { old: v }` lci warns `Input 'old' has been deprecated with message: 5`.
- Why: the runner's schema has `input` as a loose mapping of `any`, so a typed scalar keeps its type, and
  `ConvertInputs` calls `AssertString("input deprecationMessage")` on the value. A sequence or mapping fails the same way.
- Likely cause: `internal/workflow/action.go:485` takes any scalar text as the message and skips a non-scalar;
  `nullValue` (`internal/workflow/action.go:138`) checks only null values (the #585 fix). A typed number/boolean scalar
  (runner rules, ADR 0147) and a sequence or mapping should fail the load with the runner's message.
- Duplicate check: #585 (closed) covers only `deprecationMessage: ~`. No issue for other types.

## 2. (low) action.yml root `author:` that is a mapping or a sequence fails the step in lci; GitHub ignores the key and runs the action (false red)

- OS: both. lci: main 138b83f2 (5b2d0a9 the same). Severity: low (false red; such files are rare).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49326781071 (minimal), also
  https://github.com/sankalphs/lci-difftest/actions/runs/49326089862 (`qa-meta1`, cases `au_map`, `au_seq`).
- Minimal fixture: `qa-min-author` (`str` is the control with `author: me`).

```yaml
# .github/actions/map/action.yml   (same for author: [me])
name: a
description: d
author: {name: me}
runs:
  using: node24
  main: index.js
```

- Repro: `lci run --json --parallel 1` in a clone of branch `fx/qa-min-author`.
- Expected (GitHub, both OSes): the action runs, `DIFF::map.ran=yes`, `outcome=success`, no annotation. The runner's
  `action-root` schema has no `author` property; it is a loose key of type `any`, and `ActionManifestManager` ignores
  every root key except `name`, `description`, `inputs`, `outputs` and `runs`.
- Actual (lci, both hosts): the step fails, `outcome=failure`:
  `##[error]Failed to load <workspace>/./.github/actions/map/action.yml` and
  `##[error]config.workflow_invalid: .github/actions/map/action.yml:3: cannot unmarshal !!map into string`
  (`!!seq` for the sequence).
- Likely cause: `readActAction` (`internal/workflow/action.go:67`) decodes the file into act's `model.Action`, whose
  `Author string` field (`internal/act/model/action.go:94`) refuses a mapping or sequence. `dropBranding`
  (the #586 fix) removes only `branding`; `author` needs the same treatment.
- Duplicate check: none. Same root cause family as #586 (closed, `branding: ""`).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qa-meta1 (24 cases) | diffs: dm_num/bool/seq/map/numw, au_map/au_seq, plugin, dock_noimg, dockfile, tok | same, dockfile Linux | 49326089862 |
| qa-min-deprtype | diffs (num, bool, seq, map, numw) | same | 49326767314 |
| qa-min-author | diffs (map, seq) | same | 49326781071 |
| qa-min-deprwarn | MATCH (markers); annotations differ | MATCH; annotations differ | 49326794611 |
| qa-min-dockimg | diff (noimg) | diff (noimg) | 49326806377 |

## Comment candidates

- **#678** (checked on main 138b83f2): the same pattern for a local docker action without `runs.image` (fixture
  `qa-min-dockimg`, run https://github.com/sankalphs/lci-difftest/actions/runs/49326806377, both OSes). action.yml
  `name: a`, `description: d`, `runs: { using: docker }`. GitHub fails the step at action load on ubuntu-latest and
  windows-latest, before Docker is used: `action.yml (Line: 4, Col: 3): There's not enough info to determine what you
  meant. Add one of these properties: args, entrypoint, env, image, main, post, post-entrypoint, pre, pre-entrypoint,
  steps`, then `Value cannot be null. (Parameter 'You are using a Container Action but an image is not provided in
  <path>/action.yml.')` and `Failed to load <path>/action.yml` (`DIFF::noimg.outcome=failure`). lci (Windows and WSL)
  skips the step as `unsupported:docker-action` (`outcome=skipped`), run `ok: true` with gap
  `action:./.github/actions/noimg`. The runner's `ConvertRuns` refuses a docker action without `image` on every OS, so
  this broken action is a gap in lci, not a failure.

- **#99** (checked on main 138b83f2): runner-made warnings of local actions still differ from GitHub, both OSes
  (fixtures `qa-min-deprwarn`, run https://github.com/sankalphs/lci-difftest/actions/runs/49326794611, and `qa-meta1`,
  run https://github.com/sankalphs/lci-difftest/actions/runs/49326089862):
  - `deprecationMessage: ''` with the input given: GitHub warns `Input 'old' has been deprecated with message: ` (empty
    message); lci gives no warning (`internal/runner/action.go:363` skips an empty message). The runner stores every
    string message (`ActionManifestManager.ConvertInputs`).
  - `with: { OLD: v }` for the declared input `old` with a deprecation message: GitHub gives no warning, because the
    runner's `Deprecated` map is a plain case-sensitive `Dictionary` looked up by the `with:` key; lci warns
    `Input 'OLD' has been deprecated with message: use new` (it matches with `ordinal.Fold`). The input value itself is
    matched without case on both sides.
  - Order: GitHub writes the deprecation warning first, then `Unexpected input(s) 'bogus', valid inputs are ['old']`;
    lci writes them the other way round (`internal/runner/action.go:357-366`).
  - A node action with `post:`: GitHub repeats both warnings in the post step (the runner's `ActionRunner` checks the
    inputs again for each stage); lci gives them only at the main step (`internal/runner/action.go:1183` writes the
    post's input warnings to `io.Discard`).
  - No lci annotation for: a directory with no `action.yml`, `action.yaml` or `Dockerfile` (GitHub: `Can't find
    'action.yml', 'action.yaml' or 'Dockerfile' under '<path>'. Did you forget to run actions/checkout before running
    your local action?`); a `post-if: 'success('` that does not parse (GitHub: `The template is not valid. ...
    ParseException: Unexpected end of expression: '('. ...` in the post step). In both cases the step result matches
    (failure).

## Notes

- The non-string `deprecationMessage` finding is in the area of closed #585 (null `deprecationMessage`), and the root
  `author:` finding is in the area of closed #586 (`branding: ""`). They are other values and another key that those
  fixes did not cover, so they are written as new findings; they can be comments on #585 and #586 instead.
- The 5b2d0a9 check ran on Windows only, for `qa-min-deprtype`, `qa-min-author` and `qa-min-deprwarn` (same markers as
  main). WSL and `qa-min-dockimg` were not run on 5b2d0a9.
- `runs: { plugin: checkout }` (no `using`) in a local action: GitHub runs the runner's built-in checkout plugin
  (the step logs `Syncing repository: sankalphs/lci-difftest`, `git clean -ffdx`, `git reset --hard HEAD`) and passes;
  lci fails the step with no annotation. Plugin actions are an undocumented runner feature, so this was not written
  as a finding (case `plugin` in `qa-meta1`).
- The harness annotation compare (`o_annot_cmp.py`) is set-based and compares full paths, so most "only" rows in
  `qa-meta1` are path noise; the real differences were read from the logs.
- Free commit memory before the runs: 19126 and 19075 MB. WSL worked.

## Checked and matching

GitHub = lci (Windows and WSL), runs 49326089862 and 49326794611:
- `deprecationMessage: 'use new'` (control) warning text; `DeprecationMessage:` (key in other case) warns.
- `Unexpected input(s) 'x', valid inputs are ['old']` text for a node and a composite action.
- `inputs: !!map` (tag on a mapping) and `steps: !!seq` (tag on a sequence): both run (only scalar tags are refused).
- `using: COMPOSITE` runs on both OSes.
- An output with an unknown key (`foo:`) on a node and on a composite action: the step fails on both (text differs:
  GitHub `Unexpected value 'foo'`, lci `Unknown Property foo`; #167 family, not reported).
- A directory with only a README: the step fails on both.
- `post-if: 'success('`: the post step fails on both, the job fails on both.
- A node action post runs and prints its marker; the main step outcome of every deprecation case.

## Ruled out

- `tok` (`default: ${{ github.token }}`): GitHub `set=true`, lci `set=false`. lci has no token without a
  GITHUB_TOKEN secret (ADR 0034, ADR 0082, #272). Only set/length was printed.
- `dockfile` (directory with only a `Dockerfile`): GitHub builds and runs it on ubuntu-latest and fails on
  windows-latest (`Container action is only supported on Linux`); lci gives `unsupported:docker-action` on both
  (ADR 0002; Windows #179).
- Not tested again (covered by XL, YG, UL, VJ, WI, SZ, TA): `INPUT_` names, input default contexts, `post-if` forms,
  `runs.main` path forms, node12/16/20, `using` case, BOM/tabs/anchors/duplicate keys, `action.yml` beside
  `action.yaml`.
