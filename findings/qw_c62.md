Checked on main 138b83f2: The node version part is fixed (ADR 0043), but the runner warning that #62
lists as expected is still missing. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49481418469
(fixture `qw-min-uvmatch`, both OS) has the job warning `Node.js 20 is deprecated. The following actions target
Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, astral-sh/setup-uv@v6.8.0`; lci gives
no such annotation. Both actions are shims in lci; a real `using: node20` action was not checked here. No ADR
documents the missing warning.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
