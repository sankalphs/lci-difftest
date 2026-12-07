Also for built-in `shell: bash` / `sh`:

- #91: the same `shell.Line` slash conversion also gives built-in `shell: bash` / `sh` steps a `$0` with
  forward slashes (`C:/...`); GitHub's `$0` has backslashes (xn-fuzz1 `P*_bs`, run [47747003320](https://github.com/sankalphs/lci-difftest/actions/runs/47747003320) group).

lci version: 5b2d0a9.
