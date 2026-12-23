Checked on main e0abca6 (Linux, Ubuntu 24.04), from a new clone of the fixture branch: `job-index`, `job-total` and `fail-fast` of a called job under a caller matrix are right now. Two values still differ:

| in a called job with no matrix of its own | GitHub | lci |
|---|---|---|
| `toJSON(matrix)` | `null` | `{}` |
| `strategy.max-parallel` | `1` | `0` |

Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47647482689 (`i-reuse-callmatrix2`, `inner_1` = `inner|null|1|true`), https://github.com/sankalphs/lci-difftest/actions/runs/49202674357 (`sn-min-callmp2`, `1/1/0/true`). A call without a caller matrix is right on both.

Cause: `internal/planner/plan.go`, in the copy of the called job: `out.Matrix = map[string]any{}` and `"max-parallel": float64(0)`. It should be a nil matrix and `1`.

Repro:

```sh
git clone -q -b fx/i-reuse-callmatrix2 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/i-reuse-callmatrix2
lci run --json --os-policy strict --no-cache
```

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
