# LG: age, size and clock, lci main e0abca6

Linux only (Ubuntu 24.04). Four ways were used to move time, and no clock of the machine was changed:

- **state**: file times with `touch -d` / `os.utime`, run folders with a made-up name, edited cache entries. Every issue is proven this way, with the released binaries e0abca6 and 5b2d0a9.
- **patch**: lci built from a copy with a changed `time.Now` (Go `-overlay`, shift from an environment variable). It does not shift file times that the kernel writes. Used for the first search only.
- **tmpfiles**: the real `systemd-tmpfiles --clean` with an own configuration on a private temp folder.
- **TZ**: the variable only.

Drivers were in the scratch folder and are not kept; the repro steps in `issues-lg.json` stand alone.

## Findings

| key | what | class | GitHub run | 5b2d0a9 |
|---|---|---|---|---|
| lg1 | 1000 other ignored files switch off the check for an ignored local action | false green, default and `--strict` | 51531826705 (fails) | passes always (no check) |
| lg2 | the same check is off for a file younger than 2 s or from the future | false green, default and `--strict` | 51531826705 (fails) | passes always (no check) |
| lg3 | `github.run_id` of a run is used again by the next run | false red (two runs at once), false green (cache key after a clock error) | 51533616887, 51533616759 (pass); 51532949149 (fails) | cache case right; concurrency case has #194 |
| lg4 | `task_cache` does not see a Rust update (rustup proxy) | false green, opt-in | 51533610034 (fails) | same |
| lg5 | a tool range stays at the first downloaded version, no word | enhancement, false red | 51532955940 (passes) | same |
| lg6 | the folder of a run that slept 24 h is pruned | low, false red | 51535013284, 51535013230 (pass) | same |
| lg7 | `lci logs --tail 0` holds the whole log | low, memory | no GitHub side | same |
| lg8 | `.git/lci/concurrency` is never pruned | low, growth | no GitHub side | same |

Comment: `lg_c1131.md` (wrong merge order of matrix outputs after the clock went back).

## Rules about age, count, order and time

"By reading" means that the row was not run. Effects: back = the clock is set back, forward = it jumps ahead.

| rule | where | clock | effect of a jump | checked |
|---|---|---|---|---|
| run id: UTC time and 4 hex digits; not larger than the newest one: newest plus 1 | `state.go` NewRun, nextID | wall | back (1 h, 1 y, 1970): ids stay in the "future" second, order right; forward (1 h, 1 y, 2046): all later ids stay there. Side effect: **lg3** | patch, state |
| `github.run_id`: number of the run id plus index of the workflow | `runner/env.go` | from the id | id before 1970-01-01T00:00:01: `1` (by reading); **lg3** | patch, state |
| prune: 20 run folders by name; one without `result.json` stays for 24 h | `state.go` Prune, active | wall minus file time | forward or sleep over 24 h: a live run is deleted, **lg6**; back: a crashed folder stays longer | state |
| `last/` and `cache/` entries go after 30 days; a hit makes an entry new | `state.go` Prune | wall minus file time | forward 1 y: all go once (cold cache, `status` forgets other commits); back: nothing goes until the clock is there again | by reading |
| record with a larger run id is not replaced | `state.go` WriteLast | run id | none, ids only grow | patch |
| 64 run-number files per workflow | `state.go` | none | none | 60 commits |
| `run-attempts/`, `concurrency/` are not pruned | `cmd_run.go`, `xgroup.go` | none | none; growth **lg8** | 60 commits, 30 reruns |
| leg cache: `ended` orders the outputs of cached matrix legs | `runner/cache.go` | wall | back between two legs: other output wins, `lg_c1131.md` | state |
| leg cache: files of a needed job by size, time, mode; at most 1000 paths | `runner/cache.go` | equality of file times | none | by reading |
| ignored local action: file older than start minus 2 s; list of 1000 | `runner/step.go`, `cli/cache.go` | file time against wall | **lg1**, **lg2** | state |
| actions cache `persist`: at a save, entries unused for 7 days go, then the oldest over 10 GiB; lookup in order of the saves | `shims/cache_store.go` | wall | forward 1 y: one save drops all others; back: over 10 GiB the newest go first (by reading). Lookup needs no clock | state (400 days) |
| npm snapshots: 7 days unused, 4 GiB, temp folders 24 h | `runner/snapshot.go` | wall minus file time | only slower. A snapshot that is deleted while another run copies it fails the count check and `npm ci` runs | by reading |
| tool cache: newest cached version that matches; no age | `shims/toolchain.go`, ADR 0073 | none | none; **lg5** | 50 versions |
| .NET install script: new download after 24 h | `toolcache/dotnet.go` | wall minus file time | file from the future: not refreshed until then | by reading |
| tool identity in `task_cache`: path, size, time | `cli/taskcache.go` | equality of file times | none; **lg4** | state |
| remote refs: asked at each run, saved ref only offline, any age | `remote/remote.go` | none | none | by reading |
| slots in `<tmp>/lci-slots`: not removed by lci (ADR 0122), at most 64 `lci-temp-*` | `executor/slot.go` | none | only the cleaner of the system | tmpfiles |
| locks | flock | none | the cleaner skips a held lock file (systemd 255), also 40 days old | tmpfiles |
| timeouts, polls, grace periods, `--memory-headroom` wait | several | monotonic | none; stops while the machine sleeps | by reading |
| watch: compares stamps for equality | `fswatch/watcher.go` | monotonic, file stamps | none | by reading; 49 edits run right |
| `stable N months ago` of rust-toolchain | `shims/rust.go` | wall | as on GitHub | by reading |

