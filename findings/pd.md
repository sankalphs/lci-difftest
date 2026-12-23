# PD: new language shims (rust, .NET, Java download) and a polyglot repo

- lci main e0abca6, Linux only (Ubuntu 24.04, no container engine), against GitHub `ubuntu-latest`. Old build: 5b2d0a9.
- Area: ADR 0191 (dtolnay/rust-toolchain, setup-rust-toolchain, setup-dotnet), ADR 0171 and 0179 (setup-java), ADR 0192 (not testable, see below).
- Full issue texts: `findings/issues-pd.json` (made by `findings/pd_gen.py`). Annotation compare: `findings/pd_annot.py`.
- "(main only)": 5b2d0a9 has no rust or .NET shim. With `remote_actions: true` it runs the real action and gives the GitHub result. Without it the step is skipped with a gap.

## PD1 (main only) A second rust toolchain action in a job does not switch the toolchain: `dtolnay/rust-toolchain@stable`, then `@1.90.0`, still runs stable (false green MSRV check)

- Class: false green. Fixture `pd-min-rustswitch`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51239895021.
- Likely cause: `internal/shims/rust.go` `rustSelect`: `c.Host.Getenv("RUSTUP_TOOLCHAIN")` also returns the value that an earlier rust shim of the job exported. Only a value from another source should win.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-rustswitch` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD2 (main only) `rustup default` / `rustup override set` in a `run:` step after a rust toolchain action has no effect (RUSTUP_TOOLCHAIN from the shim wins)

- Class: false green. Fixture `pd-min-rustdefault`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51239901526.
- Likely cause: `internal/shims/rust.go` `rustSelect` (`res.Env["RUSTUP_TOOLCHAIN"]`); `dtolnayRust` checks for a toolchain file only when the action runs, and only in the workspace root.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-rustdefault` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD3 (main only) `dtolnay/rust-toolchain` pinned to a commit SHA (or `@refs/heads/stable`) without `toolchain:` fails with "'toolchain' is a required input" (false red)

- Class: false red. Fixture `pd-min-rustsha`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51239908176.
- Likely cause: `internal/shims/rust.go` `dtolnayRequest`: only the refs `stable`, `beta`, `nightly`, `clippy`, `miri` and `1.N[.P]` give a default. For another ref lci must read the default (or, for a release branch, the fixed toolchain) from the `action.yml` of that commit. Without a network, a gap is better than a failed step.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-rustsha` gives the GitHub result there (`@refs/heads/stable` is skipped with a gap). On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD4 (main only) Rust shims replace an env variable that the job sets to an empty value: `RUSTFLAGS: ""` becomes `-D warnings` (false red)

- Class: false red. Fixture `pd-min-rustempty`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51239915744.
- Likely cause: `internal/shims/rust.go` `setUnset`: `c.Host.Getenv(name) == ""`. The comment of the function names `[[ -z ${NAME+set} ]]`, which is another test. `dotnetUse` uses the same function for `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH`.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-rustempty` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD5 (main only) (low) setup-rust-toolchain shim: tags before v1.5.0 do not set `RUSTFLAGS=-D warnings` (false green), and tags before v1.7.0 let `toolchain:` win over a `rust-toolchain` file

- Class: false green. Fixture `pd-min-rustold`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51239922259.
- Likely cause: `internal/shims/rust.go` `setupRustEnv`: for a tag before v1.5.0 it skips `RUSTFLAGS`. These tags have no `rustflags` input, but they export `-D warnings` when `RUSTFLAGS` is not set. `setupRustToolchain`: `len(toolchains) == 0 && rustToolchainFile(dir) != ""` is the rule of v1.7.0 and later; v1.2.x to v1.6.0 read the file first, whatever `toolchain:` says.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-rustold` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD6 (main only) (low) A failed rust toolchain step drops the env and outputs that the action sets before it fails (`name`, `CARGO_HOME`, `RUSTFLAGS`, ...)

- Class: env/outputs differ. Fixture `pd-min-rustfail`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51239928712.
- Likely cause: `internal/shims/rust.go` `dtolnayRust` and `setupRustToolchain` return `nil, err` when `rustupStep` fails. #583 and #445 fixed the same class for setup-node, setup-python and setup-java with `res.Fail`.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-rustfail` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD7 (main only) setup-dotnet shim ignores `DOTNET_INSTALL_DIR`: `$DOTNET_INSTALL_DIR/dotnet` does not exist and `DOTNET_ROOT` is another directory (false red)

