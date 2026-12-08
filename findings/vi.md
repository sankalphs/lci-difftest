# VI: Gradle projects (setup-gradle, wrapper-validation, gradlew)

lci 5b2d0a9 (Windows and WSL Ubuntu-26.04). Status: done (all work dirs and artifacts removed).

One new finding. The other differences have a known root (#161, #65/ADR 0117, #62 fixed after 5b2d0a9) or are environment.

## 1. Remote JavaScript actions get no artifact service: `@actions/artifact` uploads fail with "Unable to get the ACTIONS_RUNTIME_TOKEN env variable", later jobs download nothing, the run stays ok with no gap

- OS: both (confirmed on Windows and Linux with `vi-min-depupload2`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48094182968). lci 5b2d0a9. Severity: medium (false green, lost
  data between jobs, no gap). Related to #161 (same cause for `@actions/cache`), but a separate service: the run
  has an artifact store (ADR 0042) that only the upload/download-artifact shims reach.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48092452997 (fixture `vi-min-depupload`).
- Expected (GitHub): setup-gradle's post step logs `Uploading dependency graph file: dependency-graph-reports/vi-min-depupload-gen.json`
  and `Artifact dependency-graph_vi-min-depupload-gen.json.zip successfully finalized`. Job `use`
  (`actions/download-artifact@v4`, `pattern: dependency-graph_*`) logs `Found 1 artifact(s)` and gets
  `vi-min-depupload-gen.json` (`DIFF::files=vi-min-depupload-gen.json`).
- Actual (lci): the post step logs `::warning::Failed to generate-and-upload dependency graph. Will continue.%0AError:
  Unable to get the ACTIONS_RUNTIME_TOKEN env variable`. Job `use` gets `no artifacts were found in this run`
  (`DIFF::files=`). `lci run` exits 0, `ok: true`, and the only gap is the environment setup-java version gap.
- Likely cause: lci gives node actions no `ACTIONS_RUNTIME_TOKEN` / `ACTIONS_RESULTS_URL` (step env in
  `internal/runner/env.go` ~line 230-260 has none), and no local results-service endpoint that writes into the run's
  artifact store. Any remote JS action that uploads with the toolkit is affected, e.g. setup-gradle
  `dependency-graph: generate-and-upload` / `generate-submit-and-upload` (and `download-and-submit` in a later
  workflow). setup-gradle catches the error (dependency-graph-continue-on-failure defaults to true); an action that
  does not catch it fails the step in lci only.
- Repro: `python harness/difftest.py all vi-min-depupload2` (both OS, no Gradle: a `run:` step writes a dummy
  `dependency-graph-reports/vi-<os>.json` that the post step uploads; GitHub `DIFF::files=vi-Linux.json` /
  `vi-Windows.json`, lci `DIFF::files=` on both hosts, lci exit 0). `vi-min-depupload` is the same with a real Gradle
  build (ubuntu only). Annotations: lci adds the warning `Failed to generate-and-upload dependency graph. Will
  continue.
Error: Unable to get the ACTIONS_RUNTIME_TOKEN env variable`; GitHub has none.
- Minimal workflow (`.lci.yml`: `remote_actions: true`; `ok/` is a one-class Java project with JUnit 4):

```yaml
name: vi-min-depupload
on: push
jobs:
  gen:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-java@v5
        with: {distribution: temurin, java-version: '25'}
      - run: |
          echo "GRADLE_USER_HOME=$RUNNER_TEMP/vi-guh" >> "$GITHUB_ENV"
          echo "JAVA_TOOL_OPTIONS=-Duser.home=$RUNNER_TEMP/vi-home" >> "$GITHUB_ENV"
      - uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '9.9.3'
          cache-disabled: true
          dependency-graph: generate-and-upload
      - run: gradle -p ok build --no-daemon
  use:
    needs: gen
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with: {pattern: dependency-graph_*, path: dg}
      - run: echo "DIFF::files=$(find dg -type f 2>/dev/null | sed 's#.*/##' | tr '\n' ' ')"
```

- Duplicate check: `gh issue list -R sankalphs/lci --state all --search "toolkit artifact OR ACTIONS_RUNTIME_TOKEN OR @actions/artifact"`
  finds only #161 (cache service). Close match: the YG comment on #161
  (https://github.com/sankalphs/lci/issues/161#issuecomment-7482126300) notes that node actions get no
  `ACTIONS_RUNTIME_URL`/`ACTIONS_RUNTIME_TOKEN`/`ACTIONS_RESULTS_URL` and calls it "probably design; note it only".
  It names no effect. This finding is the effect: an artifact upload through the toolkit is lost, a later job
  misses it, and the run is green with no gap. The orchestrator may file it as its own issue (artifact twin of
  #161) or as a comment on #161. ADR 0042 says "Locally there is no artifact service" but covers only the
  upload/download-artifact shims; no doc (`grep -ri "ACTIONS_RUNTIME_TOKEN\|@actions/artifact\|results service" docs`)
  covers toolkit artifact clients. Sathvikar01/lci: artifact issues are all about the shims (none about toolkit
  uploads).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vi-wrap | MATCH (exit-code harness noise only) | MATCH (exit-code harness noise only) |
| vi-sg | 2 diffs: badbool (#161), dg_corr (#65 / ADR 0117) | same 2 diffs |
| vi-build | MATCH (GitHub GRADLE_HOME env only) | MATCH in run 2 (env only: preinstalled Gradle, WSL java 21); run 1 hit WSL DNS EAI_AGAIN |
| vi-min-depupload | skipped (ubuntu only) | finding 1 |
| vi-min-depupload2 | finding 1 | finding 1 |

GitHub runs: vi-wrap https://github.com/sankalphs/lci-difftest/actions/runs/48084612574,
vi-sg https://github.com/sankalphs/lci-difftest/actions/runs/48084623986,
vi-build https://github.com/sankalphs/lci-difftest/actions/runs/48089372670 (run 1, Windows compared) and
https://github.com/sankalphs/lci-difftest/actions/runs/48091058260 (run 2, Linux compared),
vi-min-depupload https://github.com/sankalphs/lci-difftest/actions/runs/48092452997,
vi-min-depupload2 https://github.com/sankalphs/lci-difftest/actions/runs/48094182968,
rerun vi-sg https://github.com/sankalphs/lci-difftest/actions/runs/48094200464 (same diffs) and vi-wrap (MATCH).
Note: `vi-wrap` case `count` first used `min-wrapper-count: 4` with 4 jars (passed both sides); the rerun uses 5
(fails both sides).

## Comment candidates

- **#161** setup-gradle reads no cache input in lci: `CacheConfig.isCacheDisabled()` returns true when
  `cache.isFeatureAvailable()` is false and never reads `cache-disabled`. So `cache-disabled: maybe` passes in lci
  (main and post green). GitHub fails the main step (`TypeError: The value 'maybe is not valid for 'cache-disabled.
  Valid values are: [true, false]`) and the post step warns `Unhandled error in Gradle post-action`. With
  `continue-on-error: false` that is a false green. fixtures/vi-sg leg `badbool`, run 48084623986.
  Also: with the cache "disabled", setup-gradle's post step never runs `gradle --stop` (see #73 below).
- **#65** (or ADR 0117 note) `toJSON(matrix)` sorts keys. setup-gradle's input `workflow-job-context` defaults to
  `${{ toJSON(matrix) }}`, and `dependency-graph: generate` exports `GITHUB_DEPENDENCY_GRAPH_JOB_CORRELATOR` from it:
  GitHub `vi-sg-sg-ubuntu-latest-depgraph--true-always-generate` (declaration order os, v, then include keys),
  lci `vi-sg-sg-true-generate--ubuntu-latest-always-depgraph` (sorted). Documented in ADR 0117 ("other ways to reach
  an object still sort"), so not a new bug; the impact is a different dependency-graph correlator / file name.
- **#209** (steps write global config): setup-gradle writes or merges `<user.home>/.m2/toolchains.xml` whenever a
  `JAVA_HOME_<N>_<ARCH>` variable is set, also with `cache-disabled: true` (`GradleUserHomeCache.registerToolchains`).
  `user.home` comes from `java -XshowSettings:properties`, which is the real home in lci (ADR 0087), and the
  setup-java shim exports `JAVA_HOME_25_X64`. So a plain `setup-java` + `setup-gradle` workflow changes the user's
  `~/.m2/toolchains.xml` on every lci run. Seen in the fixtures with the home redirected
  (`Wrote default JDK locations to <RUNNER_TEMP>/vi-home/.m2/toolchains.xml`); not run against the real home by VI.
  Real-home evidence: the real `~/.m2/toolchains.xml` on BOTH hosts (Windows dated 2026-12-07 04:52, WSL
  2026-12-06 23:22) already starts with setup-gradle's text `<!-- JDK Toolchains installed by default on
  GitHub-hosted runners -->`, so an earlier lci run (the gradle/actions copy in the action cache dates from
  2026-12-06/07) wrote it. #209 is OPEN ("Steps write the user's global git config ... and it stays").

## Notes

- Neither host has a JDK in the lci tool cache, and lci never downloads Java (ADR 0073). Windows has Oracle 25.0.2.
  The harness WSL PATH has `~/.local/bin/java` = 21.0.13.1 first (not Temurin 21, not the system OpenJDK 25), so
  `java-version: '25'` gives a setup-java version-mismatch gap on Linux (environment). Gradle 9.9.3 runs on both.
- The fixtures redirect `user.home` with `JAVA_TOOL_OPTIONS=-Duser.home=$RUNNER_TEMP/vi-home` in `GITHUB_ENV` and
  set `GRADLE_USER_HOME=$RUNNER_TEMP/vi-guh`, with a guard step. `~/.m2/toolchains.xml` hashes on both hosts were
  the same before and after the runs.
- Each lci leg has a new RUNNER_TEMP and no toolkit cache (#161), so setup-gradle with `gradle-version` downloads
  the distribution (135 MB) in every leg. GitHub ubuntu-latest already has Gradle 9.9.3 on PATH (`/usr/bin/gradle`,
  "already available on PATH. Not installing."); windows-latest provisions it.
- GitHub forces node20 actions onto Node 24; 5b2d0a9 runs them on node 20.20.2. That is #62, fixed in 34d6a5a6
  after 5b2d0a9.
- WSL DNS is flaky: run 1 of vi-build failed setup-gradle on Linux with `getaddrinfo EAI_AGAIN services.gradle.org`,
  and in vi-wrap one wrapper-validation leg took 19 min (3 min to fetch 75 checksums, then 16 min with no output).
  Environment, not lci.
- `failing exit codes GitHub=[] lci=[1]` rows on node-action failures are harness noise (yg.md).
- Gradle daemon (#73 class): a step that ran `gradle help --daemon` (WSL, local repo, GUH in RUNNER_TEMP) left a
  GradleDaemon in its own session (`sid` = pid) alive after `lci run` exited; it was gone 5 s later (its
  GRADLE_USER_HOME in RUNNER_TEMP was removed). setup-gradle's post step runs `gradle --stop` only when the cache is
  enabled and writable, so in lci (#161) it never does. With the default `~/.gradle` home the daemon would stay
  (3 h idle timeout); not tested, as the test must not write `~/.gradle`. Possible extra example for #73.

## Checked and matching

- Annotations (`findings/o_annot_cmp.py`, vi-sg, vi-wrap, vi-min-depupload2): all differences are known: the
  GitHub `Node.js 20 is deprecated` warning (#62, fixed after 5b2d0a9), the badbool TypeError error + post warning
  (#161 comment), setup-java's stack-trace matcher errors (message = the 404 URL) for the fake wrapper (#96, already
  noted there for setup-java), and finding 1's lci-only warning.

- wrapper-validation@v4: unknown jar fails, `allow-checksums` passes, `min-wrapper-count`, `failed-wrapper` output.
- setup-gradle@v4 without a build: `gradle-version` 8.99 fails, `wrapper`, two setup-gradle steps (second skips
  setup), `add-job-summary` never/on-failure/always (post logs the summary instead), `dependency-graph: generate` env
  (`ENABLED`, `REF`, `SHA`, `CONTINUE_ON_FAILURE`, report dir), `GRADLE_BUILD_ACTION_*`, `GRADLE_ACTION_ID`, init.d
  scripts, `cache-read-only` default expression (true on fx/ branches), post steps.
- `gradlew` mode 100644 on Linux: `./gradlew` fails (Permission denied), mode 100755 runs; Git Bash runs both.
- `gradlew.bat` exit codes in pwsh (`.\gradlew.bat`, `$LASTEXITCODE`) and cmd (`call`, `%ERRORLEVEL%`).
- Windows vi-build: provisioned Gradle first on PATH, failing JUnit test step result and report paths, compile
  error, `--continue` runs the other subproject, build-results JSON (4 builds, buildFailed flags), seeded wrapper
  dist, gradlew bash/pwsh/cmd outcomes, red final step.

## Not tested

- `gradle-version` `8.10` (does not run on JDK 25, the only JDK on both hosts) and `current` (same code path as a
  pinned version; 9.9.3 is current).
- `cache-read-only` / `cache-write-only` and cache save/restore: lci has no toolkit cache service (#161), so setup-gradle
  treats the cache as disabled and never reads these inputs.
- Job summary content (GitHub gives no API for it), build scans (external publish), `dependency-graph`
  submit modes (they use the GitHub API), Kotlin (large compiler download, memory).

## Ruled out

- `GRADLE_HOME` set only on GitHub: preinstalled Gradle on the runner image.
