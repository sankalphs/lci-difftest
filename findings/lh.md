# LH: .NET and JVM code bases with planted bugs, lci main e0abca6

Linux only (Ubuntu 24.04, JDK 21, Maven 3.9.11, .NET SDK 8.0.428 and, downloaded by lci, 10.0.405). Compared with real GitHub runs: conclusions of jobs and steps, exit codes, `DIFF::` lines, annotations, artifact names.
Tools: `lh_gen.py` (makes the fixtures of a project from one source folder and a file with the bugs), `lh_run.py` (modes and comparison), `lh_gh.py` (prints a GitHub result). They need `LH_BASE`, `LH_DOTNET`, `DT_HOME`, `DIFFTEST_WORK` and `LCI`.

## Findings

| key | what | class | GitHub run | 5b2d0a9 |
|---|---|---|---|---|
| lh1 | Java ignores `TMPDIR`: legs and runs share `/tmp`, and Java and the other tools of one job have two temp folders | false red | 51538545027 | same (the part with two folders was not checked) |
| lh2 | setup-dotnet without `global.json`: GitHub runs the newest SDK of the image (11.0), lci the requested 8.0 | false green and false red | 51538754194 | same result, but with a gap |
| lh3 | the lock of `--hosted` is in `TMPDIR`, the folder that it protects in `~/work` | low; false red, files of the wrong run | 51543724452 | same |

| comment | what |
|---|---|
| lh_c1189 | `dotnet nuget add source`: second run red, token in plain text in the user's `NuGet.Config`, after `--hosted` each `dotnet restore` of the user fails |
| lh_c1098 | `dotnet user-secrets` are read by `WebApplicationFactory` tests: false green |
| lh_c1266 | NuGet package that is not in git, wrong wrapper checksum of Maven and Gradle: false green from the user's caches |
| lh_c1230 | Maven `target/classes`: renamed resource (false green), run after a pom fix stays red without a warning |
| lh_c1211 | MSTest runner socket: too long with a `TMPDIR` over about 52 characters (main only) |
| lh_c1252 | what `failures[].tail` holds for .NET tools |

## Projects

`a` is the green state, the other letters hold the bugs. Modes: I `--isolate --no-cache`; H `--hosted --no-cache`; D default with the leg cache: a, b, `--failed`, a with `--failed`, the other letters, a with `--failed`, a; F default without cache: b, a with `--failed` (the fix), c, a with `--failed`; FI the same as F for b with `--isolate`.

| project | GitHub runs | jobs per run |
|---|---|---|
| `lh-dnshop`: solution with class library (net8.0, netstandard2.0), F#, source generator, minimal API with EF Core sqlite, worker; global.json, central package versions, lock files, local tools, trx, coverlet threshold, `dotnet format`, single file, pack and use in a second job | a 51539333647, b 51539340097, c 51539347302 | 9 |
| `lh-tst`: NUnit, MSTest runner, xunit v3, trimmed self-contained tool | a 51548309361, b 51548317318, c 51548323473 | 4 |
| `lh-net10`: `.slnx`, .NET 10, `dotnet test` with Microsoft.Testing.Platform, file-based app | a 51544949367, b 51544955069 | 2 |
| `lh-boot`: Spring Boot, 2 modules, Maven wrapper, surefire tags, failsafe, MapStruct, jacoco, enforcer, spotless, reproducible jar | a 51537491107, b 51538331013, c 51538339590, d 51537513685 | 6 |
| `lh-svc`: Quarkus and Micronaut, uber jars started in a second job | a 51540642344, b 51540651216, c 51540656016 | 3 |

## Bug by mode

"=" the same as GitHub; "K" a difference that is known or that an ADR names; "-" not run.

