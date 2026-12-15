Checked on main 138b83f2: A `needs:` that names a job that is not in the file still stops the whole run.
693febe5 made `lci run` run the valid workflows beside an invalid file (an invalid job id now goes to
`result.invalid_workflows`, and the other files run). But the unknown `needs` check is in the planner
(`internal/planner/dag.go:31`, also in e363bbc7), after the per-file split, and gives exit 2
`config.workflow_invalid` `.github/workflows/bad.yml:9: job b needs "nope", which is not a job of this workflow`;
no job of any file runs. GitHub fails only that file (run https://github.com/sankalphs/lci-difftest/actions/runs/49484836764,
no jobs) and runs the other workflow (https://github.com/sankalphs/lci-difftest/actions/runs/49484839025, `ok`
success). The same for `needs: "a\x1f"` (a control character; fixture qy-trim, GitHub runs 8 jobs of the valid files).
5b2d0a9 also stops the run (before 693febe5 every invalid file did). Minimal fixture `qy-min-needsunknown`:
`ok.yml` (one job) and `bad.yml` with jobs `a` and `b: {needs: nope, ...}`. Repro: `lci run --json --parallel 1`.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
