# MK: bugs that show only sometimes or only on some machines

lci main e0abca6 against GitHub `ubuntu-latest` (Linux only), also 5b2d0a9. 2026-12-24, 01:51 to 03:02 UTC. Fixtures `fixtures/mk-*`, issue texts `findings/issues-mk.json`, comments `findings/mk_c1230.md`, `findings/mk_c1098.md`. Helper: `findings/mk_rerun.py` (reruns of own GitHub runs, tables per attempt).

The findings are in the order of their weight. Titles and full texts are the same as in `issues-mk.json`.

## mk1: A job without the needed `needs:` finds the artifact or cache of an earlier job, because legs run one after the other: green in lci in every mode, fails on GitHub, no gap or warning (false green)

Minimal workflow (fixture `mk-min-order`):

```yaml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - run: sleep 20 && mkdir -p dist && echo 1.4.0 > dist/app       # stands for a build
      - uses: actions/upload-artifact@v5
        with: { name: dist, path: dist }
      - uses: actions/cache/save@v4
        with: { path: dist, key: 'mk-min-order-${{ github.sha }}' }
  test:                                  # planted bug: `needs: build` is missing
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/download-artifact@v5
        with: { name: dist, path: dist }
      - run: grep 1.4 dist/app
```

Second file, `e2e.yml`:

```yaml
name: e2e
on: push
jobs:
  e2e:                                   # planted bug: nothing makes this workflow wait for ci.yml
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/cache/restore@v4
        with: { path: dist, key: 'mk-min-order-${{ github.sha }}', fail-on-cache-miss: true }
      - run: grep 1.4 dist/app
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51495023365 (`ci`) and https://github.com/sankalphs/lci-difftest/actions/runs/51495023368 (`e2e`). The jobs start together. `test` fails (the artifact is not there yet), `e2e` fails (cache miss with `fail-on-cache-miss`).

**Actual (lci):** exit 0, `ok: true`, all three jobs `success`, `gaps` and `warnings` empty. Same in default mode, with `--isolate`, with `--hosted` and with `--hosted --require-parity`. With `--parallel 3` `test` and `e2e` fail as on GitHub in default mode and with `--hosted`. With `--isolate --parallel 3` only `e2e` fails: jobs that use artifacts run one after the other there (ADR 0195), so `test` waits for `build` and still passes.

A bigger fixture (`mk-order`, https://github.com/sankalphs/lci-difftest/actions/runs/51486775181) has two more forms:

- `actions/cache/restore` without `fail-on-cache-miss` and then a step that needs `cache-hit`: GitHub fails, lci passes.
- `download-artifact` with `pattern:` in a gate job that counts the reports: GitHub finds 0 files and fails, lci finds 3 and passes. `lci status` then says that the commit is ready to post.

**Design:** ADR 0035 sets `--parallel 1` and plan order as the default, so that a run gives the same order every time. This is not a request to change that, but to name the case. lci already does so for one relative of it: a job-level `concurrency` group gets the gap `unsupported:concurrency-parallel-1` when two legs share a group and "no `needs:` orders them" (`internal/runner/concurrency.go`, `serialGroups.note` and `needs`).

**Idea:** the artifact and cache shims know which job made the entry that they give. When that job is in the same run and is not above the reading job in `needs:` (or is in another workflow), add a gap or a warning such as "`test` downloads `dist` of `build`, but does not need `build`; on GitHub they start at the same time".

**Likely cause:** not a wrong step, but a missing check: `internal/shims/artifact_shims.go:downloadArtifact` and the restore in `internal/shims/cache.go` do not compare the maker of the entry with the `needs:` of the job.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-min-order   # pushes fx/mk-min-order, runs lci, compares
# or by hand
git clone -q -b fx/mk-min-order https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-order
lci run --json --isolate --no-cache                # exit 0
lci run --json --no-cache --parallel 3             # exit 1, as GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (`--isolate`), so this is not "(main only)".

## mk10: (main only) `lci run --failed`: actions/cache entries of the first attempt are lost, also those of a kept (passed) matrix leg; a later job that restores them fails, GitHub keeps them (false red)

Minimal workflow (fixture `mk-min-keepcache`):

```yaml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy: { fail-fast: false, matrix: { part: [core, flaky] } }
    steps:
      - run: mkdir -p lib && echo ${{ matrix.part }} > lib/name
      - uses: actions/cache/save@v4
        with: { path: lib, key: 'mk-keepcache-${{ matrix.part }}-${{ github.run_id }}' }
      - run: '[ ${{ matrix.part }} = core ] || [ "$GITHUB_RUN_ATTEMPT" -ge 2 ]'       # fails in the first attempt
  link:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/cache/restore@v4
        with: { path: lib, key: 'mk-keepcache-core-${{ github.run_id }}', fail-on-cache-miss: true }
      - run: echo "DIFF::lib=$(cat lib/name)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51494053604. Attempt 1: `build (flaky)` fails, `link` is skipped. Attempt 2 ("re-run failed jobs"): `build (core)` keeps its result, `build (flaky)` passes, and `link` restores the entry that `build (core)` saved in attempt 1: success.

