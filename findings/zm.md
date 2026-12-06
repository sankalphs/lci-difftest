# zm: more languages and toolchains (remote setup actions, `remote_actions: true`)

lci: Windows `lci 0.0.0-dev+5b2d0a9` (windows/amd64); WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (linux/amd64).

Toolchains: Julia (julia-actions/setup-julia@v2, julia-buildpkg@v1, julia-runtest@v1), Nim (jiro4989/setup-nim-action@v2),
Scala (sbt/setup-sbt@v1 + setup-java), Kotlin (gradle/actions/setup-gradle@v4 + setup-java), Clojure
(DeLaGuardo/setup-clojure@13.7.0: lein + clj-kondo). Each fixture: matrix ubuntu-latest + windows-latest, a passing job,
a planted failing test, a planted compile/type/lint error, tool-cache shape markers (`tc.sh`).

Skipped: OCaml (setup-ocaml runs `sudo apt-get install` on Linux; WSL has no passwordless sudo), Crystal (Windows needs
MSVC link.exe, absent on the host; Linux not tried), Erlang/rebar3 (not tried; zi ran setup-beam with Elixir only), Haskell, Swift and R (see zi.md: ~1 GB ghcup outside lci's caches; setup-swift has no
Ubuntu 26.04 archive; R not on the host).

---

## Findings

## 1. setup-java@v4 shim gives no "setup-java v4 is deprecated" warning; GitHub annotates it on every v4 call

- OS: both. lci: Windows `0.0.0-dev+5b2d0a9`, WSL `0.0.0-20261206211229-5b2d0a9df5d2`.
- Fixture: `zm-min-setupjava-v4-warn` (also seen in `zm-scala`, `zm-kotlin`, `zm-clojure`).

```yaml
name: j
on: push
jobs:
  java:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        v: [v4, v5]
    runs-on: ${{ matrix.os }}
    steps:
      - if: matrix.v == 'v4'
        uses: actions/setup-java@v4
        with: {distribution: temurin, java-version: '21'}
      - if: matrix.v == 'v5'
        uses: actions/setup-java@v5
        with: {distribution: temurin, java-version: '21'}
      - shell: bash
        run: echo "DIFF::java=$(java -version 2>&1 | head -n1 | cut -d'"' -f2 | cut -d. -f1)"
```

Steps: `python harness/difftest.py all zm-min-setupjava-v4-warn`, then `python findings/o_annot_cmp.py zm-min-setupjava-v4-warn`.

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47715834733/job/146291728387 ubuntu v4,
  https://github.com/sankalphs/lci-difftest/actions/runs/47715834733/job/146291728668 windows v4): the v4 step logs
  `##[warning]setup-java v4 is deprecated and will no longer receive updates. Please migrate to actions/setup-java@v5.`
  and the job has that `warning` annotation. The v5 legs have none. The current `v4` tag (cf277c6) calls
  `core.warning(DEPRECATION_WARNING)` first thing in `run()`, with no condition (`dist/setup/index.js:136771-136775`).
- Actual (lci, both hosts): no such log line and no annotation (`grep -ri deprecated` of the run's log dir on both hosts: no hit).
  Step and job results match. v5 legs match.
- Likely cause: the setup-java shim (`internal/shims/setup.go` `javaInputs` :1466 and the java branch) does not model
  the action's own per-major warning. Same class as #99 ("shim errors/warnings without annotations"), but here the
  shim does not produce the message at all, so a fix to #99 alone would not show it.
- Duplicate check: `gh issue list -R sankalphs/lci --search "setup-java v4"` → #42, #43, #56, #114 (other setup-java
  diffs, none about this warning); "setup-java deprecated" on Sathvikar01/lci: none; #99 body: mentions set-output /
  save-state deprecations and shim messages, not this one. Not a duplicate; could be a comment on #99.
- Value: low (one warning annotation), but every `actions/setup-java@v4` workflow shows it on GitHub.

## Notes (design, environment or already filed; no new issue)

- Job-level `env: T: ${{ runner.temp }}`: GitHub rejects it (`runner` is not available in `jobs.<id>.env`); lci also
  rejects it (`config.workflow_invalid`, "Unrecognized named-value: 'runner'"). Match (checked locally only).
- **#44 seen again (WSL)**: the WSL VM restarted under memory pressure during run 2 (JVM fixtures in parallel with
  other children). `~/.cache/lci/actions/DeLaGuardo/setup-clojure/6d46099…` was left with all 43 files (and
  `.lci-fetched`) at 0 bytes; the next run planned the step as `unsupported:remote-action-type`, so `lein`/`clj-kondo`
  were missing and the job failed at a later step. Exactly #44. I removed that entry (only 0-byte files; checked that no
  other cached `action.yml` was empty on either host); the rerun matched GitHub.
