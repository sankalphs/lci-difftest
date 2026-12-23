More `fromJSON` text that GitHub's runner accepts and lci main e0abca6 refuses (Linux, step `env:`). Fixture `na-json`: 1,800 random JSON-like texts, one step each, run https://github.com/sankalphs/lci-difftest/actions/runs/51278420940. 1,780 agree (387 values that are equal, 1,393 errors on both sides). The other 20 are accepted by GitHub only; besides the forms of `pi-json2` (`new Date(1)`, a text that starts with a comma) these are new:

| text | GitHub | lci |
|---|---|---|
| `{"a": ,}`, `{99: ,}`, `{NaN:\u00a0,}` (no value before the comma) | `{"a": ""}` | step fails |
| `{0://c`, line break, `,"z":1}` (only a comment as the value) | `{"0": "", "z": 1}` | step fails |
| `[{"a":[,2]}]` (no first item) | `[{"a": ["", 2]}]` | step fails |

The first one is what a shell script writes when a variable is empty (`{"count": $N, "ok": true}`): GitHub continues with an empty string, lci stops the step.
