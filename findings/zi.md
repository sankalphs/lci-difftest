# zi: setup actions without an lci shim (remote JavaScript actions, `remote_actions: true`)

lci: Windows `lci 0.0.0-dev+5b2d0a9` (windows/amd64); WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (linux/amd64).

Actions tested: denoland/setup-deno@v2, dart-lang/setup-dart@v1, mlugg/setup-zig@v2, erlef/setup-beam@v1,
swift-actions/setup-swift@v2, r-lib/actions/setup-r@v2. Each fixture: matrix ubuntu-latest + windows-latest (beam and
swift: Linux only), a passing job, one planted failing test, planted lint/format/analyze errors, two setup calls in one
job (s1, s2), and tool-cache shape markers (`tc.sh`: path relative to `RUNNER_TOOL_CACHE`, `<tool>/<ver>/<arch>` +
`<arch>.complete`, PATH entries). Wave 1 ran twice locally (second run on a warm lci tool cache).

---

## 1. Remote JavaScript actions get no cache service: `@actions/cache` restore/save do nothing (warnings), so a cache saved by one job is not restored in a later job of the same run

- OS: both
- lci version: 5b2d0a9
- Minimal workflow (`fixtures/zi-min-toolkit-cache`, `.lci.yml`: `remote_actions: true`):

```yaml
name: toolkit-cache
on: push
jobs:
  save:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DENO_DIR=$RUNNER_TEMP/denodir" >> "$GITHUB_ENV"
      - id: s
        uses: denoland/setup-deno@v2
        with: {deno-version: v2.1.4, cache: true, cache-hash: '${{ github.sha }}'}
      - shell: bash
        run: mkdir -p "$DENO_DIR" && echo "${{ github.sha }}" > "$DENO_DIR/zi-marker.txt"
  restore:
    needs: save
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DENO_DIR=$RUNNER_TEMP/denodir" >> "$GITHUB_ENV"
      - id: s
        uses: denoland/setup-deno@v2
        with: {deno-version: v2.1.4, cache: true, cache-hash: '${{ github.sha }}'}
      - shell: bash
        run: |
          if [ "$(cat "$DENO_DIR/zi-marker.txt" 2>/dev/null)" = "${{ github.sha }}" ]; then echo "DIFF::restore.marker=this-run"; else echo "DIFF::restore.marker=missing"; fi
```

- Steps: `python harness/difftest.py all zi-min-toolkit-cache`.
- Expected (GitHub, both OSes): the save job's post step logs `Cache saved with key: "deno-cache-Linux-X64-save-<sha>"`;
  the restore job logs `Cache key used: "deno-cache-Linux-X64-save-<sha>"` and sees the file: `restore.marker=this-run`.
  No warnings.
  https://github.com/sankalphs/lci-difftest/actions/runs/47712179029/job/146280233562 (restore, ubuntu),
  https://github.com/sankalphs/lci-difftest/actions/runs/47712179029/job/146280233589 (restore, windows).
- Actual (lci, Windows and WSL): `restore.marker=missing`. Every setup step warns
  `Failed to restore: getCacheEntry failed: Cache Service Url not found, unable to restore cache.` and every post step warns
  `Caching is not available. Caching is skipped.` (`cache.isFeatureAvailable()` is false). The run is `ok`, exit 0, no gap.
- Same in the bigger fixtures:
  - `zi-deno` job `deno` (cache NOT enabled): 2 extra warning annotations `Caching is not available. Caching is skipped.`
    (post steps of s1 and s2). GitHub logs `Caching is not enabled` as info (no annotation).
  - `zi-zig` (`mlugg/setup-zig@v2`, `use-cache` default true): 3 `Failed to restore: … Cache Service Url not found` and 3
    `Failed to save: reserveCache failed: Cache Service Url not found …` warnings per leg; GitHub has none.
- Impact: every remote action that uses the toolkit cache (`@actions/cache`: setup-deno `cache`, setup-zig, and many more)
  silently loses its cache, also between jobs of one run, while lci's own `actions/cache` shim keeps a per-run store that
  later jobs restore (ADR 0082). Extra warning annotations; an action that requires a hit (`fail-on-cache-miss`-like logic)
  fails locally only. No gap tells the user that caching was skipped.
