# Findings za (PR #139 areas: hashFiles/sha256, Windows curl downloads, osrand ids)

lci version (Windows and WSL): `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2, go1.27.4)`.

Minimal fixture for findings 1-4: `fixtures/za-min-prerelease` (`.github/workflows/pre.yml`), one job per case.
GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47704860869

Reproduce (all findings): `cd D:\Coding\lci-difftest && python harness/difftest.py all za-min-prerelease`,
then `lci logs pre.yml/<job> --leg 0 --step 1 --tail 0` in the work dir named in `out/za-min-prerelease/<os>.json`.

## 1. setup-go: a semver pre-release request (`1.21.0-rc.2`, `1.18.0-beta.2`) does not match go1.21rc2 / go1.18beta2, so lci does not download it

- OS: both.
- Minimal workflow:
  ```yaml
  jobs:
    go-semver-rc:
      strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
      runs-on: ${{ matrix.os }}
      steps:
        - id: s
          uses: actions/setup-go@v5
          with: { go-version: 1.21.0-rc.2, cache: false }   # also 1.18.0-beta.2
        - shell: bash
          run: echo "DIFF::go_semver_rc=${{ steps.s.outputs.go-version }} $(go version | cut -d' ' -f3)"
  ```
- Expected (GitHub): setup-go converts the semver form to the Go form and downloads it from go.dev:
  `Acquiring go1.21rc2 from https://go.dev/dl/go1.21rc2.windows-amd64.zip`, output `1.21rc2 go1.21rc2`;
  beta: `1.18beta2 go1.18beta2`. Both OSes green.
  Jobs: rc ubuntu https://github.com/sankalphs/lci-difftest/actions/runs/47704860869/job/146256950758 ,
  rc windows .../job/146256950553 , beta ubuntu .../job/146256950782 , beta windows .../job/146256950747
- Actual (lci):
  - WSL (no host go): job fails. `##[error]go is not installed or not on PATH (requested 1.21.0-rc.2); lci could not get go 1.21.0-rc.2 into the tool cache: no go release for linux/amd64 matches 1.21.0-rc.2` (same text for `1.18.0-beta.2`).
  - Windows: green on the host go 1.27.4 with `##[notice]... no go release for windows/amd64 matches 1.21.0-rc.2` and a `version-mismatch` gap. Output `1.27.4 go1.27.4`.
- Likely cause: `internal/shims/version.go:58` `parseVersion` / `:263` `MatchVersion`. The go.dev index version `1.21rc2` parses (via `preRE`, `version.go:38`) as nums `1.21` + pre `rc2`. The request `1.21.0-rc.2` parses as nums `1.21.0` + pre `rc.2`. Neither the pre-release text (`rc2` vs `rc.2`) nor the part count match. GitHub's setup-go resolves `1.21.0-rc.2` to `go1.21rc2` (log: `Acquiring go1.21rc2 from https://go.dev/dl/...`); I did not read the setup-go source for the exact mapping. `wantsPre` (`internal/shims/toolchain.go:195`) is true, so only the match fails. ADR 0073 says a pre-release downloads when the request names one.
- Duplicate check: no match on sankalphs/lci. Sathvikar01/lci #508 (CLOSED, "floor() drops two-part prereleases (1.24rc1)") and #229 (CLOSED, rc ordering) are related, not the same.

## 2. setup-go: the Go form `go-version: 1.22rc1` passes on lci; GitHub fails "Unable to find Go version '1.22rc1'"

- OS: both.
- Minimal workflow: as finding 1 with `go-version: 1.22rc1` (job `go-compact-rc`).
- Expected (GitHub): `Not found in manifest. Falling back to download directly from Go` then
  `##[error]Unable to find Go version '1.22rc1' for platform linux and architecture x64.` Job red on both OSes.
  https://github.com/sankalphs/lci-difftest/actions/runs/47704860869/job/146256950651 (ubuntu), .../job/146256950799 (windows)
