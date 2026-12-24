# LB: crash consistency (power cut, SIGKILL, full disk, second Ctrl-C), lci main e0abca6

Linux only (Ubuntu 24.04, ext4, Docker 29). Expected values are from GitHub. Property: after lci is stopped at any moment, the next `lci run` of the same commit gives what GitHub gave, and nothing of the user is lost.
Drivers: `lb_gen.py` (fixtures), `lb_crash.py` (kills), `lb_damage.py` (damaged state files), `lb_write.py` (writes `issues-lb.json` and `lb_c1086.md`; `lb_c1063.md` is by hand).

## Findings

| key | what | class | GitHub run | 5b2d0a9 |
|---|---|---|---|---|
| lb1 | zero-byte `node` in the tool cache after a power cut: tests pass without running | false green, stays | https://github.com/sankalphs/lci-difftest/actions/runs/51523870939 | same |
| lb2 | the running step of a killed lci writes into the next run | false green | https://github.com/sankalphs/lci-difftest/actions/runs/51523242886 | same (SIGKILL, default) |
| lb3 | cut archive of the persistent actions cache: each run fails with EOF | red that stays | https://github.com/sankalphs/lci-difftest/actions/runs/51523876580 | same |
| lb4 | empty `result.json`: logs, trace, --failed, --rerun last give an internal error | text, low | https://github.com/sankalphs/lci-difftest/actions/runs/51523242886 | same |
| lb5 | `hook install --chain` on a full disk switches the hook of the user off | user file, low | none (no GitHub side) | same |
| lb6 | `~/.gitconfig` over 4 KB is cut when the disk is full at the restore | user file, low | https://github.com/sankalphs/lci-difftest/actions/runs/51523883878 | no restore there |
| comment #1063 | networks of killed runs use up the address space of docker; container jobs fail in every repository | red that stays | none | not run |
| comment #1086 | Ctrl-C or SIGTERM during `git status` leaves `.git/index.lock` | git state of the user | none | same |

## State that lci writes in more than one step

"Power cut" = what a file that was renamed without `fsync` looks like afterwards. lci calls `fsync` nowhere. "by reading" = from the source only.