- Likely cause: `internal/runner/action.go:494` `runNode` builds the environment with `r.processEnv`; the runner
  variables (`internal/runner/env.go:230-277`) have no `ACTIONS_CACHE_URL` / `ACTIONS_RESULTS_URL` /
  `ACTIONS_RUNTIME_TOKEN` / `ACTIONS_CACHE_SERVICE_V2`, and lci serves no cache API. ADR 0042 says "no action cache"
  locally, but ADR 0082 later added a per-run store for the shim only. Fix idea: serve the per-run cache store (ADR
  0082/0094) over the toolkit cache protocol (v2 twirp `ACTIONS_RESULTS_URL`) to remote node actions, or list a gap/note.
- Duplicates: no issue. Searched sankalphs/lci and Sathvikar01/lci for "Cache Service Url", "ACTIONS_CACHE_URL",
  "cache service remote action", "isFeatureAvailable" (only unrelated #94 matched).
  **Same root cause as `findings/zj.md` #1** (Swatinem/rust-cache gets no cache service). File them together: this
  section adds a setup-deno same-run save→restore repro and the setup-zig/setup-deno warning annotations. Note that
  `findings/y.md` "Ruled out" and `findings/ze.md` (setup-dotnet) listed the missing `ACTIONS_*` service variables as
  design (ADR 0042); ADR 0082 (line 22: "actions/cache is a store of one run", not limited to `--hosted`) is the reason to
  treat it as a gap: the shim restores across jobs of a run, toolkit users cannot.

---

## Notes (design, environment or already filed; no new issue)

- **setup-zig `use-tool-cache` default** (`zi-zig` job `zig-default`): lci installs Zig into `RUNNER_TOOL_CACHE`
  (`zig/0.13.0/x64` + `x64.complete`), GitHub runs it from the extract directory (`exe_in_tc` yes vs no). The action
  decides by `RUNNER_ENVIRONMENT !== 'github-hosted'`; lci sets `self-hosted` (ADR 0032). Design.
  https://github.com/sankalphs/lci-difftest/actions/runs/47710260326/job/146274492686
- **setup-beam needs `ImageOS`** (`zi-beam` job `beam-no-imageos`): GitHub (`ImageOS=ubuntu26`) succeeds, lci fails
  `Tried to map a target OS from env. variable 'ImageOS' (got undefined) …` (exit 1). lci sets no `ImageOS` without
  `--hosted` (self-hosted semantics); #68 already covers `--hosted` without `ImageOS`. With `env: ImageOS: ubuntu24` on
  the step, lci matches GitHub (OTP 27.1.2, Elixir 1.17.3, mix test pass + planted failure).
  https://github.com/sankalphs/lci-difftest/actions/runs/47711971998/job/146279624950
- **Warm lci tool cache, second run**: the tool is already in `RUNNER_TOOL_CACHE` (`before.ver_dir=x64,x64.complete`),
  like a hosted runner with a preinstalled tool; all action outputs stay equal (`deno-version`, `release-channel`,
  `dart-version`, zig outcome). setup-deno then takes its `tc.find` branch and does not add `~/.deno/bin` to PATH
  (`s1.install_root_on_path` GitHub yes, lci no): action behavior under the kept tool cache (ADR 0073), not lci.
- **Toolkit layout vs lci layout**: actions write `<tool>/<ver>/<arch>` + `<arch>.complete` (0 bytes) into lci's
  `RUNNER_TOOL_CACHE`, same as GitHub (matched). lci's own node/go entries have `.lci-complete` inside the directory and
  no `<arch>.complete`, so a toolkit `tc.find('node', v)` in a remote action does not see them, and a `tc.cacheDir('node',
  v)` would `rmRF` lci's `node/<v>/x64` and refill it without `.lci-complete` (`_createToolPath` does `rmRF(folderPath)`,
  `rmRF(<folder>.complete)`, `mkdirP`; seen in the bundled tool-cache of setup-beam `dist/index.js`). Unconfirmed
  candidate: not observed in a run (setup-node/go/python are shims); ADR 0073 calls the node/go layout "as on GitHub",
  which holds for the path but not for the marker. Duplicate search "x64.complete", "tool cache complete marker": none.
