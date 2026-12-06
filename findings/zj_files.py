"""Write the zj-* fixtures (Rust toolchains, Go workspaces/toolchains). Run: python findings/zj_files.py"""
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures')

CARGO = '''[package]
name = "zjlib"
version = "0.1.0"
edition = "2021"

[dependencies]
'''

# Planted: unused variable (warning; error with -D warnings), clippy bool_comparison,
# bad formatting (fmt --check), one failing test (Linux only: Windows cannot link).
LIB = '''pub fn add(a: i32, b: i32) -> i32 {
    let unused_planted = 1;
    a + b
}

pub fn is_on(x: bool) -> bool {
    if x == true { return true; }
    false
}

pub fn   badly_formatted( ) -> i32 { 7 }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn passing_add() {
        assert_eq!(add(2, 2), 4);
    }

    #[test]
    fn failing_planted() {
        assert_eq!(add(2, 2), 5, "planted failure");
    }
}
'''

GITIGNORE = 'target/\nCargo.lock\n'

ISOLATE = '''      - name: isolate rustup home (lci runs remote actions on the host)
        shell: bash
        run: echo "RUSTUP_HOME=$RUNNER_TEMP/rustup" >> "$GITHUB_ENV"
'''

PROBE = '''      - name: probes
        shell: bash
        run: |
          rustup --version 2>/dev/null | head -1
          at=$(rustup show active-toolchain 2>/dev/null | head -1)
          echo "active: $at"
          tc=$(echo "$at" | cut -d' ' -f1 | sed -E 's/-(x86_64|aarch64)-.*$//')
          case "$tc" in nightly*) tc=nightly;; esac
          echo "DIFF::active_tc=$tc"
          reason=$(echo "$at" | sed -E 's/^[^ ]+ *//')
          case "$reason" in
            *"overridden by"*rust-toolchain.toml*) reason=file-toml;;
            *"overridden by"*rust-toolchain*) reason=file-legacy;;
            *"directory override"*) reason=dir-override;;
            *RUSTUP_TOOLCHAIN*) reason=env;;
            *default*) reason=default;;
          esac
          echo "DIFF::active_reason=$reason"
          echo "DIFF::rustc_channel=$(rustc --version | sed -E 's/^rustc ([0-9]+\\.[0-9]+)\\.[0-9]+(-nightly)?.*/\\1\\2/')"
          echo "DIFF::clippy=$(cargo clippy --version >/dev/null 2>&1 && echo yes || echo no)"
          echo "DIFF::rustfmt=$(cargo fmt --version >/dev/null 2>&1 && echo yes || echo no)"
          echo "DIFF::wasm_target=$(rustup target list --installed 2>/dev/null | grep -c wasm32-unknown-unknown)"
          echo "DIFF::env_names=$(env | grep -E '^(CARGO|RUST)[A-Z_]*=' | cut -d= -f1 | grep -v '^RUSTUP_HOME$' | sort | tr '\\n' ',')"
          for v in CARGO_INCREMENTAL CARGO_TERM_COLOR RUST_BACKTRACE RUSTFLAGS CARGO_PROFILE_DEV_DEBUG CARGO_REGISTRIES_CRATES_IO_PROTOCOL; do
            echo "DIFF::env_$v=$(printenv "$v" || echo unset)"
          done
          if [ -n "${CARGO_HOME:-}" ]; then
            case "$CARGO_HOME" in *.cargo) s=dotcargo;; *) s=other;; esac
            echo "DIFF::cargo_home=$s"
          else
            echo "DIFF::cargo_home=unset"
          fi
'''

LINT = '''      - name: check passes
        shell: bash
        run: RUSTFLAGS= cargo check
      - name: check deny warnings (planted)
        id: deny
        continue-on-error: true
        shell: bash
        run: RUSTFLAGS="-D warnings" cargo check
      - name: clippy deny (planted)
        id: clippy
        continue-on-error: true
        run: cargo clippy -- -D warnings
      - name: fmt check (planted)
        id: fmt
        continue-on-error: true
        run: cargo fmt --check
      - name: tests (Linux only, Windows host has no MSVC linker)
        if: runner.os == 'Linux'
        id: test
        continue-on-error: true
        run: cargo test
      - name: outcomes
        if: always()
        shell: bash
        run: |
          echo "DIFF::deny=${{ steps.deny.outcome }}"
          echo "DIFF::clippy_outcome=${{ steps.clippy.outcome }}"
          echo "DIFF::fmt_outcome=${{ steps.fmt.outcome }}"
          echo "DIFF::test_outcome=${{ steps.test.outcome }}"
'''

