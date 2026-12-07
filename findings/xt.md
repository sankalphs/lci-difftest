# Findings xt: package managers and toolchains (pnpm, Yarn Berry, npm workspaces + Turborepo, uv, Poetry, Hatch, PDM, .NET, Rust, Go)

lci version: Windows `0.0.0-dev+5b2d0a9`, WSL `0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9).
Fixtures with more than one job use `difftest.json` `{"lci_args": ["--isolate"]}` (jobs mutate files; lci shares one workspace otherwise).
Generators: `findings/xt_gen_js.py` (JS), `xt_gen_py.py` (uv, Poetry, Hatch), `xt_gen_net.py` (.NET), `xt_gen_rsgo.py` (Rust, Go), `xt_gen_pdm.py` (PDM). `findings/xt_show.py <fixture>` prints the GitHub conclusions and markers.

## Findings

## 1. setup-node `cache: yarn`/`pnpm` runs the package-manager probe in the workspace root, not in the directory of `cache-dependency-path`: a sub-project fails setup-node (false red)

- OS: both (Windows and Linux). lci 5b2d0a9.
- Fixture: `fixtures/xt-min-node-pm-subdir`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47757802122
- Setup: the repository root is an npm project (`package.json` has `"packageManager": "npm@10.9.2"`). The site in `website/` is a Yarn 4 project (`"packageManager": "yarn@4.5.3"`, `yarn.lock`). corepack shims are on PATH. This layout (backend in the root, docs or front end in a sub-directory with its own package manager) is common.

Minimal workflow (`.github/workflows/ci.yml`, each OS):
```yaml
on: push
env:
  COREPACK_ENABLE_DOWNLOAD_PROMPT: '0'
jobs:
  website:
    runs-on: ${{ matrix.os }}
    strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - run: |
          d="$RUNNER_TEMP/corepack-bin"; mkdir -p "$d"
          corepack enable --install-directory "$d"
          echo "$d" >> "$GITHUB_PATH"
      - run: |
          echo "DIFF::root_yarn=$(yarn --version >/dev/null 2>&1 && echo ok || echo fails)"
          echo "DIFF::website_yarn=$(cd website && yarn --version)"
      - id: node
        uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: yarn
          cache-dependency-path: website/yarn.lock
      - working-directory: website
        run: yarn install --immutable
```
Steps to reproduce: `python harness/difftest.py all xt-min-node-pm-subdir` (or `lci run --json` in a clone of branch `fx/xt-min-node-pm-subdir`).

- Expected (GitHub): every step passes on both OSes. `root_yarn=fails`, `website_yarn=4.5.3`. setup-node finds the project directories from the files that `cache-dependency-path` matches and runs `yarn --version` and `yarn config get cacheFolder` in each of them (`website/`), so the root `packageManager` does not matter.
- Actual (lci, both OSes): the second setup-node step fails, the install step is skipped, the job is red:
  `##[error]The 'yarn --version' command failed with exit code: 1: This project is configured to use npm because <workspace>\package.json has a "packageManager" field`.
- Likely cause: `internal/shims/setup.go:1300` `pmCacheFolder` runs `yarn --version` / `yarn config get cacheFolder` / `pnpm store path --silent` once, through `c.Host.Run` (`internal/runner/shim.go:34`, `Dir: h.dir` = the step directory, the workspace root). It ignores `cache-dependency-path`. setup-node (`cache-utils.ts` `getCacheDirectories`) runs the command in every unique directory of the matched dependency files (the workspace root only when the input is empty). The same cause can give a false green in the other direction: a sub-project whose package-manager command fails, while the root command passes.
- Duplicate check: no match on sankalphs/lci ("yarn --version", "cache-dependency-path yarn", "pnpm store path", "setup-node yarn"). Sathvikar01/lci #568 (closed, "setup-node accepts a package manager whose cache command fails") and #318 (closed, pnpm absent) added this probe; they do not cover the directory.
- Worth an issue: yes (false red on a common monorepo layout, both OSes).

## 2. setup-python `cache: pip` passes when `pip cache dir` fails (pip cache disabled by `PIP_NO_CACHE_DIR`): GitHub fails the setup step (false green)

- OS: both. lci 5b2d0a9.
- Fixture: `fixtures/xt-min-py-pipcache-off`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47769866920
- Setup: the job env disables the pip cache (`PIP_NO_CACHE_DIR: '1'`, also possible through `pip.conf` / `PIP_CONFIG_FILE`). The step still asks setup-python for `cache: pip`. Then `pip cache dir` exits 1 with `ERROR: pip cache commands can not function since cache is disabled.`

