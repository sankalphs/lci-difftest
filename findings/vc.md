# VC findings: Rust projects (setup-rust-toolchain, dtolnay/rust-toolchain, rust-cache, cargo)

lci build: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Method: `python harness/difftest.py all <fixture>`.
Every Rust job writes `RUSTUP_HOME=$RUNNER_TEMP/rustup` and `CARGO_HOME=$RUNNER_TEMP/cargo` to `GITHUB_ENV` in its
first step, then a guard step fails the job if `rustup` is missing or the homes are not in RUNNER_TEMP, and sets the
`minimal` profile. (`${{ runner.temp }}` is not allowed in workflow/job `env:` on GitHub, so the brief's literal form
was not used.) The Windows host has no MSVC linker: Windows legs run only steps that do not link.

Earlier coverage (not repeated): ws.md, zj.md, xt.md (dtolnay @stable/@1.80.0/@nightly/@master outputs, components,
targets, rust-toolchain.toml, RUSTFLAGS deny, clippy/fmt, failing test), #161 (rust-cache returns at
`isFeatureAvailable()`), #96 (problem matchers), #209 (dtolnay changes the host rustup default).

Summary: 8 fixtures; 3 findings (1 medium, 2 low); the Rust actions and cargo behaviour match apart from known #161.
Logs: `findings/out_vc_1.log` .. `out_vc_7.log`.

## 1. actions/cache restore writes through hard links: a file outside the cache path gets the cached bytes (and a read-only one becomes writable)

- OS: both (Windows and Linux). lci 5b2d0a9.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48033167010 (fixture `vc-min-cache-hardlink`).
- Minimal workflow (`fixtures/vc-min-cache-hardlink/.github/workflows/hl.yml`, shortened):

```yaml
on: push
jobs:
  hl:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: mkdir -p c keep; echo old > c/link.txt
      - uses: actions/cache/save@v4
        with: {path: c, key: 'vc-hl-${{ runner.os }}-${{ github.run_id }}'}
      - run: |
          echo new > keep/orig.txt
          rm c/link.txt; ln keep/orig.txt c/link.txt   # c/link.txt is now a hard link to keep/orig.txt
      - uses: actions/cache/restore@v4
        with: {path: c, key: 'vc-hl-${{ runner.os }}-${{ github.run_id }}', fail-on-cache-miss: true}
      - run: test "$(cat keep/orig.txt)" = new        # keep/ is not in the cache path
```

- Reproduce: `python harness/difftest.py all vc-min-cache-hardlink` (or `lci run --json` in a repo with this workflow).
- Expected (GitHub, both OSes): `c/link.txt` = `old`; `keep/orig.txt` stays `new`; link count of `keep/orig.txt` becomes 1
  (tar removes the old name first, then makes a new file). A read-only partner (`chmod 444 keep/ro.txt`) keeps its
  content and stays read-only. Job green.
- Actual (lci, Windows and WSL): `c/link.txt` = `old` and `keep/orig.txt` = `old` too (link count still 2); the
  read-only `keep/ro.txt` is made writable and gets `old-ro`. The last step fails: job red (false red; in other
  layouts a false green, see below).
- Rust impact: cargo `target/` dirs are full of hard links (`target/debug/<bin>` and `target/debug/deps/<bin>-<hash>`
  are one inode). On GitHub a restore of `target` usually lands in a fresh checkout. In lci the workspace is the
  user's tree and is shared by all jobs of a run (ADR 0040), so a restore can land on a newer target dir: a later job
  of the same run that restores an entry saved by an earlier job, a restore after a build in one job (as below), or,
  with `--actions-cache persist` (ADR 0095; the default store `run` is emptied at the run end), a restore over the
  user's own local `target/`. The restore then writes old bytes into a binary that cargo still thinks is fresh. Confirmed with `fixtures/vc-min-cargo-cachelink` (Linux only; GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48033435762): `cargo build` (prints `v1`), `actions/cache/save`
  of `target`, `cargo build --features v2` (`target/debug/app` is now a hard link, count 2, to the v2 binary in
  `deps/`), `actions/cache/restore` of `target`, then `cargo run --features v2`. GitHub prints `v2`. lci (WSL) prints
  `v1`: the restore wrote the v1 bytes through `target/debug/app` into the v2 binary in `deps/`, and cargo's
  fingerprint for the v2 build (not in the cache) still says fresh. So tests and runs use a stale binary (false green
  or false red).
