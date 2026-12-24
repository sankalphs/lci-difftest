A part of this is left on main e0abca6 (Linux, Ubuntu 24.04). In a job of a called workflow under a caller matrix the `strategy` values are now those of one job, but two values still differ from GitHub:

| in the called job | GitHub | lci e0abca6 |
|---|---|---|
| `toJSON(matrix)`, `matrix && 'object' \|\| 'null'` | `null`, `null` | `{}`, `object` |
| `strategy.max-parallel` | `1` | `0` |

- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51479038034 (fixture `mh-min-callmxname`) and https://github.com/sankalphs/lci-difftest/actions/runs/51482290688 (fixture `mh-cm2`: `matrix == null` is true, steps with `if: ${{ !matrix }}` run, steps with `if: ${{ matrix }}` are skipped).
- lci, same fixtures: `matrix == null` is false, the `!matrix` steps are skipped and the `matrix` steps run.
- A call without a matrix is right on main (`null null`). On 5b2d0a9 both calls give `{} object`.

Likely cause: `internal/planner/plan.go:callLeg`: `out.Matrix = map[string]any{}` (should be null, as for a job without a matrix) and `"max-parallel": float64(0)` (should be 1).

```sh
git clone -q -b fx/mh-min-callmxname https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache      # DIFF::matrix={} object   (GitHub: null null)
```