- Class: false red. Fixture `pd-min-dninstdir`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51240652922.
- Likely cause: `internal/shims/dotnet.go` `dotnetEnsure` / `dotnetInstall` always use `st.DotnetDir(arch)` or the root of the host SDK. ADR 0191 does not name the variable.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-dninstdir` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD8 setup-dotnet shim does not check `cache: true`: no lock file, an unmatched `cache-dependency-path` or a missing NuGet folder pass, and `cache-hit` is empty

- Class: false green. Fixture `pd-min-dncache`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51240659058.
- Likely cause: `internal/shims/dotnet.go` `dotnetNotes`. The setup-node, setup-python and setup-java shims do these checks (`checkCacheDeps`, `cachePost`) and set `cache-hit`; #57 has the post-step case for pip.
- Not main only: lci 5b2d0a9 with `remote_actions: true` runs the real action, which gets no cache service there and skips these checks too.

## PD9 (main only) setup-dotnet shim passes invalid Boolean inputs (`cache: "yes"`, `skip-lts-prepass: "1"`, `check-latest: "no"`) and `source-url` without `NUGET_AUTH_TOKEN`; GitHub fails the step (false green)

- Class: false green. Fixture `pd-min-dnbool`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51240665556.
- Likely cause: `internal/shims/dotnet.go`: `dotnetNotes` compares `cache` with `"true"`, `dotnetInstall` compares `skip-lts-prepass` with `"true"`, `check-latest` is never read, and `dotnetNotes` does not look at `NUGET_AUTH_TOKEN`. Same class as #361, #362, #353 and #443 (`actionBool` exists for this).
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-dnbool` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD10 (main only) setup-dotnet shim applies v5.3/v5.4 rules to v4: `dotnet-version: latest` passes, `dotnet-quality: validated` and a short `sdk.version` with `rollForward` fail, `latestMinor` changes the version

- Class: false green and false red. Fixture `pd-min-dntags`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51240671781.
- Likely cause: `internal/shims/dotnet.go` `setupDotnet` (`latest`, `dotnetQualities`), `dotnetGlobalJSON` and `dotnetResolve` do not look at `c.Uses`.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-dntags` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap. The job `quality` could not be compared: on the test host `aka.ms`, which this quality needs, is blocked.

## PD11 (main only) setup-dotnet shim: `latest`, `LTS` and `8.0.x` take an old SDK that an earlier step or run left in the tool cache; GitHub installs the newest

- Class: other version, no warning. Fixture `pd-min-dnchannel3`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51241925354.
- Likely cause: `internal/shims/dotnet.go` `dotnetMatch`: for `latest` it returns true for every SDK, for `LTS`/`STS` for every LTS/STS major. `dotnetPick` then stops the install in `dotnetEnsure` and `dotnetInstall`. setup-dotnet resolves a channel online on each run (`check-latest` is `true` by default from v6.1.0; the older tags always do it).
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-dnchannel3` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD12 (main only) (low) setup-dotnet shim: a `global.json` with unquoted keys or single quotes fails the step; the action reads the file with JSON5 (false red)

- Class: false red. Fixture `pd-min-dnjson5`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51242983974.
- Likely cause: `internal/shims/dotnet.go` `dotnetGlobalJSON`: `jsonComments` removes comments and trailing commas, then `encoding/json` reads the rest.
- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `pd-min-dnjson5` gives the GitHub result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.

