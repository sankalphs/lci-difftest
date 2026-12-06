# Findings zj: Rust and Go toolchain details (rust-toolchain.toml, dtolnay, setup-rust-toolchain, rust-cache, go.work, GOTOOLCHAIN, go env)

lci versions:
- Windows: `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d29ff15b44fcfcb9d2f125b6fd0efc, 2026-12-06T21:12:29Z, go1.27.4, windows/amd64, ldflags)`
- WSL: `lci 0.0.0-20261206211229-5b2d0a9df5d2 (5b2d0a9df5d2..., go1.27.4, linux/amd64, buildinfo)`

Notes:
- lci has no Rust shim: dtolnay/rust-toolchain, actions-rust-lang/setup-rust-toolchain and Swatinem/rust-cache run as remote actions (`.lci.yml` `remote_actions: true`, ADR 0093). Each Rust job sets `RUSTUP_HOME=$RUNNER_TEMP/rustup`, because the actions run `rustup default` / `rustup override set` on the host.
- The Windows host has no MSVC linker. The Rust Windows legs only run steps that do not link (`cargo check`, `clippy`, `fmt` of a lib, `cargo metadata`). `cargo test` runs on Linux only.
- Fixture generator: `findings/zj_files.py`.
- Host note: these runs left the go1.21.4, go1.25.0 and go1.25.5 toolchain modules in the host GOMODCACHE (Windows and WSL), and node 24 runs rust-cache from the lci tool cache.

## 1. Remote node actions get no cache service: Swatinem/rust-cache does nothing (no CARGO_INCREMENTAL=0, no CACHE_ON_FAILURE, post step skipped on failure)

- Status: no ADR covers it (0042, 0093, 0094, 0095 checked). It can be a gap/enhancement like #153; the orchestrator decides.
- OS: both
- Minimal workflow (`fixtures/zj-min-rust-cache`, `.lci.yml` = `remote_actions: true`, a Cargo lib with no dependencies):

```yaml
name: zj-min-rust-cache
on: push
jobs:
  svc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: Swatinem/rust-cache@v2
        id: rc
        with:
          save-if: false
          cache-on-failure: true
      - shell: bash
        run: |
          echo "DIFF::cache_hit=${{ steps.rc.outputs.cache-hit }}"
          echo "DIFF::CACHE_ON_FAILURE=${CACHE_ON_FAILURE-unset}"
          echo "DIFF::CARGO_INCREMENTAL=${CARGO_INCREMENTAL-unset}"
      - name: planted failure
        run: exit 1
  envset:   # same, with job env CACHE_ON_FAILURE: 'true' (control for post-if)
```

