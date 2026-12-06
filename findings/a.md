# Findings: prefix `a` (Python, Go, Rust)

lci versions:
- Windows: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64, ldflags)`
- WSL: `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4062fdff3576ab3e6109373301aee273fb, 2026-12-06T10:21:13Z, go1.27.4, linux/amd64, buildinfo)`

Environment notes (not bugs):
- Windows host has no MSVC build tools (`link.exe`). Rust steps that link (build, test, run) are gated to Linux in the fixtures.
- WSL has no `pwsh`: `shell: pwsh` steps fail on lci Linux (exit -1).
- The Windows host ran out of commit memory several times (`git clone` malloc of 1 GB, `WinError 1455`). Failed sides were rerun alone.

Ruled out:
- Documented design: setup-uv `version` is not installed (ADR 0069/0041 gap). A version that does not exist (`3.99`, `1.99.0`) and a multi-line setup-python version list give a warning plus a `failure:version-mismatch` gap (ADR 0041; ADR 0073 "Failure": a failed download keeps the host tool; with no host tool the step fails). So a `continue-on-error` setup step is `success` on Windows (host tool) where GitHub has `failure`. Remote actions are off by default (ADR 0093).
- Checked, not a bug: after a failed composite step, lci prints empty `##[group]` headers for the skipped later steps but does not run them (local `./` composite test).
- Harness nit: a step that fails before a process starts (missing `working-directory`, failed setup) has exit code -1 in lci; GitHub prints no exit code line. Outcomes match.

## Fixtures

15 fixtures (12 + 3 `a-min-*`).

| fixture | windows | linux |
|---|---|---|
| a-py-pytest | MATCH | MATCH |
| a-go-test | 1 diff: `GOROOT` set (F1) | 1 diff: `GOROOT` set (F1) |
| a-rust-test | MATCH (linking steps gated to Linux) | MATCH |
| a-py-uv | 4 diffs: uv `version` not installed (ADR gap); `cache-hit`, `UV_CACHE_DIR` (F3) | same |
| a-py-shells | MATCH | env gap: pwsh missing in WSL |
| a-go-toolchain | 1 diff: setup-go output `go-version` (F2) | F2 + env gap (pwsh missing) |
| a-go-jobs | MATCH | MATCH |
| a-rust-lint (dtolnay, `remote_actions: true`, `RUSTUP_HOME` in `RUNNER_TEMP`) | MATCH except my probe `rustup_home_isolated` (lci `RUNNER_TEMP` has no `_temp` in its path; not a bug) | same |
| a-py-setup | 1 diff: bad version (ADR 0041/0073) | 2 diffs: bad version, multi-version list (ADR 0041/0073) |
| a-go-setup | 1 diff: bad version (ADR 0041/0073) | harness nit only |
| a-py-env | MATCH (harness nit) | MATCH (harness nit) |
| a-go-env | MATCH | MATCH |
| a-min-goroot | 1 diff (F1) | 1 diff (F1) |
| a-min-gotoolchain-v5 | 1 diff, v5 job (F2); v6 job MATCH | same |
| a-min-uv-cache | 5 diffs (F3a, F3b) | 5 diffs (F3a, F3b) |

## Findings

### F1. setup-go exports GOROOT; GitHub setup-go@v5 does not

Status: documented in ADR 0073 ("go also gets `GOROOT`"), but differs from GitHub. Orchestrator decides.

- OS: both
- Minimal workflow (`fixtures/a-min-goroot`):

```yaml
name: a-min-goroot
on: push
jobs:
  goroot:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-go@v5
        with:
          go-version: '1.24.6'
          cache: false
      - shell: bash
        run: |
          echo "DIFF::goroot_env=${GOROOT:-unset}" | sed 's/=[^u].*/=set/'
```

- Steps: `python harness/difftest.py all a-min-goroot` (or `lci run --json` in a repository with this workflow).
- Expected (GitHub): `GOROOT` is not in the step environment: `DIFF::goroot_env=unset` on both OSes. Run: https://github.com/sankalphs/lci-difftest/actions/runs/47641340959 (also a-go-test: https://github.com/sankalphs/lci-difftest/actions/runs/47640932839).
- Actual (lci): `DIFF::goroot_env=set` on Windows and Linux.
- Likely cause: `internal/shims/toolchain.go:462` (`res.Env["GOROOT"] = t.Dir`); also passed in `internal/shims/setup.go:974` (`goBinPath`). Impact on later steps is not tested; a script that tests `$GOROOT` sees a different value.
- Duplicate check: "GOROOT" in sankalphs/lci and Sathvikar01/lci: no match.

### F2. setup-go@v5 `go-version-file` installs the `toolchain` version; GitHub v5 installs the `go` line version

- OS: both
- Minimal workflow (`fixtures/a-min-gotoolchain-v5`), with `go.mod`:

```
module example.com/tc

go 1.23.0

toolchain go1.24.6
```

