More evidence from differential testing (YZ, lci 5b2d0a9, Windows and WSL): the same field is also wrong in jobs without a matrix.
GitHub gives `1` for every job without a matrix, also when `max-parallel` is set. lci gives `0` (not set) or the
YAML value. With a matrix, an explicit value is kept as is, also when it is more than the leg count, on both sides.
- Evidence: https://github.com/sankalphs/lci-difftest/actions/runs/47973028475 (`yz-ctx2` `strat2.yml`) and
  https://github.com/sankalphs/lci-difftest/actions/runs/47972464353 (`yz-ctx` `strat.yml` job `nomat`).
- Windows lci measured only `nostratwin`; the other rows are Linux lci (ubuntu jobs).
- | job | strategy | GitHub | lci |
  |---|---|---|---|
  | `nostrat` (ubuntu), `nostratwin` (windows) | none | `1` | `0` |
  | `emptystrat` | `strategy: {}` | `1` | `0` |
  | `nomatmp` | `max-parallel: 7`, no matrix | `1` | `7` |
  | `nomat` | `fail-fast: false`, `max-parallel: 3`, no matrix | `1` | `3` |
  | `mpclamp` | matrix 2 legs, `max-parallel: 5` | `5` | `5` (match) |
  | `mpexcl` | 3 legs after exclude, `max-parallel: 10` | `10` | `10` (match) |
  | `mpexpr` | `${{ fromJSON('3') }}`, 4 legs | `3` | `3` (match) |
- Cause (5b2d0a9): `internal/planner/plan.go:570` (`LegContext`) puts `float64(pj.MaxParallel)` in the context. Rule on
  GitHub: no matrix gives `1`; a matrix gives the explicit value, else the leg count (#34).
- Repro: `python harness/difftest.py all yz-ctx2` (job `strat2.yml`). Minimal workflow:
  ```yaml
  on: push
  jobs:
    nostrat:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::nostrat=${{ toJSON(strategy.max-parallel) }}"
    nomatmp:
      strategy:
        max-parallel: 7
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::nomatmp=${{ toJSON(strategy.max-parallel) }}"
  ```
  GitHub `1` and `1`; lci `0` and `7`.
