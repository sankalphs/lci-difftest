# UR findings: unshimmed setup actions (setup-dotnet@v4, actions-rust-lang/setup-rust-toolchain@v1)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9).

Method: `python findings/ur_tool.py run <fixture>` (harness publish + gh + compare; lci on a private
`LCI_TOOL_CACHE`: `%TEMP%\ur-tc`, WSL `/tmp/ur-tc`; `--parallel 1`; `remote_actions: true`). Every job writes
its install dirs (`DOTNET_INSTALL_DIR`, `DOTNET_CLI_HOME`, `NUGET_*`, `RUSTUP_HOME`, `CARGO_HOME`) under
`$RUNNER_TEMP/ur-*` to `GITHUB_ENV`, and a guard step fails the job before any action when a redirect is missing.
`ur_tool.py check` lists left-over `RUNNER_TEMP` dirs (marked `ur-mark-*`) and processes after each run.

Summary: 3 fixtures (ur-tools, ur-min-vbcs, ur-min-vbcs2). No new lci bug. All compared values match on both hosts,
apart from two probe artifacts of mine. One comment candidate: #209 (setup-rust-toolchain `rustup override set` on
the user's clone).

Scope. UR ran only `actions/setup-dotnet@v4` (resolved 67a3573c) and `actions-rust-lang/setup-rust-toolchain@v1`
(166cdcfd). Not run by UR, with the reason:
- `dtolnay/rust-toolchain`, `global.json`, `rust-toolchain.toml`, setup-dotnet version forms: covered by ws.md,
  vc.md, zj.md, yl.md (all match).