Minimal workflow:
```yaml
on: push
jobs:
  nocache:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    env:
      PIP_NO_CACHE_DIR: '1'
    steps:
      - uses: actions/checkout@v4        # requirements.txt exists
      - id: py
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: pip
      - run: echo "DIFF::after_setup=reached"
```
Steps to reproduce: `python harness/difftest.py all xt-min-py-pipcache-off`.

- Expected (GitHub, both OSes): the setup-python step fails, the job is red. Linux: `##[error]The process '/opt/hostedtoolcache/Python/3.12.16/x64/bin/pip' failed with exit code 1`; Windows: `##[error]Command failed: pip cache dir`. setup-python (`cache-distributions/pip-cache.ts` `getCacheGlobalDirectories`) runs `pip cache dir` in the main step and throws on a non-zero exit (the GitHub logs show this path; the action source also throws on any stderr output, not tested). The control job (same step, no `PIP_NO_CACHE_DIR`) passes on both sides.
- Actual (lci, both OSes): setup-python passes, `after_setup=reached`, the job is green. The later marker `pip_cache_dir=fails` is equal on GitHub and lci: lci passes `PIP_NO_CACHE_DIR` to the steps; only the probe in the setup step is missing.
- Likely cause: `internal/shims/setup.go:718` `checkCacheDeps` checks only the dependency-file globs for setup-python. It runs no `pip cache dir` (setup-node has the matching probe `pmCacheFolder`, `setup.go:1300`, for pnpm/yarn only). A probe needs the PATH of the new python (the venv/`res.Path`) and the step env.
- Duplicate check: no match on sankalphs/lci or Sathvikar01/lci ("pip cache dir", "PIP_NO_CACHE_DIR", "Could not get cache folder path"). Same family, different cause: #57 (pip cache dir missing, post step), #152 (cache: poetry without poetry passes: lci runs no package-manager command for setup-python). It can go into #152 as "setup-python runs no package-manager probe (pip cache dir, poetry config)".
- Worth an issue: low-medium. A false green, but the setup (pip cache disabled plus `cache: pip`) is not common. A comment on #152 is enough.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xt-js-pnpm (pnpm/action-setup v4 + setup-node cache pnpm, workspace filters, frozen lockfile on CI) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47756384527 |
| xt-js-yarn (Yarn 4 PnP via corepack, setup-node cache yarn, immutable on CI) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47756392481 |
| xt-js-turbo (npm workspaces + Turborepo 2.3 filters/--continue) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47756400789 |
| xt-py-uv (uv workspace, setup-uv v6 enable-cache, `uv sync --locked`, stale lock, `uv run --package`) | 1 diff: `uv_env` (Windows UV_TOOL_DIR/UV_TOOL_BIN_DIR defaults, ADR 0069 design) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47757039723 |
| xt-py-poetry (pip install poetry 2 + setup-python cache poetry, in-project venv, `poetry check --lock`, `poetry sync`) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47757047002 |
| xt-py-hatch (hatch version/build/test/fmt --check, planted F401) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47757055630 |
| xt-min-node-pm-subdir | finding 1 | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/47757802122 |
| xt-dotnet (setup-dotnet v4 global-json-file + DOTNET_INSTALL_DIR, NuGet lock files `--locked-mode`, xUnit, `dotnet format --verify-no-changes`) | 1 diff: `cache_hit` empty (remote action, no cache service, #161) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47757808249 |
| xt-go-x (setup-go v5 go-version-file without go.sum, CGO off/on, vet, golangci-lint-action v8 errcheck, failing test, `-race` data race) | MATCH (only exit-code list: lci logs exit 1 for the failed golangci-lint-action process, GitHub logs `issues found`; conclusions and markers equal) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47758983202 |
| xt-min-py-pipcache-off | finding 2 | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/47769866920 |
| xt-min-node-pm-subdir2 (pnpm 9.15 in `web/` via action-setup `package_json_file`, root `packageManager: npm`, setup-node cache pnpm with `cache-dependency-path`) | MATCH | only probe markers before setup-node: WSL has no node, so the pnpm shim fails (`exec: node: not found`; environment). Conclusions equal. pnpm 9 does not refuse the root npm `packageManager`, so finding 1 does not show with pnpm. | https://github.com/sankalphs/lci-difftest/actions/runs/47770025577 |
| xt-py-pdm (pdm-project/setup-pdm v4 + pdm 2.22.3, Linux only, `pdm lock`/`install --frozen-lockfile`, scripts with env and exit 3, stale `pdm lock --check`, failing pytest) | n/a (ubuntu-only, 0 jobs on Windows: no comparison. On Windows setup-pdm misses lci's tool-cache layout and likely runs the python-versions installer on the host) | no comparison: setup-pdm fails twice with `Socket closed before the connection was established`. Environment, confirmed: WSL node 24 cannot fetch `https://pdm.fming.dev/install-pdm.py` (IPv4 ETIMEDOUT within node's default 250 ms happy-eyeballs attempt, IPv6 ENETUNREACH); with `--network-family-autoselection-attempt-timeout=5000` it gets 200 (`findings/xt_fetch_test.sh`). See xt-py-pdm2. | https://github.com/sankalphs/lci-difftest/actions/runs/47769872309 |
| xt-py-pdm2 (xt-py-pdm + workflow `NODE_OPTIONS: --network-family-autoselection-attempt-timeout=5000`) | n/a (ubuntu-only) | MATCH (all markers: outputs python-version 3.12.16 / pdm-version 2.22.3, in-project venv, script env, exit 3, stale lock, pytest failure) | https://github.com/sankalphs/lci-difftest/actions/runs/47770824034 |
| xt-rust-x (dtolnay/rust-toolchain stable + rustfmt/clippy/wasm32 target, `cargo fmt --check`, wasm build, clippy `-D warnings`, taiki-e/install-action cargo-nextest, failing test) | nextest only: `cargo test --no-run` fails with `linking with link.exe failed` (no MSVC linker, environment; checked in the step log); fmt-wasm and clippy MATCH | nextest only: install-action runs `sudo apt-get update`, hangs on the password prompt (#208, killed by hand); fmt-wasm and clippy MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47758977402 |

## Ruled out (environment, design or known)
- setup-uv on Windows without `tool-dir`/`tool-bin-dir`: GitHub sets `UV_TOOL_DIR`/`UV_TOOL_BIN_DIR` under `RUNNER_TEMP` and adds the bin dir to PATH; lci does not. Documented in ADR 0069 ("the Windows defaults under RUNNER_TEMP are not set"). Effect: `uv tool install` in lci writes into the host user's `~/.local/bin`.
- setup-node/setup-python/setup-go `cache-hit` is always `false` in lci (ADR 0086, no dependency cache); GitHub gives `true` on a warm second run. Design.
- golangci-lint-action failure: lci lists exit code 1 for the action process, GitHub logs `##[error]issues found` and no process exit line. Harness exit-code list only; conclusions and `lint_outcome` equal.
- Rust Windows legs that link (nextest) fail: no MSVC linker on the host. taiki-e/install-action on Linux runs `sudo apt-get update` and hangs on the password prompt (#208).
- Not run: Gleam/rebar3 (setup-beam needs `ImageOS`, see zi-beam; Windows OTP installer can ask for elevation), Gradle toolchains, Dart, sbt. Dart, sbt, Gradle (Kotlin) and setup-beam were already covered by zi-dart, zm-scala, zm-kotlin and zi-beam. Gradle toolchains through several `java-version` lines are the known last-version rule (below). Not run again.
- Multi-line `python-version`/`java-version` lists (tox/nox/hatch matrices, Gradle toolchains via `JAVA_HOME_17_X64`): lci installs only the last version (#566 rule, see f.md). Not tested again.

## Host side effects
- pnpm/action-setup writes `~/setup-pnpm` on both hosts; the pnpm store is in the user's local app data / `~/.local/share/pnpm`.
- dtolnay/rust-toolchain runs the host rustup: it sets the default toolchain to stable and adds rustfmt, clippy and the wasm32-unknown-unknown target on both hosts. taiki-e/install-action put cargo-nextest 0.9.85 into `~/.cargo/bin` on Windows.
- setup-pdm (WSL) installed CPython 3.12.16 from actions/python-versions into `~/.cache/lci/toolcache/Python/3.12.16/x64` (setup-python's own tool-cache layout, next to lci's `python/cpython-*`).
- Helper scripts for WSL step logs: `findings/xt_wsl_log.sh <workdir> <job> <step...>`, `xt_wsl_grep.sh <workdir> <job> <step> <regex>` (run with `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 -- sh /mnt/d/...`).
- corepack downloads yarn 4.5.3 into the corepack home (`%LOCALAPPDATA%\node\corepack`, `~/.cache/node/corepack`). Shims go to `$RUNNER_TEMP/corepack-bin` only (no #45 leak).
