# Findings v: GitHub Actions limits and large inputs

lci version: Windows `lci 0.0.0-dev+1bd0c06`, WSL build of `bfbcbe4` (same tree).
Fixtures are made by `findings/v_gen.py`. Reproduce any finding: `python findings/v_gen.py <fixture>`, then
`python harness/difftest.py all <fixture>` (run from the lci-difftest root).
Each fixture also has `tests.yml`: a green and a red (planted `mean()` bug) unittest job on ubuntu + windows.
These jobs MATCH in every fixture, except where #49 (invalid file stops the whole lci run) hides them.

## 1. Nested function calls in one expression take exponential time; lci hangs at depth 48 (GitHub: instant)

- OS: both (any job that evaluates the expression).
- Minimal workflow (`v-xfn48`, depth 48; lower depths show the growth):

```yaml
on: push
jobs:
  m:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::fn=${{ format('{0}', format('{0}', format('{0}', ... 'z' ...))) }}"   # 48 nested format() calls
```

- Reproduce (fast, local only): `python findings/v_fntime.py <empty dir> format=18 format=20 format=22` (writes a
  `windows-latest` workflow per depth into a new git repo and times `lci run`). Measured: nested `format()` depth 12: 1.2 s,
  16: 1.6 s, 18: 3.1 s, 20: 8.9 s, 22: 36.4 s. `toJSON()` depth 20: 9.5 s. Not slow: `contains()` depth 20, `join()` depth 10,
  30 nested parens (1.1 s each). `fromJSON`/`case` not timed.
  Warning: `difftest.py all v-xfn48` makes WSL lci spin until the harness is killed.
- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47671043723 : job `m` success, `DIFF::fn=z`.
  At depth 52 GitHub refuses the file (see finding 2).
- Actual: the WSL lci run did not end in 55 min (harness killed). A direct rerun used 263% CPU; `timeout 90 lci run` did not
  stop it (still running at 153 s: SIGTERM does not stop expression evaluation). The SIGQUIT stack shows many nested
  `expr.funcCalls` frames (under `runner.(*run).script`).
- Likely cause: `internal/expr/rewrite.go:306` `funcCalls` evaluates each argument with `sub` (`internal/expr/expr.go:251`),
  which runs the whole `rewrite` again on the inner call; then the `for` loop lexes the changed `src` again and rewrites the
  inner calls again. Each nested `format()`/`toJSON()` level about doubles the work.
- Duplicate check: "exponential", "nested format", "expression depth" on both repos: no match. Related: Sathvikar01 #728 (pass
  ordering that added `sub`), #483 (YAML alias blow-up, other code).

## 2. Expressions over GitHub's max length (21000) or max depth (50) are accepted

- OS: both (load time).
- Minimal workflows: `v-xlen21k` (one `${{ format('{0}', '<21000 chars>') }}`, 21010 chars) and `v-xdep52`
  (`${{ ((((...1...)))) == 1 }}` with 52 parens). `v-xfn52` (52 nested `format()`) also.
- Expected (GitHub), file refused, no jobs:
  - length: https://github.com/sankalphs/lci-difftest/actions/runs/47671027845 "Invalid workflow file: Exceeded max expression length 21000"
  - depth (parens): https://github.com/sankalphs/lci-difftest/actions/runs/47671037081 (workflow file issue, no jobs)
  - depth (calls): https://github.com/sankalphs/lci-difftest/actions/runs/47671047512 "Exceeded max expression depth 50: ''{0}''. Located at position 694 within expression: format('{0}', ..."
  - Just under: `v-xlen20k` (20990 chars) and `v-xdep48` (48 parens) pass on GitHub and on lci.
- Actual: lci runs jobs `m`, `side`, `after` (all success) for length and paren depth. For call depth, lci hangs (finding 1).
- Likely cause: no length or depth check in `internal/expr` or `internal/workflow/load.go` (grep `21000`, `MaxDepth`: none).
- Duplicate check: "expression depth", "expression length" on both repos: no match.