MATRIX = '''    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
'''

RUST_DT = '''# Rust toolchains through dtolnay/rust-toolchain (a remote composite action: lci has no Rust shim,
# so .lci.yml turns on remote_actions). Windows host has no MSVC linker: Windows legs only
# check/clippy/fmt a lib (no link); cargo test runs on Linux only.
name: zj-rust-dt
on: push
jobs:
  pinned:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - uses: dtolnay/rust-toolchain@1.80.0
        id: tc
        with:
          components: clippy, rustfmt
          targets: wasm32-unknown-unknown
      - name: outputs
        shell: bash
        run: |
          echo "DIFF::name=${{ steps.tc.outputs.name }}"
          echo "DIFF::cachekey=${{ steps.tc.outputs.cachekey }}"
          echo "DIFF::plus=$(cargo +1.80.0 --version | cut -d' ' -f2)"
          echo "DIFF::rustup_toolchain_env=$(RUSTUP_TOOLCHAIN=1.80.0 rustc --version | cut -d' ' -f2)"
''' + PROBE + LINT + '''
  nightly:
''' + MATRIX + '''    env:
      CARGO_TERM_COLOR: never
      CARGO_INCREMENTAL: '1'
    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - uses: dtolnay/rust-toolchain@nightly
        id: tc
        with:
          components: rustfmt
      - name: outputs
        shell: bash
        run: |
          echo "DIFF::name=${{ steps.tc.outputs.name }}"
          echo "DIFF::cachekey_len=$(printf %s '${{ steps.tc.outputs.cachekey }}' | wc -c)"
          echo "DIFF::plus_nightly_fmt=$(cargo +nightly fmt --version >/dev/null 2>&1 && echo yes || echo no)"
          echo "DIFF::plus_missing=$(cargo +1.79.0 --version >/dev/null 2>&1; echo $?)"
''' + PROBE + '''      - name: nightly check passes
        run: cargo +nightly check
      - name: fmt check (planted)
        id: fmt
        continue-on-error: true
        run: cargo fmt --check
      - name: outcome
        if: always()
        shell: bash
        run: echo "DIFF::fmt_outcome=${{ steps.fmt.outcome }}"

  stable:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - name: master without toolchain (planted, required input)
        id: notc
        continue-on-error: true
        uses: dtolnay/rust-toolchain@master
      - uses: dtolnay/rust-toolchain@stable
        id: tc
      - name: outputs
        if: always()
        shell: bash
        run: |
          echo "DIFF::notc=${{ steps.notc.outcome }}/${{ steps.notc.conclusion }}"
          echo "DIFF::name=${{ steps.tc.outputs.name }}"
          echo "DIFF::cachekey_len=$(printf %s '${{ steps.tc.outputs.cachekey }}' | wc -c)"
          echo "DIFF::cargo_on_path=$(command -v cargo >/dev/null && echo yes || echo no)"
''' + PROBE + '''      - name: check passes
        run: cargo check
'''

TOOLCHAIN_TOML = '''[toolchain]
channel = "1.80.0"
components = ["clippy", "rustfmt"]
targets = ["wasm32-unknown-unknown"]
profile = "minimal"
'''