- Likely cause: `internal/shims/cache_archive.go:477` `writeRestored`: an existing regular file is opened with
  `O_WRONLY|O_CREATE|O_TRUNC` (line 504) and written in place; a read-only one is first `os.Chmod`ed to add `0200`
  (line 497), which changes the shared inode. Only a symlink at `dst` is removed first. GNU tar and bsdtar unlink the
  old file before they extract (default "replace, not overwrite in place" behaviour). Side note: the archive writer
  (line 185) stores each hard-linked name as a separate `TypeReg` member (no `TypeLink`), so restored files never
  share an inode again (GitHub tar keeps the link inside the archive; lower impact: size only).
- Contract: ADR 0094 says "A restore replaces a link at the path (it does not write through it) and a read-only file,
  as tar does"; ADR 0102 keeps these checks. Hard links are not named, and the read-only case is not replaced but
  chmod-ed and written in place, so lci does not do what tar does. Not fixed on main (no commit after 5b2d0a9 touches
  `internal/shims/cache_archive.go`).
- Duplicate check: `gh issue list --search "hard link" / hardlink / "write through"` on sankalphs/lci: none.
  Sathvikar01/lci#669 (tool-cache tar drops hard-link entries, another code path), Sathvikar01/lci#666 (failed restore
  overwrites workspace files) are near but different.
- lci version: 0.0.0-dev+5b2d0a9 (Windows and WSL).
- Severity: medium (silent change of files outside the cache path, including read-only ones; stale build outputs).

## 2. (low) actions/cache save drops hard links inside the cache path: restored names are separate files

- OS: both. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48034502107 (fixture `vc-min-cache-savelink`).
- lci version: 0.0.0-dev+5b2d0a9. Reproduce: `python harness/difftest.py all vc-min-cache-savelink`.
- Minimal workflow (`fixtures/vc-min-cache-savelink/.github/workflows/sl.yml`, shortened):

```yaml
on: push
jobs:
  sl:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: mkdir -p c; echo one > c/a.txt; ln c/a.txt c/b.txt
      - uses: actions/cache/save@v4
        with: {path: c, key: 'vc-sl-${{ runner.os }}-${{ github.run_id }}'}
      - run: rm -rf c
      - uses: actions/cache/restore@v4
        with: {path: c, key: 'vc-sl-${{ runner.os }}-${{ github.run_id }}', fail-on-cache-miss: true}
      - run: |
          echo "DIFF::after=$(stat -c %h c/a.txt) $(stat -c %h c/b.txt)"
          echo two >> c/a.txt; echo "DIFF::b_follows=$(tr '
' ' ' < c/b.txt)"
```

- Expected (GitHub, both OSes): link counts `2 2`; `c/b.txt` = `one two` (tar keeps the second name as a hard-link member).
- Actual (lci, Windows and WSL): `1 1`; `c/b.txt` = `one`. Each name is restored as its own file (and the archive holds
  the bytes twice).
- Likely cause: `internal/shims/cache_archive.go:185`: every regular file becomes a `tar.TypeReg` member; there is no
  inode tracking and no `tar.TypeLink` on save or restore (restore switch at line 303 has no `TypeLink` case).
- Rust note: a cached cargo `target/` or `~/.cargo/bin` (all rustup proxies are one inode) is restored as N copies; the
  entry is larger than on GitHub. Behaviour change is limited to code that writes one name and reads the other.
- Contract: ADR 0094 lists what members keep (mode, symlink target, mtime) and does not name hard links; not a
  documented gap.