```yaml
name: a-min-gotoolchain-v5
on: push
jobs:
  tc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        id: go
        with:
          go-version-file: go.mod
          cache: false
      - shell: bash
        run: |
          echo "DIFF::setup_out=${{ steps.go.outputs.go-version }}"
          echo "DIFF::installed=$(GOTOOLCHAIN=local go env GOVERSION)"
  tc6:   # same job with actions/setup-go@v6
```

- Steps: `python harness/difftest.py all a-min-gotoolchain-v5`.
- Expected (GitHub): setup-go@v5 installs go 1.23.0: `installed=go1.23.0` on both OSes. setup-go@v6 installs go 1.24.6 (`tc6` job: `installed=go1.24.6`). Run: https://github.com/sankalphs/lci-difftest/actions/runs/47642478629.
- Actual (lci): the v5 job also installs go 1.24.6: `installed=go1.24.6` (Windows and Linux). The v6 job matches.
- Side effect on the output: in the minimal fixture `setup_out` is `1.24.6` on both sides, because GitHub v5 reads the version from `go version` in the workspace and `GOTOOLCHAIN=auto` switches to 1.24.6. With the `go.mod` in a subdirectory (`a-go-toolchain`, `go-version-file: svc/go.mod`), GitHub v5 gives `go-version=1.23.0` and lci gives `1.24.6`. Run: https://github.com/sankalphs/lci-difftest/actions/runs/47641065540.
- Likely cause: `internal/shims/versionfile.go:56` takes the `toolchain` line for every setup-go major. Other setup-go rules check the major (`actionMajor` at `internal/shims/setup.go:766`, `goDepFile` at `:1242`). Fix: use the `go` line when `actionMajor(c.Uses)` is 1-5 (the v6 job confirms v6 uses `toolchain`).
- Duplicate check: Sathvikar01/lci #284 (CLOSED) "setup-go uses the toolchain directive even when GOTOOLCHAIN is local" is related but different (GOTOOLCHAIN=local, not the action major). Searches "go-version-file", "toolchain go.mod setup-go": no other match.

### F3a. setup-uv: `cache-hit` is `false` with `enable-cache: false`; GitHub leaves it empty

Status: low priority. ADR 0069 line 23 says `enable-cache` has no local effect (a note), but does not cover the output.

- OS: both
- Minimal workflow (`fixtures/a-min-uv-cache`):

```yaml
name: a-min-uv-cache
on: push
jobs:
  uvc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        cache: ['false', 'true']
    runs-on: ${{ matrix.os }}
    steps:
      - uses: astral-sh/setup-uv@v6
        id: uv
        with:
          enable-cache: ${{ matrix.cache }}
          ignore-nothing-to-cache: true
      - shell: bash
        run: |
          echo "DIFF::cache_hit=${{ steps.uv.outputs.cache-hit }}"
          echo "DIFF::uv_cache_dir=${UV_CACHE_DIR:+set}"
          echo "DIFF::uv_cache_dir_is_cache=$([ -n "$UV_CACHE_DIR" ] && [ "$(uv cache dir)" = "$UV_CACHE_DIR" ] && echo yes || echo no)"
```

- Steps: `python harness/difftest.py all a-min-uv-cache`.
- Expected (GitHub): `enable-cache: false` gives an empty `cache-hit`; `enable-cache: true` gives `false`. Run: https://github.com/sankalphs/lci-difftest/actions/runs/47641524229 (also a-py-uv: https://github.com/sankalphs/lci-difftest/actions/runs/47641057272).
- Actual (lci): `cache_hit=false` for both values.
- Likely cause: `internal/shims/setup.go:756`: uv falls to the `default:` case, which sets `cache-hit=false` without reading `enable-cache`. setup-java has the same kind of guard at `:752`.
- Duplicate check: "setup-uv", "setup-uv cache-hit", "enable-cache" in both repos: no match.

### F3b. setup-uv does not set `UV_CACHE_DIR`

Status: not in ADR 0069 or 0042. May be a deliberate choice to keep the host uv cache; orchestrator decides.

- OS: both
- Minimal workflow: same as F3a.
- Expected (GitHub): `UV_CACHE_DIR` is set for both `enable-cache` values, and `uv cache dir` prints it (`uv_cache_dir=set`, `uv_cache_dir_is_cache=yes`). Run: https://github.com/sankalphs/lci-difftest/actions/runs/47641524229.
- Actual (lci): `uv_cache_dir` empty, `uv_cache_dir_is_cache=no` (Windows and Linux).
- Likely cause: no code sets `UV_CACHE_DIR` in `internal/shims` (the uv shim result in `internal/shims/setup.go` sets only `UV_PYTHON`, `:829`).
- Duplicate check: "UV_CACHE_DIR" in both repos: no match. Sathvikar01/lci #650 (CLOSED) "setup-uv drops the custom tool directories" is near but covers the tool directories, not the cache directory.
