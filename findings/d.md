# Findings: child d (runner I/O and environment edges)

lci version: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64, ldflags)` (Windows). WSL: `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4062fdff3576ab3e6109373301aee273fb, 2026-12-06T10:21:13Z, go1.27.4, linux/amd64, buildinfo)` (`bfbcbe4` is the merge commit right after `1bd0c06` on main).

Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.

## 1. GITHUB_HEAD_REF and GITHUB_BASE_REF are unset on push; GitHub sets them empty

- OS: both
- Fixture: `d-min-headref-unset` (first seen in `d-envvars`, markers `has_GITHUB_HEAD_REF`, `has_GITHUB_BASE_REF`)

Minimal workflow:

```yaml
on: push
jobs:
  nounset:
    runs-on: ubuntu-latest   # also windows-latest
    steps:
      - id: u
        continue-on-error: true
        shell: bash
        run: |
          set -u
          echo "head=[$GITHUB_HEAD_REF] base=[$GITHUB_BASE_REF]"
      - shell: bash
        run: echo "outcome=${{ steps.u.outcome }} head=${GITHUB_HEAD_REF+defined}"
      - shell: pwsh
        run: Write-Output "null=$($null -eq $env:GITHUB_HEAD_REF)"
```

Steps to reproduce: `python harness/difftest.py all d-min-headref-unset`, or push the workflow and run `lci run --json`.

Expected (GitHub, run 47643997336): both variables are defined and empty on a push. The `set -u` step passes (`head=[] base=[]`), `outcome=success`, `head=defined`. In pwsh, `$env:GITHUB_HEAD_REF` is `""`, so `null=False`.

Actual (lci): the variables are not in the environment. The `set -u` step fails with `GITHUB_HEAD_REF: unbound variable` (`outcome=failure`), `head=` (not defined), and pwsh prints `null=True`. A script that runs under `set -u` (or `bash -u`, `set -euo pipefail`) and reads these variables fails locally but passes on GitHub.

Likely cause: `internal/runner/env.go:260-262` sets `GITHUB_HEAD_REF` and `GITHUB_BASE_REF` only when the event is `pull_request`. The runner always sets both (empty for other events). ADR 0032 lists the variables of every step and does not list these two.

Duplicate check: `gh issue list --state all --search "GITHUB_HEAD_REF"` and `"GITHUB_BASE_REF"` in sankalphs/lci and Sathvikar01/lci: no match. Related: `c.md` "Ruled out" calls the `GITHUB_ACTION_REPOSITORY` unset-versus-empty case trivial; this case has a concrete failure (`set -u`).

## 2. `${{ github.env }}` and `${{ github.path }}` in a step `env:` give the step's file paths; GitHub does not set them there

- OS: both
- Fixture: `d-min-envctx` (first seen in `d-envvars`, markers `eq_env`, `eq_path`)

Minimal workflow:

```yaml
on: push
jobs:
  ctx:
    runs-on: ubuntu-latest   # also windows-latest
    steps:
      - shell: bash
        env:
          C_ENV: ${{ github.env }}
          C_PATH: ${{ github.path }}
        run: |
          echo "env=[$C_ENV] path=[$C_PATH] GITHUB_ENV=$GITHUB_ENV"
      - shell: bash
        run: echo "VIA_CTX=yes" >> "${{ github.env }}"
      - shell: bash
        run: echo "via_ctx=[$VIA_CTX]"
