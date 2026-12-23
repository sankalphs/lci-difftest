# NB: fixture codebases with planted bugs, round 5, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Driver: `findings/nb_run.py` (commit A, then commit B twice; `read` reads finished GitHub runs again without a push).
Modes: S shared tree, I `--isolate`, P `--isolate --parallel 4` with leg cache, N and Q are I and P with `LCI_SLOTS=0`.

## nb1: (main only) (Linux) At the end of a leg lci kills the Gradle daemon that the leg started, also while it runs a build of the developer or of a parallel leg: "Gradle build daemon disappeared unexpectedly", exit 1 (false red)

- Key nb1. OS: linux. Main only.
- Duplicate check: none found (issues to #1067, `findings/issues-p*.json`). #73 (closed) asked for the cleanup that causes this. ADR 0030, 0035 and 0068 do not name it.

Minimal workflow (fixture `nb-min-daemon`):

```yaml
on: push
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: gradle -q check          # starts the Gradle daemon
      - run: sleep 8
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sleep 8
      - run: gradle -q slowTest       # 12 s; uses the idle daemon of `lint`
      - if: always()
        run: echo "DIFF::done=$(cat build/done.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51280638330: both jobs pass, `done=yes`. Each job has its own machine, so the orphan cleanup of one job cannot reach the build of another.

**Actual (lci):** all legs, and the developer's own builds, use one Gradle home (`~/.gradle`), so a build joins an idle daemon that another leg started. That daemon carries the `RUNNER_TRACKING_ID` of the first leg. When this leg ends, lci sends `SIGKILL` to the daemon, also while it runs a build for somebody else:

```
* What went wrong:
Gradle build daemon disappeared unexpectedly (it may have been killed or may have crashed)
```

1. **A build of the developer is killed, without `--parallel`:** an `lci run --isolate` starts the daemon in `lint`; the developer runs `gradle slowTest` in another folder with the same Gradle version and JDK; at the end of `lint` that build stops with exit 1. 3 of 3.
2. **`--parallel 2`, with and without `--isolate`:** job `test` fails with exit 1 and `done=` (false red).

The second case depends on timing: the first build must be finished when the second one starts (a busy daemon is not reused), and the first leg must end while the second build runs. With the fixed sleeps above some runs pass, because Gradle then starts a second daemon. With the order forced by marker files (`test` waits for the end of the first build, `lint` ends 3 s after `slowTest` began) it failed 3 of 3 with `--isolate` and 3 of 3 without.

**Likely cause:** `internal/executor/local.go` (`localWorkspace.Close` calls `proctree.KillTracked`; `trackingEnv` is put on each step process) and `internal/proctree/tracked_linux.go:KillTracked`. The cleanup copies the runner's (#73), but on GitHub the daemon registry in the home directory belongs to one job, and here it is shared. Either a leg needs a daemon registry of its own, or a daemon that is in use must not be killed. Other build daemons with a registry in the home directory (Kotlin, sbt, Bazel) may be affected too; not tested.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; case 2, repeat when Gradle started two daemons
python3 harness/linux_host.py all nb-min-daemon
# case 1, by hand (needs gradle on PATH)
gradle --stop
git clone -q -b fx/nb-min-daemon https://github.com/sankalphs/lci-difftest.git r && cp -r r dev && cd r
lci run --json --no-cache --isolate > run.json &
# as soon as the first build is done (`gradle --status` shows one IDLE daemon):
cd ../dev && gradle -q slowTest; echo "exit $?"      # exit 1, "daemon disappeared unexpectedly"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Gradle 8.14.3. (main only): 5b2d0a9 does not kill the daemon; the developer's build passed 3 of 3 and `--parallel 2` passed with a shared daemon with and without `--isolate`.

## nb2: (low) (Linux) A leg joins a Gradle daemon that the developer or a parallel leg started and gets its time zone: `TZ` of the step has no effect, so time zone tests check the wrong zone

- Key nb2. OS: linux. Not main only.
- Duplicate check: none found. Near the known gap of ADR 0087 (files in `$HOME` stay); kept apart because a leg joins a running process of the developer, also with `--isolate`.

Minimal workflow (fixture `nb-min-daemontz`; the task prints the default time zone and the time 0):

```yaml
on: push
jobs:
  utc:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: gradle -q stamp
        env: { TZ: UTC, STAGE: one }
      - run: sleep 12
  tokyo:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sleep 8
      - run: gradle -q stamp
        env: { TZ: Asia/Tokyo, STAGE: two }
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51281318870: `UTC 1970-01-01 00:00 one` and `Asia/Tokyo 1970-01-01 09:00 two`.

**Actual (lci):** a build joins a Gradle daemon that is already there, and a daemon keeps the time zone that it started with; `TZ` of the step has no effect.

- The developer has an idle daemon (any earlier `gradle` command, here with `TZ=America/New_York`): both jobs print `America/New_York 1969-12-31 19:00`, without `--parallel`, with `--isolate`. 3 of 3.
- `--parallel 2`, no daemon before the run: `tokyo` prints `UTC 1970-01-01 00:00 two` in each run where both builds used one daemon.
- No daemon before the run and no `--parallel`: correct.

So a matrix over time zones, or a job that sets `TZ` to find date bugs, tests the zone of the developer: such a test can pass in lci and fail on GitHub, or the other way round.

**Likely cause:** no code in `internal/executor/local.go` separates the Gradle daemon registry of a leg from that of the developer or of another leg. ADR 0087 names files in `$HOME` that stay for the next job as a known gap; it does not name running processes that a leg joins. A daemon registry per leg would fix this and the kill in "At the end of a leg lci kills the Gradle daemon" (same report) together.

**Repro**

```sh
gradle --stop
git clone -q -b fx/nb-min-daemontz https://github.com/sankalphs/lci-difftest.git r && cd r
TZ=America/New_York STAGE=dev gradle -q stamp        # the developer's daemon
lci run --json --no-cache --isolate                  # then read the logs of both jobs
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Gradle 8.14.3. Not main only: 5b2d0a9 gives the same wrong zone with a daemon of the developer (1 run) and, as it leaves the daemon running, also between jobs without `--parallel` (1 run).

## What was compared

| Fixture | Shape | GitHub A | GitHub B | lci modes | Result (outside S) |
|---|---|---|---|---|---|
| nb-shards | Python, shards by cached timings, quarantine with retry | https://github.com/sankalphs/lci-difftest/actions/runs/51276473651 | https://github.com/sankalphs/lci-difftest/actions/runs/51277528899 | S I P N | match; the second local run splits by the timings of the first (persisted cache, as intended) |
| nb-release | bash/awk release dry run, licence, API and generated-code checks | https://github.com/sankalphs/lci-difftest/actions/runs/51277368013 | https://github.com/sankalphs/lci-difftest/actions/runs/51277582260 | S I P N | match |
| nb-dart | golden files with update mode, time zones | https://github.com/sankalphs/lci-difftest/actions/runs/51277378619 | https://github.com/sankalphs/lci-difftest/actions/runs/51277614259 | S I P N | match in N, except the annotations of a leg that fail-fast cancelled on GitHub and that lci had not started yet |
| nb-crystal | static binary, Alpine job container | https://github.com/sankalphs/lci-difftest/actions/runs/51277924709 | https://github.com/sankalphs/lci-difftest/actions/runs/51278134444 | S N Q | match, except the mode of RUNNER_TEMP (755/777, umask of the host) and the tar warning of #1039 |
| nb-hdl | Verilog, awk log checks, matrix with seeds | https://github.com/sankalphs/lci-difftest/actions/runs/51277396521 | https://github.com/sankalphs/lci-difftest/actions/runs/51277613613 | S I P N | match |
| nb-julia | benchmark gate against origin/main, property tests | https://github.com/sankalphs/lci-difftest/actions/runs/51277931666 | https://github.com/sankalphs/lci-difftest/actions/runs/51278172485 | S N Q | match |
| nb-lisp | SBCL and Scheme, mutation tests | https://github.com/sankalphs/lci-difftest/actions/runs/51277410178 | https://github.com/sankalphs/lci-difftest/actions/runs/51277559138 | S I P N | match |
| nb-jvm | Kotlin, Groovy, Scala, Clojure with Maven | https://github.com/sankalphs/lci-difftest/actions/runs/51278523630 | https://github.com/sankalphs/lci-difftest/actions/runs/51278824034 | S I P | match, except the annotations of #1042. On GitHub the Scala job of A ran no test (B did); cause not found |
| nb-javamod | JPMS, jlink, multi-release jar, annotation processor, parallel JUnit | https://github.com/sankalphs/lci-difftest/actions/runs/51278530741 | https://github.com/sankalphs/lci-difftest/actions/runs/51278778690 | S I P | match; the planted race gives another count in each run (GitHub 4 of 9, lci 2 to 3 of 9) |
| nb-dotnet | multi-target, TRX and coverage, tool restore, source generator | https://github.com/sankalphs/lci-difftest/actions/runs/51279098606 | https://github.com/sankalphs/lci-difftest/actions/runs/51279299004 | S I P | match, except preinstalled SDKs and the empty `cache-hit` (known, pd8) |
| nb-fortran | reusable workflow matrix, OpenMP, multi-line matcher | https://github.com/sankalphs/lci-difftest/actions/runs/51282124380 | https://github.com/sankalphs/lci-difftest/actions/runs/51282511093 | S N Q | match, except `ulimit -c` (host) and B `compare`, see below |

- Compared: job and step conclusions, exit codes, outputs, summaries, annotations, artifact trees, later jobs.
- Container fixtures in I and P hit #1028 from the second use of a slot on, which hides the rest; therefore N and Q.
- S differs in most fixtures by files that earlier jobs or runs left in the tree (documented). It hides planted bugs: in nb-javamod the lost execute bits of the artifact (`run-image (dir)`, exit 126 on GitHub) do not show, because the built files are still there. In nb-dart the second run compares against the golden files that the update mode of the first one wrote.
- nb-dotnet in S: the package has the repository URL with `.git`, because the shared tree keeps the remote URL of the clone; `--isolate` sets the URL of GitHub (ADR 0082) and matches. Not filed.
- nb-fortran B `compare`: GitHub 0.500, lci 0.000 in the 6 runs of N and Q and 0.500 in one run of S. This is the planted OpenMP data race: 200 runs of the same program in the same image gave two results, 18 and 182 times. The failed `crlf input` in S B1 compares two runs of the same program. Not lci differences.
- nb-shards also with `--failed` and `--failed --rerun last`: whole graph runs again, artifacts complete.

## Known differences seen again (no new facts, no comment files)

#1028, #1039, #1042, #304, pd8, pn6 (annotation for a missing local action).

## Limits of the nb1 and nb2 checks

- Seven runs with a new, cold Gradle home showed nothing: the first build took 23 s, so its daemon was busy and Gradle started a second one. In 10 later runs of the published fixtures on main with `--parallel 2`, one daemon served both builds 5 times and all 5 showed the bug; Gradle started two daemons 5 times and none did. The 4 runs before the restart (daemon use not recorded) all showed it.
- The forced order (marker files) was a local change of `nb-min-daemon`, not published. The two GitHub runs are of the published fixtures.
- A local variant with longer sleeps passed 6 of 6: 4 runs used two daemons; in the other 2 one daemon served both builds and nothing was killed in the middle, because `lint` ended about 5 s after `test` (log times).
- One round of the developer case was thrown away and repeated, because a cleanup of mine had stopped the daemons of that round.
- Not tested: the default Gradle home (all runs used a private one), Kotlin, sbt and Bazel daemons, two `lci run` at once.

## Not covered

Swift, Haskell, Octave and scala-cli images are over the size limit; Ada and VHDL were not tried.

## Branches

`fx/nb-shards`, `-release`, `-dart`, `-crystal`, `-hdl`, `-julia`, `-lisp`, `-jvm`, `-javamod`, `-dotnet`, `-fortran`, `fx/nb-min-daemon`, `fx/nb-min-daemontz`. No other branches or tags.

## Filing (orchestrator)
- nb1 #1080, nb2 #1081; both repeated (build of the developer killed on e0abca6, not on 5b2d0a9).
