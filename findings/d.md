# Findings: child d (runner I/O and environment edges)

lci version: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64, ldflags)` (Windows); the WSL binary is built from the same commit.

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

## 2. `${{ github.env }}` and `${{ github.path }}` in a step `env:` give the file path; GitHub gives an empty string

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
          C_OUT: ${{ github.output }}
        run: |
          echo "env=[$C_ENV] path=[$C_PATH] out_same=$([ "$C_OUT" = "$GITHUB_OUTPUT" ] && echo yes)"
      - shell: bash
        run: echo "VIA_CTX=yes" >> "${{ github.env }}"
      - shell: bash
        run: echo "via_ctx=[$VIA_CTX]"
```

Expected (GitHub, run 47643993489): in the step `env:`, `github.env` and `github.path` are empty (`C_ENV=` while `GITHUB_ENV=D:\a\_temp\_runner_file_commands\set_env_<guid>`); `github.output` is the same as `GITHUB_OUTPUT`. In `run:`, `${{ github.env }}` is the step's file (`via_ctx=[yes]`).

Actual (lci): in the step `env:`, `github.env` and `github.path` equal `GITHUB_ENV` and `GITHUB_PATH` (markers `ctx_env_empty=set`, `ctx_env_eq=same`, `ctx_path_eq=same`). `run:` matches GitHub.

Impact: low. A workflow that passes `${{ github.env }}` through a step `env:` works in lci but writes to an empty path on GitHub.

Likely cause: `internal/runner/step.go:662-669` (`stepEnvAs`) puts `files[0]["GITHUB_ENV"]` and `["GITHUB_PATH"]` into `github.Extra` before `evalEnv(s.Env, ...)`. GitHub evaluates the step `env:` before it sets these two fields (but after `github.output`). `internal/runner/stepenv_test.go:80-83` asserts the current behavior.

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

Second trigger, same output: a plain YAML scalar `-0` (fixture `d-yamlenv`, run 47645232196). With `env: { Y_NEGZERO: -0 }`, GitHub gives `$Y_NEGZERO` = `0`; lci gives `-0` (all 6 legs). Cause: `internal/workflow/scalar.go:59-68` (`literalText`) reads the YAML integer `-0` as a float64 and calls `expr.FormatNumber`.

Duplicate check: searches "negative zero", "-0 fromJSON" in sankalphs/lci and Sathvikar01/lci: no match (Sathvikar01/lci #921 is about trailing commas in fromJSON, not related).
