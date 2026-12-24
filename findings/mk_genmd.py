import json,re
I=json.load(open('/home/user/lci-difftest/findings/issues-mk.json'))
o='''# MK: bugs that show only sometimes or only on some machines

lci main e0abca6 against GitHub `ubuntu-latest` (Linux only), also 5b2d0a9. 2026-12-24, 01:51 to 03:02 UTC. Fixtures `fixtures/mk-*`, issue texts `findings/issues-mk.json`, comments `findings/mk_c1230.md`, `findings/mk_c1098.md`. Helper: `findings/mk_rerun.py` (reruns of own GitHub runs, tables per attempt).

The findings are in the order of their weight. Titles and full texts are the same as in `issues-mk.json`.

'''
for i in I: o+=f"## {i['key']}: {i['title']}\n\n"+i['body'].strip()+'\n\n'
o+='''## Comment candidates

- #1230 (`mk_c1230.md`): `pytest --last-failed` and `ctest --rerun-failed` as retry step use the list of an earlier run in shared mode (false green).
- #1098 (`mk_c1098.md`): exported `PYTHONHASHSEED=0` and `GOMAXPROCS=1` hide failures, also with `--hosted`.

## What matched

- **Retry logic** (`mk-retry`, 17 jobs): second step by `outcome` / `conclusion`, `failure()`, loops, errexit, pipes, composite retry, background + `wait`, matrix as repetition, `continue-on-error` per leg, retry job. Only the output of a matrix differs (mk4). `timeout-minutes: 0.1` on a step is no limit on both sides.
- **Chance-dependent tests** (`mk-rand`, about 35 checks): pytest-randomly with 7 seeds, hypothesis (CI profile, falsifying example, database), xdist, hash order, `go test -shuffle` with 7 seeds, go fuzz corpus, jest `--randomize` with 7 seeds, jest refusing a run id as seed. Differences: the run id itself, and `testdata/fuzz` seen by a later job in shared mode (known design).
- **Races in one job** (`mk-race`): servers without a readiness check that need 0, 0.1, 0.3 and 0.6 s.
- **Re-run failed jobs** (`mk-rerun`, `mk-rerun2`): run number and attempt, kept matrix legs and their outputs and artifacts, `continue-on-error`, `if: always()` / `if: failure()` jobs below, fail-fast. A job that failed in attempt 2 and one in attempt 3 work. `mk-min-keepif` (a needed job with `if: github.run_attempt == 1`): `test` is skipped on both sides; only the shown result of the needed job differs (GitHub success, lci skipped).
- **Re-run all jobs** (`mk-rerunall`): artifacts of attempt 1 are gone on both sides, names can be used again. Only actions/cache differs (in mk10).
- **Machine** (`mk-probe`, about 45 values): file system (hard link, symlink, xattr, fifo, sparse, O_TMPFILE, name length, invalid UTF-8, nanoseconds), umask, nice, locale, time zone, tty, stdin, limits, somaxconn, ephemeral ports, ASan/TSan/UBSan exit codes are equal. Different because of this container, not of lci: root, `localhost` without `::1`, no IPv6, no swap, core limit, PID 1, ptrace scope, `max_map_count`, user namespaces, `os.listdir` order.
- `mk-min-workers` (one worker per CPU, tests share a file): equal with 4 CPUs. With lci pinned to 1 CPU it is green, GitHub red: a plain machine difference, not filed.
- `mk-overwrite` (8 legs, `overwrite: true`, one name): GitHub gave leg 7, lci leg 8 (always the last leg); the same class as mk4, not filed alone.
- **Determinism of lci**: 4 runs each of `ni-cf2` and `yb-fuzz1` with `--parallel` 1 and 4 gave no difference; `pn-real1` differs in time stamps, the order of stdout and stderr, a slot log line, and with `--parallel 4` in the output of a matrix (mk4).

## Not verified

- mk3, mk4: which entry or leg wins on GitHub is chance or time; two attempts each for `mk-min-samename` and `mk-twins`, one for the others.
- mk9: tmpfs in an own mount namespace on Ubuntu, not on Fedora, Arch or Debian 13.
- mk11: lci run by a normal user was not tested (this machine has root only).
- mk6: `--hosted` not run. mk2: 5b2d0a9 only in default mode. mk1, mk4 and mk7: 5b2d0a9 only with `--isolate`. mk8 and mk11: 5b2d0a9 only with `--hosted`.
- `nx-gen1` gave no determinism result (time limit). Reruns with `environment:` protection and with `concurrency` were not compared.
- Windows, macOS, WSL: nothing.

## All fixtures

| fixture | what | result | GitHub runs |
|---|---|---|---|
'''
R='https://github.com/sankalphs/lci-difftest/actions/runs/'
T='''mk-order|missing needs:, artifact, cache, cache-hit, pattern gate|mk1|51486775181
mk-min-order|minimal, two workflows|mk1|51495023365 51495023368
mk-port|server on a fixed port in 3 legs|mk2|51486782238
mk-min-timewait|minimal|mk2|51492257962
mk-twins|same artifact name, uploads in sequence|mk3|51488937047
mk-min-samename|same artifact name from two legs|mk3|51489157441
mk-merge|merge-multiple with 3 MB files|mk3|51493555893
mk-min-mergefiles|merge-multiple of shard reports|mk3|51493775046
mk-overwrite|overwrite: true in 8 legs|chance (see above)|51494041402
mk-legout|matrix output of legs with different times|mk4|51488662657
mk-min-raceout|output and cache key race|mk4|51492245447
mk-rerun|re-run failed jobs, 3 attempts|mk5, else equal|51488185983
mk-min-keepjob|minimal|mk5|51488942825
mk-rerun2|caches, calls, state over 3 attempts|mk10, mk5|51493470314
mk-min-keepif|needed job with if: run_attempt == 1|equal end result|51495018245
mk-min-keepcache|minimal|mk10|51493782424 51494053604
mk-rerunall|re-run all jobs, artifacts and caches|mk10, else equal|51496125818
mk-hidden|seed from the attempt in a script or composite action|mk6|51488445493
mk-names|/dev/shm and System V segment|mk7|51491937352
mk-machine|pool, rename, 5000 files, ubuntu-slim|mk8, mk9, else equal|51488668558
mk-min-slim|minimal|mk8|51492263304
mk-min-rename|minimal|mk9|51492251671
mk-min-root|permission test, port 81, /etc|mk11|51494304923
mk-min-workers|one worker per CPU|equal|51494048087
mk-probe|about 45 machine values|equal but container values|51494585882
mk-retry|17 retry patterns|equal but mk4|51489635909
mk-lastfailed|retry of the last failed tests|comment on #1230|51491179092
mk-hostseed|user variables that hide flakes|comment on #1098|51494748292
mk-rand|seeds, shuffles, fuzz, hash order|equal|51491778314
mk-race|slow server start|equal|51491931095'''
for l in T.split('\n'):
    a,b,c,d=l.split('|'); o+=f"| `{a}` | {b} | {c} | {' '.join(R+x for x in d.split())} |\n"
open('/home/user/lci-difftest/findings/mk.md','w').write(o)
