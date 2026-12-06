"""Build issues-v.json from the child V findings (findings/v.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

exp_body = f"""## Problem

Nested function calls in one expression take exponential time in lci. At depth 48 lci does not end. GitHub runs it at once.

```yaml
on: push
jobs:
  m:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::fn=${{{{ format('{{0}}', format('{{0}}', format('{{0}}', ... 'z' ...))) }}}}"   # 48 nested format() calls
```

- Expected (GitHub, {R}47671043723): job `m` passes, `DIFF::fn=z`.
- Actual (lci, WSL): the run did not end in 55 min. A direct rerun used 263% CPU. `timeout 90 lci run` did not stop it (still running at 153 s), so SIGTERM does not stop expression evaluation. The SIGQUIT stack shows many nested `expr.funcCalls` frames under `runner.(*run).script`.
- Times (Windows, `lci run` of one step): nested `format()` depth 12: 1.2 s, 16: 1.6 s, 18: 3.1 s, 20: 8.9 s, 22: 36.4 s. `toJSON()` depth 20: 9.5 s. Not slow: `contains()` depth 20, `join()` depth 10, 30 nested parens.

Fast repro: `python findings/v_fntime.py <empty dir> format=18 format=20 format=22` in sankalphs/lci-difftest (main). It writes one workflow per depth into a new git repo and times `lci run`. Do not run the harness on `v-xfn48`: WSL lci spins until it is killed.

Likely cause: `internal/expr/rewrite.go:306` `funcCalls` evaluates each argument with `sub` (`internal/expr/expr.go:251`), which runs the whole `rewrite` again on the inner call. Then the `for` loop lexes the changed `src` again and rewrites the inner calls again. Each nested level about doubles the work.

Two fixes: make the rewrite linear, and let a signal stop the run while it evaluates.

Related: Sathvikar01/lci#728 (the pass ordering that added `sub`). See also the depth limit in the next issue on GitHub limits."""

limits_body = f"""GitHub refuses or fails these at its documented limits; lci runs them. Fixtures in sankalphs/lci-difftest.

## Problem 1: expression length (21000) and depth (50)

- `v-xlen21k`: one `${{{{ format('{{0}}', '<21000 chars>') }}}}` (21010 chars). GitHub ({R}47671027845): `Invalid workflow file: Exceeded max expression length 21000`, no jobs.
- `v-xdep52`: `${{{{ ((((...1...)))) == 1 }}}}` with 52 parens. GitHub ({R}47671037081): workflow file issue, no jobs.
- `v-xfn52`: 52 nested `format()`. GitHub ({R}47671047512): `Exceeded max expression depth 50: ''{{0}}''. Located at position 694 within expression: format('{{0}}', ...`.
- Just under (`v-xlen20k`, 20990 chars; `v-xdep48`, 48 parens): pass on both.
- Actual (lci, both OSes): jobs `m`, `side`, `after` all pass for length and paren depth. Call depth hangs (see the exponential-time issue).
- Likely cause: no length or depth check in `internal/expr` or `internal/workflow/load.go`.

## Problem 2: workflow file over 500 KB

- `v-size520k`: one job whose `run:` has 532,480 bytes of `: xxx` comment lines.
- Expected (GitHub, {R}47671063324): failure, no jobs: `Workflow file exceeds the maximum allowed size of 500 KB.` `v-size490k` runs on both.
- Actual (lci): `m`, `side`, `after` pass.
- Likely cause: no size check in `internal/workflow/load.go`.

## Problem 3 (low): evaluated `run:` over the template size limit

- `v-jobout` job `s2m`: a step output of 2,000,000 chars, then a step with `run: cat > v.txt <<'EOF_V'` / `${{{{ steps.p.outputs.v }}}}` / `EOF_V`.
- Expected (GitHub, {R}47677850072): `##[error]The template is not valid. System.InvalidOperationException: Maximum object size exceeded`; the step fails. 1,000,000 chars runs.
- Actual (lci): the step runs; `wc -c` = 2000000.
- Likely cause: no size limit on evaluated step inputs (`internal/expr` `InterpolateString`).

ADRs: `docs/DECISIONS.md` has no decision on these limits."""

matrix_body = f"""## Problem

A matrix with more than 256 legs stops the whole lci run at load time. GitHub fails only that job at run time; other jobs run.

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
      - run: echo "DIFF::m_result=${{{{ needs.m.result }}}}"
```

- Expected (GitHub, {R}47670965363): annotation `Strategy for job 'm' produced 257 configurations which exceeds the maximum of 256 configurations`; `side` runs; `after` runs with `m_result=failure`. Same for include-only (`v-mxinc257`, {R}47670971049), an include that adds a leg (`v-mxadd257`, {R}47670975768) and a literal `fromJSON('{{"x":[...]}}')` (`v-mxlit257`, {R}47670981330).
- Actual (lci, both OSes): exit 2, `config.expression_invalid` `over.yml:8: job m: the matrix makes more than 256 jobs, the GitHub limit`. No job runs: not `side`, not `after`, and not the jobs of other workflow files.
- Matches: a dynamic `fromJSON(needs.*)` matrix with 257 legs (lci fails the job at run time); exactly 256 legs after `exclude` (`v-mx256`, {R}47677870391); `if: false` with 257 legs (both skip without an error).

Likely cause: `internal/planner/matrix.go:174,200` `errMatrixTooLarge` is returned from `legs` (`internal/planner/plan.go:786`) as `expressionError`, a plan error. It should be a failed job, as the run-time path (`MatrixAtRunTime`) already does.

Related: Sathvikar01/lci#39 (closed; asked for this structured error), #49 (one invalid file stops the run; here GitHub does not treat the file as invalid)."""

