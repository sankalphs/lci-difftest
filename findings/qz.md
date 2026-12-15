# QZ findings: name and identifier rules (load time and run time)

lci: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. The code named below has no change from 138b83f2 to
main e363bbc7 (`internal/workflow/load.go`, `action.go`, `scalar.go`, `internal/executor/local.go` `EnvKey`,
`internal/runner/env.go`). 5b2d0a9 (built in scratch, run on the Windows host) gives the same result for all three
findings: none is "main only".

## 1. Composite action step ids of 100 or more characters fail the action in lci; GitHub has no length limit there and runs it (false red)

- OS: both (Windows 138b83f2, WSL 138b83f2; 5b2d0a9 the same on Windows).
- Expected (GitHub): a step `id:` inside a local composite `action.yml` of 100, 101, 200, 256, 257 and 1000
  characters loads and runs; `steps.<id>.outputs.v` works and the composite output is set.
  - Minimal fixture `qz-min-cidlen`: https://github.com/sankalphs/lci-difftest/actions/runs/49484878069
    (both legs green, `DIFF::id99=ok99`, `DIFF::id100=ok100`).
  - Sweep `qz-cidlen` (99, 100, 101, 200, 256, 257, 1000 characters, all `success|ok<n>`):
    https://github.com/sankalphs/lci-difftest/actions/runs/49483948966
  - In a workflow file the limit applies on GitHub too (a step id of 100 characters is refused; checked by earlier
    rounds), so the limit is only missing for composite steps.
- Actual (lci, both OSes): the step that uses the action fails, the job fails (exit 1):
  `config.workflow_invalid: .github/actions/id100/action.yml:8: The identifier 'sss...s' is invalid. IDs may only
  contain alphanumeric characters, '_', and '-'. IDs must start with a letter or '_' and and must be less than 100
  characters.` Later steps are skipped (`skip:previous-failure`).
