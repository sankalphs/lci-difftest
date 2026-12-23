Checked on main e0abca6 (Linux, Ubuntu 24.04), from a new clone of the fixture branch: the leg names are right now, except for a called job that its `if:` skips under a caller matrix. The comment of 2026-12-09 is still true.

```yaml
jobs:
  osx:
    strategy: {matrix: {v: [xa, xb]}}
    uses: ./.github/workflows/_c.yml      # its job `deploy` is skipped by if:
```

| | name of the skipped job |
|---|---|
| GitHub | `osx (xa) / deploy` |
| lci | `osx / deploy` |

The status (skipped) is the same. Fixture `wa-min-stratwith`, run https://github.com/sankalphs/lci-difftest/actions/runs/47974905732.

Repro:

```sh
git clone -q -b fx/wa-min-stratwith https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/wa-min-stratwith
lci run --json --os-policy strict --no-cache
```

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