| project | bug | GitHub | I | H | default, after other commits |
|---|---|---|---|---|---|
| dnshop b | package version raised, lock file not | `build`, `pack` red | = | = | = |
| dnshop b | `appsettings.testing.json` (letter case) | `test (Api)` red | = | = | = |
| dnshop b | wrong limit in F# | `test (Rules)` red | = | = | = |
| dnshop b | the quality job lost its build step; bad indent | `format` red | = | = | step red, IDE0005 annotation missing in one run (K #1230) |
| dnshop b | new code without a test | `coverage gate` red | = | = | = |
| dnshop b | model changed, no migration | `migrations` red | = | = | = |
| dnshop b | worker reads a file by its source path | not found by any side (the file is there) | = | = | = |
| dnshop c | `shipping.fs` (letter case) | `test (Rules)`, `test (Api)` red | = | = | = |
| dnshop c | test needs a variable of one machine | `test (Core)` red | = | = | = |
| dnshop c | embedded file only in Debug | `consume` 134 | **green** (K #1188) | **green** (K #1188) | **green** (K #1188) |
| dnshop c | unused variable, wrong type | `build`, `worker` red | = | = | = |
| dnshop c | unused `using` after a failed build | `format` red | = | = | **green** (K, leftover `bin/`) |
| tst b | year in place of ISO year | `nunit` red | = | = | = |
| tst b | number format of the machine | green on all sides (invariant culture) | = | = | = |
| tst b | `Data.txt` (letter case) | `xv3` red | = | = | = |
| tst b | reflection in a trimmed tool | `trimmed` red | = | = | = |
| tst c | local time in place of UTC | green on all sides (UTC) | = | = | = |
| tst c | path relative to the repository | `xv3` red | = | = | = |
| tst c | category name with another case, so the slow test runs | `nunit` red | = | = | = |
| tst c | test data with a decimal comma; unused variable | `mstest`, `trimmed` red | = | = | = |
| net10 b | `test.runner` missing in global.json; script without x bit | both jobs red (1, 126) | = | - | = |
| boot b | `application-IT.yml` (letter case), wrong check digit, unformatted record, artifact pattern | `verify`, `core`, `style` red | = | = | = (extra files in `git status`, K) |
| boot c | wrapper version below the enforcer rule | `verify`, `core`, `jar`, `rules` red | = | = | = (old reports uploaded, K) |
| boot d | annotation processor missing | `verify` red | = | = | red; **the fixed commit after it stays red** (comment #1230) |
| boot d | test class with a name that surefire does not take | not found by any side | = | = | = |
| svc b | profile `%tests`, missing `@Serdeable` | both legs red | = | = | = |
| svc c | `Application.yml` (letter case) | `micronaut` red | = | = | **green** (comment #1230) |
| svc c | sum replaced by the last value | `quarkus` red | = | = | = |

The only other difference in I and H: the warning "No files were found with the provided path" of upload-artifact is missing (K #1042).

Fix loop (F and FI): `run --failed` on the fixed commit selected the right jobs and was green for dnshop, tst, boot (b, c) and svc. It stayed red only for boot d in the default mode.

Two runs one after the other: same result, apart from the fixtures of lh1 and `lh_c1189`. The hash of the dnshop DLL and of the boot jar is the same on GitHub and in lci (I, H).

## Small fixtures that match

- `lh-ghlogger` (51542753338): GitHubActionsTestLogger, ReportGenerator from a tool manifest, summary: annotations with path and line are equal.
- `lh-gitver` (51538683466): MinVer, Nerdbank.GitVersioning, GitVersion, git-commit-id (JGit and native), depth 0 and 1: `--isolate` equal. In the default mode the commits that the test itself makes move the branch of the user, and the next checkout fails with a clear text; documented.
- `lh-min-msbnode` (51538819145): lci stops the MSBuild nodes of a leg at its end. In 4 runs with `--parallel 2` the other leg did not reuse them (the reason was not looked for), so the case of #1080 did not show.
- `lh-min-srcurl` (51540517099): setup-dotnet `source-url` with a token: GitHub adds the feed, lci only prints a note. ADR 0191 and #902 say so. Both runs are green.

## Not verified

- sbt, Mill, Leiningen: repo.scala-sbt.org and repo.clojars.org are refused, and Maven Central answered 404 or 429 now and then. Gradle projects with dependencies (Kotlin, ktlint, detekt, catalog, checkstyle): the same 404 and 429 broke each build here; only `./gradlew --version` was compared.
- `dotnet new install` of a template: the search host of nuget.org is refused here (GitHub: green, 51542871061).
- Native AOT publish (size), two setup-dotnet versions in one tool cache, setup-java with zulu or microsoft, several JDKs with toolchains (known: #1227, `nq.md`), Windows, macOS.
- The line `VSTEST_ARTIFACTS_DIRECTORY environment variable was not found` is printed here also without lci and not on GitHub with the same SDK version; the reason was not found.

## Filing (orchestrator)
- #1436-#1438 (lh1 #1436, lh2 #1437, lh3 #1438). Comments #1098, #1189, #1211, #1230, #1252, #1266. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones. lh1: the part report passes on 5b2d0a9 without a TMPDIR in the shell (checked by the orchestrator, text corrected).
