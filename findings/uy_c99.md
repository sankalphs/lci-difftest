More evidence from differential testing (UY, lci 5b2d0a9, Windows): on windows-latest, GitHub writes a warning
annotation for each node-action input over 32766 characters:
`Environment variable 'INPUT_V' exceeds the maximum supported length. Environment variable length: 40000 , Maximum supported length: 32766`.
The warning comes once for the main step and once for the post step (40000, 100000 and 140000 chars; 6 warnings). Run
https://github.com/sankalphs/lci-difftest/actions/runs/48247627374, job `node (windows-latest)`, fixture `uy-io`
(`node.yml`). lci (Windows) gives no annotation: `result.json` `annotations` is empty. The step behavior matches: the
action reads all 140000 characters on both. Source: actions/runner `src/Runner.Worker/Handlers/Handler.cs`
`AddEnvironmentVariable` (`#if OS_WINDOWS`, `_environmentVariableMaximumSize = 32766`). Only `INPUT_*` and the PATH
with GITHUB_PATH entries prepended go through it; a step `env:` or GITHUB_ENV value does not. main (4e2d132b) has no such
warning either (`git grep 32766` in `internal/` gives no match).
