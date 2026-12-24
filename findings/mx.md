# MX: parallel and sequential runs must agree (Linux only)

lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 where a line names it. Nothing here was checked on Windows or WSL.
On GitHub each job has a machine of its own. In lci the legs of a run share one, and `--parallel N` lets N of them overlap.

## What legs and runs share

"Leg" means: each running leg has its own. "Shared" means: legs that overlap, and two `lci run` at the same time, use the same one.

| Resource | default mode | `--isolate` | `--hosted` | Lock | Who writes it | ADR |
|---|---|---|---|---|---|---|
| Workspace | shared: the work tree of the user | leg: `<tmp>/lci-slots/<repository, job, leg, OS>/w/<name>`; a busy slot gives a new temp folder | shared path `$HOME/work/...`, one leg at a time | flock per slot; flock and channel for hosted | steps, checkout | 0030, 0035, 0122, 0083 |
| Workspace of a job with an upload or download step | as above | one path for the run, one leg at a time | as above | flock, the leg waits | steps, checkout | 0195 |
| `RUNNER_TEMP`, file commands, venv and npm prefix of the setup shims | leg: `<tmp>/lci-temp-<n>` | same | leg, in the runner layout | flock per number | lci, steps | 0162 |
| `TMPDIR` | leg: `lci-tmp-*` | same | same | none needed | steps | 0030 (#429) |
| a literal `/tmp`, `/dev/shm`, IPC, ports, process list | shared | shared | shared | none | steps | 0030, 0087 |
| `HOME`: `~/.cache`, `~/.npm`, `~/.m2`, `~/go`, `~/.cargo`, dotfiles, logins | shared | shared | shared | none (only what the tool itself locks) | steps, tools | 0030, 0087 |
| global git config, `~/.gemrc`, `~/.m2/toolchains.xml`, rustup `settings.toml` | shared during the run, put back at the end | same | same | none | steps, `actions/checkout` | 0144, 0175 |
| Tool cache | shared | shared | shared (`/opt/hostedtoolcache`) | flock per version, rename; node actions that use tool-cache run one at a time | setup shims, node actions | 0073, 0131 |
| Fetched remote actions | shared; a leg runs its own copy (`_legs/leg-*`) | same | same | lock per action | lci | 0099, 0131 |
| `actions/cache` entries | one store per run, or one per repository with `persist` | same | same | mutex (run) or lock file (`persist`) for the index; the files are read and written with no lock | cache shim, cache service | 0042, 0082, 0095 |
| Artifacts | one store per run and workflow | same | same | mutex | artifact shims | 0042 |
| Job results, outputs, step logs, annotations, summary | leg, collected by one goroutine | same | same | not needed | lci | 0035 |
| Masks | leg (a copy of the run's masks) | same | same | not needed | lci | 0033 |
| `npm-ci` snapshots | shared per key | same | same | lock per key | lci | 0071, 0100 |
| Leg cache, last record, run number, salt | per repository state folder | same | same | lock file or atomic rename | lci | 0011, 0036, 0047 |
| `concurrency:` groups | per repository state folder | same | same | OS lock per group | lci | 0113 |
| Docker: images, tags, names, compose projects, networks, volumes | shared | shared | shared | none | steps | 0081 |
| Processes that a leg leaves | killed at the end of the leg, found by `RUNNER_TRACKING_ID` | same | same | - | lci | 0140 |

## Findings

### 1. (mx1) `--parallel`: legs that run at the same time overwrite each other's tool or setting in HOME, also with --isolate: a matrix leg tests the version of the other leg and passes (false green)

- OS: linux. Versions: e0abca6 and 5b2d0a9. Text: `findings/issues-mx.json`.
- Fixture `mx-min-homerace`, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51522005431 (two planted failures). lci `--isolate`: exit 1, as GitHub. `--isolate --parallel 2` and `--parallel 2` with the barrier of the fixture: exit 0, the leg for version 2 ran version 1.
- Duplicate check: #1190 and #1192 are about a LATER job that forgot its own setup; here each leg does its setup. #1099 is the cache restore. ADR 0175 names the overlap for `git config --global` only, so that case is left out.

### Comment candidate

- `findings/mx_c949.md` (#949, save side of #1099): with `--parallel` the save of `actions/cache` fails the job when another leg renames or removes a file in the cached folder below HOME. Fixture `mx-min-cachesave`, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51522000327.

## Property test

- `mx_gen.py <seed> <folder>` writes one workflow: 4 to 9 jobs, matrix legs, needs, job `if:`, outputs, artifacts, `actions/cache` with equal and different keys, setup-node and setup-python, a composite and a node action with a post step, a reusable workflow, annotations, summary, env files, PATH, masks, failures, `continue-on-error`, step timeouts, background steps, `max-parallel`, `concurrency:`. Not in it: fail-fast (always false), a job timeout, a dynamic matrix.
- `mx_run.py` compares job and leg status, reasons, outputs, each step (name, status, exit code, outputs, log), annotations, gaps, summary files. `mx_gh.py` compares conclusions and `DIFF::` lines with GitHub.
- Seeds 1 to 12, `--parallel` 1, 2 and 4, default, `--isolate`, `--hosted`: 108 runs. Against GitHub: 1350 legs and 4698 values, 18 differences, all one case: `j6` of seed 12 is #957 (`needs` of a job `if:` holds indirect needs), in 9 of 9 runs.
- Between `--parallel` 1, 2 and 4: the only differences are the hit or miss of legs that save the same cache key at the same time (GitHub has the same race), the count of post steps that comes from it, the one download message of a new Node, and the gap `unsupported:concurrency-parallel-1`, which `--parallel 1` gives on purpose.
- Seeds 13 to 21 without setup actions, local only, `--parallel` 1 and 4, default and `--isolate`: 36 runs, the same kinds of differences and no other.
- With the leg cache: seeds 1 to 12, `--isolate --parallel 4` twice, then `--parallel 1`: 36 runs, same statuses, outputs and annotations as the first run.
- Two workflows with the same job ids in one run: 6 pairs of seeds, `--isolate`, `--parallel` 4 and 1: 300 legs compared with GitHub, no difference but #957.

## Races that GitHub has too (`mx-race`)

Three legs save one key, append to one cache path, upload one artifact name with `overwrite: true`, and set one job output. 12 lci runs (default p1, p4; `--isolate` p4; `persist` p3).

| Question | GitHub | lci |
|---|---|---|
| Does a leg that loses the race for the key fail? | no | no |
| Whole entry of one leg, or a mix? | one leg | `--isolate`: one leg. Default mode: the files of all legs, and in 2 of 3 runs with `--parallel 4` an empty file, because the work tree is shared (ADR 0030) |
| `who` (matrix output) | a leg (1 in this run) | a leg; always the last one with `--parallel 1` |
| Artifact with `overwrite: true` | all uploads pass, one leg | same |

## Real tools at the same time

Two legs that meet at a barrier, one HOME, cold caches, `--isolate --parallel 4`, one run: pip, uv, poetry, npm, pnpm, yarn, go build and test, cargo, maven, gradle, bundler, composer. All passed but one gradle leg ("Could not find commons-lang3"). That error also came with `--parallel 1` (1 of 2 cold runs) and not in 3 more parallel runs, so it is the proxy of this machine. `npm ci` with `actions/cache` on `~/.npm`, four legs, `--parallel 2`: 3 of 3 green.

Cold tool cache, four legs of one version at once, `--isolate --parallel 4`: setup-node, setup-python, setup-go, setup-java gave the right version, one run. setup-uv and pnpm/action-setup used the local tool with a version gap (the download is refused here).

## Two runs at the same time

A barrier between the runs, `--isolate --parallel 2`, one run of each: two clones with different commits, two worktrees with different commits, one clone twice, two clones with `--actions-cache persist`. Commit, `github.sha`, outputs, artifacts, cache content and run number belong to the right run. A run stopped with SIGINT or SIGKILL beside another one in the same clone (default and `--isolate`, 1 each): the files, `RUNNER_TEMP`, background process, cache and artifacts of the other run stay, and `lci status` names it. After SIGKILL the background processes of the stopped run live on (known, #1094).

## Fixtures

| Fixture | GitHub run | GitHub | lci `--parallel 1` | Finding |
|---|---|---|---|---|
| mx-min-homerace | https://github.com/sankalphs/lci-difftest/actions/runs/51522005431 | failure (2 of 4 legs) | same; `--parallel 2` is green | mx1 |
| mx-min-cachesave | https://github.com/sankalphs/lci-difftest/actions/runs/51522000327 | success | same; `--parallel 2` is red | comment for #949 |
| mx-race | https://github.com/sankalphs/lci-difftest/actions/runs/51513782790 | success | a result that GitHub allows with `--isolate` | none |
| mx-g01 | https://github.com/sankalphs/lci-difftest/actions/runs/51512832892 | success | same | pool |
| mx-g02 | https://github.com/sankalphs/lci-difftest/actions/runs/51512837080 | success | same | pool |
| mx-g03 | https://github.com/sankalphs/lci-difftest/actions/runs/51512841900 | failure | same | pool |
| mx-g04 | https://github.com/sankalphs/lci-difftest/actions/runs/51512845748 | success | same | pool |
| mx-g05 | https://github.com/sankalphs/lci-difftest/actions/runs/51512849394 | failure | same | pool |
| mx-g06 | https://github.com/sankalphs/lci-difftest/actions/runs/51512854081 | success | same | pool |
| mx-g07 | https://github.com/sankalphs/lci-difftest/actions/runs/51512858302 | success | same | pool |
| mx-g08 | https://github.com/sankalphs/lci-difftest/actions/runs/51512863551 | failure | same | pool |
| mx-g09 | https://github.com/sankalphs/lci-difftest/actions/runs/51512866967 | failure | same | pool |
| mx-g10 | https://github.com/sankalphs/lci-difftest/actions/runs/51512872473 | failure | same | pool |
| mx-g11 | https://github.com/sankalphs/lci-difftest/actions/runs/51512875944 | success | same | pool |
| mx-g12 | https://github.com/sankalphs/lci-difftest/actions/runs/51512879955 | failure | #957 (job `j6`), else same | pool |

## Not verified

- Two docker builds or compose projects at the same time (#1060 has the case), dotnet, sqlite, submodules and lfs in parallel legs, `~/.netrc` and `~/.docker/config.json` races, unix sockets, `kill` by name in a clean-up step (`pkill` is not allowed here; the process list is shared, see the table).
- `lci watch` beside `lci run` (nj has it), `lci push` (not allowed).
- Fail-fast and job timeouts in the property test.
- Each tool race and each pair of runs was run once or a few times: a rare race can be missed.

## Filing (orchestrator)
- #1387-#1387 (mx1 #1387). Comment #949. Both repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones.
