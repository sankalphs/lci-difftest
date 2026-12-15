# QG: what a local JavaScript action sees and how its end is judged (node20/node24, no dependencies)

lci build: main 138b83f2 (Windows `lci`, WSL `~/.local/bin/lci`). Source checked on main e363bbc7. `--parallel 1`.

No new bugs. Every marker of both fixtures matches GitHub on both OSes (Windows and WSL). The only differences are
known items (see Ruled out).

Earlier rounds already cover most of this area: TJ, YG, WI, UL, WZ, TE (exit paths, argv, cwd, ESM, posts, state),
SJ, RL, VN, TB (stop signals at step and job timeouts, also for a node main and post; `int@0, term@7.5` on Linux,
`int@0, break@7.5` on Windows), SN, SO (env names and the results service on main), UX, XH, YG (`NODE_OPTIONS` at env
levels, `--max-http-header-size`), VQ, TH (file-command files replaced or truncated), RC, UL, WI (node12/16/20 forced
to node 24, `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION`, `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24`). This round tested the
cases they did not list.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qg-js1 (runtime probe node20 CJS + node24 ESM main/post; `NODE_OPTIONS` forms; `NODE_PATH`; `NODE_EXTRA_CA_CERTS`; SIGINT handler at a step timeout writes file commands) | MATCH except known env shapes (Ruled out) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49441146678 |
| qg-js2 (file-command overwrite flags; main deletes action.yml / deletes or rewrites post.js; `.ts` main; late child output; exit forms) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49441835361 |
| qg-js3 (`--max-old-space-size` effect; `child_process.spawnSync('git')` in a node action) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49442582942 |

## Comment candidates

None.

## Notes

- The first `all` run of qg-js1 lost its Windows leg to a network error (`git clone`: could not connect to
  github.com). The Windows leg was run again with `difftest.py win` + `compare` on the same commit.
