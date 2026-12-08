More evidence from differential testing (YZ, lci 5b2d0a9, Windows and WSL): `github.event_path` behaves the same. GitHub has it `null`
in a step `env:` and in a job `env:`; lci gives the event file path. `run:` matches (set on both).
- Evidence: https://github.com/sankalphs/lci-difftest/actions/runs/47974007552 (`yz-min-ctxloc`): marker
  `loc_<os>` = `$JEP|$SEP|${{ github.event_path != '' }}` is `false|false|true` on GitHub, `true|true|true` in lci
  (Windows and Linux). `yz-srv2` shows the same for job `env:`: also `github.env`/`path` null there on GitHub,
  `""` in lci, so only `event_path` differs in a comparison.
- Cause: `internal/runner/step.go` `stepEnvAs` (named in #59) and the job env evaluation put `EventPath` in the
  context.