RUST_FILE = '''# rust-toolchain.toml at the root (1.80.0 + clippy/rustfmt + wasm32 target), read by
# actions-rust-lang/setup-rust-toolchain@v1 and by rustup itself; Swatinem/rust-cache@v2.
# Remote actions (no lci shim) -> .lci.yml remote_actions: true. Windows host has no MSVC
# linker: Windows legs only check/clippy/fmt (no link); cargo test runs on Linux only.
name: zj-rust-file
on: push
jobs:
  arl:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - uses: actions-rust-lang/setup-rust-toolchain@v1
        id: tc
        with:
          cache-save-if: false
      - name: outputs
        shell: bash
        run: |
          echo "DIFF::rustc_version=$(echo '${{ steps.tc.outputs.rustc-version }}' | cut -d' ' -f2)"
          echo "DIFF::cargo_version=$(echo '${{ steps.tc.outputs.cargo-version }}' | cut -d' ' -f2)"
          echo "DIFF::rustup_version_set=${{ steps.tc.outputs.rustup-version != '' }}"
          echo "DIFF::cachekey=${{ steps.tc.outputs.cachekey }}"
''' + PROBE + LINT + '''      - name: plain check (RUSTFLAGS from the action, planted unused var)
        id: plain
        continue-on-error: true
        run: cargo check
      - name: plain outcome
        if: always()
        shell: bash
        run: echo "DIFF::plain_check=${{ steps.plain.outcome }}"

  arl-override:
''' + MATRIX + '''    env:
      RUSTFLAGS: --cfg zj_flag
      CARGO_TERM_COLOR: never
    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - uses: actions-rust-lang/setup-rust-toolchain@v1
        id: tc
        with:
          toolchain: 1.80.0
          override: true
          cache: false
          matcher: false
          components: rustfmt
      - name: outputs
        shell: bash
        run: echo "DIFF::rustc_version=$(echo '${{ steps.tc.outputs.rustc-version }}' | cut -d' ' -f2)"
''' + PROBE + '''      - name: check passes (RUSTFLAGS from job env, no -D warnings)
        run: cargo check

  rust-cache:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - name: install from the toolchain file
        shell: bash
        run: rustup show active-toolchain || rustup toolchain install
      - uses: Swatinem/rust-cache@v2
        id: rc
        with:
          save-if: false
          cache-on-failure: true
          shared-key: zj
      - name: outputs
        shell: bash
        run: |
          echo "DIFF::cache_hit=${{ steps.rc.outputs.cache-hit }}"
          echo "DIFF::cache_on_failure_env=${CACHE_ON_FAILURE-unset}"
''' + PROBE + '''      - name: check passes
        run: cargo check
      - name: clippy deny (planted, fails the job)
        run: cargo clippy -- -D warnings
'''

LCI_REMOTE = 'remote_actions: true\n'

RUST_LEGACY = '''# Legacy plain `rust-toolchain` file (1.80.0) at the root, read by rustup and by
# actions-rust-lang/setup-rust-toolchain@v1 (remote action -> remote_actions: true).
# Windows host has no MSVC linker: no linking steps (cargo check of a lib only).
name: zj-rust-legacy
on: push
jobs:
  legacy:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
''' + ISOLATE + '''      - uses: actions-rust-lang/setup-rust-toolchain@v1
        id: tc
        with:
          cache: false
          components: clippy
      - name: outputs
        shell: bash
        run: echo "DIFF::rustc_version=$(echo '${{ steps.tc.outputs.rustc-version }}' | cut -d' ' -f2)"
''' + PROBE + '''      - name: check passes
        shell: bash
        run: RUSTFLAGS= cargo check
      - name: plain check (action RUSTFLAGS, planted unused var)
        id: plain
        continue-on-error: true
        run: cargo check
      - name: outcome
        if: always()
        shell: bash
        run: echo "DIFF::plain_check=${{ steps.plain.outcome }}"
'''


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\n', encoding='utf-8') as f:
        f.write(text)


def rust(name, wf, extra=None):
    d = os.path.join(ROOT, name)
    w(os.path.join(d, 'Cargo.toml'), CARGO)
    w(os.path.join(d, 'src', 'lib.rs'), LIB)
    w(os.path.join(d, '.gitignore'), GITIGNORE)
    w(os.path.join(d, '.lci.yml'), LCI_REMOTE)
    w(os.path.join(d, '.github', 'workflows', 'rust.yml'), wf)
    for k, v in (extra or {}).items():
        w(os.path.join(d, k), v)


# ---------------- Go ----------------

GO_WORK = '''go 1.24.6

use (
	./app
	./liba
)
'''

