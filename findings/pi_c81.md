More `fromJSON` text that GitHub's runner accepts and lci main e0abca6 refuses (step `env:`, runner rules). Fixture `pi-json2`, run https://github.com/sankalphs/lci-difftest/actions/runs/51245947820:

| text | GitHub | lci |
|---|---|---|
| `[1,,2]` | `[1, "", 2]` | step fails |
| `new Date(1)` | the string `new Date(\n  1\n)` | step fails |
| `-01` | `-1` | step fails |
| `,` | `""` | step fails |

The other 80 texts of the fixture agree. Only `[1,,2]` is likely in real workflows (a list built with a loop in a shell script).
