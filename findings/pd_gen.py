#!/usr/bin/env python3
"""PD: write findings/issues-pd.json from the texts below (python3 findings/pd_gen.py)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
VER = '- Versions: lci main e0abca6, Linux (Ubuntu 24.04), against GitHub `ubuntu-latest`. Windows and macOS not checked.\n'
OLD = ('- (main only): lci 5b2d0a9 has no shim for this action. With `remote_actions: true` it runs the real action, and `{fx}` gives the GitHub '
       'result there. On main the shim is used also with `remote_actions: true`. Without `remote_actions`, 5b2d0a9 skips the step with a gap.\n')


def repro(fx):
    return (f'\n\n## Reproduce\n\n- Harness, from a clone of https://github.com/sankalphs/lci-difftest: `python3 harness/linux_host.py all {fx}` '
            f'(pushes `fixtures/{fx}` to `fx/{fx}`, runs lci and GitHub, writes `out/{fx}/report.md`).\n'
            f'- By hand: `git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest r && cd r && git branch --unset-upstream && '
            f'git update-ref -d refs/remotes/origin/fx/{fx} && lci run --json --os-policy strict --no-cache` '
            '(use a private HOME and RUSTUP_HOME).\n')


I = []


def add(fx, title, body, label='bug'):
    I.append({'key': f'pd{len(I) + 1}', 'fx': fx, 'title': title, 'body': body + VER, 'label': label, 'repro': repro(fx)})


add('pd-min-rustswitch',
    '(main only) A second rust toolchain action in a job does not switch the toolchain: `dtolnay/rust-toolchain@stable`, then `@1.90.0`, still runs stable (false green MSRV check)',
    f'''The rust shims select the toolchain with `RUSTUP_TOOLCHAIN`. The second action in the job sees the value that the first one set, takes it for a value of the job env, and keeps it.

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: dtolnay/rust-toolchain@stable
  - run: cargo build
  - uses: dtolnay/rust-toolchain@1.90.0      # MSRV
  - run: rustc -V
  - run: cargo build                         # planted: Duration::from_mins needs 1.91
```

- Expected (GitHub, {RUN}51239895021): `rustc -V` is 1.90.0 after the second action, and the last `cargo build` fails with exit code 101. The same for two steps of `actions-rust-lang/setup-rust-toolchain@v1` (job `setuprust`).
- Actual (lci): `rustc -V` is 1.100.1 (stable), both jobs are green, exit 0, `ok: true`. The second step logs `RUSTUP_TOOLCHAIN is stable in the job env, so it selects the toolchain, not 1.90.0, as on GitHub`, which is not true here: on GitHub nothing sets that variable.
- Also seen in `pd-rust1` (job `two`, {RUN}51238869525) and `pd-rust2` (job `v2list`: `stable, 1.90.0`, then `stable`, {RUN}51239124280).
- Likely cause: `internal/shims/rust.go` `rustSelect`: `c.Host.Getenv("RUSTUP_TOOLCHAIN")` also returns the value that an earlier rust shim of the job exported. Only a value from another source should win.
- Not ADR design: ADR 0191 keeps "a `RUSTUP_TOOLCHAIN` of the job env", because it wins on GitHub too.
''' + OLD.format(fx='pd-min-rustswitch'))

add('pd-min-rustdefault',
    '(main only) `rustup default` / `rustup override set` in a `run:` step after a rust toolchain action has no effect (RUSTUP_TOOLCHAIN from the shim wins)',
    f'''After `dtolnay/rust-toolchain` the shim leaves `RUSTUP_TOOLCHAIN=stable` in the env of all later steps. This variable wins over `rustup default`, `rustup override set` and a `rust-toolchain` file, so a later step cannot change the toolchain. On GitHub the action only runs `rustup default`.

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: dtolnay/rust-toolchain@stable
  - run: rustup toolchain install 1.90.0 --profile minimal && rustup default 1.90.0   # or: rustup override set 1.90.0
  - run: rustc -V
  - run: cargo build        # planted: Duration::from_mins needs 1.91
```

- Expected (GitHub, {RUN}51239901526): `rustc -V` is 1.90.0 and `cargo build` fails with 101 (jobs `default`, `override`). Job `file` (a step writes `rust-toolchain` with 1.90.0 after the action): the same.
- Actual (lci): 1.100.1 in all three jobs, all green, exit 0. No note and no gap.
- Likely cause: `internal/shims/rust.go` `rustSelect` (`res.Env["RUSTUP_TOOLCHAIN"]`); `dtolnayRust` checks for a toolchain file only when the action runs, and only in the workspace root.
- ADR 0191 names one limit of this design (the variable wins over a `rust-toolchain` file in a subdirectory). It does not name later `rustup default` / `rustup override set` commands. A possible way that does not touch the user's default: a private rustup `settings.toml` for the job, or a note when a later step runs `rustup default` or `rustup override`.
''' + OLD.format(fx='pd-min-rustdefault'))

add('pd-min-rustsha',
    "(main only) `dtolnay/rust-toolchain` pinned to a commit SHA (or `@refs/heads/stable`) without `toolchain:` fails with \"'toolchain' is a required input\" (false red)",
    f'''The action has a branch for each toolchain, and each branch has its own default for `toolchain`. A SHA pin of the `stable` branch, with the branch name in a comment, is the usual form for pinned actions. The shim reads the toolchain only from the ref text.

```yaml
steps:
  - uses: actions/checkout@v4
  - id: t
    uses: dtolnay/rust-toolchain@e3de266d830a87de7ef0d2a8fd0427848d6e58f1 # stable
  - run: echo "${{{{ steps.t.outputs.name }}}}"
  - run: cargo build
```

- Expected (GitHub, {RUN}51239908176): job `stable` green with `name=stable`; job `release` (SHA of the `1.90.0` branch) green with `name=1.90.0`; job `headref` (`@refs/heads/stable`) green with `name=stable`.
- Actual (lci): these three jobs fail in the action step with `'toolchain' is a required input`, exit 1. The control `withinput` (SHA with `toolchain: stable`) is green on both.
- Likely cause: `internal/shims/rust.go` `dtolnayRequest`: only the refs `stable`, `beta`, `nightly`, `clippy`, `miri` and `1.N[.P]` give a default. For another ref lci must read the default (or, for a release branch, the fixed toolchain) from the `action.yml` of that commit. Without a network, a gap is better than a failed step.
''' + OLD.format(fx='pd-min-rustsha').replace('gives the GitHub result there', 'gives the GitHub result there (`@refs/heads/stable` is skipped with a gap)'))

add('pd-min-rustempty',
    '(main only) Rust shims replace an env variable that the job sets to an empty value: `RUSTFLAGS: ""` becomes `-D warnings` (false red)',
    f'''Both rust actions set their env defaults only when the variable is not set (`[[ ! -v RUSTFLAGS ]]`, `[[ -z ${{NAME+set}} ]]`). A variable with an empty value is set, so it stays. The shims test for an empty value. `RUSTFLAGS: ""` is a way to turn off the `-D warnings` default of `setup-rust-toolchain@v1`.

```yaml
env:
  RUSTFLAGS: ""        # do not fail on warnings
steps:
  - uses: actions/checkout@v4
  - uses: actions-rust-lang/setup-rust-toolchain@v1
    with: {{cache: false}}
  - run: cargo build   # planted: unused variable
```

- Expected (GitHub, {RUN}51239915744): `RUSTFLAGS` stays empty, `cargo build` gives a warning, the job is green.
- Actual (lci): `RUSTFLAGS=-D warnings`, `cargo build` fails with exit code 101.
- Same cause, other values: `@v2` with `CARGO_BUILD_WARNINGS: ""` and `RUST_BACKTRACE: ""` (GitHub: both empty; lci: `deny`, `short`); `dtolnay/rust-toolchain@stable` with `CARGO_INCREMENTAL: ""` and `CARGO_TERM_COLOR: ""` (GitHub: both empty; lci: `0`, `always`).
- Likely cause: `internal/shims/rust.go` `setUnset`: `c.Host.Getenv(name) == ""`. The comment of the function names `[[ -z ${{NAME+set}} ]]`, which is another test. `dotnetUse` uses the same function for `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH`.
''' + OLD.format(fx='pd-min-rustempty'))

add('pd-min-rustold',
    '(main only) (low) setup-rust-toolchain shim: tags before v1.5.0 do not set `RUSTFLAGS=-D warnings` (false green), and tags before v1.7.0 let `toolchain:` win over a `rust-toolchain` file',
    f'''Two differences on older `actions-rust-lang/setup-rust-toolchain` tags.

```yaml
# 1: warnings
- uses: actions-rust-lang/setup-rust-toolchain@v1.4.4
  with: {{cache: false}}
- run: cargo build                     # planted: unused variable
# 2: toolchain file
- run: echo 1.90.0 > rust-toolchain
- uses: actions-rust-lang/setup-rust-toolchain@v1.6.0
  with: {{cache: false, toolchain: stable}}
- run: rustc -V
```

- Expected (GitHub, {RUN}51239922259): (1) `RUSTFLAGS=-D warnings`, `cargo build` fails with 101. (2) `rustc 1.90.0`.
- Actual (lci): (1) `RUSTFLAGS` is not set, the job is green. (2) `rustc 1.100.1`.
- Controls that match: `@v1.5.0` (`-D warnings`), `@v1.7.0`.
- Likely cause: `internal/shims/rust.go` `setupRustEnv`: for a tag before v1.5.0 it skips `RUSTFLAGS`. These tags have no `rustflags` input, but they export `-D warnings` when `RUSTFLAGS` is not set. `setupRustToolchain`: `len(toolchains) == 0 && rustToolchainFile(dir) != ""` is the rule of v1.7.0 and later; v1.2.x to v1.6.0 read the file first, whatever `toolchain:` says.
''' + OLD.format(fx='pd-min-rustold'))

add('pd-min-rustfail',
    '(main only) (low) A failed rust toolchain step drops the env and outputs that the action sets before it fails (`name`, `CARGO_HOME`, `RUSTFLAGS`, ...)',
    f'''```yaml
- id: a
  continue-on-error: true
  uses: dtolnay/rust-toolchain@stable
  with: {{components: no-such-component}}
- run: echo "[${{{{ steps.a.outputs.name }}}}] [$CARGO_HOME]"
- id: b
  continue-on-error: true
  uses: actions-rust-lang/setup-rust-toolchain@v1
  with: {{cache: false, toolchain: 1.90.99}}
- run: echo "[$CARGO_INCREMENTAL][$RUSTFLAGS][$RUST_BACKTRACE]"
```

- Expected (GitHub, {RUN}51239928712): both steps fail; `name` is `stable`, `CARGO_HOME` is set; then `[0][-D warnings][short]`. The actions export these values in steps before `rustup toolchain install`.
- Actual (lci): both steps fail; `name` is empty, `CARGO_HOME` is not set; then `[][][]`.
- Likely cause: `internal/shims/rust.go` `dtolnayRust` and `setupRustToolchain` return `nil, err` when `rustupStep` fails. #583 and #445 fixed the same class for setup-node, setup-python and setup-java with `res.Fail`.
''' + OLD.format(fx='pd-min-rustfail'))

add('pd-min-dninstdir',
    '(main only) setup-dotnet shim ignores `DOTNET_INSTALL_DIR`: `$DOTNET_INSTALL_DIR/dotnet` does not exist and `DOTNET_ROOT` is another directory (false red)',
    f'''The README of setup-dotnet documents `DOTNET_INSTALL_DIR` as the way to choose the install directory.

```yaml
env:
  DOTNET_INSTALL_DIR: ${{{{ github.workspace }}}}/.dotnet
steps:
  - uses: actions/checkout@v4
  - uses: actions/setup-dotnet@v5
    with: {{dotnet-version: 9.0.100}}
  - run: ./.dotnet/dotnet --version
```

- Expected (GitHub, {RUN}51240652922): the SDK is in `.dotnet`, `DOTNET_ROOT` equals `DOTNET_INSTALL_DIR`, the last step is green.
- Actual (lci): `DOTNET_ROOT` is the lci tool cache, `.dotnet` does not exist, the last step fails with exit code 127. No note says that the variable is not used.
- Likely cause: `internal/shims/dotnet.go` `dotnetEnsure` / `dotnetInstall` always use `st.DotnetDir(arch)` or the root of the host SDK. ADR 0191 does not name the variable.
''' + OLD.format(fx='pd-min-dninstdir'))

add('pd-min-dncache',
    'setup-dotnet shim does not check `cache: true`: no lock file, an unmatched `cache-dependency-path` or a missing NuGet folder pass, and `cache-hit` is empty',
    f'''```yaml
- uses: actions/checkout@v4
- id: d
  uses: actions/setup-dotnet@v5
  with: {{dotnet-version: 9.0.100, cache: true}}     # no packages.lock.json in the repository
- if: steps.d.outputs.cache-hit == 'false'
  run: dotnet restore
```

- Expected (GitHub, {RUN}51240659058):

  | job | GitHub | lci |
  |---|---|---|
  | `nolock`: `cache: true`, no `packages.lock.json` | step fails: `Dependencies lock file is not found in <workspace>. Supported file patterns: packages.lock.json` | green |
  | `nomatch`: `cache-dependency-path: src/none.lock.json` | step fails: `Some specified paths were not resolved, unable to cache dependencies.` | green |
  | `hit`: lock file found, first run | `cache-hit` is `false`; a step with `if: steps.d.outputs.cache-hit == 'false'` runs | `cache-hit` is empty; the step is skipped |
  | `post`: the global-packages folder does not exist at the end | post step fails: `Cache folder path is retrieved for .NET CLI but doesn't exist on disk` | green |

- Actual (lci): exit 0, `ok: true`, with only the note `cache is not applied: the local NuGet global-packages folder stays`.
- Likely cause: `internal/shims/dotnet.go` `dotnetNotes`. The setup-node, setup-python and setup-java shims do these checks (`checkCacheDeps`, `cachePost`) and set `cache-hit`; #57 has the post-step case for pip.
- ADR 0191 says that `cache` gives a note (nothing is restored). It does not say that the dependency-file error and the output are left out.
- Not main only: lci 5b2d0a9 with `remote_actions: true` runs the real action, which gets no cache service there and skips these checks too.
''')

add('pd-min-dnbool',
    '(main only) setup-dotnet shim passes invalid Boolean inputs (`cache: "yes"`, `skip-lts-prepass: "1"`, `check-latest: "no"`) and `source-url` without `NUGET_AUTH_TOKEN`; GitHub fails the step (false green)',
    f'''```yaml
jobs:
  cache:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-dotnet@v5
        with: {{dotnet-version: 9.0.100, cache: "yes"}}
  sourceurl:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-dotnet@v5
        with: {{dotnet-version: 9.0.100, source-url: "https://nuget.pkg.github.com/pd-dummy/index.json"}}
```

- Expected (GitHub, {RUN}51240665556): all four jobs fail in the action step.
  - `cache: "yes"` (v5), `skip-lts-prepass: "1"` (v6), `check-latest: "no"` (v6): `Input does not meet YAML 1.2 "Core Schema" specification: <name>`.
  - `source-url` with no `NUGET_AUTH_TOKEN`: `The NUGET_AUTH_TOKEN environment variable was not provided. In this step, add the following: ...`.
- Actual (lci): all four jobs are green, exit 0. Only `source-url` gives a note (`source-url is not applied: lci writes no NuGet.config`).
- Likely cause: `internal/shims/dotnet.go`: `dotnetNotes` compares `cache` with `"true"`, `dotnetInstall` compares `skip-lts-prepass` with `"true"`, `check-latest` is never read, and `dotnetNotes` does not look at `NUGET_AUTH_TOKEN`. Same class as #361, #362, #353 and #443 (`actionBool` exists for this).
''' + OLD.format(fx='pd-min-dnbool'))

add('pd-min-dntags',
    '(main only) setup-dotnet shim applies v5.3/v5.4 rules to v4: `dotnet-version: latest` passes, `dotnet-quality: validated` and a short `sdk.version` with `rollForward` fail, `latestMinor` changes the version',
    f'''ADR 0159 gives each shim the rules of its tag. For setup-dotnet only the declared inputs depend on the tag. The values do not.

```yaml
- uses: actions/setup-dotnet@v4
  with: {{dotnet-version: latest}}
```

Expected (GitHub, {RUN}51240671781) and actual (lci), all with `actions/setup-dotnet@v4`:

| job | GitHub | lci |
|---|---|---|
| `latest`: `dotnet-version: latest` | fails: `The 'dotnet-version' was supplied in invalid format: latest! Supported syntax: A.B.C, A.B, A.B.x, A, A.x, A.B.Cxx` | green (false green) |
| `quality`: `9.0.x` with `dotnet-quality: validated` | green | fails: `Value 'validated' is not supported for the 'dotnet-quality' option` (false red) |
| `rollshort`: global.json `"version": "9.0", "rollForward": "latestFeature"` | green | fails: `When 'rollForward' is specified, a full SDK version is required` (false red) |
| `rollminor`: global.json `"version": "9.0.100", "rollForward": "latestMinor"` | output 9.0.100 | output 9.0.321 (9.0.321 was installed first) |

- From the action sources: `latest`, the `latestMajor`/`latestMinor`/`latestPatch` mapping and the shorter quality list came in v5.3.0; the full-version check came in v5.4.0. Before v5.3.0 `dotnet-quality` also takes `signed` and `validated`, and only `latestFeature` changes the version. So v3, v4 and v5.0.0 to v5.2.0 have the old rules. Only the `v4` tag (v4.3.1) was run.
- Likely cause: `internal/shims/dotnet.go` `setupDotnet` (`latest`, `dotnetQualities`), `dotnetGlobalJSON` and `dotnetResolve` do not look at `c.Uses`.
''' + OLD.format(fx='pd-min-dntags').rstrip() + ' The job `quality` could not be compared: on the test host `aka.ms`, which this quality needs, is blocked.\n')

add('pd-min-dnchannel3',
    '(main only) setup-dotnet shim: `latest`, `LTS` and `8.0.x` take an old SDK that an earlier step or run left in the tool cache; GitHub installs the newest',
    f'''```yaml
steps:
  - uses: actions/setup-dotnet@v6
    with: {{dotnet-version: 8.0.100}}
  - id: channel
    uses: actions/setup-dotnet@v6
    with: {{dotnet-version: 8.0.x}}
  - id: lts
    uses: actions/setup-dotnet@v6
    with: {{dotnet-version: latest, dotnet-channel: LTS}}
  - id: latest
    uses: actions/setup-dotnet@v6
    with: {{dotnet-version: latest}}
```

| `dotnet-version` output | GitHub ({RUN}51241925354) | lci |
|---|---|---|
| `8.0.x` | 8.0.428 | 8.0.100 |
| `latest` + `LTS` | 10.0.405 | 8.0.100 |
| `latest` | 11.0.101 | 8.0.100 |

- Actual (lci): exit 0, no warning, no gap. The result depends on the order: with an empty tool cache a `latest` step gets 11.0.101, as on GitHub; after a step (or another job or an earlier run) that asked for 8.0.100 it gets 8.0.100. The .NET directory of the tool cache is shared, so an old SDK is never replaced for a channel request. In `pd-dotnet1` ({RUN}51239691115) the job `channel` (`9.0.x`) gets 9.0.100 because another job asked for it.
- Likely cause: `internal/shims/dotnet.go` `dotnetMatch`: for `latest` it returns true for every SDK, for `LTS`/`STS` for every LTS/STS major. `dotnetPick` then stops the install in `dotnetEnsure` and `dotnetInstall`. setup-dotnet resolves a channel online on each run (`check-latest` is `true` by default from v6.1.0; the older tags always do it).
- ADR 0191 says that a host `dotnet` that has an SDK for each request is used. It does not name the tool cache, and an SDK 8 is not what `latest` asks for. At least `latest`, `LTS` and `STS` need the releases index (`DotnetLatestChannel` exists), and a cached patch that is not the newest needs a note.
- Before the lci run, delete `<tool cache>/dotnet` of a private HOME; a newer SDK there hides the difference.
''' + OLD.format(fx='pd-min-dnchannel3'))

add('pd-min-dnjson5',
    '(main only) (low) setup-dotnet shim: a `global.json` with unquoted keys or single quotes fails the step; the action reads the file with JSON5 (false red)',
    f'''```json5
// global.json
{{
  sdk: {{
    version: '9.0.100', // single quotes, no quotes on keys
  }},
}}
```

```yaml
- uses: actions/checkout@v4
- uses: actions/setup-dotnet@v5
  with: {{global-json-file: global.json}}
```

- Expected (GitHub, {RUN}51242983974): `@v5` and `@v4` are green, `dotnet-version` is 9.0.100.
- Actual (lci): both steps fail with `cannot read ...global.json: invalid character 's' looking for beginning of object key string`.
- Low: the .NET SDK itself accepts comments in `global.json`, but not this form, so few repositories have it.
- Likely cause: `internal/shims/dotnet.go` `dotnetGlobalJSON`: `jsonComments` removes comments and trailing commas, then `encoding/json` reads the rest.
''' + OLD.format(fx='pd-min-dnjson5'))

add('pd-min-matchers',
    '(low) Problem matchers of the .NET and Rust shims do not follow the tag: setup-dotnet before v5.4.0 gets the v5.4.0 `csc` matcher, setup-rust-toolchain v2 has no `rust-panic`, tags before v1.6.0 get no matcher',
    f'''```yaml
- uses: actions/setup-dotnet@v4
  with: {{dotnet-version: 9.0.100}}
- run: |
    echo "$PWD/src/a.cs(3,7): warning CS0168: plain [$PWD/src/a.csproj]"
    echo "     1>$PWD/src/a.cs(3,7): warning CS0168: numbered [$PWD/src/a.csproj]"
    echo "    $PWD/src/a.cs(1,7): warning CS0168: indented [$PWD/src/a.csproj]"
```

Annotations on GitHub ({RUN}51240684150) and in lci (`annotations` of `result.json`):

| job | GitHub | lci |
|---|---|---|
| `csc4` (setup-dotnet@v4) | `plain` only, line 3, no column | `plain`, `numbered`, `indented`, each with column 7 |
| `csc5` (setup-dotnet@v5) | all three | the same |
| `panic2` (setup-rust-toolchain@v2): `thread 'main' panicked at 'boom', src/main.rs:2:5` | error `boom`, src/main.rs line 2 | none |
| `rust14` (setup-rust-toolchain@v1.4.4): `warning: unused variable`, ` --> src/main.rs:2:5` | warning at src/main.rs line 2 | none |
| `rust1` (setup-rust-toolchain@v1) | the same three lines | the same |

- A real build shows it too: `dotnet build -warnaserror` after `setup-dotnet@v4` (`pd-dotnet1`, job `sln (warn)`, {RUN}51239691115) has annotations with no column on GitHub and with column 13 in lci.
- Likely cause: `internal/runner/matcher.go` `shimMatchers` always adds `matchers/csc.json` (the v5.4.0 file) and `matchers/rust.json` (the v1.17.0 file; v2.0.0 added the owner `rust-panic`). `internal/shims/rust.go` sets `NoMatchers` for tags before v1.6.0. These tags have no `matcher` input, but they always add the matchers.
''' + '- 5b2d0a9 could not be compared: its `result.json` has no annotations. With `remote_actions: true` its log shows that the action adds its own matcher file.\n')

add('pd-min-javalatest',
    '(low) setup-java `java-version: latest` passes on `@v4`/`@v5` (GitHub fails), and on `@v6` it runs the host JDK, not the newest Temurin',
    f'''```yaml
- uses: actions/setup-java@v5          # also @v4
  with: {{distribution: temurin, java-version: latest}}
```

- Expected (GitHub, {RUN}51240979082): `@v4` and `@v5` fail in the action step (`latest` is no SemVer there; the alias came in v6.0.0). `@v6` installs the newest Temurin release, Java 27.
- Actual (lci): all three jobs are green with the host JDK 21, exit 0. The step logs only the note `cannot check the alias latest; found java 21...`. No warning, no gap.
- Likely cause: `internal/shims/version.go` `MatchVersion` treats `latest` as an alias for java at every tag (`MatchUnknown` with a note). setup-python has the opposite rule since #486 (`latest` is a mismatch). `internal/shims/toolchain.go` `CanDownload` gives false for it, so ADR 0171 never downloads.
- ADR 0041 says that an alias gives a note. It predates the JDK download (ADR 0171) and does not say that `latest` is no alias before v6.0.0.
- Not main only: lci 5b2d0a9 gives the same result.
''')

add('pd-min-javalist2',
    'setup-java with a list of versions (`java-version: |` 22, 23) provides only the last JDK: `JAVA_HOME_22_X64` is not set, although lci can now download it',
    f'''```yaml
- uses: actions/setup-java@v5
  with:
    distribution: temurin
    java-version: |
      22
      23
- run: grep JAVA_VERSION= "$JAVA_HOME_22_X64/release"
```

- Expected (GitHub, {RUN}51241581364): both JDKs are installed, `JAVA_HOME_22_X64` and `JAVA_HOME_23_X64` are set, the last one is the default. The job is green.
- Actual (lci): only JDK 23 is downloaded. `JAVA_HOME_22_X64` is not set, so the `run:` step fails with exit code 2. lci gives the warning `requested java 22 (java-version), found 23...` and a `failure:version-mismatch` gap.
- A list is the usual form for builds that use Gradle or Maven toolchains.
- ADR 0041 (#566) defines the mismatch for a list, from the time when lci had one host JDK. ADR 0171 (#771) now downloads each Temurin version, but only for the last line. So this is a missing part of #771, not a silent difference.
- Likely cause: `internal/shims/setup.go` `setup`: `fromCache` runs for `spec` (the last version) only; `earlier` is only compared.
- lci 5b2d0a9 gives the same result (it had no JDK download).
''', 'enhancement')

json.dump(I, open(os.path.join(HERE, 'issues-pd.json'), 'w'), indent=1, ensure_ascii=False)
print(len(I), [k for i in I for k in [i['key']] if '@@' in i['title'] + i['body']])
