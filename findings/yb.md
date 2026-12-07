# YB findings: reusable workflows (on: workflow_call), local callees

lci `0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04). Windows and Linux results are the same for every case
(checked per case: exit code, error code, markers), except yb-fuzz1 c12 `o8` (#65, Windows only).

Tools: `findings/yb_gen.py` (writes fixtures/yb-fuzz1 and fixtures/yb-bad1), `findings/yb_tool.py` (one lci run per
case file in a temp repo that keeps only the case file and the `_` callees it references; `gh` collects the GitHub runs;
`cmp` writes `out/<fx>/xk-report.md`). Run page error text comes from the public run page HTML
(`Invalid workflow file: ...`).

<!-- findings below -->

## 1. Reusable call: a `required: true` input that also has a `default:` can be omitted; GitHub refuses the workflow (startup_failure)

- OS: both. Severity: medium (false green: lci runs and passes, GitHub does not start the run).
- Minimal fixture: `fixtures/yb-min-reqdef` (branch `fx/yb-min-reqdef`).

```yaml
# .github/workflows/main.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/_c.yml
    with:
      tag: main
# .github/workflows/_c.yml
on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      r: {type: string, required: true, default: rd}
jobs:
  show:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env: {T: "${{ inputs.tag }}", R: "${{ inputs.r }}"}
        run: echo "DIFF::$T.r=$R"
# .github/workflows/ctl.yml (control): the same call with `r: given`
```

- Steps: `python harness/difftest.py all yb-min-reqdef`, or
  `git clone -b fx/yb-min-reqdef https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`.
- Expected (GitHub): `main.yml` run [47800112817](https://github.com/sankalphs/lci-difftest/actions/runs/47800112817)
  is `startup_failure`, 0 jobs: `Invalid workflow file: .github/workflows/main.yml#L4 The workflow is not valid.
  .github/workflows/main.yml (Line: 4, Col: 11): Input r is required, but not provided while calling.` The control
  `ctl.yml` run [47800112886](https://github.com/sankalphs/lci-difftest/actions/runs/47800112886) passes (`ctl.r=given`),
  so the callee is valid and only the missing `r` is refused.
- Actual (lci, Windows and Linux): exit 0, `ok: true`; `main.yml/call / show` runs with `r=rd` (the default).
- Same for `type: boolean` (`default: false`) and `type: number` (`default: 0`): yb-fuzz1 c08
  [47778360545](https://github.com/sankalphs/lci-difftest/actions/runs/47778360545) and c09
  [47778360690](https://github.com/sankalphs/lci-difftest/actions/runs/47778360690) are `startup_failure`; lci runs
  with `false` / `0`. String: c06 [47778360626](https://github.com/sankalphs/lci-difftest/actions/runs/47778360626).
  Without a default (c07), both refuse.
- Likely cause: `internal/workflow/call.go:177` (`checkCall`): `in.Required && in.Default == ""` exempts an input with
  a default. ADR 0086 (`docs/decisions/0086-reusable-checkout-setup-fidelity.md:15`) states the rule as "misses a
  required input without a default"; GitHub refuses a missing required input even when it has a default.
- Duplicate check: `gh issue list --state all --search` "required default workflow_call", "reusable required input
  default", "required in:title" on sankalphs/lci and Sathvikar01/lci: no match. Related, not the same: #70 (literal type
  of a passed input), #131 (`secrets: inherit` required secrets), #183 (run-time type).

## 2. Malformed local `uses:` of a reusable workflow (`./x.yml@ref`, no `./`, `//`, `.YML`, outside .github/workflows) is a gap with ok: true; GitHub refuses the workflow

