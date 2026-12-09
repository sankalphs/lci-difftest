# UW: real-world workflows, round 2 (lci 5b2d0a9, Windows + WSL Ubuntu-26.04)

Area: CI of small JS/TS and Go projects that use third-party actions, copied into fixtures with workflows close to
upstream. Driver: `python findings/uw_tool.py run <fx>` (private `LCI_TOOL_CACHE`: `%TEMP%\uw-tc`, WSL
`/var/tmp/uw-tc`; git `http.postBuffer=1048576`). `findings/uw_envstep.py` inserts the first step that moves tool
caches under `runner.temp`. `findings/uw_home.py stamp|check` is the home-write check.

Upstream projects:

| fixture | upstream | commit | license |
|---|---|---|---|
| uw-duf | https://github.com/muesli/duf | d85105b1540ab5c0ac1d8a15d55a92cfaa05af22 | MIT |
| uw-env | https://github.com/caarlos0/env | f963f2b7efbf12e9db0d77eb66b198bc16f3bf58 | MIT |
| uw-clsx | https://github.com/lukeed/clsx | 925494cf31bcd97d3337aacd34e659e80cae7fe2 | MIT |
| uw-ni | https://github.com/antfu/ni | d27dccd94e04acd1bef06e679f50cdca78c6a6eb | MIT |

## Findings