- Duplicate check: none on sankalphs/lci ("hard link", "hardlink"); Sathvikar01/lci#669 is the tool-cache extractor
  (another code path, closed).
- Severity: low.

## 3. (low) A failed step inside a composite action loses its exit code (failures[].exit_code -1, no "exit code N" in the log)

- OS: both. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48034494160 (fixture `vc-min-comp-exitcode`).
  Also seen in `vc-rust-pin` (setup-rust-toolchain with a missing `rust-src-dir`, run 48033987416) and in zj.md
  (dtolnay@master without `toolchain`, run 47711491170).
- lci version: 0.0.0-dev+5b2d0a9. Reproduce: `python harness/difftest.py all vc-min-comp-exitcode`, or `lci run --json`
  in a repo with the files below and read `result.failures[0].exit_code`.
- Minimal fixture:

```yaml
# .github/actions/c/action.yml
name: c
description: inner step fails with exit 3
runs:
  using: composite
  steps:
    - run: echo inner; exit 3
      shell: bash
# .github/workflows/c.yml
on: push
jobs:
  comp:
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/c
```

- Expected (GitHub): the inner step logs `##[error]Process completed with exit code 3.`; the job fails.
- Actual (lci, Windows and WSL): the job fails, but the log has only
  `##[error]step 1 (Run echo inner; exit 3) of ./.github/actions/c failed`, and `lci run --json` gives
  `failures[0].exit_code: -1` (with `error` = that text). The real code 3 is in no field and no log line, so an agent
  cannot tell `exit 3` from `exit 1` or from a crash. (A plain run step gives `exit_code: 3` correctly.)
- Likely cause: `internal/runner/action.go:341-346`: when an inner step failed, the composite returns `-1` and an error
  text; `failed.ExitCode` is not passed up, and the inner runner does not print the "Process completed with exit
  code" line.
