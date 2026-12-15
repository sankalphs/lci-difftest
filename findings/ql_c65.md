Checked on main 138b83f2: `steps.<id>.outputs.*` still lists outputs set with a stdout `::set-output`
command in sorted name order; GitHub uses the write order. The comment of 2026-12-13 reported this on 6a2dd183;
it is unchanged on 138b83f2 and on a main e363bbc7 build (Linux, run by hand). Cause:
`internal/runner/step.go:742` copies the stdout outputs with `for _, k := range sortedKeys(out.outputs) {
sr.putOutput(...) }`, so `OutputOrder` is sorted; outputs from `GITHUB_OUTPUT` keep their order. A step that runs
`echo "::set-output name=zz::1"`, then `aa` = 2, then `mm` = 3: `join(steps.cmd.outputs.*, ',')` is `1,2,3` on
GitHub and `2,3,1` in lci (Windows and Linux); the same values in `GITHUB_OUTPUT` give `1,2,3` on both. A step
that writes `zz` with `::set-output`, `aa` to `GITHUB_OUTPUT`, then `mm` with `::set-output`: GitHub `1,3,2`,
lci `3,1,2`. Runs https://github.com/sankalphs/lci-difftest/actions/runs/49447048827 (fixture
`ql-min-outorder`) and https://github.com/sankalphs/lci-difftest/actions/runs/49447213567 (fixture
`ql-needsorder`, marker `mix`).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