GO_FILES = {
    'go.work': GO_WORK,
    'liba/go.mod': 'module example.com/liba\n\ngo 1.24.6\n',
    'liba/liba.go': 'package liba\n\n// Add adds.\nfunc Add(a, b int) int { return a + b }\n',
    'liba/liba_test.go': 'package liba\n\nimport "testing"\n\nfunc TestAdd(t *testing.T) {\n\tif Add(2, 2) != 4 {\n\t\tt.Fatal("add")\n\t}\n}\n',
    'liba/safe/safe.go': 'package safe\n\nimport "sync"\n\n// Count counts with a mutex.\nfunc Count(n int) int {\n\tvar mu sync.Mutex\n\tvar wg sync.WaitGroup\n\tc := 0\n\tfor i := 0; i < n; i++ {\n\t\twg.Add(1)\n\t\tgo func() {\n\t\t\tdefer wg.Done()\n\t\t\tmu.Lock()\n\t\t\tc++\n\t\t\tmu.Unlock()\n\t\t}()\n\t}\n\twg.Wait()\n\treturn c\n}\n',
    'liba/safe/safe_test.go': 'package safe\n\nimport "testing"\n\nfunc TestCount(t *testing.T) {\n\tif Count(50) != 50 {\n\t\tt.Fatal("count")\n\t}\n}\n',
    'liba/racy/racy.go': 'package racy\n\nimport "sync"\n\n// Count counts with a planted data race.\nfunc Count(n int) int {\n\tvar wg sync.WaitGroup\n\tc := 0\n\tfor i := 0; i < n; i++ {\n\t\twg.Add(1)\n\t\tgo func() {\n\t\t\tdefer wg.Done()\n\t\t\tc++\n\t\t}()\n\t}\n\twg.Wait()\n\treturn c\n}\n',
    'liba/racy/racy_test.go': 'package racy\n\nimport "testing"\n\nfunc TestCount(t *testing.T) {\n\t_ = Count(50)\n}\n',
    # app imports liba only through the workspace (no require line): GOWORK=off fails.
    'app/go.mod': 'module example.com/app\n\ngo 1.24.6\n',
    'app/app.go': 'package app\n\nimport "example.com/liba"\n\n// Double doubles.\nfunc Double(x int) int { return liba.Add(x, x) }\n',
    'app/app_test.go': 'package app\n\nimport "testing"\n\nfunc TestDouble(t *testing.T) {\n\tif Double(3) != 6 {\n\t\tt.Fatal("double")\n\t}\n}\n',
    'app/bad/bad_test.go': 'package bad\n\nimport "testing"\n\nfunc TestPlanted(t *testing.T) {\n\tt.Fatal("planted failure")\n}\n',
    'app/vetbad/vetbad.go': 'package vetbad\n\nimport "fmt"\n\n// Say has a planted vet error.\nfunc Say() {\n\tfmt.Printf("%d\\n", "not a number")\n}\n',
    'app/fmtbad/fmtbad.go': 'package fmtbad\n\n// Ugly is planted badly formatted code.\nfunc   Ugly( )  int {\nreturn 1}\n',
}

