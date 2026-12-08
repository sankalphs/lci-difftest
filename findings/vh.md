# VH: local reusable workflows in depth (lci 5b2d0a9)

Area: `uses: ./.github/workflows/x.yml` inputs, secrets, outputs, structure. Judged by step markers, job/run results, and
refused vs accepted. Tools: `findings/vh_gen.py` (writes `fixtures/vh-fuzz1`, `fixtures/vh-fuzz2`), `findings/vh_tool.py`
(copy of yb_tool with `--parallel 1` and one worker; per-case temp repos without a remote, so `github.repository` is
empty there). lci version: `lci 0.0.0-dev+5b2d0a9` on Windows and WSL.

## 1. A called workflow that declares a secret named `GITHUB_TOKEN` (any case) runs in lci; GitHub refuses the workflow

- OS: both. Severity: medium (false green: lci runs and passes, GitHub starts no job).
- Minimal fixture: `fixtures/vh-min-ghtoken` (branch `fx/vh-min-ghtoken`); also vh-fuzz1 c23 and vh-fuzz2 c23b (`github_token`).
- Minimal workflow:

```yaml
# .github/workflows/lib.yml
on:
  workflow_call:
    inputs:
      os: {type: string, required: true}
    secrets:
      GITHUB_TOKEN:
        required: false
jobs:
  show:
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::ran=yes"
# .github/workflows/ci.yml
on: push
jobs:
  call:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    uses: ./.github/workflows/lib.yml
    with:
      os: ${{ matrix.os }}
```

