More evidence from differential testing (YD, lci 5b2d0a9, Windows and WSL).

### `GITHUB_ACTION_REPOSITORY` / `GITHUB_ACTION_REF` unset (GitHub `""`) also in local node and composite actions

- `yd-env` (run [47800672073](https://github.com/sankalphs/lci-difftest/actions/runs/47800672073)), both OS: in a local node20 action (`n1.has.*`, `o1.has.*`) and in a local composite
  step (`cp.repo`, `cp.ref`), GitHub has both variables defined and empty; lci leaves them unset. The `#58` comment
  already lists them for run steps. `github.action_repository` / `action_ref` (context) are `""` on both (match).