GO_WORK_WF = '''# go.work workspace with two modules; vet, gofmt, -race (Linux only: needs cgo/gcc).
name: zj-go-work
on: push
jobs:
  work:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v6
        id: go
        with:
          go-version-file: go.work
          cache: false
      - name: probes
        shell: bash
        run: |
          echo "DIFF::go_version_out=${{ steps.go.outputs.go-version }}"
          echo "DIFF::gotoolchain_env=${GOTOOLCHAIN-unset}"
          echo "DIFF::goversion=$(go env GOVERSION)"
          gw=$(go env GOWORK | tr '\\\\' '/')
          echo "DIFF::gowork_base=$(basename "$gw")"
          echo "DIFF::list_m=$(go list -m | tr '\\n' ',')"
          echo "DIFF::list_root=$(go list ./... 2>&1 | tr '\\\\' '/' | tr '\\n' ',')"
          for k in GOFLAGS GOPROXY GOSUMDB GOTOOLCHAIN GOAMD64 GOEXE GOOS GOARCH GO111MODULE GONOSUMDB GOPRIVATE GOINSECURE; do
            echo "DIFF::goenv_$k=$(go env $k)"
          done
          echo "cgo (env-dependent): $(go env CGO_ENABLED)"
          if [ "$RUNNER_OS" = Linux ]; then echo "DIFF::cgo_linux=$(go env CGO_ENABLED)"; fi
          norm() { tr '\\\\' '/' ; }
          gp=$(go env GOPATH | norm); gc=$(go env GOCACHE | norm); gm=$(go env GOMODCACHE | norm); gr=$(go env GOROOT | norm)
          if [ "$RUNNER_OS" = Windows ]; then
            h=$(cygpath -m "$USERPROFILE"); l=$(cygpath -m "$LOCALAPPDATA"); tcd=$(cygpath -m "$RUNNER_TOOL_CACHE")
          else
            h=$HOME; l=/none; tcd=$RUNNER_TOOL_CACHE
          fi
          shape() { local s=$1; s=${s/#$tcd/@TOOLCACHE}; s=${s/#$l/@LOCALAPPDATA}; s=${s/#$h/@HOME}; echo "$s"; }
          echo "DIFF::gopath_shape=$(shape "$gp")"
          echo "DIFF::gocache_shape=$(shape "$gc")"
          echo "DIFF::gomodcache_is_gopath_pkg_mod=$([ "$gm" = "$gp/pkg/mod" ] && echo yes || echo no)"
          echo "DIFF::goroot_shape=$(shape "$gr" | sed -E 's#/go/[0-9.]+/#/go/VER/#')"
          echo "DIFF::gopath_env=${GOPATH:+set}"
          echo "DIFF::gocache_env=${GOCACHE:+set}"
          echo "DIFF::gomodcache_env=${GOMODCACHE:+set}"
          echo "DIFF::goflags_env=${GOFLAGS-unset}"
          echo "DIFF::goproxy_env=${GOPROXY-unset}"
      - name: workspace tests pass
        run: go test ./liba/... ./app
      - name: rc probes
        shell: bash
        run: |
          set +e
          go test ./... >/dev/null 2>&1; echo "DIFF::rc_test_root=$?"
          go test ./app/... >/dev/null 2>&1; echo "DIFF::rc_test_app_all=$?"
          (cd app && GOWORK=off go build ./... >/dev/null 2>&1); echo "DIFF::rc_gowork_off=$?"
          (cd app && go build ./... >/dev/null 2>&1); echo "DIFF::rc_app_build=$?"
          go vet ./liba/... >/dev/null 2>&1; echo "DIFF::rc_vet_liba=$?"
          out=$(go vet ./app/... 2>&1); echo "DIFF::rc_vet_app=$?"
          echo "$out"
          echo "DIFF::vet_msg=$(echo "$out" | grep -v '^#' | head -1 | tr '\\\\' '/')"
          echo "DIFF::gofmt_l=$(gofmt -l . | tr '\\\\' '/' | sort | tr '\\n' ',')"
          go work sync >/dev/null 2>&1; echo "DIFF::rc_work_sync=$?"
          echo "DIFF::dirty_after=$(git status --porcelain | tr '\\n' ',')"
      - name: vet (planted)
        id: vet
        continue-on-error: true
        run: go vet ./app/...
      - name: gofmt (planted)
        id: gofmt
        continue-on-error: true
        shell: bash
        run: test -z "$(gofmt -l .)"
      - name: failing test (planted)
        id: bad
        continue-on-error: true
        run: go test ./app/bad
      - name: outcomes
        if: always()
        shell: bash
        run: |
          echo "DIFF::vet=${{ steps.vet.outcome }}"
          echo "DIFF::gofmt=${{ steps.gofmt.outcome }}"
          echo "DIFF::bad=${{ steps.bad.outcome }}"

  race:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v6
        with:
          go-version: '1.24.6'
          cache: false
      - name: race-free passes (Linux only; -race needs cgo and gcc, the Windows host has no gcc)
        if: runner.os == 'Linux'
        working-directory: liba
        run: go test -race ./safe
      - name: data race (planted)
        if: runner.os == 'Linux'
        id: racy
        continue-on-error: true
        working-directory: liba
        run: go test -race -count=1 ./racy
      - name: race probes
        if: runner.os == 'Linux'
        shell: bash
        working-directory: liba
        run: |
          set +e
          out=$(go test -race -count=1 ./racy 2>&1); echo "DIFF::rc_racy=$?"
          echo "DIFF::data_race=$(echo "$out" | grep -c 'WARNING: DATA RACE' | sed 's/^[1-9][0-9]*$/yes/')"
          out=$(CGO_ENABLED=0 go test -race ./safe 2>&1); echo "DIFF::rc_race_nocgo=$?"
          echo "DIFF::nocgo_msg=$(echo "$out" | head -1)"
          go test -count=1 ./racy >/dev/null 2>&1; echo "DIFF::rc_racy_norace=$?"
      - name: outcome
        if: always()
        shell: bash
        run: echo "DIFF::racy=${{ steps.racy.outcome }}"
'''