- Actual (lci): downloads go1.22rc1, job green on both OSes: `actions/setup-go: using the local go 1.22rc1 at /home/sankalp/.cache/lci/toolcache/go/1.22rc1/x64/bin/go (lci tool cache)`, output `1.22rc1`.
- Note: setup-go@v5 takes only the semver pre-release form (finding 1). lci takes the Go form and refuses the semver form: the reverse of GitHub. A workflow that is green on lci is red on GitHub.
- Likely cause: same matcher, `internal/shims/version.go:38` `preRE` accepts `X.YrcN` as a request; `MatchVersion` (`:263`) matches it exactly against the go.dev index.
- Duplicate check: none found (searched "rc setup-go", "pre-release go" on both repos). Context: Sathvikar01/lci #508 (CLOSED) treats the Go form `1.24rc1` as a valid request and fixed its range handling (`>=1.24rc1`, `~1.24rc1`). So lci accepts the Go form on purpose. The orchestrator must decide: follow GitHub (refuse it) or keep it as a lci extension. Finding 1 (semver form refused) is the clear bug.

## 3. setup-node: a release-candidate version (`19.0.0-rc.2`) is never downloaded (lci reads only nodejs.org/dist/index.json)

- OS: both.
- Minimal workflow:
  ```yaml
  jobs:
    node-rc:
      strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
      runs-on: ${{ matrix.os }}
      steps:
        - id: s
          uses: actions/setup-node@v4
          with: { node-version: 19.0.0-rc.2 }
        - shell: bash
          run: echo "DIFF::node_rc=${{ steps.s.outputs.node-version }} $(node --version)"
  ```
- Expected (GitHub): `Acquiring 19.0.0-rc.2 - x64 from https://nodejs.org/download/rc/v19.0.0-rc.2/node-v19.0.0-rc.2-win-x64.7z`; output `v19.0.0-rc.2 v19.0.0-rc.2`, green on both.
  https://github.com/sankalphs/lci-difftest/actions/runs/47704860869/job/146256950752 (ubuntu), .../job/146256950671 (windows)
- Actual (lci):
  - WSL: job fails. `##[error]node is not installed or not on PATH (requested 19.0.0-rc.2); lci could not get node 19.0.0-rc.2 into the tool cache: no node release for linux/amd64 matches 19.0.0-rc.2`.
  - Windows: green on host node 24.16.0 (`v24.16.0 v24.22.3`) with a `version-mismatch` gap.
- Likely cause: `internal/toolcache/release.go:102` `nodeReleases` reads only `<NodeDist>/index.json` (`defaultNodeDist = "https://nodejs.org/dist"`, `release.go:32`). setup-node uses its rc distribution (`<mirror or https://nodejs.org>/download/rc`, `src/distributions/rc/rc_builds.ts@v4`) for a `-rc.N` version. (setup-node also has nightly/canary distributions; I did not test them.) ADR 0073: "a pre-release only when the request names one".
- Duplicate check: none found on sankalphs/lci. Sathvikar01/lci #229/#691/#814 are about rc ordering/ranges of releases already present, not the missing rc index.

## 4. setup-node with `mirror:`: lci uses only the mirror; GitHub first downloads listed versions from actions/node-versions, so a dead mirror still works on GitHub

- OS: both (fails on WSL; host-node fallback with a gap on Windows).
- Minimal workflow:
  ```yaml
  jobs:
    node-mirror-down:
      strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
      runs-on: ${{ matrix.os }}
      steps:
        - id: s
          uses: actions/setup-node@v4
          with: { node-version: 18.14.2, mirror: https://example.invalid/node }
        - shell: bash
          run: echo "DIFF::node_mirror_down=${{ steps.s.outputs.node-version }} $(node --version)"
  ```
