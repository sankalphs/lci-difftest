# VZ findings: npm ci reuse (ADR 0071) and npm ci snapshots (ADR 0100)

lci 0.0.0-dev+5b2d0a9 (Windows host and WSL Ubuntu-26.04). Complete: 7 findings, 8 fixtures.

Tool: `python findings/vz_tool.py all <fixture>`. difftest.py/local.py clone fresh and pass
`--no-cache`, so they never reuse an install. vz_tool.py keeps one clone, pushes each commit of the
fixture (base + `_v2`, `_v3` overlays) to `fx/<fixture>` (one GitHub run per commit), runs
`lci run --json --os-policy strict --parallel 1 [vz.json lci_args]` once per commit in the same clone,
then one control run with `--no-cache`. Reports: `out/<fixture>/vz-report.md`.

## 1. reuse: [npm-ci] skips npm ci when only an input of a dependency install script changed (env, a repo file); its output in RUNNER_TEMP is missing (false red/green)

```yaml
# .lci.yml: reuse: [npm-ci]; package.json dependency vz-hook = codeload tarball with a postinstall
env: {npm_config_cache: .npmcache, VZ_GENV: g1}        # commit 2: g2
steps:
  - uses: actions/checkout@v4
  - uses: actions/setup-node@v4
    with: {node-version: 22}
  - run: npm ci
    env: {VZ_FLAG: f1}                                 # commit 2: f2 (and vz-input.txt in-1 -> in-2)
  - shell: bash
    run: |
      echo "DIFF::flag=$(cat node_modules/vz-hook/flag.txt)"
      echo "DIFF::tmp=$(cat "$RUNNER_TEMP/vz-post.txt" 2>/dev/null || echo missing)"
```

- OS: both. Mode: shared tree, `.lci.yml` `reuse: [npm-ci]` (ADR 0071). Severity: high (for example a
  generated client: some `@prisma/client` versions run `prisma generate` in postinstall, which reads
  `prisma/schema.prisma`; electron/puppeteer/cypress install scripts read `*_SKIP_*DOWNLOAD` env).
- GitHub (oracle, a fresh `npm ci` each run): commit 1 https://github.com/sankalphs/lci-difftest/actions/runs/48205393997,
  commit 2 https://github.com/sankalphs/lci-difftest/actions/runs/48205453088 (both legs success).
- Fixture `fixtures/vz-hk` (branch fx/vz-hk). The dependency `vz-hook` is a remote tarball
  (codeload of branch fx/vz-hookdep, `hasInstallScript: true`). Its postinstall writes the env values
  `VZ_FLAG` (step `env:`) and `VZ_GENV` (workflow `env:`) and the content of the tracked file
  `vz-input.txt` into `node_modules/vz-hook/`, and writes `$RUNNER_TEMP/vz-post.txt` and
  `$INIT_CWD/vz-generated.txt`. Commit 2 changes `VZ_FLAG` f1→f2, `VZ_GENV` g1→g2 and
  `vz-input.txt` in-1→in-2. No manifest, lockfile, npmrc or `npm_config_*` value changes.
- Actual (lci run per commit in one clone, `--parallel 1`): run 2 logs `lci: npm ci did not run;
  node_modules in . is the result of an npm ci with the same inputs (reuse: npm-ci, ADR 0071)`.

  | marker | GitHub c2 | lci c2 (reused) | lci c2 `--no-cache` |
  |---|---|---|---|
  | flag | `f2 g2` | `f1 g1` | `f2 g2` |
  | input | `in-2` | `in-1` | `in-2` |
  | tmp (`$RUNNER_TEMP/vz-post.txt`) | `tmp-f2` | `missing` | `tmp-f2` |
  | gen (`vz-generated.txt`) | `gen-f2` | `gen-f1` (stale file of run 1) | `gen-f2` |
  | step `planted check of generated file` | success | failure | success |

  Same on Windows and Linux.
- Repro: `python findings/vz_tool.py all vz-hk` (or by hand: clone fx/vz-hk at commit 1, `lci run`,
  check out commit 2, `lci run` again).
- Cause: `internal/runner/reuse.go` `npmCI` (key) and `step.go` (reuse gate after `processEnv`, line ~311 at 5b2d0a9): the key holds manifests,
  npmrc files, `NODE_ENV`/`NODE_OPTIONS`/`npm_config_*`, node and npm. Only lifecycle scripts of
  `package.json` files in the repo turn reuse off (`lifecycleScript`); a dependency with
  `hasInstallScript` in the lockfile does not. ADR 0071 itself says install scripts "can read any
  file". ADR 0100 added an `env:` hash for such packages (Sathvikar01/lci#679, fixed for snapshots
  only); the shared-tree path has no such check, and neither path covers files outside `env:`.