GO_TC_FILES = {
    'go.mod': 'module example.com/root\n\ngo 1.24.6\n',
    'root.go': 'package root\n\n// V is a value.\nconst V = 1\n',
    'newer/go.mod': 'module example.com/newer\n\ngo 1.25.0\n\ntoolchain go1.25.5\n',
    'newer/newer.go': 'package newer\n\n// V is a value.\nconst V = 2\n',
    'goline/go.mod': 'module example.com/goline\n\ngo 1.25.0\n',
    'goline/goline.go': 'package goline\n\n// V is a value.\nconst V = 3\n',
}

TC_PROBE = '''      - name: probes
        shell: bash
        run: |
          set +e
          echo "DIFF::gotoolchain_env=${GOTOOLCHAIN-unset}"
          echo "DIFF::root_goversion=$(go env GOVERSION)"
          echo "DIFF::newer_goversion=$(cd newer && go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::goline_goversion=$(cd goline && go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          (cd newer && go build ./... >/dev/null 2>&1); echo "DIFF::rc_newer_build=$?"
          echo "DIFF::newer_err=$(cd newer && go build ./... 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::step_tc=$(GOTOOLCHAIN=go1.25.5 go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::plus_auto=$(cd goline && GOTOOLCHAIN=go1.24.6+auto go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::plus_path=$(cd goline && GOTOOLCHAIN=go1.24.6+path go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::path_only=$(cd newer && GOTOOLCHAIN=path go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::old_tc=$(GOTOOLCHAIN=go1.21.4 go env GOVERSION 2>&1 | grep -v '^go: downloading' | head -1)"
          echo "DIFF::goenv_tc=$(go env GOTOOLCHAIN)"
'''

GO_TC_WF = '''# GOTOOLCHAIN: a toolchain/go line newer than the installed go (auto download), local, +auto,
# +path, setup-go v5 vs v6 (v6 exports GOTOOLCHAIN=local), job env vs the action's export.
name: zj-go-tc
on: push
jobs:
  v5:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        id: go
        with:
          go-version: '1.24.6'
          cache: false
      - shell: bash
        run: echo "DIFF::out=${{ steps.go.outputs.go-version }}"
''' + TC_PROBE + '''
  v6:
''' + MATRIX + '''    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v6
        id: go
        with:
          go-version: '1.24.6'
          cache: false
      - shell: bash
        run: echo "DIFF::out=${{ steps.go.outputs.go-version }}"
''' + TC_PROBE + '''      - name: newer module build (planted, GOTOOLCHAIN=local)
        id: newer
        continue-on-error: true
        working-directory: newer
        run: go build ./...
      - name: outcome
        if: always()
        shell: bash
        run: echo "DIFF::newer=${{ steps.newer.outcome }}"

  v6-jobenv:
''' + MATRIX + '''    env:
      GOTOOLCHAIN: auto
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v6
        id: go
        with:
          go-version: '1.24.6'
          cache: false
      - shell: bash
        run: echo "DIFF::out=${{ steps.go.outputs.go-version }}"
''' + TC_PROBE + '''      - name: step env wins
        shell: bash
        env:
          GOTOOLCHAIN: go1.25.5
        run: echo "DIFF::stepenv=$GOTOOLCHAIN $(go env GOVERSION)"

  v5-wfplus:
''' + MATRIX + '''    env:
      GOTOOLCHAIN: go1.24.6+auto
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        id: go
        with:
          go-version: '1.24.6'
          cache: false
''' + TC_PROBE + '''
  v6-noinput:
''' + MATRIX + '''    steps:
      - uses: actions/setup-go@v6
        id: go
        with:
          cache: false
      - shell: bash
        run: |
          echo "DIFF::gotoolchain_env=${GOTOOLCHAIN-unset}"
          echo "DIFF::out_set=${{ steps.go.outputs.go-version != '' }}"
'''


def go(name, files, wf):
    d = os.path.join(ROOT, name)
    for k, v in files.items():
        w(os.path.join(d, k), v)
    w(os.path.join(d, '.github', 'workflows', 'go.yml'), wf)


if __name__ == '__main__':
    rust('zj-rust-dt', RUST_DT)
    rust('zj-rust-file', RUST_FILE, {'rust-toolchain.toml': TOOLCHAIN_TOML})
    go('zj-go-work', GO_FILES, GO_WORK_WF)
    go('zj-go-tc', GO_TC_FILES, GO_TC_WF)
    rust('zj-rust-legacy', RUST_LEGACY, {'rust-toolchain': '1.80.0\n'})
    print('ok')
