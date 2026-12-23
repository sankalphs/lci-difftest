Checked on main e0abca6 (Linux): one place is left. In a job of a reusable workflow that is called with a matrix, `strategy.max-parallel` is still `0`; GitHub gives `1`, as `strategy` there is that of the called job (no matrix, `job-total` 1).

Fixture `nx-both`, `top.yml` job `p` (`strategy: {matrix: {i: [a, b]}}`, `uses: ./.github/workflows/_paths.yml`), the called job prints `toJSON(strategy)`:

- GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51453903477): `{"fail-fast":true,"job-index":0,"job-total":1,"max-parallel":1}`
- lci: `{"fail-fast":true,"job-index":0,"job-total":1,"max-parallel":0}`

A called job of a call without a matrix has `1` in lci too. Effect: `xargs -P ${{ strategy.max-parallel }}` or `make -j` with this value has no limit. Cause: `internal/planner/plan.go:CallLegContext` sets the map with `"max-parallel": float64(0)`.

5b2d0a9 gives `0` there too.