- OS: both. Severity: low-medium. `lci run` gives `ok: true`, a gap and the false warning "GitHub runs it, so this run
  does not test it"; GitHub fails the run before any job. `lci status --json --local` gives `guard.incomplete`, so
  `lci push` refuses by default. With `accept_skips` it would post green for a workflow GitHub cannot start (not
  tested here; #206 shows it for remote calls).
- Minimal fixture: `fixtures/yb-min-baduses` (branch `fx/yb-min-baduses`). Each case file is:

```yaml
on: push
jobs:
  call:
    uses: ./.github/workflows/_ok.yml@main     # the uses: value of the case, see the table
  after:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::atref.after=ran"
```

`_ok.yml` and `_up.YML` (in .github/workflows) and `other/_out.yml` are valid `on: workflow_call` workflows; `ctl.yml`
calls `./.github/workflows/_ok.yml` and passes on both sides.

| case | `uses:` | GitHub (run, conclusion, text on the run page) | lci |
|---|---|---|---|
| atref | `./.github/workflows/_ok.yml@main` | [47800119565](https://github.com/sankalphs/lci-difftest/actions/runs/47800119565) failure, 0 jobs: `invalid value workflow reference: cannot specify version when calling local workflows` | gap `unsupported:reusable-workflow`, `after` runs, ok true |
| nodot | `.github/workflows/_ok.yml` | [47800118298](https://github.com/sankalphs/lci-difftest/actions/runs/47800118298) failure, 0 jobs: `invalid value workflow reference: no version specified` | same gap |
| dslash | `./.github//workflows/_ok.yml` | [47800122170](https://github.com/sankalphs/lci-difftest/actions/runs/47800122170) failure, 0 jobs: `no version specified` | same gap |
| upper | `./.github/workflows/_up.YML` | [47800125802](https://github.com/sankalphs/lci-difftest/actions/runs/47800125802) failure, 0 jobs: `workflow file should have either a '.yml' or '.yaml' file extension` | same gap |
| outside | `./other/_out.yml` | [47800128374](https://github.com/sankalphs/lci-difftest/actions/runs/47800128374) failure, 0 jobs (the page shows no text) | same gap |
| space (low) | `' ./.github/workflows/_ok.yml'` (leading blank) | [47800131111](https://github.com/sankalphs/lci-difftest/actions/runs/47800131111) **success**: GitHub trims the value and runs `call / j` | same gap: the call is not run |

- Steps: `python harness/difftest.py all yb-min-baduses`, or
  `git clone -b fx/yb-min-baduses https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json && lci status --json --local`.
- Expected: `config.workflow_invalid` for atref, nodot, dslash, upper, outside (as lci already does for a missing local
  file, b01, or a file in a subdirectory, b02); the space case runs the call.
- Actual (lci, Windows and Linux): exit 0, `ok: true`, `parity.status: incomplete` with 6 gaps
  `job:<case>.yml/call` (`unsupported:reusable-workflow`), warning `<case>.yml/call did not run
  (unsupported:reusable-workflow); GitHub runs it, ...`.
- Also seen in yb-bad1 b03, b04, b07, b08, b09, b10 (runs in `out/yb-bad1/xk-report.md`).
- Likely cause: `internal/workflow/call.go:229-253`: `LocalCallPath` returns "" for these forms and `RemoteCallRef`
  is false, so `calledWorkflow` (`call.go:256`, `default: return nil, nil`) does not expand the job and the planner
  marks it `unsupported:reusable-workflow`. A `uses:` that starts with `./` (or has no `owner/repo/` form) and is not
  a valid local reference should be `config.workflow_invalid`; the value should be trimmed first.
- Duplicate check: related to #206 (remote reusable workflow that GitHub refuses is only a gap, same `ok: true` and
  false warning) but #206 is about remote fetch errors (`internal/cli/remote.go`); this is the local-reference parse.
  Sathvikar01/lci#266 (CLOSED, "A missing or non-callable local reusable workflow produces a green run") added the
  error path in `calledWorkflow`; its comment says a file outside .github/workflows is an error, but `LocalCallPath`
  returns "" first, so the `outside` case never reaches it (partial regression of that fix).
  Searches "uses malformed local", "reusable workflow uses gap local", "uses whitespace", "uses: ./" on both repos: no
  other match. Could be filed as new or as a comment on #206.

## Comments for known issues

- **Comment on #182** (`github.job` part): `github.job` in an input `default:` and in a `workflow_call` output
  `value:` is not empty in lci. Fixture `fixtures/yb-min-gjob` (branch `fx/yb-min-gjob`), GitHub run
  [47800128288](https://github.com/sankalphs/lci-difftest/actions/runs/47800128288): default `d-${{ github.job }}`
  gives `d-` on GitHub, `d-show` (the called job id) in lci; output `o-${{ github.job }}-${{ jobs.show.outputs.x }}`
  read by the caller gives `o--x` on GitHub, `o-call-x` (the calling job id) in lci. Both hosts. Also yb-fuzz1 c03 and
  c12 `o12`. The output value gets the calling job id, not the called job id, so its code path may differ
  (workflow_call output evaluation in the caller scope).
- **Comment on #311**: `jobs.*` in a workflow_call output value: `toJSON(jobs.*.outputs.x)` with jobs `a` (x=ax),
  `b` (skipped, declares x) and `c` (no x) gives `["ax"]` on GitHub, `["ax", null, null]` in lci. yb-fuzz1 c12 `o16`,
  run [47778360817](https://github.com/sankalphs/lci-difftest/actions/runs/47778360817).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| yb-fuzz1 (30 case files, yb_tool) | 13 cases differ: finding 1 (c06, c08, c09), #182 (c03, c05, c12), #311/#65 (c12), artifacts (c07, c11, c13, c14, c18, c21, c29) | same, minus c12 `o8` (#65, Windows only) |
| yb-bad1 (52 cases, yb_tool) | finding 2 (b03, b04, b07-b10); all other cases match (both refuse or both pass) | same |
| yb-min-reqdef | finding 1 | finding 1 |
| yb-min-baduses | finding 2 | finding 2 |
| yb-min-gjob | #182 comment | #182 comment |
| yb-min-notcall | MATCH (both refuse; run by hand, the harness has no Windows leg) | MATCH (both refuse) |

## Checked and matching

yb-fuzz1 (30 run-time case files c01-c29 + c18b, published sha of `fx/yb-fuzz1`) and yb-bad1 (52 load cases, `fx/yb-bad1`):

- Inputs: string/number/boolean defaults when nothing is passed, YAML 1.1-looking defaults and values (c01, c02),
  typed expression default (c04), `with:` keys in another case (c10), unset number input, `github.event.inputs` in the
  callee is `null` (c21).
- Outputs: `jobs.<id>.outputs.*`, `jobs['a']`, upper-case `JOBS.A.OUTPUTS.X`, `format()`, literal value, `inputs.*` and
  `github.event_name` in an output value, skipped callee job result and outputs, mixed text, `needs.<call>.outputs.*`
  and `needs.<call>.result` in a later caller job, output name `Upper` read as `upper` (c12, c15, c16).
- Nesting: chains of depth 2 and 4 with inputs, outputs, env and contexts (c13, c14), same callee twice with `needs`
  between calls and `with:` from `needs` (c19), cycles refused (b36, b37), `if:` on calling jobs and status functions
  inside the callee under `always()` (c20), caller matrix of calls with a failing leg, `needs.<call>.result` = failure
  (c17, c18).
- Secrets: explicit mapping, `secrets: inherit`, nested calls (dummy repo secrets YB_S1/YB_S2), a declared
  optional secret `tok` given as a literal or `lit-${{ github.event_name }}` at depth 2 (value present, length 13/8)
  or not given (c22-c24); undeclared secret, missing required input/secret at depth 2, extra input at depth 2
  (b38-b40), `env`/`secrets`/`runner` in `with:`/`secrets:` refused (b41-b43, b50), sequence/mapping `with:` values
  refused (b44, b45), duplicate input names that differ in case refused (c11, b46, b48, b49).
- Callee contexts: `github.workflow` (caller name), `github.workflow_ref` and `GITHUB_WORKFLOW_REF` (caller file; checked in
  a real clone with an origin, see Ruled out), `github.job`/`GITHUB_JOB` (callee job id), `github.event_name`,
  caller `env:` not passed, callee `env:` with `inputs.*`, caller `defaults:` not passed, `job.status` (c21);
  calling-job name with an expression and called job `name:` give `Call push / Inner Name` (c29).
- Every matched yb-fuzz1 case has markers on both sides (no empty matches): counts per case are equal on GitHub,
  Windows and Linux.
- Callee job keys from inputs: runs-on, timeout-minutes, matrix, continue-on-error, if (c25); `on: workflow_call`
  shapes: `on: workflow_call`, `on: [workflow_call]`, mapping (c26-c28).
- Refused on both sides (GitHub run `failure`/`startup_failure` with 0 jobs, lci `config.workflow_invalid`): missing
  callee file (b01), callee in a subdirectory (b02), wrong file-name case (b05), `..` in the path (b06), disallowed
  keys on a calling job: env, runs-on, steps, timeout-minutes, continue-on-error, defaults, environment, outputs,
  container, services, unknown permission (b11-b20, b52); bad input declarations: no type, choice, `String`, number
  default `abc`, boolean default `maybe`, environment type, `env` in a default, `required: maybe` (b21-b28); output
  without `value`, `needs`/`steps`/`env` in an output value (b29, b30, b32, b33); `jobs: {}` (b34); YAML error in the
  callee (b35); required input without default (c07); callee with only `on: workflow_dispatch` (yb-min-notcall,
  GitHub [47800810979](https://github.com/sankalphs/lci-difftest/actions/runs/47800810979) failure 0 jobs; lci
  `... is not reusable as it is missing a on.workflow_call trigger`, Windows and Linux). Checked: every lci `config.workflow_invalid` case has a GitHub run
  with conclusion failure/startup_failure and no jobs.
- Accepted on both sides: output value reading an unknown job (b31), `strategy:` on a calling job (b47), calling-job
  `name: ${{ inputs.nope }}` (b51).

## Ruled out

- c13/c14/c21 `github.workflow_ref` empty in lci: tool artifact. yb_tool runs in a temp repo without a remote, so
  `github.repository` is empty and `workflowRef` gives "". In a clone of `fx/yb-fuzz1` with an origin, lci gives
  `sankalphs/lci-difftest/.github/workflows/c21.yml@refs/heads/fx/yb-fuzz1`, as GitHub does.
- c03 `rt` (input default `r-${{ github.ref_type }}-${{ github.job }}`: GitHub `r-branch-`, lci `r-branch-show`),
  c05 (default `${{ inputs.a }}-x`: GitHub `-x`, lci `aa-x`), c12 `o12` (output value `g-${{ github.job }}`: GitHub
  `g-`, lci `g-call`): #182 (input defaults and outputs evaluated on the called scope; `github.job` part). See the
  comment note in the finding list.
- c12 `o16` (`toJSON(jobs.*.outputs.x)`: GitHub `["ax"]`, lci `["ax", null, null]`): #311 (object filters keep entries
  without the property). New form: `jobs.*` in a workflow_call output value; comment on #311.
- c12 `o8` on Windows only (`toJSON(jobs.*.result)` order): #65 (object filter order).
- c18: name `mx / one (b)` vs GitHub `mx (b) / one` is #37. lci lists the two not-started fail-fast legs as
  cancelled; GitHub lists no job for them. `needs.mx.result` = failure on both sides, so only the job list differs.
- c11/b46/b48/b49: both refuse (GitHub `failure` with 0 jobs).
- `_bNN.yml: only on GitHub`, `sub: only on lci`, and the JOB key lines of c21/c29: compare-tool key artifacts
  (GitHub also starts a failed run for an invalid `_` file; lci names jobs by id).
