More evidence from differential testing (YN, lci 5b2d0a9):

- (unreadable request passes with a note): more forms that pass on the Windows host (host node), where GitHub fails. The WSL legs fail, because there is no host node and the download fails:
  - node `lts/bogus`: `Unable to find LTS release 'bogus' for Node version 'lts/bogus'.`
  - node `stable`: `Unable to find Node version 'stable'`
  - `.nvmrc` = `20.18.0 # LTS`: `Unable to find Node version '20.18.0 # LTS'`. lci note: `cannot read the version request "20.18.0 # LTS"; found node 24.16.0`.
  - setup-go@v6 `go-version: latest`: `Unable to find Go version 'latest' for platform linux and architecture x64.`. This passes on the Windows lci host (host go). It fails in WSL, where lci has no host go and the download fails. The `aliases` map (`version.go:246`) is shared by all tools, so `latest`/`node`/`stable`/`lts` pass for go/python too.

  Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47839113855 (`.nvmrc`), https://github.com/sankalphs/lci-difftest/actions/runs/47838174485 (`yn-node`: `lts/bogus`, `stable`), https://github.com/sankalphs/lci-difftest/actions/runs/47838184039 (`yn-go` `latest6`, job 146694541943).

Same class (a "not checked" note in lci, a failed step on GitHub):

- **setup-java `java-package: bogus`** (the shim gives the note `java-package is not checked`, by design in `ignoredInputs`): GitHub fails (`Could not find satisfied version for SemVer '25'.`, yn-min-java jobs 146703561001 and 146703560932). lci passes on both OSes. Also low: with `cache: bogus`, GitHub installs the JDK and sets the `version` output before the cache error. lci fails before it sets outputs, so with `continue-on-error` the `version` output is `25` on GitHub and empty in lci (`checkJavaCache` runs first, `setup.go:749`).
- **ADR 0082 / psf/black `use_pyproject`** (documented as "not applied, a note"): `use_pyproject: true` with no pyproject.toml fails on GitHub (`'with.use_pyproject' input requires a pyproject.toml file.`, job 146697800361), and it passes in lci (WSL). The same applies to a pyproject.toml without a `black` dependency. If the design stays, this is a false green to note in the ADR.
