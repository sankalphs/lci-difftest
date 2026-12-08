# VM findings: third-party setup actions on @actions/tool-cache and @actions/cache (Zig, Julia, Lua)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL same commit. Runs with `--parallel 1` (difftest.json `lci_args`).
`.lci.yml` in every fixture: `remote_actions: true`.
Host safety: `JULIA_DEPOT_PATH=$RUNNER_TEMP/julia-depot`, `ZIG_GLOBAL_CACHE_DIR=$RUNNER_TEMP/zig-global` (GITHUB_ENV),
luarocks install with `HOME=${{ runner.temp }}/home`.

Status: done (8 fixture branches; `fixtures/vm-nodefork` was renamed to vm-nodefork2 after a fixture bug; 2 findings, 2 comment candidates).
`vm-race` ran with `--parallel 2` (outside the `--parallel 1` rule, two light legs, no compile) to show finding 2. Fixture branches fx/vm-* pushed; nothing else.

Prior coverage (not repeated): ZI (`mlugg/setup-zig@v2` shapes, `use-tool-cache` default, warm cache), ZM
(`setup-julia@v2` outputs, julia-runtest/buildpkg, custom julia shell), #45/#499 (shared tool cache), #161 (no toolkit
cache service).

Tool cache before (both hosts, not mine): `julia/1.10.7`, `julia/1.11.7`, `zig/0.13.0` (+ `x64.complete`).

