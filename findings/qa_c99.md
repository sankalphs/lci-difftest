Checked on main 138b83f2: Runner-made warnings of local actions still differ from GitHub, both OSes
(fixtures `qa-min-deprwarn`, run https://github.com/sankalphs/lci-difftest/actions/runs/49326794611, and `qa-meta1`,
run https://github.com/sankalphs/lci-difftest/actions/runs/49326089862):
- `deprecationMessage: ''` with the input given: GitHub warns `Input 'old' has been deprecated with message: ` (empty
  message); lci gives no warning (`internal/runner/action.go:363` skips an empty message). The runner stores every
  string message (`ActionManifestManager.ConvertInputs`).
- `with: { OLD: v }` for the declared input `old` with a deprecation message: GitHub gives no warning, because the
  runner's `Deprecated` map is a plain case-sensitive `Dictionary` looked up by the `with:` key; lci warns
  `Input 'OLD' has been deprecated with message: use new` (it matches with `ordinal.Fold`). The input value itself is
  matched without case on both sides.
- Order: GitHub writes the deprecation warning first, then `Unexpected input(s) 'bogus', valid inputs are ['old']`;
  lci writes them the other way round (`internal/runner/action.go:357-366`).
- A node action with `post:`: GitHub repeats both warnings in the post step (the runner's `ActionRunner` checks the
  inputs again for each stage); lci gives them only at the main step (`internal/runner/action.go:1183` writes the
  post's input warnings to `io.Discard`).
- No lci annotation for: a directory with no `action.yml`, `action.yaml` or `Dockerfile` (GitHub: `Can't find
  'action.yml', 'action.yaml' or 'Dockerfile' under '<path>'. Did you forget to run actions/checkout before running
  your local action?`); a `post-if: 'success('` that does not parse (GitHub: `The template is not valid. ...
  ParseException: Unexpected end of expression: '('. ...` in the post step). In both cases the step result matches
  (failure).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