No new lci bug. 4 upstream projects (duf, caarlos0/env, clsx, antfu/ni), 5 plant variants (duf-bug, env-bug,
clsx-bug, ni-bug, ni-bug2), 2 minimal fixtures (min-longline, min-nodethrow) and 1 WSL rerun (uw-env without
`NAME`). Every difference is a known issue (#272, #62, #161), an ADR gap (ADR 0032, 0073, 0086) or the host
environment (no `make` on Windows, no go on the WSL PATH). The fixes for #62, #161 and #272 are all later than
5b2d0a9 (`git merge-base --is-ancestor`: 386894ad, e6705f0e, 9c468a1d are not in the build). Each plant that ran
hits on both sides. Exception: the uw-env-bug `env_tomap_windows.go` plant ran on neither side (the GitHub Windows
checkout failed on another child's branch name, and the Windows host has no `make`); only its misspell plant
compared. See Comment candidates for new evidence on #272.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| uw-duf (runs 48247218534 build, 48247218615 lint, 48247218636 lint-soft, 48247218618 goreleaser) | MATCH (build ~1.23 / ^1, go test) | build legs match; `^1` marker go1.23.12 vs go1.27.4 (ADR 0073: newest cached match wins; private cache held only 1.23.12, the GitHub image has 1.27.4 preinstalled); goreleaser: `Set up Go` without go-version fails in lci (WSL has no go on PATH; setup-go@v6 fails the same way without go: host environment); lint/lint-soft: golangci-lint-action `only-new-issues: true` fails "Input required and not supplied: github-token" (#272, ADR 0034); lint is red on both sides (GitHub: real gosec/revive issues), lint-soft is green on GitHub, red in lci |
| uw-env (runs 48248763769 build, 48248763815 lint, 48248763828 govulncheck) | build legs red: host has no `make` (environment); `oldstable` leg used host go 1.27.4 with notice "cannot check the alias oldstable" (ADR 0086: alias with a local go uses it); stable leg cancelled by fail-fast | `build-matrix (ubuntu, oldstable)` red: `TestParsesEnvInnerFailsMultipleErrors` reads `NAME`, which WSL sets to the host name (host env passes into steps, ADR 0032); stable leg cancelled (fail-fast), aggregator `build` red as a result (its `needs.*.result` logic matches); oldstable go1.26.12 vs GitHub go1.26.11 (GitHub image cache, ADR 0073); `editorconfig`: the action fails "Input required and not supplied: github-token" (#272); GitHub fails in the next step (real violations); golangci-lint-action@v9 (no only-new-issues) and golang/govulncheck-action (composite with nested checkout + setup-go) match. WSL rerun with `NAME` unset (out_uw_8.log, `findings/uw_tool.py linux uw-env`): both build legs pass `make setup ci` (markers match apart from ADR 0073 patch versions); the stable leg then fails in `codecov/codecov-action@v7.1.1` inner step 5 `Get OIDC token` (actions/github-script: "Input required and not supplied: github-token", #272), so the `build` aggregator is red; GitHub: codecov step green |
| uw-duf-bug (runs 48248770136, 48248770230, 48248770060, 48248770231) | MATCH for the plant (`~1.23` leg red at `Test`, `TestFindMountsTempDir`); `^1` leg cancelled by fail-fast on both sides (lci before it starts, GitHub in `Test`) | goreleaser red on both sides at the planted `fsflags_freebsd.go:6:20: undefined: mntRdonly` (goreleaser-action installs into the private tool cache); `^1` go1.27.5 vs go1.27.4 (ADR 0073); lint/lint-soft as uw-duf (#272) |
| uw-env-bug (runs 48253851219, 48253851177, 48253851151) | not comparable: on GitHub both Windows legs fail in checkout (`fetch-depth: 0` fetches the branch `fx/ta-a"b` of another child; `"` is invalid in a Windows ref file); lci Windows legs fail at `make` (host) | plant hits on both sides: golangci-lint `misspell` (`occured`) red; editorconfig as uw-env (#272); oldstable leg red from `NAME` (host env) as in uw-env |
| uw-clsx (run 48253858120) | (ubuntu-only) | MATCH (node 8/10/12/14/16/18 via setup-node@v3, `actions/cache@master`, `npm install -g c8` into the private tool cache, codecov bash uploader without token) |
| uw-clsx-bug (run 48253865678) | (ubuntu-only) | conclusions match: Node 8 leg red (`Object.hasOwn`), other legs cancelled by fail-fast on both sides (lci cancels them before start with `--parallel 1`; GitHub mid-step) |
| uw-ni (run 48275334893) | 24.x leg: lci runs to `Lint` (red: eslint `jsonc/object-curly-spacing` in my added difftest.json, red the same way on GitHub ubuntu); GitHub cancelled this leg early by fail-fast (timing, `--parallel 1`); lts/* leg cancelled on both sides | conclusions match (Lint red); 24.x marker v24.23.0 vs v24.22.3 (GitHub image cache, ADR 0073); `store` marker differs from my env step (see Notes: pnpm 11 ignores `npm_config_store_dir`); lts/* leg cancelled before start in lci (fail-fast), GitHub ran it to Lint (red) |
| uw-ni-bug (run 48275352187) | as uw-ni (Lint red before the planted type error is reached) | as uw-ni; the planted type error is not reached on either side (Lint fails first) |
| uw-ni-bug2 (run 48277365435) | (ubuntu-only) | plant hits on both sides: Lint green, Typecheck red (tsc exit 2); the first leg to fail differs (lci 24.x, GitHub lts/*; the other leg is cancelled by fail-fast: `--parallel 1` order vs GitHub timing); `store=configured` on both sides with `pnpm_config_store_dir` |

## Comment candidates

- **#272** (closed 2026-12-07, after 5b2d0a9; check the fix covers these): two more popular actions fail at once on
  the empty default `github-token` in lci, while GitHub passes (false red, no gap):
  - `codecov/codecov-action@v7.1.1` (composite): inner step 5 `Get OIDC token` is `actions/github-script@v8.0.0`, whose
    `github-token` input is required (default `${{ github.token }}`); it fails even with `use_oidc: false`, so a
    tokenless codecov upload, which upstream projects keep under `if: matrix.os == 'ubuntu-latest'`, turns the leg
    and the `needs.*.result` aggregator red. GitHub run 48248763769 (job `build-matrix (ubuntu-latest, stable)`:
    codecov step success). Fixture uw-env.
  - `editorconfig-checker/action-editorconfig-checker@v3.0.0` (node24, `github-token` required, default
    `${{ github.token }}`): fails before it installs the checker; GitHub installs it and the next step runs it.
    GitHub run 48248763815 (job `editorconfig`). Fixture uw-env.
  Evidence only; #272 already has golangci-lint-action `only-new-issues` (also seen here: uw-duf lint/lint-soft,
  run 48247218636: lint-soft green on GitHub, red in lci).

## Notes

- Home writes by me (not by lci runs): while making the plants on 2026-12-09 12:22-12:24 IST I ran host `go vet`,
  `gofmt -l`, `go test` and a cross `go build` in fixtures/uw-env-bug and uw-duf-bug without a private GOCACHE.
  That wrote `%LOCALAPPDATA%\go-build` (~4000 entries), `%USERPROFILE%\go\pkg\mod` (duf modules) and
  `%APPDATA%\go\telemetry\local` (vet/gofmt counters). Later host go commands use `GOCACHE=%TEMP%\uw-gocache`,
  `GOMODCACHE=%TEMP%\uw-gomod`, `GOTELEMETRY=off`. Nothing deleted (shared caches; other children use them).
- Home-write check (`findings/uw_home.py`, `uw_when.py`; stamp 12:17 IST; final check after the last run and the cleanup: no write in the watched dirs after 15:07 IST):
  - WSL: my uw-ni / uw-ni-bug runs (15:22-15:28 IST) created `~/.pnpm-store` (193 MB, 2 project entries). Cause is my
    env step, not lci: pnpm 11 ignores `npm_config_store_dir`, and with HOME moved to RUNNER_TEMP (tmpfs) the default
    store is on another filesystem than the project, so pnpm uses `<highest writable dir on the project fs>/.pnpm-store`
    = the real home. I removed `~/.pnpm-store` (it did not exist before 06:48 UTC). uw-ni-bug2 sets
    `pnpm_config_store_dir` (store `configured` on both sides; no `~/.pnpm-store` after it). No other WSL change.
  - Windows: `%LOCALAPPDATA%\go-build` 12:40-12:59 IST (2255 files) and `%USERPROFILE%\go\pkg\mod` 12:5x (a
    `sankalphs/lci` pseudo-version: another child), `%LOCALAPPDATA%\npm-cache` debug logs 12:32/12:50/13:57/15:07 IST:
    not from my runs (Go legs ran 12:18-12:20 and 12:34-12:36 with `GOCACHE`/`GOMODCACHE` from the env step, and the
    module cache went to `%TEMP%\uw-share`; no fixture runs npm on Windows). Windows pnpm stores were under
    `RUNNER_TEMP\setup-pnpm\...` as on GitHub. lci shared tool cache: unchanged on both hosts.
- golangci-lint-action@v8 (node20) runs on Node 20.20.2 in lci (downloaded); GitHub forces it to Node 24 with a
  deprecation warning: #62 (closed 2026-12-07, after 5b2d0a9).
- golangci-lint-action cache restore: "Cache Service Url not found" warning (#161, no toolkit cache service; closed
  2026-12-09 by 386894ad, after 5b2d0a9).
- Not compared because #272 fails the step first: the duf lint and lint-soft results (golangci-lint-action v8), the
  uw-env editorconfig-checker results, and the uw-env codecov upload.
- WSL `RUNNER_TEMP` is `/tmp/lci-*` (tmpfs); GOCACHE and HOME there use RAM. Module caches and the pnpm store go to
  `/var/tmp/uw-share` (disk) through `UW_HOSTSHARE`.
- Downloads (estimate ~0.9-1.0 GB, at the budget): go 1.23.12 (Windows), go 1.26.12 and 1.27.5 (WSL), node 20.20.2
  on both hosts (#62), node 8/10/14 and lts (WSL), golangci-lint ~5x, goreleaser 2x, Go modules (~150 MB) and pnpm
  packages (~60 MB per host per run). Final sizes before wipe: Windows `%TEMP%\uw-tc` 366 MB, WSL `/var/tmp/uw-tc`
  1.9 GB (extracted), `/var/tmp/uw-share` 336 MB. All deleted at the end.

## Checked and matching

- pnpm/action-setup@v4 with `dest: ${{ runner.temp }}/setup-pnpm` and `packageManager: pnpm@11.20.0`
  (Windows + Linux, uw-ni); `pnpm store path` with `pnpm_config_store_dir` (Linux only, uw-ni-bug2).
- actions/setup-node@v6 with `24.x` and `lts/*`; setup-node@v3 with node 8, 10, 12, 14, 16, 18 (clsx matrix);
  `npm install -g c8`; codecov bash uploader step (clsx) green on both sides.
- golangci-lint-action v9 (pinned sha, uw-env `lint`; v8 is not compared, it fails on #272 before it lints),
  goreleaser/goreleaser-action@v6 `release --snapshot --skip publish --skip sign --clean` (installs into the private
  tool cache).
- golang/govulncheck-action (composite with nested actions/checkout + setup-go), actions/cache@master, setup-go@v6
  (tag and pinned sha) with `~1.23`, `^1`, `stable`, `oldstable` (patch versions aside, ADR 0073/0086).
- fail-fast cancel of sibling legs, the `!contains(needs.*.result, ...)` aggregator job, the `fromJSON` matrix `os`
  expression with `github.server_url`, `if: matrix.os == ... && matrix.go-version == ...` step guards.
- Run-step lines of 65,000 / 70,000 / 356,206 bytes (uw-min-longline).
- Not covered: dorny/paths-filter (no small permissive project with it fit the budget).

## Ruled out

- editorconfig-checker action log in lci (uw-env, WSL) ends after 65,505 bytes of node's 356 KB source-line echo; the
  `Error: Input required...` text and stack are missing. Minimal fixture uw-min-nodethrow (GitHub run 48252494344):
  GitHub ubuntu-latest drops the same text (markers `thrown`, `exitlong` missing; control `thrownshort` present);
  windows-latest keeps all three, as lci on Windows does. Node behavior on a pipe (fatal-exception stderr cut at
  the 64 KiB pipe size; `process.exit` after a 300 KB stderr write), not lci. uw-min-longline (run 48249877519):
  plain run-step lines of 65,000 / 70,000 / 356,206 bytes keep every later line on both OSes (MATCH).
