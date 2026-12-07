Also `core.symlinks`: isolated legs on Windows get `core.symlinks=false` from the host, but the GitHub windows image has `true`. Committed symlinks are plain text files in lci and real links on GitHub. The host can make symlinks (Developer Mode), so this is lci's choice for its own clone. Fixture `xu-co-opts-iso` (sankalphs/lci-difftest, `findings/xu.md`).

lci version: 5b2d0a9.
