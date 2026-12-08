# WV findings: JavaScript package-manager setups

lci: Windows `lci 0.0.0-dev+5b2d0a9` (installed, commit 5b2d0a9); WSL `~/.local/bin/lci` (same commit).
Note: `D:\Coding\lci` main is newer than 5b2d0a9. Source lines below are cited at 5b2d0a9 (`git show 5b2d0a9:<file>`).

Method: fixtures made by `findings/wv_gen.py` (wv-node-cache2, wv-node-auto2), `wv_gen2.py`
(wv-node-env, wv-pm), `wv_gen3.py` (wv-yarn), `wv_gen4.py` (wv-shells), `wv_gen5.py` (wv-node-pnpm). Every job first writes the
npm/pnpm/yarn/corepack cache, store and state variables under `$RUNNER_TEMP` (GITHUB_ENV). Corepack shims go to
`$RUNNER_TEMP/wv-cbin` (`--install-directory`), so no step writes under `~` or into the shared tool cache.
Node 18.17.1 / 16.20.2 (already in both lci tool caches). Error texts of the 56 setup-node case steps compared
by hand with `findings/wv_errcmp.py <fixture> <job> <gh-log>` (GitHub Windows job log vs `lci logs`).

No new behavior bug: every step outcome, output and marker matches, except a known (fixed) issue, documented
design and environment. One low finding: setup-node cache error texts differ from GitHub.

## 1. (low) setup-node `cache:` error texts differ from the action: lower case, no final `.`, generic text for a `..` pattern, pnpm/yarn command output appended

OS: both. lci 5b2d0a9. Outcome is the same (the step fails on both); only the `##[error]` text differs.

| case | GitHub (setup-node v4) | lci |
|---|---|---|
| `cache-dependency-path` matches nothing (e03, e05, e06, e10, e19, p04) | `Some specified paths were not resolved, unable to cache dependencies.` | `some specified paths were not resolved, unable to cache dependencies` |
| no root lock file (e01, a02..) | `Dependencies lock file is not found in <ws>. Supported file patterns: ...` | `dependencies lock file is not found in <ws>. Supported file patterns: ...` |
| `cache-dependency-path: sub/../sub/package-lock.json` (e07), `sub/../sub/pnpm-lock.yaml` (p05) | `Invalid pattern 'sub/../sub/pnpm-lock.yaml'. Relative pathing '.' and '..' is not allowed.` (@actions/glob) | `some specified paths were not resolved, unable to cache dependencies` |
| `pnpm store path --silent` exits 1 (e13, e14) | `The 'pnpm store path --silent' command failed with exit code: 1` | same + `: <command output>` (here `Internal Error: Cannot find module ...pnpm.cjs`) |

Runs: https://github.com/sankalphs/lci-difftest/actions/runs/48022646772 (wv-node-cache2),
https://github.com/sankalphs/lci-difftest/actions/runs/48025537739 (wv-node-pnpm, minimal: p04, p05).

Minimal fixture: `fixtures/wv-node-pnpm` steps p04/p05:
```yaml
- uses: actions/setup-node@v4
  with:
    node-version: 18.17.1
    cache: pnpm
    cache-dependency-path: sub/../sub/pnpm-lock.yaml   # or nope/*.yaml
```
Repro: `python harness/difftest.py all wv-node-pnpm`, then `python findings/wv_errcmp.py wv-node-pnpm ci.yml/pnpm out/wv-node-pnpm/gh-147337120978.log`.

