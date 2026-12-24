# ME: a developer walks through a real history (Linux)

lci main e0abca6, compared with 5b2d0a9 and with real GitHub Actions; Ubuntu 24.04.

## Findings

- **me1** --isolate: a commit that changes a source but forgets its committed generated file passes: in a reused slot only the changed file is new, so `make` generates it again; GitHub tests the committed file (false green, and a false red when the generator is not installed)
- **me2** A dependency that GitHub cannot download passes: `npm ci`, `go run` and `cargo --offline` take it from the download caches of the user (company registry in `package-lock.json`, private Go module, removed `cargo fetch` step), also with --isolate and --hosted (false green)
- **me3** reuse: [npm-ci]: a step that changes `node_modules` after `npm ci` (`patch`, `patch-package`, a generated client, a copied stub) is still in effect in the next run: the patch step fails (false red), and a job whose patch step was removed passes (false green), also with --isolate
- **me4** (main only) --isolate with reuse: [npm-ci]: in a run with artifacts a job gets the `node_modules` of ANOTHER job, with the changes that job made: a missing `prisma generate` step passes in the first run (false green)
- **me5** (main only) --isolate: jobs of a run with artifacts now have the same workspace path, so state in the home folder that is named after the path goes from job to job: a job without `pipenv install` passes, and `go test` prints `(cached)`, in the first run (false green)
- **me6** reuse: [npm-ci]: the `package.json` of a workspace that is a second clone or a submodule is not in the key: `npm ci` is reused after the library gets a new dependency that the lock file does not have (false green)

Comment candidates: `me_c1230.md`, `me_c1192.md`, `me_c1128.md`. Issue texts: `issues-me.json` (made by `me_mkissues.py`).

## Fixtures

The harness runs one commit in a new clone, so it says MATCH for most of them; the difference needs the state of an earlier commit or job, which `repro.sh` in the fixture makes.

| fixture | GitHub run | GitHub | lci e0abca6 | 5b2d0a9 | goes to |
|---|---|---|---|---|---|
| `me-min-genfile` | https://github.com/sankalphs/lci-difftest/actions/runs/51467520179 | test=failure, tool=success | `--isolate`, commit 2: test=success, tool=failure; `LCI_SLOTS=0` right | same | me1 |
| `me-min-downcache` | https://github.com/sankalphs/lci-difftest/actions/runs/51467729758 | npm, go, cargo = failure | after daily work `--isolate`, `--hosted`: all success | same | me2 |
| `me-min-nmpatch` | https://github.com/sankalphs/lci-difftest/actions/runs/51468477088 | patched=success, unpatched=failure | `reuse: [npm-ci]`, commit 2: both the opposite | same | me3 |
| `me-min-nmtracked` | https://github.com/sankalphs/lci-difftest/actions/runs/51468485138 | failure | shared, `reuse: [npm-ci]`: run 1 failure, run 2 success | same | me3 |
| `me-min-nmjobs` | https://github.com/sankalphs/lci-difftest/actions/runs/51469717067 | build=success, test=failure | `--isolate`, `reuse: [npm-ci]`, first run: test=success | right | me4 (main only) |
| `me-min-homeenv` | https://github.com/sankalphs/lci-difftest/actions/runs/51470447240 | build=success, test=failure | `--isolate`, first run: test=success | right | me5 (main only) |
| `me-min-gotestjobs` | https://github.com/sankalphs/lci-difftest/actions/runs/51470879574 | test=success, coverage=failure | `--isolate`, first run: coverage=success | right | me5 (main only) |
| `me-min-npmsub` | https://github.com/sankalphs/lci-difftest/actions/runs/51471656032 | failure | `reuse: [npm-ci]`, commit 2: success (shared, `--isolate`) | same | me6 |
| `me-min-renamed` | https://github.com/sankalphs/lci-difftest/actions/runs/51469605274 | rust=success, python=failure | shared, commit 2: both the opposite | same | comment #1230 |
| `me-min-npxno` | https://github.com/sankalphs/lci-difftest/actions/runs/51468490935 | failure | `--isolate`, `--hosted` with a used HOME: success | same | comment #1192 |
| `me-min-uvlocal` | https://github.com/sankalphs/lci-difftest/actions/runs/51468497511 | prints 2 | shared, commit 2: prints 1 | same | comment #1128 |
| `me-min-cargotime` | https://github.com/sankalphs/lci-difftest/actions/runs/51471454342 | both jobs success | success | same | match |

## Walks

`me_walk.py` makes a git history from the released archives of a package, adds a CI workflow for the language, and walks: next, previous, jump, revert, merge, and planted edits. Each step runs in `shared` (default), `isolate`, `reuse` and `reuse-iso` (`--isolate` with `reuse:`), and in a new clone with a new HOME and `--isolate --no-cache` (the clean run). **The clean run stands for GitHub; the walk steps themselves did not run on GitHub.**