## 3. A matrix over 256 legs stops the whole lci run at load time; GitHub fails only that job at run time

- OS: both. Static product, include-only, include that adds a leg, and a literal `fromJSON('{"x":[...]}')` all behave the same.
  A dynamic `fromJSON(needs.*)` matrix MATCHES (lci fails the job at run time).
- Minimal workflow (`v-mx257`):

```yaml
on: push
jobs:
  m:
    strategy:
      matrix:
        x: [1, 2, ..., 257]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::leg=ok"
  side:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::side=ran"
  after:
    needs: [m]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::m_result=${{ needs.m.result }}"
```

- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47670965363 : annotation "Strategy for job 'm'
  produced 257 configurations which exceeds the maximum of 256 configurations"; `side` runs, `after` runs with
  `m_result=failure`. Same for `v-mxinc257` (run 47670971049), `v-mxadd257` (47670975768), `v-mxlit257` (47670981330).
- Actual: `lci run` exit 2, `config.expression_invalid` "over.yml:8: job m: the matrix makes more than 256 jobs, the GitHub
  limit"; no job runs (`side`, `after`, and `tests.yml` jobs too).
- Likely cause: `internal/planner/matrix.go:174,200` `errMatrixTooLarge` is returned from `legs` (`internal/planner/plan.go:786`)
  as `expressionError` (a plan error) instead of a failed job, as the run-time path (`MatrixAtRunTime`) already does.
- Duplicate check: "matrix 256", "256 configurations": Sathvikar01 #39 (closed) asked for this structured error; it differs from
  GitHub. #49 is related (one invalid file stops the run) but here GitHub does not treat the file as invalid at all.
