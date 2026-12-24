# Round my: what the user documents promise

lci main e0abca6, checked also with 5b2d0a9 where behaviour is the point. Linux only (Ubuntu 24.04). GitHub runs are from pushes to `fx/my-min-*`.

`lci push`, `lci post`, `lci cache clean`, `lci tools remove`, `lci uninstall` and `lci update` were never run. Statements about them come from the code, from `lci status --local` (the guard) or from an ADR, and say so.

## Numbers

- **1,425 claims** in `my_claims.json`: README 161, getting-started 55, agents.md 154, cli-contract 168, install.md 82, ARCHITECTURE 100, help texts 352, text of `lci init` 18, schema descriptions 335. The split is by script (sentence, table row, command line, flag text, schema description), so some rows are only half a sentence.

| verdict | claims |
|---|---|
| ok | 976 |
| wrong | 35 |
| imprecise (true with a condition that the text leaves out) | 37 |
| shape ok, meaning not checked (replay fields) | 34 |
| code read only (forbidden commands) | 163 |
| not tested (other OS, GitHub writes, known from an earlier round) | 96 |
| not a testable claim | 84 |

  Verdicts are given by hand for each wrong or imprecise row and for groups of rows elsewhere; `how` names the group. "ok" for a schema description means that the values of the hand cases fit it, not that each branch was forced.
- **More than 8,000 lci calls** had their JSON checked against `lci schema`, the exit code against the error registry and the exit codes of the command in `lci help --json`: no violation. Most are `list`, `plan` and `init --triggers` over about 1,100 fixtures.
- 15 issues (`issues-my.json`), 2 comment candidates (`my_c1143.md`, `my_c1264.md`).

## Issues

| key | what | GitHub |
|---|---|---|
| my1 | `lci doctor` does not know that lci downloads tools: exit 3 or "mismatch" where `run --strict` passes | 51517596587 |
| my2 | `init --triggers --write` loses a workflow with a byte order mark and `on:` in line 1 (false green) | 51517602786, 51517602716 |
| my3 | hints leave out `--cwd` | 51517982825 |
| my4 | (low) `skip_jobs` with an unknown name is ignored in silence | 51517976295 |
| my5 | (low) only a concurrency cancel: `run.job_failed` with empty `failures` | 51517609547 (cancelled) |
| my6 | (low) wrong "jobs that need it" in the warning of an unsupported job | 51517615570 |
| my7 | (low) logs of a cached leg are gone after 20 runs, the hint is a loop | 51517623069 |
| my8 | (docs) getting-started.md | 51517623069 |
| my9 | (docs) README.md | - |
| my10 | (docs) agents.md and the init text | 51517623069 |
| my11 | (docs) install.md: no tag `v0.1.0` | - |
| my12 | (low) cli-contract.md: hints without a command, backslash and dash in file names | 51517988116, 51517988089 |
| my13 | (docs, low) ARCHITECTURE.md | - |
| my14 | (docs, low) help texts | - |
| my15 | (low) fetched remote actions are in no `cache` command and have no limit | - |

`harness/linux_host.py compare`: MATCH for all fixtures except `my-min-cancelonly`, where the harness runs with one job at a time, so no job is cancelled (known gap `concurrency:<job>`). With `--parallel 2` the jobs are the same as on GitHub.

## In the code, not in the user documents

User documents here: README, getting-started, install, agents, cli-contract, ARCHITECTURE and the help texts.

- **Environment variables in no user document:** `LCI_STATE_DIR`, `LCI_SLOTS`, `LCI_ACTIONS_URL`, `LCI_RUN_ID`, `LCI_EXEC_ID`, `LCI_GIT_BASH_LAUNCHER`, `LCI_PYVENV_SCRIPT`, `LCI_FAKE_GH_DIR` (test only). A user can need the first three (my14).
- **Only in one place:** `LCI_TOOL_CACHE` (help of `tools` and `uninstall`), `LCI_PUSH` (help of `hook` and `push`), `LCI_ACTIONS_DIR` and `LCI_PYTHON_VENV` (README), `LCI_BASH` (cli-contract, as the text of an error).
- **`.lci.yml`:** no list of keys with values. Named in README or agents.md: `accept_skips`, `actions_cache`, `env`, `hosted`, `isolate`, `remote_actions`, `skip_jobs`, `task_cache`, `toolchains`, `vars`. Only in flag or command help: `memory_headroom`, `os_policy`, `parallel`, `reuse`, `secret_file`, `shells.bash`. The hint of `config.unknown_key` lists all of them.
- **Gap kinds:** agents.md has all eight; README, getting-started, `--require-parity` and `guard.incomplete` have five.
- **Gap reasons:** `unsupported:var-not-set`, `unsupported:gh-host-login` and `unsupported:concurrency-parallel-1` are in no document and not in the reason list of the schema. `gap.reason` is a free string there, so the output is valid.
- **Codes of failures before or after the steps:** the description of `failure.code` in the schema has the full list; README and agents.md have four of them.
- **Other reasons** (`skip:*`, `cancelled:*`, `failure:*`, `success:*`): in the schema; agents.md explains six.
- **Error codes:** cli-contract.md and `lci help --json` have the same list. No code was seen in output that is missing there.
- **Exit codes, flags, commands:** same in cli-contract.md, `help --json` and the parser (144 calls: each flag of the allowed read and run commands with a good value, a bad value and no value).
- **In the documents, not in the code:** tag `v0.1.0`; nothing else.

