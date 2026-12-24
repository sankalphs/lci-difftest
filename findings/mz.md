# MZ: who starts lci must not matter (parents, Linux only)

lci main e0abca6 against GitHub, 2026-12-24. "Old" is 5b2d0a9. Issues: `issues-mz.json` (mz1 to mz3), comments: `mz_c<issue>.md`.
All texts are made by `mz_mk.py`.

## Findings

| key | title (short) | GitHub run | fixture | old |
|---|---|---|---|---|
| mz1 | lci started by a Node test: `NODE_TEST_CONTEXT` makes each `node --test` of the workflow skip all files (false green, also from the leg cache) | https://github.com/sankalphs/lci-difftest/actions/runs/51519070867 | mz-min-nodetest | same |
| mz2 | Ctrl-C under nox, tox, poe, `subprocess.run`: lci is killed, the running step goes on to its end | https://github.com/sankalphs/lci-difftest/actions/runs/51520545749 | mz-min-ctrlc | step stops at Ctrl-C (main only); with `timeout=` the same |
| mz3 | (low) Ctrl-Z and `fg`: the pause counts for `timeout-minutes` of a step that passed | https://github.com/sankalphs/lci-difftest/actions/runs/51521959125 | mz-min-ctrlz | same |

Comment candidates:

| issue | content | GitHub run | fixture |
|---|---|---|---|
| #1092 | husky hook: relative `node_modules/.bin` on PATH; yarn 1, yarn 4, bun | https://github.com/sankalphs/lci-difftest/actions/runs/51519278968 | mz-min-husky |
| #1137 | `uv pip install` and `pipenv` work in the active venv of the user and change it | https://github.com/sankalphs/lci-difftest/actions/runs/51519101471 | mz-min-venv |
| #1358 | `.env` through just, Task, `uv run --env-file`, honcho | https://github.com/sankalphs/lci-difftest/actions/runs/51521669072 | mz-min-dotenv |
| #1098 | seven more exported variables (five false greens, two false reds) | https://github.com/sankalphs/lci-difftest/actions/runs/51519096648 | mz-min-exports |
| #1141 | no `LANG` at all (cron, systemd, containers): ASCII, false red | https://github.com/sankalphs/lci-difftest/actions/runs/51519083587 | mz-min-nolang |
| #1357 | `GIT_EDITOR=true` of Claude Code, `GIT_EDITOR=:` in commit hooks | https://github.com/sankalphs/lci-difftest/actions/runs/51521242035 | mz-min-giteditor |
| #1073 | endless start also with a hand-written pre-commit hook and a step that commits | https://github.com/sankalphs/lci-difftest/actions/runs/51521242035 | mz-min-giteditor |

ADR 0032 gives the host environment to the steps. mz1 and the comments are about values that the starting program made, or that the user did not set for the project.

## Corpus

