Another load-time stop of the whole run (low): a job `name:` expression that fails at run time.

- OS: both. Low-medium (both sides are red, but lci runs no other job or workflow).
- Minimal workflow (`fixtures/xa-min-jobname-expr`), `jx.yml`:
  ```yaml
  on: push
  jobs:
    j:
      name: j ${{ fromJSON('{') }}
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::j=1"}]
    ok:
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::ok=1"}]
  ```
  plus `other.yml` with one passing job.
- Reproduce: `python harness/difftest.py all xa-min-jobname-expr` (report: lci error, `jx.yml/ok` and
  `other.yml/other` only on GitHub).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47730499606 and [47730499546](https://github.com/sankalphs/lci-difftest/actions/runs/47730499546)): job `ok`
  passes, job `j` is never created, the run is `failure` with the run annotation
  `Error when evaluating 'name' for job 'j'. .github/workflows/jx.yml (Line: 5, Col: 11): Error from function 'fromJSON': ...`.
  `other.yml` passes. On GitHub a matrix name `${{ fromJSON(matrix.v) }}` acts the same (xa-jn-bad, run
  [47729849294](https://github.com/sankalphs/lci-difftest/actions/runs/47729849294): only `ok` runs). lci stopped at job `j` there, so its matrix variant was not reached.
- Actual (lci, both hosts): exit 2, `config.expression_invalid` `.github/workflows/jx.yml:4: job j: expression "fromJSON('{')": Invalid JSON`;
  no job runs, also not `ok` and not `other.yml`.
- Likely cause: `internal/planner/matrix.go:437` `legName` returns the interpolation error, and the plan stops.
- Duplicates: same class as #49 (one invalid file stops the run), #135 (matrix > 256), #165 (unknown shell):
  load-time refusal where GitHub fails one job. Probably a comment on #49 or #135, not a new issue.

lci version: 5b2d0a9 (Windows and WSL).
