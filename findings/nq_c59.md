Checked on main e0abca6 (Linux, Ubuntu 24.04), from a new clone of the fixture branch: `github.event_path` is still set in every `env:`. `github.env`, `path`, `output`, `state` and `step_summary` are right.

`WEP|JEP|SEP|run` = `${{ toJSON(github.event_path != null) }}` in workflow `env:`, job `env:`, step `env:` and `run:` (fixture `sn-min-evpath`, run https://github.com/sankalphs/lci-difftest/actions/runs/49202108504):

| step | GitHub | lci |
|---|---|---|
| first | `false\|false\|false\|true` | `true\|true\|true\|true` |
| second | `false\|false\|true\|true` | `true\|true\|true\|true` |

Cause: `internal/runner/leg.go` sets `c.Github.EventPath` before `r.jobEnv(lr)` evaluates the job env. Low.

Repro:

```sh
git clone -q -b fx/sn-min-evpath https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/sn-min-evpath
lci run --json --os-policy strict --no-cache
```

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