- Steps: `python harness/difftest.py all vh-min-ghtoken`.
- Expected (GitHub): run `failure` with no jobs, annotation: `error parsing called workflow ".github/workflows/c23.yml" ->
  "./.github/workflows/_c23.yml" (source branch with sha:...) : secret name `GITHUB_TOKEN` within `workflow_call` can not be
  used since it would collide with system reserved name`. Runs: c23
  [48081499705](https://github.com/sankalphs/lci-difftest/actions/runs/48081499705), c23b (`github_token`)
  [48082451817](https://github.com/sankalphs/lci-difftest/actions/runs/48082451817), minimal ci.yml [48083156416](https://github.com/sankalphs/lci-difftest/actions/runs/48083156416) (sha 7a3506d3, 0 jobs, same annotation).
- Actual (lci, Windows and Linux): exit 0, `ok: true`; the called job runs (`DIFF::ran=yes`).
- Controls (match): a callee secret `GITHUB_X` is accepted by both (c23c); an input named `GITHUB_TOKEN` is accepted by
  both (c23d); a caller `secrets: {GITHUB_TOKEN: x}` to a callee that does not declare it is refused by both (c22).
- Likely cause: the `on.workflow_call.secrets` declaration check in `internal/workflow` (load of the `workflow_call`
  trigger, `Trigger.Secrets` in `types.go:98`; `checkCall` in `call.go:162` checks only the call; lines at 5b2d0a9). No reserved-name check:
  `grep "reserved"` in `internal/` gives nothing on main either.
- Duplicate check: "GITHUB_TOKEN reserved", "reserved secret name", "secret name GITHUB_TOKEN", "workflow_call secrets
  GITHUB_TOKEN" on sankalphs/lci and Sathvikar01/lci: no match (closest #173, #272: other topics).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vh-fuzz1 (22 case files, vh_tool) | 9 cases differ: finding 1 (c23); #235 (c12); #100 (c21); #36 (c01); #184 (c07); #82 (c13, `${{ 010 }}`); both refuse (c11 fixture fault `length()`, c22, c28) | same |
| vh-fuzz2 (12 case files, vh_tool) | 5 cases differ: finding 1 (c23b); #235 (c12c, c12d); #36 comment form (c11 `emp`, c12b); c11 also `cr` (Windows host only, see Ruled out); c45 MATCH after the lci secret file was added | 4 (no `cr` diff) |
| vh-min-ghtoken | finding 1 (lci runs `call / show (windows-latest)`, GitHub 0 jobs) | finding 1 (ubuntu leg) |
| vh-min-callout | #36 comment (skipout, windows leg); objout/outerr `after` is ubuntu-only (strict skip), checked on Windows in vh-fuzz1/2 | #235, #100, #36 comments; crout `after` skipped (needs the windows-latest job, strict) |
| vh-fuzz3 (4 case files, vh_tool) | c51, c52: #36 comment (nested call); c50, c53 MATCH (c50 GitHub markers needed a manual log fetch) | same |

## Comment candidates

- **#235** (job output object/array): the same for a `workflow_call` output. `value: ${{ fromJSON('{"k":1}') }}` or
  `${{ fromJSON('[1,"a"]') }}`: GitHub fails the call (`needs.call.result` = `failure`, `needs.call.outputs` = `{}`, run
  `failure`, no annotation on the run page); lci passes the call with the JSON text (`{"jsobj": "{\"k\":1}", "plain":
  "p"}`, result `success`). Runs c12c [48082452302](https://github.com/sankalphs/lci-difftest/actions/runs/48082452302),
  c12d [48082452386](https://github.com/sankalphs/lci-difftest/actions/runs/48082452386), minimal `vh-min-callout`
  objout.yml [48083167250](https://github.com/sankalphs/lci-difftest/actions/runs/48083167250) (Linux). Both hosts. Same code path: the call result job gets its outputs from `jobOutputs`
  (`internal/runner/leg.go:316` at 5b2d0a9, `expr.InterpolateString`). Scalars (`${{ 1 == 1 }}`, `${{ false }}`, `${{ 1.50 }}`,
  `${{ 12345678901234567890 }}`) match: `"true"`, `"false"`, `"1.5"`, `"1.23456789012346E+19"` (c12a).
- **#100** (failed job output drops all outputs): the same for a `workflow_call` output. `bad: ${{ fromJSON(jobs.a.outputs.x)
  }}` (x = `notjson`) and `good: ${{ jobs.a.outputs.x }}`: both fail the call (`needs.call.result` = `failure`), GitHub
  `needs.call.outputs` = `{}`, lci keeps `good` = `notjson`. Run c21
  [48081499716](https://github.com/sankalphs/lci-difftest/actions/runs/48081499716), minimal `vh-min-callout` outerr.yml
  [48083167104](https://github.com/sankalphs/lci-difftest/actions/runs/48083167104) (Linux). Both hosts. Same function `jobOutputs` (`leg.go:316` at 5b2d0a9).
- **#36** (outputs of a failed call lost; the comment there on empty outputs): when every called job is skipped, GitHub still
  evaluates the `workflow_call` outputs, also non-empty ones: `o: x-${{ jobs.a.outputs.x }}` gives `x-` and `lit: literal`
  gives `literal` (`needs.call.result` = `skipped` on both). lci gives `{}`: the call result job is skipped
  (`callConclusion`, `internal/runner/runner.go:992` at 5b2d0a9, "skipped when none ran"; lci lists the call job as `skip:needs-skipped`), so no output is evaluated. So the cause is
  not only the empty-value filter. Run c01 [48081499935](https://github.com/sankalphs/lci-difftest/actions/runs/48081499935),
  minimal `vh-min-callout` skipout.yml [48083167611](https://github.com/sankalphs/lci-difftest/actions/runs/48083167611) (both hosts). Also: an empty output (`emp`, c11) and `${{ null }}` (c12b) are dropped
  from `needs.call.outputs` (GitHub `""`): c11 [48082451917](https://github.com/sankalphs/lci-difftest/actions/runs/48082451917),
  c12b [48082452694](https://github.com/sankalphs/lci-difftest/actions/runs/48082452694) (the case already in the #36 comment).
  Nested form (vh-fuzz3, both hosts): a middle workflow calls a leaf whose only job is skipped (c51) or fails (c52); a
  sibling job of the middle workflow with `needs: n`, `if: always()` reads `needs.n.outputs.o` (leaf output value
  `leafout-${{ jobs.n.outputs.o }}`): GitHub `leafout-` (skipped) / `leafout-vv` (failed), lci empty. The top caller sees
  `{"mo": "", "no": "leafout-", "nr": "skipped"}` (GitHub) against `{"nr": "skipped"}` (lci) for c51, and
  `{"mo": "", "no": "leafout-vv", "nr": "failure"}` against `{}` for c52. Runs c51
  [48083503914](https://github.com/sankalphs/lci-difftest/actions/runs/48083503914), c52
  [48083503867](https://github.com/sankalphs/lci-difftest/actions/runs/48083503867).

## Notes

- Closed issues fixed after 5b2d0a9 (so still seen on this build): #131, #173, #175, #261, #311. Secret mappings in
  my cases use literal values (#173).
- Not re-run (already decided): depth limit (#136, GitHub allows 10 levels); `timeout-minutes`/`continue-on-error` on a
  calling job (refused on both sides, YB b11-b20).
- `fixtures/vh-fuzz1`, `vh-fuzz2`, `vh-fuzz3` hold the published files. Warning: `python findings/vh_gen.py` with no
  argument (or `vh-fuzz1`) now writes ALL cases with the fixed c11/c13 (no `length()`, no `${{ 010 }}`) into vh-fuzz1, so it
  no longer equals `fx/vh-fuzz1`; do not regenerate vh-fuzz1. `vh_gen.py vh-fuzz2` / `vh-fuzz3` write only their sets. `fixtures/vh-fuzz2/.lci.yml` + `vh.env` (dummy secrets for lci, c45) were added
  after the publish; GitHub used repo secrets VH_TOK/VH_TOK2 with the same dummy values (deleted after).
- Parallel rule: the harness ran `vh-min-ghtoken` and `vh-min-callout` with the lci default parallel (tiny fixtures,
  2-4 jobs). `difftest.json` with `--parallel 1` was added to both after the publish (not on the branches). vh_tool runs
  used `--parallel 1`.
- Task items not re-run here, and what covers them: wrong type passed (#70 literal, #183 run time); undeclared input
  (YB b40, refused by both); `on: [push, workflow_call]` (WA wa-dual); caller `strategy.matrix` + `uses:` (WA, #37,
  #71, #412); caller-level `permissions`/`concurrency` (#205, #196); caller `env` not passed and `github.workflow`,
  `github.job`, `github.workflow_ref`, `GITHUB_WORKFLOW_REF` in the callee (YB c21, checked in a real clone, depth 1
  only; not re-tested here); job names `caller / called-job` (#37, YB c29).
- Marker check: in every case listed under "Checked and matching", GitHub, Windows and Linux have the same number of
  markers (more than 0), or both sides refuse the file.
- Calling-job ids are case-insensitive in `needs` and `needs.<id>` on both (c19 `Call-Me`, `needs: call-me`).

## Checked and matching

vh-fuzz1 / vh-fuzz2, both hosts (GitHub runs on `fx/vh-fuzz1` sha 56c659b9d8, `fx/vh-fuzz2` sha 503d31cde4):

- Falsy `with:` values against defaults (c05): `s: ''`, `b: false`, `n: 0`, `${{ '' }}`, `${{ false }}`, `${{ 0 }}`
  replace defaults `dflt`/`true`/`7`; block scalars `|` (keeps final newline) and `>-`; quoted blanks; unset typed
  inputs `""`/`false`/`0`; `toJSON(inputs)`; `inputs.b && 'T' || 'F'`.
- Required inputs given falsy literals: string `''` (c06), boolean `false`, number `0` (c40): accepted by both.
- Required secret given `''` (c08) or `${{ secrets.UNSET }}` (c09): accepted by both, length 0.
- Secret name case (c10): mapping key `TOK` for declared `tok`, `other` for declared `Other`; `secrets.tok`, `secrets.TOK`,
  `secrets['Tok']`, `secrets.OTHER` all read the value. `secrets: inherit` (c45, repo secrets VH_TOK/VH_TOK2): declared
  `vh_tok` and undeclared `VH_TOK2` readable in the callee. Two-level mapping with case changes `MID` -> `Mid` ->
  `LEAF` -> `secrets.Leaf` (c46, literal value).
- Callee job `continue-on-error: true` failing (c02): `needs.call.result` success, failed job output kept, `jobs.f.result`
  `success`, a callee job that needs it runs.
- Callee job ids equal to caller job ids (c18): a failing caller `build` and the callee `build`/`deploy` stay apart
  (`needs.build` in the callee = callee job; caller `fin` sees `failure-success-outer`).
- Caller + 5 levels (c20): input chain `top-a-b-c-d`, output passed up all levels, `github.job` = `leaf`, an undeclared
  output name is `null`.
- Workflow output strings (c11, fixed in vh-fuzz2): multi-line heredoc (`l1\nl2\n`), blanks kept (` pad `), JSON with
  escaped quotes, `fromJSON(...).a[1]`, literal text around `${{ }}`, a block-scalar `value: |`, a dash job id
  `jobs.b-c`, `inputs.*` in a callee job output, output name `Up` read as `up`, undeclared output `null`.
- `jobs` references in output values (c44): `format('jobs.a ''{0}''', ...)` (literal kept), `jobs.a.outputs['x']`,
  `jobs['a']['outputs']['x']`, computed key `jobs[format('{0}', 'a')]`, two expressions in one value,
  `contains(jobs.*.result, 'success')`, `format('}}{0}', ...)`, `toJSON(jobs.b.outputs)`, plain text `jobs.a.outputs.x`,
  `${{jobs.a.outputs.x}}` without blanks.
- Number inputs (c13 with: literals, c14 defaults): `010` -> 10, `-010` -> -10, `1.0` -> 1, `1.0e2` -> 100, `1E3` -> 1000,
  `0.1`, `0.30000000000000004` -> 0.3, `3.14159265358979323846` -> 3.14159265358979, `12345678901234567890` ->
  1.23456789012346E+19, `100000000000000000000000` -> 1E+23 (toJSON and format); `inputs.n1 == 10`.
- String input defaults that are YAML numbers/booleans/null (c17): `5` "5", `true` "true", `1.50` "1.5", `010` "10",
  `~` "", `0x1F` "31". Boolean `with: b: True` accepted as true by both (c15).
- Callee reserved-looking names: secret `GITHUB_X` (c23c) and input `GITHUB_TOKEN` (c23d) accepted by both.
- Nested call seen by sibling jobs of the middle workflow (c50): `needs.n.result`/`needs.n.outputs.o` of a nested
  call job, middle outputs `jobs.n.outputs.o`, `jobs.n.result`, `jobs.s.outputs.r`; leaf job id equal to the nested
  calling job id (`call / n / n`). A later caller job with `strategy.matrix` from `fromJSON(needs.call.outputs.list)`
  and `runs-on` from a call output (c53).
- Refused by both: a caller `secrets: {GITHUB_TOKEN: ...}` (c22, GitHub startup_failure), a callee job that needs a
  job that exists only in the caller (c28), `length()` (not a GitHub function; c11 in vh-fuzz1).

## Ruled out

- c07 (required string input from `${{ needs.pre.outputs.none }}` where the output is unset): GitHub `""`, lci `null`:
  #184 (a string input keeps a null value).
- c13 in vh-fuzz1 (`with: n7: ${{ 010 }}`): lci refuses the leading-zero number literal, GitHub gives 10: #82.
- c11 `cr` on the Windows host only: a job output written as `cr=a\r\n` is `a\r` on GitHub ubuntu and in lci on Linux,
  `a` in lci on Windows (the ubuntu leg runs on the Windows host). See crout.yml in vh-min-callout for the GitHub
  windows-latest value: GitHub gives `a` there (crout.yml [48083167145](https://github.com/sankalphs/lci-difftest/actions/runs/48083167145): `cr_u` `"a
"`, `cr_w` `"a"`), so lci on Windows matches a Windows runner. Host substitution, not a bug.