- Expected (GitHub): `Acquiring 18.14.2 - x64 from https://github.com/actions/node-versions/releases/download/18.14.2-4240168272/node-18.14.2-win32-x64.7z`; the mirror is not asked. Output `v18.14.2 v18.14.2`, green.
  https://github.com/sankalphs/lci-difftest/actions/runs/47704860869/job/146256950743 (ubuntu), .../job/146256950779 (windows)
  setup-node v4 `official_builds.ts`: the manifest (`getManifest`, actions/node-versions) comes first; `Not found in manifest. Falling back to download directly from <mirror>` only when the version is missing there.
- Actual (lci):
  - WSL: job fails. `##[error]node is not installed or not on PATH (requested 18.14.2); lci could not get node 18.14.2 into the tool cache: Get "https://example.invalid/node/dist/index.json": dial tcp: lookup example.invalid ...: no such host`.
  - Windows: green on host node 24 with a `version-mismatch` gap (log: `curl: (6) Could not resolve host: example.invalid`).
- Likely cause: `internal/shims/toolchain.go:376-381` (`downloadStore`) replaces `NodeDist` with `<mirror>/dist`. It has no fallback to nodejs.org (or the node-versions manifest) when the mirror fails. The URL layout `<mirror>/dist/index.json` is correct (setup-node `getDistributionUrl`).
- ADR 0073 "Sources": "a `mirror` input of setup-node replaces `https://nodejs.org` (`<mirror>/dist/...`) ... as setup-node does (#399)". The GitHub log shows that the claim is incomplete: setup-node asks the actions/node-versions manifest first and uses the mirror only as a fallback. The orchestrator decides: bug or design.
- Duplicate check: Sathvikar01/lci #399 (CLOSED, "setup-node ignores a configured download mirror") added the mirror. This finding is the ordering/fallback that #399 did not cover. Low severity.

## Ruled out / notes

- hashFiles (`za-hash`): 42 `h_*` values per OS leg. All match GitHub on WSL. On Windows all match except the 2 symlink values (next point). Sizes 0 B to 1 MiB around the 56/64-byte and 64 KiB edges, a 12 MiB file, 801 nested files, `!` excludes, several patterns, re-include, `?`/`[...]` classes, empty match `''`, CRLF/mixed/binary, unicode and space paths, dot files. This tests internal/sha256; I did not check which assembly path runs on this CPU. Cache keys from hashFiles: `save_hit=''`, then `restore_hit=true`, `prefix_hit=false` and `prefix_matched=true` in a later job; the restored 12 MiB file hash is the same. These values match on both OSes.
- hashFiles Windows `committed/**` with a committed symlink: GitHub Windows has real links (`core.symlinks=true`), the local clone writes a text file (`core.symlinks=false` in `C:/Program Files/Git/etc/gitconfig`, host user without symlink rights). Environment, same as l.md.
- Artifacts (`za-art`): 31 MiB file, 306 small files, `!` exclude, unicode artifact name `za-données-ü-文件-<os>`, unicode file name, empty file, `compression-level: 0`, `if-no-files-found: error`, pattern download, `merge-multiple`, missing artifact name: all match on both OSes. Values: up 306 files / 32543799 bytes; down 256 files / 32537479 bytes (d3 excluded) with the same digest; `up_none=failure`; `up_big_id_digits=true`, `up_big_url=true`, `up_digest_len=64` on GitHub and lci; the `down` job is red on all sides at the missing artifact.
- Downloads (`za-setup`, `za-dl2`): node 18.17.1 / 16.x / 18.16.0, go 1.21.4 / `>=1.19.0 <1.19.5` / 1.20.13, python 3.10.8 (Windows), `check-latest: true` node 20 / go 1.22 / python 3.11: versions and outputs match. Three legs downloading the same new node/go at once (lci parallel 3): match, no install race.
- Design, not bugs: setup-java and setup-uv versions are not downloaded (host java 25/21, host uv; ADR 0073/0069, `version-mismatch` gap). A missing version (node 99.1.0, go 1.99.1, python 3.99.1, uv 9.9.9, java 99.0.1) falls back to the host tool with a warning (ADR 0073 "Failure"), so `continue-on-error` outcomes differ.
  - GitHub (ubuntu) errors: `Unable to find Node version '99.1.0' for platform linux and architecture x64.`; `Unable to find Go version '1.99.1' ...`; `The version '3.99.1' with architecture 'x64' was not found for Ubuntu 26.04.`; uv: `Unexpected HTTP response: 404`; java: `Could not find satisfied version for SemVer '99.0.1'.` All 5 steps fail.
  - lci WSL (no host node/go): node and go fail as on GitHub: `##[error]node is not installed or not on PATH (requested 99.1.0); lci could not get node 99.1.0 into the tool cache: no node release for linux/amd64 matches 99.1.0` (same form for go 1.99.1 and 1.98.0). python/uv/java pass with a warning: `requested python 3.99.1 (python-version), found 3.14.4 at /usr/bin/python` (notice: `uv python install 3.99.1: exit status 2: error: No download found for request: cpython-3.99.1-linux-x86_64-gnu`), `requested uv 9.9.9 (version), found 0.13.13`, `requested java 99.0.1 (java-version), found 21.0.13.1`.
  - lci Windows: all 5 pass with the host tool and a warning; the planted go 1.98.0 step without continue-on-error also passes, so the job is green (GitHub red). Design (ADR 0073), with a `version-mismatch` gap.