- Duplicates: Sathvikar01/lci#679 (closed; snapshots only, env only). No open issue.

## 2. --isolate npm-ci-snapshot restores a dependency install script's output after a repo file it read changed; files it wrote outside node_modules are missing (false red)

- OS: both. Mode: `--isolate`, `.lci.yml` `reuse: [npm-ci-snapshot]` (ADR 0100). Severity: high (same
  class as finding 1, e.g. a `prisma generate` postinstall that reads the schema; generated files
  in the project or `$RUNNER_TEMP` are gone).
- GitHub: commit 1 https://github.com/sankalphs/lci-difftest/actions/runs/48205688176, commit 2
  https://github.com/sankalphs/lci-difftest/actions/runs/48205740523, commit 3
  https://github.com/sankalphs/lci-difftest/actions/runs/48205793223 (all success, both legs).
- Fixture `fixtures/vz-hksnap` (same dependency as finding 1). Commit 2 changes only the tracked file
  `vz-input.txt` (in-1→in-2) that the dependency postinstall reads. Commit 3 changes a value that a
  step writes to `$GITHUB_ENV` (the env hash of ADR 0100 sees it: lci runs npm ci, MATCH).
- Actual, run 2: `lci: npm ci did not run; node_modules in . is a copy of the npm ci snapshot
  981bdf3a2893 (12 files, 0.0 MB, 0.0 s; reuse: npm-ci-snapshot, ADR 0100)`.

  | marker | GitHub c2 | lci c2 (snapshot) |
  |---|---|---|
  | input (postinstall read `vz-input.txt`) | `in-2` | `in-1` |
  | gen (`$INIT_CWD/vz-generated.txt`, git-ignored) | `gen-f1` | `missing` |
  | tmp (`$RUNNER_TEMP/vz-post.txt`) | `tmp-f1` | `missing` |
  | step `planted check of generated file` | success | failure |

  Windows and Linux the same. The control run (`--isolate --no-cache`) matches GitHub.
  Exec bits (`run.sh`) and `.bin` symlinks on Linux restore correctly (match).
- Repro: `python findings/vz_tool.py all vz-hksnap`.
- Also within ONE run: fixture `fixtures/vz-par` (3 jobs, each `npm ci` of the same project,
  `--isolate --parallel 2`, tiny fixture, both OS). GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48206568830
  (all `tmp=tmp-none`, `gen=gen-none`). lci run 1: j1 installs and saves the snapshot (MATCH); j2 waits
  for it, j2 and j3 copy it and have `tmp=missing`, `gen=missing`. Run 2 (new commit): all 3 jobs copy
  it, all 3 miss both files. File counts (12), `npm ls` (0) and `.bin` match; no copy errors or hangs.