```

Expected (GitHub, run 47643993489): in the step `env:` of the first step, `github.env` and `github.path` are empty (`C_ENV=` while `GITHUB_ENV=D:\a\_temp\_runner_file_commands\set_env_<guid>`). In a later step (d-envvars, step 3, run 47643778502) they are also not equal to `GITHUB_ENV`/`GITHUB_PATH` (`eq_env=differ`); that probe did not print the value. In `run:`, `${{ github.env }}` is the step's file (`via_ctx=[yes]`). (`github.output` in a step `env:` is empty on both sides: `ctx_out_empty=empty`.)

Actual (lci): in the step `env:`, `github.env` and `github.path` equal `GITHUB_ENV` and `GITHUB_PATH` (markers `ctx_env_empty=set`, `ctx_env_eq=same`, `ctx_path_eq=same`). `run:` matches GitHub.

Impact: low. A workflow that passes `${{ github.env }}` through a step `env:` works in lci but writes to an empty path on GitHub.

Likely cause: `internal/runner/step.go:662-669` (`stepEnvAs`) puts `files[0]["GITHUB_ENV"]` and `["GITHUB_PATH"]` into `github.Extra` before `evalEnv(s.Env, ...)`. GitHub evaluates the step `env:` before it sets these two fields. `internal/runner/stepenv_test.go:80-83` asserts the current behavior. ADR 0033 (line 10) says `github.env`/`github.path` are set "also in the inputs of an action step" (#593); it says nothing about the step `env:`, so it does not cover this case.

Duplicate check: Sathvikar01/lci #127 (closed) "github.env and github.path are empty when run steps read them". Its fix made them set in `run:` (correct) and also in the step `env:` (this mismatch). Sathvikar01/lci #593 (action inputs read empty file-command paths) is related. No open match in sankalphs/lci.

## 3. `fromJSON('-0')` gives `-0`; GitHub gives `0`

- OS: both
- Fixture: `d-min-negzero` (first seen in `d-expr2`, marker `n5`)

Minimal workflow:

```yaml
on: push
jobs:
  nz:
    runs-on: ubuntu-latest   # also windows-latest
    steps:
      - shell: bash
        run: |
          echo "a=${{ fromJSON('-0') }}"
          echo "b=${{ fromJSON('-0.0') }}"
          echo "c=${{ join(fromJSON('[-0, 1]'), ',') }}"
          echo "d=${{ toJSON(fromJSON('-0')) }}"
      - name: planted failure
        shell: bash
        run: test "${{ fromJSON('-0') }}" = "-0"
```

Expected (GitHub, run 47644206736): `a=0`, `b=-0`, `c=0,1`, `d=0`. The JSON integer `-0` reads as the integer 0; only the float `-0.0` keeps its sign. The planted step fails.

Actual (lci): `a=-0`, `b=-0`, `c=-0,1`, `d=-0`, and the planted step passes (job conclusion `success` against GitHub `failure`). `format('{0}', fromJSON('-0'))` and `fromJSON('[-0]')[0]` also give `-0`.

Likely cause: `internal/expr/rewrite.go:544-551` (`orderedNumbers`) and the fromJSON decode with `UseNumber` turn every `json.Number` into a float64 through `Float64()`, so the integer token `-0` becomes negative zero. Then `internal/expr/template.go:141-144` (`FormatNumber`) prints `-0`. An integer token (no `.`, `e` or `E`) needs +0.

A plain YAML scalar `-0` has the same output but a separate code path: see finding 4.

Duplicate check: searches "negative zero", "-0 fromJSON" in sankalphs/lci and Sathvikar01/lci: no match (Sathvikar01/lci #921 is about trailing commas in fromJSON, not related).

## 4. A plain YAML scalar `-0` or `-0.0` gives `-0` in `env:` and in the matrix job name; GitHub gives `0`

- OS: both
- Fixture: `d-min-yaml-negzero` (first seen in `d-yamlenv`, marker `Y_NEGZERO_*`, run 47645232196)

Minimal workflow:

```yaml
on: push
env:
  Z: -0
  Z2: -0.0
  Z3: +0
jobs:
  y:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
        m: [-0]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "z=[$Z] z2=[$Z2] z3=[$Z3] m=[${{ matrix.m }}]"
      - name: planted failure
        shell: bash
        run: test "$Z" = "-0"