## PD13 (low) Problem matchers of the .NET and Rust shims do not follow the tag: setup-dotnet before v5.4.0 gets the v5.4.0 `csc` matcher, setup-rust-toolchain v2 has no `rust-panic`, tags before v1.6.0 get no matcher

- Class: annotations differ. Fixture `pd-min-matchers`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51240684150.
- Likely cause: `internal/runner/matcher.go` `shimMatchers` always adds `matchers/csc.json` (the v5.4.0 file) and `matchers/rust.json` (the v1.17.0 file; v2.0.0 added the owner `rust-panic`). `internal/shims/rust.go` sets `NoMatchers` for tags before v1.6.0. These tags have no `matcher` input, but they always add the matchers.
- 5b2d0a9 could not be compared: its `result.json` has no annotations. With `remote_actions: true` its log shows that the action adds its own matcher file.

## PD14 (low) setup-java `java-version: latest` passes on `@v4`/`@v5` (GitHub fails), and on `@v6` it runs the host JDK, not the newest Temurin

- Class: false green. Fixture `pd-min-javalatest`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51240979082.
- Likely cause: `internal/shims/version.go` `MatchVersion` treats `latest` as an alias for java at every tag (`MatchUnknown` with a note). setup-python has the opposite rule since #486 (`latest` is a mismatch). `internal/shims/toolchain.go` `CanDownload` gives false for it, so ADR 0171 never downloads.
- Not main only: lci 5b2d0a9 gives the same result.

## PD15 setup-java with a list of versions (`java-version: |` 22, 23) provides only the last JDK: `JAVA_HOME_22_X64` is not set, although lci can now download it

- Class: false red, with a gap (enhancement). Fixture `pd-min-javalist2`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51241581364.
- Likely cause: `internal/shims/setup.go` `setup`: `fromCache` runs for `spec` (the last version) only; `earlier` is only compared.
- lci 5b2d0a9 gives the same result (it had no JDK download).

## Comment candidate

- #55 (closed): `java-package: jre` and an unknown package give a JDK, `findings/pd_c55.md`, fixture `pd-min-javajre`.

## Fixtures

