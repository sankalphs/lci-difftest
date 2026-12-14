Checked on main 6a2dd183 and on a build of main 138b83f2; job names over 100: GitHub cuts a job name
by UTF-8 bytes, not characters: a name over 100 bytes becomes the longest prefix of at most 97 bytes (at a
character boundary) + `...`. lci cuts at 100 characters (runes). GitHub run
https://github.com/sankalphs/lci-difftest/actions/runs/49254580061 (ro-min-jnbytes; also ro-jn
https://github.com/sankalphs/lci-difftest/actions/runs/49252977096):

| job `name:` (text) | GitHub | lci (both hosts; installed, main and 5b2d0a9 builds) |
|---|---|---|
| 60 x `é` (60 chars, 120 bytes) | 48 x `é` + `...` | not cut |
| 20 x `日本` (40 chars, 120 bytes) | 32 chars + `...` | not cut |
| 98 x `a` + `😀` (99 chars, 102 bytes) | 97 x `a` + `...` | not cut |
| 96 x `a` + `😀bbbb` (101 chars) | 96 x `a` + `...` (99 chars) | 96 x `a` + `😀...` |
| 50 x `😀` + `c` | 24 x `😀` + `...` | not cut |
| default matrix name `jb3 (` + 60 x `é` + `)` | cut to 97 bytes + `...` | not cut |

Minimal fixture `ro-min-jnbytes`:
```yaml
on: push
jobs:
  jb1:
    name: "éééééééééééééééééééééééééééééééééééééééééééééééééééééééééééé"   # 60 x é
    runs-on: ubuntu-latest
    steps: [{run: echo "DIFF::jb1=$GITHUB_JOB"}]
```
Steps: `lci run --json --parallel 1`, read `jobs[].legs[].name`. Likely cause: `internal/planner/matrix.go:710`
`cutJobName` counts `[]rune`; GitHub counts UTF-8 bytes. Severity: low (display, job pairing by name).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
