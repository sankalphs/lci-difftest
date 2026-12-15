# QD: data into and out of called workflows (main 138b83f2)

Builds: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. Dummy repo secrets `QD_A` (`qd-dummy-1`, length 10),
`QD_B` (length 13), `QD_C` (length 16) on sankalphs/lci-difftest during the runs; lci got the same values with
`--secret QD_A,QD_B,QD_C` from the environment (WSL through `WSLENV`). A control job (`f09-out.yml/ctl`) printed
`qa10.qb13.qc16` on GitHub and on both lci hosts, so the delivery worked.

## 1. Matrix of reusable-workflow calls: a `workflow_call` output that reads an input whose `with:` value reads `matrix` gives the input default in lci; GitHub: the leg value

- OS: both (Windows and WSL, main 138b83f2). Not a regression: 5b2d0a9 gives the same (`mc_p_Windows=pd`).
- Severity: medium. The caller gets a wrong output value with no error or gap (`ok: true`). A later job that decides
  on it (an `if:`, a deploy target, a version) does other work than on GitHub.
- Minimal fixture: `qd-min-mcout`

```yaml
# .github/workflows/callee.yml
name: callee
on:
  workflow_call:
    inputs:
      p: {type: string, default: pd}
      q: {type: string, default: qd}
      os: {type: string, default: ubuntu-latest}
    outputs:
      p: {value: '${{ inputs.p }}'}          # reads an input whose with: value reads the matrix
      q: {value: '${{ inputs.q }}'}          # with: value without the matrix
      viajob: {value: '${{ jobs.show.outputs.x }}'}
jobs:
  show:
    runs-on: ${{ inputs.os }}
    outputs:
      x: ${{ inputs.p }}
    steps:
      - shell: bash
        run: echo "DIFF::show_${{ inputs.p }}_${{ runner.os }}=${{ inputs.p }}"
# .github/workflows/caller.yml
name: caller
on: push
jobs:
  mc:
    strategy:
      max-parallel: 1
      matrix:
        p: [pa, pbb]
        os: [ubuntu-latest, windows-latest]
    uses: ./.github/workflows/callee.yml
    with:
      p: ${{ matrix.p }}
      q: lit-q
      os: ${{ matrix.os }}
  one:
    uses: ./.github/workflows/callee.yml
    with:
      p: single
  read:
    needs: [mc, one]
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::mc_p_${{ runner.os }}=${{ needs.mc.outputs.p }}"
          echo "DIFF::mc_q_${{ runner.os }}=${{ needs.mc.outputs.q }}"
          echo "DIFF::mc_viajob_${{ runner.os }}=${{ needs.mc.outputs.viajob }}"
          echo "DIFF::one_p_${{ runner.os }}=${{ needs.one.outputs.p }}"
```

