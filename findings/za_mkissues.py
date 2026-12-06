"""Build issues-za.json from the child ZA findings (findings/za.md)."""
import json

J = 'https://github.com/sankalphs/lci-difftest/actions/runs/47704860869/job/'

go_body = f"""lci reads Go pre-release requests the reverse way from `actions/setup-go@v5`. GitHub takes the semver form and refuses the Go form; lci refuses the semver form and takes the Go form.

```yaml
jobs:
  go-pre:
    strategy: {{ matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - id: s
        uses: actions/setup-go@v5
        with: {{ go-version: 1.21.0-rc.2, cache: false }}   # also 1.18.0-beta.2, and 1.22rc1
      - shell: bash
        run: echo "DIFF::go=${{{{ steps.s.outputs.go-version }}}} $(go version | cut -d' ' -f3)"
```

## Problem 1: the semver form `1.21.0-rc.2` / `1.18.0-beta.2` is not downloaded

- Expected (GitHub): `Acquiring go1.21rc2 from https://go.dev/dl/go1.21rc2.windows-amd64.zip`; output `1.21rc2 go1.21rc2` (beta: `1.18beta2 go1.18beta2`). Green on both OSes. Jobs: {J}146256950758 (rc ubuntu), {J}146256950553 (rc windows), {J}146256950782, {J}146256950747 (beta).
- Actual (lci): Linux (no host go): the job fails: `go is not installed or not on PATH (requested 1.21.0-rc.2); lci could not get go 1.21.0-rc.2 into the tool cache: no go release for linux/amd64 matches 1.21.0-rc.2`. Windows: green on the host go 1.27.4 with a `version-mismatch` gap.
- Likely cause: `internal/shims/version.go:58` `parseVersion` / `:263` `MatchVersion`. The go.dev version `1.21rc2` parses as `1.21` + pre `rc2`; the request `1.21.0-rc.2` parses as `1.21.0` + pre `rc.2`. Neither the part count nor the pre-release text match. ADR 0073 says a pre-release downloads when the request names one.

## Problem 2: the Go form `1.22rc1` passes on lci; GitHub fails

- Expected (GitHub, {J}146256950651, {J}146256950799): `Not found in manifest. Falling back to download directly from Go`, then `##[error]Unable to find Go version '1.22rc1' for platform linux and architecture x64.` Red on both OSes.
- Actual (lci): downloads go1.22rc1; green on both OSes, output `1.22rc1`.
- Sathvikar01/lci#508 (closed) treats `1.24rc1` as a valid request on purpose. If lci keeps this as an extension, a workflow that is green locally is red on GitHub; at least a warning or gap would show it.

Related: Sathvikar01/lci#508, #229 (rc ordering)."""

node_body = f"""## Problem 1: a release-candidate version is never downloaded

```yaml
jobs:
  node-rc:
    strategy: {{ matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - id: s
        uses: actions/setup-node@v4
        with: {{ node-version: 19.0.0-rc.2 }}
      - shell: bash
        run: echo "DIFF::node_rc=${{{{ steps.s.outputs.node-version }}}} $(node --version)"
```

- Expected (GitHub, {J}146256950752, {J}146256950671): `Acquiring 19.0.0-rc.2 - x64 from https://nodejs.org/download/rc/v19.0.0-rc.2/node-v19.0.0-rc.2-win-x64.7z`; output `v19.0.0-rc.2 v19.0.0-rc.2`. Green on both OSes.
- Actual (lci): Linux: the job fails: `no node release for linux/amd64 matches 19.0.0-rc.2`. Windows: green on the host node 24 with a `version-mismatch` gap.
- Likely cause: `internal/toolcache/release.go:102` `nodeReleases` reads only `<NodeDist>/index.json` (`https://nodejs.org/dist`). setup-node uses its rc distribution (`<mirror or https://nodejs.org>/download/rc`, `src/distributions/rc/rc_builds.ts`) for a `-rc.N` version. (Nightly/canary distributions not tested.)

## Problem 2 (low): with `mirror:`, a dead mirror fails on lci only

```yaml
      - id: s
        uses: actions/setup-node@v4
        with: {{ node-version: 18.14.2, mirror: https://example.invalid/node }}
```

- Expected (GitHub, {J}146256950743, {J}146256950779): `Acquiring 18.14.2 - x64 from https://github.com/actions/node-versions/releases/download/18.14.2-4240168272/...`; the mirror is not asked. Green. setup-node v4 `official_builds.ts` asks the actions/node-versions manifest first and uses the mirror only when the version is missing there.
- Actual (lci): Linux: the job fails: `Get "https://example.invalid/node/dist/index.json": ... no such host`. Windows: green on the host node with a gap (`curl: (6) Could not resolve host`).
- Likely cause: `internal/shims/toolchain.go:376-381` `downloadStore` replaces `NodeDist` with `<mirror>/dist` and has no other source. ADR 0073 says the mirror replaces nodejs.org; the order seen on GitHub is manifest first.

Related: Sathvikar01/lci#399 (closed; added `mirror`), #229/#691/#814 (rc ordering of listed releases)."""

issues = [
    {'key': 'za12-setup-go-prerelease-forms', 'fx': 'za-min-prerelease',
     'title': 'setup-go pre-release forms reversed: 1.21.0-rc.2 / 1.18.0-beta.2 not downloaded; 1.22rc1 passes (GitHub refuses it)',
     'body': go_body},
    {'key': 'za34-setup-node-rc-mirror', 'fx': 'za-min-prerelease',
     'title': 'setup-node: rc versions (19.0.0-rc.2) never downloaded (no download/rc); with mirror:, no actions/node-versions manifest first',
     'body': node_body},
]
json.dump(issues, open('issues-za.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
