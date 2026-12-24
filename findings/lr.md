# LR: monorepo build tools with their own cache, daemon and change detection (Linux)

lci main e0abca6, Ubuntu 24.04; each repro block was also run with 5b2d0a9 and with the branch of the open pull request (batch 13). Issues: `issues-lr.json` (lr1, lr2, lr3). Comment candidates: `lr_c1230.md`, `lr_c1122.md`, `lr_c1080.md`, `lr_c1147.md`. Driver: `lr_local.py` (runs lci on the states of a fixture in one clone and compares with the GitHub run).

GitHub runs: `R` = https://github.com/sankalphs/lci-difftest/actions/runs/

## Tool x scenario

"=" is the result of GitHub, "GREEN" is a false green, "RED" a false red, "-" was not run.

| Tool | clean clone, `--isolate` | developer built first, then a commit with an input that the tool does not see | matrix or jobs of one run | shared mode, other state | daemon after the leg |
|---|---|---|---|---|---|
| Nx 24.2.1 | = (R51568241235: cache hits, daemon start and stop, `show projects`, `affected` in a clone made by the job) | **GREEN** in all modes, first lci run (lr1) | **GREEN**: Node 22 leg and `API_URL` job from the cache of the Node 24 leg (lr1) | `nx affected` at depth 1: **GREEN** (c1147) | stopped |
| Turborepo 2.11.17 | = (strict and loose env, hash, `prune`, log groups, `--affected`) | with `turbo login`: **GREEN** in all modes, and legs upload (lr2) | shared: **GREEN** (c1230) | linked worktree: **GREEN** (c1230); `--affected` at depth 1: = | - |
| Bazel 7.4.1 | = (R51568970642: git stamping, `bazel-testlogs`/`bazel-bin` artifacts, disk cache, HTTP remote cache, second run with the leg cache and `--parallel 2`) | with `--disk_cache` in `~/.bazelrc`: **GREEN** in all modes (lr2) | `--parallel 2` shared: **RED** (c1080) | `--actions-cache persist` with `~/.cache/bazel`: the build of the developer crashes (lr3) | killed, also during a build of the developer (c1080) |
| Pants 2.27.0 | = (R51572340928: `list`, `peek`, `dependents`, `--changed-since`, failing test) except that tests are `cached locally` when `~/.cache/pants` is filled | **GREEN** with `--isolate` and `--hosted` (c1122) | - | - | `pantsd` lives on, about 210 to 380 MB each (known class: nf2, process title) |
| moon 2.6.10 | = in lr-min-basebranch; `moon` job of lr-js: see below | - | `--isolate`: =; shared: **RED** for Node 24 (`git diff main`, see below) | `moon ci` at depth 1: **GREEN** (c1147) | no daemon |
| Lage 2.17.2 | = | - | = (`npm ci` removes its cache in `node_modules`) | `--since` at depth 1: **GREEN** (c1147) | - |
| wireit 0.15.0 | = | - | = (the Node version is in its key) | - | - |
| Rush 5.183.0 | = (R51571831912: `change --verify`, build, rebuild, list) | - | - | - | - |
| uv, cargo, go, npm, pnpm workspaces with a base; make, just, task | = (R51571247906: list of changed packages with `fromJSON`, `.PHONY` mistake, files checked with `git diff --exit-code`) | - | = | - | - |
| Maven, `actions/cache` of `~/.m2/repository` | - | - | - | `--actions-cache persist`: SNAPSHOT of another project goes back (lr3) | - |

`lr-min-matrixcache` (Turborepo, moon, Lage, wireit with Node 24 and 22) with `--isolate`, with and without `--parallel 2`, first run and next commit in the same slot: all eight legs as on GitHub.

## Not a new problem

- `lr-cachejobs` (R51569319950): `actions/cache` of `.nx` between jobs: GitHub does not use the restored Nx cache, because the name of the database has the machine id in it; in lci both jobs have the same machine, so 6 of 6 tasks hit. Same class as lr1, no issue of its own.
- `lr-js`, job `moon`: differs only in a full clone of this repository because of a branch with a strange name (known, mh4).
- `lr-bazel`, `bazel query rdeps`: empty in lci, because the network here refuses mirror.bazel.build; the matrix job `leg` that depends on it differs for the same reason (environment gap).
- `lr-min-matrixcache`, `moon run` with Node 24 in the shared mode is red in lci and green on GitHub: moon runs `git diff main` when the clone is not shallow. History difference of the shared mode, documented.
- Bazel expands `~` in `--disk_cache` with the home folder of the user database, not with `HOME`: use `$HOME` in a fixture.

## Not verified

- `TURBO_CACHE`, `TURBO_CACHE_DIR`, `PANTS_LOCAL_STORE_DIR` as fixes. (`NX_CACHE_DIRECTORY` with `NX_WORKSPACE_DATA_DIRECTORY` was checked for lr1, set for the whole run.)
- Nx Cloud login, a real Turborepo remote cache (a stand-in server was used), `nrwl/nx-set-shas` (not a shimmed action), the GitHub cache mode of wireit and the GitHub cache backend of Pants (known: #935, pk3).
- Lerna-Lite, yarn, Java and protobuf packages, Earthly, Dagger, `--failed` with these tools.
- lr1 with `--parallel 2`: one run only, the result depends on the order.

## Filing (orchestrator)
- #1468-#1470 (lr1 #1468, lr2 #1469, lr3 #1470). Comments #1080, #1122, #1147, #1230. Blocks repeated on three builds (Pants on e0abca6 only).
