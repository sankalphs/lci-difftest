Checked on main e0abca6 (Linux): warnings that older tags of two setup actions make themselves are still missing in lci. GitHub gives one warning annotation for each step below, lci none (fixture `ph-min-setupwarn`, https://github.com/sankalphs/lci-difftest/actions/runs/51248861014):

| step | GitHub warning |
|---|---|
| `actions/setup-java@v1`, `@v2`, `@v3` | `setup-java v1 is deprecated and will no longer receive updates. Please migrate to actions/setup-java@v5.` (with `v2`, `v3` for the others) |
| `actions/setup-dotnet@v1`, `@v2` with `dotnet-version: '8.0.x'` | `.NET 8.0 is no longer supported and will not receive security updates in the future. Please refer to https://aka.ms/dotnet-core-support for more information about the .NET support policy.` |

`setup-java@v4` (the shim gives its warning), `setup-java@v5` and `setup-dotnet@v3`, `@v4` match. The setup-dotnet text comes from `src/installer.ts` of v1 and v2, when the release index says that the channel is at its end of life; v3 and later do not have it.

Repro: `python3 harness/linux_host.py all ph-min-setupwarn`, then `python3 findings/ph_ann.py ph-min-setupwarn` in sankalphs/lci-difftest.