- Free commit memory before each lci run: 22801, 22321 MB (and about 22 GB before the Windows rerun). WSL worked.
- The 5b2d0a9 build was not made: there is no difference to check for a regression.
- Source note, not tested: `runNode` (`internal/runner/action.go:892`) holds a cross-leg lock (`toolcache.LockActions`)
  for the whole step when the action script contains the text `RUNNER_TOOL_CACHE` or the action has
  `node_modules/@actions/tool-cache` (ADR 0131, #535). A bundled `dist/index.js` that only includes the toolkit
  also takes it. With `--parallel` > 1, such actions in different legs run one at a time, and an action that waits for
  another leg's such action would wait until its timeout. GitHub jobs have no such lock. Only a timing effect in normal
  workflows; a contrived cross-leg wait would be needed for a failure. Not reported.
- qg-js1 `nh` (`--max-old-space-size=64`): `heap_size_limit` is over 200 MiB on both sides, so that marker proves
  nothing. qg-js3 checks the effect: the limit with the flag is lower than without it, on both sides.
- Posts with `continue-on-error: true` on the main step (qg-js1 `nb`, qg-js2 `dy`, `dp`): the post fails on both sides,
  and `continue-on-error` covers it on both (GitHub step conclusion `success`, lci `failure:continue-on-error`, job
  `success`). GitHub errors: `--qg-bogus-flag is not allowed in NODE_OPTIONS` (main and post), `Can't find
  'action.yml', 'action.yaml' or 'Dockerfile' under '<path>/.github/actions/dy'` (post after main deleted
  action.yml, the area of closed #510), `File not found: '<path>/post.js'`. lci's post log text was not kept (the
  harness clone was deleted before the check); only the step results were compared.

## Checked and matching

GitHub = lci on Windows and WSL:

- Runtime probe (node20 action with `main.js`; node24 action with `main.mjs` + `post.mjs`): node major 24 for both;
  `argv` length, `execArgv` length 0; cwd = `GITHUB_WORKSPACE`; `__dirname` / `import.meta.dirname` relative to the
  workspace; `import.meta.filename` base name; `typeof require` in ESM (`undefined`); `require.main === module`;
  stdin kind `fifo` (Linux) / pipe (Windows); `process.title` and `execPath` base name `node`; set/unset of
  `ACTIONS_RUNTIME_URL`, `ACTIONS_RUNTIME_TOKEN`, `ACTIONS_RESULTS_URL`, `ACTIONS_CACHE_URL`, `ACTIONS_CACHE_SERVICE_V2`
  (`True`), `ACTIONS_CACHE_MODE` (`write`), `ACTIONS_ID_TOKEN_REQUEST_URL` (unset), `GITHUB_ACTION_PATH` (unset),
  `GITHUB_TOKEN` (unset), `GITHUB_ACTION_REPOSITORY`/`REF`, `RUNNER_TEMP`/`TOOL_CACHE`/`WORKSPACE`, `NODE_ENV`,
  `FORCE_COLOR`, `INIT_CWD`, `npm_config_cache`, `TZ`; token has 3 JWT parts; file-command files in
  `RUNNER_TEMP/_runner_file_commands`; the post reads the main's state.
- `process.exit(0)` while a 10-minute timer is pending: success at once.
- Step `env: NODE_OPTIONS: --require ./qg-req.cjs` (relative to the workspace): the file loads before main and before
  the post. `--max-old-space-size=64` and a heap that runs out: failure. `--unhandled-rejections=warn` with a rejected
  promise: success, later timer runs. `--qg-bogus-flag`: node exits 9 before main and before the post; step
  `failure/success` with `continue-on-error`, job `success`.
- `NODE_PATH` from step `env:`: `require('qgmod')` finds the module. `NODE_EXTRA_CA_CERTS` pointing to a missing file:
  the action runs (success).
- Step `timeout-minutes: 1` on a node24 action whose SIGINT handler writes `GITHUB_OUTPUT`, `GITHUB_ENV`,
  `GITHUB_STATE`, `GITHUB_STEP_SUMMARY` and then `process.exit(0)`: the handler runs with `int` on both OSes (Windows:
  Ctrl-C, not Ctrl-Break); step `failure/success` with `continue-on-error`; the output written before the timeout and
  the one written in the handler are both kept; the `GITHUB_ENV` value reaches later steps; the post sees both states
  and the env value; job `success`.
- File-command overwrite: `::set-output name=a::1` on stdout, then `GITHUB_OUTPUT` appended (`f=1`) and overwritten
  with `{flag: 'w'}` (`b=2`): outputs `a` and `b`, no `f`. `GITHUB_ENV` appended then overwritten: only the second
  value. `::save-state name=s1::` on stdout, then `GITHUB_STATE` appended (`s2`) and overwritten (`s3`): the post sees
  `s1` and `s3`, not `s2`.
- Main deletes its own `action.yml` (post.js kept): main `success`, the post fails without running the script.
  Main deletes its `post.js`: the post fails. Main rewrites `post.js`: the post runs the new content.
- `--max-old-space-size=64` in step `env:` lowers `heap_size_limit` compared with the same action without it.
- `child_process.spawnSync('git', ...)` in a node action: `git --version` (status 0, `git version X.Y` shape),
  `rev-parse --show-toplevel` = `GITHUB_WORKSPACE` (case and slashes normalized), `config --global --get` of a
  missing key (status 1), `status --porcelain` and `rev-parse --abbrev-ref HEAD` (status 0).
- `runs.main: index.ts` with type annotations and an interface: runs (node 24 type stripping) on both.
- A detached child that inherits stdout and writes `::set-output name=late::1` 2 s after node exits: output `late=1`
  and the child's marker on both.
- Exit forms (outcome): `process.exit('3')` failure; `process.exitCode = 2.5` throws `ERR_OUT_OF_RANGE` (success);
  `process.exit('0')` success; `process.exit(-2)` failure; `process.exit(4294967296)` success; `beforeExit` with two
  more timers then `exitCode = 6` failure; an uncaught throw whose `exit` handler sees code 1 and sets
  `process.exitCode = 0`: success on both.

## Ruled out

- `ACTIONS_ORCHESTRATION_ID` set on GitHub, unset in lci (main and post): already in the #58 comment list (XH, VU, SO).
- `RUNNER_TRACKING_ID` shape: GitHub `github_<uuid>`, lci `lci_<hex>`. lci now sets the variable (`withTrackID`,
  `internal/executor/local.go:314`); the value is runner-internal (yd.md, y.md).
- File-command file names: GitHub `set_output_<uuid>` (and `set_env_`, `add_path_`, `save_state_`, `step_summary_`),
  lci `set_output_<step number>`: ADR 0033 (za.md).
- `failing exit codes GitHub=[] lci=[...]` for the node-action failures: GitHub logs no exit code line for node
  actions (harness noise, yg.md, so.md).
- Not tested again (covered by the rounds named above): exit codes 256 / negative / signals, uncaught throw, unhandled
  rejection default, stderr-only, 1 MiB stdout, partial last line, non-ASCII output, stop-signal timing for node main
  and post, post under the step timeout, `runs.pre` on a local action (not run on either side), post after a failed
  main, node12/16/20 forcing, `GITHUB_PATH` node lookup (#610).
- Not tested: `child_process.spawnSync('bash')` on Windows (which `bash` is found depends on the host PATH order,
  host environment), a job-level `NODE_OPTIONS: --require` (on GitHub the real `actions/checkout` node action would
  load it before the file exists; lci shims checkout, ADR 0042).