- **`AGENT_TOOLSDIRECTORY`**: lci sets it only under `--hosted` (`internal/runner/env.go:273-277`). None of the six
  actions reads it (grep of their sources and bundles); they all use `RUNNER_TOOL_CACHE` through `@actions/tool-cache`
  (setup-r checks `RUNNER_TOOL_CACHE` itself). No difference seen.
- Already filed: #96 (deno lint / dart analyze problem-matcher annotations only on GitHub), #99 (Node.js 20 deprecation
  annotation only on GitHub), #62 (setup-zig is `node20`: GitHub forces node 24).
- Environment gaps: swift is preinstalled on GitHub ubuntu, not in WSL (`swift test` exit 127); setup-swift@v2 fails on
  BOTH (ubuntu 26.04 has no swift.org archive): match. R is preinstalled on GitHub windows-latest, not on the host
  (`Rscript` exit 127); GitHub ubuntu has no R either (Linux MATCH). setup-r itself (`install-r: false`,
  `rtools-version: none`) matched on both: outputs, `R_LIBS_USER` under `RUNNER_TEMP`, `TZ`/`NOT_CRAN`/
  `_R_CHECK_SYSTEM_CLOCK_`, `.Rprofile` written.
- Matched (both OSes): setup-deno/setup-dart/setup-zig outputs, exe path relative to `RUNNER_TOOL_CACHE`, `<arch>.complete`,
  one PATH entry after two setup calls, `DART_HOME`, `PUB_CACHE=~/.pub-cache`, `ZIG_*_CACHE_DIR=<workspace>/.zig-cache`,
  exit codes of deno test/fmt/lint, dart test/analyze/format, zig build test/fmt (planted failures included),
  `continue-on-error` outcome/conclusion pairs.
- Haskell skipped: haskell-actions/setup installs ghcup + GHC (~1 GB) into `~/.ghcup` / `C:\ghcup`, outside lci's caches;
  GitHub has GHC preinstalled, so the result would be an environment gap only.
- Windows beam skipped: setup-beam runs the OTP NSIS installer (`otp.exe /S`), which can ask for elevation on this UAC host.

## Host side effects (written by the actions, not by lci)

- lci tool cache, both hosts: `deno/2.1.4/x64`, `dart/3.5.4/x64`, `zig/0.13.0/x64` (+ `x64.complete`); WSL also
  `elixir/1.17.3-otp-27/x64`, `otp/ubuntu-24.04/OTP-27.1.2`. New tool names only; no existing entry was added to or
  removed from node/go/python (listing to depth 3, before vs after).
- Home: Windows `~/.pub-cache`; WSL `~/.pub-cache`, `~/.dartServer`, `~/.mix`. setup-r wrote
  `%USERPROFILE%\Documents\.Rprofile` and WSL `~/.Rprofile`; they did not exist before and I removed them.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| zi-deno (run 1) | MATCH | MATCH |
| zi-deno (run 2, warm tool cache) | diffs: before.ver_dir (expected), install_root_on_path (action) | same |
| zi-dart (run 1) | MATCH | MATCH |
| zi-dart (run 2, warm tool cache) | diffs: before.ver_dir (expected) | same |
| zi-zig (run 1) | diffs: zig-default use-tool-cache (design) | same |
| zi-zig (run 2, warm tool cache) | diffs: before.ver_dir (expected), zig-default (design) | same |
| zi-beam | n/a (Linux only) | diffs: ImageOS unset (design, near #68) |
| zi-swift | n/a (Linux only) | diffs: swift not installed (environment) |
| zi-r | diffs: R not installed (environment) | MATCH |
| zi-min-toolkit-cache (run 1, DENO_DIR in workspace: lci shares the workspace, invalid test) | MATCH | MATCH |
| zi-min-toolkit-cache (run 2) | F1 | F1 |

Annotation diffs (`o_annot_cmp.py` on all 7 fixtures): F1 warnings; #96 (deno lint, dart analyze, ExUnit failure via
the setup-beam matcher); #99 (Node.js 20 deprecation); environment (R planted `stopifnot` error only on GitHub windows,
R missing locally; swift step error annotation); the setup-beam `ImageOS` error (design note above). The setup-swift
error is the same text on both sides (`Version "26.04" of Ubuntu is not supported`).
