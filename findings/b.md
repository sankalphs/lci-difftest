# Findings b (Node/TypeScript, Bun, Java, .NET)

lci versions: Windows `lci 0.0.0-dev+1bd0c06 (1bd0c06512a0, windows/amd64)`, WSL `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4062fd, linux/amd64)`.

## 1. setup-java output `distribution` is the input value, not the distribution name of the action

- OS: both
- Minimal fixture: `fixtures/b-min-java-dist`

```yaml
on: push
jobs:
  dist:
    strategy:
      matrix:
        include:
          - {os: ubuntu-latest, java: '21', dist: temurin}
          - {os: ubuntu-latest, java: '21', dist: zulu}
          - {os: ubuntu-latest, java: '21', dist: microsoft}
          - {os: windows-latest, java: '25', dist: temurin}
          - {os: windows-latest, java: '25', dist: oracle}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-java@v4
        id: j
        with:
          distribution: ${{ matrix.dist }}
          java-version: ${{ matrix.java }}
      - shell: bash
        run: echo "DIFF::distribution=${{ steps.j.outputs.distribution }}"
```

- Reproduce: `python harness/difftest.py all b-min-java-dist` (or `lci run --json` in a checkout of branch `fx/b-min-java-dist`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641585150): `temurin` → `Temurin-Hotspot`, `zulu` → `Zulu`, `microsoft` → `Microsoft`, `oracle` → `Oracle`.
- Actual (lci, Windows and WSL): `temurin`, `zulu`, `microsoft`, `oracle` (the lower-case input).
- Also seen in `b-java` (run https://github.com/sankalphs/lci-difftest/actions/runs/47641324053).
- Likely cause: `internal/shims/setup.go:815` sets `res.Outputs["distribution"] = javaDist`; `javaDist` is the trimmed input from `javaInputs` (`internal/shims/setup.go:1441`). setup-java v4 sets the output from the installer's own name: `core.setOutput('distribution', this.distribution)` in `src/distributions/base-installer.ts:168`. Seen on GitHub: `Temurin-Hotspot`, `Zulu`, `Microsoft`, `Oracle`. The v4 source also has `super('Corretto')`, `super('Liberica')`, `super('IBM_Semeru')` and `super('SapMachine')` (not run). A map from input to that name would fix it.
- Duplicates: none. Searched "setup-java distribution output", "Temurin-Hotspot", "distribution output" in sankalphs/lci and Sathvikar01/lci. Nearest: Sathvikar01/lci#647 (.sdkmanrc distribution lost, closed), #196, #648 (JAVA_HOME) — different.

## 2. setup-java@v4 accepts `.sdkmanrc` and an asdf `.tool-versions` build suffix that v4 rejects

- OS: both
- Minimal fixture: `fixtures/b-min-java-v4-files`. Files: `l/.sdkmanrc` = `java=21.0.5-tem`, `w/.sdkmanrc` = `java=25.0.1-tem`, `t/.tool-versions` = `java temurin-21.0.5+11.0.LTS`.

```yaml
on: push
jobs:
  v4:
    strategy:
      fail-fast: false
      matrix:
        include:
          - {os: ubuntu-latest, file: l/.sdkmanrc}
          - {os: ubuntu-latest, file: t/.tool-versions}
          - {os: windows-latest, file: w/.sdkmanrc}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version-file: ${{ matrix.file }}
  v5:   # control: the same matrix with actions/setup-java@v5
```

- Reproduce: `python harness/difftest.py all b-min-java-v4-files`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641892414): all 3 `v4` legs fail at setup-java with `##[error]No supported version was found in file l/.sdkmanrc` (and `t/.tool-versions`, `w/.sdkmanrc`). All 3 `v5` legs pass.
- Actual (lci, Windows and WSL): all 3 `v4` legs pass (setup-java success, only a version-mismatch gap). `v5` matches.
- Why: setup-java v4 `src/util.ts` `getVersionFromFileContent` has no `.sdkmanrc` case. The generic regex `(?<=(^|\s|-))(\d+\S*)(\s|$)` finds no digit after `java=`. Its `.tool-versions` regex is anchored (`...(\+\d+)?(-ea(\.\d+)?)?)$`), so `21.0.5+11.0.LTS` does not match. `.sdkmanrc` and the loose asdf regex came in v5.
- Likely cause: `internal/shims/versionfile.go:102` (`.sdkmanrc` case) and `:117` (`versionPartRE` on java) parse with v5 rules for every ref. `javaInputs` (`internal/shims/setup.go:1436`) also takes the `.sdkmanrc` / asdf vendor for every ref. Other shims gate on `actionMajor(c.Uses)` (for example `setup.go:766`, `:1116`). The java version-file parse has no such gate for `< 5`.
- Also seen in `b-java-files` (run https://github.com/sankalphs/lci-difftest/actions/runs/47641704884).
- Duplicates: none exact. Searched "sdkmanrc", "tool-versions java", "setup-java v4". Related, closed: Sathvikar01/lci#647 (.sdkmanrc distribution), #812 (`setup-java@v6` asdf distribution).

## 3. A remote action cache entry with an empty `.lci-fetched` marker counts as intact, so a crash leaves the action unusable for good

- OS: linux (seen in WSL; the code path is the same on all OS)
- Trigger seen: the WSL VM restarted at 11:02:21 under host memory pressure (WSL `uptime -s`). lci had fetched `pnpm/action-setup@v4` and `actions/setup-dotnet@v4` at 11:01:58-11:02:01. After the restart every file of both entries had 0 bytes, `.lci-fetched` too (31 and 142 files; 603 zero-byte files in that window). Each later run planned the steps as `unsupported:remote-action-type` (empty `action.yml`), and nothing repaired the entry.
- Minimal fixture: `fixtures/b-min-remote-cache` (`.lci.yml` = `remote_actions: true`). With a healthy cache it is a MATCH on both sides (https://github.com/sankalphs/lci-difftest/actions/runs/47642705236).

```yaml
on: push
jobs:
  pnpm:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-node@v4
        with: {node-version: 22}
      - uses: pnpm/action-setup@v4
        with: {version: 9.15.0}
      - run: echo "DIFF::pnpm=$(pnpm --version)"
```

- Reproduce without a crash (WSL, in a checkout of `fx/b-min-remote-cache` or `fx/b-remote`):

```sh
export LCI_ACTIONS_DIR=$(mktemp -d)
lci plan --json   # pnpm/action-setup step: status run
d=$(ls -d $LCI_ACTIONS_DIR/pnpm/action-setup/[0-9a-f]*)
truncate -s 0 $d/action.yml $d/.lci-fetched   # what a crash before write-back leaves
lci plan --json   # reason unsupported:remote-action-type, on every later run too
```

- Control: truncate only `action.yml` and keep the marker. The tree sum then differs, lci fetches the entry again, and the step status is `run` (`action.yml` back to 1282 bytes). So the empty marker alone keeps the damaged entry.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47641989620): `pnpm/action-setup` runs, `pnpm --version` = `9.15.0`, `PNPM_HOME` set. lci should treat the entry as damaged and fetch it again (as for a cut file, #645).
- Actual: `Run pnpm/action-setup@v4` skipped `unsupported:remote-action-type`; later steps use another pnpm (`12.26.0`); `dest`/`bin_dest` outputs empty.
- Likely cause: `internal/remote/remote.go:510` `cachedIntact`. An empty marker gives `lines = [""]`, `len(lines) < 2`, and `return true` ("the marker of an older lci has no sum"). An old marker has at least the SHA line, so an empty or SHA-less marker should be damaged. Also `download` (`remote.go:446-483`) writes the marker and renames with no `fsync` of the files, so a crash can keep the names and lose the data.
- Duplicates: none exact. Searched "fetched marker", "damaged cache", "lci-fetched", "fsync", "remote action cache empty". Related, closed: Sathvikar01/lci#645 (a missing cached remote action file stays missing; that fix added the tree sum).
- Control: after the two broken entries were moved away, lci fetched them again and `b-remote` linux was a full MATCH (pnpm 9.15.0, setup-dotnet 8 outputs). So the broken cache entry alone caused the diff.
- Evidence kept: the two broken entries are in `C:\Users\sanka\AppData\Local\Temp\claude\ce282ed2767886a2\dc1d92eb-bfd9-4be7-b7b3-a7c19eb694e2\scratchpad\poisoned` (moved out of `~/.cache/lci/actions` so that the next runs fetch them again).

## 4. `corepack enable` in a step writes pnpm/yarn shims into the shared lci tool cache, and every later run and repository sees them

- OS: both
- Minimal fixture: `fixtures/b-min-corepack-leak` (no corepack step; earlier lci runs of `b-pnpm` ran `corepack enable` on node 22.23.5 from the tool cache).

```yaml
on: push
jobs:
  check:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - shell: bash
        run: |
          n=$(dirname "$(command -v node)")
          for t in pnpm yarn corepack; do
            if [ -e "$n/$t" ]; then echo "DIFF::${t}_beside_node=yes"; else echo "DIFF::${t}_beside_node=no"; fi
          done
```

- Reproduce in a clean state (WSL; a temporary tool cache, two workflows in one repository):

```sh
export LCI_TOOL_CACHE=$(mktemp -d)
# a.yml: setup-node 22, then `run: corepack enable`
# b.yml: setup-node 22, then test -e "$(dirname "$(command -v node)")/pnpm"
lci run --json --no-cache --workflow b.yml   # pnpm_beside_node=no
lci run --json --no-cache --workflow a.yml   # corepack enable
lci run --json --no-cache --workflow b.yml   # pnpm_beside_node=yes (separate run)
ls $LCI_TOOL_CACHE/node/22.*/x64/bin         # corepack node npm npx pnpm pnpx yarn yarnpkg
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47642701441): `pnpm_beside_node=no`, `yarn_beside_node=no`, `corepack_beside_node=yes` on both OS. Each job gets a fresh tool cache.
- Actual (lci, Windows and WSL): `pnpm_beside_node=yes`, `yarn_beside_node=yes`. The shared cache `%LOCALAPPDATA%\lci\toolcache\node\22.23.5\x64` and `~/.cache/lci/toolcache/node/22.23.5/x64/bin` hold `pnpm`, `pnpx`, `yarn`, `yarnpkg` (Windows: also `.CMD`, `.ps1`). The links in WSL date from 10:59, the `b-pnpm` run. Effect: a later workflow with no pnpm setup finds a corepack pnpm and passes in lci but fails on GitHub (`b-remote` printed pnpm `12.26.0` on Linux and `10.30.2` on Windows with no pnpm setup step). Any `npm install -g` with this node also writes into the shared cache.
- Likely cause: setup-node puts the shared tool cache directory itself on PATH (ADR 0073 "Step environment"; `internal/shims/setup.go` with `internal/toolcache/toolcache.go` `Store.tool`). Nothing isolates or checks it after a leg. The `.lci-complete` marker check (`toolcache.go:158` `complete`) does not see added files. Possible fixes: a per-run copy or overlay of the node `bin` dir, a per-leg `npm_config_prefix` / `COREPACK_HOME`, or a check of the tree after each leg (as the remote action tree sum).
- Duplicates: none. Searched "corepack", "corepack enable", "tool cache modified", "toolcache shared step". Nearest: Sathvikar01/lci#1 (tool-cache Python is externally managed, closed) — different.
- Note: the shared tool caches on this machine (Windows and WSL, node 22.23.5) still hold these shims. Other children who use node 22 with lci see pnpm and yarn there. I did not remove them.

## Not bugs (documented design or environment), for the orchestrator

- setup-node `registry-url`, `scope`, `always-auth` are not applied: no `.npmrc`, no `NPM_CONFIG_USERCONFIG`, no `NODE_AUTH_TOKEN=XXXXX-XXXXX-XXXXX-XXXXX`; `npm config get @scope:registry` is `undefined`. lci gives the note "registry-url is not applied" (`internal/shims/setup.go:455`). This is a known gap, but no ADR names it. A step that does `npm publish` or reads a scoped registry acts differently. Run: https://github.com/sankalphs/lci-difftest/actions/runs/47641571601 (`b-node-npmrc`). No issue found for "registry-url".
- A job with no checkout sees the repository files in lci (`ws_files` 0 vs 3): the run is not isolated (ADR 0040/0082; `--isolate` starts empty).
- setup-node `lts/*`, `lts/-1`, `latest`: with a host node, lci uses it (24 vs GitHub 26/24/27). With no host node (WSL), the step fails. ADR 0041/0073: an alias is not downloaded.
- setup-node `node-version: '99.1'` passes on Windows with a mismatch warning (host node kept; ADR 0041/0073). On GitHub it fails.
- `pnpm/action-setup`, `actions/setup-dotnet` are skipped without `remote_actions: true` (ADR 0010/0093). With it, they match (`b-remote`).
- Exit code `-1` for a failed `uses:` step in lci versus no "Process completed" line on GitHub: harness noise; outcomes match.
- Environment gaps: WSL has no `pwsh`, `python` (only `python3`) or `bun`; the Windows host has no .NET SDK (runtime 8.0.34 only); the host `pnpm.cmd` shim is broken (`"%dp0%\node_modules\pnpm\pnpm"` not found); the host java is Oracle 25. GitHub ubuntu PATH has `~/.dotnet/tools`, which made `path_tools` 2 vs 1.
- Host memory was low (0.9 GB commit free) during this session. git clones failed with `Out of memory, malloc failed (tried to allocate 1048576000 bytes)`: the global `http.postBuffer` is 1 GB. Those legs were rerun.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| b-node-test | MATCH | MATCH |
| b-node-tsc | MATCH | MATCH |
| b-node-io | MATCH | env gap only (no pwsh/python in WSL; `path_tools` from `~/.dotnet/tools`) |
| b-node-engines | design only (alias uses host node 24; `99.1` mismatch warning) | design only (alias with no host node fails) |
| b-node-npmrc | design gap (registry-url not applied; no-checkout workspace not empty) | same |
| b-node-cmd | MATCH | MATCH |
| b-node-ws | MATCH | MATCH |
| b-node-cachepath | MATCH (exit-code -1 harness noise) | MATCH (same) |
| b-pnpm | pnpm/action-setup skipped (ADR 0093) + broken host pnpm.cmd; corepack job MATCH | pnpm/action-setup skipped; corepack job MATCH |
| b-remote | MATCH (pnpm from leaked corepack shim, finding 4, not visible in markers) | finding 3 (broken cache), MATCH after the cache was repaired |
| b-bun | MATCH | env gap (no bun in WSL) |
| b-java | finding 1 | finding 1 |
| b-java-files | finding 2 | finding 2 |
| b-dotnet | env gap (no .NET SDK) + setup-dotnet skipped | setup-dotnet skipped (2 output markers); rest MATCH |
| b-min-java-dist | finding 1 | finding 1 |
| b-min-java-v4-files | finding 2 | finding 2 |
| b-min-remote-cache | MATCH (no GitHub job: ubuntu only) | MATCH (finding 3 needs a damaged cache; repro by hand) |
| b-min-corepack-leak | finding 4 | finding 4 |

Totals: 18 fixtures (14 area fixtures + 4 `b-min-*`). Full MATCH on both sides: b-node-test, b-node-tsc, b-node-cmd, b-node-ws, b-node-cachepath, b-min-remote-cache, and b-remote after the cache repair (7). Other diffs: 4 findings, the rest are design or environment gaps.
