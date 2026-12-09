Found by differential testing (lci main d3dfd14b): (closed 2026-12-07) still broken on main d3dfd14b for `github.event_path` (the YZ follow-up comment on #59):
  in a job `env:` and a step `env:` GitHub has `github.event_path` null; main gives the event file path. Fixture
  `yz-min-ctxloc`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47974007552: marker `loc_<os>` =
  `$JEP|$SEP|${{ github.event_path != '' }}` is `false|false|true` on GitHub, `true|true|true` on main (Windows and WSL).
  Same on 5b2d0a9. `run:` matches. (#414 in the same fixture, marker `rd`, is fixed on main.) Duplicate search
  `event_path` (sankalphs/lci, Sathvikar01/lci): only #59, #413, #414.
