# UG findings: Go tooling (setup-go beyond versions, golangci-lint-action, go install/test, GOTOOLCHAIN)

lci 0.0.0-dev+5b2d0a9 (Windows host + WSL Ubuntu-26.04). Private tool caches (LCI_TOOL_CACHE): Windows
`%TEMP%\ug-tc`, WSL `/var/tmp/ug-tc` (disk, not tmpfs), seeded by copy of the shared go 1.24.4 and node 24 entries.
Driver: `python findings/ug_tool.py run|local|win|linux|gh <fixture>` (also sets http.postBuffer=1 MiB for git).
Every fixture sets GOPATH/GOCACHE/GOMODCACHE (and GOLANGCI_LINT_CACHE) under RUNNER_TEMP, and every
golangci-lint-action step sets `HOME`/`USERPROFILE` to `${{ runner.temp }}/home` (the action unpacks its binary
into `$HOME`).

## 1. setup-go shim: a GOPATH/bin that cannot be created, or a failing `go env GOPATH`, passes (notice or nothing); setup-go fails the step (false green)

- OS: both (the GOPATH list case: Windows only). Severity: low-medium (false green; a later `go install` tool is not on PATH).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48218709587 (jobs 148013061582 ubuntu,
  148013061535 windows). Also ug-goenv `gplist` (run https://github.com/sankalphs/lci-difftest/actions/runs/48216298296,
  job 148004881603).
- Minimal fixture: `fixtures/ug-min-gopathbin` (branch `fx/ug-min-gopathbin`).

```yaml
- run: echo x > "$RUNNER_TEMP/afile"          # shell: bash
- id: under_file_v5                            # same with @v6
  continue-on-error: true
  uses: actions/setup-go@v5
  env: { GOPATH: '${{ runner.temp }}/afile/gp' }
  with: { go-version: '1.24.4', cache: false }
- id: list_v5                                  # Windows: GOPATH = <T>/gp1;<T>/gp2
  continue-on-error: true
  uses: actions/setup-go@v5
  env: { GOPATH: '${{ env.UG_LIST }}' }
  with: { go-version: '1.24.4', cache: false }
- id: relative_v5
  continue-on-error: true
  uses: actions/setup-go@v5
  env: { GOPATH: relgp }
  with: { go-version: '1.24.4', cache: false }
- run: echo "DIFF::under_file_v5=${{ steps.under_file_v5.outcome }}"   # and the others
```

| case | GitHub (v5; v6 run only for the under-file case, same result) | lci (Windows and WSL) |
|---|---|---|
| GOPATH under a regular file | failure: `ENOTDIR: not a directory, mkdir '/home/runner/work/_temp/afile/gp'` (Windows: `mkdir 'D:\a\_temp\afile'`) | success, `##[notice]cannot create <T>/afile/gp/bin: ...` |
| GOPATH list `<T>/gp1;<T>/gp2` (Windows) | failure: `ENOENT: no such file or directory, mkdir 'D:\a\_temp\gp1;D:\a\_temp\gp2'` | success, notice `cannot create ...gp1;...gp2\bin: ... volume label syntax is incorrect` |
| GOPATH list `<T>/gp1:<T>/gp2` (Linux) | success (makes the dir `gp1:gp2/bin`) | success, same dir (match) |
| relative GOPATH `relgp` | failure: `Command failed: go env GOPATH` (go exits 2: GOPATH entry is relative) | success, no notice |

- Expected: setup-go `addBinToPath` runs `go env GOPATH` with `execSync` (throws on a non-zero exit), then
  `io.mkdirP(gopath)` and `mkdirP(gopath/bin)`; any error fails the step through `core.setFailed`.