## Numbers

Three runs each, minimum/median/maximum where three numbers are given, else the median; load 4 to 7 (logs: 11 to 15). Memory is the largest resident size.

| case | fresh | large | result |
|---|---|---|---|
| 3,000 run folders, 6,000 records, 6,000 cache entries: `run` | 0.49 s | 0.55 s (first one 2.88 s, it prunes) | 20 folders left |
| the same: `run --no-cache` | 0.57 s | 0.76 s | right |
| the same: `status` / `trace` / `plan` / `doctor` / `cache info` | 0.04 / 0.02 / 0.47 / 0.11 / 0.02 s | 0.06 / 0.04 / 0.51 / 0.12 / 0.10 s | right; memory 21 to 27 MB |
| 500 branches: `run --no-cache`, also `--isolate` | 0.49, 0.50 s | 0.57, 0.58 s | right |
| 60,000 files: `run --no-cache` / `--isolate` / cached | not measured | 2.39 / 3.61 / 0.60 s, 30 to 65 MB | right |
| matrix of 100 / 256 / 300 legs | - | 0.75 / 0.58 / 0.42 s | 300 fails, as over the limit of 256 |
| 100 dead slots: `run --isolate` | 0.43 s | 0.39 s | not looked at, not removed |
| 50 tool versions: `tools list` / `cache info` | not measured | 1.05 / 1.02 s | `node-version: 20` takes 20.49.0, the newest |
| log 200 MB: `run` / `logs` / `logs --tail 0` | - | 3.7 s, 247 to 317 MB / 16 MB / 899 to 1107 MB | **lg7** |
| log 800 MB: `run` / `logs --tail 0` | - | 20.7 s, 309 MB / 3620 MB | `run` does not grow further |
| `watch`, 49 edits | 21 MB, 8 open files | 23 MB, 8 open files | each result right |

The 20 run folders have no limit by size: twenty runs with a 200 MB log keep 4 GB (computed).

## What matched

- Clock steps of -1 h, +1 h, -1 y, +1 y, 1970, 2046 between runs (patch): exit codes, cache hits and the newest run are right.
- Restore keys with near-equal keys (fixture `lg-cache-order`, 13 saves, 14 requests, two jobs, https://github.com/sankalphs/lci-difftest/actions/runs/51532969023): exact match, prefix match, newest first, letter case: all as on GitHub. The task named 200 entries; 13 were used.
- 13 values of TZ (summer time, half-hour zones, unset, empty, wrong name), default and `--hosted`: run ids, `status` and the event time are the same. TZ reaches the steps; that is known (#1141).
- Commit dates with offsets +05:45 and -03:30, 1970 and 2040: runs are green; the event has the committer date with its offset. Not compared with GitHub for these offsets.
- `systemd-tmpfiles` over old slots, and each single file or empty folder of a slot deleted (fetch-depth 1 and 0, about 55 each): the next run is right.
- A run that works while 22 others end keeps its folder when it is younger than 24 h.

## Not verified

- An expired entry of the persistent actions cache (unused for 400 days) is still restored, because lci evicts only at a save. GitHub documents 7 days. The caches API is refused by the proxy, and an entry of that age cannot be made on GitHub, so this is not an issue.
- Real clock changes, real sleep, real weeks: all by file times or the patch.
- `lci cache clean` and `lci tools remove` were not run (forbidden), so what they remove is not known from a test.
- cargo, tsc, gradle and make in a slot after weeks: not run here; #966, #1230 and #1265 are in that area. Certificates and lock files with dates: not tested.
- Date-based cache keys and leg cache against "today": ADR 0037 says that the key does not see the time; not reported.
- Two repositories that prune the shared npm snapshots at the same moment: by reading only.
- lg2 with `lci watch`: not run.

## Filing (orchestrator)
- #1413-#1420 (lg1 #1413, lg2 #1414, lg3 #1415, lg4 #1416, lg5 #1417, lg6 #1418, lg7 #1419, lg8 #1420). Comment #1131. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones; lg1 also with --strict, lg3 (cache) and lg4 also with --isolate, lg3 (cache) also without the future run folder (right: exit 1).