**Actual (lci):** `lci run`, then `lci run --rerun last --failed`: `build (core)` is `success:cached`, `build (flaky)` passes, and `link` fails:

```text
cache: no cache for key mk-keepcache-core-... 
##[error]failed to restore cache entry: no cache for key mk-keepcache-core-... or the restore keys
```

Same in default mode, with `--isolate` and with `--hosted`. With `--actions-cache persist` in both runs it passes. A third attempt has the same problem.

The other direction exists too: a job that saves its state when it fails and goes on from it in the next attempt gets `cache-hit: true` on GitHub in attempt 2 and no hit in lci (job `resume` of `mk-rerun2`, https://github.com/sankalphs/lci-difftest/actions/runs/51493470314).

"Re-run all jobs" (`lci run --rerun last`) has the same difference, there also as a false green and in 5b2d0a9 too: job `state` of `mk-rerunall` (https://github.com/sankalphs/lci-difftest/actions/runs/51496125818) saves under a key with `github.run_id` and does not expect old state. GitHub attempt 2: `cache-hit: true`, failure. lci: no hit, success; with `--actions-cache persist` it fails as on GitHub.

**Design:** #684 fixed the same thing for artifacts: `run --failed` now copies the artifacts of the run that it reruns. ADR 0095 keeps cache entries for one run only (`--actions-cache run`), but a rerun is the same run on GitHub, with the same `run_id`.

**Likely cause:** `internal/cli/cmd_run.go` calls `shims.SeedArtifacts(b.priorArtifacts, ...)` for the artifacts, and nothing like it for the actions/cache store of the earlier run. It came with the kept legs (`keptLegs`, #417): 5b2d0a9 runs `build (core)` again, so the entry is there.

**Repro**

```sh
git clone -q -b fx/mk-min-keepcache https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-keepcache
lci run --json --isolate                          # exit 1, build (flaky) fails as planned
lci run --json --isolate --rerun last --failed    # link fails; GitHub: success
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). "(main only)": with 5b2d0a9 `link` passes in all three modes, as on GitHub.

## mk3: Two jobs or legs that upload the same artifact name: GitHub gives one of them by chance, also an older one; lci always gives the newest and says nothing (false green)

Minimal workflow (fixture `mk-min-samename`):

```yaml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy: { matrix: { arch: [x64, arm64], lib: [a, b, c, d, e, f] } }
    steps:
      - run: echo "${{ matrix.arch }}" > app.txt
      - uses: actions/upload-artifact@v5
        with: { name: 'app-${{ matrix.lib }}', path: app.txt }     # planted bug: matrix.arch is not in the name
  package-arm64:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/download-artifact@v5
        with: { path: in }
      - run: |
          for l in a b c d e f; do echo "DIFF::$l=$(cat in/app-$l/app.txt)"; done
          ! grep -L arm64 in/*/app.txt | grep .
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51489157441. `package-arm64` gets a mix, and another mix in each attempt:

| attempt | from x64 (wrong) | from arm64 |
|---|---|---|
| 1 | a, c, d, e, f | b |
| 2 | a, b, d, e | c, f |

The job fails in both attempts.

**Actual (lci):** all six are `arm64` in every run (default, `--isolate`, `--hosted`), exit 0, no warning, no gap.

The order of the uploads does not help on GitHub: in `mk-twins` (https://github.com/sankalphs/lci-difftest/actions/runs/51488937047) the second job starts after the first one ended (`needs:`), and still some of the names come back with the older content (attempt 1: 4 of them, attempt 2: 2).

The same with `merge-multiple: true` and equal file names in differently named artifacts, the usual form for coverage reports of shards (fixture `mk-min-mergefiles`, https://github.com/sankalphs/lci-difftest/actions/runs/51493775046): GitHub keeps the file of shard 3, 3 and 1 in three downloads of one job, lci always that of the last shard. With files of 3 MB the result on GitHub was once a file with the bytes of two artifacts (`mk-merge`, https://github.com/sankalphs/lci-difftest/actions/runs/51493555893). lci is always green there, also 5b2d0a9.

**Design:** ADR 0042 knows it: "GitHub keeps both artifacts and a download gets one of them; lci keeps the newest" (#85). A fixed choice is fine for a local run; the request is a sign. lci has all it needs: a second upload of a name by another job or leg, and two artifacts that write the same path in one `merge-multiple` download. A warning or a gap ("artifact `app-a` was uploaded by 2 legs; on GitHub a download gets one of them by chance") would keep such a run from looking complete.

**Likely cause:** `internal/shims/artifact_shims.go` (upload: a name of another job is replaced without a message; `downloadArtifact`: merged files are overwritten without a message).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-min-samename   # pushes fx/mk-min-samename, runs lci, compares
# or by hand
git clone -q -b fx/mk-min-samename https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-samename
lci run --json --isolate --no-cache     # exit 0, all arm64
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). For `mk-min-samename` 5b2d0a9 stops at the second upload with the error of #85: red for another reason, not the GitHub behaviour either, so this is not "(main only)".

## mk4: Matrix legs run one after the other, so the leg that wins a race is always the same: a job output that two legs set, or a cache key that two legs save, has another value on GitHub (false green, no warning)

Minimal workflow (fixture `mk-min-raceout`; the sleeps stand for a slow and a fast build):

```yaml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy:
      matrix: { include: [{ arch: amd64, secs: 40 }, { arch: arm64, secs: 1 }] }    # the times stand for a slow and a fast build
    outputs: { image: '${{ steps.b.outputs.image }}' }                 # planted bug: one output for two legs
    steps:
      - id: b
        run: |
          sleep ${{ matrix.secs }}; mkdir -p built; echo ${{ matrix.arch }} > built/arch
          echo "image=app-${{ matrix.arch }}" >> "$GITHUB_OUTPUT"
      - uses: actions/cache/save@v4
        with: { path: built, key: 'mk-min-raceout-${{ github.run_id }}' }    # planted bug: matrix.arch is not in the key
  deploy-arm64:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - run: echo "DIFF::image=${{ needs.build.outputs.image }}"; [ '${{ needs.build.outputs.image }}' = app-arm64 ]
  test-amd64:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/cache/restore@v4
        with: { path: built, key: 'mk-min-raceout-${{ github.run_id }}' }
      - run: echo "DIFF::cached=$(cat built/arch)"; grep amd64 built/arch
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492245447

| job | GitHub | lci |
|---|---|---|
| `deploy-arm64` | `image=app-amd64` (the slow leg ends last): failure | `image=app-arm64` (the last leg in matrix order): **success** |
| `test-amd64` | `cached=arm64` (the fast leg saves first, the other save is refused): failure | `cached=amd64` (the first leg in matrix order): **success** |

**Actual (lci):** exit 0, `warnings` and `gaps` empty, in default mode, with `--isolate` and with `--hosted`. The log of the second leg has only the plain line `cache: not saved: key ... exists, or no files match path`. With `--isolate --parallel 4` lci gives the GitHub result and both jobs fail.

**Design:** ADR 0035: one leg at a time in plan order is the default, on purpose. The request is a sign, as for a shared `concurrency` group (`unsupported:concurrency-parallel-1`). lci sees that two legs of one job set an output to different non-empty values, and that a leg could not save a key that another leg of the same run saved. It could also use the measured seconds of the legs to say who would have won.

**Likely cause:** `internal/runner/runner.go` (the outputs of the legs are merged in the order in which they end, `jr.Outputs[k] = v`, without a look at an earlier different value) and `internal/shims/cache.go` (the "not saved" line).

Related: #1131 (the leg cache changes this winner in the second run), #1221 (outputs of a matrix call).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-min-raceout   # pushes fx/mk-min-raceout, runs lci, compares
# or by hand
git clone -q -b fx/mk-min-raceout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-raceout
lci run --json --isolate --no-cache                 # exit 0
lci run --json --isolate --no-cache --parallel 4    # exit 1, as GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (`--isolate`), so this is not "(main only)".

## mk6: `lci run --rerun last` ("re-run all jobs") runs nothing for a job whose script or local composite action reads GITHUB_RUN_ATTEMPT: `success:cached`, while GitHub runs it again and it fails (false green)

Minimal workflow (fixture `mk-hidden`): a randomized test with a seed from the run, so that a re-run tries another seed.

```yaml
name: ci
on: push
jobs:
  unit:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: python3 test_sortlib.py
  smoke:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - uses: ./.github/actions/smoke
  named:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    env: { SEED: '${{ github.run_attempt }}' }
    steps:
      - uses: actions/checkout@v5
      - run: python3 test_sortlib.py
```

```python
# A randomized test. The seed comes from the run, so a failure can be repeated.
import os, random
from sortlib import median

seed = 1 + int(os.environ.get("GITHUB_RUN_ATTEMPT", "1"))
print("DIFF::seed=%d" % seed)
random.seed(seed)
xs = random.sample(range(9), 3)
assert median(xs) == sorted(xs)[1], (seed, xs)
```

`.github/actions/smoke` is a composite action with `env: { ATTEMPT: '${{ github.run_attempt }}' }` that runs the same test.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51488445493. Attempt 1: all three jobs pass. Attempt 2 ("re-run all jobs"): `unit`, `smoke` and `named` run with the next seed and all three fail.

**Actual (lci):** `lci run`, then `lci run --rerun last`: `unit` and `smoke` are `success:cached` and run no step, only `named` runs and fails. A repository with only the first two jobs stays green in each re-run. `lci run --rerun last --no-cache` gives the GitHub result.

**Design:** ADR 0108: a job that names the attempt or the run number in the workflow has it in its cache key, "other jobs keep the key", and "a local composite action that reads it is not seen by the scan". For a plain `lci run` of the same tree that is a fair trade. But `--rerun last` asks for a new attempt of the run, and the usual reason for it is to see if a test is flaky. A cached result cannot answer that.

**Idea:** let `--rerun` without `--failed` skip the leg cache (as "re-run all jobs"), or put the attempt in the key of every job then. Smaller: also scan local composite actions, and say in the output that nothing ran.

**Likely cause:** `internal/runner/cache.go:readsRunMeta` / `jobReads` (looks at the job of the workflow file only), used for the key without a look at the rerun flag.

Related: #188, #734.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-hidden   # pushes fx/mk-hidden, runs lci, compares
# or by hand
git clone -q -b fx/mk-hidden https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-hidden
lci run --json --isolate                              # exit 0
lci run --json --isolate --rerun last                 # unit, smoke: success:cached
lci run --json --isolate --rerun last --no-cache      # all three fail, as GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## mk5: `lci run --rerun last --failed` runs a passed needed job again and gives its new output and artifact to the failed job; GitHub keeps those of the first attempt (a failed test turns green)

Minimal workflow (fixture `mk-min-keepjob`):

```yaml
name: ci
on: push
jobs:
  data:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    outputs: { seed: '${{ steps.s.outputs.seed }}' }
    steps:
      - id: s
        run: |
          seed=$((41 + GITHUB_RUN_ATTEMPT))          # stands for $RANDOM: another seed each time that the job runs
          echo "seed=$seed" >> "$GITHUB_OUTPUT"; echo "$seed" > data.txt
      - uses: actions/upload-artifact@v5
        with: { name: data, path: data.txt }
  test:
    needs: data
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/download-artifact@v5
        with: { name: data, path: in }
      - run: |
          echo "DIFF::seed=${{ needs.data.outputs.seed }} $(cat in/data.txt)"
          [ '${{ needs.data.outputs.seed }}' != 42 ]     # planted bug: the code fails for seed 42
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51488942825. "Re-run failed jobs" runs only `test`. `data` keeps its result, output and artifact of attempt 1, so `test` sees seed 42 again and fails again: `DIFF::seed=42 42`.

**Actual (lci):** `lci run`, then `lci run --rerun last --failed`: `data` runs again as attempt 2, `test` gets `seed=43 43` and passes. Exit 0, `ok: true`. Same in default mode and with `--isolate`.

More forms, from `mk-rerun` (https://github.com/sankalphs/lci-difftest/actions/runs/51488185983) and `mk-rerun2` (https://github.com/sankalphs/lci-difftest/actions/runs/51493470314), attempt 2:

| case | GitHub | lci |
|---|---|---|
| a needed job with `if: github.run_attempt == 2`, skipped in attempt 1 | stays skipped | runs |
| output of a needed called workflow (`needs.call.outputs.*`) | of attempt 1 | of attempt 2 |
| job `a` of a called workflow whose job `b` failed | kept (`ay1`) | runs again (`ay2`) |

It happens when the leg cache cannot give the job: it uploads an artifact or saves a cache, reads the run number, attempt or id, or the tree is dirty.

**Design:** ADR 0097 says that `--failed` runs the failed jobs "and the jobs they need". Since then `--failed` has moved to the GitHub rule for matrix legs (#417) and for artifacts (#684, ADR 0141), so the data to keep a whole passed job (result, outputs, artifacts) is there. When the tree changed since the run, running the needed jobs again is right for a fix loop; for the same commit GitHub's rule is the useful one, as a flaky failure stays repeatable.

**Likely cause:** `internal/cli/cmd_run.go:keptLegs` keeps legs only of a job that runs again itself and has more than one leg (`!again[j.Key] || len(j.Legs) < 2`); a passed needed job is not kept.

**Repro**

```sh
git clone -q -b fx/mk-min-keepjob https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-keepjob
lci run --json --isolate                          # exit 1, seed=42 42
lci run --json --isolate --rerun last --failed    # exit 0, seed=43 43; GitHub: failure, seed=42 42
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## mk7: (Linux) Named shared memory (`/dev/shm`) and System V IPC of a job stay for the next job and the next run, also with --isolate and --hosted: a job that never makes its segment passes (false green)

Minimal workflow (fixture `mk-names`):

```yaml
name: ci
on: push
jobs:
  init:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: python3 shm.py init
      - run: python3 shm.py read
      - run: ipcmk -M 4096 -S 1 && ipcs -m | grep -c 4096 | sed 's/^/DIFF::sysv=/'
  read:                               # planted bug: the job never runs `init`
    needs: init
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::sysv=$(ipcs -m | grep -c 4096)"
      - run: python3 shm.py read
```

```python
# The two sides of a program that talks through named shared memory.
import sys
from multiprocessing import shared_memory, resource_tracker
if sys.argv[1] == "init":
    m = shared_memory.SharedMemory("mk_names_cfg", create=True, size=16)
    resource_tracker.unregister(m._name, "shared_memory"); m.buf[:2] = b"v1"
else:
    m = shared_memory.SharedMemory("mk_names_cfg")
    resource_tracker.unregister(m._name, "shared_memory"); print("DIFF::shm=%s" % bytes(m.buf[:2]).decode())
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51491937352. `init` passes. `read` is on a new machine: `DIFF::sysv=0`, then `FileNotFoundError` for `/mk_names_cfg`, failure.

**Actual (lci):** `read` finds both segments (`sysv=1`, `shm=v1`) and passes: exit 0, no warning. Same in default mode, with `--isolate` and with `--hosted`. The segments are still there after the run, so they take memory until the next boot, and the second run fails in `init` with `FileExistsError: '/mk_names_cfg'`.

**Design:** ADR 0030 gives each leg its own temp folder and names "a literal `/tmp` path" as what stays shared (#429). `/dev/shm` and System V segments, semaphores and queues are not named there or in the README.

**Idea:** list `/dev/shm` and `/proc/sysvipc/*` before and after a leg, warn about new entries of the user (as for ignored files that jobs leave in the shared workspace), and name the limit in the docs. An own IPC namespace per leg would need user namespaces, which Ubuntu 24.04 restricts.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-names   # pushes fx/mk-names, runs lci, compares
# or by hand
git clone -q -b fx/mk-names https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-names
lci run --json --isolate --no-cache     # exit 0; GitHub: `read` fails
rm /dev/shm/mk_names_cfg; ipcs -m       # then `ipcrm -m <id>` for the segment of 4096 bytes
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (`--isolate`), so this is not "(main only)".

## mk2: (Linux) A server on a fixed port fails with "Address already in use" in the second matrix leg or in a second `lci run` within 60 seconds: the port is in TIME_WAIT from the leg before (false red that comes and goes)

Minimal workflow (fixture `mk-min-timewait`):

```yaml
name: ci
on: push
jobs:
  smoke:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy: { fail-fast: false, matrix: { part: [1, 2] } }
    steps:
      - uses: actions/checkout@v5
      - run: |
          python3 app.py &
          python3 check.py
```

```python
# app.py
import socketserver

class Hello(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"hello\n")          # then the server closes the connection

with socketserver.TCPServer(("127.0.0.1", 9471), Hello) as s:      # Python does not set SO_REUSEADDR here
    s.serve_forever()
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492257962, both legs pass (each has its own machine).

**Actual (lci):** `smoke (1)` passes, `smoke (2)` fails: `OSError: [Errno 98] Address already in use`. Same in default mode and with `--isolate`. The server of leg 1 is gone, but the closed connection keeps the port for 60 seconds (TIME_WAIT), and a server without `SO_REUSEADDR` (Python `socketserver.TCPServer`, and others that do not set the option) cannot bind. A minute later the same command starts well again. A second run directly after the first one fails in both legs. With three legs (`mk-port`, https://github.com/sankalphs/lci-difftest/actions/runs/51486782238) legs 2 and 3 fail. When the client closes first the port is free, so in one of three repeats of `mk-port` everything passed: the failure comes and goes.

**Design:** jobs share the network of the machine (ADR 0030). #1097 asks for a message when a port is in use by a running process; here nobody listens, so a check for listeners finds nothing, and the text of the error sends the user to look for a process that does not exist.

**Idea:** when a step fails and its log has `EADDRINUSE` / `Address already in use`, look in `/proc/net/tcp` for TIME_WAIT entries of ports that a leg before used, and add a hint ("port 9471 is in TIME_WAIT from an earlier job; on GitHub each job has its own machine; wait 60 s or set SO_REUSEADDR"). Or name it under "Known limits".

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-min-timewait   # pushes fx/mk-min-timewait, runs lci, compares
# or by hand
git clone -q -b fx/mk-min-timewait https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-timewait
lci run --json --isolate --no-cache     # smoke (2) fails; GitHub: success
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## mk11: (enhancement, Linux) lci run by root (dev container, cloud VM): permission tests are skipped, ports below 1024 and writes to /etc work; on GitHub steps run as a normal user and fail (false green). `lci doctor`, --hosted and `gaps` say nothing

Minimal workflow (fixture `mk-min-root`):

```yaml
name: ci
on: push
jobs:
  unit:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: python3 -m unittest -v test_store.py
  port:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - run: python3 -c "import socket; socket.create_server(('127.0.0.1', 81)); print('DIFF::port=ok')"   # planted bug: a port below 1024 needs root
  config:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - run: test -w /etc && echo DIFF::etc=writable              # stands for `cp app.conf /etc/` without sudo
```

```python
# test_store.py
import os, tempfile, unittest
from store import load

class Load(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(load("no-such-file"), "")

    @unittest.skipIf(os.geteuid() == 0, "root can read every file")
    def test_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "f"); open(f, "w").close(); os.chmod(f, 0)
            self.assertEqual(load(f), "")
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51494304923, all three jobs fail. Steps run as the user `runner`: the unreadable file raises `PermissionError`, port 81 is refused, `/etc` is not writable.

**Actual (lci, run by root):** all three jobs pass, exit 0, `gaps` and `warnings` empty, also with `--hosted`. `unit` skips the test (`root can read every file`); without the `skipIf` an unreadable file is simply read. `lci doctor` has no line about the user.

lci run by a normal user should behave as GitHub here (not tested on this machine).

**Design:** lci runs steps as the user who calls it, which is right. But root is the default user in many dev containers and cloud machines, where agents run lci, and lci can see it with `os.Geteuid() == 0`. `internal/shims/restore_other.go` already looks at it.

**Idea:** a warning in `lci run` and a check in `lci doctor` ("lci runs as root; on GitHub steps run as a normal user, so permission errors do not show"), and a gap with `--hosted`, which promises the state of the hosted runner. Job containers need another rule: their steps run as root on GitHub too.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-min-root   # pushes fx/mk-min-root, runs lci, compares
# or by hand
git clone -q -b fx/mk-min-root https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-root
lci run --json --hosted --no-cache     # as root: exit 0; GitHub: 3 failures
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (`--hosted`), so this is not "(main only)".

## mk8: (enhancement, low) `runs-on: ubuntu-slim` has 1 CPU on GitHub; lci gives the steps all CPUs of the machine, also with --hosted: a deadlock or timeout with one worker does not show (false green)

Minimal workflow (fixture `mk-min-slim`):

```yaml
name: ci
on: push
jobs:
  slim:
    runs-on: ubuntu-slim
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::nproc=$(nproc)"
      - run: python3 pool.py
```

```python
# planted bug: a task waits for a task of the same pool; with one worker it never ends
import os, sys, faulthandler
from concurrent.futures import ThreadPoolExecutor
faulthandler.dump_traceback_later(10, exit=True)
n = len(os.sched_getaffinity(0)); print("DIFF::cpus=%d" % n, flush=True)
with ThreadPoolExecutor(n) as p:
    print(p.submit(lambda: p.submit(lambda: "DIFF::pool=done").result()).result())
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492263304, `DIFF::cpus=1`, the pool waits for itself and the job fails.

**Actual (lci):** `cpus=4` on a machine with 4 CPUs, `pool=done`, exit 0, no gap, also with `--hosted`.

**Design:** the CPU count of the machine is a plain difference for `ubuntu-latest`. For `ubuntu-slim` it is a documented property of the label, like the limit of 15 minutes (#989) and the missing docker daemon (#1181). `internal/planner/os.go` treats the label as `ubuntu-latest`.

**Idea:** with the label `ubuntu-slim` run the steps with one CPU (`sched_setaffinity`, which needs no rights; `nproc` and most runtimes follow it), or add a gap or note that names the three differences together.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mk-min-slim   # pushes fx/mk-min-slim, runs lci, compares
# or by hand
git clone -q -b fx/mk-min-slim https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-slim
lci run --json --hosted --no-cache     # exit 0; GitHub: failure
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (`--hosted`), so this is not "(main only)".

## mk9: (low, Linux) Default mode on a machine whose /tmp is a tmpfs (Fedora, Arch, Debian 13): moving a file from RUNNER_TEMP to the workspace fails with "Invalid cross-device link"; on GitHub both are on one disk (false red)

Minimal workflow (fixture `mk-min-rename`):

```yaml
name: ci
on: push
jobs:
  export:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: python3 export.py
```

```python
# Writes the report to the temp folder and then moves it into place.
import os
tmp = os.path.join(os.environ["RUNNER_TEMP"], "report.json")
open(tmp, "w").write("{}")
os.rename(tmp, "report.json")
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492251671, success. `/home/runner/work/_temp` and the workspace are on the same file system.

**Actual (lci):** with a temp folder on a tmpfs:

| mode | result |
|---|---|
| default | **failure**: `OSError: [Errno 18] Invalid cross-device link` |
| `--isolate`, `--hosted` | success (the workspace is in the temp folder too) |

In the isolated modes the other direction breaks: a rename between the workspace and the home folder works on GitHub and fails there (`home` in `mk-machine`, https://github.com/sankalphs/lci-difftest/actions/runs/51488668558). Tested on Ubuntu 24.04 with a tmpfs mounted over the temp folder in an own mount namespace, not on one of the named distributions.

`os.rename`, `fs.renameSync`, Go `os.Rename` and Rust `fs::rename` all fail across devices; `mv` copies.

**Design:** ADR 0030 puts `RUNNER_TEMP` in the temp folder of the OS. The README does not say that it can be another device.

**Idea:** a hint when a step fails with `EXDEV` / `Invalid cross-device link` in its log, or a sentence under "Known limits" with the way out (`TMPDIR=<folder on the same disk> lci run`).

**Likely cause:** `internal/executor/local.go` (`os.MkdirTemp(tempBase, ...)`, base from the OS temp folder).

**Repro**

```sh
git clone -q -b fx/mk-min-rename https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mk-min-rename
export TMPDIR=$PWD/../t; mkdir -p "$TMPDIR"
# as root, in an own mount namespace, so nothing on the machine changes:
unshare -m sh -c 'mount --make-rprivate / && mount -t tmpfs tmpfs "$TMPDIR" && lci run --json --no-cache'     # exit 1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Comment candidates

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
| `mk-order` | missing needs:, artifact, cache, cache-hit, pattern gate | mk1 | https://github.com/sankalphs/lci-difftest/actions/runs/51486775181 |
| `mk-min-order` | minimal, two workflows | mk1 | https://github.com/sankalphs/lci-difftest/actions/runs/51495023365 https://github.com/sankalphs/lci-difftest/actions/runs/51495023368 |
| `mk-port` | server on a fixed port in 3 legs | mk2 | https://github.com/sankalphs/lci-difftest/actions/runs/51486782238 |
| `mk-min-timewait` | minimal | mk2 | https://github.com/sankalphs/lci-difftest/actions/runs/51492257962 |
| `mk-twins` | same artifact name, uploads in sequence | mk3 | https://github.com/sankalphs/lci-difftest/actions/runs/51488937047 |
| `mk-min-samename` | same artifact name from two legs | mk3 | https://github.com/sankalphs/lci-difftest/actions/runs/51489157441 |
| `mk-merge` | merge-multiple with 3 MB files | mk3 | https://github.com/sankalphs/lci-difftest/actions/runs/51493555893 |
| `mk-min-mergefiles` | merge-multiple of shard reports | mk3 | https://github.com/sankalphs/lci-difftest/actions/runs/51493775046 |
| `mk-overwrite` | overwrite: true in 8 legs | chance (see above) | https://github.com/sankalphs/lci-difftest/actions/runs/51494041402 |
| `mk-legout` | matrix output of legs with different times | mk4 | https://github.com/sankalphs/lci-difftest/actions/runs/51488662657 |
| `mk-min-raceout` | output and cache key race | mk4 | https://github.com/sankalphs/lci-difftest/actions/runs/51492245447 |
| `mk-rerun` | re-run failed jobs, 3 attempts | mk5, else equal | https://github.com/sankalphs/lci-difftest/actions/runs/51488185983 |
| `mk-min-keepjob` | minimal | mk5 | https://github.com/sankalphs/lci-difftest/actions/runs/51488942825 |
| `mk-rerun2` | caches, calls, state over 3 attempts | mk10, mk5 | https://github.com/sankalphs/lci-difftest/actions/runs/51493470314 |
| `mk-min-keepif` | needed job with if: run_attempt == 1 | equal end result | https://github.com/sankalphs/lci-difftest/actions/runs/51495018245 |
| `mk-min-keepcache` | minimal | mk10 | https://github.com/sankalphs/lci-difftest/actions/runs/51493782424 https://github.com/sankalphs/lci-difftest/actions/runs/51494053604 |
| `mk-rerunall` | re-run all jobs, artifacts and caches | mk10, else equal | https://github.com/sankalphs/lci-difftest/actions/runs/51496125818 |
| `mk-hidden` | seed from the attempt in a script or composite action | mk6 | https://github.com/sankalphs/lci-difftest/actions/runs/51488445493 |
| `mk-names` | /dev/shm and System V segment | mk7 | https://github.com/sankalphs/lci-difftest/actions/runs/51491937352 |
| `mk-machine` | pool, rename, 5000 files, ubuntu-slim | mk8, mk9, else equal | https://github.com/sankalphs/lci-difftest/actions/runs/51488668558 |
| `mk-min-slim` | minimal | mk8 | https://github.com/sankalphs/lci-difftest/actions/runs/51492263304 |
| `mk-min-rename` | minimal | mk9 | https://github.com/sankalphs/lci-difftest/actions/runs/51492251671 |
| `mk-min-root` | permission test, port 81, /etc | mk11 | https://github.com/sankalphs/lci-difftest/actions/runs/51494304923 |
| `mk-min-workers` | one worker per CPU | equal | https://github.com/sankalphs/lci-difftest/actions/runs/51494048087 |
| `mk-probe` | about 45 machine values | equal but container values | https://github.com/sankalphs/lci-difftest/actions/runs/51494585882 |
| `mk-retry` | 17 retry patterns | equal but mk4 | https://github.com/sankalphs/lci-difftest/actions/runs/51489635909 |
| `mk-lastfailed` | retry of the last failed tests | comment on #1230 | https://github.com/sankalphs/lci-difftest/actions/runs/51491179092 |
| `mk-hostseed` | user variables that hide flakes | comment on #1098 | https://github.com/sankalphs/lci-difftest/actions/runs/51494748292 |
| `mk-rand` | seeds, shuffles, fuzz, hash order | equal | https://github.com/sankalphs/lci-difftest/actions/runs/51491778314 |
| `mk-race` | slow server start | equal | https://github.com/sankalphs/lci-difftest/actions/runs/51491931095 |

## Filing (orchestrator)
- #1291-#1301 (mk1 #1291, mk10 #1292, mk3 #1293, mk4 #1294, mk6 #1295, mk5 #1296, mk7 #1297, mk2 #1298, mk11 #1299, mk8 #1300, mk9 #1301). Comments #1098, #1230. All 11 minimal fixtures, mk-hostseed and mk-lastfailed (e0abca6) repeated; e0abca6 and 5b2d0a9 for the rest. Correction to mk1: with --isolate --parallel 3 on e0abca6 only e2e fails (ADR 0195 runs artifact jobs one after the other); default mode and --hosted with --parallel 3 fail both jobs.
