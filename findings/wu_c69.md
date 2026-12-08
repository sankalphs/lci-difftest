Found by differential testing (lci 5b2d0a9): an isolated Windows leg (`--isolate`, `isolate: true`, `lci push`) takes the
  user's global `core.autocrlf`. With `false` or `input` (common on Windows), text files without an eol rule are LF
  in lci; GitHub windows-latest has system `core.autocrlf=true` and checks out CRLF. A golden-file test then passes in
  lci and fails on GitHub (false green). lci forces the runner value only for Linux/macOS legs (`fresh.go:165`,
  Sathvikar01/lci#306). Fix idea: write `core.autocrlf=true` into the local config of a Windows leg's clone.
  Repro (no host config change): clone `fx/wu-eol-iso`; scratch file `gcfg` = `[core] autocrlf = false`;
  `LCI_SLOTS=0 GIT_CONFIG_GLOBAL=<gcfg> lci run --json --isolate --job golden` (`LCI_SLOTS=0`: a reused slot hides
  it, finding 2). GitHub windows-latest fails, `golden.want=616c7068610d0a626574610d0a`:
  https://github.com/sankalphs/lci-difftest/actions/runs/48019233972/job/147315861473. lci passes,
  `golden.want=616c7068610a626574610a`; with the default host config it fails as GitHub. Output: `findings/out_wu_5.log` in sankalphs/lci-difftest.
  lci 5b2d0a9. Searched `autocrlf`, `CRLF`, `eol` on both repos.
  Also: dangling and chained committed symlinks (`link/dangle -> ../t/nowhere.txt`, `link/absdangle ->
  /nonexistent-wu-dir/x`, `link/chain -> tofile`) are text files on Windows in lci (shared and isolated), real links on
  GitHub (`test -L` true; wu-link, https://github.com/sankalphs/lci-difftest/actions/runs/48019247403). Same
  `core.symlinks=false` cause; add only if useful.