- Duplicate check: sankalphs/lci "composite exit code", "inner step exit code": none (#302 is the shell-missing case of
  an empty `failures[].code`). Sathvikar01/lci: none close (Sathvikar01/lci#298 is a job-if error with exit code 0).
- Contract: docs/agents.md says each failure has `exit_code`; no ADR (0043, 0097) documents -1 for a composite.
  Not fixed on main (commits after 5b2d0a9 on `internal/runner/action.go` change composite if:/continue-on-error/
  outputs/posts, not the exit code).
- Severity: low (agent and log information only; the job result is right).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vc-min-envv | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48031613794 |
| vc-rust-srt (run 1, GitHub only, probe fix after) | - | - | https://github.com/sankalphs/lci-difftest/actions/runs/48031605194 |
| vc-rust-srt | 1 diff: `c_CACHE_ON_FAILURE` (#161) | 1 diff: same | https://github.com/sankalphs/lci-difftest/actions/runs/48032021518 |
| vc-min-cache-hardlink | F1: keep_orig/keep_ro/after_links/writable, job red | F1: same | https://github.com/sankalphs/lci-difftest/actions/runs/48033167010 |
| vc-min-cargo-cachelink (ubuntu only) | skipped (os) | F1: `run_v2` v1 vs v2, job red | https://github.com/sankalphs/lci-difftest/actions/runs/48033435762 |
| vc-min-art-hardlink | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48033767498 |
| vc-rust-pin | F3: exit codes GitHub=[1, 101] lci=[101] | F3: same | https://github.com/sankalphs/lci-difftest/actions/runs/48033987416 |
| vc-min-comp-exitcode | F3: exit codes GitHub=[3] lci=[] | F3: same | https://github.com/sankalphs/lci-difftest/actions/runs/48034494160 |
| vc-min-cache-savelink | F2: after `1 1` vs `2 2`, b_follows | F2: same | https://github.com/sankalphs/lci-difftest/actions/runs/48034502107 |

## Comment candidates

- None. rust-cache (direct with `save-if: false`, and nested in setup-rust-toolchain with the default `cache: true`)
  shows the #161 diffs again (`CACHE_ON_FAILURE` unset in lci, `false` on GitHub); the nested setup-rust-toolchain
  case is already in #161. The nested rust-cache post is skipped on GitHub too (`end-action ... __Swatinem_rust-cache;
  outcome=skipped` in the post section), so the post steps match apart from #200 naming.

## Notes

- `${{ runner.temp }}` is not allowed in workflow/job `env:` on GitHub; all Rust jobs write RUSTUP_HOME/CARGO_HOME to
  GITHUB_ENV in a first step instead, guarded (rustup on PATH, homes under RUNNER_TEMP, `rustup set profile minimal`,
  `auto-self-update disable`). rustup was found on PATH on all four sides, so no rustup-init ran.
- `cargo +1.79.0 -V` (my "toolchain not installed" probe in vc-rust-pin) auto-installs 1.79.0 with rustup 1.28+, on
  GitHub and on both hosts (rc 0 everywhere). An unplanned extra download (into RUNNER_TEMP, removed at job end).
- Host rustup: Windows 1.29.2, WSL 1.29.3 (GitHub's runner rustup was not compared; I printed it as a plain line).
- The Windows host cannot link (no MSVC): `cargo test`/`cargo run`/the hang case/the cargo cache-link case ran on
  Linux only.
- The cache restore bug (F1) also matters for the classic Rust `actions/cache` snippet with `~/.cargo/bin/`: in lci
  `~` is the real home (ADR 0087, #327), and the rustup proxies there are all one inode. I did not run that case
  (host rule: never write under `~`).

## Checked and matching

- vc-min-envv (both OSes): empty env values are present (`[[ -v ]]`, Python `in os.environ`, pwsh
  `GetEnvironmentVariable`) for workflow/job/step `env: ''`, `${{ '' }}`, `${{ null }}`, a missing event key, YAML `~`,
  GITHUB_ENV `F_EMPTY=` and an empty heredoc, and composite step env from an empty/never-passed input. So
  setup-rust-toolchain's `[[ ! -v X ]]` tests behave the same (vc-rust-srt: job env `RUST_BACKTRACE: ''` and
  `CARGO_INCREMENTAL: ''` are kept empty by the action on all sides).
- vc-rust-srt (both OSes), one stable download per job:
  - setup-rust-toolchain@v1 (`toolchain: stable`, `components: clippy, rustfmt`, `cache: false`, `matcher: false`,
    `rust-src-dir: ws`): outputs `rustc-version`, `cargo-version`, `cachekey`, `rustup-version` set; exported
    `CARGO_PROFILE_DEV_DEBUG=0`, `CARGO_TERM_COLOR=always`, `RUSTFLAGS=-D warnings`, `CARGO_UNSTABLE_SPARSE_REGISTRY`,
    `CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse`; `rustup override set` on the `ws` dir (reason `directory override`,
    1 override), root toolchain, `cargo` first on PATH = the home `.cargo/bin` proxy on all sides.
  - Workspace with two crates: `cargo check -p alpha` 0; `--workspace` 101 under `-D warnings` (unused variable);
    `--locked` with a matching lock 0; clippy `needless_bool` (101 with RUSTFLAGS deny, 0 without, 101 with
    `-- -D warnings`); `cargo fmt --check` 0/1 with one `Diff in`; compile error `--message-format short` location
    `src/lib.rs:2:5: error[E0308]` (`src\lib.rs` on Windows); `cargo metadata --locked` with a stale Cargo.lock 101 +
    "because --locked was passed"; tree stays clean.
  - Linux: `cargo test` planted failure rc 101, `test result: FAILED. 1 passed; 1 failed`, step outcome failure;
    `cargo run` exit code 3 passes through; a hanging test under step `timeout-minutes: 1` is killed with its test
    binary (0 left after the step).
  - dtolnay/rust-toolchain@stable after it: `name` stable, 12-char `cachekey` equal to setup-rust-toolchain's,
    `CARGO_HOME` kept, `rustup default` set (root active toolchain), the ws override stays.
  - The last step (deny warnings) fails the job on all sides; the `green` job passes.
- vc-rust-pin (both OSes): dtolnay@1.83.0 (`components: rustfmt`): `name` 1.83.0, `cachekey` 2024112690b3, rustc
  1.83.0 at root and in `sub`; RUSTFLAGS unset after dtolnay; setup-rust-toolchain with `rust-src-dir: sub` reads
  `sub/rust-toolchain.toml` (file branch, `override: false`): rustc-version, same cachekey, 0 overrides, reason
  `overridden by`; planted unused variable 101/0; edition 2024 crate fails on 1.83 (101); missing `rust-src-dir`
  fails the action (outcome failure under continue-on-error; only the exit code is missing, F3).
- vc-min-art-hardlink (both OSes): download-artifact@v4 over an existing hard link / symlink writes through on GitHub
  too (`keep_h` = artifact content; Linux symlink target changed). lci matches. So F1 is specific to the cache shim.

## Ruled out

- vc-rust-srt run 1: `broken_loc` was empty on GitHub because `CARGO_TERM_COLOR=always` coloured the short message;
  fixed with `--color never` (fixture artifact).
- rust-cache (`cache-hit`, post step, `save-if`): #161, already filed with the nested setup-rust-toolchain case.
- setup-rust-toolchain problem matcher (`matcher: true` default): #96.
- Moving refs `@v1`/`@v2`/`@stable` were current in the lci action cache (refs dirs refreshed today), so no stale ref.

## Host side effects and cleanup

- Downloads (all into each job's RUNNER_TEMP, removed by lci at job end; no `/tmp/lci-*` or `%TEMP%\lci-*` dir with
  `rustup`/`cargo` is left): Windows stable+clippy+rustfmt (srt), 1.83.0+rustfmt and 1.79.0 (pin); WSL stable+clippy+
  rustfmt (srt), stable (cargo-cachelink), 1.83.0+rustfmt and 1.79.0 (pin). Estimate about 0.8 GB in total.
- Host rustup unchanged: Windows `~/.rustup/settings.toml` (default msvc, profile minimal, no overrides) and toolchain
  list; WSL settings, toolchains, `~/.cargo/bin` listing and `.profile`/`.bashrc` mtimes (before/after snapshot diff).
- lci tool cache: no entry added (nothing newer than the start of my runs, Windows depth 2; WSL toolcache listing
  unchanged).
- lci remote action cache gained `dtolnay/rust-toolchain` `ae1d787cccfc25e920bb60bcd7666e8217f9a191` (the `1.83.0`
  ref) on both hosts (Windows dtolnay dir now 163 KB, WSL 276 KB). Shared cache, not removed.
- actions/cache store: lci kept no entry (the per-clone `.git/lci/actions-cache` did not exist after the runs; the
  clones are removed). GitHub caches made by my fixtures (5 entries: vc-hl-Linux/Windows ~0.3 KB each, vc-sl-Linux/Windows
  ~0.3 KB each, vc-cl 1.0 MB) were deleted; none left for `fx/vc-*` refs.
- Removed: Windows clones `%TEMP%\lci-difftest-work\fx_vc-*` (8), WSL `~/difftest-work/fx_vc-*` (8), scratch repo for
  the local composite check. No lci-slots entries (no `--isolate` runs).
- Pushed branches (kept): `fx/vc-min-envv`, `fx/vc-rust-srt`, `fx/vc-min-cache-hardlink`, `fx/vc-min-cargo-cachelink`,
  `fx/vc-min-art-hardlink`, `fx/vc-rust-pin`, `fx/vc-min-comp-exitcode`, `fx/vc-min-cache-savelink`.
- Not committed: `fixtures/vc-*`, `findings/vc.md`, `findings/out_vc_1..7.log` (the orchestrator commits them).