Columns: "a red job is green" = the clean run has a red job that is green in the mode; "bad edits" = planted edits that make a job red in the clean run; "edit missed (a job)" / "(run green)" = one such job is green / no job shows the edit; "false red" = green in the clean run, red in the mode.

| lang | mode | steps | clean red | a red job is green | bad edits | edit missed (a job) | edit missed (run green) | false red | other values | error |
|---|---|---|---|---|---|---|---|---|---|---|
| go | isolate | 75 | 27 | 0 | 13 | 0 | 0 | 0 | 0 | 0 |
| go | reuse | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| go | reuse-iso | 75 | 27 | 0 | 13 | 0 | 0 | 0 | 0 | 0 |
| go | shared | 75 | 27 | 5 | 13 | 5 | 5 | 0 | 0 | 0 |
| npm | isolate | 95 | 41 | 6 | 36 | 6 | 6 | 0 | 0 | 0 |
| npm | reuse | 95 | 41 | 22 | 36 | 22 | 15 | 0 | 4 | 0 |
| npm | reuse-iso | 95 | 41 | 6 | 36 | 6 | 6 | 0 | 0 | 0 |
| npm | shared | 95 | 41 | 22 | 36 | 22 | 15 | 0 | 4 | 0 |
| py | isolate | 54 | 41 | 0 | 16 | 0 | 0 | 1 | 0 | 0 |
| py | reuse | 7 | 7 | 1 | 1 | 1 | 0 | 5 | 0 | 0 |
| py | reuse-iso | 54 | 41 | 0 | 16 | 0 | 0 | 1 | 0 | 0 |
| py | shared | 54 | 41 | 7 | 16 | 7 | 4 | 35 | 9 | 0 |
| rb | isolate | 57 | 25 | 0 | 17 | 0 | 0 | 0 | 0 | 0 |
| rb | reuse | 13 | 9 | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| rb | reuse-iso | 57 | 25 | 0 | 17 | 0 | 0 | 0 | 0 | 0 |
| rb | shared | 57 | 25 | 9 | 17 | 9 | 9 | 0 | 0 | 0 |
| rs | isolate | 55 | 14 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| rs | reuse | 13 | 1 | 1 | 1 | 1 | 0 | 11 | 11 | 0 |
| rs | reuse-iso | 55 | 14 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| rs | shared | 55 | 14 | 5 | 14 | 5 | 4 | 36 | 37 | 0 |

Missed / tested bad edits

| lang | mutation | shared | isolate | reuse | reuse-iso |
|---|---|---|---|---|---|
| go | break_src | 0/4 | 0/4 | - | 0/4 |
| go | del_src | 0/4 | 0/4 | - | 0/4 |
| go | no_build | 5/5 | 0/5 | - | 0/5 |
| npm | break_src | 0/6 | 0/6 | 0/6 | 0/6 |
| npm | del_src | 7/7 | 0/7 | 7/7 | 0/7 |
| npm | dep_removed | 0/2 | 0/2 | 0/2 | 0/2 |
| npm | lock_out_of_sync | 0/6 | 0/6 | 0/6 | 0/6 |
| npm | lock_url | 6/6 | 6/6 | 6/6 | 6/6 |
| npm | no_build | 8/8 | 0/8 | 8/8 | 0/8 |
| npm | no_install | 1/1 | 0/1 | 1/1 | 0/1 |
| py | break_src | 0/4 | 0/4 | - | 0/4 |
| py | del_src | 1/4 | 0/4 | - | 0/4 |
| py | drop_manifest | 1/1 | 0/1 | - | 0/1 |
| py | no_build | 5/5 | 0/5 | 1/1 | 0/5 |
| py | no_install | 0/2 | 0/2 | - | 0/2 |
| rb | break_src | 0/2 | 0/2 | - | 0/2 |
| rb | del_src | 0/4 | 0/4 | - | 0/4 |
| rb | drop_manifest | 0/2 | 0/2 | - | 0/2 |
| rb | no_build | 5/5 | 0/5 | 1/1 | 0/5 |
| rb | no_install | 4/4 | 0/4 | - | 0/4 |
| rs | break_src | 0/1 | 0/1 | - | 0/1 |
| rs | del_src | 0/3 | 0/3 | - | 0/3 |
| rs | drop_manifest | 0/1 | 0/1 | - | 0/1 |
| rs | lock_out_of_sync | 0/4 | 0/4 | - | 0/4 |
| rs | no_build | 5/5 | 0/5 | 1/1 | 0/5 |

How to read the numbers:

- `isolate` and `reuse-iso` missed one kind of planted edit only: `lock_url` (another host in a `resolved` line of `package-lock.json`), 6 of 6. That is me2.
- `shared` missed a removed build step in 28 of 28 commits, a removed install step in 5 of 7, and a removed source file of an npm package in 7 of 7 (the old `dist/` is still there). This is the known family of #1230; `--isolate` missed 0.
- The false reds of `shared` in Python and Rust come from my workflow: it installs `dist/*.whl` and unpacks `target/package/*.crate`, and after a version change two versions match. A real workflow with such a glob has the same problem.
- Python, one false red in `isolate` and one in `reuse-iso`: both are click, whose pager test (`tests/test_utils.py::test_echo_via_pager`) fails now and then. It failed in 1 of 5 repeated clean runs of one commit. The failing test of these two steps was not kept, so the cause is probable, not proven.
- Six click steps where a clean run and an isolated mode did not agree, and the six `lock_url` steps, had a second clean run (`me_walk.py recheck`); a job that is green in one of the two clean runs counts as green. This changed five click steps and no other.
- "clean red" without a planted edit: itsdangerous and packaging, and old iniconfig, pflag and tilt releases, fail in the clean run too. In those steps the test jobs say nothing.
- 336 steps, 25 packages: seed 12 for all but iniconfig, and older walks with seeds 1 and 2 for some. The `reuse` column (shared with `reuse:`) of go, py, rb and rs has only the older walks. Not complete: npm-send (5 steps, stopped by my clean-up), rs-hex (9, time limit), testify (1, stopped at the end). fnv, pluggy, qs and more-itertools were prepared but not walked.

## What matched

- `me_slotgit.sh`: 20 commits (fetch-depth 0, 1, 2, sparse checkout, filter, moved and deleted tags, orphan, merge, file mode, link to folder) where each job leaves damage in the slot (local config, hooks, tags, branches, stash, worktree, bisect, replace, skip-worktree, lock files, `info/exclude`). The next job in the reused slot saw the same refs, config, files and status as with `LCI_SLOTS=0`. Only the marker `.git/lci-slot` and the empty folder `.git/branches` differ.
- `me_slotfiles.sh`: 19 commits (tracked to ignored and back, folder to submodule and back, submodule bump, move and removal, `ident`, odd names, link to folder, revert, checkout of an old commit): the same files in the reused slot.
- `me_seq.py`: renamed workspace, extra package, npm path, `file:` dependency, `.npmrc` and `bin` changes: all modes equal to the clean run.
- `git bisect run lci run` finds the right commit; `lci run --failed` after a renamed job stops with `usage.unknown_job`; a slot with deleted git files repairs itself.
- `me-min-cargotime`: a `target` folder from actions/cache is built again when the job has another environment, as on GitHub.
- `reuse: [npm-ci-snapshot]` is right with `--isolate` in me3, me4 and me6.

## Not verified

- The walk steps themselves on GitHub; only the minimal fixtures ran there.
- me1: generated files that sort before their source, or that are large (order and time of the checkout on GitHub).
- me2: `bundle install` with a private source passes at the command line; pnpm and yarn were not tested. me5: hatch and poetry only with lci. me6: the submodule form and the `postinstall` form only with lci.
- Submodule changes were tested by `me_slotfiles.sh` and by hand, not in the walk. The npm walks use my small checks, as the npm archives have no tests.
- `actions_cache: persist` over a history, a changed `rust-toolchain`, jobs in containers.
- `chalk`, `yargs-parser`, `pkg/errors` and `sortedcontainers` could not be used (ESM only, no go.mod, build fails).

## Rule slips

- `yarn install` as root ignored HOME and wrote one entry (`npm-ms-2.1.3-...`) into `/usr/local/share/.cache/yarn/v6`. It is outside my folder, so it was not removed.
- Disk: my folder was above its limit for a part of the time (4.1 GB at 00:07 UTC, 4.4 GB at 00:46 UTC; often between 2 and 4 GB).
- I removed the home folder that the driver uses for its commits while walks were running; one walk (npm-send) ended early. The folder was made again.
- The load of the machine was about 30 at times (up to 4 walks in parallel).

## Duplicate check

Titles and texts of the issues up to #1264 (with those of MB, MD, MF and MG) and of the other findings files. me1 is close to #966 (there: files from actions/cache). me5 is close to #1171 and #1122 (there: a later commit; here: another job of the first run, main only). me6 continues #559. me4 and me5 have their origin in ADR 0195, as finding nc5.

## Filing (orchestrator)
- me1 #1265, me2 #1266, me3 #1267, me5 #1268, me6 #1269, me4 #1270; comments #1230, #1192, #1128. All repro.sh scripts repeated on e0abca6 and 5b2d0a9. me-min-gotestjobs uses a fixed port: do not run two copies at the same time. me6 with --isolate, hatch/poetry and the submodule form were not repeated.