- `Swatinem/rust-cache` (direct or nested), setup-dotnet `cache: true`, setup-ruby `bundler-cache`: on 5b2d0a9 they
  stop at `isFeatureAvailable()` (#161; ADR 0139 adds the cache service after 5b2d0a9).
- `ruby/setup-ruby`: host rules (see Notes).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ur-tools | MATCH (1 probe diff: `dn_root_is_install` prints the RUNNER_TEMP path, same `no:` result) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48240143840 |
| ur-min-vbcs (ubuntu only) | skipped (os) | 1 probe diff: `a_servers` (my `pgrep` pattern missed GitHub's `VBCSCompiler` apphost); `b_sees_a_servers=0` matches | https://github.com/sankalphs/lci-difftest/actions/runs/48241453828 |
| ur-min-vbcs2 (ubuntu only, probe fixed) | skipped (os) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48241625312 |

## Comment candidates

- **#209** (steps write global user config in the real home and it stays): `actions-rust-lang/setup-rust-toolchain@v1`
  has `override: true` by default. In its `else` branch (`action.yml:210-220`, ref 166cdcfd) it runs
  `rustup toolchain install` and then `rustup override set <toolchain>` in the workspace (or `rust-src-dir`). The
  branch runs with a `toolchain:` input, and also with no input and no `rust-toolchain(.toml)` file (toolchain
  `stable`). So the default use of the action sets a directory override. rustup stores it in
  `$RUSTUP_HOME/settings.toml`. GitHub throws the VM away. lci runs in the user's own clone with the user's
  `RUSTUP_HOME` (`~/.rustup`, real HOME), so after one `lci run` the developer's working copy is pinned to the
  workflow's toolchain. Every later `cargo` or `rustc` in that directory uses it, until `rustup override unset`.
  The toolchain also stays in `~/.rustup`. lci gives no note: `gaps: []` and `skipped_actions: []` in
  `out/ur-tools/windows.json` and `linux.json`. The existing #209 comment covers only dtolnay's `rustup default`;
  this one is per directory, so it is easy to miss.
  Evidence (ur-tools, run 48240143840; `RUSTUP_HOME` redirected to `$RUNNER_TEMP`, so the host was not changed):
  GitHub `override toolchain for /home/runner/work/lci-difftest/lci-difftest/rs set to 1.90.0-x86_64-unknown-linux-gnu`;
  lci Windows `override toolchain for %TEMP%\lci-difftest-work\fx_ur-tools-4a658771\rs set to
  1.90.0-x86_64-pc-windows-gnu` (the clone itself); marker `overrides=1` on all sides. Not run against the real
  `~/.rustup` (host rule). Low. Duplicate check: "rustup override" on sankalphs/lci and Sathvikar01/lci: no match;
  #209 body and comments name only dtolnay's `rustup default`.

## Notes

- Logs: `findings/out_ur_1.log` (ur-tools), `out_ur_2.log` (ur-min-vbcs), `out_ur_3.log` (ur-min-vbcs2).
  Driver: `findings/ur_tool.py` (copy of vw_tool.py with `ur-tc` caches, http.postBuffer 1 MiB, after-run `check`).
- Ruby (`ruby/setup-ruby`): skipped on both hosts. Windows: the action refuses Windows 11 Home before it writes
  anything (ve.md). WSL: the default flow installs into `/opt/hostedtoolcache` (needs root) and writes `~/.gemrc`
  (`os.homedir()`, the real home under lci); `self-hosted: true` needs a Ruby already in the tool cache. ve.md covered
  both flows with a redirected HOME. No safe new angle within the host rules.
- Downloads (all into each leg's RUNNER_TEMP): .NET SDK 8.0.428 on both hosts (GitHub log `dotnet-install: Installed
  version is 8.0.428`; the GitHub log also installs runtime 10.0.16; the lci step logs were deleted with the clones,
  so the lci side of that line was not read), xUnit/Test SDK NuGet packages, Rust 1.90.0 minimal (Linux gnu, Windows
  `x86_64-pc-windows-gnu`). Estimate about 0.6 GB in total.
- WSL `/tmp` was emptied during the session by something else (my `/tmp/ur` snapshots and `/tmp/ur-tc` were gone
  after run 1). `/tmp` is tmpfs and each `wsl` call may be a new session, so my WSL after-run `check` (no
  `/tmp/lci-*` dir, no process) is not evidence. The Linux evidence for process lifetime is ur-min-vbcs2 only; the
  after-run check is valid for Windows only. The WSL home check used `find -newermt` from the start of my runs.
- WSL `~/.dotnet/metadata` (the host SDK root, dir exists since 2026-12-06) got a new mtime at 06:10:37 UTC, during
  ur-min-vbcs2's host-SDK `dotnet build`; it is empty, birth time unchanged: the SDK made and removed an entry.
  Nothing to remove. GitHub's SDK does the same in its own root. Not an lci issue.

## Checked and matching

Marker values below were read from `out/ur-tools/{gh,windows,linux}.json` (same on every side).

- ur-tools `dotnet` (both OSes): `actions/setup-dotnet@v4` `dotnet-version: 8.0.x` into `$RUNNER_TEMP/ur-dn`:
  output set, major `8.0`; `dotnet` resolves to the install dir; `dotnet --version` major `8.0`; Linux `DOTNET_ROOT`
  = install dir. xUnit project with a planted off-by-one bug: `build=success`, `test=failure`,
  `test_counts=Failed: 1, Passed: 2`, `test_failname=CalcTests.ClampAtUpperBound [FAIL]`; job fails. The
  setup-dotnet post step (`post-if: success()`, `action.yml:36` of 67a3573c) is skipped on GitHub and lci.
- Compiler server lifetime, Windows: the build starts `VBCSCompiler` from the SDK in RUNNER_TEMP on all sides (probe
  `vbcs=1`). GitHub ends it at job end (`Terminate orphan process: pid (...) (dotnet)` in "Complete job"). lci: after
  the run no `dotnet`/`VBCSCompiler` process with a path under `%TEMP%\lci-*` and no RUNNER_TEMP dir (`ur-mark-*`) was
  left (`ur_tool.py check`). So the yl.md/ws.md open question (RUNNER_TEMP not removed while compiler servers from an
  SDK in it still run) does not reproduce on Windows on 5b2d0a9.
- ur-min-vbcs2 (Linux, preinstalled/host dotnet, no download): job `a` builds a console app; its compiler server
  (`VBCSCompiler`, matched by `RUNNER_TEMP` in `/proc/<pid>/environ`) runs at the end of `a` on GitHub and lci
  (`a_servers=yes`); job `b` (`needs: a`) finds none of those pids alive (`b_sees_a_servers=0`) on both. So lci ends
  a job's background compiler server at leg end, as GitHub does. Windows has no cross-job test (one more SDK download).
- ur-tools `rust` (both OSes): `actions-rust-lang/setup-rust-toolchain@v1` (`toolchain: 1.90.0`, Windows
  `1.90.0-x86_64-pc-windows-gnu` so the host without MSVC can link; `rust-src-dir: rs`, `cache: false`):
  `rustc 1.90.0 (1159e78c4 2025-09-14)`, `cargo 1.90.0 (840b83a10 2025-07-30)`, `cachekey=202509141159`,
  `rustup-version` set; exported `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=0`, `CARGO_TERM_COLOR=always`,
  `RUST_BACKTRACE=short`, `RUSTFLAGS=-D warnings`, `CARGO_UNSTABLE_SPARSE_REGISTRY=true`,
  `CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse`, `RUSTUP_TOOLCHAIN` unset; `overrides=1`, active toolchain 1.90.0 in
  `rs`. A Windows leg that links with the gnu toolchain: `cargo test` with a planted bug (`mean(&[])` gives
  `Some(0)`) gives `planted=failure` (continue-on-error), `test result: FAILED. 1 passed; 1 failed`,
  `tests::planted_mean_empty`; `cargo test -- --skip planted` `pass=success`; job green on all sides.
- Annotations: only the Node 20 deprecation warning differs (GitHub only; #99).
- `ImageOS`, `ImageVersion`, `RUNNER_ENVIRONMENT`, `AGENT_TOOLSDIRECTORY`: 0 matches (`grep -c`) in setup-dotnet
  v4 (67a3573c) and v5 (26b0ec14) `dist/setup` and `dist/cache-save`, setup-ruby (7eaac3fe) `dist/index.js`,
  setup-rust-toolchain `action.yml`, rust-cache (d1527c8f) `dist/*.js`. So lci's `RUNNER_ENVIRONMENT=self-hosted`
  and missing `ImageOS` (#68 is `--hosted` only) do not change these actions.
- Host state after ur-tools and both vbcs runs: Windows `~/.cargo`, `~/.rustup`, `~/.dotnet`, `~/.nuget`,
  `%APPDATA%\NuGet`, `%LOCALAPPDATA%\NuGet` listings (2 levels, mtimes) and HKCU `Environment\Path` byte-equal before
  and after; WSL `~/.cargo`, `~/.rustup`, `~/.dotnet`, `~/.nuget`, `~/.local/share/NuGet`, `~/.gemrc`: no file newer
  than the run except the `~/.dotnet/metadata` mtime (Notes).

## Ruled out

- `a_servers` (ur-min-vbcs): my probe. GitHub's SDK runs the compiler server as the `VBCSCompiler` apphost, the
  WSL host SDK 8.0.428 as `dotnet exec .../VBCSCompiler.dll`; `pgrep -f 'VBCSCompiler.dll'` missed the first.
  Fixed in ur-min-vbcs2 (MATCH).
- `dn_root_is_install` (ur-tools, Windows): my probe. `DOTNET_ROOT` is the install dir with backslashes
  (`...\ur-dn`) and `DOTNET_INSTALL_DIR` keeps my `/ur-dn`, so the string compare says `no:` on GitHub and lci; only
  the RUNNER_TEMP path inside the marker differs.
- GitHub lists `Post Run actions-rust-lang/setup-rust-toolchain@v1` (success) in the rust jobs; lci lists no post
  step there. With `cache: false` the only post-capable inner step (rust-cache) is skipped, so the GitHub post does
  nothing; post-step naming of composites is #200 (vc.md saw the same). The harness reported no diff.
- rust-cache (direct or nested in setup-rust-toolchain `cache: true`), setup-dotnet `cache: true`, setup-ruby
  `bundler-cache`: stop at `isFeatureAvailable()` (`rust-cache src/restore.ts:17`, `save.ts:20`): #161. Not run;
  ur-tools uses `cache: false` and made no GitHub cache.
- setup-rust-toolchain "Install rustup, if needed" (rustup-init without `--no-modify-path`, edits the shell profile
  or the HKCU PATH): not run (host rule); the guard step requires `rustup` on PATH. Already in the #209 comment (dtolnay).

## Host side effects and cleanup

- Removed: Windows clones `%TEMP%\lci-difftest-work\fx_ur-*` (~32 MB), private cache `%TEMP%\ur-tc` (192 MB, node 24
  seed), scratch `%TEMP%\ur`; WSL `~/difftest-work/fx_ur-*` (~32 MB), `/tmp/ur-tc`, `/tmp/ur`. No lci-slots entries
  (no `--isolate` runs). No GitHub cache from fx/ur-* refs (`gh cache list`: none).
- Unchanged: see Checked and matching (host state). Shared lci action cache: no new action commit from my runs.
- Pushed branches (kept): `fx/ur-tools`, `fx/ur-min-vbcs`, `fx/ur-min-vbcs2`.
- Not committed (for the orchestrator): `fixtures/ur-*` (~37 KB), `findings/ur.md`, `findings/ur_tool.py`,
  `findings/out_ur_1..3.log`. Harness output `out/ur-*` (git-ignored, ~0.25 MB).
