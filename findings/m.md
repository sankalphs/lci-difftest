# Findings: prefix m (expression functions and contexts)

lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `bfbcbe4` (same tree).

## 1. The index wildcard `[*]` makes the workflow invalid; GitHub accepts it as the `.*` filter

- OS: both
- lci version: 0.0.0-dev+1bd0c06 (Windows), bfbcbe4 (WSL)
- Fixture: `m-min-idxwild`
- Minimal workflow:

```yaml
name: wild
on: push
jobs:
  wild:
    runs-on: ubuntu-latest
    steps:
      - env:
          W1: ${{ toJSON(fromJSON('[1,2]')[*]) }}
          W2: ${{ toJSON(fromJSON('[[1,2],[3]]')[*][*]) }}
          W3: ${{ toJSON(fromJSON('[{"a":1},{"a":2}]')[*].a) }}
          W5: ${{ toJSON(fromJSON('[[1,2],[3,4]]')[1][*]) }}
          W6: ${{ join(fromJSON('{"a":["p","q"]}').a[*], '+') }}
        run: echo "$W1 $W2 $W3 $W5 $W6"
      - if: contains(fromJSON('[{"n":"x"},{"n":"y"}]')[*].n, 'y')
        run: echo ran
```

- Steps: `python harness/difftest.py all m-min-idxwild`, or `lci run --json` in a repo with the file above.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47663971177): the job passes on ubuntu and windows. `[*]` is the same filter as `.*`: W1 `[1,2]`, W2 `[1,2,3]`, W3 `[1,2]`, W4 (object) `[1,2]`, W5 `[3,4]`, W6 `p+q`, and the `if:` step runs.
- Actual (lci): exit 2, `config.workflow_invalid`: `.github/workflows/wild.yml:23: Failed to parse: unexpected token "*" while parsing variable access, function call, null, bool, int, float or string. expecting "IDENT", "(", "INTEGER", "FLOAT", "STRING" (column 13)`. Every position fails: after a function call, after a context (`github.event.commits[*]`), after an index (`x[0][*]`), after a property (`x.a[*]`), and in parentheses (`(x)[*]`). Only `.*` parses. With #49, the other workflows of the repository do not run either.
- Likely cause: expressions are parsed with actionlint v1.7.7 `ExprParser` (act v0.2.98 `pkg/schema` validation and `pkg/exprparser`; lci calls it in `internal/workflow/load.go:382-392` and `internal/expr/*.go`). That parser takes `*` only after `.`. The runner's parser also takes `[*]`. lci has no rewrite of `[*]` to `.*` (`internal/expr/rewrite.go`).
- Duplicate check: searched "wildcard index", "[*]", "filter syntax", "Failed to parse" on sankalphs/lci and Sathvikar01/lci. No match. Related, not the same: Sathvikar01#793 (an index after `.*`).

## 2. `toJSON` writes U+0085 (NEL) as a raw character; GitHub escapes it as `\u0085`

- OS: both
- lci version: 0.0.0-dev+1bd0c06 (Windows), bfbcbe4 (WSL)
- Fixture: `m-min-tojson-esc` (first seen in `m-fn` marker `T07`)
- Minimal workflow:

```yaml
name: esc
on: push
jobs:
  esc:
    runs-on: ubuntu-latest
    steps:
      - env:
          X_NEL: ${{ toJSON(fromJSON('"\u0085"')) }}
          X_NEL_KEY: ${{ toJSON(fromJSON('{"k\u0085":1}')) }}
        run: |
          printenv X_NEL | od -An -tx1
          printenv X_NEL_KEY | od -An -tx1
```

- Steps: `python harness/difftest.py all m-min-tojson-esc`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664903685): `X_NEL` = `"\u0085"` (bytes `22 5c 75 30 30 38 35 22`); the key is escaped too (`"k\u0085": 1`). Newtonsoft escapes U+0085 as it escapes U+2028/U+2029.
- Actual (lci): `X_NEL` = `"` + raw U+0085 + `"` (bytes `22 c2 85 22`); the key has the raw character too. A tool that reads lines with Unicode rules (for example Python `str.splitlines`) cuts the value at the NEL. The other characters in the fixture match GitHub: U+2028, U+2029 (escaped), U+007F, U+00AD, U+FEFF (raw), control characters, `\/`, `<>&'`.
- Likely cause: `internal/expr/rewrite.go:1102-1115` `toJSONCall` uses Go `encoding/json`. It escapes U+2028 and U+2029, but not U+0085. The runner's Newtonsoft writer also escapes U+0085.
- Duplicate check: searched "toJSON escape", "toJSON", "u0085", "Newtonsoft" on both repos. Related, not the same: Sathvikar01#239 (HTML characters `<>&`, fixed; they match now).
- Severity: low.