- Steps: `python harness/difftest.py all zj-min-rust-cache` (or `lci run --json` in a repository with this workflow and `remote_actions: true`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47712293579): rust-cache prints its "Cache Configuration" and "... Restoring cache ...". It exports `CACHE_ON_FAILURE=true` and `CARGO_INCREMENTAL=0`. `cache-hit=false` (miss). After the planted failure, `Post Run Swatinem/rust-cache@v2` runs (`success`), because `post-if: success() || env.CACHE_ON_FAILURE == 'true'`.
- Actual (lci, Windows and Linux): the main step prints only `Swatinem/rust-cache@v2: running with node 24.22.3 from the lci tool cache`. `CACHE_ON_FAILURE=unset`, `CARGO_INCREMENTAL=unset`; `cache-hit=false` matches. In `svc` the post step is `skipped` (`skip:if-false`). In the `envset` control (CACHE_ON_FAILURE from the job env) the post step runs on lci too, so post-if evaluation is correct. The cause is the missing cache service.
- Cause: rust-cache `src/restore.ts` starts with `if (!cacheProvider.cache.isFeatureAvailable()) { setCacheHitOutput(false); return; }`. `@actions/cache` `isFeatureAvailable()` needs `ACTIONS_CACHE_URL` (v1) or `ACTIONS_RESULTS_URL` (v2, plus `ACTIONS_CACHE_SERVICE_V2`/runtime token). lci sets none of them for a node action. (These env names come from memory of the toolkit, not verified here.) So a remote action that checks the toolkit cache first, as rust-cache does, silently skips its body. It exports no env, and its post-if then evaluates differently. rust-cache also cleans the target dir; I did not verify that this is skipped. Builds after it differ: incremental compilation stays on.
- Likely cause in lci: `internal/runner/action.go:474-494` (`runNode`) builds the node action env (INPUT_*, STATE_*, GITHUB_ACTION*). No `ACTIONS_RUNTIME_TOKEN` / `ACTIONS_RESULTS_URL` / `ACTIONS_CACHE_URL` is set anywhere in `internal/` (grep). The lci cache store (ADR 0042/0094/0095) serves only the `actions/cache` shim. No ADR says that remote node actions have no cache service (ADR 0093 does not mention it).
- Also seen in `zj-rust-file` job `rust-cache` (run https://github.com/sankalphs/lci-difftest/actions/runs/47711495933): same diffs, and `Post Run Swatinem/rust-cache@v2` is `skip:if-false` after the planted clippy failure. The nested rust-cache inside actions-rust-lang/setup-rust-toolchain (`cache: true`, default) is affected the same way. GitHub's `arl` log has `Cache Configuration` and `... Restoring cache ...`. The lci log of that step (`lci logs rust.yml/arl --step 3`) has only `Swatinem/rust-cache@c193711...: running with node 24.22.3 from the lci tool cache`. Its `CARGO_INCREMENTAL=0` came from setup-rust-toolchain itself, so the `arl` job markers matched.
- Fix idea: serve the existing actions-cache store through a local cache-service endpoint (`ACTIONS_RESULTS_URL` + token) for node actions. Or document it as a gap and give a note when a remote node action has `@actions/cache` in its bundle.
- Duplicate check: sankalphs/lci and Sathvikar01/lci searched for "rust-cache", "isFeatureAvailable", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_CACHE_URL", "@actions/cache", "remote action cache", "CARGO_INCREMENTAL", "post-if". No match. The closest issues are about other things: #148 and #44 (remote action file cache) and Sathvikar01 #557 and #130 (post-if evaluation, closed).

## Minor (orchestrator decides; probably not worth an issue)

- A failed step inside a composite action has no exit code in the lci result. GitHub prints `##[error]Process completed with exit code 1.` for the inner step. lci prints `##[error]step 1 (Parse toolchain version) of dtolnay/rust-toolchain@master failed`, and the outer step has no exit code (harness: "failing exit codes GitHub=[1] lci=[]"). Outcome and conclusion match (`failure/success` under continue-on-error). Seen in `zj-rust-dt` job `stable` (dtolnay@master with no `toolchain` input), run https://github.com/sankalphs/lci-difftest/actions/runs/47711491170.

## Ruled out (environment or known)

- `zj-go-work` `vet_msg` "GitHub=None": GitHub's setup-go problem matcher turned my `echo "DIFF::vet_msg=app/vetbad/vetbad.go:7:2: ..."` line into `##[error]DIFF::...`. The value is the same. Known: #96 (problem matchers ignored). The setup-rust-toolchain rust matcher annotations (`##[warning]` for rustc/rustfmt output) are #96 too.
- `zj-go-tc` first run: `go: downloading go1.x.y` vs `go1.x.y` came from my probe (`2>&1 | head -1`; the host GOMODCACHE already had the toolchains). I fixed the probe (`grep -v '^go: downloading'`) and reran: all GOTOOLCHAIN markers match (run 47712713942).
- `zj-go-tc` `v6-noinput` (Linux): `##[error]go is not installed or not on PATH`. WSL has no host go. The GitHub image has one. Environment. The Windows leg matched (`GOTOOLCHAIN=local` is exported with no inputs).
- `CGO_ENABLED` on Windows: the host has no gcc (`0`), and GitHub has gcc. It is printed as a plain line, not a DIFF. `-race` runs on Linux only.
- `go-version-file: go.work` with a `toolchain` line is not tested: same cause as #40.

## Checked and matching

- dtolnay/rust-toolchain `@1.80.0`, `@nightly`, `@stable`, `@master`:
  - Outputs: `name`, `cachekey` (and its length for nightly/stable).
  - `components: clippy, rustfmt` and `targets: wasm32-unknown-unknown` are installed.
  - `rustup show active-toolchain`: name and reason (`default`).
  - `cargo +1.80.0`, `cargo +nightly fmt`, `cargo +1.79.0` (not installed) rc, `RUSTUP_TOOLCHAIN=1.80.0`.
  - `CARGO_HOME` is exported with the `.cargo` shape; `CARGO_INCREMENTAL=0`; `CARGO_TERM_COLOR=always`.
  - The job env `CARGO_TERM_COLOR: never` / `CARGO_INCREMENTAL: '1'` is kept.
  - The required-input failure under continue-on-error.
- `rust-toolchain.toml` at the root (channel 1.80.0, components, targets, profile minimal):
  - Read by rustup (`rustup toolchain install` with no args) and by actions-rust-lang/setup-rust-toolchain@v1 with no `toolchain` input. Reason `overridden by rust-toolchain.toml`.
  - The outputs `rustc-version`, `cargo-version`, `cachekey` and `rustup-version`.
  - The default `RUSTFLAGS=-D warnings` makes the planted `cargo check` fail on both sides.
  - With `toolchain: 1.80.0` + `override: true`: the directory override beats the file. The job env `RUSTFLAGS` is kept.
  - Planted check deny, clippy, fmt and the failing test (Linux) match.
- Legacy plain `rust-toolchain` file (`1.80.0`) at the root (`zj-rust-legacy`): setup-rust-toolchain with no `toolchain` input. Active `1.80.0`, reason `overridden by .../rust-toolchain`, `rustc-version` output; the planted check fails under the action's `RUSTFLAGS`.
- go.work with two modules:
  - `go list -m`, `go list ./...` and `go test ./...` from the workspace root.
  - `GOWORK=off go build` fails (no require line).
  - `go vet` rc and message; `gofmt -l` list; `go work sync`.
  - `go env` GOFLAGS/GOPROXY/GOSUMDB/GOTOOLCHAIN/GOAMD64/GOEXE/GO111MODULE.
  - Shapes: GOPATH (`@HOME/go`), GOCACHE (Linux `@HOME/.cache/go-build`, Windows `@LOCALAPPDATA/go-build`), GOMODCACHE = GOPATH/pkg/mod, GOROOT (`@TOOLCACHE/go/VER/x64`); GOPATH/GOCACHE/GOMODCACHE env unset.
  - `-race` on Linux: the race-free package passes; the planted race fails with `WARNING: DATA RACE`; `CGO_ENABLED=0 -race` error; CGO_ENABLED=1 on Linux.
- GOTOOLCHAIN:
  - setup-go v5: unset, so `toolchain go1.25.5` / `go 1.25.0` auto-switches.
  - setup-go v6: exports `local`, so the newer module fails with the same message.
  - The job env `GOTOOLCHAIN: auto` with v6, and the step env `GOTOOLCHAIN: go1.25.5`.
  - `go1.24.6+auto`, `go1.24.6+path`, `path`, an older `go1.21.4` (go.mod requires newer).
  - The workflow env `go1.24.6+auto` with v5.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zj-rust-dt | 1 diff: composite inner exit code (minor) | 1 diff: same | 47711491170 |
| zj-rust-file | 3 diffs: F1 (rust-cache job) | 3 diffs: F1 | 47711495933 |
| zj-go-work | 1 diff: vet_msg (#96 matcher, ruled out) | 1 diff: same | 47711501824 |
| zj-go-tc (run 1) | probe artifact only (`go: downloading`) | probe artifact + v6-noinput (no host go in WSL, env) | 47711506827 |
| zj-go-tc (run 2, fixed probe) | MATCH | v6-noinput only (env) | 47712713942 |
| zj-rust-legacy | MATCH | MATCH | 47712719037 |
| zj-min-rust-cache | 3 diffs + post skipped: F1 | 3 diffs + post skipped: F1 | 47712293579 |