```

Expected (GitHub, run 47645717298): `z=[0] z2=[0] z3=[0] m=[0]`. The job is named `y (ubuntu-latest, 0)`. The planted step fails.

Actual (lci): `z=[-0] z2=[-0] z3=[0] m=[0]`. The job is named `y (ubuntu-latest, -0)`, although `${{ matrix.m }}` prints `0` in the same leg. The planted step passes (lci exit 0 against GitHub `failure`).

Likely cause: `internal/workflow/scalar.go:59-68` (`literalText`) reads the YAML scalars `-0` and `-0.0` as float64 negative zero and prints them with `expr.FormatNumber`, which keeps the sign (`internal/expr/template.go:141-144`). GitHub's YAML typing gives `0` for both. The matrix leg name takes another path from the one `matrix.m` takes, so the two disagree in lci.

Duplicate check: searches "negative zero", "-0" in sankalphs/lci and Sathvikar01/lci: no match. ADR 0087 (typed scalars) does not mention `-0`.

## Ruled out (not reported)

- Run-step stdin (d-stdio, d-min-stdin, run 47645378573): GitHub gives a closed pipe (`stdin_kind=fifo`); lci gives the null device (`chr`, `internal/executor/local.go:208` `cmd.Stdin = nil`). ADR 0030 line 27 documents this: "Step processes cannot read stdin; it is the null device." Side effect the ADR does not mention: on Windows `isatty(NUL)` is true, so Python `sys.stdin.isatty()` is `True` in lci and `False` on GitHub. A planted step that fails when stdin is not a TTY passes in lci on Windows (job `success` against GitHub `failure`). `input()` gets EOF on both. The orchestrator may want to file this as an ADR 0030 refinement (an empty, closed pipe keeps "cannot read stdin" and matches GitHub). Searches "stdin", "isatty", "NUL device": no issue.
- `ignore_markers` in `d-envvars/difftest.json`: `has_GITHUB_ACTOR_ID`, `has_GITHUB_REPOSITORY_ID`, `has_GITHUB_REPOSITORY_OWNER_ID` (ADR 0085: ids only with `--hosted` and a token) and `has_GITHUB_ACTION_REPOSITORY` (unset against empty, ruled out as trivial in c.md).
- `has_GITHUB_ACTOR`, `has_GITHUB_TRIGGERING_ACTOR` unset (d-envvars): ADR 0032 says `GITHUB_ACTOR` is not set; ADR 0085 sets it only with `--hosted` and a token.
- d-expr2 first round: lci refuses every workflow when one file has a parse error (`${{ TRUE }}`: `config.workflow_invalid`, exit 2), while GitHub runs the valid files. ADR 0022/0028 document this ("one invalid file is exit 2"). GitHub rejects `TRUE` too (startup failure, run 47643802169). Uppercase named values (`GITHUB.EVENT_NAME`, `RUNNER.OS`, `CONTAINS`) match (d-exprcase).
- d-shells2 Windows: `shell: python3 -u {0}` exits 9009 in lci; the Windows host has no `python3` command (environment gap). Linux matches.
- d-coematrix `strcoe`: `continue-on-error: ${{ matrix.coe }}` with the strings `'true'`/`'false'`. GitHub fails the job before it starts, so the jobs API lists no job; lci shows the job with the same error. `needs.strcoe.result` is `failure` on both sides.
- `failing exit codes` lists with `-1` (d-envfile2, d-expr2, d-timeout2, d-artifacts, d-cache, d-summary, d-hash, d-oldcmds): steps that fail without a process exit code (command errors, expression errors, shims, timeouts). Harness noise, as in c.md. Every marker and conclusion in those jobs matches.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| d-envvars | 6 diffs (finding 1, 2; actor ruled out) | 6 diffs (same) | 47643778502 |
| d-wfnoname | MATCH | MATCH | 47643782857 |
| d-envfile2 | 1 diff (exit_code -1, harness noise) | 1 diff (same) | 47643786418 |
| d-path | MATCH | MATCH | 47643790452 |
| d-unicode | MATCH | MATCH | 47643794115 |
| d-shells2 | 3 diffs (python3 missing, env gap) | MATCH | 47643798216 |
| d-expr2 | 1 diff (finding 3) + exit code noise | 1 diff (finding 3) + noise | 47643985781 |
| d-exprcase | MATCH | MATCH | 47643990245 |
| d-timeout2 | 1 diff (exit_code -1, harness noise) | 1 diff (same) | 47643737121 |
| d-coematrix | 2 diffs (strcoe, ruled out) | 2 diffs (same) | 47643740405 |
| d-artifacts | 2 diffs (exit_code -1, harness noise) | 2 diffs (same) | 47643745634 |
| d-cache | 1 diff (exit_code -1, harness noise) | 1 diff (same) | 47643749507 |
| d-summary | 1 diff (exit_code -1, harness noise) | 1 diff (same) | 47643753668 |
| d-hash | 1 diff (exit_code -1, harness noise) | 1 diff (same) | 47643757084 |
| d-envcase | MATCH | MATCH | 47643762530 |
| d-oldcmds | 1 diff (exit codes of command errors, harness noise) | 1 diff (same) | 47644211793 |
| d-stdio | 1 diff (stdin, ruled out: ADR 0030) | MATCH | 47645228455 |
| d-yamlenv | 3 diffs (finding 4) | 3 diffs (same) | 47645232196 |
| d-min-yaml-negzero | 2 diffs (finding 4: leg name and conclusion) | 2 diffs (same) | 47645717298 |
| d-min-headref-unset | 7 diffs (finding 1) | 7 diffs | 47643997336 |
| d-min-envctx | 5 diffs (finding 2) | 5 diffs | 47643993489 |
| d-min-negzero | 8 diffs (finding 3) | 8 diffs | 47644206736 |
| d-min-stdin | 5 diffs (stdin, ruled out: ADR 0030) | 1 diff (same) | 47645378573 |

Harness notes: `git push` in `publish` failed twice (d-shells2, d-stdio); each batch was rerun. The first d-expr2 round (runs 47643803490, 47643802169) is superseded by 47643985781 after `parse.yml` moved to d-exprcase.