- `mz-probe` (https://github.com/sankalphs/lci-difftest/actions/runs/51515991858): state of a `run:` step and of a node action: fds, tty, /dev/tty, umask, 14 limits, nice, scheduler, oom score, signal masks, capabilities, seccomp, groups, session and group, cwd, all environment names, PATH. It does not print cgroup, ionice, locale or time zone.
- `mz-corpus` (https://github.com/sankalphs/lci-difftest/actions/runs/51516000201): 14 jobs in shell, git, Node, Python, pytest, coverage, Go, Rust, C, make, CMake, Perl, Ruby, Java, with planted bugs that react to such state. From a clean shell lci gives the GitHub result for each step and each `DIFF::` value.

## Parent x difference (against lci from a plain shell, `--isolate`, `--no-cache`)

"-" = no difference in the 14 corpus jobs. "probe" = only the probe was run.

| parent | what the steps get | changed results |
|---|---|---|
| login shell, shell without terminal, setsid, `script`, tmux | - | - |
| `env -i`, cron, systemd-like | no LANG; cron: short PATH | corpus: tools missing on the short PATH; #1141 comment |
| nohup | SIGHUP ignored | known #1214 (probe and corpus) |
| active venv, conda variables, `uv run`, `poetry run` | VIRTUAL_ENV / CONDA_*, PATH | module and tool of the user found in a job without setup-python; #1137 comment |
| pdm, poe | VIRTUAL_ENV, PATH, PDM_*, POE_* | in a local project with inner tools: each inner tool finds the module of the user |
| tox | PYTHONHASHSEED, PIP_*, PYTHONIOENCODING, TOX_*; drops most variables | set order fixed; a non-default RUSTUP_HOME is lost (this host) |
| nox, hatch, pre-commit, invoke, rake, mvn, coverage | markers only | - ; inner tox, nox, hatch, pdm, poe, pre-commit, just, task, coverage, prove, rake, invoke of the steps still fail as from the shell |
| pytest, pytest-xdist | PYTEST_CURRENT_TEST, PYTEST_VERSION, PYTEST_XDIST_* | - |
| `node --test` | NODE_TEST_CONTEXT | **mz1** |
| vitest, jest | NODE_ENV=test, VITEST*, MODE, DEV, BASE_URL, JEST_WORKER_ID | NODE_ENV (known #1098) |
| npm, yarn 1, yarn 4, bun, husky | PATH, npm_*, NODE, EDITOR=vi (npm) | tool of the project without `npx`; #1092 and comment |
| pnpm, zx, composer, concurrently, lefthook | PATH, INIT_CWD, COMPOSER_*, LANGUAGE=C, GIT_TERMINAL_PROMPT=0 | pnpm known #1092; composer, zx - ; concurrently and lefthook probe only, no new variable |
| turbo 2.6 (npm workspace) | TURBO_HASH, COLOR | - ; inner `turbo run test` still finds the failing package |
| nx 24.2 | NX_*, FORCE_COLOR, LERNA_PACKAGE_NAME | - ; inner `nx run-many` still fails (.env: known #1358) |
| just, task, honcho, `uv run --env-file` | values of `.env` | #1358 comment |
| go run, go test | PATH with GOROOT/bin first | probe |
| go generate | GOROOT, GOOS, GOARCH, GOFILE, ... | - |
| gradle Exec, rake, perl, php, python subprocess, xargs, find, timeout | php and composer: open fds 4 to 6 | probe, no other difference |
| prove | HARNESS_ACTIVE and others | - |
| all signals ignored and blocked by the parent | SigBlk stays, SIGHUP ignored | only the HUP trap (#1214) |
| nice, umask 002/077/000, `ulimit -n 256` | passed on | tar modes (umask, ADR 0083: only --hosted sets 022) |
| extra fds, stdin closed, stdout closed | extra fds passed on | - |
| `git -c key=value` alias | GIT_CONFIG_PARAMETERS, GIT_EXEC_PATH, GIT_PREFIX | the `-c` values apply in the steps |
| git hook pre-commit | GIT_EDITOR=:, GIT_INDEX_FILE | #1357 comment, known #1071, #1072 |
| variables of VS Code, JetBrains, nix develop, direnv (variables only) | passed on | hash order (nix), `name`, `out`, `src`, `system`, `version` are set |

## lci and its parent

- stdin: lci does not read it (`while read` loops keep their lines). stdout closed: exit 0. Reader gone: exit 10 with a message on stderr; `--events | head -1` ends with SIGPIPE before the first step and leaves nothing. /dev/full: exit 10.
- Ctrl-C in a pty: terminal modes and foreground group are unchanged, `~/.gitconfig` is restored, no process is left, for 25 of 30 ways to start lci. The other 5 are mz2 (tox, nox, poe, pytest with `subprocess.run`, a Python script).
- composer asked its question about root in the pty test and did not start lci there: not measured.
- Limits: `ulimit -n 24`, `-v 2000000`, `-s 128`, `-t 1` pass; `-n 12` and a TMPDIR that does not exist: the job fails; `-v 800000`: crash of the Go runtime at the start, exit 2; `-f 1`: exit 10. No false green.
- Deleted current folder: `usage.invalid_cwd`, exit 2; with `--cwd` it works. Linked current folder, wrong PWD, no HOME, no PATH (`env.tool_missing`), empty TMPDIR, SHELL=/bin/false: right or a clear error.
- Ctrl-C under `npm run`: one clean end (npm passes SIGINT on, so lci probably gets it twice; not measured).

## Not verified

- lint-staged (read in its code: it puts `node_modules/.bin` first on PATH), real VS Code, JetBrains, direnv, nix shell and conda, dotnet, ant, cargo (known #1125), bundle exec (known #1358), docker exec, ssh, watchers, GNU parallel, commit-msg, post-commit, `rebase -x` and bisect hooks, `ulimit -u` (the host is root).
- 1092 comment: yarn 1, yarn 4 and bun have no GitHub run of their own. 1137: pipenv not with 5b2d0a9. 1098: the two false reds not with 5b2d0a9. 1073: not with 5b2d0a9.
- All parents ran with `--isolate`; default mode and `--hosted` only for the findings, as each text says.
- mz3: only a step limit, not the limit of a job.
- Annotations were not compared parent by parent.

## Tools

`mz_par.py <clone> <tag> "<lci args>" <parent...|all>` runs a clone under the parents of `mz_parents.txt` and prints what changed; `mz_ctrlc.py <name> <command>` sends Ctrl-C in a pty. `mz_ctrlc.py` uses the clone `work/proc`, whose step writes `~/started.txt`. Both need `MZ_DIR`, a private folder with the launcher script `L` (`exec lci run --json $LARGS > $LOUT`, settings from `L.conf`).

## Rule slips

- A test with `git -c core.hooksPath=... commit` and lci as hook started lci without an end (the effect of #1073): several hundred processes for about 90 seconds, until I stopped them by their HOME and TMPDIR (only mine). They could slow down other children between 05:25 and 05:28 UTC.
- `nix-instantiate --find-file nixpkgs` downloaded one source tree into /nix/store. I deleted that path (`nix-store --delete`) after a check of its creation time.
- Disk use was over 1 GB for some minutes (up to 1.4 GB).
- A test with an empty TMPDIR made one folder in /tmp/lci-slots, and tmux one folder /tmp/tmux-0; both removed. During the first minutes one probe run overlapped with the start of a background run.
- fx/mz-min-husky, -ctrlc and -giteditor were published more than once; the first commit of fx/mz-min-husky had a YAML error (run 51519076952, no jobs).

## Filing (orchestrator)
- #1384-#1386 (mz1 #1384, mz2 #1385, mz3 #1386). Comments #1073, #1092, #1098, #1137, #1141, #1252, #1357, #1358. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones; the cases that the child had not run on 5b2d0a9 (pipenv, the two false reds of #1098, the hook of #1357, uv run of #1358, #1073) are the same there.
