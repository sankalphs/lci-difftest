Related case: a shim that does not produce the action's own warning at all.

`actions/setup-java@v4`: the current `v4` tag (cf277c6) calls `core.warning(DEPRECATION_WARNING)` first in `run()`, with no condition. GitHub logs `##[warning]setup-java v4 is deprecated and will no longer receive updates. Please migrate to actions/setup-java@v5.` and adds a `warning` annotation on every v4 call.

lci 5b2d0a9 (Windows and WSL): the setup-java shim prints no such line and makes no annotation. Step and job results match; v5 legs match.

- Fixture: `fixtures/zm-min-setupjava-v4-warn` in sankalphs/lci-difftest (`python harness/difftest.py all zm-min-setupjava-v4-warn`).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/47715834733/job/146291728387 (ubuntu v4), https://github.com/sankalphs/lci-difftest/actions/runs/47715834733/job/146291728668 (windows v4).
- Likely place: `internal/shims/setup.go`, the java branch (`javaInputs`). A fix for the missing annotations alone would not show this warning, because the shim never makes it.

Low value, but every `actions/setup-java@v4` workflow shows it on GitHub.