- Just under: `v-mx256` (16 x 17 with `exclude: b: 17` = 256 legs) MATCHES: 256 legs + side + after succeed on both
  (https://github.com/sankalphs/lci-difftest/actions/runs/47677870391). GitHub counts after the exclude, as lci does.

## 4. Reusable workflow depth is off by one: lci refuses caller + 10 levels, which GitHub runs

- OS: both (load time).
- Minimal workflow (`v-call11`): `chain.yml` (on: push) calls `r1.yml`, `r1` calls `r2`, ... `r9` calls `r10`, `r10` has job
  `leaf` (`run: echo`). All `r*.yml` are `on: workflow_call`.
- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47671082255 success, job
  `m / c1 / ... / c9 / leaf` ran. One more level (`v-call12`) fails:
  https://github.com/sankalphs/lci-difftest/actions/runs/47677855987 'job "c10" calls workflow "./.github/workflows/r11.yml",
  but doing so would exceed the limit on called workflow depth of 10'. So GitHub allows 10 called levels below the caller.
- Actual: exit 2, `config.workflow_invalid` ".github/workflows/r9.yml:3: job c9: workflows are nested more than 10 levels".
  `v-call10` (caller + 9) MATCHES.
- Likely cause: `internal/workflow/call.go:138` `if depth+1 >= maxCallDepth` with `maxCallDepth = 10` (comment at line 65 says
  "the top-level caller and nine levels"). GitHub's limit is 10 called workflows (11 files in the chain).
- Duplicate check: "nested more than 10", "reusable levels": Sathvikar01 #546 (cycle detection, closed) touches the same check;
  no match for the limit value.
- Also: the 50 unique reusable workflows limit MATCHES (`v-call50` runs, `v-call51` refused on both: "too many workflows are
  referenced, total: 51, limit: 50").

## 5. Job outputs over GitHub's 1,048,576-byte limit: GitHub fails the job and drops the outputs; lci passes them

- OS: both.
- Minimal workflow (`v-min-sizes`, ubuntu; `v-jobout` has the same on both OSes):

```yaml
on: push
jobs:
  o530000:
    runs-on: ubuntu-latest
    outputs:
      v: ${{ steps.p.outputs.v }}
    steps:
      - id: p
        run: python -c "import os;open(os.environ['GITHUB_OUTPUT'],'a').write('v=A'+'a'*(530000-3)+'aZ\n')"
  c:
    needs: [o530000]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::o530000=${{ needs.o530000.result }} empty=${{ needs.o530000.outputs.v == '' }}"
```

- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47679767870 : job `o530000` failure with all
  steps green, annotation "Job outputs exceed 1,048,576 bytes"; `c` prints `failure empty=true`. 520000 chars passes.
  Inference: the limit counts about 2 bytes per char (UTF-16), about 524,288 ASCII chars.
  The limit is for the sum of the job's outputs (`v-min-total`): 2 outputs x 300,000 chars fails, 2 x 250,000 passes:
  https://github.com/sankalphs/lci-difftest/actions/runs/47686487926 (lci: both success).
  `v-jobout`: https://github.com/sankalphs/lci-difftest/actions/runs/47677850072 (900k, 1.04M, 1.1M, 2 x 600k all fail).
- Actual: the producer job is success, `needs.<job>.result` is `success`, and the consumer gets the whole value
  (`o530000=success empty=false`; `wc` = 1100000 for the 1.1M case).
- Likely cause: `internal/runner/leg.go:316` `jobOutputs` has no size check.
- Duplicate check: "job outputs size", "1 MB output" on both repos: no match. #100/#36 are about failed outputs, not size.

## 6. upload-artifact: a 256-char name fails in lci (directory name too long); GitHub accepts up to 256

- OS: both (Windows: "The filename, directory name, or volume label syntax is incorrect"; Linux: name over 255 bytes).
- Minimal workflow (`v-names`, jobs `a256`, `a300`, `a1024`):

```yaml
      - uses: actions/upload-artifact@v4
        id: u
        continue-on-error: true
        with:
          name: aaaa...   # 256 chars
          path: calc.py
      - if: always()
        run: echo "DIFF::a256=${{ steps.u.outcome }}"
```

- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47671068707 : `a256=success`; 300 and 1024 chars
  fail with "Failed to CreateArtifact: ... (400) Bad Request: name invalid length for artifact name: must be between 1 and
  256 characters".
- Actual: `a256=failure`. Linux: `rename .../artifacts.upload-NNN .../artifacts/aaaa...: file name too long`. Windows (local
  repro): `... The filename, directory name, or volume label syntax is incorrect.` Over 256 chars, lci also fails, but with this
  file system error, not GitHub's message.
- Likely cause: `internal/shims/artifacts.go:133` `storeName` uses the artifact name as one directory name; a component is at
  most 255 chars (NTFS, ext4). Also no 256-char length check before the store.
- Duplicate check: "artifact name length", "artifact name 256", "storeName" on both repos: no match. Related code:
  Sathvikar01 #475 (trailing-dot names, `storeName`); #256 is about file names inside the artifact.

## 7. A workflow file over 500 KB runs in lci; GitHub refuses it

- OS: both (load time). Low priority.
- Minimal workflow (`v-size520k`): one job whose `run:` has 532,480 bytes of `: xxx` comment lines.
- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47671063324 failure, no jobs: "Workflow file
  exceeds the maximum allowed size of 500 KB." `v-size490k` (490,000 bytes) and `v-size70k` run on both.
- Actual: lci runs `m`, `side`, `after` (success).
- Likely cause: no size check in `internal/workflow/load.go`.
- Duplicate check: "500 KB", "workflow file size": no match.

## 8. (low) A `run:` value over GitHub's template size limit runs in lci; GitHub fails the step

- OS: both.
- Workflow (`v-jobout` job `s2m`): a step output of 2,000,000 chars, then a step with
  `run: cat > v.txt <<'EOF_V'` / `${{ steps.p.outputs.v }}` / `EOF_V`.
- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47677850072 job `s2m`: "##[error]The template is not
  valid. System.InvalidOperationException: Maximum object size exceeded" (step fails; continue-on-error). 1,000,000 chars runs.
  At 1,100,000 chars the GitHub step hung (run 47679767870, cancelled), probably the long log line of the step header (h.md finding 5).
- Actual: lci runs the step; `wc -c` = 2000000.
- Likely cause: no size limit on the evaluated step inputs (`internal/expr` `InterpolateString`).
- Duplicate check: "Maximum object size": no match.

## Notes (not reported as bugs)

- Job `name:` of 150 chars: GitHub shows 97 chars + `...` (100); lci keeps 150. Display only.
- Matches: matrix `if: false` with 257 legs (`v-mxiff`, both skip the job without an error), dynamic `fromJSON` 257 (run-time
  failure, other jobs run), job id of 100 chars refused by both (`v-id100`), self `needs` refused by both (`v-needself`),
  cache key 512 ok / 513 fails (`v-names`), GITHUB_ENV values of 30k/33k/100k/140k chars (Linux 140k: "Argument list too long"
  on both; Windows 140k passes on both), `format()` results of 800 KB and 1.2 MB inside `endsWith()` (`x400k`, `x600k`), step
  outputs of 2 MB read by `endsWith()`, step id of 100 chars refused by both (`v-sid100`), `needs` cycle a -> b -> a refused by
  both (`v-needcyc`).
- Logs (`v-logs`): no truncation difference. GitHub and lci (both OSes) logs hold all 100,000 `line N` lines, the whole
  65,000-char line and 3,000 groups. The line is under 64 KiB; the cut over 64 KiB is filed (Sathvikar01 #468, #560).
- Not tested: invalid characters in ids (lci has `idRE`), more than 50 MB of outputs per run.
- ADRs: `docs/DECISIONS.md` has no decision on these limits (grep matrix 256, levels, artifact name, output size).
- Harness: the GitHub jobs API is read with `per_page=100`, so `v-mx256` shows only 102 GitHub jobs; all 258 GitHub jobs and
  258 lci jobs succeeded (checked with `--paginate`). Reusable call jobs: lci lists each call level as a job, GitHub only the
  leaf (report noise in `v-call10`, `v-call50`).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| v-needself | #49 only (both refuse) | #49 only (both refuse) |
| v-mxdyn257 | MATCH (ubuntu-only, skipped) | MATCH (`m` row only in lci) |
| v-mx256 | MATCH | MATCH (harness shows 100 jobs) |
| v-mx257 | finding 3 | finding 3 |
| v-mxinc257 | finding 3 | finding 3 |
| v-mxadd257 | finding 3 | finding 3 |
| v-mxlit257 | finding 3 | finding 3 |
| v-mxiff | MATCH | MATCH |
| v-jobout | findings 5, 8 | findings 5, 8 |
| v-min-sizes | MATCH (ubuntu-only) | finding 5 (GitHub job `t` hung at 1.1M, cancelled) |
| v-xlen20k | MATCH | MATCH |
| v-xlen21k | MATCH (ubuntu-only) | finding 2 |
| v-xdep48 | MATCH | MATCH |
| v-xdep52 | MATCH (ubuntu-only) | finding 2 |
| v-xfn48 | MATCH (ubuntu-only) | finding 1 (hang) |
| v-xfn52 | MATCH (ubuntu-only) | findings 1, 2 (hang) |
| v-size70k | MATCH | MATCH |
| v-size490k | MATCH | MATCH |
| v-size520k | MATCH (ubuntu-only) | finding 7 |
| v-names | MATCH | finding 6; job name note |
| v-id100 | #49 only | #49 only |
| v-call10 | MATCH (call rows) | MATCH (call rows) |
| v-call11 | finding 4 | finding 4 |
| v-call12 | #49 only | #49 only |
| v-call13 | #49 only | #49 only |
| v-call50 | MATCH (call rows) | MATCH (call rows) |
| v-call51 | #49 only | #49 only |
| v-logs | MATCH | MATCH |
| v-min-total | MATCH (ubuntu-only) | finding 5 |
| v-sid100 | #49 only (both refuse) | #49 only (both refuse) |
| v-needcyc | #49 only (both refuse) | #49 only (both refuse) |
