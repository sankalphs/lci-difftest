# Findings s (C/C++ make + cmake/ctest, sanitizers, signals, Ruby, PHP, Perl, Lua, Maven, Gradle, setup-java env)

lci version: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4062fd` (bfbcbe4).

WSL tools installed for this wave (apt, as root): `cmake ruby rake ruby-minitest php-cli lua5.4 maven`.
`maven` also pulled `default-jre-headless` (OpenJDK 25 in `/usr/lib/jvm`). Under the harness PATH, `java` is still Temurin 21 (`~/.local/bin/java`).

## 1. setup-java writes no Maven `settings.xml` or `toolchains.xml`

- OS: both (Windows and WSL).
- Minimal fixture: `fixtures/s-min-maven-settings`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47669117953
- Also seen in `s-javaenv` (https://github.com/sankalphs/lci-difftest/actions/runs/47668534218): the `settings` legs (v4 and v5, default `~/.m2`) and the `custom` legs (`server-id: myrepo`, `server-username: MY_USER`, `server-password: MY_PASS`, `settings-path`).
- Minimal workflow:

```yaml
on: push
jobs:
  settings:
    strategy:
      matrix:
        include:
          - {os: ubuntu-latest, java: '21'}
          - {os: windows-latest, java: '25'}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: ${{ matrix.java }}
          settings-path: ${{ runner.temp }}/m2
      - run: |
          f="$RUNNER_TEMP/m2/settings.xml"
          echo "DIFF::settings_exists=$(test -f "$f" && echo yes || echo no)"
          echo "DIFF::server_github=$(grep -c '<id>github</id>' "$f" 2>/dev/null || echo 0)"
```

- Reproduce: `python harness/difftest.py all s-min-maven-settings`, or `lci run --json` in a checkout of branch `fx/s-min-maven-settings`.
- Expected (GitHub): setup-java logs `Creating settings.xml with server-id: github`, `Writing to /home/runner/work/_temp/m2/settings.xml` and `Creating toolchains.xml for JDK version 21 from temurin`. The result is `settings_exists=yes` and `server_github=1` on both OS. With the default `settings-path`, `~/.m2/settings.xml` has `<id>github</id>`, `${env.GITHUB_ACTOR}` and `${env.GITHUB_TOKEN}`. `~/.m2/toolchains.xml` has `<type>jdk</type>` and `<id>temurin_21</id>` (`temurin_25` on Windows). This is the same on v4 and v5. With custom `server-id`, `server-username` and `server-password`, the file holds `<id>myrepo</id>`, `${env.MY_USER}` and `${env.MY_PASS}`.
- Actual (lci, Windows and WSL): `settings_exists=no` and `server_github=0`. lci writes no `settings.xml` and no `toolchains.xml`, in `settings-path` or in `~/.m2`, and gives no note. The step succeeds. A later `mvn deploy` or `maven-toolchains-plugin` step then sees no `github` server or JDK toolchain. `overwrite-settings: false` matches, because lci does not write the file at all.
- Likely cause: `internal/shims/setup.go:814-820`: the `java` case sets only outputs and the `JAVA_HOME*` env. Nothing handles `server-id`, `server-username`, `server-password`, `settings-path`, `overwrite-settings`, `gpg-*` or `mvn-toolchain-*`. The notes table at `internal/shims/setup.go:465-469` has no note for these inputs. setup-node `registry-url` has a note there ("registry-url is not applied"), so a note is the minimum fix if lci must not write into the user's `~/.m2`. Writing into `settings-path` under `RUNNER_TEMP` is harmless.
- `toolchains.xml` evidence: the `s-javaenv` `settings` job (run 47668534218, default `~/.m2`). In `s-min-maven-settings`, GitHub writes `toolchains.xml` into `settings-path`, and the marker reads `~/.m2`, so it is 0 on both sides there.
- No ADR covers these inputs. I searched `docs` and `internal/shims` for `settings.xml`, `settings-path`, `server-id` and `toolchains.xml`, and read ADR 0041 (setup-java).
- Duplicates: none. I searched "settings.xml", "toolchains.xml", "server-id", "setup-java settings" and "m2" in sankalphs/lci and Sathvikar01/lci. Nearest: Sathvikar01/lci#50 (actions/cache perf). That issue is not related.

## 2. Linux: step processes start with SIGPIPE at the default action; GitHub runs them with SIGPIPE ignored

- OS: linux (WSL). Windows matches (Git Bash on both sides).
- Minimal fixture: `fixtures/s-min-sigpipe`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47669633512
- Also seen in `s-csig` (https://github.com/sankalphs/lci-difftest/actions/runs/47669500392): a C program's `sigaction(SIGPIPE)` shows `ignored` on GitHub and `default` on lci. `raise(SIGPIPE)` exits 0 on GitHub and 141 on lci. A `shell: bash` step `yes | head -1` fails with exit 1 on GitHub and exit 141 on lci.
- Minimal workflow:

```yaml
on: push
jobs:
  pipe:
    runs-on: ubuntu-latest
    steps:
      - name: probe
        run: |
          set +e
          echo "DIFF::trap_pipe=$(trap -p PIPE)"
          echo "DIFF::sigign=$(grep -E '^SigIgn' /proc/self/status | awk '{print $2}')"
          yes | head -1 >/dev/null; echo "DIFF::pipestatus=${PIPESTATUS[*]}"
          exit 0
      - name: tolerate SIGPIPE (common idiom)
        shell: bash
        run: yes | head -1 || test $? -eq 141
