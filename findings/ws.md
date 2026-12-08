# WS findings: .NET (setup-dotnet v4/v5) and Rust (dtolnay/rust-toolchain, cargo)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9).

Method: lci has no setup-dotnet or Rust shim. `actions/setup-dotnet` and `dtolnay/rust-toolchain` run as real
remote actions (`.lci.yml` `remote_actions: true`, ADR 0093). Every job keeps installs out of `~`:
`DOTNET_INSTALL_DIR`, `DOTNET_CLI_HOME`, `NUGET_PACKAGES`, `RUSTUP_HOME` under `$RUNNER_TEMP`.
Earlier coverage (not repeated): yl-dotnet, xt-dotnet, ze-dotnet, b-remote (setup-dotnet v4 8.0.x, global.json,
lock files, xUnit, format), zj-* and zn-rust-crate (dtolnay @stable/@1.80.0/@nightly/@master, outputs, env,
rust-toolchain.toml, rust-cache = #161).

No new bugs. The section below is evidence for a comment on #427 (shared mode is ADR 0030/0088 design there).

## #427 comment evidence: setup-dotnet `source-url` leaves nuget.config with the token in clear text in the parent folder of the repository; later jobs and runs see it

- OS: Windows confirmed (shared mode). Linux not run (the harness clone parent `~/difftest-work` is shared by
  other children; the action code is the same). lci 5b2d0a9.
- Severity: medium if filed. A credential stays on disk outside the repository after the run, and later jobs see a
  file GitHub never shows them. NuGet reads `nuget.config` from every parent folder (documented NuGet lookup; not
  observed here, no SDK ran against the file), so sibling projects under that folder would get the feed and the
  credentials. Limit: the usual `NUGET_AUTH_TOKEN: ${{ secrets.GITHUB_TOKEN }}` is empty in lci (#272), so the
  action stops at its own token check (`index.js:98892`, before the file is written) and the step fails instead.
  The leak needs a token that the user passes to lci (`--secret` with a PAT, or a literal/env value).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48020387678 (jobs `auth`, `later`).
- Minimal workflow (`fixtures/ws-min-nugetcfg`, `.lci.yml` `remote_actions: true`, `lci_args: --parallel 1`):

```yaml
on: push
jobs:
  auth:
    runs-on: windows-latest
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::auth_before=$(test -e ../nuget.config && echo yes || echo no)"
      - uses: actions/setup-dotnet@v4
        with:
          source-url: https://nuget.pkg.github.com/ws-dummy-owner/index.json
        env:
          NUGET_AUTH_TOKEN: ws-dummy-token-not-real
      - run: echo "DIFF::auth_after=$(test -e ../nuget.config && echo yes || echo no)"
  later:
    needs: auth
    runs-on: windows-latest
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::later_sees_config=$(test -e ../nuget.config && echo yes || echo no)"
```

- Reproduce: `DIFFTEST_WORK=<private dir> python harness/difftest.py all ws-min-nugetcfg` (log
  `findings/out_ws_3.log`), or `lci run --json` in a clone with the workflow above. Use a private parent folder.
- Expected (GitHub): `auth_before=no`, `auth_after=yes` (the file is `/home/runner/work/<repo>/nuget.config`,
  `D:\a\<repo>\nuget.config`), `later_sees_config=no` (each job gets a new runner).
- Actual (lci, Windows): `auth` matches (`auth_before=no`, `auth_after=yes`, the file is not in the workspace,
  same `Username` = repository owner). `later_sees_config=yes`: the second job sees the first job's file. After the
  run, `%TEMP%\ws-work\a\nuget.config` (the parent of the clone) still holds `packageSources` `Source`,
  `packageSourceCredentials` `Username` and `ClearTextPassword` = the token. lci gives no note: `gaps: []` and no skipped actions in `out/ws-min-nugetcfg/windows.json`.
- Cause: the action writes `path.resolve(process.cwd(), '../', 'nuget.config')` (setup-dotnet
  `dist/setup/index.js:98866` `configAuthentication`). In shared mode the workspace is the user's clone, so `..` is
  the user's own folder (for example `D:\Coding\nuget.config`). lci sets runner.workspace to
  the parent of the workspace (ADR 0088; #427 names `internal/runner/env.go:258`, `internal/runner/leg.go:289`, not
  re-read here) and never empties it.
- Duplicate check: #427 (runner.workspace never emptied) is the same root for `--isolate`/`--hosted`, and it calls
  shared mode "ADR 0030 shared-tree design". This case adds: a common action input writes there, the file holds a
  credential in clear text, and NuGet's parent-folder lookup spreads it to sibling repositories. ADR 0030 makes the
  user's tree the workspace and ADR 0088 sets runner.workspace to its parent, so: comment on #427. Searches "nuget.config", "source-url",
  "setup-dotnet", "NUGET_AUTH_TOKEN" (both repos): no match.
- Fix idea: in shared mode give runner.workspace a per-leg folder (not the parent of the user's clone), or warn
  when a step writes beside the repository; at least remove files that steps created in runner.workspace at leg end.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ws-rust | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019874970 |
| ws-min-nugetcfg (Windows jobs only) | 1 diff: `later_sees_config` (#427 comment) | no Linux jobs (skipped) | https://github.com/sankalphs/lci-difftest/actions/runs/48020387678 |
| ws-dotnet | MATCH (1 probe diff: `ver_pbad` holds the RUNNER_TEMP path, my probe) | MATCH (same probe diff) | https://github.com/sankalphs/lci-difftest/actions/runs/48017941824 |

## Comment candidates

- **#427** (runner.workspace never emptied): a real action writes there. setup-dotnet `source-url` writes
  `$GITHUB_WORKSPACE/../nuget.config` with the token in clear text; in shared mode that is the parent of the
  user's clone, it stays after the run, and the next job sees it (`later_sees_config` GitHub no, lci yes). Evidence
  and limits in the section at the top (fixture ws-min-nugetcfg, run 48020387678).

- **#209** (steps write the user's global config and it stays): `dtolnay/rust-toolchain` (any ref) ends with
  `rustup default "$toolchain" --force-non-host` (`action.yml:112-113`, cached ref c1c23503597aeef1) and installs
  each toolchain with `rustup toolchain install`. lci runs it on the host with the user's `RUSTUP_HOME`
  (`~/.rustup`, ADR 0087 real HOME). So a workflow with `dtolnay/rust-toolchain@1.80.0` (`remote_actions: true`)
  changes the developer's default Rust toolchain to 1.80.0 and leaves the toolchain in `~/.rustup`; `cargo` in
  every other project then uses it. On a host without rustup it also runs rustup-init into `~/.cargo` (Linux:
  `sh.rustup.rs | sh -s -- --default-toolchain none -y` without `--no-modify-path`, so it edits the shell profile;
  `action.yml:67`). lci gives no note. Seen by `findings/xt.md` (default set to stable on both hosts, plus
  rustfmt/clippy/wasm32); I did not run it against the real `~/.rustup` again (host rule). In ws-rust,
  `stable_is_default=yes` (inside the job's own `RUSTUP_HOME`) shows that the action sets the default.

## Notes

- Summary: 3 fixtures. ws-dotnet and ws-rust match on both hosts (only my own path probe differs). No new bug.
  Two comment candidates: #427 (setup-dotnet `source-url` nuget.config with the token left beside the repository)
  and #209 (dtolnay changes the host rustup default).
- Logs: `findings/out_ws_1.log` (ws-dotnet), `out_ws_2.log` (ws-rust), `out_ws_3.log` (ws-min-nugetcfg).
- Host candidates not run (they would change the host, by the rules of this task):
  - setup-dotnet without `DOTNET_INSTALL_DIR`: Linux default `/usr/share/dotnet` and Windows default
    `%ProgramFiles%\dotnet` fail without root/admin (ze.md, environment). If a user runs lci elevated, the action
    installs SDKs into the machine-wide .NET folder. A relative or `~` `DOTNET_INSTALL_DIR` is resolved against the
    workspace or `os.homedir()` = the real home (ADR 0087).
  - dtolnay with the default `RUSTUP_HOME`: see the #209 comment candidate.
- Not tested: the yl "unconfirmed observation" (Windows RUNNER_TEMP not removed while VBCSCompiler/MSBuild nodes
  from an SDK in RUNNER_TEMP still exit). It needs one more SDK download on Windows; the download budget was used.
  My jobs set `MSBUILDDISABLENODEREUSE=1` and `-p:UseSharedCompilation=false`; no RUNNER_TEMP was left after them.
- The rust-cache cache keys are not computed in lci: `src/restore.ts` returns at the `isFeatureAvailable()` gate
  before the key step (zj.md #1). Covered by #161, no fixture.
- `dotnet-version` output in a job with several setup-dotnet steps and global.json files: the global.json
  `rollForward: latestMajor` + `allowPrerelease` case installed 10.0.404 and `version: 9.0.100` installed 9.0.100
  exactly (on GitHub too), so ws-dotnet installed 5 SDKs on Linux and 4 on Windows.

## Checked and matching

- ws-dotnet `none` (both OSes): setup-dotnet v4 and v5 with no inputs and no root global.json: no
  `dotnet-version` output, `DOTNET_ROOT` unset, nothing installed, PATH unchanged.
- ws-dotnet `sdk` (both OSes; 1xx forms Linux only), all in one job with one `DOTNET_INSTALL_DIR`:
  - `dotnet-version` output of v4 `8.0.x`, `8.x`, `'8.0'` (8.0.428), `8.0.1xx` and `8.0.134` (8.0.134), a
    multi-line `8.0.x`/`9.0.x` list (9.0.321), `9.0.x` + `dotnet-quality: ga`, v5 `latest` + `dotnet-channel: '9.0'`,
    v5 `9.0.x`; v4 `global-json-file` (`latestFeature`: 8.0.428), v5 `global-json-file: ./ppre/global.json`
    (`latestMajor` + `allowPrerelease`: 10.0.404), v4 `dotnet-version` + `global-json-file` (output = the global.json
    version 9.0.100).
  - `dotnet --version` after the first install; `DOTNET_ROOT` = install dir; `dotnet` resolves to the install dir,
    also on WSL where `~/.local/bin/dotnet` (host SDK 8.0.428) is on PATH before the job starts.
  - `dotnet --list-sdks` (all installed versions), `dotnet --version` at the root and under global.json files with
    `latestFeature`, `latestMinor`, `latestMajor`+`allowPrerelease`, and `disable` with a missing SDK (the SDK list it prints; rc not compared).
  - Planted version bug: a `net8.0` project with `<LangVersion>13</LangVersion>` (C# 13 `\e`, `params ReadOnlySpan`)
    fails with `CS1617` under the SDK 8 global.json and builds and runs under the SDK 9 one.
  - `TreatWarningsAsErrors`: `CS0168` as an error (step failure); `-p:TreatWarningsAsErrors=false` passes.
  - The last step (SDK pinned by global.json missing) fails the job on all sides.
- ws-rust `host` (both OSes): the host toolchain `cargo check`s a lib (no dtolnay).
- ws-rust `tc` (both OSes; job env `RUSTFLAGS: -D warnings`; `RUSTUP_HOME` in RUNNER_TEMP), three dtolnay
  installs in one job:
  - `@1.80.0`: `name` 1.80.0, `cachekey` 202407210514. `@stable` + `components: clippy`: `name` stable,
    `cachekey` 2026112520dd. `@master` `toolchain: stable 3 months ago` (Windows only, the `date --date` parse
    in lci's Git Bash): `name` 1.98, `cachekey` 2026090148a2, `rustc +1.98` = 1.98.
  - After the three installs: default = stable (`rustup default` of the last call), env `CARGO_INCREMENTAL=0`,
    `CARGO_TERM_COLOR=always`, `RUSTFLAGS=-D warnings` (job env kept), `CARGO_REGISTRIES_CRATES_IO_PROTOCOL` and
    `CARGO_HTTP_MULTIPLEXING` unset, `RUSTUP_TOOLCHAIN` unset, `CARGO_HOME` `.cargo` shape, no
    `.implicit_cargo_registries_crates_io_protocol` file in RUNNER_TEMP.
  - Planted version bug: an `edition = "2024"` crate with let chains fails on 1.80.0 (`edition2024` feature
    required) and passes on stable and on `+1.98`.
  - `RUSTFLAGS=-D warnings` makes `unused_variables` an error in `cargo check` and in `cargo clippy`;
    `RUSTFLAGS=` passes; ANSI escapes in the piped log (`CARGO_TERM_COLOR=always`): 10 on all sides.
  - Linux: `cargo test` with one planted failing test: rc 101, `1 passed; 1 failed`, the failing test name.
  - The last step (deny warnings) fails the job on all sides.

## Ruled out

- `ver_pbad` (ws-dotnet): with a global.json SDK that is not installed, `dotnet --version` lists the installed
  SDKs with their folder (`/home/runner/work/_temp/wsdn/sdk` vs `/tmp/lci-955107716/wsdn/sdk`). My probe printed
  the path in the marker; the SDK versions in it match. The rc went to a non-marker line and was not compared.
- setup-dotnet `cache: true` without a cache service, lock file checks skipped: ze.md "Ruled out", #161/#57.
- csc problem matcher annotations: #96.

## Host side effects and cleanup

- Downloads (all into each leg's RUNNER_TEMP; lci removed them at job end, checked): .NET SDKs Linux 8.0.428,
  8.0.134, 9.0.321, 9.0.100, 10.0.404; Windows 8.0.428, 9.0.321, 9.0.100, 10.0.404 (estimate, about 2 GB together); Rust
  minimal toolchains 1.80.0 + stable (+clippy) on both hosts, 1.98 on Windows (estimate, about 0.4 GB). Total over the 2 GB limit of the task. NuGet
  Microsoft.NETCore.App.Ref/Host packs into RUNNER_TEMP (`NUGET_PACKAGES`).
- No lci tool-cache entry added: nothing under the Windows `toolcache` changed today (depth 3); on WSL only
  `go/1.23.4` is new today, and my fixtures use no setup-go (another child). Host rustup unchanged on both hosts
  (`stable` default only; no 1.80.0/1.98 in `~/.rustup`). lci remote action cache gained
  `actions/setup-dotnet` 26b0ec14 (v5) on both hosts (Windows 7.6 MB; WSL 7.7 MB in `~/.cache/lci/actions`); the dtolnay
  refs were cached before. Shared cache, not removed.
- Removed: Windows clones `%TEMP%\lci-difftest-work\fx_ws-*`, private `%TEMP%\ws-work` (with the dummy-token
  nuget.config), WSL `~/difftest-work/fx_ws-*`. No RUNNER_TEMP, lci-slots or `/tmp/lci-*` dirs of my runs remain.
- Pushed branches: `fx/ws-dotnet`, `fx/ws-rust`, `fx/ws-min-nugetcfg`.