- Cause: `internal/runner/snapshot.go` `publish`/`restore` and `reuse.go` `npmCI`: for a package
  with `hasInstallScript`, the snapshot records only the step env hash (`envSum`, Sathvikar01/lci#679) and the
  workspace-path scan (`holdsPath`). Repo files that the script reads are not in the key, and files
  that it writes outside `node_modules` are not saved or restored. ADR 0100 lists only "a package
  that writes its path elsewhere" as undetected.
- Duplicates: Sathvikar01/lci#679 (env only, closed). Could be one issue with finding 1 (both reuse paths).

## 3. --isolate reuse: [npm-ci] restores only the root node_modules: a workspace's nested node_modules stays parked, so the workspace loads the wrong version

- OS: both. Mode: `--isolate`, `.lci.yml` `reuse: [npm-ci]` (ADR 0071 + ADR 0079). Severity: high
  (monorepos where two workspaces need different versions of one package are common; tests then run
  against the hoisted version, `npm ls` fails).
- GitHub: commit 1 https://github.com/sankalphs/lci-difftest/actions/runs/48205938293, commit 2
  https://github.com/sankalphs/lci-difftest/actions/runs/48205989909 (success both legs).
- Fixture `fixtures/vz-nest`: workspace root `nest/` depends on `x` = `file:./libs/x1` (1.0.0);
  workspace `packages/a` depends on `x` = `file:../../libs/x2` (2.0.0), so npm installs
  `nest/packages/a/node_modules/x`. Only local links, no registry. Commit 2 changes a comment in
  `packages/a/index.js`.
- Actual, run 2 (`lci run --isolate`, new commit): `lci: npm ci did not run; node_modules in nest
  is the result of an npm ci with the same inputs`. Then:

  | marker | GitHub c2 | lci c2 (reused) | lci c2 `--no-cache` |
  |---|---|---|---|
  | nest_a (`node packages/a/index.js`) | `x@2.0.0` | `x@1.0.0` | `x@2.0.0` |
  | nested_dir (`ls packages/a/node_modules`) | `x` | empty | `x` |
  | `npm ls` | exit 0 | non-zero: the `bash -e` step `check` fails there, `nest_ls` not printed | exit 0 |

- Repro: `python findings/vz_tool.py all vz-nest`.
- Cause: `internal/shims/fresh.go` `parkNodeModules` moves EVERY ignored `node_modules` of the slot
  (also `nest/packages/a/node_modules`) to `Keep/nm/<NodeModulesKey(dir)>`, but
  `internal/runner/reuse.go` `unpark` moves back only `<project>/node_modules`. `current()` checks
  only the files of the root `node_modules` (the marker lists no nested folders), so the step is
  reused with the nested folder missing. Without `--isolate` the shared tree keeps the nested folder
  (expected no diff; not run).
- Duplicates: none found (searched `node_modules`, `npm ci`, `isolate workspace`).

## 4. reuse: [npm-ci]: npm ci in a workspace folder installs only that workspace, but has the key of the root npm ci; a later root npm ci is reused with packages missing (false red)

```yaml
# .lci.yml: reuse: [npm-ci]; ws/package.json workspaces [packages/*], dependency x = file:./libs/x
- run: npm ci
  working-directory: ws/packages/a
- run: npm ci
  working-directory: ws
- run: node -p "require('x')"        # GitHub x@1.0.0; lci: Cannot find module 'x'
  working-directory: ws
```

- OS: both (see table). Mode: shared tree, `reuse: [npm-ci]`. One run is enough. Severity: medium-high
  (CI files often run `npm ci` in a package folder with `working-directory`).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48206313284 (vz-keys2) and 48206122461 (vz-keys,
  same steps): `ws_x=x@1.0.0`, `ws_ls=0` on both legs.
- Fixture `fixtures/vz-keys2`, job `keys`, steps `ws member ci` (`working-directory: ws/packages/a`,
  `npm ci`) then `ws root ci` (`working-directory: ws`, `npm ci`). npm (10 on GitHub, 12 on the
  host) run in a workspace folder sets the workspace filter: it installs only `a` and its dependency
  `y` (checked by hand: `node_modules` = `a`, `y`, `.package-lock.json`).
- Actual: `ws root ci` logs `lci: npm ci did not run; node_modules in ws is the result of an npm ci
  with the same inputs`; `ws check`: `ws_x=missing`, `ws_ls=1` (GitHub `x@1.0.0`, `0`).
- Cause: `internal/runner/reuse.go` `npmCI`: the key holds `command` (`npm ci` + flags) and `dir`
  = `npmProject(dir)`, the workspace root for both steps. The step directory, which npm uses to
  select the workspace (implicit `--workspace`), is not in the key. `current()` then accepts the
  subset tree (the marker's tree hash is of the subset install).
- Duplicates: none. Sathvikar01/lci#709 (closed) fixed the project folder (root); that fix likely
  made the two keys equal.

## 5. reuse: [npm-ci]: a git-ignored package.json is not in the key: a changed root script or dependency is not seen (postinstall not run; an out-of-sync npm ci passes, false green)

```yaml
# ign/.gitignore: /package.json ; package.ci.json + package-lock.json tracked
- run: cp package.ci.json package.json && npm ci   # (two steps in the fixture; the npm ci step alone is reused)
- run: cp package.post.json package.json           # adds "postinstall"
- run: npm ci                                       # GitHub runs postinstall; lci reuses
```

- OS: both. Mode: shared tree, `reuse: [npm-ci]` (`--isolate` not tested). One run.
  Severity: medium (a generated/ignored `package.json` is rare; same class as the fixed
  Sathvikar01/lci#926 lockfile and Sathvikar01/lci#677 npmrc cases).
- GitHub: same runs as finding 4: `ign_post=ran`, `ign2_outcome=failure` (npm ci: package.json and
  package-lock.json are not in sync).
- Fixture `fixtures/vz-keys2`: `ign/` and `ign2/` ignore `/package.json` (`.gitignore`); a step copies
  `package.ci.json` to `package.json`, `npm ci` runs; a step then copies `package.post.json` (adds a
  root `postinstall`) or `package.dep.json` (adds a dependency missing from the lockfile), and
  `npm ci` runs again.
- Actual: both second `npm ci` steps are reused: `ign_post=missing` (postinstall never ran) and
  `ign2_outcome=success` (GitHub: failure).
- Cause: `reuse.go` `npmManifests` lists only files git tracks or does not ignore
  (`ls-files -c -o --exclude-standard`); `npmCI` reads the lock files of the project also when
  ignored (Sathvikar01/lci#926) and the project `.npmrc` (Sathvikar01/lci#677), but not the project `package.json`.
  ADR 0071 states the key holds "the content of every `package.json`, `package-lock.json`,
  `npm-shrinkwrap.json` and `.npmrc` that git tracks or does not ignore", so this is the documented key;
  but the two ignored-file precedents (npmrc, lockfile) were accepted as bugs and added to the key. Its root
  lifecycle scripts are then not checked either (`lifecycleScript`).
- Duplicates: Sathvikar01/lci#926, Sathvikar01/lci#677 (siblings, closed). None for package.json.

## 6. reuse: [npm-ci]: ${VAR} in .npmrc is read with the file text only: npm ci with another value of VAR is reused (omit=${VZ_OMIT}: devDependencies stay missing)

```yaml
# rc/.npmrc: omit=${VZ_OMIT}
- run: npm ci
  env: {VZ_OMIT: dev}
- run: npm ci                                       # GitHub installs devDependency d; lci reuses
  env: {VZ_OMIT: optional}
```

- OS: both. Mode: shared tree. One run. Severity: low-medium (env expansion in `.npmrc` is a
  documented npm feature; mostly used for tokens, sometimes for `omit`, `registry`, `include`).
- GitHub: as finding 4: `rc_d=d@1.0.0`.
- Fixture `fixtures/vz-keys2` `rc/`: `.npmrc` is `omit=${VZ_OMIT}`. Step 1 `npm ci` with
  `VZ_OMIT: dev`, step 2 `npm ci` with `VZ_OMIT: optional`.
- Actual: step 2 reused, `rc_d=missing`. Control (`npm ci --omit=dev` then `npm ci`): match.
- Cause: `reuse.go` `npmCI` puts the npmrc text (`userconfig`, `globalconfig`, `projectconfig`) in
  the key but only `NODE_ENV`, `NODE_OPTIONS` and `npm_config_*` of the env; npm expands `${VAR}`
  of any variable in npmrc values.
- Duplicates: none.

## 7. (low) reuse: [npm-ci]: the shell is not in the key: `npm ci` with `shell: python` is reused and passes (GitHub: SyntaxError, failure)

```yaml
- run: npm ci
- run: npm ci
  shell: python                                     # GitHub: SyntaxError; lci: reused, success
```

- OS: both. Mode: shared tree. One run. Severity: low (a wrong shell for `npm ci` is a typo, but
  the run is green only in lci).
- GitHub: as finding 4: `sh_py=failure` (step outcome of `shell: python` + `run: npm ci`).
- Fixture `fixtures/vz-keys2` `sh/`: `npm ci` (bash), then the same in a step with `shell: python`
  and `continue-on-error: true`.
- Actual: the python step is reused, `sh_py=success`.
- Cause: `internal/runner/step.go` (reuse gate before the shell is resolved) and `reuse.go`
  `npmCIRE`: any `run:` body that is `npm ci` matches, whatever the shell (`python`, `node {0}`,
  a custom shell).
- Duplicates: none.

## Fixtures

| fixture | what | windows | linux |
|---|---|---|---|
| vz-hookdep | the dependency package (branch fx/vz-hookdep, no workflow; codeload tarball of c22f842) | - | - |
| vz-hk | shared tree, reuse npm-ci, 2 commits | c1 MATCH, c2 DIFF (finding 1), control MATCH | same |
| vz-hksnap | --isolate, npm-ci-snapshot, 3 commits | c1 MATCH, c2 DIFF (finding 2), c3 MATCH (GITHUB_ENV change), control MATCH | same |
| vz-par | --isolate --parallel 2, npm-ci-snapshot, 3 jobs, 2 commits | c1 j1 MATCH, j2/j3 DIFF (finding 2); c2 all DIFF (finding 2) | same |
| vz-nest | --isolate, npm-ci, workspace with nested node_modules, 2 commits | c1 MATCH, c2 DIFF (finding 3), control MATCH | same |
| vz-keys (branch only; folder removed) | first version of vz-keys2 (the ws check failed under bash -e and hid later cases) | ws DIFF (finding 4) | ws DIFF (finding 4) |
| vz-keys2 | shared tree, npm-ci, one run, 5 cases | DIFF (finding 4, finding 5, finding 5, finding 6, finding 7), control MATCH | same |
| vz-sane | shared tree, npm-ci, 6 commits (linked file, node 20, NODE_ENV, --ignore-scripts, shrinkwrap) | all MATCH (c2 reused correctly), control MATCH | same |

## Comment candidates
- No sankalphs/lci issue covers npm ci reuse or snapshots (searched `npm ci`, `node_modules`,
  `snapshot`, `reuse`, `install script`, `postinstall`). Related closed fork issues:
  Sathvikar01/lci#679 (snapshot env, base of findings 1 and 2), Sathvikar01/lci#709 (project folder, likely makes finding 4's
  keys equal), Sathvikar01/lci#926 and Sathvikar01/lci#677 (ignored lockfile/npmrc, siblings of finding 5).
- Findings 1 and 2 can be one issue (both reuse paths; dependency install scripts).

## Notes
- Tool `findings/vz_tool.py` (see top). The stock harness passes `--no-cache`, which turns reuse off,
  so a plain `difftest.py all` never tests this area.
- Every finding needs `.lci.yml` `reuse:` (opt-in). Default runs are not affected.
- The dependency for findings 1 and 2 is a remote tarball (`https://codeload.github.com/sankalphs/lci-difftest/tar.gz/c22f842...`)
  because npm 12 on the host refuses git and remote dependencies without `--allow-git`/`--allow-remote`
  and does not run dependency install scripts without approval; the workflows use setup-node 22
  (npm 10), which does both. The lockfile was written with `npm install --package-lock-only
  --allow-remote=all`.
- `npm_config_cache` is the relative `.npmcache` (git-ignored) in all fixtures: a `runner.temp` path
  is in the key (`npm_config_*`) and can change per run or slot (not checked), which would stop reuse.
- Local marker parse of the first runs trimmed trailing blanks (`nested_dir` `x ` vs `x`); tool
  artefact, fixed.

- Not tested: Windows long paths in the snapshot store, `npm ci -w <name>` (the flag is in the key),
  a file deleted in `node_modules` between runs (Sathvikar01/lci#706, fixed), finding 5 with
  `--isolate`, container jobs (reuse off by design), a lockfile git ignores (Sathvikar01/lci#926, fixed).
- Code at HEAD 19bae3c: `reuse.go`, `snapshot.go` and `copytree.go` are unchanged since 5b2d0a9, and
  `parkNodeModules`/`unpark` are the same, so findings 1 to 7 are expected on main too (not run).

## Checked and matching
- ADR 0100: a `$GITHUB_ENV` value that a dependency install script reads changes the env hash: lci
  runs npm ci and saves a new snapshot (vz-hksnap commit 3, both OS).
- ADR 0100 restore on Linux keeps exec bits of package files (`run.sh` mode 755) and the relative
  `.bin` symlinks (vz-hksnap).
- Control runs with `--no-cache` match GitHub in every fixture with a control run (vz-hk, vz-hksnap,
  vz-nest, vz-keys2, vz-sane; vz-par has none).
- First runs (no marker, empty store) match GitHub (vz-hk, vz-hksnap, vz-nest).
- Key inputs that work (fixture `vz-sane`, shared tree, `reuse: [npm-ci]`, 6 commits, both OS, all MATCH).
  GitHub runs 48207373066, 48207423612, 48207476826, 48207532719, 48207583905, 48207636865:
  - c2: a change in a file of a linked `file:` dependency (`lib/p`, no install script) is reused, and
    the step sees the new content (`p2`) through the link. Correct.
  - c3: `setup-node` 20 instead of 22: node path is in the key, npm ci runs.
  - c4: `NODE_ENV=production`: in the key, npm ci runs, devDependencies are omitted as on GitHub.
  - c5: `npm ci --ignore-scripts`: flags are in the key, npm ci runs.
  - c6: an added `npm-shrinkwrap.json`: in the key, npm ci runs.

## Ruled out
- Stock harness (`difftest.py`) results for this area: it passes `--no-cache`, so reuse never runs.
  All results here come from `findings/vz_tool.py` (no `--no-cache`, one clone across commits).
- vz-keys hid the later cases: a fixture error (`bash -e` stopped at the failed `npm ls`), not lci.
  vz-keys2 fixes it with `|| ec=$?`.
- Early marker diffs (`nested_dir` `x ` vs `x`): tool parse trimmed trailing blanks, not lci.