Likely cause: `checkCacheDeps` and `pmCacheFolder` in `internal/shims/setup.go` (5b2d0a9 lines ~1150-1175 and the
`run` helper of pmCacheFolder): Go-style lower-case error strings, the `..` pattern error of `expr.HashFiles`
mapped to the generic text, and `msg += ": " + text`. The `..` part is the setup-node face of #155 (closed; it
covered upload-artifact and actions/cache). Lowercase text is deliberate Go style, so the orchestrator may judge
the first two rows as design. Duplicate check: `gh issue list --search` for the three strings found only #151,
#290, #99 (sankalphs) and Sathvikar01/lci#259, Sathvikar01/lci#568 (other topics).
Severity: low (log text only; a user who greps for the action's message does not find it).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wv-node-cache (first try: corepack `--install-directory` dir missing, both sides fail at that step) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48022081572 |
| wv-node-auto (same first-try error) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48022090011 |
| wv-node-cache2: setup-node v4 `cache:` npm/yarn/pnpm, 20 cases (no root lock, cache-dependency-path two lines one missing, glob no match, directory, `!` negation, absolute path outside the workspace, `..`, shrinkwrap only, empty yarn.lock, yarn in sub dir, pnpm, `./`, trailing blank, letter case, empty file, braces, backslash) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48022646772 |
| wv-node-auto2: v4/v5/v5.0.0/v6 auto-cache from `packageManager`/`devEngines`, `package-manager-cache` False/no/'0', bare/caret/upper/blank-prefixed names, bad JSON, explicit `cache:` wins, auto + cache-dependency-path, 26 cases | 1 diff: a26 (= #151, fixed on main) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48022654570 |
| wv-node-env: node/npm/corepack versions and dirs after setup-node 18.17.1 → 16.20.2 → no version (v4, v5) → 18.17.1 → `node-version-file`; node dir first on PATH; npm global prefix (Linux); `registry-url` + `scope` + `always-auth` | registry-url markers only (design) + `COREPACK_ENABLE_AUTO_PIN` host variable (ADR 0032) | registry-url markers only (design) | https://github.com/sankalphs/lci-difftest/actions/runs/48022097364 |
| wv-pm: `npm ci` with `file:` dep (ok) and lock mismatch, `npm test` pass + planted failure; pnpm/action-setup v4 (`dest` in runner.temp) + setup-node `cache: pnpm`, `pnpm install --frozen-lockfile` ok/outdated, plain `pnpm install` in CI; setup-bun versions + planted `bun test` failure (yarn job failed at the corepack step on both sides, redone in wv-yarn) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48022106229 |
| wv-yarn: yarn 4.5.3 via corepack (version, bin dir, cacheFolder), setup-node `cache: yarn` (berry), `yarn install --immutable` ok/mismatch, plain `yarn install` in CI; corepack pnpm 9.15.0 from `packageManager`; pnpm/action-setup: version from `package_json_file` + `run_install` list, version conflict, no version, missing package.json | exit-code list only (see Ruled out) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48022663465 |
| wv-node-pnpm: setup-node `cache: pnpm` with pnpm 9.15.0 from pnpm/action-setup: root lock, no lock, cache-dependency-path match / no match / `..`, v5 `packageManager` pnpm/npm with `package-manager-cache: false`, v5 auto pnpm with and without lock, root `packageManager: pnpm@8.15.0` under pnpm 9; `npm config get cache`, pnpm store path, `npm_config_*` names | 1 diff: `npm_config_names` (GitHub Windows image sets `npm_config_prefix`: environment) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48025537739 |
| wv-shells: node/npm after setup-node in bash, pwsh (`Get-Command` dir, `.cmd`) and cmd; bundled npm; `npm run` exit 3 in bash/pwsh; failing `npm test` in pwsh (then echo), cmd, bash; `npm pkg get`, `npm prefix` | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48023350320 |

## Comment candidates

- **#155** (closed; `.`/`..` segments in artifact and cache paths): if finding 1 is not filed, its `..` row fits
  here as a comment: setup-node `cache-dependency-path` with `..` fails on both, with the generic lci message.

## Notes

- The installed 5b2d0a9 build still has the old lock-file check (`os.Stat` + `!fi.IsDir()`,
  `internal/shims/setup.go:1169` at 5b2d0a9): a directory `npm-shrinkwrap.json` holding a file fails setup-node v6
  auto-cache in lci (`dependencies lock file is not found`) and passes on GitHub (case a26). This is #151 (closed);
  by reading the code (not by a run), current main reads the root listing and hashes the directory, so it is fixed there.
- corepack 0.18.0 (node 18.17.1) with no `packageManager` picks pnpm 12.26.0 and fails (`Cannot find module
  .../pnpm/12.26.0/bin/pnpm.cjs`) on GitHub and in lci alike (the GitHub cause is inferred: setup-node prints no command output). wv-node-pnpm repeats these pnpm cases with a working pnpm.
- `reuse: [npm-ci]` (ADR 0071) is off with `--no-cache`, which the harness always passes: not compared.

## Checked and matching

- setup-node v4 cache checks: outcome and `cache-hit` (`false`) for 20 `cache-dependency-path` forms (npm, yarn) and
  10 pnpm cases with a working pnpm (wv-node-pnpm; `packageManager: pnpm@8.15.0` under pnpm 9 passes on both);
  yarn runs in the matched directory; GitHub hashes a directory path (e04 passes) and lci too.
- setup-node v5/v6 auto-cache rules: v5 reads `packageManager` npm/yarn/pnpm, v6 only npm (also bare `npm`, `^npm@`,
  `devEngines.packageManager` object/array, not a devEngines string); `package-manager-cache` is off for any value
  other than `true` in any case (`no`, `'0'` turn it off without error); bad JSON caches nothing; explicit `cache:`
  wins over `package-manager-cache: false`.
- Versions after several setup-node steps: node, npm, corepack; npm and corepack in the node directory; node first
  on PATH (Linux; on Windows Git bash puts its own dirs first on both sides); `npm prefix -g` = node root (Linux);
  setup-node with no version keeps the node on PATH and outputs its version (v4 and v5); `node-version-file`.
- `npm ci` with a `file:` dependency (link), lock mismatch error, `npm test` pass/fail; `CI=true`, no `npm_config_ci`.
- pnpm/action-setup v4: `PNPM_HOME`, bin dir, `bin_dest`/`dest` outputs, version from `packageManager`,
  `run_install` (GitHub log: `Running pnpm install --frozen-lockfile... Already up to date`), conflict / missing version / missing package.json errors; pnpm 9 `--frozen-lockfile` mismatch,
  plain `pnpm install` in CI updates the lock (passes on both).
- yarn 4.5.3 through corepack shims: version, `cacheFolder` in `YARN_GLOBAL_FOLDER`, `--immutable` mismatch (YN0028),
  plain `yarn install` in CI is immutable (fails on both).
- setup-bun `bun-version` and `bun-version-file` (packageManager `bun@1.4.5`): outputs and `bun --version`
  (the host bun is 1.4.5 on both hosts, so the version gap of ADR 0069 does not show).
- Host files (checked after runs 1-3, cutoff before run 1): no new files in `%LOCALAPPDATA%\pnpm`, `pnpm-cache`,
  `pnpm-state`, `npm-cache`, `Yarn`, `node\corepack`, `~/.bun`, `~/setup-pnpm`; no `~/.yarnrc.yml`; `~/.npmrc`
  unchanged (2026-08-05). WSL: no new files in `~/.cache/pnpm`, `~/.local/share/pnpm`, `~/.local/state`,
  `~/.cache/node`, `~/.npm`, `~/.yarn`, `~/.bun`, `~/setup-pnpm`. `reg_home_npmrc_changed=n` on both sides.
- `npm config get cache` and `pnpm store path` follow the `npm_config_*` variables from GITHUB_ENV in lci
  (also in the setup-node pnpm probe).

## Ruled out

- setup-node `registry-url` / `scope` / `always-auth`: GitHub writes `$RUNNER_TEMP/.npmrc`
  (`//npm.pkg.github.com/:_authToken=${NODE_AUTH_TOKEN}`, `@wv:registry=https://npm.pkg.github.com/`,
  `always-auth=true`; without `scope` the owner scope `@sankalphs`), and sets `NPM_CONFIG_USERCONFIG` and
  `NODE_AUTH_TOKEN=XXXXX-XXXXX-XXXXX-XXXXX`. lci does none of it and logs `registry-url is not applied; npm uses
  the local configuration` (`internal/shims/setup.go` ignoredInputs). Listed as known design in BRIEF.md. lci
  does not write `~/.npmrc`.
- `COREPACK_ENABLE_AUTO_PIN=0` in Windows lci steps: it is set on the host (host env passes, ADR 0032).
- wv-yarn asetup: harness exit-code list `GitHub=[] lci=[1, 1, 1]` for the three failed pnpm/action-setup steps:
  GitHub logs no process exit line for a failed JS action; outcomes and conclusions are equal (as golangci-lint in
  xt.md).
- `pnpm`/`yarn` before any setup step: the Windows host has global pnpm 12.23.0, yarn 1.22.22 and bun in
  `%APPDATA%\npm`, the GitHub images have other sets: environment. The fixtures always install the tool first.

## Left behind

- Fixtures `fixtures/wv-*` (9) and branches `fx/wv-*` on sankalphs/lci-difftest (9); generator scripts
  `findings/wv_gen*.py`, `findings/wv_errcmp.py`; harness logs `findings/out_wv_1..4.log`; `out/wv-*`.
- GitHub Actions caches made by setup-node `cache:` on the fx/wv-* branches 24 entries, 18.2 MB in total: 4 pnpm store entries of about 4.5 MB each (fx/wv-pm, fx/wv-node-pnpm; they hold
  pnpm 9.15.0 itself), the rest npm/yarn under 6 KB each. Not deleted.
- No tool-cache entries added (node 18.17.1 / 16.20.2 were already there; pnpm/action-setup was already in the
  action cache on both hosts). Clones in `%TEMP%\lci-difftest-work` and WSL `~/difftest-work` deleted; no `wv-*`
  dirs left in the OS temp dirs. lci state (run logs) was not touched.