- GitHub ubuntu-latest is Ubuntu 26.04: setup-python 3.10.8 has no build there and fails on GitHub; lci gets it with uv. Environment.
- npmmirror.com: this host's Sophos proxy re-signs its TLS (issuer `Sophos SSL CA`). curl.exe (`SEC_E_UNTRUSTED_ROOT`) and Go (`x509: certificate signed by unknown authority`) both refuse it. Environment.
- ids/delimiters (`za-ids`): `GITHUB_RUN_ID` numeric, 10-19 digits; run number/attempt; run script name `<uuid4>.sh`/`.ps1`/`.py` in RUNNER_TEMP; heredoc outputs/env with `ghadelimiter_<uuid>`, empty values, pwsh CRLF heredoc; a missing end delimiter fails the step. All match. `toJSON(steps.x.outputs)` key order: ADR 0117.
- File command names: lci `RUNNER_TEMP/_runner_file_commands/set_output_<step number>` (also set_env_, add_path_, save_state_, step_summary_); GitHub uses `set_output_<uuid4>`. ADR 0033 documents `_<step>` ("as the runner names them", but the runner uses a UUID). Design; only a script that parses the name sees it.

- Shared tool cache: my runs added these entries to the lci tool cache on both hosts. Windows `%LOCALAPPDATA%\lci\toolcache`, WSL `~/.cache/lci/toolcache`. go 1.19.4, 1.20.13, 1.21.4, 1.22rc1; node 16.20.2, 18.16.0, 18.17.1; python cpython-3.10.8. The same set is on both hosts (checked with `ls` after the runs). lci takes the newest cached match, so a later `1.19`/`1.20`/`16`/`18` request may resolve to these. I did not remove them.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| za-hash | diffs: 2 (symlink, environment) | MATCH |
| za-art | MATCH | MATCH |
| za-setup | diffs: java/uv/missing versions (design ADR 0073/0069) | diffs: python 3.10.8 on Ubuntu 26.04 (environment), java/uv/missing (design) |
| za-ids | diffs: file command names (design ADR 0033), toJSON order (ADR 0117) | same |
| za-dl2 | diffs: mirror (Sophos env), go/node pre-release (findings 1-3) | diffs: job stopped at the Sophos-blocked mirror step |
| za-min-prerelease | diffs: findings 1-4 (gaps) | diffs: findings 1-4 (job conclusions) |