- **#161 (no cache service for remote JS actions)**: setup-clojure gives 4 `warning` annotations on lci only (`Failed
  to restore: getCacheEntry failed: Cache Service Url not found …`, `Failed to save: reserveCache failed …`), both OSes.
  setup-gradle logs `Cache is disabled: will not restore/save state …` on lci only (no annotation). Same cause as #161.
- Nested actions inside remote composites matched: setup-sbt's `actions/cache@<40-char sha>` (shimmed on lci; nested
  records in `result.json` checked: s1 runs both cache steps and the download, s2 skips them, as on GitHub; both post
  saves are skipped on both sides because the job fails) and `carabiner-dev/actions/ampel/verify@<sha>` (runs on Linux,
  skipped on Windows by its `if:`, both sides), julia-runtest/buildpkg custom shells `julia --color=yes
  --project=${{ inputs.project }} {0}` and `GITHUB_ACTION_PATH`, setup-nim's `"${{ github.action_path }}/install_nim.sh"`
  (exec bit, Windows too: no CRLF failure) and its `pwsh` PATH step, setup-gradle's `main: ../dist/...`.
- Workflow-level custom shell `shell: julia {0}`: script file extension (none), `ARGS` empty, cwd, `$GITHUB_OUTPUT`
  write, `exit(3)` → exit code 3 and outcome/conclusion `failure/success`: all match.
- Matched action outputs: setup-julia `julia-version`/`julia-bindir` (rel. to tool cache), `<arch>.complete` 0 bytes,
  one PATH entry after two calls; setup-gradle `gradle-version` and output keys, `GRADLE_ACTION_ID`/`GRADLE_BUILD_ACTION_*`
  env, `init.d` scripts; setup-clojure outputs, `LEIN_HOME`/`LEIN_JAR`, tool-cache layout (`Leiningen/2.11.2-13-7/x64`);
  setup-sbt toolpath `sbt/1.10.7/sbt/bin/sbt`; nim path under the workspace, `~/.nimble/bin` on PATH.
- Matched exit codes and outcomes for planted bugs: julia `Pkg.test` failure (1), sbt `bad/compile` type error and munit
  failure (1), gradle `:bad:compileKotlin` and kotlin.test failure (1), clj-kondo lint (3), lein test failure (1),
  nim compile error (1), nim unittest failure (1, Linux).
- No problem-matcher annotations on GitHub for scalac/kotlinc/nim/kondo/julia errors either (none of these actions
  registers a matcher, and julia-runtest `annotate: true` on 1.11 gave none), so #96 is not involved.
- Harness artifact: for a failing step inside a remote composite (julia-runtest), lci's `result.json` keeps the exit code
  only on the nested step (`steps[].steps[].exit_code`), so the report lists `GitHub=[3,1,1] lci=[3,1]`. The step log and
  outcomes match; not an lci diff.
- Environment: GitHub windows-latest preinstalls julia, sbt and gradle (`GRADLE_HOME`), GitHub ubuntu preinstalls gradle
  (`GRADLE_HOME`): before/env markers differ. lci's setup-java shim uses the host Java 25 on Windows (gap
  `version-mismatch`, design). Windows host has no gcc: `nim c` fails there (GitHub has mingw). Julia 1.10.7 fails on
  BOTH ubuntu-24.04 GitHub and WSL 26.04 (`libopenlibm.so: cannot enable executable stack`), so the fixture uses 1.11.7.
  One Windows julia run hit `LLVM ERROR: out of memory` while 3 JVM fixtures ran at once (host memory); rerun alone matched.

## Host side effects

- lci tool cache, both hosts (written by the actions): `julia/1.10.7/x64`, `julia/1.11.7/x64`, `sbt/1.10.7/sbt`,
  `Leiningen/2.11.2-13-7/x64`, `clj-kondo/2024.11.14/x64` (+ `x64.complete`). No node/go/python entry was added or
  removed (find depth 3, before vs after).
- Windows home: `~/.nimble` (setup-nim `mkdir ~\.nimble\bin`), `~/nimcache` (nim build cache).
- WSL home: `~/.nimble`, `~/.cache/nim`, `~/.cache/JNA`, `~/.carabiner` and `~/.sigstore` (ampel verify inside setup-sbt).
- Julia depot, coursier/ivy/sbt dirs, `GRADLE_USER_HOME`, `LEIN_HOME` and the m2 repo were set under `RUNNER_TEMP`, so
  they left nothing in the homes. setup-gradle put Gradle under `RUNNER_TEMP/.gradle-actions` (temp).
- Removed by me: the corrupt WSL action-cache entry `DeLaGuardo/setup-clojure/6d46099…` (see #44 note). After the VM
  restart (~23:12 UTC 2026-12-06): no other empty `action.yml` or `.lci-fetched` in either action cache; WSL
  `julia/1.11.7/x64` (written by the interrupted run) has 9 empty files of 5022, the same 9 as the Windows copy (empty in
  the Julia tarball), so it is intact. Other children's WSL legs that ran around 23:10-23:13 UTC may be invalid.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| zm-julia (1.10.7, run 1) | env only (julia preinstalled on GitHub) | MATCH (setup-julia fails on both: exec stack) |
| zm-julia (1.11.7, run 2) | host OOM in buildpkg (environment) | not run (WSL VM restart) |
| zm-julia (1.11.7, run 3) https://github.com/sankalphs/lci-difftest/actions/runs/47715011497 | env only + warm tool cache | warm tool cache only |
| zm-nim https://github.com/sankalphs/lci-difftest/actions/runs/47713989709 | no gcc on host (environment) | MATCH |
| zm-scala (run 1: my YAML error, both sides invalid) | - | - |
| zm-scala https://github.com/sankalphs/lci-difftest/actions/runs/47715512600 | env only (sbt preinstalled) + F1 | MATCH + F1 |
| zm-kotlin https://github.com/sankalphs/lci-difftest/actions/runs/47715830186 | env only (GRADLE_HOME; `gradle_dir_in_home` marker artifact: RUNNER_TEMP is on D: on GitHub) + F1 | env only (GRADLE_HOME; `gradle_dir_in_home` marker artifact: RUNNER_TEMP is under home on GitHub, not on lci) + F1 |
| zm-clojure (run 1: WSL VM restart, Windows clone OOM) | - | - |
| zm-clojure (run 2) https://github.com/sankalphs/lci-difftest/actions/runs/47716138525 | MATCH + F1, #161 warnings | #44 (corrupt cache), rerun: MATCH + F1, #161 warnings |
| zm-min-setupjava-v4-warn https://github.com/sankalphs/lci-difftest/actions/runs/47715834733 | F1 (+ host Java 25, design) | F1 |

F1 = finding 1 (annotation only; step results match).