depth_body = f"""## Problem

lci refuses a caller plus 10 levels of reusable workflows. GitHub runs it and refuses only the 11th level.

Fixture `v-call11`: `chain.yml` (`on: push`) calls `r1.yml`, `r1` calls `r2`, ..., `r9` calls `r10`, and `r10` has a job `leaf` (`run: echo`). All `r*.yml` are `on: workflow_call`.

- Expected (GitHub, {R}47671082255): success; job `m / c1 / ... / c9 / leaf` runs. One more level (`v-call12`, {R}47677855987) fails: `job "c10" calls workflow "./.github/workflows/r11.yml", but doing so would exceed the limit on called workflow depth of 10`.
- Actual (lci, both OSes): exit 2, `config.workflow_invalid` `.github/workflows/r9.yml:3: job c9: workflows are nested more than 10 levels`.
- Matches: `v-call10` (caller + 9); 50 unique reusable workflows run and 51 are refused on both (`v-call50`, `v-call51`).

Likely cause: `internal/workflow/call.go:138` `if depth+1 >= maxCallDepth` with `maxCallDepth = 10`. The comment at line 65 says "the top-level caller and nine levels". GitHub allows 10 called workflows (11 files in the chain).

Related: Sathvikar01/lci#546 (cycle detection, same check)."""

outputs_body = f"""## Problem

When a job's outputs total more than 1,048,576 bytes, GitHub fails the job and drops its outputs. lci passes the job and the whole value.

```yaml
on: push
jobs:
  o530000:
    runs-on: ubuntu-latest
    outputs:
      v: ${{{{ steps.p.outputs.v }}}}
    steps:
      - id: p
        run: python -c "import os;open(os.environ['GITHUB_OUTPUT'],'a').write('v=A'+'a'*(530000-3)+'aZ\\n')"
  c:
    needs: [o530000]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::o530000=${{{{ needs.o530000.result }}}} empty=${{{{ needs.o530000.outputs.v == '' }}}}"
```

- Expected (GitHub, {R}47679767870): job `o530000` fails with all steps green and the annotation `Job outputs exceed 1,048,576 bytes`. `c` prints `failure empty=true`. 520,000 chars passes, so the limit seems to count 2 bytes per char (UTF-16).
- The limit is for the sum of the job's outputs (`v-min-total`, {R}47686487926): 2 outputs of 300,000 chars fail, 2 of 250,000 pass. `v-jobout` ({R}47677850072): 900k, 1.04M, 1.1M and 2 x 600k all fail.
- Actual (lci, both OSes): the producer passes, `needs.<job>.result` is `success`, and the consumer gets the whole value (`o530000=success empty=false`). A green run that GitHub fails.

Likely cause: `internal/runner/leg.go:316` `jobOutputs` has no size check.

Related: #100, #36 (failed-job outputs, not size)."""

artifact_body = f"""## Problem

```yaml
      - uses: actions/upload-artifact@v4
        id: u
        continue-on-error: true
        with:
          name: aaaa...   # 256 chars
          path: calc.py
      - if: always()
        run: echo "DIFF::a256=${{{{ steps.u.outcome }}}}"
```

- Expected (GitHub, {R}47671068707): `a256=success`. Names of 300 and 1024 chars fail with `Failed to CreateArtifact: ... (400) Bad Request: name invalid length for artifact name: must be between 1 and 256 characters`.
- Actual (lci): `a256=failure`. Linux: `rename .../artifacts.upload-NNN .../artifacts/aaaa...: file name too long`. Windows: `The filename, directory name, or volume label syntax is incorrect.` Over 256 chars lci also fails, but with this file system error, not GitHub's message.

Likely cause: `internal/shims/artifacts.go:133` `storeName` uses the artifact name as one directory name, and a path component is at most 255 chars (NTFS, ext4). There is also no 256-char check before the store. Fix idea: store under a hashed or encoded directory name, and check the 1-256 length with GitHub's message.

Related: Sathvikar01/lci#475 (trailing-dot names, `storeName`)."""

issues = [
    {'key': 'v1-nested-call-exponential', 'fx': 'v-xfn48',
     'title': 'Nested format()/toJSON() calls take exponential time: depth 22 = 36 s, depth 48 never ends and ignores SIGTERM (GitHub: instant)',
     'body': exp_body},
    {'key': 'v2-github-limits', 'fx': 'v-xlen21k',
     'title': 'GitHub size limits not enforced: expression length 21000 / depth 50, workflow file 500 KB, evaluated run: size',
     'body': limits_body},
    {'key': 'v3-matrix-256', 'fx': 'v-mx257',
     'title': 'A matrix over 256 legs stops the whole run at load time; GitHub fails only that job and runs the others',
     'body': matrix_body},
    {'key': 'v4-call-depth', 'fx': 'v-call11',
     'title': 'Reusable workflow depth off by one: caller + 10 called levels refused; GitHub allows 10',
     'body': depth_body},
    {'key': 'v5-job-outputs-size', 'fx': 'v-min-sizes',
     'title': 'Job outputs over 1,048,576 bytes pass; GitHub fails the job and drops its outputs',
     'body': outputs_body},
    {'key': 'v6-artifact-name-256', 'fx': 'v-names',
     'title': 'upload-artifact: a 256-char name fails (file name too long); GitHub accepts 1-256 chars',
     'body': artifact_body},
]
json.dump(issues, open('issues-v.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