```

- Reproduce: `python harness/difftest.py all s-min-sigpipe`, or `lci run --json` in WSL in a checkout of branch `fx/s-min-sigpipe`.
- Expected (GitHub): `trap_pipe=trap -- '' SIGPIPE`, `sigign=0000000000001000` (only signal 13 is ignored) and `pipestatus=1 0`. The log shows `yes: standard output: Broken pipe`. The writer gets EPIPE and exits 1. The idiom step fails with `##[error]Process completed with exit code 1.`, so the job fails.
- Actual (lci, WSL): `trap_pipe=` (empty), `sigign=0000000000000000` and `pipestatus=141 0`. The writer is killed by SIGPIPE. The idiom step passes and the job succeeds. With `shell: bash` (pipefail), `yes | head -1` and `cmd | head` fail with 141 on lci and with 1 on GitHub. The exit code and the stderr text differ.
- Impact: shell pipelines into `head`, `grep -q` or `sed q` behave differently. Scripts that test for 141 or read `PIPESTATUS` get other results. A C, Go or Rust program that checks SIGPIPE, or that relies on EPIPE, behaves differently.
- Likely cause: the GitHub runner (.NET) ignores SIGPIPE, and an ignored disposition is inherited across exec. lci (Go) starts steps through `internal/proctree/proctree_unix.go:14` (`Prepare`, `Setpgid` only), and Go resets its signal handlers to the default on exec. A fix: `signal.Ignore(syscall.SIGPIPE)` in the lci process before it starts steps on Unix (an ignored disposition is inherited), or start steps through a helper that sets SIG_IGN. Note that Go then gets EPIPE on its own writes to a closed stdout.
- Duplicates: none. I searched "SIGPIPE", "broken pipe" and "pipefail" in sankalphs/lci and Sathvikar01/lci. Related only by topic: #72 (exit codes of signalled steps) and #61 (stdin).

## Not bugs (environment or documented design)

- `s-javaenv` `red (gradle)`: on lci, `setup-java` with `cache: gradle` passed in a job that has only `pom.xml`. GitHub fails with "No file ... matched". The cause is a `build.gradle` that the `cachepost` job wrote into the same lci workspace. Jobs share one workspace (no isolation, ADR 0040/0082; `--isolate`). The isolated control `s-min-java-cache-gradle` matches: lci fails the same way as GitHub.
- `s-gradle` wave 1, GitHub Linux: `:lib:compileTestJava` failed with `Received status code 429 from server: Too Many Requests` (Maven Central). This was a network flake. The rerun matches.
- `s-maven` wave 1, lci Windows: `ff_reactor` was empty because the JVM ran out of native memory on the host (`hs_err_pid*.log`, "insufficient memory"). The host was out of memory while the WSL and Windows legs ran at the same time. The rerun matches.
- C/C++, Ruby, PHP and Lua jobs are `ubuntu-latest` only. The Windows host has no gcc, make, ruby, php or lua, and lci skips the ubuntu legs on Windows (`skip:os-mismatch`, ADR 0008).
- `setup-java` `cache-hit`: GitHub printed `true` on the rerun of `s-gradle`/`s-maven` (the cache is restored). lci always gives `false` (no action cache, ADR 0042). I ignored the marker on reruns (`difftest.json`).
- Perl on Windows: on GitHub, `prove` fails with `Can't locate TAP/Harness/Env.pm` (Git's perl runs Strawberry's `prove`), exit 2. lci on Windows fails the same step with exit 2. This is an environment problem, so the Windows perl MATCH is vacuous.
- `c11` in `s-csig` wave 2 hid the POSIX signal API, so the C job failed on both sides. I fixed it with `-std=gnu11`.

