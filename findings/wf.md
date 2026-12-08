# Findings wf (build ecosystems: Ruby setup-ruby/bundler, PHP composer/phpunit, Java Maven/Gradle setup-gradle, C/C++ CMake/Ninja/MinGW)

lci build: 5b2d0a9 (Windows and WSL).

## 1. setup-java@v5/v6 shim does not add `-ntp` to MAVEN_ARGS (show-download-progress)

- OS: both. Severity: low. lci 5b2d0a9.
- setup-java v5 (checked at v5.7.0) and v6 read `show-download-progress` (default `false`). When it is false, the action appends `-ntp`
  to `MAVEN_ARGS` (`core.exportVariable`), keeps a value that already has `-ntp`/`--no-transfer-progress`, and trims the
  old value (`src/maven-args.ts`, `configureMavenArgs`). Maven 3.9+ and the Maven wrapper read `MAVEN_ARGS`. The lci
  shim never sets `MAVEN_ARGS`, so later `mvn`/`./mvnw` steps print the transfer progress and see another environment.
- Minimal fixture `fixtures/wf-min-javaargs` (job `args`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47990716408

```yaml
- uses: actions/setup-java@v6
  with: { distribution: temurin, java-version: '21' }
- run: echo "DIFF::v6_default=${MAVEN_ARGS-unset}"
- run: echo "MAVEN_ARGS=-B" >> "$GITHUB_ENV"
- uses: actions/setup-java@v5
  with: { distribution: temurin, java-version: '21' }
- run: echo "DIFF::v5_after_B=${MAVEN_ARGS-unset}"
```

- Expected (GitHub, ubuntu and windows): `v6_default=-ntp`, `v5_after_B=-B -ntp`. Larger case (`fixtures/wf-javacache`,
  run 47990411002): `MAVEN_ARGS="  -B  "` becomes `-B -ntp`; `-X` becomes `-X -ntp`; `show-download-progress: true`
  and an existing `--no-transfer-progress` keep the value (these match). v4 does not change it (matches).
- Actual (lci, Windows and WSL): `v6_default=unset`, `v5_after_B=-B`, `"  -B  "` unchanged.
- Repro: `python harness/difftest.py all wf-min-javaargs`.
- Likely cause (lines from the `D:\Coding\lci` checkout, main a3405dea, not the tested 5b2d0a9): `internal/shims/setup.go` java branch (`javaEnv`, ~line 1885) exports only `JAVA_HOME`/
  `JAVA_HOME_<major>_<ARCH>`; there is no `MAVEN_ARGS` code in `internal/shims`.
- Duplicate check: "MAVEN_ARGS", "ntp", "show-download-progress" on sankalphs/lci and Sathvikar01/lci: none.

## 2. setup-java@v6: invalid boolean `show-download-progress` / `cache-jdk` passes; GitHub fails the step (false green)

- OS: both. Severity: medium (false green). lci 5b2d0a9.
- v6 reads these inputs with its own `getBooleanInput` (`src/util.ts`): trimmed, case-insensitive `true`/`false`,
  empty = default, anything else throws `Invalid value '<v>' for boolean input '<name>'. Expected 'true' or 'false'.`
  `cache-jdk` is read in `isJdkCacheEnabled` during the main step (uncaught error, Node exits 1).
- Same fixture/run as finding 1:

```yaml
- uses: actions/setup-java@v6
  with: { distribution: temurin, java-version: '21', show-download-progress: 'yes' }
- uses: actions/setup-java@v6
  with: { distribution: temurin, java-version: '21', cache-jdk: 'maybe' }
```

- Expected (GitHub): both steps fail: `##[error]Invalid value 'yes' for boolean input 'show-download-progress'...` and
  `Error: Invalid value 'maybe' for boolean input 'cache-jdk'...`.
- Actual (lci): both steps succeed with no warning.
- Matching: `set-default: 'False'` (v6 accepts, lci too); `show-download-progress: ' TRUE '` (both accept);
  `show-download-progress: 'yes'` on v5 (v5 reads it loosely: GitHub sets `-ntp`, so only finding 1 applies).
  `cache-read-only: 'maybe'` fails only in GitHub's post step as a warning (job green), so no gap.
- Likely cause (checkout a3405dea): the shim validates `set-default` only (`javaSetDefault`, `internal/shims/setup.go:1863`).
- Duplicate check: #361 (setup-python/setup-go empty booleans) is the same class for other actions; Sathvikar01/lci#672
  (closed) covered cache names/dependency files only. Could be a comment on #361, but the inputs and the action differ.

## 3. setup-java shim: `cache-primary-key` output is empty; a later actions/cache step with that key fails

- OS: both. Severity: medium (false red for a documented composition pattern). lci 5b2d0a9.
- setup-java v5 (checked at v5.7.0) and v6 output `cache-primary-key` = `setup-java-${RUNNER_OS}-${arch}-<pm>-<hashFiles(patterns)>`. The
  action.yml says it is for "composing with actions/cache or actions/cache/restore across jobs". It is empty only when
  caching is off or the cache service is unavailable.
- Minimal fixture `fixtures/wf-min-javakey` (job `key`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47990721631

```yaml
- uses: actions/checkout@v4
- id: sj
  uses: actions/setup-java@v6
  with: { distribution: temurin, java-version: '21', cache: maven }   # repo has pom.xml
- env:
    K: ${{ steps.sj.outputs.cache-primary-key }}
    WANT: setup-java-${{ runner.os }}-x64-maven-${{ hashFiles('**/pom.xml', '**/.mvn/wrapper/maven-wrapper.properties', '**/.mvn/extensions.xml') }}
  run: echo "DIFF::pkey_is_hashfiles=$([ "$K" = "$WANT" ] && echo yes || echo no)"
- id: restore
  continue-on-error: true
  uses: actions/cache/restore@v4
  with: { path: ~/.m2/repository, key: '${{ steps.sj.outputs.cache-primary-key }}' }
```

- Expected (GitHub, both OSes): key set and equal to the `hashFiles` form (`pkey_is_hashfiles=yes`); the restore step
  succeeds (cache miss).
- Actual (lci, Windows and WSL): key empty; the restore step fails `##[error]input key is required`.
- Note: lci cannot know the key's cache state, but the key is pure computation (same `hashFiles` lci already has).
  `cache-hit=false` is ADR 0041/0086 design; the empty key is not covered by that ADR.
- Likely cause (lines from the `D:\Coding\lci` checkout, main a3405dea, not the tested 5b2d0a9): `internal/shims/setup.go:765-775` sets only `cache-hit` for java.
- Duplicate check: "cache-primary-key" finds #156/#321 (actions/cache shim only) and fork issues on the cache shim; none
  for setup-java.

## 4. setup-java shim: a failed dependency-file check drops the outputs and env that GitHub sets before it fails

- OS: both. Severity: low (only matters under `continue-on-error`). lci 5b2d0a9.
- setup-java installs the JDK, sets `distribution`/`version`/`path` outputs, `JAVA_HOME`, `JAVA_HOME_<major>_X64`,
  PATH and `MAVEN_ARGS`, and only then restores the cache. When no dependency file matches it fails, but the earlier
  outputs and env stay.
- Minimal fixture `fixtures/wf-min-javakey` (job `failed-cache`, repo without gradle files), same run 47990721631:

```yaml
- id: sj
  continue-on-error: true
  uses: actions/setup-java@v6
  with: { distribution: temurin, java-version: '21', cache: gradle }
- run: echo "DIFF::path_set=${{ steps.sj.outputs.path != '' }} JAVA_HOME=$JAVA_HOME"   # abridged; fixture prints path/version/distribution/JAVA_HOME vs JH0
```

- Expected (GitHub): step fails (`No file in ... matched to [...]`); `path`, `version` set, `distribution=Temurin-Hotspot`,
  `JAVA_HOME` = path (it was `/usr/lib/jvm/temurin-25-jdk-amd64` on Linux and the 17 JDK on Windows before the
  step, so the action exported it), `MAVEN_ARGS=-ntp`. (`JAVA_HOME_<major>_X64` is preset on the image: not compared.)
- Actual (lci): same failure and message, but `path`/`version`/`distribution` empty and no `MAVEN_ARGS`. That lci
  also skips the `JAVA_HOME`/PATH export follows from the source (the marker stopped at `nopath`), not from a marker.
  Same in `wf-javacache` steps s11, s12, s13, s16, s18, s26 (run 47990411002).
- Likely cause (lines from the `D:\Coding\lci` checkout, main a3405dea, not the tested 5b2d0a9): `internal/shims/setup.go:766-768` `return nil, err` on `checkJavaCache` discards `res`.
- Scope (unverified on GitHub): `internal/shims/setup.go:725-731` uses the same `return nil, err` for setup-node/setup-python cache-dependency failures, so their `node-version`/`python-version`/`python-path` outputs and PATH are likely dropped too (the actions set them before the cache step).
- Duplicate check: "setup-java outputs failure", "outputs failed cache", "node-version output fails", "python-path cache fails", "drops outputs" on both repos: none (Sathvikar01/lci#672 added the check itself).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wf-ruby (run 1, shared workspace) | MATCH (ubuntu-only, skipped) | 19 diffs: shared workspace (design) | 47989218306 |
| wf-ruby (`--isolate`) | MATCH (skipped) | MATCH (node-action exit-code artifact only) | 47989779392 |
| wf-cmake (run 1) | setup-msys2 fails: host `HOME` (environment) | diffs: shared workspace (design) | 47989224047 |
| wf-cmake (`--isolate`, HOME unset) | 3 diffs: image gcc on PATH, unnormalized marker, GitHub-masked line | MATCH | 47989785274 |
| wf-php | MATCH (skipped) | 1 diff: `composer_home` (image has `~/.composer`) | 47990417011 |
| wf-javacache | findings 1-4 (+ cache-hit design) | findings 1-4 | 47990411002 |
| wf-min-javaargs | findings 1, 2 | findings 1, 2 | 47990716408 |
| wf-min-javakey | findings 3, 4 | findings 3, 4 | 47990721631 |
| wf-java (run 1) | host out of memory (JVM `hs_err`, paging file) + finding 1 | finding 1; GitHub `./mvnw -v` failed once (download flake) | 47990973545 |
| wf-java (Windows rerun; GitHub job rerun 147223911035) | finding 1 only (`MAVEN_ARGS`) | finding 1 only (GitHub rerun gives the lci values) | 47990973545 attempt 2 |

Logs: `findings/out_wf_1.log` … `out_wf_6.log`. 7 fixtures, 10 compares (wf-java Windows run twice).

## Comment candidates

- **#161** (remote JS actions get no toolkit cache service): two more actions. `ruby/setup-ruby@v1` with
  `bundler-cache: true` and `msys2/setup-msys2@v2` (default `cache: true`) log
  `::warning::Failed to restore: getCacheEntry failed: Cache Service Url not found` and `Failed to save: reserveCache
  failed: ...` on lci (annotations GitHub does not make); the steps still pass and install everything, so outcomes match
  (wf-ruby run 47989779392, wf-cmake run 47989785274).

## Notes

- State before WF started (2026-12-08): Windows `~/.m2`, `~/.gradle` exist; no Composer dirs; no `C:\hostedtoolcache`,
  no `C:\tools`. WSL `~/.m2`, `~/.gradle` exist; no `~/.composer`, `~/.config/composer`, `~/.cache/composer`, `~/.gem`,
  `~/.bundle`; no `/opt/hostedtoolcache`. WSL has ruby, rake, php, cmake, gcc, make, mvn (apt, from child s); no ninja,
  clang, bundle, composer. Windows has cmake/ninja (pip), mvn, java; no gcc/ruby/php.
- lci toolcache (Windows) at start: Leiningen _lci clj-kondo dart deno go julia just node python sbt task zig.
- WSL changes made by WF (as root): created `/opt/hostedtoolcache` (owner sankalp) so setup-ruby can install its
  prebuilt rubies; `apt-get install ninja-build clang` (after `dpkg --configure -a` and `apt-get -f install`: dpkg was left interrupted with
  half-configured clang-21 packages); `php8.5-xml`/`php8.5-mbstring` could not be installed (version skew in the
  archive), so no phpunit; `/usr/local/bin/composer` (composer.phar 2.11.3, sha256 checked). `composer --version`
  created `~/.cache/composer` and `~/.config/composer` (did not exist before; delete at the end).
- Windows `~/.m2/wrapper/dists` held only `apache-maven-3.9.6` before; WSL had no `~/.m2/wrapper`. WSL `~/.gradle`
  had no `init.d`.
- Cleanup done (2026-12-08): WSL `/opt/hostedtoolcache`, `~/.cache/composer`, `~/.config/composer`, `~/.m2/wrapper`,
  `~/.bundle` (24 MB, made by bundler), `/usr/local/bin/composer`, `~/difftest-work/fx_wf-*` removed. Windows
  `%LOCALAPPDATA%\lci\toolcache\msys2-installer` (setup-msys2 cached its 43 MB installer there through
  `RUNNER_TOOL_CACHE`), `~/.m2/wrapper/dists/apache-maven-3.9.6/0f95e77…` (made by my mvnw), slot
  `%TEMP%\lci-slots\27eb371d7543e31d`, `%TEMP%\lci-difftest-work\fx_wf-*` removed. MSYS2 itself was in the leg's
  `RUNNER_TEMP` (gone).
- Left behind: WSL apt packages `ninja-build`, `clang` (clang-21) and the dpkg repair; lci remote action cache entries
  `msys2/setup-msys2` (both hosts, Windows only ran it) and `ruby/setup-ruby` refs; Maven/Gradle/JUnit artifacts in the
  pre-existing `~/.m2/repository` and `~/.gradle/caches` on both hosts; `fx/wf-*` branches on sankalphs/lci-difftest.
  No GitHub secret, variable or environment was created.
- Only harness run 2 (wf-ruby + wf-cmake) was started with `HOME` unset (see Ruled out, setup-msys2); runs 3-6 kept the host `HOME`.
- Not tested: gradle/actions/setup-gradle (zm covered it), phpunit (no php xml/mbstring in WSL), setup-java `problem-matcher: true` (#96), Ruby and PHP on Windows (setup-ruby refuses the host OS; setup-php has host side effects), clang on Windows.
- setup-php is not run: on Linux it calls `sudo` and hangs (#208, see yl.md); on Windows `win32.ps1` writes the user
  PATH in `HKCU:\Environment`, `$PSHOME\Profile.ps1` and can install VC++ redistributables (host side effects).

## Checked and matching

- **Ruby, setup-ruby@v1 (remote action), Linux** (wf-ruby, run 47989779392; GitHub ubuntu-latest is ubuntu-26.04 too):
  ruby 3.3/3.4 from `/opt/hostedtoolcache/Ruby/<v>/x64`, `.ruby-version` default, `bundler-cache: true` (bundler 2.6.9
  from `BUNDLED WITH`, `.bundle/config` `BUNDLE_PATH`/`BUNDLE_DEPLOYMENT`, `vendor/bundle` gems), `working-directory`,
  Gemfile without lock (`bundle lock` makes it), lock with only `x86_64-darwin-22` (setup fails on both), `bundler: none`,
  unknown version 9.9 (fails, same error), PATH cleanup of an earlier GITHUB_PATH entry with `ruby` in its name, minitest
  failure (`rake test` rc 1, summary), rspec failure (summary, rc 1), `rake nosuchtask`, gem not in bundle. All markers
  and outcomes match with `--isolate`.
- **C/C++ CMake, Linux** (wf-cmake, run 47989785274): gcc and clang × Ninja and Unix Makefiles, `-Werror` leg
  (build fails), syntax-error leg (build fails), ctest summary/failed list, `--output-junit` counts, `-L fast`,
  WILL_FAIL, PASS_REGULAR_EXPRESSION, compile_commands.json, exit 7. MATCH with `--isolate`.
- **C/C++ Windows via msys2/setup-msys2@v2 (remote action, MinGW UCRT64 gcc/cmake/ninja)**: `shell: msys2 {0}`
  custom shell, MSYSTEM, `/ucrt64/bin` tools, minimal PATH, `msys2-location` under `RUNNER_TEMP`, gcc -dumpmachine,
  CMake/Ninja build, ctest (50%, 2 failed), exit 3 through the msys2 shell, pwsh step after it. All match (with host
  `HOME` unset, see Ruled out). Windows C/C++ is therefore covered without Visual Studio.
- **PHP, Linux, without setup-php** (wf-php, run 47990417011; GitHub image php+composer, WSL apt php 8.5 +
  composer.phar): `composer config cache-files-dir` as a step output into `actions/cache@v4` (key with
  `hashFiles('**/composer.json')`, restore-keys, cache-hit), `composer install` (psr/log into vendor, lock written,
  one dist zip in the cache dir), `composer validate` / `--strict` rc, `composer test` planted failure rc 1 + summary,
  script `exit(3)` rc, unknown script rc, `php -l` syntax error rc 255, `dump-autoload -o`, step outcomes. All match.
- **setup-java (wf-javacache)**: `cache: maven` default patterns in a subdir pom (v4/v5/v6), `cache: gradle` with only
  `gradle.properties` (v6 passes; v4/v5 fail: lci's `m >= 6` rule is right), `cache-dependency-path` no match / a
  directory / multi-line with one match / only `!` negation / leading-space line (fails on both) / surrounding blanks,
  `cache: sbt` without files, `cache-path`, `cache-dependency-path` without `cache`, `set-default: false`/`'False'` (v5,
  v6). Outcomes and `cache-hit` match (apart from findings 1-4).
- **Java builds (wf-java)**, both OSes, setup-java@v6 `cache: maven` / `cache: gradle`: Maven wrapper 3.3.4
  only-script (`./mvnw`, `mvnw.cmd` from bash on Windows) downloads Maven 3.9.6, `-B verify` with 2 planted JUnit
  failures, `-Dtest=CalcTest#testAdd` selection, surefire XML counts, unknown goal rc 1, `-DskipTests package` jar;
  Gradle wrapper 9.9.3 `test` (report XML 3 tests/2 failures), `--tests` filter, unknown task rc, a `gradlew` copy
  committed without the x bit (Linux rc 126, Windows Git Bash runs it). Everything matches except finding 1.
  Annotations equal (only Node 20 deprecation, #62/#99).
- Annotations (wf-ruby, wf-cmake): equal, except Node 20 deprecation (#62/#99) and the remote actions' toolkit cache
  warnings `Failed to restore/save: ... Cache Service Url not found` (#161).

## Ruled out

- **Matrix legs share one workspace without `--isolate`** (wf-ruby/wf-cmake run 1, 47989218306/47989224047): the
  second leg sees the first leg's `build/`, `vendor/bundle`, `.bundle/config` (configure with another generator fails,
  bundler config leaks to jobs without bundler-cache). Design (ADR 0040/0082, s.md). Rerun with `--isolate`: MATCH.
- **setup-msys2 on lci Windows fails: `keyring is not writable` / `database ... is not valid (PGP signature)`**
  (run 1). MSYS2 `/etc/profile` runs the first-start post-install scripts (pacman keyring init) only when `$HOME` does
  not exist. The harness starts lci from Git Bash, so the host `HOME=C:\Users\sanka` reaches the step (ADR 0032 host
  env pass-through); GitHub's Windows runner has no `HOME`, MSYS2 uses `/home/runneradmin`. With `HOME` unset for the
  harness (run 2) setup-msys2 passes and everything matches. HOME is not set in the user/machine registry, so a plain
  pwsh/cmd start of lci also works. Environment, not lci.
- `p.gcc_on_path` (pwsh step finds `gcc` on GitHub only): the windows-latest image has a MinGW gcc on PATH. Runner image.
- `m.shell` marker: my fixture printed an absolute temp path (not normalized). GitHub masked my `m.pwd` line as
  `m.***` (some masked value matched it); lci printed `ws`. Not compared.
- **wf-java run 1**: Windows legs died with `There is insufficient memory for the Java Runtime Environment` /
  `paging file is too small` (surefire "Corrupted channel", Gradle `:test FAILED`); host memory (2.6 GB commit free).
  Windows-only rerun matches. GitHub's Linux maven leg failed `./mvnw -v` with no output once (wrapper download); the
  job rerun (147223911035) gives exactly lci's values. Both are environment/flake.
- Ruby on the Windows host: not run (yl.md: setup-ruby `Could not find Windows version`; `findWindowsVersion` in
  setup-ruby `common.js` only accepts `Windows Server|NN Standard|Datacenter|Enterprise`, the host is Windows 11 Home).
- `composer_home` (wf-php): GitHub `~/.composer`, lci `~/.config/composer`. Composer uses `~/.composer` when that
  directory exists; the runner image has it. Runner image.
- setup-java `s24.hit` (`''` vs `false`): part of finding 2 (GitHub step crashed before it set outputs).
- `failing exit codes` for failed node actions (`badver`, `plat`): lci lists the action's exit 1, GitHub logs print no
  `Process completed` line for node actions. Harness artifact; step outcomes match.