## 3. The `job` context has no `workflow_ref`, `workflow_sha`, `workflow_repository`, `workflow_file_path` or `check_run_id`; `job.container` and `job.services` are objects where GitHub gives null

- OS: both
- lci version: 0.0.0-dev+1bd0c06 (Windows), bfbcbe4 (WSL)
- Fixture: `m-min-jobctx` (first seen in `m-ctx`, `JOB.keys`)
- Minimal workflow (`main.yml`, plus `called.yml` with `on: workflow_call` and one job that prints the same `job.workflow_*` values):

```yaml
name: main
on: push
jobs:
  direct:
    runs-on: ubuntu-latest
    steps:
      - env:
          WF_REF: ${{ job.workflow_ref }}
          WF_SHA_EQ: ${{ job.workflow_sha == github.sha }}
          WF_REPO: ${{ job.workflow_repository }}
          WF_FILE: ${{ job.workflow_file_path }}
          CHECK_RUN_SET: ${{ job.check_run_id != '' && job.check_run_id != null }}
          JOB_CONTAINER: ${{ toJSON(job.container) }}
          JOB_SERVICES: ${{ toJSON(job.services) }}
        run: env | grep -E '^(WF_|CHECK|JOB_)'
  call:
    uses: ./.github/workflows/called.yml
```

- Steps: `python harness/difftest.py all m-min-jobctx`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664908390):
  - `job.workflow_ref` = `sankalphs/lci-difftest/.github/workflows/main.yml@refs/heads/fx/m-min-jobctx`.
  - `job.workflow_sha` = `github.sha`.
  - `job.workflow_repository` = `sankalphs/lci-difftest`.
  - `job.workflow_file_path` = `.github/workflows/main.yml`.
  - In the called job, the four keys name `called.yml`. `github.workflow_ref` still names `main.yml`, so these keys are the only way for a reusable workflow to find its own file and ref.
  - `job.check_run_id` is a number. `toJSON(job.container)` and `toJSON(job.services)` are `null` for a job without a container or services.
  - `toJSON(job)` keys: `check_run_id,status,workflow_file_path,workflow_ref,workflow_repository,workflow_sha`.
- Actual (lci): all four `workflow_*` values are empty, in the caller and in the called job. `WF_SHA_EQ` and `CHECK_RUN_SET` are `false`. `job.container` = `{"id": "", "network": ""}` and `job.services` = `{}`. The `toJSON(job)` keys are `container,services,status`.
- Likely cause: `internal/expr/expr.go:396` `jobContext` builds act's `model.JobContext`, which has only `status`, `container` and `services`. No code sets the `workflow_*` keys. (The `check_run_id` value cannot match GitHub, but GitHub always has the key.)
- Duplicate check: searched "job.workflow_ref", "job context", "workflow_file_path", "check_run_id" on both repos. No match. Related: Sathvikar01#661 (job status), #71 (strategy of a called job).

## 4. (low) `github.repositoryUrl`, `github.repository_visibility` and `github.artifact_cache_size_limit` are empty

- OS: both
- lci version: 0.0.0-dev+1bd0c06 (Windows), bfbcbe4 (WSL)
- Fixture: `m-min-jobctx` (markers `REPO_URL`, `REPO_VIS`, `ART_LIMIT`); `m-ctx` (`GITHUB.keys`)
- Minimal workflow: `run: echo "${{ github.repositoryUrl }}|${{ github.repository_visibility }}|${{ github.artifact_cache_size_limit }}"`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47664908390): `git://github.com/sankalphs/lci-difftest.git|public|10`. `toJSON(github)` has the three keys.
- Actual (lci): `||`. The keys are not in `toJSON(github)`. The URL can come from the origin remote, with no API call.
- Not covered by ADR 0085: that ADR names `ref_protected`, `triggering_actor`, the ids and the `--hosted` API fields, but not these three keys. (c.md rules out empty `retention_days`/`secret_source` under ADR 0082/0085/0034.) None of the three keys is in the GitHub docs list of the `github` context, so the priority is low.
- Likely cause: the `github` context of act (`internal/expr`, `planner.JobContext` at `internal/planner/plan.go:247`) has no such fields. No code sets them (grep finds none of the three names).
- Duplicate check: searched "repositoryUrl" on both repos. No match. Related: Sathvikar01#335 (closed: `toJSON(github)` omits fields that direct access returns).