- Actual: lci 5b2d0a9 `goBinPath` (`internal/shims/setup.go:987-1006` at 5b2d0a9; `:1368-1387` on main) returns
  silently when `go env GOPATH` fails (line 993) and turns a failed `os.MkdirAll` into a notice (line 1001-1002).
  The step and the job pass (lci exit 0; `gaps` is `[]` in windows.json and linux.json). Not documented: no ADR names GOPATH (ADR 0041 "Outputs and PATH" does not cover it). lci step logs: findings/out_ug_4.log.
- Repro: `git clone -b fx/ug-min-gopathbin https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
  lci run --json --os-policy strict --no-cache` (Windows and WSL).
- Duplicate check: `GOPATH`, `GOPATH bin`, `setup-go mkdir` on sankalphs/lci: none. Sathvikar01/lci#142 (setup-go
  does not add GOPATH/bin to PATH) is the fix that added `goBinPath`; this is its failure path. #361 / #367 are other
  setup-go input checks.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| ug-goenv (GOPATH/GOCACHE/GOMODCACHE via GITHUB_ENV, `go env` values, `go install` + run by name, GOBIN not on PATH, GOPATH list, job `GOTOOLCHAIN: go1.24.6` with v5 then v6) | 3 diffs: finding 1 (gplist), `gp_hello` (environment), v5 `go-version` (#117, note) | 1 diff: v5 `go-version` (#117) |
| ug-vfile (v6 go.mod toolchain line, v5/v6 go.work, v4/v5/v6 .tool-versions, v4 .go-version, v5 cache-dependency-path with a missing glob) | 2 diffs: v4/v5 `.tool-versions` (#50 comment) | 2 diffs: same |
| ug-gotest (go vet planted printf, go test planted failure, gotestsum via `go run` + junit, `go test -json`, `-race` Linux, failing last step, passing job) | MATCH | MATCH |
| ug-lint (golangci-lint-action v6 v1.64.8 / v8 v2.1.6: clean dir, planted errcheck+unused with args, missing working-directory, `install-mode: binary`, `only-new-issues: false`, default cache with HOME in RUNNER_TEMP) | exit-code list only (known, xt/zn) | same |
| ug-lint2 (v8 `only-new-issues: true` on push) | 1 diff: lci fails `Input required and not supplied: github-token` (#272 comment) | same |
| ug-min-gopathbin | finding 1 (4 cases) | finding 1 (3 cases; list matches) |

## Comment candidates

- **#272** golangci-lint-action@v8 `only-new-issues: true` on a push: the action reads `github-token` with
  `required: true` (default `${{ github.token }}`). lci gives an empty token, so the step fails
  (`::error::Input required and not supplied: github-token`) before linting (false red). GitHub: the compare API call
  for the new branch fails (`failed to fetch push patch: ... Not Found`), the action only warns and lints the whole
  tree: success. Fixture `ug-lint2`, run https://github.com/sankalphs/lci-difftest/actions/runs/48218715436 (jobs
  148013082154, 148013082431). lci `gaps` is `[]`.
- **#209** golangci-lint-action (binary mode, v6 and v8) unpacks its archive into `$HOME`
  (`tc.extractZip/extractTar(archivePath, process.env.HOME)`, `src/install.ts`). In lci HOME is the real home (ADR
  0087), so every run leaves `~/golangci-lint-<version>-<os>-amd64/` (about 40 MB). Both hosts already hold
  `~/golangci-lint-2.1.6-windows-amd64` / `~/golangci-lint-2.1.6-linux-amd64` from an earlier child's xt-go-x run.
  The UG fixtures avoid it with step `env: HOME/USERPROFILE: ${{ runner.temp }}/home`.
- **#117** (closed; fix 9ddb7ce6 on main, not in 5b2d0a9): a job-level `GOTOOLCHAIN: go1.24.6` gives setup-go@v5
  `go-version` = `1.24.6` on GitHub (v5 runs `go version` with the step env; the toolchain is downloaded into the
  GOMODCACHE of GITHUB_ENV); lci 5b2d0a9 gives `1.24.4`. setup-go@v6 then exports `GOTOOLCHAIN=local` over the job
  value on GitHub (`v6_env_tc=local`, `go-version` 1.24.4); lci matches for v6. Run
  https://github.com/sankalphs/lci-difftest/actions/runs/48216298296 (tcenv). Main's `goWorkspaceVersion` runs `go
  version` with the step env, so it should match there (not run on a main build).

## Notes

- Windows `ug-goenv/env` failed once in lci with `fatal error: runtime: cannot allocate memory` in `go install`
  (host commit memory low, other children running). Rerun alone (findings/out_ug_3.log): it matches. Environment.
- `gp_hello=found` (Windows lci) comes from the host PATH: `%USERPROFILE%\go\bin\hello.exe` exists on the host (ADR 0032
  host PATH). Environment.
- golangci-lint-action@v8 ran with node 20.20.2 in lci (lci downloaded node 20.20.2 into the private cache); GitHub
  forces Node 24 (#62, closed).
- Go itself writes telemetry counters under the user config dir on every go command (not avoidable without changing
  the user's go config; same as any local go use).
- Baseline (unchanged after all UG runs): Windows `~/go/pkg/mod/golang.org` toolchains go1.21.4 go1.22.0 go1.22.12
  go1.25.0 go1.25.5, `~/go/bin` apidiff golangci-lint hello x; WSL the same toolchains, `~/go/bin/hello`;
  `~/golangci-lint-2.1.6-*` on both hosts (not from UG).

## Checked and matching

- `go env` GOPATH/GOCACHE/GOMODCACHE from GITHUB_ENV, GOBIN empty, GOTOOLCHAIN `auto` (v5), GOFLAGS empty,
  GOPATH/bin made, `go install ./cmd/hello` then `hello` by name, GOBIN install not on PATH in the step and later
  (ug-goenv env, both OS).
- Linux GOPATH list `a:b`: both make the dir `a:b/bin` and add it to PATH (so `b/bin` is on PATH and `a/bin` is not).
- setup-go@v6 overrides a job-level `GOTOOLCHAIN` with `local`; the toolchain that v5's job env forced stays in
  GOMODCACHE (`v6_dl`).
- setup-go@v6 `go-version-file: tc/go.mod` (`go 1.22.0` + `toolchain go1.24.4`) -> 1.24.4; v5/v6 `go.work`; v4
  `.go-version`; v6 `.tool-versions`; v5 `cache-dependency-path` with a missing glob line (warning, `cache-hit` '').
- go vet planted printf (exit 1), go test planted failure, gotestsum `go run` (junit cases and failures), `go test
  -json` exit/fail count, `-race` on Linux with CGO, failing final step, a passing job.
- golangci-lint-action v6/v8: step outcomes (clean success, planted issues failure, missing working-directory
  failure), GOLANGCI_LINT_CACHE used, default cache mode with HOME in RUNNER_TEMP (lci adds the #161 cache-service
  warnings). Annotation diffs are #96 (problem matchers), #99 (Node 20 warning), #161 (cache service).

## Not tested (and why)

- golangci-lint-action `install-mode: goinstall`: builds golangci-lint from source (large module download and a long
  compile per leg, against the 1 GB download budget); the Windows host also ran out of commit memory once during a
  plain `go install`.
- `install-mode: none`: the Windows host has `golangci-lint` on PATH (`%USERPROFILE%\go\bin`), an environment diff.
- `check-latest`: ADR 0041 (not applied, note). go.mod/go.work line forms: #40, #483 (toolchain table), #367.
- setup-go `cache-hit` on a second job: ADR 0041/0086 (shims never restore).

## Ruled out

- v4/v5 `.tool-versions` pass in lci, fail on GitHub (`Unable to find Go version 'golang 1.24.4'`): already the #50
  comment (YN).
- golangci-lint-action failure: lci lists exit code 1, GitHub logs no process exit (representation; xt/zn).