| state | how it is written | after a kill | after a power cut | repaired by |
|---|---|---|---|---|
| run records `runs/<id>/result.json`, `last/`, leg cache `cache/` | temp file + rename (`state.WriteFile`) | old or new | `result.json` can be empty (lb4); a damaged `last/` or `cache/` file is a miss | next full run |
| step logs `runs/<id>/.../N.log` | in place | cut | empty | nobody; only text |
| run directory without `result.json` | - | skipped by `LatestRun` | same | `Prune` after 24 h |
| run numbers | empty files with O_EXCL, flock | a number is lost | same | not needed |
| persistent actions cache | entry in place, then `index.json` by rename, flock | entry without index line | entry empty but named: lb3 | orphans swept after 24 h; the named one by nobody |
| artifact store | temp directory + rename, `.name` in place | temp directory left | new store in each run | next run |
| slots, run workspace, `lci-temp-<n>` | flock, freed at death | taken over; the old step may still write: lb2 | clone with damaged objects: made again | next run |
| slot `.git/shallow` | by git, and temp + rename | right | zeros: one red run in the damage test (known, #1030 area) | - |
| tool cache | `.tmp-*`, SHA-256, extract, marker, rename | right; `.tmp-*` stays | empty or cut programs behind a valid marker: lb1 | nobody |
| fetched remote actions | temp + rename, marker with a checksum of paths and sizes | right | right (#44) | next run |
| npm snapshots | `.tmp-`, manifest, rename; checked at restore | right | right | next run |
| `node_modules/.lci-npm-ci` (reuse) | marker last; looks only whether the files exist | right | not seen wrong; by reading, an empty file behind a good marker would pass | `npm ci` |
| setup-python venv | mkdtemp, `lci-ok`, rename | right | right (py, 1 try) | next run |
| `~/.gitconfig`, `~/.gemrc`, `toolchains.xml`, rustup settings | old content in memory, in-place write at the end | step's version stays (#1076) | same | nobody; full disk: lb6 |
| `.git/index` of the user | `git status` of lci refreshes it under `index.lock` | SIGKILL: right; Ctrl-C and SIGTERM: stale lock (comment #1086) | not tried | the user |
| `.git/hooks/pre-push` | rename of the user's hook, then temp + rename | user's hook off (by reading) | not tried | second `hook install --chain`; lb5 |
| `AGENTS.md` (`lci init`) | temp + rename | right (by reading) | not tried | - |
| docker containers and networks | created before the steps | stay (#1063) | - | nobody |
| background servers | - | stay (#1094) | - | nobody |

## Numbers

- **GitHub against lci without kills:** 24 of 24 MATCH (py, node, snap, go, c, svc, ctr, art, cache, git, mat, rem; two states each, default mode) and 4 of 4 minimal fixtures. `lb-tsk-g/-r` was never compared by the harness: its published `.lci.yml` has a mistake of mine (`tools: ["bash --version"]`), so lci refuses it; the kill driver used a corrected local copy against the GitHub result of the published workflow. The "green" py fixture is red on GitHub in its job `test` too (my mistake in the fixture; both sides agree).
- **Kill fuzz `lb_crash.py`:** 353 seeds, **844 kills that ended lci** (SIGKILL 245, SIGINT twice 120, SIGTERM 116, SIGTERM, then SIGKILL 1 s later 114, SIGINT 109, SIGKILL to the process group 105, SIGHUP 35). Not counted: 411 attempts where lci was already done or finished with its normal exit code. Among them are 81 SIGHUPs that did nothing: the driver ran under `nohup` and lci inherited the ignored signal. The driver sets the default now (seed 1261 on), so SIGHUP has fewer tries than the others; lb2 tested it by hand.
  - By mode: default 260, --no-cache 227, --isolate --no-cache 189, --isolate 168.
  - Wrong results: 7 seeds with pv1 (known, see below), 3 seeds with `~/.gitconfig` left changed after SIGKILL (#1076), 1 seed with a stale `.git/index.lock` after SIGINT and SIGTERM, still there after the next run (comment #1086; seed 1019, where `git switch` failed, is probably the same: the driver did not look for lock files yet), 6 seeds in which docker had no address space left for a network, because of the networks that killed runs left (comment #1063). No other wrong green, wrong red, changed ref, index, config or hook, and no `git fsck` error.
- **Kills during a tool download** (node 20.18.1, empty tool cache; download, extraction, rename): 15 rounds with up to 3 kills, next run right in 15 of 15. The `.tmp-*` folder of a killed download (up to 180 MB with the archive) stays, and `lci tools list` does not count it.
- **Kills during the fetch of remote actions** (empty action cache): 14 rounds, 33 kills, 0 wrong.
- **Damaged state files `lb_damage.py`** (empty, zeros, half, garbage; status, logs, trace, cache info, then two runs): 1092 cases. Wrong: the actions cache entry (lb3), `result.json` (lb4), zeros in the slot's `.git/shallow` (known).
- **Simulated power cuts** (`EXT4_IOC_SHUTDOWN`), tool cache on the image: 2, 7 and 12 s, all wrong (lb1). Actions cache: 6 and 12 s, both wrong (lb3). Repository, home and temp on the image (node, snap, art, mat, c, py; default and `--isolate`), 12 cuts from 1 to 12 s: the next two runs and `status` right each time, `~/.gitconfig` whole. 3 more cuts (6, 8, 12 s) for the texts: `result.json` empty in each (lb4).
- **Full disk:** state folder and temp folder on a tmpfs of 4 KB to 1 MB (cache, art, mat; red commit; default and `--isolate`): no green, and the next run with space was right each time. ng.md has the texts.
- **Read-only state folder** (3 topics, 2 modes): exit 10, `read-only file system`.
- **`ulimit -n` 9 to 48** (5 topics, red commit, 2 modes, 110 runs): no green. With `--isolate` some limits give "the repository is not a git repository" in place of "too many open files"; not filed.

## Seen again, known

- #1076: `~/.gitconfig` keeps the values of a step after SIGKILL (git topic).
- #1063: containers and networks stay after SIGKILL and second Ctrl-C (see the comment for the effect of many).
- pv1 (pv.md): `container:` job with `--isolate` is red from the second run on. All `ctr` lines of the fuzz are this one.

## Not verified

- lb1 with Java, .NET, Ruby, PHP and with the python of the tool cache (its download hosts are closed here). xfs, btrfs, macOS, Windows.
- A real power cut; the ioctl drops the log of ext4 as one would, but not the cache of a disk.
- `lci tools remove` and `lci cache clean` were not run (rules). By reading, a kill in the middle of `tools remove` could leave half a tool that counts as complete.
- `lci cache clean --actions` as the way out of lb3: from the source.
- SIGQUIT.
- `lb_damage.py` with `--isolate` ran for the cache topic only (456 cases; snap is isolated by its own `.lci.yml`); art and rem were stopped for time.
- lb1-lb6 with 5b2d0a9: default mode only.

## Side effects of the tests

- `lb1` with `--hosted` made lci install node 20.18.1 into `/opt/hostedtoolcache/node/20.18.1` of the test machine. A repro with `--hosted` does that on every machine.

## Fixtures

`fx/lb-<topic>-g`, `fx/lb-<topic>-r`, `fx/lb-lib`, `fx/lb-min-emptytool`, `fx/lb-min-orphan`, `fx/lb-min-cachecut`, `fx/lb-min-homefull`. Obsolete: `fx/lb-task-g`, `fx/lb-task-r` (invalid `.lci.yml`).

## Filing (orchestrator)
- #1388-#1393 (lb1 #1388, lb2 #1389, lb3 #1390, lb4 #1391, lb5 #1392, lb6 #1393). Comments #1063, #1086. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones; lb1 and lb2 also with --isolate, lb2 also with SIGHUP and SIGTERM.
