# Findings t (version matrices: python, node, go, java)

lci versions: Windows `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64, ldflags)`; WSL `lci 0.0.0-20261206102113-bfbcbe4062fd` (bfbcbe4, same tree).
GitHub images: ubuntu-26.04, windows-2025-vs2026.

## 1. setup-python: `allow-prereleases: true` drops the free-threaded request (`3.13t` gets the regular build, no warning)

- OS: both.
- Minimal workflow (`fixtures/t-min-py-ft-prerel`):

```yaml
on: push
jobs:
  ft:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        allow: [true, false]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-python@v5
        id: py
        with:
          python-version: '3.13t'
          allow-prereleases: ${{ matrix.allow }}
      - shell: bash
        run: |
          python -c "import sysconfig;print('DIFF::gil_disabled=' + str(sysconfig.get_config_var('Py_GIL_DISABLED')))"
          echo "DIFF::out_ends_t=$([[ '${{ steps.py.outputs.python-version }}' == *t ]] && echo yes || echo no)"
```

- Steps: `python harness/difftest.py all t-min-py-ft-prerel`. Precondition for the silent case: a regular 3.13 is in the lci tool cache (here `cpython-3.13.18` on WSL, `cpython-3.13.7` on Windows). With an empty cache, lci probably passes `~3.13.0-0t` to uv, uv rejects it (F2), and the host python is used with a mismatch warning (not tested).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47670406342): all 4 legs get a free-threaded 3.13 (`gil_disabled=1`, output `3.13.xt`).
- Actual (lci, Windows and WSL): `allow=false` legs match. `allow=true` legs get a regular 3.13 build (`gil_disabled=0`, output without `t`). No warning, no mismatch: the log says only `using the local python 3.13.18 at .../cpython-3.13.18-linux-x86_64-gnu/bin/python3 (lci tool cache)`. A `3.14t` request with `allow-prereleases: true` on WSL silently used the host `/usr/bin/python` 3.14.4 (GIL build).
- Impact: a job that needs a free-threaded python (`sys._is_gil_enabled()` false) is green on GitHub and red on lci (`t-py-pre`, legs `3.13t` and `3.14t`, both OSes).
- Likely cause: `internal/shims/setup.go:348-353` (`requestEarlier`) rewrites `3.13t` to `~3.13.0-0t` for allow-prereleases. `freeThreadedRE` (`internal/shims/setup.go:890`, `^\d+\.\d+(?:\.\d+)?t$|...`) no longer matches, so `wantsFreeThreaded` (`:894`) is false, `MatchInstalled` (`internal/shims/toolchain.go:59`) takes a regular cached build, and the free-threaded check at `setup.go:671` is skipped.
- Duplicate check: none open. Related, CLOSED on Sathvikar01/lci: #300 (strict accepts a regular build for 3.13t), #515, #829, #830 (free-threaded cache lookups), #572 (allow-prereleases rewrite). This is the interaction of the #572 rewrite with the #300/#515 checks.

## 2. setup-python: with `allow-prereleases: true` (or an `X.Y-dev` request) a version that is not cached never downloads: uv rejects `~X.Y.0-0` / `X.Y-dev`, lci falls back to the host python

- OS: both (on WSL `3.14-dev` is hidden by the host python 3.14).
- Scope: `allow-prereleases: true` is common in real matrices. With it, every plain `X.Y` request is rewritten to `~X.Y.0-0`, so ANY version that is not on the host or in the lci tool cache cannot download, also a final release. Here 3.15 is a final release (uv lists `cpython-3.15.2`; the `level` marker is `final` on GitHub and lci). Control: in `t-py-matrix` plain `3.9`/`3.10` without the flag downloaded with uv.
- Precondition: the requested version is not in the lci tool cache (`lci cache info`; `lci tools remove python@3.15` first).
- Minimal workflow (`fixtures/t-min-py-prerel-uv`):

```yaml
on: push
jobs:
  pre:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        spec: ['3.15-dev', '3.15', '3.14-dev']
        include:
          - {spec: '3.15-dev', allow: false}
          - {spec: '3.15', allow: true}
          - {spec: '3.14-dev', allow: false}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.spec }}
          allow-prereleases: ${{ matrix.allow }}
      - shell: bash
        run: python -c "import sys;print('DIFF::mm=%d.%d' % sys.version_info[:2])"
```

- Steps: `python harness/difftest.py all t-min-py-prerel-uv`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47670410914): `3.15-dev` and `3.15` (allow-prereleases) give python 3.15; `3.14-dev` gives 3.14.
- Actual (lci): Windows gives the host 3.11 for all three; WSL gives the host 3.14 for both 3.15 requests. Each is a `version-mismatch` gap with a warning. The step log (WSL):

```
lci: installing python 3.15-dev with /home/sankalp/.local/bin/uv
##[notice]lci could not get python 3.15-dev into the tool cache: uv python install 3.15-dev: exit status 2: error: `3.15-dev` is not a valid Python download request; ...
lci: installing python ~3.15.0-0 with /home/sankalp/.local/bin/uv
##[notice]lci could not get python ~3.15.0-0 into the tool cache: uv python install ~3.15.0-0: exit status 2: error: `~3.15.0-0` is not a valid Python download request; ...
```

