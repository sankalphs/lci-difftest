# QI: actions/github-script (v7, v8) under lci main 138b83f2

lci 0.0.0-dev+138b83f2 (Windows host and WSL Ubuntu-26.04). `.lci.yml` `remote_actions: true`, `--parallel 1`.
Already covered by others (not repeated): WZ, UJ, VU, ZX, ZD, XQ (all on 5b2d0a9). This wave reruns the area on
main 138b83f2 and adds new cases (listed in "Checked and matching").

No new bugs. Every diff is a known issue, an ADR design point, an environment gap or my own script error
(see Ruled out).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qi-gs1 (context v7/v8, env names, result-encoding, failures, require, timers, retries parsing, debug, API) | known only: `api` job default token (ADR 0034), payload `sender` (ADR 0085), `RUNNER_ENVIRONMENT` self-hosted (ADR 0083), node20 warning (#99), exit-code lists (harness noise) | same, plus `misc` `io.which('node', true)` fails (WSL has no node on PATH: environment) | https://github.com/sankalphs/lci-difftest/actions/runs/49443766252, https://github.com/sankalphs/lci-difftest/actions/runs/49443766378 |
| qi-gs2 (node process of the action, non-ASCII output/env/annotation, v7 encodings and failures, job outputs with mask patterns and setSecret) | `home_set` (HOME from the Git Bash harness, host env, ADR 0032/0087), node20 warning (#99) | MATCH (only exit-code lists, node20 warning #99) | https://github.com/sankalphs/lci-difftest/actions/runs/49444032769 |
| qi-gs3 (step timeout of a github-script with SIGINT/SIGTERM handlers; SHA, full-tag and major refs) | MATCH (only node20 warning #99) | MATCH (same) | https://github.com/sankalphs/lci-difftest/actions/runs/49444243089 |
| qi-iso (qi-gs1 `gs.yml` with `--isolate`) | known only: `sender`, `RUNNER_ENVIRONMENT` | same, plus WSL node not on PATH | https://github.com/sankalphs/lci-difftest/actions/runs/49444536737 |
| qi-hosted (qi-gs1 `gs.yml` with `--hosted`, no token) | known only: `sender` | same, plus WSL node not on PATH | https://github.com/sankalphs/lci-difftest/actions/runs/49444545508 |
| qi-gs4 (action dir content; first try) | `root_base_is_ref` (path layout); the step failed on both sides (my `__dirname` error) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49444754474 |
| qi-gs5 (qi-gs4 fixed) | `root_base_is_ref` only (path layout) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49444975579 |

Logs: `out_qi_1.log` to `out_qi_7.log` (report and annotation compare of qi-gs1, qi-gs2, qi-gs3, qi-iso, qi-hosted,
qi-gs4, qi-gs5).

## Comment candidates

None.

## Notes

- `qi-gs1` `api` job: github-script with the default `github-token` (`${{ github.token }}`) fails in lci with
  `Unhandled error: Error: Input required and not supplied: github-token` (ADR 0034: lci gives no token). A real
  token was not given to lci (out of scope for this wave).
- Not tested: `github.rest.repos.get` with a real token in lci (`--secret GITHUB_TOKEN`), PR/issue events (a PR is
  an API write), octokit request logging with `debug: true` (it prints timings), the 5b2d0a9 build (no main diff
  was found, so no regression check was needed).
- Fixture folders `qi-iso` and `qi-hosted` are copies of `qi-gs1` (`gs.yml`, `qi/`) with other `lci_args`.

## Checked and matching

qi-gs1, both hosts, github-script v7 and v8:
- `context.eventName`, `sha`, `ref`, `workflow`, `action`, `job`, `runNumber`/`runId` types, `runAttempt`
  (`undefined`), `apiUrl`/`serverUrl`/`graphqlUrl`, `repo`, `issue` (`{owner, repo}` on push), the own key list of
  `context`, push payload `ref`/`after`/`created,deleted,forced,base_ref`/`repository.full_name`/`head_commit.id`,
  octokit `baseUrl` and user-agent, cwd = workspace, node major (24 for v7 and v8), `core.isDebug()`.
- set/unset state of 64 env names (GITHUB_*, RUNNER_*, ACTIONS_* incl. runtime/results/cache/OIDC URLs and tokens,
  INPUT_* of the action, NODE_OPTIONS, NODE_EXTRA_CA_CERTS) and the values of GITHUB_ACTION_REPOSITORY/REF,
  GITHUB_REF_PROTECTED/TYPE and every INPUT_* default; GITHUB_TOKEN unset in the step on both.
- result-encoding json/string: `undefined`, `null`, `42.50`, `1e21`, an object with Cyrillic/CJK/emoji/`a.b`/case keys
  (read back raw and with `fromJSON(...)['ключ']`, `['😀'][1]`, `['a.b']`), an object under string encoding,
  `Promise.resolve`, a promise resolved by a timer, a thenable, `''`, `result-encoding: ' string '`, a `Date`,
  `toJSON()`, an array with `null`/`undefined` under string, `\n`/`\r\n`/`é`; `setOutput('result')` then
  `return undefined` (result `""`, other outputs kept).
- Failures under `continue-on-error`: `setFailed` without throw (code after it runs, outputs kept), thrown `Error`,
  `TypeError`, a plain string, a custom-named Error with `code`, `setFailed(new Error())`, `setFailed` then
  `process.exitCode = 0` (success), a multi-line message, `throw null`, a rejected `RangeError`, `core.error` only
  (success), a syntax error; outcomes, results, outputs, `job.status`, 12 annotations (o_annot_cmp). Planted red job:
  job failure, `if: failure()` step.
- `require('./qi/x.js')` and `require(GITHUB_WORKSPACE + '/qi/x.js')` (same module object), a JSON file,
  `__original_require__` of a relative path (MODULE_NOT_FOUND) and of `path`, `typeof require.resolve`
  (`undefined`), a missing module; `exec.getExecOutput('git', ['rev-parse','HEAD'])` = `context.sha`, branch name,
  `glob.create` with two patterns, `glob.hashFiles` = `hashFiles()`. The `m1` result (top-level await with
  `Promise.all`) is compared on Windows only: on WSL the step stops earlier at `io.which('node', true)` (no node on
  PATH, environment).
- A script that returns before a pending timer: the timer runs (`late_timer=fired`; an `unref` timer of the same
  delay also fires while the other timer keeps node alive), an output set by a timer after the return is kept.
- `retries: abc` / `'2.7'`, `retry-exempt-status-codes: '400, 401,,abc'` / `'-1'`: octokit `request.retries`.
  `debug: true`, `user-agent: qi-agent/1.0`, `previews` with a blank: `core.isDebug()` false, UA `qi-agent/1.0`,
  previews `["mercy"," squirrel-girl"]`, RUNNER_DEBUG unset after.
- Dummy `github-token`: `github.rest.repos.get` gives `HttpError` 401 `Bad credentials`.

qi-gs2, both hosts, github-script v7 and v8:
- The node process: `argv` length and tail (`dist/index.js`), `execArgv` `[]`, exec name, `NODE_OPTIONS` unset,
  stdin/stdout/stderr `isTTY` (undefined), no GITHUB_ACTION_PATH for the node action, `os.tmpdir()` is not
  RUNNER_TEMP on both, cwd.
- Non-ASCII `console.log` and `core.info` DIFF lines, `core.exportVariable` (non-ASCII, multi-line) and
  `core.setOutput` (non-ASCII) read in a bash step as hex, `core.notice` with a non-ASCII title.
- Script arguments (`github, context, core, glob, io, exec, require, __original_require__, fetch`) and
  `typeof getOctokit` (`undefined` in v7 and v8).
- v7: the encodings above, `setFailed`/throw/custom Error/`exitCode = 0`/syntax error/`result-encoding: yaml`
  (fails after the script, `setOutput` kept).
- Job outputs from `steps.x.outputs.result`: a URL with `user:pass@` (json and string), `pwd=` in json, a value with a
  `core.setSecret` part: all dropped on both (length 0); a plain value passes.

qi-gs3, both hosts:
- `timeout-minutes: 1` on a github-script step that waits forever with SIGINT/SIGTERM handlers: the script gets
  SIGINT (`sig=SIGINT` on Linux and Windows), the handler's `setOutput` and the output set before are kept, outcome
  `failure`, conclusion `success` under `continue-on-error`, job `success`, 1 timeout annotation.
- `actions/github-script@<sha of v8.0.0>`, `@v8.0.0`, `@v7.0.1`, `@v8`: GITHUB_ACTION_REPOSITORY/REF (the SHA, the
  tag, the major), `context.action` (`s8`, `t8`, `__actions_github-script`), results, node major v24 for v7.0.1.

qi-iso (`--isolate`) and qi-hosted (`--hosted`), both hosts: all qi-gs1 `gs.yml` markers above match again, also
`exec_branch` (`fx/qi-iso`), `require`, `glob` and `hashFiles` in the isolated slot. With `--hosted`,
`RUNNER_ENVIRONMENT` is `github-hosted` (match).

qi-gs5, both hosts, v7 and v8: the action root seen from `process.argv[1]` (top-level entry list incl. dot files,
`dist` entries, no `.git`, no `node_modules`; the equal entry lists show no `.lci*` marker file), sha256 of `action.yml`, `dist/index.js`,
`package.json`, `README.md`, `.gitattributes` (no CRLF change on Windows, #148), `LICENSE` missing on both;
`require` of `@actions/core`, `@actions/github`, `@actions/glob`, `@octokit/rest`, `uuid`, `node-fetch` from a script
(MODULE_NOT_FOUND on both); the action root is writable on both.

Local probe (Windows only, fresh clone of `fx/qi-gs1`, compared with run
https://github.com/sankalphs/lci-difftest/actions/runs/49443766378):
- Plain `lci run --json`: `missing_secrets` = `[{name: GITHUB_TOKEN, jobs: [api.yml/api]}]` (only the job that
  reads the action's default `${{ github.token }}`), no `vars:GITHUB_TOKEN` gap, parity complete.
- `GITHUB_TOKEN=<dummy> lci run --json --secret GITHUB_TOKEN` (also with `--hosted`): `missing_secrets` empty, `a1`
  reaches the API and fails `Bad credentials` (no `Input required`), `GITHUB_TOKEN` is unset in the github-script
  step env (as on GitHub), the dummy value is not in the lci logs. With `--hosted`, `RUNNER_ENVIRONMENT` is
  `github-hosted`.

## Ruled out

- `api` job (qi-gs1): default token empty in lci, ADR 0034 (also ZD, UJ).
- `payload_keys` without `sender` (qi-gs1): ADR 0085 (no `--hosted` token).
- `RUNNER_ENVIRONMENT` `self-hosted` (qi-gs1): ADR 0083 (`github-hosted` only with `--hosted`).
- `io.which('node', true)` fails on WSL (qi-gs1 `misc`): WSL has no node on PATH; GitHub ubuntu has a preinstalled
  node. Environment.
- `home_set` on Windows (qi-gs2): HOME comes from the Git Bash harness (BRIEF), host env pass-through (ADR 0032).
- "Node.js 20 is deprecated" warnings for checkout@v4 and github-script@v7: runner-made annotation, #99.
- Exit-code list diffs for failed node actions: harness noise.
- `root_base_is_ref` (qi-gs4, qi-gs5): GitHub runs the action from `_actions/actions/github-script/v8`; lci from its
  actions cache copy keyed by commit. A path, not a compared value (BRIEF: do not compare paths); the files match.
- qi-gs4: `__dirname` is not defined in a github-script script on GitHub either (my script error, step red on both).