## 5. In a job without a matrix, `matrix` is `{}`; GitHub gives null, so `matrix && x`, `!matrix`, `matrix == null` and `toJSON(matrix)` differ

- OS: both
- lci version: 0.0.0-dev+1bd0c06 (Windows), bfbcbe4 (WSL)
- Fixture: `m-min-matrixnull` (first seen in `m-ctx`, job output `mx` of job `outs`)
- Minimal workflow:

```yaml
name: mx
on: push
jobs:
  plain:
    runs-on: ubuntu-latest
    outputs:
      mx: ${{ toJSON(matrix) }}
    steps:
      - env:
          MX_JSON: ${{ toJSON(matrix) }}
          MX_EQ_NULL: ${{ matrix == null }}
          MX_TRUTHY: ${{ matrix && 'yes' || 'no' }}
          MX_NOT: ${{ !matrix }}
          MX_FMT: "<${{ format('{0}', matrix) }}>"
        run: env | grep '^MX_'
  read:
    needs: plain
    runs-on: ubuntu-latest
    steps:
      - run: echo "${{ needs.plain.outputs.mx }}"
```

- Steps: `python harness/difftest.py all m-min-matrixnull`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47665323193): `toJSON(matrix)` = `null`, `matrix == null` = `true`, `matrix && 'yes' || 'no'` = `no`, `!matrix` = `true`, `format('{0}', matrix)` = `` (empty). The job output is `null`. It is the same on windows-latest. `matrix.os` = null and `toJSON(matrix.*)` = `[]` match.
- Actual (lci): `{}`, `false`, `yes`, `false`, `Object`; the job output is `{}`. A guard such as `if: matrix && matrix.os == 'x'` or `${{ matrix && toJSON(matrix) || 'none' }}`, used in a workflow shared by matrix and non-matrix jobs, takes the other branch.
- Likely cause: `internal/planner/plan.go:569` sets `lc.Matrix = leg.Matrix`. A job without `strategy.matrix` gets one leg whose `Matrix` is an empty map (for example `plan.go:717`), and `internal/expr/expr.go:348` gives that map to act as the `matrix` context. A nil (null) context for a job without a matrix would match GitHub. The same `{}` goes into the called job of #71.
- Duplicate check: searched "matrix null", "toJSON(matrix)", "matrix context empty" on both repos. Related, not the same: #71 (a called job under a caller matrix gets `matrix {}`; it is about reusable calls). #79 (exclude-all) is a different case.
- Also in this run: `toJSON(strategy)` `max-parallel` 0 against 1 (#34).

## Ruled out (not reported)

- Context availability: `m-avail` has 64 one-file workflows, one per case. GitHub's result (startup failure or run) matches lci's `lci plan` result in all 64 cases. The cases cover `env`/`runner`/`steps`/`job`/`secrets`/`matrix`/`strategy`/`hashFiles`/status functions in job `if`, job `env`, `runs-on`, `name`, `timeout-minutes`, `continue-on-error`, `concurrency` (job and workflow), `strategy`, `max-parallel`, `defaults.run`, `outputs`, `container`, `run-name`, workflow `env`, and step `if`/`env`/`with`/`name`/`working-directory`/`timeout-minutes`. GitHub's run ids are in `out/m-avail/gh-runs.tsv`. lci reports `success()` in step `env:` and `always()` in a step `name:` as `Unknown Property run`, where GitHub says `Unrecognized function`. The error text differs, but both reject the workflow, so it is not reported.
- `m-ctx` diffs, all known or by design:
  - Event payload keys (no `sender`, a short `repository`): synthetic payload, ADR 0032/0085.
  - `event.forced` true on GitHub: the harness force-pushes the branch.
  - `github.retention_days`, `secret_source`, ids, `secrets.GITHUB_TOKEN` empty, `runner.environment=self-hosted`: ADR 0082/0085/0034, as in c.md.
  - `toJSON(github)` key set: GitHub has `artifacts`, `artifacts_list`, `output`, `state`, `step_summary`. lci has `action_path` (empty), `job_name`, `runner_perflog`, `runner_tracking_id`. These are paths or runner internals. They are not compared.
  - `toJSON(steps.a)` and `toJSON(needs.x.outputs)` key order: ADR 0117 and #65. The parsed `needs.outs_fail.outputs` is equal. The parsed `needs.outs.outputs` is equal except `mx` (finding 5). `job.status`, `runner.os`, `env` and `strategy.job-index` in job outputs match.
  - `strategy.max-parallel` 0: #34.
- The first `m-ctx` run had `toJSON(secrets)` in a step `env:`. GitHub put the run in `action_required` with no jobs (run 47663963484). The fixture now reads single secrets. This is GitHub's behavior and does not affect lci.
- `m-min-jobctx` on Windows: `call` is `skip:needs-skipped` in lci. The harness runs `--os-policy strict`, and the called ubuntu-only job is `skip:os-mismatch` (ADR 0008; reasons in `out/m-min-jobctx/windows.json`). On Linux, the harness lists the caller entry `call` as lci-only. This is harness naming, as in earlier fixtures.
- `m-hash` (hashFiles in step `name`, `env`, `with`, `working-directory`, `continue-on-error`, `timeout-minutes`, `if`; a `working-directory: sub` step; a composite action; CRLF/LF/auto files; newline-separated patterns; `./`; env and matrix patterns; files made by an earlier step): all match on both OSes.
- `m-fn`: these all match on both OSes:
  - 23 filter cases (nested `.*`, `.*` on scalars and null, out-of-range and odd indexes such as `1e300`, `-0.5`, an array or object as index).
  - `join` of non-arrays, objects, nested arrays and odd separators.
  - `format` with escaped braces, repeated, extra and `{00}` arguments.
  - Format and fromJSON error cases (`{0}` with no argument, `{`, `}`, `{a}`, `{ 0}`, `{0`, `{-1}`, `fromJSON('')`).
  - `contains`/`startsWith`/`endsWith` on arrays, objects, null and numbers.
  - 37 `!`/`&&`/`||`/comparison coercion cases (`'0b11'`, `'0o17'`, `'+5'`, `'.5'`, `'1_000'`, `'-0x10'`, whitespace).
  - The only diff is `T07` (finding 2).
  - Checked in the GitHub logs: the `fn` job prints all 107 markers. In the `risky` job, GitHub prints values for the 12 risky cases (`F22`/`F23`/`F27`/`F28`/`F29` = `null`, `J06` = `1,2`, `M09` = `x`, `M15` = `{1}`, `M16` = `a-k`, `S14`/`S15` = `false`, `L34` = `true`). The 9 `E*` steps fail on GitHub, and they fail in lci too (step conclusions match).
- `m-hash` checked in the GitHub logs: 36 markers, and only the no-match cases are empty. `CRLF` differs from `LF`. `wd_a` (a `working-directory: sub` step) and `comp_sub_a` equal `ROOT_A`, so the paths are relative to the workspace. `AUTO` equals `LF` on Linux and differs on Windows, on GitHub and in lci.
- Not rerun: `hashFiles` on files outside the workspace (`d-hash` covers it). `hashFiles` in job-level fields is covered by `m-avail` (both reject it).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| m-fn | 1 diff (T07, finding 2) | 1 diff (T07, finding 2) | 47663931383 |
| m-ctx | known/design diffs + finding 3 (`JOB.*`) | same + `needs.outs.outputs`: key order (ADR 0117) and `mx` null vs `{}` (finding 5) | 47664426054 (first run 47663963484 action_required) |
| m-hash | MATCH | MATCH | 47663967811 |
| m-min-idxwild | lci exit 2 (finding 1) | lci exit 2 (finding 1) | 47663971177 |
| m-avail | 64/64 match (lci side: `lci plan` per file on Windows; #49 stops `lci run`) | not compared per file (harness `linux.json` has the first rejected file only) | 64 runs, see `out/m-avail/gh-runs.tsv` |
| m-min-tojson-esc | 2 diffs (finding 2) | 2 diffs (finding 2) | 47664903685 |
| m-min-jobctx | 10 diffs (findings 3, 4) | 13 diffs (findings 3, 4) | 47664908390 |
| m-min-matrixnull | 2 diffs (finding 5) | 7 diffs (finding 5, #34) | 47665323193 |
