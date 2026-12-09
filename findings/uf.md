# Findings uf: JavaScript package managers and setup-node inputs

lci `0.0.0-dev+5b2d0a9` on Windows and in WSL (Ubuntu-26.04). Every lci run used a private tool cache
(`findings/uf_tool.py`: `%TEMP%\uf-tc`, WSL `/tmp/uf-tc`, seeded with copies of node 20.18.0 and the node 24
runtime) and `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576`.
Sources read: setup-node v4/v6 `src/util.ts` (`getNodeVersionFromFile`), setup-python v5 `src/setup-python.ts`,
lci `internal/shims/versionfile.go` and `setup.go` at 5b2d0a9 and at main d3dfd14b (by reading, not by a run).

## 1. setup-node: a `node-version-file` with no version (empty or blank `.nvmrc` / `.node-version`) fails the step in lci; GitHub warns and uses the node on PATH (false red)

- OS: both. Fixture `uf-min-emptyvf` (first seen in `uf-nodefile` cases e1-e3).
  GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48231511272 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/48215833470 (uf-nodefile, jobs `files`).
- Minimal workflow (files: `e/.nvmrc` = 0 bytes, `e/.node-version` = `\n  \n`):
  ```yaml
  - uses: actions/setup-node@v4
    with: { node-version: 20.18.0 }
  - id: nvmrc_v4
    continue-on-error: true
    uses: actions/setup-node@v4
    with: { node-version-file: e/.nvmrc }
  - id: nodever_v6
    continue-on-error: true
    uses: actions/setup-node@v6
    with: { node-version-file: e/.node-version }
  ```
- Expected (GitHub, v4 and v6): `getNodeVersionFromFile` returns `contents.trim()` = `""`, so
  `##[warning]Could not determine node version from <workspace>/e/.nvmrc. Falling back`; the step passes,
  `node-version` output = the node on PATH (`v20.18.0`).