| fixture | GitHub run | result |
|---|---|---|
| pd-rust1 | https://github.com/sankalphs/lci-difftest/actions/runs/51238869525 | cargo test/clippy/fmt failures, cross target, pins match; PD1 to PD4 |
| pd-rust2 | https://github.com/sankalphs/lci-difftest/actions/runs/51239124280 | inputs and outputs of v1/v2 match; PD1, PD4, PD5, PD6 |
| pd-dotnet1 | https://github.com/sankalphs/lci-difftest/actions/runs/51239691115 | xunit failure, warnings as errors match; PD7 to PD11, PD13 |
| pd-dotnet2 | https://github.com/sankalphs/lci-difftest/actions/runs/51241736735 | global.json, lists, channels, architecture; PD11, PD12, and two design cases |
| pd-java1 | https://github.com/sankalphs/lci-difftest/actions/runs/51240138096 | Maven JUnit failure in a 11/17/25 matrix, version files match; PD14, PD15, #55 |
| pd-poly | https://github.com/sankalphs/lci-difftest/actions/runs/51241589310 | MATCH: python, go, node, rust, java matrix with `needs` and artifacts, planted failures |
| pd-min-rustrace | https://github.com/sankalphs/lci-difftest/actions/runs/51240968295 | MATCH: 4 parallel jobs install one toolchain; 5 more cold lci runs gave the same result |
| pd-min-dnchannel | https://github.com/sankalphs/lci-difftest/actions/runs/51240678676 | MATCH only because a newer SDK was in the tool cache; replaced by pd-min-dnchannel3 |
| pd-min-javajre | https://github.com/sankalphs/lci-difftest/actions/runs/51242990744 | #55 |
| pd-min-rustswitch | https://github.com/sankalphs/lci-difftest/actions/runs/51239895021 | PD1 |
| pd-min-rustdefault | https://github.com/sankalphs/lci-difftest/actions/runs/51239901526 | PD2 |
| pd-min-rustsha | https://github.com/sankalphs/lci-difftest/actions/runs/51239908176 | PD3 |
| pd-min-rustempty | https://github.com/sankalphs/lci-difftest/actions/runs/51239915744 | PD4 |
| pd-min-rustold | https://github.com/sankalphs/lci-difftest/actions/runs/51239922259 | PD5 |
| pd-min-rustfail | https://github.com/sankalphs/lci-difftest/actions/runs/51239928712 | PD6 |
| pd-min-dninstdir | https://github.com/sankalphs/lci-difftest/actions/runs/51240652922 | PD7 |
| pd-min-dncache | https://github.com/sankalphs/lci-difftest/actions/runs/51240659058 | PD8 |
| pd-min-dnbool | https://github.com/sankalphs/lci-difftest/actions/runs/51240665556 | PD9 |
| pd-min-dntags | https://github.com/sankalphs/lci-difftest/actions/runs/51240671781 | PD10 |
| pd-min-dnchannel3 | https://github.com/sankalphs/lci-difftest/actions/runs/51241925354 | PD11 |
| pd-min-dnjson5 | https://github.com/sankalphs/lci-difftest/actions/runs/51242983974 | PD12 |
| pd-min-matchers | https://github.com/sankalphs/lci-difftest/actions/runs/51240684150 | PD13 |
| pd-min-javalatest | https://github.com/sankalphs/lci-difftest/actions/runs/51240979082 | PD14 |
| pd-min-javalist2 | https://github.com/sankalphs/lci-difftest/actions/runs/51241581364 | PD15 |

## Ruled out

- `RUSTUP_TOOLCHAIN` wins over a toolchain file in a subdirectory; `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false`; `workloads` gives only a note (GitHub fails for an unknown workload): ADR 0191.
- setup-rust-toolchain `cache` (rust-cache) is not run: ADR 0191.
- A version that does not exist (.NET 9.0.999, Java 17.0.99): lci goes on with a version-mismatch gap, GitHub fails: ADR 0041 / 0171.
- `java-version: 27-ea` runs the host JDK with a warning and a gap: ADR 0171 (GA only).
- failures[].exit_code -1 against 1 for a failed action step: known, #494.
- pd-dotnet2 `x` and a global.json with no `sdk`: other version for the same cause as PD11.

## Not verified

- Python stdlib test packages (ADR 0192): www.python.org is refused on the test host. Not tested at all.
- Gradle wrapper with a planted failure: downloads.gradle.org is refused. No Gradle build was run.
- ci.dot.net, aka.ms and sh.rustup.rs are refused: setup-dotnet used its fallback, `dotnet-quality` other than `ga` was not downloaded, install of rustup itself was not tested.
- PD10 job `quality` could not be compared on 5b2d0a9 (aka.ms). PD13 could not be compared on 5b2d0a9 (its result.json has no annotations).
- Tags between the ones that were run (setup-dotnet v5.0 to v5.3, setup-rust-toolchain v1.0 to v1.3): from the action sources only. setup-dotnet v1 and v2 and setup-java v1 to v3 were not run.
- dtolnay `@nightly`, `@beta`, `@miri`: not run (`@master` with `toolchain:` was run and matches). Maven files by tag (ADR 0179): not run.
- Windows, macOS and arm64: not checked.

## Auxiliary branches and tags

- STILL THERE, to delete: `fx/pd-min-javalist` and `fx/pd-min-dnchannel2` (first drafts of pd-min-javalist2 and pd-min-dnchannel3). The API delete was refused (HTTP 403). No tags.