- uv 0.13.13 on WSL. uv accepts `3.15` and `>=3.15.0a0,<3.16` (`uv python list <req> --only-downloads` gives `cpython-3.15.2`).
- Likely cause: `internal/shims/toolchain.go:212` `uvSpecs`: `uvAlt` does not parse `X.Y-dev` or the semver `~X.Y.0-0` that `setup.go:352` makes for allow-prereleases, so `plainUVSpec` (`:241`) passes the raw string to `uv python install`. For `X.Y-dev`, ADR 0073 says a pre-release downloads "when the request names one"; it names one.
- Shared cause with F1: both come from the allow-prereleases rewrite at `internal/shims/setup.go:352` (`pyMajorMinorRE` `^(\d+\.\d+)(t?)$` keeps the `t`, giving `~3.13.0-0t`). One issue or two is the orchestrator's choice.
- Duplicate check: none found ("-dev uv", "not a valid Python download request", "pre-release python uv", "prerelease python download" on both repos).

## 3. setup-go@v5: `go-version` output is the installed version; GitHub reports the toolchain that a workspace go.mod switches to

- OS: both.
- Minimal workflow (`fixtures/t-min-go-output-switch`), `go.mod` = `module example.com/sw` / `go 1.22.0`:

```yaml
on: push
jobs:
  v5:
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
          go-version: '1.21'
          cache: false
      - shell: bash
        run: |
          echo "DIFF::out=${{ steps.go.outputs.go-version }}"
          echo "DIFF::installed=$(cd / && GOTOOLCHAIN=local go env GOVERSION)"
  v6:   # same with actions/setup-go@v6 (control)
```

- Steps: `python harness/difftest.py all t-min-go-output-switch`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47670416670): v5 `out=1.22.0` (installed `go1.21.13`). setup-go v5 `src/main.ts:65,88` runs `go version` in the workspace with GOTOOLCHAIN unset (auto), so the go.mod `go 1.22.0` line switches the toolchain and the output is that version. v6 sets `GOTOOLCHAIN=local` first (`setGoToolchain`), so v6 `out=1.21.13`.
- Actual (lci, Windows and WSL): v5 `out=1.21.13`. v6 matches.
- Also seen in `t-go-matrix` (go.mod `go 1.22` + `toolchain go1.22.12`, `go-version: '1.21'`): GitHub `1.22.12`, lci `1.21.13`.
- Likely cause: `internal/shims/setup.go:762` sets `go-version` from the probed tool (`f.Raw`), not from `go version` run in the workspace for setup-go < v6.
- Duplicate check: related, not the same: sankalphs/lci #40 (OPEN, v5 `go-version-file` installs the `toolchain` line; its body notes the v5 output comes from `go version` in the workspace) and Sathvikar01/lci #155 (CLOSED, v6 GOTOOLCHAIN). No issue for the `go-version` input case.

## Ruled out (design or environment)

- `pypy3.10` (`t-py-matrix`): lci uses CPython (Windows host 3.11, WSL host 3.14). GitHub PyPy 3.10. ADR 0073: pypy keeps ADR 0041 (host tool). On WSL the leg is green on lci and red on GitHub, with no `version-mismatch` gap; the step log has only `##[notice]cannot check pypy3.10 (only CPython is checked); found python 3.14.4`.
- `3.9` on ubuntu (`t-py-matrix`): GitHub setup-python@v5 fails: `The version '3.9' with architecture 'x64' was not found for Ubuntu 26.04.` lci installs 3.9.25 with uv. Image availability, environment.
- `3.x` with `allow-prereleases: true` (`t-py-pre`): GitHub 3.15; lci the matching host python (3.11 / 3.14). ADR 0073 step 1: a matching host tool wins.
- setup-go `oldstable` on Windows: host go 1.27 vs GitHub 1.26. Already in f.md "Ruled out" (ADR 0041/0086).
- setup-node 24 on Windows: npm 12 vs GitHub npm 11. The host node 24.22.3 has a globally upgraded npm 12.2.0. Environment.
- setup-node `lts/*`, `latest`, `node`: not run; known design (host node). `lts/iron`, `lts/jod` match.
- setup-java 8/11/17/21 (`t-java-matrix`): lci does not download java (ADR 0073); legs get host java 25 (Windows) / 21 (WSL) with a `version-mismatch` gap, so GitHub-red legs 8 and 11 are green on lci, with the warning. `JAVA_HOME_<v>_X64` is unset on a mismatch; zulu gets the Temurin host. `java_on_path_is_home=no` on WSL is a fixture artifact (`/usr/bin/java` symlink).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| t-py-matrix | pypy3.10 diffs (design) | 3.9 (env), pypy3.10 (design) | 47669627393 |
| t-py-pre | F1 (3.13t, 3.14t), F2 (3.15, 3.15-dev, 3.14-dev), 3.x (design) | F1, F2, 3.x (design) | 47669631759 |
| t-node-matrix | npm_major on 24 (env) | MATCH | 47669635629 |
| t-go-matrix | F3 (1.21 output), oldstable (design) | F3 | 47669640839 |
| t-java-matrix | design only (no java download) | design only | 47669645241 |
| t-min-py-ft-prerel | F1 | F1 | 47670406342 |
| t-min-py-prerel-uv | F2 | F2 | 47670410914 |
| t-min-go-output-switch | F3 (v5); v6 MATCH | F3 (v5); v6 MATCH | 47670416670 |
