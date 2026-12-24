Found by differential testing (lci main e0abca6, Linux): two warnings of setup-node and setup-python are missing in lci (setup-go has its one now):

- `Both node-version and node-version-file inputs are specified, only node-version will be used` and `Both python-version and python-version-file inputs are specified, only python-version will be used.` (setup-node and setup-python, all tags tested: v3-v7 and v4-v7). GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51498247048 and https://github.com/sankalphs/lci-difftest/actions/runs/51498253246. lci prints nothing.
- setup-python without a version: `The `python-version` input is not set.  The version of Python currently in `PATH` will be used.` GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51503914312 (step `py`). lci prints nothing.
- setup-dotnet: `The 'dotnet-quality' input can be used only with .NET SDK version in A.B, ... You specified: 10.0.100. 'dotnet-quality' input is ignored.` is missing when the version comes from `global-json-file`. GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51498278364.

Fixtures: branches `fx/mo-nd1`, `fx/mo-py1`, `fx/mo-min-typo`, `fx/mo-dn1` of sankalphs/lci-difftest.
