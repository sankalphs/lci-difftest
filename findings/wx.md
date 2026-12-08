# WX: Go projects (setup-go v5/v6/v7, version forms, GOTOOLCHAIN, go test)

lci build: 0.0.0-dev+5b2d0a9 (Windows and WSL). setup-go on GitHub: v5 = v5.6.0, v6 = v6.5.0, v7 = v7.1.0 (released 2026-11-17).
Every finding below was also checked against the lci source on main (eb984809): none is fixed there.
12 fixtures run; 2 MATCH on both OSes (wx-tc, wx-rotemp); 4 findings. Logs: findings/out_wx_1..4.log.

## 1. (enhancement-class, ADR 0116 "Not done") setup-go@v7 (v7.1.0): the go env outputs GOPATH, GOBIN, GOROOT, GOCACHE, GOMODCACHE, GOOS, GOARCH, GOTOOLDIR and go-bin-path are empty (false red)

- OS: both. Severity: medium (a step that uses one of these outputs fails or gets a wrong path; GitHub passes).
- setup-go v7.1.0 (actions/setup-go#791, actions/setup-go#793, actions/setup-go#803) sets 9 new outputs from `go env -json`: `GOPATH`, `GOBIN`,
  `GOROOT`, `GOCACHE`, `GOMODCACHE`, `GOOS`, `GOARCH`, `GOTOOLDIR`, and `go-bin-path` (`GOBIN`, else the first
  `GOPATH` entry + `bin`). `@v7` resolves to v7.1.0 on GitHub.
- Minimal fixture: `fixtures/wx-min-v7out` (sha 3f1c052), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023810662 (jobs 147331282299 ubuntu, 147331282687 windows).

```yaml
- id: s
  uses: actions/setup-go@v7
  with: {go-version: 1.24.4, cache: false}
- shell: bash
  run: |
    echo "DIFF::GOOS=${{ steps.s.outputs.GOOS }}"
    echo "DIFF::GOROOT_set=${{ steps.s.outputs.GOROOT != '' }}"
- name: use an output as a path
  shell: bash
  run: test -d "${{ steps.s.outputs.GOROOT }}/src/fmt"
```

- Expected (GitHub): `GOOS=linux` / `windows`, `GOARCH=amd64`, `GOROOT_set=true`, `go_bin_path_set=true`; the
  `test -d` step passes. Each output equals `go env <NAME>` of the selected go (wx-v7-out: `v7_out_*_eq_goenv=eq`).
- Actual (lci, Windows and WSL): all 9 outputs are `''`; `test -d "/src/fmt"` fails (exit 1), job red.
- Repro: `python harness/difftest.py all wx-min-v7out`. Broader: `fixtures/wx-v7-out` job `out7`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023030653 (16 marker diffs per OS). The output names are
  case-insensitive on GitHub (`steps.s.outputs.goos` = `linux`); lci gives `''` for them too.
- Likely cause: `internal/shims/setup.go` (5b2d0a9 ~801-814, main ~805): the `go` case sets only `go-version` (and
  `cache-hit`); `goBinPath` already runs `go env GOPATH`, so `go env -json` there could fill all 9.
- Note: ADR 0116 "Not done" says the shims do not track action versions. This is still a red/green difference for
  the current major (`@v7`).
- Duplicate check: `gh issue list -R sankalphs/lci --search "setup-go outputs" / "go-bin-path" / "GOMODCACHE"`
  and the same on Sathvikar01/lci: none.

## 2. setup-go: versions with a `go` prefix pass in lci; GitHub v5/v6 fail every `go...` version, v7 fails a non-native one (`go1.24.x`), and v7 `go1.24` is exactly 1.24.0

- OS: both. Severity: medium (false green; and another go version than on GitHub).
- Minimal fixture: `fixtures/wx-min-gonative` (sha 1cbfca2), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023819526 (jobs 147331312665 ubuntu, 147331312030 windows).

```yaml
- {id: v5, continue-on-error: true, uses: actions/setup-go@v5, with: {go-version: go1.24.4, cache: false}}
- {id: v6, continue-on-error: true, uses: actions/setup-go@v6, with: {go-version: go1.24.4, cache: false}}
- {id: v7x, continue-on-error: true, uses: actions/setup-go@v7, with: {go-version: go1.24.x, cache: false}}
- {id: v7minor, continue-on-error: true, uses: actions/setup-go@v7, with: {go-version: go1.24, cache: false}}
- shell: bash
  run: echo "${{ steps.v5.outcome }} ${{ steps.v6.outcome }} ${{ steps.v7x.outcome }} ${{ steps.v7minor.outputs.go-version }}"
```

- Expected (GitHub):
  - v5 and v6 `go1.24.4`: step fails, `Unable to find Go version 'go1.24.4' for platform linux and architecture x64.`
    (v5/v6 match the request as SemVer; `go1.24.4` is none). Also v6 `go1.22rc1` fails the same way (wx-v7-native).
  - v7 `go1.24.x`: step fails, `Invalid Go version "go1.24.x". Go-native versions must look like go1.21, go1.21.5,
    go1.18beta2, or go1.21rc2. For version ranges, use SemVer syntax (e.g. ~1.21, ^1.21).`
  - v7 `go1.24`: success, `go-version` = `1.24.0` (v7.1 `makeSemver` turns a native `go1.24` into exactly 1.24.0;
    log `Attempting to download 1.24.0...`).
  - v7 `go1.24.4` passes (1.24.4) on both sides.
- Actual (lci, Windows and WSL): v5, v6 and v7x pass with go 1.24.4; v7minor passes with `1.24.4` (the 1.24 range:
  here the go on PATH from the earlier step; otherwise the newest cached 1.24.x).
- More forms (fixture `wx-inputs`, setup-go@v7, run https://github.com/sankalphs/lci-difftest/actions/runs/48024331900):
  GitHub fails `1.24.04` and `1.24.4.1` (`Unable to find Go version '1.24.04' ...`), `Go1.24.4` (`Unable to find
  Go version 'Go1.24.4'`) and `go1.24.4.1` (`Invalid Go version "go1.24.4.1" ...`); lci passes all four with go
  1.24.4 and no note (a fourth component is dropped, a leading zero read as a number). `v1.24.4`, `=1.24.4`,
  `' 1.24.4 '` pass on both. #55 (closed) covers requests lci cannot read; these lci reads, more loosely.
- Repro: `python harness/difftest.py all wx-min-gonative`. Also `fixtures/wx-v7-native` (run 48023038555).
- Likely cause: `internal/shims/version.go` `parseVersion` / `partial` strip a `go` prefix for every request
  (main lines 65 and 249). Main (eb984809, source) adds only the Go pre-release form check (#141) and a
  four-component rule for python (#55); `1.24.04`, `1.24.4.1`, `Go1.24.4`, `go1.24.4` are unchanged there. setup-go v7.1 `src/main.ts resolveVersionInput` + `installer.ts isGoNativeVersion`
  (`^go[1-9]\d*\.(0|[1-9]\d*)(?:\.(0|[1-9]\d*)|(?:beta|rc)[1-9]\d*)?$`), v5/v6 have no `go` form.
- Duplicate check: #141 (pre-release forms `1.22rc1`, closed) is about the bare rc form, not the `go` prefix; see
  the comment candidate on #141 below. Sathvikar01/lci#668 is about setup-node. No duplicate.

## 3. setup-go reads the go line of go.mod more loosely than the action: `go 1.22rc1` on v5/v6, a tab or leading blanks

- OS: both. Severity: low (another go version than on GitHub; the job can pass where GitHub fails or the reverse).
- Minimal fixture: `fixtures/wx-min-v6rc` (sha 785a5d1), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023826770 (jobs 147331337019, 147331337380).

```yaml
# m/go.mod:  module m / go 1.22rc1
- uses: actions/checkout@v4
- {id: v5, uses: actions/setup-go@v5, with: {go-version-file: m/go.mod, cache: false}}
- {id: v6, uses: actions/setup-go@v6, with: {go-version-file: m/go.mod, cache: false}}
- run: echo "${{ steps.v5.outputs.go-version }} ${{ steps.v6.outputs.go-version }}"
```

- Expected (GitHub): v5 and v6 read `1.22` (regex `/^go (\d+(\.\d+)*)/m`) and install `1.22.12`. v7.1 reads
  `1.22rc1` (its regex adds `(beta|rc)\d+`); lci matches v7.
- Actual (lci): v5 and v6 both give `1.22rc1` (the cached 1.22rc1).
- Also (fixture `wx-gomod`, run https://github.com/sankalphs/lci-difftest/actions/runs/48023801422, v6 and v7):
  a go line `go<TAB>1.23.4` or `  go 1.23.4` gives no version on GitHub (`[warning]go-version input was not
  specified. The action will try to use pre-installed version.`, the image go); lci reads `1.23.4`. A UTF-8 BOM
  before `go 1.23.4` on line 1 matches (no version on both).
- The toolchain line too (fixture `wx-gomod2`, step env `GOTOOLCHAIN: auto`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48024324430), go line `go 1.23.4` in each:
  | toolchain line | GitHub v6 | GitHub v7 | lci (v6 and v7) |
  |---|---|---|---|
  | `toolchain  go1.24.4` (two blanks) | 1.23.4 | 1.23.4 | 1.24.4 |
  | `<TAB>toolchain go1.24.4` | 1.23.4 | 1.23.4 | 1.24.4 |
  | `toolchain go1.22beta1` | 1.22.12 (regex takes `1.22`) | not run | version-mismatch warning `requested go 1.22beta1`, keeps the go on PATH |
  | `toolchain go1.24.4-wx` | 1.24.4 | 1.24.4 | 1.24.4 with a version-mismatch warning (gap) `requested go 1.24.4-wx` |
  | `toolchain go1.24.4` | 1.24.4 | 1.24.4 | 1.24.4 (match) |
  lci `toolchainRE = (?m)^\s*toolchain\s+go(\S+)` (versionfile.go:13) vs the action's
  `^toolchain go(1\.\d+(?:\.\d+|rc\d+)?)` (v6) / `(?:\.\d+|(beta|rc)\d+)?` (v7.1).
- Likely cause: `internal/shims/versionfile.go:14` `goLineRE = (?m)^\s*go\s+(\d\S*)` (main unchanged) vs the
  action's `^go (\d+(\.\d+)*)` (v5/v6) and `^go (\d+(\.\d+)*(?:\.\d+|(beta|rc)\d+)?)` (v7.1).
- Duplicate check: #367 (`.go-version` / `.tool-versions` read loosely, open) is the same class for other files;
  could be a comment on #367 instead of a new issue.

## 4. setup-go go-download-base-url / GO_DOWNLOAD_BASE_URL: lci uses the cached go; GitHub installs from the mirror only (bad mirror fails, `stable` refused)

- OS: both. Severity: low-medium (false green for a broken or unreachable mirror; the go under test is not the
  mirror's build, e.g. the Microsoft build of Go).
- Minimal fixture: `fixtures/wx-baseurl` (sha c5f4721), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023834037 (jobs 147331363054 ubuntu, 147331362572 windows).

```yaml
- {id: a, continue-on-error: true, uses: actions/setup-go@v7,
   with: {go-version: 1.24.4, cache: false, go-download-base-url: "https://wx-no-such-host.invalid/go"}}
- {id: b, continue-on-error: true, uses: actions/setup-go@v7,
   with: {go-version: stable, cache: false, go-download-base-url: "https://wx-no-such-host.invalid/go"}}
- id: c
  continue-on-error: true
  uses: actions/setup-go@v7
  env: {GO_DOWNLOAD_BASE_URL: "https://wx-no-such-host.invalid/go"}
  with: {go-version: 1.24.4, cache: false}
- run: echo "${{ steps.a.outcome }} ${{ steps.b.outcome }} ${{ steps.c.outcome }}"
```

- Expected (GitHub): a, c and `@v6.4.0` fail: `Failed to download Go 1.24.4 for platform linux/x64 from
  https://wx-no-such-host.invalid/go/go1.24.4.linux-amd64.tar.gz: Error: getaddrinfo ENOTFOUND ...`. The action
  keeps a custom build under its own tool-cache name (`customToolCacheName`), so the runner's go 1.24.4 is not
  used. b fails: `Version aliases 'stable' are not supported with a custom download base URL. Please specify an
  exact Go version.` v5 (no such input) warns `Unexpected input(s) 'go-download-base-url'` and passes on both sides.
- Actual (lci, Windows and WSL): a, b, c and v6.4.0 pass with the cached go 1.24.4 / the stable go.
- Likely cause: 5b2d0a9 ignores the input (no mirror support; that part is Sathvikar01/lci#571, fixed on main).
  On main (from the source, not from a run): `internal/shims/setup.go:589-595` probes the host go first and
  `toolchain.go:426 fromCache` returns a matching host go before it looks at the store; `downloadStore`
  (toolchain.go:391) changes only the index/download URLs, and the store finds a cached go.dev build first. No
  code refuses `stable`/`oldstable` with a base URL (no "Version aliases" text in internal/). So main still passes
  a, b and c when a go 1.24.4 is on the host or in the tool cache.
- Duplicate check: Sathvikar01/lci#571 (closed: mirror not used for the download) is related but different (the
  fix still prefers the local go). No sankalphs/lci issue.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wx-v7-out (v7/v6/v5 outputs, PATH order, GOTOOLCHAIN env, go install + run by name, lang version error, vet, -race, planted failing test) | 16 diffs: finding 1 | 17 diffs: finding 1 + cache-hit (ruled out) |
| wx-v7-native (v7/v6 version forms, version files, cache-dependency-path) | 6 diffs: findings 2, 3, #141 | 6 diffs: same |
| wx-tc (GOTOOLCHAIN local/auto/job env/step env, toolchain download into GOMODCACHE) | MATCH | MATCH |
| wx-gomod (go.mod go/toolchain line forms, v6/v7) | 4 diffs: finding 3 | 4 diffs: finding 3 |
| wx-min-v7out | finding 1 | finding 1 |
| wx-min-gonative | finding 2 | finding 2 |
| wx-min-v6rc | finding 3 | finding 3 |
| wx-baseurl | finding 4 | finding 4 |
| wx-rotemp (go.sum module download into a read-only GOMODCACHE under RUNNER_TEMP) | MATCH | MATCH |
| wx-gomod2 (toolchain line forms, GOTOOLCHAIN auto in the step) | 5 diffs: finding 3 | 5 diffs: finding 3 |
| wx-inputs (v7 go-version forms, both inputs, missing file) | 4 diffs: finding 2 (+ #99 warning) | 4 diffs: same |
| wx-v5tc (v5 workspace go version switches the toolchain) | 2 diffs: #117 (fixed on main) | 2 diffs: same |

## Comment candidates

- **#141** setup-go v7.1.0 now accepts the Go pre-release form: `go-version: 1.22rc1`, `go1.22rc1` and
  `1.22.0-rc.1` all pass with go-version `1.22rc1` (wx-v7-native job v7forms, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023038555), and a go.mod `go 1.22rc1` /
  `toolchain go1.22rc1` reads `1.22rc1`. v6 still fails `1.22rc1` and `go1.22rc1` (`Unable to find Go version`).
  The #141 fix on main (54443827, `MatchVersion` in internal/shims/version.go: `goFormPreRE` gives `MatchNo`) is
  not gated on the action major, so on main `@v7` with `1.22rc1` / `go1.22rc1` becomes a version mismatch while
  GitHub v7.1 passes (from the source; main build not run).
  (5b2d0a9 itself still gives a version mismatch for `1.22.0-rc.1`: #141, fixed on main.)
- **#99** setup-go warns `Both go-version and go-version-file inputs are specified, only go-version will be used`
  (v5-v7; annotation on GitHub); the lci shim gives no warning or note (no such text in internal/ on main). A
  missing `go-version-file` fails on both sides, but only GitHub has the error annotation (`The specified go
  version file at: nosuch/go.mod does not exist`). wx-inputs, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48024331900 (`python findings/o_annot_cmp.py wx-inputs`).

## Notes

Baseline before WX (do not delete these):
- lci tool cache go, Windows: 1.19.4 1.20.13 1.21.13 1.21.4 1.22.12 1.22rc1 1.23.4 1.24.4 1.24.6 1.25.1
- lci tool cache go, WSL: same + 1.23.12 1.26.11 1.27.4
- host ~/go/pkg/mod/golang.org toolchains, Windows: go1.21.4 go1.22.0 go1.22.12 go1.25.0 go1.25.5; WSL: go1.21.4
  go1.22.0 go1.22.12 go1.25.0 go1.25.5. Unchanged after the WX runs (GOMODCACHE was in RUNNER_TEMP).
- Windows host go on PATH: 1.27.4; `go env -changed` empty; no gcc on the Windows host PATH; WSL gcc /usr/bin/gcc, no go.
- After all WX runs both lci tool caches are the same as the baseline (no entries added), and no `/tmp/lci-*` leg
  dirs are left in WSL.
- wx-v5tc (setup-go@v5 1.23.4, root go.mod `go 1.24.4`, GOMODCACHE in RUNNER_TEMP via GITHUB_ENV), run
  https://github.com/sankalphs/lci-difftest/actions/runs/48024797047: GitHub `go-version` = 1.24.4 and the go1.24.4
  toolchain is already in GOMODCACHE after the setup-go step; lci 5b2d0a9 gives 1.23.4 and downloads nothing during
  setup-go. This is #117 (fix 9ddb7ce6 is on main, not in 5b2d0a9). On main `goWorkspaceVersion` runs `go version`
  with the shim env (`processEnv`, GITHUB_ENV included), so the download should go to that GOMODCACHE, not the host
  `~/go`; recheck with a main build. The host `~/go/pkg/mod/golang.org` did not change.

## Checked and matching

- setup-go v5/v6/v7 `go-version` output, PATH order (GOPATH/bin before the go bin dir, dir created), GOTOOLCHAIN
  (v6/v7 export `local`, v5 none, `go env GOTOOLCHAIN`), GOFLAGS, GO111MODULE, GOPROXY, GOMODCACHE from GITHUB_ENV,
  `go env GOROOT` = the go on PATH; `go install ./cmd/hello` then `hello` by name (wx-v7-out).
- go build of range-over-int in a `go 1.21` module (`requires go1.22`), go vet, `go test -race` data race (Linux),
  build-tag planted failing test, job status (wx-v7-out tests).
- GOTOOLCHAIN=local with a newer go.mod (error text), step `GOTOOLCHAIN: auto` downloads go1.24.4 into GOMODCACHE in
  RUNNER_TEMP and runs it, job-level `GOTOOLCHAIN: go1.23.4+auto` beats the action's export, step env beats both
  (wx-tc). The host `~/go` was not written.
- v7 version files: go.mod `toolchain go1.23.4`, `.tool-versions` `golang 1.24.4`, `.go-version`, go.work with
  toolchain, go.mod `go 1.22rc1` / `toolchain go1.22rc1` (v7); cache-dependency-path missing / glob / multi-line, v5
  without go.sum (warning), v7 with go.mod (wx-v7-native cachedep).
- lci removes its leg RUNNER_TEMP with a read-only module cache in it (Windows and WSL) (wx-rotemp).

## Not tested (and why)

- Ranges and aliases `1.23`, `1.23.x`, `^1.22`, `>=1.22 <1.24`, `stable`, `oldstable`: covered by f-go-spec (v6)
  and t-go-matrix (v5); patch differences are ADR 0073 (the newest cached match wins), aliases with a host go are
  ADR 0041 (note only).
- `check-latest`: ADR 0041 (not applied, note). `architecture`: yn-go / #363.
- go.mod `go 1.22` vs `go 1.22.3` without a toolchain line: #40 fixtures (a-go-toolchain); here only with a toolchain
  line and in go.work.
- v7 `toolchain go1.22beta1` (would download a beta on both hosts).
- `go env -w` in a step: writes the real user go env file (ADR 0087, #209 class); not run by rule.

## Ruled out

- wx-v7-out Linux out7 `cache-hit`: GitHub `true` because job out6 (same key, setup-go cache keys do not hold the
  action version) saved first in the same run; lci never restores (ADR 0041/0086).
- Windows host has no gcc: CGO_ENABLED/-race on Windows legs not compared (environment).