Private tool caches: fixtures that write node/julia entries ran through `findings/vm_tool.py` (harness publish/gh/compare,
lci legs with `LCI_TOOL_CACHE=%TEMP%\vm-tc` on Windows and `~/vm-tc` in WSL, seeded by copying lci's own entries). The
shared caches were never written by these fixtures.

## 1. A third-party setup action that uses @actions/tool-cache (e.g. `buildjet/setup-node`) overwrites lci's own `node/<v>/x64` entry; afterwards lci's setup-node shim (and lci's node for actions) cannot use that version in any later job or run: Linux fails the step, Windows falls back to the host node

- OS: both. lci 5b2d0a9 (Windows and WSL). Severity: high (one run of a common setup-node fork breaks
  `actions/setup-node` with that version on the machine for every later run and repository, until the user deletes the
  directory by hand; on Windows the run stays green with the wrong node).
- GitHub run (green, both jobs on both OSes): https://github.com/sankalphs/lci-difftest/actions/runs/48097666397
- Cause: lci's own node entries use the `@actions/tool-cache` path `<RUNNER_TOOL_CACHE>/node/<version>/<arch>` (ADR 0073)
  but mark completion with `.lci-complete` inside the directory, not with the toolkit's `<arch>.complete` file. So:
  1. A toolkit action's `tc.find('node', '22')` does not see lci's `node/22.23.5/x64` (`before.findable22` GitHub `yes`
     (preinstalled, `x64.complete`), lci `no`). The action downloads the newest 22 from actions/node-versions; that is
     the same version lci holds (22.23.5, also 24.23.0 and 20.20.2 on 2026-12-08), because both pick the newest release.
  2. `tc.cacheDir(dir, 'node', '22.23.5')` runs `rmRF(node/22.23.5/x64)`, copies its own build, writes
     `node/22.23.5/x64.complete`. lci's `.lci-complete` is gone.
  3. Every later lci request for that version: `toolcache.complete()` is false, lci downloads the archive again
     (~30 MB each time), the rename fails, and `internal/toolcache/install.go:90` returns
     `... node/22.23.5/x64 exists but is not a complete lci install; remove it, then run again`.
     `lci cache clean --tools` would remove it, but nothing tells the user that the action caused it.
- Actual lci (fixture `vm-nodefork2`, private tool caches, job `fork` then job `shim`):
  - Linux: `shim` step fails:
    `##[error]node is not installed or not on PATH (requested 22.23.5); lci could not get node 22.23.5 into the tool cache: ~/vm-tc/node/22.23.5/x64 exists but is not a complete lci install; remove it, then run again`
    (`shim.outcome` GitHub `success`, lci `failure`; `shim.version` GitHub `v22.23.5`, lci `node: command not found`).
  - Windows: `shim` step passes with the host node: `actions/setup-node: using the local node 24.16.0 at ...`,
    `##[notice]lci could not get node 22.23.5 into the tool cache: ... exists but is not a complete lci install`,
    `##[warning]requested node 22.23.5 (node-version), found 24.16.0`; run exit 0, gap `failure:version-mismatch`
    (`shim.version` GitHub `v22.23.5`, lci `v24.22.3`).
  - In `fork`, buildjet's log: `Acquiring 22.23.5 - x64 from https://github.com/actions/node-versions/...`,
    `Caching tool node 22.23.5 x64`, `destination ...\vm-tc\node\22.23.5\x64` (GitHub: `Found in cache`).
- Worse case, lci's own node for actions (fixture `vm-noderun`, GitHub green:
  https://github.com/sankalphs/lci-difftest/actions/runs/48098446389). lci 5b2d0a9 runs a `node20` action with
  `node/20.20.2/x64` from its tool cache (`buildjet/setup-node@v4: running with node 20.20.2 from the lci tool cache`);
  on main (#62 fix) it is node 24, same mechanism. `buildjet/setup-node` with `node-version: 20` then caches 20.20.2 over
  the node that runs it:
  - Windows: the step fails: `::error::File was unable to be removed Error: EPERM: operation not permitted, unlink
    '...\vm-tc\node\20.20.2\x64\node.exe'` (`fork20.outcome` GitHub `success`, lci `failure`; `fork20.major` 20 vs 24).
    `rmRF` deleted every other file first: lci's `node/20.20.2/x64` now holds only `node.exe` (no `.lci-complete`,
    no `node_modules`). In the next job every node20 action runs on the host node with
    `##[warning]action buildjet/setup-node@v4 declares node20, ran with node 24.16.0 at ...\node.exe (lci could not get
    node 20 into the tool cache: ...\node\20.20.2\x64 exists but is not a complete lci install; remove it, then run again)`
    (gap `failure:version-mismatch`, run exit 0).
  - Linux: the fork step passes (a running binary can be unlinked), but the dir is now the toolkit copy, and the next
    node action fails: `##[error]node is not installed or not on PATH; node actions run with the local node`
    (`later.outcome` GitHub `success`, lci `failure`). Every node action of every later run on the machine fails the
    same way until the user removes the directory.
- Minimal workflow (`fixtures/vm-nodefork2`, branch fx/vm-nodefork2, `.lci.yml` `remote_actions: true`):

```yaml
on: push
jobs:
  fork:
    runs-on: ubuntu-latest        # matrix ubuntu/windows in the fixture
    steps:
      - uses: buildjet/setup-node@v4   # fork of actions/setup-node v4 (node20, @actions/tool-cache)
        with: { node-version: 22 }
  shim:
    needs: fork
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-node@v4    # lci shim
        with: { node-version: 22.23.5 }
      - run: node --version            # GitHub v22.23.5
```

- Steps: lci tool cache holds lci's `node/22.23.5/x64` (any `actions/setup-node` 22 run made it), then
  `lci run --json`. With private caches (branch already published, do not re-publish): `python findings/vm_tool.py wipe`,
  `python findings/vm_tool.py seed`, `python findings/vm_tool.py local vm-nodefork2` (and `vm-noderun`).
- Expected (GitHub): both jobs pass, `node --version` = `v22.23.5`.
- Likely cause: `internal/toolcache/toolcache.go:154` `complete()` (only `.lci-complete`), `install.go:85-91` (no repair
  of a final dir that a toolkit action wrote); lci never writes `<arch>.complete` for its node/go entries. A fix could
  write `<arch>.complete` too (toolkit actions then find lci's node, as they find the preinstalled one on GitHub) and/or
  accept a toolkit-complete dir whose program runs.
- Duplicate check: none. Close: #45 (writes into the shared tool cache by steps), #499 (actions read the kept cache).
  ZI notes (findings/zi.md) predicted the overwrite (unconfirmed then). Searched sankalphs/lci and Sathvikar01/lci for
  "lci-complete", "x64.complete", "tool cache", "setup-node fork": no match.

## 2. Parallel legs share one RUNNER_TOOL_CACHE: two legs that install the same tool through `tc.cacheDir` on a cold cache delete each other's install (the later leg's `rmRF` removes the tool the earlier leg is running)

- OS: Linux reproduced in 1 of 1 runs; Windows 0 of 1 (same code path, timing). lci 5b2d0a9, `--parallel 2`.
  Severity: medium (flaky red in matrix jobs with any toolkit setup action on a cold or new-version cache; also two lci
  processes at once, e.g. two repositories, share the cache). On GitHub each job has its own VM.
- GitHub run (all 4 legs green, `bad=0`): https://github.com/sankalphs/lci-difftest/actions/runs/48099975374
- Actual lci (WSL, private empty tool cache, `--parallel 2 --no-cache`): both legs log
  `no cached version found. downloading zig zig-linux-x86_64-0.13.0` and `zig installed at ~/vm-tc/zig/0.13.0/x64`.
  Leg a (installed first) then sees its zig vanish while leg b caches: `bad` GitHub `0`, lci `26` (of 40 one-second
  checks), `zig version` at the end: `~/vm-tc/zig/0.13.0/x64/zig: No such file or directory`, step `use` fails with
  exit 127. Leg b passes. Windows: both legs downloaded too (`no cached version found`), but both passed in this run.
- Cause: `@actions/tool-cache` `cacheDir` = `rmRF(<tool>/<ver>/<arch>)`, `rmRF(<arch>.complete)`, `mkdirP`, copy, write
  marker; not atomic. lci makes `RUNNER_TOOL_CACHE` one kept directory for all legs, runs and repositories (ADR 0030,
  0073) and runs legs in parallel; ADR 0073 makes lci's own installs atomic (temp dir + rename, one lock per dir) but
  nothing covers installs by actions. On Windows the later leg's `rmRF` can instead fail on the running exe (`EPERM`,
  as in finding 1).
- Minimal workflow (`fixtures/vm-race`, branch fx/vm-race, `.lci.yml` `remote_actions: true`; run with
  `--parallel 2`, the harness default `--parallel 1` hides it because the second leg then finds the cached zig):

```yaml
on: push
jobs:
  race:
    strategy:
      matrix: { os: [ubuntu-latest, windows-latest], n: [a, b] }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: |
          echo "ZIG_GLOBAL_CACHE_DIR=$RUNNER_TEMP/zig-global" >> "$GITHUB_ENV"
          if [ "${{ matrix.n }}" = b ]; then sleep 3; fi
      - uses: goto-bus-stop/setup-zig@v2
        with: { version: 0.13.0, cache: false }
      - run: |   # 40 checks, 1 s apart: zig version runs and lib/std/std.zig exists
          d=$(dirname "$(command -v zig)"); bad=0
          for i in $(seq 1 40); do zig version >/dev/null 2>&1 && [ -f "$d/lib/std/std.zig" ] || bad=$((bad+1)); sleep 1; done
          echo "DIFF::bad=$bad"
      - run: zig env >/dev/null
```

- Steps: empty tool cache (or a zig version not yet cached), `lci run --json --no-cache --parallel 2`
  (private cache: `python findings/vm_tool.py wipe`, `seed`, then
  `VM_ARGS='["--parallel","2"]' python findings/vm_tool.py local vm-race`; branch already published).
- Expected (GitHub): every leg green, `bad=0`.
- Likely cause: design of the shared kept tool cache (ADR 0030 `RUNNER_TOOL_CACHE ... is kept`, ADR 0073); no per-leg
  view or lock for action-made entries. Possible fixes: serialize legs that run the same remote setup action on a
  cold entry, or give each leg a writable overlay of the tool cache.
- Duplicate check: none ("tool cache parallel", "tool cache race", "cacheDir", "RUNNER_TOOL_CACHE concurrent" on
  sankalphs/lci; "tool cache", "complete marker" on Sathvikar01/lci: Sathvikar01/lci#507 is lci's own python install
  lock, not actions). Close: #45, #499 (same shared cache, sequential effects).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vm-zig https://github.com/sankalphs/lci-difftest/actions/runs/48095130832 (shared cache, warm zig 0.13.0) | zon `use-tool-cache` default (ZI design); ml1 `zig test` LLVM out of memory (host memory, environment) | zon `use-tool-cache` default (ZI design); rest MATCH |
| vm-lua https://github.com/sankalphs/lci-difftest/actions/runs/48095139602 (Linux job only) | MATCH (lua job os-mismatch skip) | MATCH |
| vm-nodefork (first try, fixture bug: `ls` under pipefail) https://github.com/sankalphs/lci-difftest/actions/runs/48097143108 | n/a | n/a |
| vm-nodefork2 https://github.com/sankalphs/lci-difftest/actions/runs/48097666397 (private caches) | finding 1 (shim on host node 24, gap) | finding 1 (shim fails) |
| vm-noderun https://github.com/sankalphs/lci-difftest/actions/runs/48098446389 (private caches) | finding 1 (fork EPERM on its own node.exe, later on host node) | finding 1 (later node action fails) |
| vm-race https://github.com/sankalphs/lci-difftest/actions/runs/48099975374 (private caches, `--parallel 2`) | MATCH (both legs downloaded; no overlap hit) | finding 2 (leg a: `bad=26`, zig gone, exit 127) |
| vm-jlarch https://github.com/sankalphs/lci-difftest/actions/runs/48099124618 (private caches, Windows jobs) | `second.bindir_set` (empty marked entry reused; comment candidate #499), `julia_on_path` (GitHub preinstalled julia, env) | plain only, MATCH |
| vm-jl https://github.com/sankalphs/lci-difftest/actions/runs/48103313532 (private caches, julia 1.11.7 seeded) | MATCH when run alone (rerun 2026-12-08 ~22:40). Two earlier Windows legs, which overlapped other lci runs after session restarts, failed `Pkg` precompile in `save` (no `registries`/`logs`); not reproduced alone | MATCH (clean rerun of the leg) |

## Comment candidates

- **#499** (shared tool cache read by actions): `julia-actions/setup-julia@v2` writes `<arch>.complete` before it
  downloads (`tc.cacheDir(emptyDir, 'julia', version, arch)`, then `installJulia` into it). A failed or interrupted
  install (network error, timeout, cancel, unknown arch) leaves an empty "complete" entry in lci's kept tool cache;
  later jobs and runs take the `tc.find` hit (`julia-bindir` set to an empty dir) instead of a fresh install. Repro
  `fixtures/vm-jlarch` (Windows `arch: aarch64`, no such build: run https://github.com/sankalphs/lci-difftest/actions/runs/48099124618,
  `second.bindir_set` GitHub `no`, lci `yes`). The step still fails here, so impact is low; a network blip on a real
  version would break that version on the machine until the dir is deleted by hand.
- **#45** (third-party entries in the shared tool cache): `lci tools list`, `lci cache info` and `lci cache clean --tools`
  only know `go`, `node`, `python` (`toolcache.OwnedDirs`, `CountAll`). Entries that actions write into the default
  `RUNNER_TOOL_CACHE` (julia ~0.5-1 GB, zig, deno, jq, lua, ...) are not listed, not counted and never cleaned; only
  `lci uninstall --purge` removes them (default root). The user has no lci command to find or repair a broken entry
  (finding 1, the #499 comment above).

## Notes

- **Do not harness-run `vm-nodefork2` or `vm-noderun` (`difftest.py all`) on the shared tool caches.** They replace lci's
  shared `node/22.23.5` and `node/20.20.2` (Windows: delete all but `node.exe` of the running node 20) on both hosts;
  on WSL every later node action then fails for every child. Run them only with `findings/vm_tool.py` (private caches).
  Plain harness runs of the others write into the shared cache too: `vm-lua` (WSL `lua/luajit-2.1`), `vm-jl` (`jq/`
  on both hosts), `vm-jlarch` (empty `julia/1.11.7/aarch64` + `aarch64.complete`, Windows), `vm-race` (zig 0.13.0 is
  already there: no effect). Delete them after.
- Open (finding 1, Windows): the shim fallback took `C:
vm4w
odejs
ode.exe` (24.16.0), but the next bash step ran
  `C:\Program Files
odejs
ode` (24.22.3); the host has both. lci's `LookPath` and Git bash pick different nodes from
  the same PATH (not triaged).
- Not tested: zig `latest`/`master`/`mirror`/`use-cache` inputs; julia `lts`/`1`/`'1.10'`/`show-versioninfo` (each
  alias downloads a new julia patch; budget); `julia-actions/cache@v3` (node24 toolkit cache = #161).
- Findings 1 and 2 have one root: lci's kept, shared `RUNNER_TOOL_CACHE` is also lci's own install store. Finding 1 is
  the layout/marker clash (no `<arch>.complete` on lci entries; toolkit `cacheDir` replaces them); finding 2 is the
  missing isolation between parallel legs.
- On lci 5b2d0a9 a `node20` action runs on node 20 from the tool cache (`running with node 20.20.2 from the lci tool
  cache`); on main (#62 fix, `runnerNode = 24`) it is node 24, so the finding 1 runtime case moves to `node-version: 24`.
- The newest node in actions/node-versions (20.20.2, 22.23.5, 24.23.0 on 2026-12-08) equals what lci downloads, so a
  machine that ran both lci's setup-node and a toolkit node action hits finding 1 by default.
- Harness: GitHub step lists sometimes come back with `None` statuses (vm-zig gbs2/ml1, vm-jlarch first), giving
  "steps differ" lines with no real difference.
- Session restarts left an orphan `vm_tool.py local vm-jl` running; it ran a second lci in the same WSL work dir as my
  rerun (two runs `...ee62`/`...9972`, missing step logs in one). I killed it and reran the Linux leg alone.
- `findings/vm_tool.py`: publish/gh/compare from the harness, lci legs on private tool caches (`seed`, `run`, `local`,
  `wipe`; `VM_ARGS='["--parallel","2"]'` replaces `lci_args`).
- Downloads (host): about 0.6 GB in total (zig 4 x 47-74 MB for the race, node archives from actions/node-versions and
  nodejs.org ~10 x 30 MB, luajit git clone, julia versions.json, General registry).

## Checked and matching

- `goto-bus-stop/setup-zig@v2` and `mlugg/setup-zig@v1` (0.13.0): version, exe path relative to `RUNNER_TOOL_CACHE`
  (`zig/0.13.0/x64` + `x64.complete`, 0 bytes), one PATH entry, `ZIG_GLOBAL_CACHE_DIR` kept under `RUNNER_TEMP`,
  `ZIG_LOCAL_CACHE_DIR` set, `zig test` pass and planted failure (exit 1), red job.
- `mlugg/setup-zig@v2` without `version` reads `minimum_zig_version` from `build.zig.zon` (0.13.0) on both.
- `leafo/gh-actions-lua@v11` (`luajit-2.1`, built with gcc) + `leafo/gh-actions-luarocks@v5`: `.lua` dir, exe paths,
  `lua/luajit-2.1/x64` + `x64.complete` written (the version is no semver, so `tc.find` never hits it: rebuilt every run on
  GitHub and lci alike), `LUA_PATH`/`LUA_CPATH` `;;` prefix, `luarocks install`, planted script failure (exit 3).
- `julia-actions/cache@v2` (composite: jq install, `toJSON(matrix)` in step env, actions/cache shim at a SHA ref,
  multi-line `cache-paths` output, `;`/`=` in keys): `cache-hit` (`''` on a miss, `true` in the next job), key text
  (incl. default `cache-name` with `github.workflow`/`github.job`), path list, save in post and restore in the next job
  (marker file and registries), no save after a failed job (post `success()`), `redcheck` miss.
- `julia-actions/setup-julia@v2` unknown arch: fails on both, empty `aarch64` + `aarch64.complete` on both.
- buildjet/setup-node outputs and node major, when lci's entries are not touched (Windows `later` with 24).

## Ruled out

- vm-zig ml1 Windows `LLVM ERROR: out of memory` in `zig test` (exit 127): host memory pressure.
- `use-tool-cache` default of mlugg/setup-zig v2 (exe in the tool cache on lci only): ZI, design.
- `@actions/cache` users get no cache service (#161): setup-zig/goto-bus-stop/leafo warnings, nothing new.
- Warm-cache path of `tc.find` (second run takes the cached zig/julia): #45/#499 family; actions checked here
  (setup-julia, goto-bus-stop, gh-actions-lua; mlugg not read) resolve a range to an exact version before `tc.find`, so a warm
  cache never gives an older version than GitHub.
- vm-jl Windows depot diff: `Pkg` precompile failure only in two legs that overlapped other runs; MATCH alone (see table).
- jq installed into the tool cache by `dcarbone/install-jq-action` on lci only: hosts have no jq (environment).

## Left behind

- Fixture branches fx/vm-zig, fx/vm-lua, fx/vm-nodefork, fx/vm-nodefork2, fx/vm-noderun, fx/vm-race, fx/vm-jlarch, fx/vm-jl
  on sankalphs/lci-difftest; fixture dirs `fixtures/vm-*`, `findings/vm.md`, `findings/vm_tool.py`,
  `findings/out_vm_1..7.log` (uncommitted, for the orchestrator).
- Tool caches: none (shared caches equal the before snapshots; my WSL `lua/luajit-2.1` (2.5 MB) removed; private caches
  `%TEMP%m-tc` (1.6 GB) and `~/vm-tc` (1.9 GB) deleted).
- GitHub caches: none (10 deleted, 354.8 MiB: 8 on fx/vm-zig, 2 on fx/vm-jl).
- lci action cache (kept, reusable; new from this task), Windows / WSL sizes: `goto-bus-stop/setup-zig@abea47f`
  2.5 / 2.6 MB, `mlugg/setup-zig@53fc45b` (v1) 115 MB / (WSL dir 184 MB incl. an older v2 ref not mine),
  `buildjet/setup-node@6131e76` 4.6 / 4.8 MB, `julia-actions/cache@d10a6fd` 50 / 84 KB,
  `dcarbone/install-jq-action@f0e10f4` 80 / 96 KB, `pyTooling/Actions@42e17fa` 1.4 / 1.5 MB; WSL only
  `leafo/gh-actions-lua@8aace34` 31 MB, `leafo/gh-actions-luarocks@4c082a5` 1.1 MB.
- Work dirs, %TEMP% scratch, WSL dirs: deleted. No files in `~` (`.julia`, `.luarocks`, `.cache/zig` absent on both).