- Expected (GitHub): `mc_p=pbb` (the `with:` value of the last call leg), `mc_q=lit-q`, `mc_viajob=pbb`,
  `one_p=single`, on both OS legs of `read`. Run https://github.com/sankalphs/lci-difftest/actions/runs/49439854123
  (job `read (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/49439854123/job/152186372980).
- Actual (lci, Windows and WSL): `mc_p=pd` (the input default); `mc_q=lit-q`, `mc_viajob=pbb`, `one_p=single` match.
  The called jobs themselves see the right `inputs.p` (`show_pa`/`show_pbb` match). Exit 0, `ok: true`, no gap.
  Larger fixture `qd-out3` `o2.yml` (https://github.com/sankalphs/lci-difftest/actions/runs/49439435211): output
  `in: ${{ inputs.nm }}` (`with: nm: mc-${{ matrix.p }}`) GitHub `mc-pbb`, lci `nm-dflt`; `p` GitHub `pbb`, lci `pd`;
  `two: '${{ jobs.a.outputs.safe }}/${{ inputs.p }}/${{ github.event_name }}'` GitHub `safe-v/pbb/push`, lci
  `safe-v/pd/push`; both hosts.
  Same in fixture `qd-min-mcout2` (https://github.com/sankalphs/lci-difftest/actions/runs/49440387168, values from
  job `read (windows-latest)`; the log of `read (ubuntu-latest)` was not available when fetched, twice):
  - a `with:` value that reads the matrix and a `needs` output (`p: ${{ needs.gen.outputs.v }}-${{ matrix.p }}`):
    GitHub `late-pbb`, lci `pd`; an output `${{ inputs.p }}/${{ inputs.q }}/${{ inputs.os }}` GitHub
    `late-pbb/late/windows-latest`, lci `pd/late/ubuntu-latest` (`q` reads only `needs` and is right). Both hosts.
  - a matrix call inside a called workflow (`mid.yml` job `inner` with `matrix: {p: [na, nbb]}` calls the callee;
    `mid` output `${{ jobs.inner.outputs.p }}`): GitHub `nbb`, lci (WSL) `pd`.
- Repro (no secret needed): `python harness/difftest.py all qd-min-mcout` (Linux leg), or `lci run --json --parallel 1`
  in a clone of `fx/qd-min-mcout`. For the Windows leg use `fx/qd-min-mcout2` or `fx/qd-out3` (`o2.yml`), which show
  the difference through the harness unchanged (in `qd-min-mcout` the `one` call runs on ubuntu, so lci skips `read` on Windows).
- Likely cause: the result job of a matrix call (`expandCall`, `internal/workflow/call.go:525`) gets its `inputs`
  from `planner.CallContext(base, jb.j.Call, true)` (`internal/runner/runner.go:671`) with no leg matrix, and
  `callContext` skips a `with:` value that reads the matrix when `c.Matrix == nil` (`internal/planner/plan.go:541`),
  so the input keeps its default. `legBase`/`legContext` (`runner.go:990-1013`), which map `with:` per leg, are not
  used for a `Call.Result` job. GitHub evaluates the outputs of each call leg (with that leg's inputs) and the last
  finished leg wins, as for `jobs.*` outputs.
- Duplicate check: `gh issue list -R sankalphs/lci --state all` titles with matrix + call/output: open #696 (a
  `jobs.<id>.result` output of a matrix call) is a different value with a different cause (all legs' results merged);
  closed #182 (re-evaluated `with:` text, `x-x-`), #412 (`strategy.*` in `with:` for a called job `if:`), #575, #71,
  #37 do not cover outputs that read `inputs`. Sathvikar01/lci: Sathvikar01/lci#222 (closed; jobs of a reusable matrix read outputs of another
  invocation) and Sathvikar01/lci#555 (closed; duplicate legs) are about called jobs, not the call's outputs; Sathvikar01/lci#543 (closed: a `with:` value that reads `matrix` and
  `needs` was left out of the late inputs, same `readsMatrix` branch at `plan.go:541`) is about called jobs at plan
  time, not the call's outputs at run time. Close but different. No match.

## Fixtures

| fixture | windows | linux | GitHub |
|---|---|---|---|
| qd-flow (nested secrets: explicit then inherit, inherit then explicit, inherit of inherit, shadowed and renamed names, composite secret value, case-duplicate secret keys; input defaults that read `inputs`/`vars`/`github`; output from a missing job) | MATCH (only lci caller rows) | MATCH (only lci caller rows) | f01 49437850960, f02 49437850994, f03 49437850871, f04 49437850873, f05 49437850995, f06 49437850896, f07 49437850800, f08 49437848321 (startup_failure), f09 49437850796 |
| qd-load (16 caller files + callees: default/output contexts, output without `value`, Kelvin-sign `with:` key, duplicate-case secret declarations, secret declaration `type:`, input and secret of one name) | per file: all match except `k-l10.yml` (comment candidate #158) | same | l01-l16 runs 49437879213-49437881334; refused callee files k-l01..k-l15 (no k-l08/k-l10/k-l11/k-l16 run) |
| qd-late (callee job `name`, matrix, `timeout-minutes`, `continue-on-error` from inputs fed by `needs` outputs; matrix of calls with `secrets:` from the matrix) | only matrix-call legs comparable: MATCH | MATCH (`late.yml` checked per file) | late 49438757129, mc 49438757153 |
| qd-out2 (workflow_call output values: late input, `JOBS.A`, `['x-y']`, `format('jobs.a ...')`, secret-bearing job output, nested middle output) | o1/o3 not comparable (ubuntu-only `gen`); o2 unsupported (caller matrix + callee strategy, documented) | o1, o3 MATCH | o1 49439159385, o2 49439159354, o3 49439159252 |
| qd-out3 (qd-out2 with a matrix `gen` and a strategy-free callee for the matrix call) | o1, o3 MATCH; o2 3 diffs (matrix-call output reads the input default) | same | o1 49439435291, o2 49439435211, o3 49439435191 |
| qd-decl (18 caller files + callees: `required:` quoted/`yes`/`TRUE`, mapping `description:`, `Required:`/`Value:`/`Type:` key case, `secrets: [s]`, null secret declaration, `with:`/`secrets:` null, empty and `~` mappings) | per file (`with: ~` refused by both): MATCH | refusals match (whole-run refusal, ADR 0135); per-file runs only on Windows | runs 49439444349-49439463295 (d13/d17/d18 startup_failure) |
| qd-min-mcout (matrix-call output reads the input default, minimal) | 1 diff (`mc_p`) when `one` runs on Windows (per-file run) | 1 diff (`mc_p`) | 49439854123 |
| qd-min-mcout2 (scope of the matrix-call output bug: late `with:`, nested matrix call) | 2 diffs (input default in the output); `nested_p` not comparable (callee on ubuntu) | same input-default values (GitHub ubuntu log missing; compared with the Windows leg) | 49440387168 |
| qd-mcenv (matrix call: callee workflow `env:`, job `env:`, step `if: inputs.b`, number/boolean inputs from matrix `include`) | MATCH | MATCH | 49440829993 |

## Comment candidates

- **#158** (checked on main 138b83f2, Windows and WSL): a called workflow whose `on.workflow_call.secrets.<name>` has an
  unknown key (`type: string`) is refused at load by lci (`Unknown Property type`), so `lci run` reports the file in
  `result.invalid_workflows` (`ok: false`, exit 1) even when no workflow calls it. GitHub loads the file on push (no
  failed run for `k-l10.yml`, while each other invalid callee file of the same push got a failed run, e.g. `k-l07.yml`
  https://github.com/sankalphs/lci-difftest/actions/runs/49437869144); GitHub refuses only the call:
  "error parsing called workflow ... k-l10.yml ... (Line: 11, Col: 9): Unexpected value 'type'" (caller `l10.yml`,
  https://github.com/sankalphs/lci-difftest/actions/runs/49437879236). Fixture `qd-load` (`k-l10.yml` + any valid file).
  ```yaml
  on:
    workflow_call:
      secrets:
        s:
          required: false
          type: string
  ```

## Notes

- Rerun of `qd-flow`: create repo secrets `QD_A=qd-dummy-1`, `QD_B=qd-dummy-bb22`, `QD_C=qd-dummy-ccc333x` (all
  three were deleted after the runs; `gh secret list` shows no `QD_*`), and run the harness with the same values in
  the environment and `WSLENV=QD_A/u:QD_B/u:QD_C/u`; `difftest.json` passes `--secret QD_A,QD_B,QD_C`.

- The harness compares jobs by name, so it does not show refused files: GitHub fails a refused caller file alone
  (`startup_failure` or a failed run), and lci refuses the whole run when a valid workflow calls an invalid local
  file (ADR 0135). I compared per-file conclusions from `gh run list` with lci runs of one caller + its callee in a
  fresh repo (`%TEMP%\qd-scratch\qd_tool.py`, deleted at the end).
- GitHub names a matrix job with a `name:` that has no matrix expression the same for every leg (`call / a-late-nm`
  twice); the harness keeps one of them. I read the WSL leg of `late.yml` per file instead.
- `5b2d0a9` was built in `%TEMP%\qd-scratch` (Windows only) to check the matrix-call output bug; both builds were deleted.

## Checked and matching

On both hosts unless noted, against the GitHub runs in the table:

- Nested secrets with repo secrets (lengths printed): explicit `a` then `inherit` (leaf sees only `a`), `inherit`
  then explicit `tok`/`a` (leaf sees `tok`, not the repo secrets), `inherit` of `inherit` (all repo secrets, also
  `secrets.qd_c`), a mapping that shadows a repo secret name (`QD_A: sh`, then `inherit`: leaf `QD_A` length 2), a
  renamed secret then `inherit`. A composite value `'pre-${{ secrets.QD_A }}-post'` is length 19 and masked whole.
  The literal secret `sh` masks `push` inside another value (`d4-pu***-f04`) on both.
- Case-duplicate keys in a call `secrets:` mapping (`tok` and `TOK`): both refuse (`'TOK' is already defined`).
- Input `default:` expressions read the caller's `inputs` (a sibling input of the callee is not seen: `d1-` also
  when `other` is given; a depth-2 leaf default reads the middle workflow's `inputs.m` and `inputs.tag`), `vars`
  (unset, `|| 'fb'`), `github.event_name`.
- `on.workflow_call.outputs` reading a job that does not exist (`n-${{ jobs.nope.outputs.x }}-${{ jobs.nope.result }}`):
  `n--` on both.
- Load checks (each in its own caller file; both refuse): input `default:` with `needs`, `matrix`, `strategy`,
  `jobs`, `runner`, `steps`; output without `value:`; duplicate-case secret declarations; output `value:` with
  `secrets`, `runner`, `strategy`, `matrix`. Both accept: a `with:` key written with the Kelvin sign (U+212A) for
  input `k`; an input and a secret of the same name; an output that reads `vars` (load only: the per-file runs were
  on Windows, where the ubuntu-only `after` jobs of l08/l11/l16 do not run, so their output values were not compared).
- Late inputs (from `needs` outputs) in a called job's `name:`, `strategy.matrix` (`fromJSON(inputs.oslist)`),
  `timeout-minutes`, `continue-on-error`; `needs.call.result` success with a failing continue-on-error callee job
  (WSL, per file; the Windows leg needs the ubuntu-only `gen`).
- Matrix of calls with `secrets: {s: ${{ matrix.p }}-x}` (lengths 4/5), callee `github.job`, called job `name:` and
  `runs-on` from matrix-fed inputs.
- Output values of a call without a matrix: `${{ inputs.nm }}` with a late `nm`, `JOBS.A.OUTPUTS.SAFE`,
  `jobs.a.outputs['x-y']`, `format('jobs.a {0}', ...)` (the `jobs.a` text in the literal stays), mixed text with
  `inputs`/`github`, nested middle output `mid-${{ jobs.inner.outputs.in }}`; a callee job output that holds a
  call-passed literal secret (`q-${{ secrets.s }}`) is dropped on both (`''`), `q-` without the secret.
- Declarations and mappings (qd-decl): both refuse callee `required: 'true'`/`yes`, mapping `description:`,
  `Required:`, `Value:`, `Type:`, `secrets: [s]`, caller `with: ~`; both refuse at start a `with: v:` (null) into a
  boolean or number input and a missing secret with `required: TRUE`; both run a null secret declaration (`s:`,
  optional), an input `description: 5`, a null `secrets: {s: ~}` for a required secret (length 0), a null `with:` value
  into a string input (`""`), `with: {}` + `secrets: {}`.

## Ruled out

- Not retested here (covered elsewhere): wrong-typed `with:` values (#70, #183, round SV), required or unknown inputs
  and secrets (rounds YB, ZP, #317), secret name case (round VH), `github.event.inputs` and other callee contexts
  (rounds YB, SN), caller-job keys such as `timeout-minutes` (round YB, #196), callee `matrix` under a matrix call (the
  #71 comment of round SE; my `toJSON(matrix)`/`toJSON(strategy)` markers printed only `{`). `secrets.GITHUB_TOKEN`
  in a callee: empty in lci without `--secret GITHUB_TOKEN` (ADR 0034), not tested.

- qd-out2 o1/o3 Windows: `gen` was ubuntu-only, so lci (strict OS policy) skipped the call on Windows. Fixed in qd-out3.
- qd-out2 o2: caller matrix + a callee job with its own `strategy` is `unsupported:reusable-workflow` (ADR 0086).