Checked and matching on Linux (and Windows where the job runs there):
- make: planted test failure (rc 2, counts), `-Werror=unused-variable` (rc 2), `make -k` (keeps building), segfault in a child (139, also in a subshell and in `bash -c`), and a step that ends on a segfault (exit 139, job failure).
- Sanitizers: ASan heap-buffer-overflow (rc 1, `ASAN_OPTIONS=exitcode=7` gives 7), LSan leak (rc 1) and UBSan with no recover (rc 1).
- Signal exit codes: abort and assert 134, SIGFPE 136, stack overflow 139, SIGTERM 143, SIGKILL 137, `exit(256)` 0. The process group is not the leader, and no signals are blocked.
- cmake/ctest: summary `60% tests passed, 2 tests failed out of 5`, ctest rc 8, SegFault counted, WILL_FAIL, PASS_REGULAR_EXPRESSION, `-L` label, `--rerun-failed`, and `-DPLANT_WARNING` Werror target.
- Ruby: `rake test` (minitest `5 runs, 4 assertions, 1 failures, 1 errors, 1 skips`, rake aborted, rc 1), `exit 3`, raise 1, SIGTERM 143, abort 1, `tty?` false/false, encoding.
- PHP: `php -l` on a broken file (rc 255, Parse error), plain test script (rc 1, counts), `exit(5)`, uncaught exception 255, `E_USER_ERROR`.
- Perl (`prove -l`, Linux): `Result: FAIL`, Files/Tests counts, Dubious, failed test lists, `exit 4`, `die` 255.
- Lua 5.4: test counts, `error()` rc 1, `os.exit(false)` 1, `os.exit(true)` 0.
- Maven multi-module (Windows and Linux): `-fae` reactor `parent:SUCCESS core:SUCCESS strings:FAILURE app:SKIPPED util:SUCCESS`, surefire counts, `-ff` (util SKIPPED), `-fn` rc 0, `-Dmaven.test.failure.ignore` rc 0, and `help:evaluate`.
- Gradle wrapper 9.9.3 (Windows and Linux): `:lib:test` (`3 tests completed, 1 failed`), `-Werror` javac failure, and `--continue` failures (`:app:compileJava`, `:lib:test`). The tools jar is built, test XML is written, an unknown task gives rc 1, `gradlew` is executable, and `CI`/`GITHUB_ACTIONS` are true. `GRADLE_USER_HOME` is unset on both.
- setup-java: `JAVA_HOME` equals `JAVA_HOME_<major>_X64`, `cache: maven`/`gradle` `cache-hit=false` on the first run, `cache: Maven` fails, `cache: ' maven '` passes, and `overwrite-settings: false` keeps the file.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| s-make | MATCH (ubuntu-only jobs skipped) | MATCH | 47668508588 |
| s-cmake | MATCH (ubuntu-only jobs skipped) | MATCH | 47668514096 |
| s-script | MATCH (perl leg fails at `prove` on both sides: environment) | MATCH | 47668519205 |
| s-maven (wave 1) | 1 diff: host out of memory (environment) | MATCH | 47668523956 |
| s-maven (rerun) | MATCH | MATCH | 47669128019 |
| s-gradle (wave 1) | MATCH | 4 diffs: GitHub HTTP 429 (flake) | 47668530092 |
| s-gradle (rerun) | MATCH | MATCH | 47669133967 |
| s-javaenv | finding 1 | finding 1; red (gradle) shared workspace (design) | 47668534218 |
| s-csig (wave 2) | MATCH | finding 2 (C job did not build on either side) | 47669112855 |
| s-csig (rerun; no green job, both jobs end on a planted failure) | MATCH (bash leg) | finding 2 | 47669500392 |
| s-min-maven-settings | finding 1 | finding 1 | 47669117953 |
| s-min-java-cache-gradle | MATCH (skipped) | MATCH | 47669123278 |
| s-min-sigpipe | MATCH (skipped) | finding 2 | 47669633512 |