## Followed as a new user and as an agent

- getting-started.md from the first to the last line with the Go example: sections 1 to 4 as printed; section 5 see my8.
- The Node and Python examples: green, no gap.
- A Python project (matrix 3.11 and 3.13, pip, pytest, compileall, a publish job with a secret) with a planted bug and a missing secret: each `hint` printed the log, `run --failed` ran the right jobs, `missing_secrets` named the secret and the job, `--secret` fixed it. A run that writes `__pycache__` makes the tree dirty; lci says so with the folders.
- A Node project (matrix, npm, artifacts between jobs, bad `env:` expression, wrong test) with only the text of `lci init`: the loop leads to a green run. The guard then asks for the commit of `AGENTS.md`.
- States: no workflow, no git, no commit, bare repository, repository that git refuses, invalid file, all files invalid, bad `.lci.yml`, dirty tree, skipped action, unsupported job, missing secret, no remote, no gh, not logged in, subfolder, worktree. Each gave the documented code. Exceptions: `my_c1143.md`.
- `lci hook install` with a push to a local bare repository: runs, blocks a red push, `LCI_PUSH=1` skips it, worktree works, a missing binary blocks the push as install.md says. The limits of the hook are known (ne1, ne2, nc1, nc3).

## Matched

Usage errors and their codes; `-h`; `--`; global flags before and after the command; colour rules on a pty; stdin not read; skip markers; `workflow_dispatch` inputs (required, choice, boolean); `--rerun last`; `--require-parity`; `--failed` with a matrix; `trace` with all filters; events (order, one `job.finish` per job, `step.finish` only for skipped steps, exit code -1, annotations before the finish); annotation limits (10, 50, 4096, 1024, line ranges, legacy form); leg cache and its off reasons; task cache hit, miss and off (30 cases); actions/cache `run` and `persist`; `--isolate` and `--hosted` workspaces, one leg at a time with `--hosted` and with artifacts; `.lci.yml` keys against flags; `toolchains: local`; interrupt and kill; `watch`; `status --local` descriptions with event and `(isolated)`; `init` in `AGENTS.md` with CRLF, no last newline, link, dangling link, half a marker, two markers; relative paths with `--cwd`; hints with 15 odd file names in sh and bash; `init --triggers`: over about 1,100 fixtures the patch applies, is undone by `git apply -R`, and a second run is empty; install.sh, build.sh and the version table.

After the trigger patch, workflows with `branches:`, `paths:` or `tags:` filters run where they were filtered before: ADR 0065, and #1090 for tags.

## Not verified

- Everything on Windows and macOS; PowerShell quoting.
- The forbidden commands (above); `init --require-check` and any status on GitHub; `status` with a real remote status.
- `go install` from GitHub; the draft release `test-build` as another user.
- Pushes from a step with `permissions:` (ADR 0189), `actions.lock` (ADR 0194), replays (`--pr`, `--tag`, `--workflow-run`): earlier rounds have them.
- The generators `go test -update` and the tests that compare the tables: a script compared them instead.
- 5b2d0a9 for the documents: they were read at e0abca6 only.

## Files

`my_claims.json`, `issues-my.json`, `my_issues.py` (writes the issues and comments), `my_c1143.md`, `my_c1264.md`; fixtures `my-min-doctor`, `my-min-bomtrigger`, `my-min-cancelonly`, `my-min-blockedwarn`, `my-min-start`, `my-min-skiptypo`, `my-min-cwdhint`, `my-min-oddnames`.

## Filing (orchestrator)
- #1360-#1374 (my1 #1360, my2 #1361, my3 #1362, my4 #1363, my5 #1364, my6 #1365, my7 #1366, my8 #1367, my9 #1368, my10 #1369, my11 #1370, my12 #1371, my13 #1372, my14 #1373, my15 #1374). Comments #1143, #1264. All repro blocks repeated on e0abca6 (behaviour issues also on 5b2d0a9) from fresh clones.