- Other composite step id rules match GitHub (both fail the action): `1abc`, `a.b`, `äbc`, `-x`, `x` + `X`,
  `${{ '1abc' }}`, `' sid '` (sweep `qz-rt` `cid.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/49483450413).
  Only the length differs.
- Repro: `lci run --json --parallel 1` in a clone of branch `fx/qz-min-cidlen`.
- Minimal fixture: `qz-min-cidlen`

  ```yaml
  # .github/actions/id100/action.yml
  name: id100
  description: composite step id of 100 characters
  outputs:
    o: {value: "${{ steps.ssss<...100 x s>.outputs.v }}"}
  runs:
    using: composite
    steps:
      - id: ssss<...100 x s>
        shell: bash
        run: echo "v=ok100" >> "$GITHUB_OUTPUT"
  # workflow step
      - uses: actions/checkout@v4
      - id: c100
        uses: ./.github/actions/id100
  ```
- Likely cause: `internal/workflow/action.go:479` checks composite step ids with `stepIDError`, which calls
  `validID` (`internal/workflow/load.go:1983`, `len(id) < maxIDLength` = 100). GitHub's composite step ids keep the
  character and uniqueness rules but have no length limit. A fix keeps `idRE` and the duplicate check for composite
  steps and drops the length test there.
- Severity: low-medium (false red; long generated ids in composite actions).
- Duplicate check: titles with "composite" and "id"/"identifier": #585 (closed; `""`/null composite step id), #634
  (closed; `__` ids), #162. None is about the length. Sathvikar01/lci#392 ("Composite action step IDs bypass
  duplicate and syntax validation") added the check with `validID`, which also applies the 100-character limit of
  Sathvikar01/lci#478 (workflow ids); GitHub run 49484878069 shows that the limit does not hold for composite steps.
  New.

## 2. Env, `with:` and job `outputs:` keys equal only in upper case (`QZΣ` + `QZς`) run green in lci; GitHub's runner fails the job or step

- OS: both (Windows 138b83f2, WSL 138b83f2; 5b2d0a9 the same on Windows).
- GitHub has two duplicate-key checks. The server check (whole file, no jobs) folds keys to lower case: it refuses
  `QZK` + `QZ` U+212A (Kelvin sign) and `script` + `SCRIPT`, and it accepts `QZΣ` + `QZς` (lower case `σ` ≠ `ς`).
  The runner then reads the mappings it evaluates (workflow/job `env:`, step `env:`, step `with:`, job `outputs:`)
  again with `OrdinalIgnoreCase` (simple upper case): `Σ` and `ς` both become `Σ`, `µ` (U+00B5) and `μ` (U+03BC)
  both become `Μ`, and the runner fails with "The template is not valid. ... 'QZς' is already defined".
- Expected (GitHub):
  - Minimal fixture `qz-min-sigma` `env.yml` (job `env: {QZΣ: cap, QZς: final}`): both legs fail in "Set up job",
    no step runs: "The template is not valid. .github/workflows/env.yml (Line: 12, Col: 7): 'QZς' is already defined".
    https://github.com/sankalphs/lci-difftest/actions/runs/49484856414 . Control `ctrl.yml` (`QZΣ` + `QZT`) is green:
    https://github.com/sankalphs/lci-difftest/actions/runs/49484856575
  - Sweep `qz-sigma` (both legs each):
    - workflow `env:` (`sg-wf.yml`): Set up job fails (run 49483940526).
    - job `env:` with `QZµ` + `QZμ` (`sg-micro.yml`): Set up job fails, "'QZμ' is already defined" (run 49483940219).
    - step `env:` (`sg-step.yml`): the step fails before it starts (log line not run), the job fails although the
      step has `continue-on-error: true`; the next step is skipped (run 49483940234).
    - step `with:` keys `qΣ` + `qς` on a local composite action (`sg-with.yml`): that step fails (outcome `failure`;
      `continue-on-error` keeps the job green) (run 49483940461).
    - job `outputs:` keys `qΣ` + `qς` (`sg-jout.yml`): the steps run, then the job fails when its outputs are
      evaluated; the dependent job `k` is skipped (run 49483940212).
    Links: https://github.com/sankalphs/lci-difftest/actions/runs/49483940526 and the run ids above on the same repo.
- Actual (lci): every case runs green and the dependents run.
  - Linux: the two names stay apart (`DIFF::sg=cap|final`).
  - Windows: the names merge into one process variable and `env['QZΣ']` and `env['QZς']` both give the last value
    (`DIFF::sg=final|final`).
- Repro: `lci run --json --parallel 1` in a clone of branch `fx/qz-min-sigma`.
- Minimal fixture: `qz-min-sigma`

  ```yaml
  jobs:
    j:
      strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      env:
        QZΣ: cap      # U+03A3
        QZς: final    # U+03C2
      steps:
        - run: echo "DIFF::sg=${{ env['QZΣ'] }}|${{ env['QZς'] }}"
  ```
- Likely cause: lci checks duplicate keys once, at load, with `strings.ToLower` (`internal/workflow/load.go:536`
  `duplicateKey`, `internal/workflow/scalar.go:183`). That is the server rule only. The runner rule
  (`internal/ordinal.Fold`) is not applied to the mappings the runner evaluates: workflow/job/step `env:`, step
  `with:`, job `outputs:`. A fix adds an `ordinal.Fold` duplicate check for those mappings only, and fails the job
  ("Set up job": workflow and job env), the step (step env, `with:`) or the job after its steps (`outputs:`) with
  GitHub's text. It must not change matrix keys or other server-read mappings: GitHub accepts `σ` + `ς` as two
  matrix keys (#841).
- Severity: low (false green; needs case-variant Greek/micro keys).
- Duplicate check: #841 (open; matrix keys fold with Unicode simple folding instead of lower case: a server-side
  mapping, other code), #569 (closed; literal expression env key repeat, server check), #239 (closed; Kelvin/long s
  folds in output names, command names, stop tokens), #567 (closed; Windows composite env case). None covers the
  runner-side duplicate check. New.

## 3. (Windows) Env names that differ only by long s or dotless i (`QZS` + `QZſ`, `QZI` + `QZı`) become one variable in lci; GitHub keeps two

- OS: windows (Linux matches: names are case-sensitive there).
- Expected (GitHub, windows-latest): job `env: {QZS: plain, QZſ: long}` gives two process variables and two
  `env` context entries: raw environment block `QZS=plain`, `QZſ=long` (read with `GetEnvironmentStringsW`),
  `${{ env.QZS }}|${{ env['QZſ'] }}` = `plain|long`.
  - Minimal fixture `qz-min-winenv`: https://github.com/sankalphs/lci-difftest/actions/runs/49484866196
  - Sweep `qz-winfold2` (also `QZI` + `QZı`, and the same pairs written to `GITHUB_ENV`: 9 `QZ*` variables, all
    kept): https://github.com/sankalphs/lci-difftest/actions/runs/49483931050
- Actual (lci main, Windows): one variable `QZS=long` (the older name with the newer value); `QZſ` is not in the
  block; `${{ env.QZS }}|${{ env['QZſ'] }}` = `long|` (5b2d0a9: `long|long`). The same for `QZI` + `QZı` and for
  `GITHUB_ENV` lines (`qz-winfold2`: 5 variables instead of 9, `x_fold2` = `long-s2||dotless-i2|`).
- Repro: `lci run --json --parallel 1` on the Windows host in a clone of branch `fx/qz-min-winenv`.
- Minimal fixture: `qz-min-winenv`

  ```yaml
      env:
        QZS: plain
        QZſ: long        # U+017F
      steps:
        - shell: python
          run: ...        # print every QZ* entry of GetEnvironmentStringsW()
        - run: echo "DIFF::expr=${{ env.QZS }}|${{ env['QZſ'] }}"
  ```
- Likely cause: `internal/executor/local.go:820` `EnvKey` uses `strings.ToUpper` on Windows, which maps `ſ` to `S`
  and `ı` to `I` (and folds cased letters outside the BMP). The runner's Windows env dictionary uses
  `OrdinalIgnoreCase`, which keeps `ſ` and `ı` (`internal/ordinal/ordinal.go` `Upper` already encodes this). The
  `envMap` (`internal/runner/env.go:58` `key`, `:96` `setName`) uses `EnvKey`, so the second name overwrites the
  first. A fix makes `EnvKey` use `ordinal.Fold` on Windows.
- Severity: low (Windows; needs a long-s or dotless-i variable name next to its ASCII twin).
- Duplicate check: #239 (closed; the same fold pairs in output names, command names and stop tokens, fixed there
  with `internal/ordinal`), #432 (closed; blocked GITHUB_ENV names with `EqualFold`). Neither covers process
  environment names (`EnvKey`). Sathvikar01/lci#732 (Windows env merging without fold) and Sathvikar01/lci#777
  (Windows names in Linux containers) are about ASCII case, not these pairs.

## Fixtures

| fixture | windows | linux | GitHub |
|---|---|---|---|
| qz-load (30 one-case files + 6 callees `_cNN.yml`; lci verdicts by `lci plan --json`, one file per temp repo) | 29 of 30 match, 1 phase difference (Ruled out) | (plan is OS-independent) | 34 runs on `fx/qz-load` (30 files + 4 invalid callees) |
| qz-rt (`rt.yml` invalid by my error: `length()`; `cid.yml` composite step id rules) | `cid.yml`: composite id length (`cid_long`); `rt.yml` refused by both | the same | 49483450413, 49483448165 |
| qz-rt2 (`rt.yml`: odd output, matrix, env, GITHUB_ENV, composite input/output names; `lit.yml`: literal keys/ids) | MATCH | MATCH | 49483922072, 49483922141 |
| qz-winfold (env pairs incl. `Σ`/`ς`) | GitHub failed Set up job (upper-case duplicate keys) | the same | 49483458500 |
| qz-winfold2 (`S`/`ſ`, `I`/`ı`, env: and GITHUB_ENV) | Windows long s env | MATCH | 49483931050 |
| qz-sigma (7 files: wf/job/step env, micro, with:, job outputs, control) | upper-case duplicate keys | the same | 7 runs, e.g. 49483940250 |
| qz-cidlen (composite step id 99-1000 chars) | composite id length | the same | 49483948966 |
| qz-min-cidlen | composite id length | the same | 49484878069 |
| qz-min-sigma | upper-case duplicate keys | the same | 49484856414 (env), 49484856575 (ctrl) |
| qz-min-winenv | Windows long s env | MATCH | 49484866196 |
| qz-call (reusable input/output/secret names at run time) | (ubuntu-only callee: skipped by strict policy) | MATCH (markers `callee_in`, `callee_sec`, `call_out` equal; only the #37 caller-job naming in the harness pairing) | 49484889857 |

## Comment candidates

(none)

## Notes

- The Windows long s env finding is in the area of closed #239 (the same `ſ`/`ı` fold pairs). It is written as a new finding because
  #239 named output names, command names and stop tokens, its fix (`internal/ordinal`) did not touch
  `executor.EnvKey`, and the effect is different (a lost process variable). The orchestrator may file it as a comment
  on #239 instead.
- The upper-case duplicate key finding and #841 are both about case folding of mapping keys, but on different GitHub
  layers (#841: server-side matrix keys; this one: runner-side env/with/outputs). The fix directions differ.
- 5b2d0a9 check (Windows host, private LCI_STATE_DIR): the composite id length and duplicate key findings give the
  same result as main; the Windows long s env finding gives the same block (`QZS=long`) and `env['QZſ']` = `long` (main: empty). Not regressions.
- Not tested here (covered by earlier rounds): GITHUB_STATE names (RS `rs-st1`: spaces, case, `=` values), dispatch
  input name case and unknown inputs (Q F6), INPUT_ names of node actions (YG, #248, #335), step/job id character
  rules (TK, SW, R, V), GITHUB_OUTPUT names (RS, XJ, #239). WSL ran normally.
- Scratch: the lci verdict tool was a qz copy of `findings/tk_plan.py` (kept only in `%TEMP%\qz-scratch`, deleted).
  Each plan copy kept only its own `_cNN.yml` callee; the plain `tk_plan.py` keeps all callees, so every file fails.
- Logs: `out_qz_1.log` (qz-rt, qz-winfold), `out_qz_2.log` (round 2), `out_qz_3.log` (minimal fixtures, qz-call),
  `out_qz_4.log` (qz-load verdicts per file).
- Created no secrets, variables or environments. `qz-call` passes a dummy literal (`dummy-not-secret`) as a secret.

## Checked and matching

- Load verdicts (qz-load, GitHub runs on branch `fx/qz-load`, lci `plan --json`), refused by both with the same
  text: job `outputs:` keys `o` + `O` ("'O' is already defined"), `""` ("Unexpected value ''"), `k` +
  `"${{ 'K' }}"`; workflow `env:` key `""`; env keys `QZK` + `QZ` U+212A (Kelvin sign) ("'QZK' is already defined");
  call `with:` keys `x` + `X`; `workflow_call` inputs `foo` + `FOO`, outputs
  `o` + `O`, secrets `s1` + `S1`, input name `""`; `workflow_dispatch` inputs `foo` + `FOO` and `""`; matrix keys
  `k` + `"${{ 'K' }}"`; step `id: ${{ '1abc' }}` (invalid identifier), `id: ${{ '__x' }}` (reserved), `id: a` +
  `id: ${{ 'A' }}` (used more than once); step `id: ${{ github.job }}` (both refuse, other text); step `with:` keys
  `script` + `SCRIPT` (both refuse; GitHub's text was not read, lci "'SCRIPT' is already defined").
- Accepted by both: job output keys `__x`, `" "`, `"${{ 'k' }}"`; step `env:` key `" "`; env key `A${B`; env keys
  `QZI` + `QZ` U+0131 and `QZS` + `QZ` U+017F (dotless i, long s); `with:` key `" "`; step `id: ${{ 'good' }}`;
  matrix key `__x`; dispatch input names `1a`, `a b`, `-a`, `ä`, `a.b`, `__x`; call input `__x`.
- Run time, both OSes (qz-rt2): GITHUB_OUTPUT names `a b`, `a.b`, `1x`, `é`, `-x`, `My-Out`, `x-` read as
  `steps.s.outputs['a b']`, `['É']` (case), `.MY-OUT`, `.x-`; job `outputs:` keys of the same names read through
  `needs.prod.outputs[...]`, `needs.PROD.outputs['A B']`, `['MY-OUT']`; matrix keys `my-key`, `my key`, `a.b`, `1k`,
  `é`, `-x`, `_u`, `UP` read as `matrix.my-key`, `matrix['MY KEY']`, `matrix['É']`, `matrix.up` and in leg names;
  `env:` keys and GITHUB_ENV names `1X`, `A-B`, `A.B`, `a b`, `É`, `x-`, `1Y`, `B-C`, `B.C`, `c d`, `Ü`, `y-` in the
  process (python `os.environ`) and as `env['1X']`, `env.A-B`, `env['é']`/`env['A B']` (case: null on Linux, found
  on Windows on both sides); composite inputs `my-in`, `My In`, `a.b`, `1n`, `-n`, `é` (with: `MY-IN`, defaults) and
  outputs `out-1`, `o.b`, `o b`, `1o`, `é`, `UP`; `INPUT_MY_IN` unset in composite steps; composite inner step id
  `x-y` read as `steps.X-Y.outputs.V`.
- Literal names (qz-rt2 `lit.yml`): job output key `"${{ 'k' }}"` read as `needs.a.outputs.k` / `.K`; step
  `id: ${{ 'good' }}` read as `steps.good`; `github.action` of that step; matrix key `__x`; job output `__o`.
- Composite step id character rules (qz-rt `cid.yml`): `1abc`, `a.b`, `äbc`, `-x`, `x` + `X`, `${{ '1abc' }}`,
  `' sid '` fail the action on both; `ok-1_`, 99 characters and `${{ 'good' }}` run on both.
- Reusable workflow names at run time (qz-call, Linux): callee inputs `my-in`, `1a`, `a.b`, `a b`, `_lead`, `é`
  given as `MY-IN`, `A B`, `É`; secrets `my-sec`, `1s` given as `MY-SEC`; outputs `o-1`, `o.b`, `1o`, `o b`, `éo`,
  `UPO` read as `needs.call.outputs.upo`, `needs.CALL.outputs['O-1']`.

## Ruled out

- Workflow `env:` key `"${{ '' }}"` (a literal that folds to an empty name, `qz-load` `e03-env-litempty`):
  GitHub accepts the file and fails the job in "Set up job" ("The template is not valid. ... (Line: 4, Col: 3):
  Unexpected value ''", run https://github.com/sankalphs/lci-difftest/actions/runs/49483073403); lci refuses the file
  at load with the same text. Both red; only the phase differs.
- `qz-rt` `rt.yml`: refused by both because of my own `length()` call ("Unrecognized function"); fixed in `qz-rt2`.