- Actual (lci, both OSes): `##[error]<workspace>\e\.nvmrc has no node version`; outcome `failure`, no output.
- Likely cause: `parseVersionFile` (`internal/shims/versionfile.go:129` at 5b2d0a9, `:202` on main) returns
  `"%s has no %s version"` for an empty node version; main exempts only python and go.mod/go.work (#53).
  `requestFrom` (`internal/shims/setup.go:417` at 5b2d0a9) then fails the step. For node, an empty result should
  be "no request" plus the note (as `requestFrom` already does for `v == ""` at `setup.go:429` at 5b2d0a9).
- Repro: `python findings/uf_tool.py run uf-min-emptyvf` (private tool cache; plain `harness/difftest.py all` uses the
  shared cache), or `lci run --json` in a clone of branch `fx/uf-min-emptyvf`.
- Duplicate check: "Could not determine node version", "Falling back", "empty .nvmrc", "nvmrc",
  "node-version-file" on sankalphs/lci and Sathvikar01/lci: only #368 (other cases) and #55. No duplicate.
- Severity: medium (false red; a project with an empty `.nvmrc` passes on GitHub).

## 2. setup-node: a `package.json` whose `volta`, `engines` or `devEngines` is not an object (a string) fails the step in lci; GitHub ignores the key (false red)

- OS: both. Fixture `uf-min-pkgfields` (first seen in `uf-nodefile` cases j1, j2, j4, j4v6).
  GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48231625722 (all 4 steps
  `success/v20.18.0` on both OSes; lci `failure/` on both).
- Files: `j1/package.json` = `{"volta":"x","engines":{"node":"20.18.0"}}`, `j2` = `{"engines":"node 20"}`,
  `j4` = `{"devEngines":"x","engines":{"node":"20.18.0"}}`.
- Expected (GitHub): optional chaining (`manifest.volta?.node`, `manifest.engines?.node`,
  `manifest.devEngines?.runtime`) gives `undefined` for a string. j1 and j4 (v4 and v6) use `engines.node`
  (`v20.18.0`); j2 has no version: warning `Could not determine node version ... Falling back`, step passes.
- Actual (lci, both OSes): every case fails, for example
  `##[error]<workspace>\j1\package.json: json: cannot unmarshal string into Go struct field .volta of type struct { Node string ...}`.
- Likely cause: `packageJSONNode` (`internal/shims/versionfile.go:236` at 5b2d0a9) unmarshals into typed structs.
  Main (`versionfile.go:481`) still fails: `jsonKey(pkg, "volta", &volta)` with a `map[string]json.RawMessage`
  target returns the unmarshal error for a string/number/array value. A key whose value is not an object
  should count as absent.
- Repro: `python findings/uf_tool.py run uf-min-pkgfields` (private tool cache; plain `harness/difftest.py all` uses the
  shared cache), or `lci run --json` in a clone of branch `fx/uf-min-pkgfields`.
- Duplicate check: "volta", "engines", "devEngines runtime" on both repos: #50 (devEngines by major), #51
  (whole package.json not an object), #368 (key case). No duplicate.
- Severity: low-medium (unusual but valid package.json; `"engines": "..."` strings exist in old packages).

## 3. (low) setup-node v6: `devEngines.runtime` with a `null` entry or a non-string `version` passes in lci; setup-node fails the step (false green)

- OS: both. Fixture `uf-min-devengines` (first seen in `uf-nodefile` cases j6, j7).
  GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48231736285.
- Files: `j6/package.json` = `{"devEngines":{"runtime":[null]},"engines":{"node":"20.18.0"}}`,
  `j7/package.json` = `{"devEngines":{"runtime":{"name":"node","version":20}},"engines":{"node":"20.18.0"}}`.
- Expected (GitHub, setup-node@v6):
  - j6: `.find(({name, version}) => ...)` throws on `null`; the `catch` treats the file as not JSON, the line
    regex takes the whole one-line text: `##[error]Unable to find Node version '{"devEngines":{"runtime":[null]},...}'`.
  - j7: the number `20` is returned as the version: `##[error]versionSpec.includes is not a function`.
- Actual (lci, both OSes): both pass with node 20.18.0 from `engines.node`.
- Likely cause: `packageJSONNode` skips entries that do not decode (5b2d0a9 `versionfile.go:259-270`; main
  `versionfile.go:513-523`, `str()` gives "" for a non-string). Same family: `engines.node` as a number (j3)
  fails on both sides, with other texts.
- Repro: `python findings/uf_tool.py run uf-min-devengines` (private tool cache; plain `harness/difftest.py all` uses the
  shared cache), or `lci run --json` in a clone of branch `fx/uf-min-devengines`.
- Duplicate check: as finding 2. No duplicate. Severity: low (unusual files).

## 4. setup-node / setup-python: a failed `cache:` check drops the PATH change and outputs that the action sets before it fails (wrong node/python in later steps)

- OS: both. Fixture `uf-min-cachefail`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48231863038
- Minimal workflow:
  ```yaml
  - id: n
    continue-on-error: true
    uses: actions/setup-node@v4
    with: { node-version: 20.18.0, cache: npm, cache-dependency-path: nope/package-lock.json }
  - run: echo "${{ steps.n.outcome }} ${{ steps.n.outputs.node-version }} $(node -v)"
  # job 2: setup-python@v5 python-version '3.10', cache: pip, cache-dependency-path: nope/requirements.txt;
  #        then python version, steps.p.outputs.python-version, $pythonLocation
  ```
- Expected (GitHub, both OSes): the step fails (`Some specified paths were not resolved, unable to cache
  dependencies.` / `No file in ... matched to [nope/requirements.txt or **/pyproject.toml]`), but setup-node and
  setup-python install the tool, `addPath` it and set the outputs before the cache step (setup-node `main.ts`:
  install and outputs before `restoreCache`, as the run shows: `node -v` = v20.18.0 after the failed step; setup-python `setup-python.ts:131`
  `useCpythonVersion` before `:145` `cacheDependencies`). The runner keeps those file commands of a failed step:
  later steps see `node -v` = `v20.18.0`, output `node-version=v20.18.0`; python `3.10`, output
  `python-version=3.10.11` (Windows) / `3.10.22` (Linux), `pythonLocation` set.
- Actual (lci, both OSes): outcome `failure` with the same (lower-case) error, but no PATH change and no outputs:
  `node -v` = the earlier PATH node (`v24.22.3` on Windows, `none` in WSL), `node-version=''`; python = host
  python (`3.11` Windows, `3.14` WSL), `python-version=''`, `pythonLocation` unset. A `continue-on-error` cache
  step (or a later `if: always()` step) runs on another tool than on GitHub.
- Likely cause: `setup` in `internal/shims/setup.go:960-966` on main (`:714-719` at 5b2d0a9) does
  `return nil, err` from `pmCacheFolder` / `checkCacheDeps`, which discards `res` (PATH, env, outputs). The
  setup-java branch already keeps them (#445, `setup.go:1001-1013` with `javaCacheErr`). Also `cache: pnpm|yarn`
  with a failing package-manager probe (seen in `uf-pm` step `early`).
- Repro: `python findings/uf_tool.py run uf-min-cachefail` (private tool cache; plain `harness/difftest.py all` uses the
  shared cache), or `lci run --json` in a clone of branch `fx/uf-min-cachefail`.
- Duplicate check: "setup-node cache fails PATH", "cache check drops outputs", "pythonLocation" on both repos:
  only #445 (setup-java, closed: fixed for java only). Related: #152, #485, Sathvikar01/lci#568. No duplicate.
- Severity: medium (wrong tool in later steps of a red job; under `continue-on-error` a green job that tested
  another node/python).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| uf-nodefile (22 setup-node v4/v6 version-file cases + green/red `npm test` legs) | 26 marker diffs: findings 1-3, #368 (t1, t2), #51 (j5), #55 (c1) | same 26 | https://github.com/sankalphs/lci-difftest/actions/runs/48215833470 |
| uf-pm (pnpm/action-setup v4 `package_json_file`, `run_install` list, `dest`, `standalone`, `cache: true`; setup-node `cache: pnpm` before/after; corepack yarn 1.22.22 + 4.5.3, `cache: yarn` with `**/yarn.lock`; planted `pnpm test` / `yarn test` failures, `--frozen-lockfile` mismatch) | MATCH (`pnpm_dir` marker artefact, see Notes) | pnpm and standalone jobs fail: WSL host has no node (environment, see Ruled out) | https://github.com/sankalphs/lci-difftest/actions/runs/48216124932 |
| uf-pm2 (uf-pm with setup-node before pnpm/action-setup, `plant` matrix: real red `pnpm test` leg) | MATCH (`pnpm_dir` artefact) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48232032129 |
| uf-min-emptyvf | finding 1 | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/48231511272 |
| uf-min-pkgfields | finding 2 | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/48231625722 |
| uf-min-devengines | finding 3 | finding 3 | https://github.com/sankalphs/lci-difftest/actions/runs/48231736285 |
| uf-min-cachefail | finding 4 | finding 4 | https://github.com/sankalphs/lci-difftest/actions/runs/48231863038 |

Run logs: `findings/out_uf_1.log` (uf-nodefile, uf-pm), `out_uf_2.log` (first try: a generated workflow had a
literal `{{ }}`, GitHub made 0 jobs; branch `fx/uf-min-emptyfile` deleted, fixture renamed `uf-min-emptyvf`),
`out_uf_3.log` (minimal fixtures, uf-pm2).

## Comment candidates

- **#161** (remote JS actions get no cache service): `pnpm/action-setup@v4` with `cache: true` logs
  `::warning::Cache is not available, skipping cache restoration` in lci; GitHub restores/saves
  `pnpm-cache-<OS>-x64-<hash>` of `pnpm store path` (uf-pm2 job `standalone`, run 48232032129). Step passes on both.
- **#368** (closed; setup-node `.tool-versions`): 5b2d0a9 still reads `.tool-versions` by asdf fields:
  `20.18.0` alone (no plugin name) fails in lci (`has no node version`), GitHub takes it (t1);
  `nodejs 20.18.0 18.17.1` passes in lci, GitHub fails `Unable to find Node version 'nodejs 20.18.0 18.17.1'` (t2).
  By reading, main (`versionfile.go:87`) uses the one-word-line regex for node, so both are fixed there.
- **#51** (closed): a `package.json` that is a JSON array (`[]`) fails in lci 5b2d0a9 (`cannot unmarshal array`);
  GitHub (`typeof [] === 'object'`) warns `Could not determine node version` and passes (j5). Main returns no
  version for an array (`versionfile.go:482`): fixed there by reading.
- **#55** (closed): `.nvmrc` = `#pinned\n20.18.0` — the regex takes `#pinned` on both; GitHub fails
  `Unable to find Node version '#pinned'`, lci 5b2d0a9 passes with `##[notice]cannot read the version request "#pinned"` (c1).

## Notes

- `uf-nodefile` x3 (`volta.extends` to a missing file): both fail. GitHub: the recursive call throws inside the
  `try`, so the line regex reads the whole one-line package.json: `Unable to find Node version '{"volta":{"extends":"../nope.json"}}'`;
  lci: `read volta.extends manifest <path>: open ...`. Text only (see #485 for setup-node texts).
- j3 (`engines.node` is the number 20): both fail; GitHub `versionSpec.includes is not a function`, lci a Go
  unmarshal error. Text only.
- `pnpm_dir` marker: `command -v pnpm` in Git bash prints `/d/a/_temp/...` on GitHub and `/tmp/lci-<n>/...` in lci
  (lci's RUNNER_TEMP is under the OS temp dir); my marker only stripped the Windows form. Not a diff.
- pnpm/action-setup (node20) runs on node 20.18.0 in lci 5b2d0a9 (`internal/runner/action.go:437 actionNode`
  picks the newest release of the runs.using major); GitHub forces node 24. This is #62 (closed, fixed after
  5b2d0a9). No step result changed.
- Host: no new files in `%LOCALAPPDATA%\pnpm` (newest entry 2026-12-07, before this work). The host global pnpm
  12 shim in `%APPDATA%\npm` is broken (`'...\node_modules\pnpm\pnpm' is not recognized`), so the Windows lci probe
  of uf-pm step `early` failed without running pnpm.

- Not rerun here (already compared): `package-manager-cache: false` and v5/v6 auto-cache (`findings/wv.md`,
  wv-node-auto2); `.npmrc` keys of `registry-url`/`scope`/`always-auth` (`findings/wv.md` Ruled out); `.nvmrc`
  forms `v20`, `node v20.18.0`, comment lines, `.node-version`, `volta.node` over `engines.node` (`findings/f.md`);
  BOM and key case in version files (`findings/yn.md`).

## Checked and matching

- setup-node v4/v6 version files: `volta.extends` to a parent JSON file and to a plain `v20.18.0` file (x1, x2);
  `.tool-versions` with `python` line first then `nodejs` (t3); `node-version` + a missing `node-version-file`
  (p1: GitHub warns `Both node-version and node-version-file inputs are specified`, both pass); CRLF `.nvmrc`
  with a `# c` comment line (r1); aliases `lts/*` and `node` in `.nvmrc` pass on both when a node is on PATH
  (versions differ by design, see Ruled out).
- `npm test` green and planted red legs with a `node-version-file` from `volta.extends` (uf-nodefile `test`).
- pnpm/action-setup v4: version from `package_json_file: app/package.json`, `run_install` YAML list with `cwd` +
  `args: [--frozen-lockfile]`, `dest`/`bin_dest`/`PNPM_HOME` under `runner.temp`, `standalone: true` (@pnpm/exe,
  `pnpm` binary), pnpm 9.15.0; setup-node `cache: pnpm` with `cache-dependency-path: '**/pnpm-lock.yaml'` (2
  lockfiles), `cache-hit=false`, `pnpm store path` from `npm_config_store_dir`; planted `pnpm test` failure;
  `pnpm install --frozen-lockfile` with a `link:` dependency missing from the lock fails on both.
- setup-node `cache: pnpm` before any pnpm install fails on both GitHub images (no pnpm preinstalled).
- corepack (`COREPACK_HOME` in runner.temp, `--install-directory`): yarn 1.22.22 (classic) and 4.5.3 (berry) from
  `packageManager` in two dirs; setup-node `cache: yarn` with `**/yarn.lock` over both; `yarn cache dir` from
  `YARN_CACHE_FOLDER`; `yarn install --frozen-lockfile`; planted `yarn test` failure.

## Ruled out

- setup-node `registry-url` / `scope` / `always-auth` (`.npmrc` in RUNNER_TEMP, `NPM_CONFIG_USERCONFIG`,
  `NODE_AUTH_TOKEN`): not applied by design (ADR 0041 notes; BRIEF known design; compared in `findings/wv.md`).
  Not rerun.
- Aliases `lts/*`, `node` in `.nvmrc`: lci keeps the node on PATH with `##[notice]cannot check the alias lts/*`;
  GitHub installs the newest LTS/current. ADR 0041/0073 (aliases do not download).
- uf-pm WSL legs: `pnpm/action-setup` `run_install` (`exec: node: not found`) and `standalone` (`@pnpm/exe
  preinstall: node: not found`) fail because the WSL host has no node and the job had no setup-node before it;
  GitHub images have node preinstalled. A self-hosted runner without node fails the same way. Environment;
  uf-pm2 (setup-node first) matches.
- `cache-hit` / `pnpm-cache` restore state: ADR 0041/0086 (no dependency cache in lci).

## Left behind

- Fixtures `fixtures/uf-*` (7: uf-nodefile, uf-pm, uf-pm2, uf-min-emptyvf, uf-min-pkgfields, uf-min-devengines,
  uf-min-cachefail; 111 KB) and branches `fx/uf-*` with the same names on sankalphs/lci-difftest
  (`fx/uf-min-emptyfile` deleted). Harness output `out/uf-*` (7 dirs, about 0.9 MB).
- `findings/uf_tool.py` (private-cache driver), `findings/out_uf_1..3.log` (redacted; none had tokens).
- Deleted: GitHub Actions caches made on fx/uf-pm and fx/uf-pm2 (12 entries, about 151 MB), private tool caches
  `%TEMP%\uf-tc` (258 MB) and WSL `/tmp/uf-tc` (450 MB), clones in `%TEMP%\lci-difftest-work\fx_uf-*` and WSL
  `~/difftest-work/fx_uf-*`, scratch files. No lci-slots entries were made (no `--isolate`). Shared tool caches
  unchanged on both hosts (same node versions listed before and after).
- Host writes checked after the runs: Windows `%LOCALAPPDATA%\Yarn`, `pnpm`, `pnpm-cache`, `pnpm-state`,
  `node\corepack`, `uv`, `npm-cache`, `~/.npmrc`, `~/.yarnrc`, `~/setup-pnpm`: nothing new from these runs (the only
  new files, in `uv\cache` and `npm-cache\_logs` at 04:36-04:37Z, are from before my lci legs of that run started:
  other children). WSL `~/.cache/{yarn,pnpm,node,uv}`, `~/.yarn`, `~/.config/yarn`, `~/.local/share/pnpm`,
  `~/.local/state`, `~/.npm`, `~/setup-pnpm`, `~/.npmrc`, `~/.yarnrc`: no file newer than the first run.
