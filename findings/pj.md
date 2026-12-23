# PJ: false greens from reuse on main (leg cache, task cache, npm-ci reuse, --failed/--rerun)

lci main e0abca6, Linux only (Ubuntu 24.04). Old build: 5b2d0a9. The harness runs with `--no-cache`, so it gives the oracle only (each
fixture is MATCH there); the reuse side is `findings/pj_tool.py` + `findings/pj_cases.py` (`python3 findings/pj_tool.py list`):
base tree, commit, `lci run`, mutation, `lci run`, `lci run --no-cache`. `STALE` = the reuse run and the oracle differ.
The published fixture is the mutated tree (`pj_tool.py export <case> <fixture>`).

## 1. (main only) `lci run --failed`: a failed matrix leg that has the same name as a passed leg is reported `success:cached` and never runs; `ok: true`, exit 0 (false green)

- OS: Linux (Windows not run). Severity: high. Fixture: `pj-min-failname`.

`lci run --failed` keeps the passed legs of a failed matrix job by leg **name**. When the job `name:` does not read every matrix key, two legs have one name, and the failed leg takes the entry of the passed one. Minimal workflow (fixture `pj-min-failname`):

```yaml
on: push
jobs:
  t:
    name: test ${{ matrix.os }}
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest]
        db: [sqlite, postgres]
    steps:
      - run: test ${{ matrix.db }} = sqlite   # the postgres leg fails
```

Steps: `lci run --json` (leg `postgres` fails, exit 1), then `lci run --failed --json` with no change (also `--rerun last --failed`).

**Expected (GitHub):** "Re-run failed jobs" runs the failed leg again and it fails again: https://github.com/sankalphs/lci-difftest/actions/runs/51245698458 (attempt 1 and attempt 2: `test ubuntu-latest` failure + `test ubuntu-latest` success, run `failure`). The same for a reusable workflow call with `name: deploy ${{ matrix.env }}` and a second matrix key (`call.yml`): https://github.com/sankalphs/lci-difftest/actions/runs/51245698629 (attempts 1 and 2 `failure`).

**Actual (lci):**

| run | exit | ok | ci.yml/t legs | call.yml/c/t legs |
|---|---|---|---|---|
| `lci run` | 1 | false | success, failure | success, failure |
| `lci run --failed` | **0** | **true** | success:cached, **success:cached** | success:cached, **success:cached** |
| `lci run --no-cache` | 1 | false | success, failure | success, failure |

No step runs in the second run (`steps_run: 0`), and the next `lci run --failed` says `usage.no_failed_jobs`. `lci status` still refuses the commit, because its guard reads the last full run; an agent or a script that loops on `lci run --failed` until exit 0 (the use of ADR 0097) sees a green run.

A static `name: unit tests` is not affected (lci adds the matrix values, as GitHub does). The leg cache itself is not affected (its key has the leg index).

**Likely cause:** `internal/cli/cmd_run.go:keptLegs` writes `out[j.Key][l.Name]` and `internal/runner/runner.go:schedule` reads `KeepLegs[jb.jr.Key][l.Name]`. The leg index (the kept legs are used only at the same commit and tree, #737) or the index plus the matrix values names one leg. `rec.LegOutputs` already uses the index. Came with the fix of #417 (f73eeb3b).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest: base tree -> lci run -> mutation -> lci run -> lci run --no-cache
python3 findings/pj_tool.py min-failname
# or by hand
git clone -q -b fx/pj-min-failname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pj-min-failname
lci run --json --os-policy strict             # exit 1
lci run --failed --json --os-policy strict    # exit 0, ok: true
lci run --json --os-policy strict --no-cache  # exit 1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). (main only): lci 5b2d0a9 runs every leg of the failed job again and exits 1.

## 2. task_cache: a script that a `run` step names through `${{ env.X }}`, an env value with arguments, `$PWD/`, `${X:-default}`, `${{ runner.os }}`, a number/object/`fromJSON` matrix value or `-f<file>` is not a key file; a changed script reuses the pass (false green)

- OS: Linux (Windows not run). Severity: medium. Fixture: `pj-min-tcname`.

ADR 0103 puts "each repository file that a `run` step names as a word" in the key, and docs/agents.md says this holds "also as `$GITHUB_WORKSPACE/<path>`, `${{ github.workspace }}/<path>`, a `${{ matrix.NAME }}` value or a literal `env:` value". #667 fixed the first forms. These forms still give no key file and no guard turns the job off. Fixture `pj-min-tcname`, one job per form, each declared with `inputs: ["src/**"]`:

```yaml
# .lci.yml: task_cache: [{job: ci.yml/envexpr, inputs: ["src/**"]}, ...]
on: push
jobs:
  envexpr:                                   # a literal env: value, read as an expression
    runs-on: ubuntu-latest
    env: {SCRIPT: ci/envexpr.sh}
    steps:
      - uses: actions/checkout@v4
      - run: bash ${{ env.SCRIPT }}
```

| job | the step | changed file |
|---|---|---|
| `plain` (control) | `bash ci/plain.sh` | ci/plain.sh |
| `envexpr` | `bash ${{ env.SCRIPT }}`, `SCRIPT: ci/envexpr.sh` | ci/envexpr.sh |
| `envargs` | `$TEST_CMD`, `TEST_CMD: bash ci/envargs.sh` | ci/envargs.sh |
| `envdefault` | `bash "${SCRIPT:-ci/envdefault.sh}"` | ci/envdefault.sh |
| `pwd` | `bash "$PWD/ci/pwd.sh"` (also `$(pwd)/ci/...`) | ci/pwd.sh |
| `shard` | `bash ci/shard-${{ matrix.shard }}.sh`, `shard: [1]` | ci/shard-1.sh |
| `object` | `bash ${{ matrix.t.script }}`, `t: [{name: a, script: ci/object.sh}]` | ci/object.sh |
| `dynmatrix` | `bash ci/dyn-${{ matrix.x }}.sh`, `x: ${{ fromJSON('["a"]') }}` | ci/dyn-a.sh |
| `index` | `bash ${{ matrix['script'] }}` | ci/index.sh |
| `flag` | `make -s -fci/flag.mk` (the same for `pip install -rreq.txt`) | ci/flag.mk |
| `runneros` | `bash ci/os-${{ runner.os }}.sh` (also `ci/os-$RUNNER_OS.sh`) | ci/os-Linux.sh |
| `gitcmd` | `s=$($SUBJECT_CMD)`, `SUBJECT_CMD: git log -1 --format=%s` | the commit message |

`gitcmd` is the guard side of the same gap: the git command is in the env value, so the job is not `off: step 2 runs git`, and a commit-message check reuses the pass of another commit.

Mutation: commit 1 has good scripts (`echo v1`), commit 2 changes the scripts to `echo v2; exit 3` (the workflow, `.lci.yml` and `src/` do not change).

**Expected (GitHub):** all 12 jobs fail at commit 2: https://github.com/sankalphs/lci-difftest/actions/runs/51246664365.

**Actual (lci, second run at commit 2):** `plain` misses (`miss: 1 input file(s) changed: ci/plain.sh`) and fails. The other 11 jobs are `success` / `success:cached`, `task cache: ci.yml/envexpr: hit: reused the pass of run ... (2 input files unchanged)`. With `--no-cache` all 12 fail, as on GitHub.

**Likely cause:** `internal/cli/taskcache.go:runInputs`: `envValue` is used only for shell reads (`runEnvRE`), not for `${{ env.NAME }}`, and its value is one word (`bash ci/envargs.sh`), not split by `scriptWords`; an env value with an expression is dropped. `expandMatrix`/`matrixValues` give up on a value that is not a plain string (then `texts = [text]`, and the job stays on). `scriptWords` keeps `-` as a word rune, so `${SCRIPT:-ci/x.sh}` gives `-ci/x.sh` and `-fci/flag.mk` stays whole, and `repoFile` drops a word that starts with `-`; `$PWD/ci/x.sh` gives `PWD/ci/x.sh`. For `gitcmd`: `internal/runner/taskcache.go:taskOff` matches `taskCmdRE` on the script and the shell, not on the env values that the script reads. As a working directory with such an expression turns the job off (`unresolvedDir`), a script word with an expression that lci cannot expand could do the same.

Related: #667, #664, #668 (closed; other forms).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest: base tree -> lci run -> mutation -> lci run -> lci run --no-cache
python3 findings/pj_tool.py min-tcname
# or by hand
git clone -q -b fx/pj-min-tcname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pj-min-tcname
sed -i 's/v2"; exit 3/v1"/' ci/* && git commit -qam good
lci run --json --os-policy strict             # all pass, stored
git revert --no-edit HEAD                     # the scripts exit 3 again
lci run --json --os-policy strict             # only `plain` fails; the others are success:cached
lci run --json --os-policy strict --no-cache  # they fail (gitcmd: with a commit message that starts with "fixture")
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has the same result: not a regression.

## 3. task_cache: files that a setup-* or checkout step reads without `cache-dependency-path` are not key files (default lock file of `cache:`, `packageManager`, `pip-install: -r <file>`, `.gitmodules`); GitHub fails in that step, lci reuses the pass

- OS: Linux (Windows not run). Severity: medium. Fixture: `pj-min-tcsetup`.

#665 put the `cache-dependency-path` files in the task key. The other files that lci's own shims read, and fail on, are still not in it. Fixture `pj-min-tcsetup`, each job declared with `inputs: ["src/**"]`, `toolchains: local`:

```yaml
on: push
jobs:
  npm:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: {node-version: 22, cache: npm}
      - run: echo ran
```

| job | step | change in commit 2 | GitHub |
|---|---|---|---|
| `npm` | setup-node@v4 `cache: npm` | package-lock.json deleted | `Dependencies lock file is not found in ...` |
| `pip` | setup-python@v5 `cache: pip` | requirements.txt deleted | `No file in ... matched to [**/requirements.txt or **/pyproject.toml]` |
| `maven` | setup-java@v4 `cache: maven` (`gradle` too, lci only) | pom.xml deleted | `No file in ... matched to [**/pom.xml]` |
| `npmauto` | setup-node@v5, no `cache:` | `"packageManager": "npm@10.9.0"` added to package.json, no lock file | `Dependencies lock file is not found in ...` |
| `pipinst` | setup-python@v6 `pip-install: -r ci/tools.txt` | ci/tools.txt pins a version that does not exist | `Failed to install pip packages from "-r ci/tools.txt"` |
| `sub` (fixture `pj-min-tcsub`) | checkout@v4 `submodules: true` | `.gitmodules` broken | `fatal: bad config line 2 in file ...` |

**Expected (GitHub):** each job fails in the setup or checkout step at commit 2: https://github.com/sankalphs/lci-difftest/actions/runs/51247027426 and https://github.com/sankalphs/lci-difftest/actions/runs/51245715754.

**Actual (lci, second run at commit 2):** `ok: true`, exit 0, each job `success:cached` (`hit: reused the pass of run ... (2 input files unchanged)`). `--no-cache` fails in each job, as on GitHub.

This is not the "config file that a tool finds by itself" of the ADR 0103 contract: the shim (lci's own code) reads the file and decides that the step fails, as in #665. ADR 0103 says that the version file of each `setup-*` step is mandatory and names `cache-dependency-path` only.

**Likely cause:** `internal/cli/taskcache.go:setupInputs` reads `FileInput`, `DefaultFiles()` and `cache-dependency-path`. With `cache:` and no `cache-dependency-path` it could add the default patterns of the shim (`internal/shims/setup.go`: package-lock.json, npm-shrinkwrap.json, yarn.lock, pnpm-lock.yaml; `**/requirements.txt`, `**/pyproject.toml`; `**/pom.xml`, the gradle patterns), package.json for setup-node v5+, the `-r`/`-c` files of `pip-install`, and `.gitmodules` for a checkout with `submodules:`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest: base tree -> lci run -> mutation -> lci run -> lci run --no-cache
python3 findings/pj_tool.py min-tcsetup min-tcsub
# or by hand
git clone -q -b fx/pj-min-tcsetup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pj-min-tcsetup
echo iniconfig==2.0.0 | tee requirements.txt > ci/tools.txt; echo '<project/>' > pom.xml
sed -i 's/"packageManager": "npm@10.9.0", //' package.json; npm install --package-lock-only
git add -A && git commit -qm good
lci run --json --os-policy strict             # all pass, stored
git revert --no-edit HEAD
lci run --json --os-policy strict             # all success:cached
lci run --json --os-policy strict --no-cache  # all fail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 reuses the passes of `pj-min-tcsetup` too: not a regression. (`sub` passes there also with `--no-cache`: #584.)

## 4. task_cache: `job.workflow_sha` does not turn the task cache off (`github.workflow_sha` does); a later job gets the commit of an earlier run (false red)

- OS: Linux (Windows not run). Severity: low-medium. Fixture: `pj-min-tcjobsha`.

`job.workflow_sha` (#94) is the commit SHA for a job of the repository, as `github.workflow_sha` and `github.sha`. ADR 0103 turns the task cache off for a job that reads those two, but not for `job.workflow_sha` or the whole `job` context. Minimal workflow (fixture `pj-min-tcjobsha`):

```yaml
# .lci.yml: task_cache: [{job: ci.yml/rev, inputs: ["src/**"]}]
on: push
jobs:
  rev:
    runs-on: ubuntu-latest
    outputs:
      sha: ${{ job.workflow_sha }}
    steps:
      - uses: actions/checkout@v4
      - run: echo rev
  chk:
    needs: rev
    runs-on: ubuntu-latest
    steps:
      - run: test "${{ needs.rev.outputs.sha }}" = "$GITHUB_SHA"
```

**Expected (GitHub):** green at every commit: https://github.com/sankalphs/lci-difftest/actions/runs/51245723240.

**Actual (lci):** green at commit 1. After a commit that touches no input, `rev` is `success:cached` (`hit: reused the pass of run ... (2 input files unchanged)`) with the output of commit 1, so `chk` fails. `--no-cache` is green. The same for `${{ fromJSON(toJSON(job)).workflow_sha }}`.

The reverse is a stale green: a job that checks or prints the commit through `job.workflow_sha` keeps the pass of another commit.

**Likely cause:** `internal/runner/taskcache.go:taskExprRE` lists `github.(sha|...|workflow_sha|...)` only; `readsWholeGithub` checks the `github` context only. Add `job.workflow_sha`, `job.check_run_id`, `job[...]` and the whole `job` context. Same family as #191.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest: base tree -> lci run -> mutation -> lci run -> lci run --no-cache
python3 findings/pj_tool.py min-tcjobsha t-jobjson
# or by hand
git clone -q -b fx/pj-min-tcjobsha https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pj-min-tcjobsha
lci run --json --os-policy strict             # ok
git commit -q --allow-empty -m next
lci run --json --os-policy strict             # rev success:cached, chk fails
lci run --json --os-policy strict --no-cache  # ok
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has no `job.workflow_sha` (#94), so there is no comparison.

## 5. reuse: [npm-ci]: a reused `npm ci` does not make the `bin` file of a workspace executable (or fix its CRLF shebang); the second run fails with "Permission denied" (false red)

- OS: Linux (Windows not run). Severity: medium. Fixture: `pj-min-npmbin`.

`npm ci` also changes files outside `node_modules`: it links the `bin` of each workspace package into `node_modules/.bin`, and sets the execute bits of the target file (and rewrites a CRLF shebang line). When `reuse: [npm-ci]` skips the install, a new checkout of that file has the mode of git again (100644, the usual mode of a `cli.js` committed from Windows). Minimal repository (fixture `pj-min-npmbin`):

```yaml
# .lci.yml: reuse: [npm-ci]
# package.json: {"workspaces": ["packages/*"], "scripts": {"test": "mycli"}}
# packages/cli/package.json: {"name": "cli", "version": "1.0.0", "bin": {"mycli": "./cli.js"}}
# packages/cli/cli.js: mode 100644, #!/usr/bin/env node
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm ci
      - run: npm test
```

Mutation: any commit that changes no npm input (`git commit --allow-empty`).

**Expected (GitHub):** green, `npm ci` runs in each run: https://github.com/sankalphs/lci-difftest/actions/runs/51246173872.

**Actual (lci):** `lci run --isolate` (the default of `lci push`): run 1 is green; after the commit, `npm ci did not run; node_modules in . is the result of an npm ci with the same inputs (reuse: npm-ci, ADR 0071)`, then

```
> mycli
sh: 1: mycli: Permission denied
##[error]Process completed with exit code 127.
```

`--no-cache` is green. In the shared tree the same happens after a `git checkout`/`git pull` that writes the file again. With mode 100755 and a CRLF shebang (`#!/usr/bin/env node\r\n`) the second run fails too (case `n-crlf-iso`, lci only).

**Likely cause:** `internal/runner/reuse.go:current` checks the marker, npm's record and the files in `node_modules`, not the files that the links in `node_modules/.bin` end at. It could refuse the reuse when the target of a `.bin` link is outside `node_modules` and has no execute bit (or a `\r` in its first line), or do that part of the install again. `reuse: [npm-ci-snapshot]` is not affected (it does not save a tree with workspace links).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest: base tree -> lci run -> mutation -> lci run -> lci run --no-cache
python3 findings/pj_tool.py n-bin-iso n-bin-sh n-crlf-iso
# or by hand
git clone -q -b fx/pj-min-npmbin https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pj-min-npmbin
lci run --isolate --json --os-policy strict             # ok
git commit -q --allow-empty -m next
lci run --isolate --json --os-policy strict             # fails, npm ci reused
lci run --isolate --json --os-policy strict --no-cache  # ok
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has the same result: not a regression.

## 6. (low) task_cache: an `inputs` glob that matches no tracked file (`web/**/*.{mjs,json}`: braces are literal in a git pathspec) gives no warning, and every change reuses the pass (false green)

- OS: Linux (Windows not run). Severity: low. Fixture: `pj-min-tcglob`.

`inputs` are git pathspecs with `:(glob)` (ADR 0103), so `{a,b}` has no special meaning and `web/**/*.{mjs,json}` matches no file. Turborepo, Nx and most JavaScript tools read braces in such globs. lci accepts the entry and says nothing; the key then holds no source file. Minimal repository (fixture `pj-min-tcglob`):

```yaml
# .lci.yml
task_cache:
  - job: ci.yml/t
    inputs: ["web/**/*.{mjs,json}"]
# .github/workflows/ci.yml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: node --test web/sum.test.mjs     # imports ./sum.mjs
```

Mutation: commit 2 changes `web/sum.mjs` from `a + b` to `a - b`.

**Expected (GitHub):** the test fails at commit 2: https://github.com/sankalphs/lci-difftest/actions/runs/51247189690.

**Actual (lci, second run at commit 2):** exit 0, `success:cached`, `task cache: ci.yml/t: hit: reused the pass of run ... (2 input files unchanged)` (the two files are the test file that the step names and `.gitattributes`). `--no-cache` fails, as on GitHub. A typo in the folder (`nope/**`) gives the same.

The declaration is the user's claim (the ADR 0103 contract), but here the claim names files that lci does not see, and lci can tell. An entry whose job does not exist already gives a warning (`... is not a job of the workflows`), and an absolute glob is `config.invalid`.

**Likely cause:** `internal/cli/taskcache.go:inputParts` runs one `git ls-files -s` for all globs and does not check that each glob matched. A warning, or `off: the input "web/**/*.{mjs,json}" matches no tracked file`, or a `config.invalid` for `{` in an input, closes it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest: base tree -> lci run -> mutation -> lci run -> lci run --no-cache
python3 findings/pj_tool.py min-tcglob
# or by hand
git clone -q -b fx/pj-min-tcglob https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pj-min-tcglob
sed -i 's/a - b/a + b/' web/sum.mjs && git commit -qam good
lci run --json --os-policy strict             # ok, stored
git revert --no-edit HEAD
lci run --json --os-policy strict             # success:cached
lci run --json --os-policy strict --no-cache  # fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has the same result: not a regression.

## Fixtures

| fixture | linux (`--no-cache`) | GitHub run | reuse |
|---|---|---|---|
| pj-min-failname | same results (the harness compares jobs by name, and here two jobs have one name, so report.md shows false diffs) | 51245698458, 51245698629 (attempts 1 and 2) | finding 1 |
| pj-min-tcname | MATCH | 51246664365 (first version with 9 jobs: 51245703686) | finding 2 |
| pj-min-tcsetup | MATCH | 51247027426 (first version with 4 jobs: 51245709779) | finding 3 |
| pj-min-tcsub | MATCH | 51245715754 | finding 3 |
| pj-min-tcjobsha | MATCH | 51245723240 | finding 4 |
| pj-min-npmbin | MATCH | 51246173872 | finding 5 |
| pj-min-tcglob | MATCH | 51247189690 (first version, `node --test web/`, a fixture mistake: 51247022030) | finding 6 |
| pj-min-rerunart | MATCH | 51245727770 (attempts 1 and 2) | MATCH |
| pj-failed-art | MATCH | 51245732687 (attempts 1 and 2) | conclusions MATCH, see Notes |

8 fixture branches `fx/pj-*` plus `fx/pj-failed-art` (9 in all); no tags, no auxiliary branches, no environments.

## Comment candidates

None. #665 and #667 (closed) are fixed for the forms that they name; findings 2 and 3 are other forms. File them as comments there if preferred.

## Notes

- `lci status` after finding 1 still refuses the commit (`guard.run_failed`): its guard reads the last full run. So the false green is the
  exit code and `ok` of `run --failed`, not a posted status (post and push were not run).
- `lci run --failed --event workflow_dispatch` after a push run keeps the passed legs of the push run (case `f-event`): the result of the
  kept leg is of another event. GitHub has no such rerun, so not filed. `sameTestedTree` (`internal/cli/cmd_run.go`) could also compare the event.
- pj-failed-art: a failed leg uploads `out-b` in attempts 1 and 2. GitHub's `use` job read the attempt-1 file (`b 1`), lci the attempt-2 file (`b 2`).
  GitHub's artifact ids were not in time order (attempt 2 has the lower id), and download-artifact takes the highest id, so GitHub's choice is
  not stable. Not a finding.
- A file that a step writes two levels above the workspace (`../../x`) stays in the kept `--isolate` slot and is there in the next run (case `i-side2`);
  `../x` is emptied (#427). Rare; not filed.
- pb1 (crash on a `parallel:` group without ids) also stops the cases `s-par`.

## Checked and matching (reuse run = oracle)

- Leg cache: `--rerun` with the attempt read in a `parallel:` group, passed to a called workflow, or carried by an artifact through a direct need, a
  cached need, a skipped need (`if: always()`) and a workflow call: the dependent runs again. A background upload-artifact step (with `wait`,
  `wait-all`, `cancel` or none) keeps the leg out of the cache.
- ADR 0193: a job that always runs and writes an ignored folder no longer makes the needed job miss; an edited or removed generated file does.
- A hit repeats the gaps, parity, skipped actions, version mismatches and annotations of the stored run (case `p-gaps`).
- `--rerun last` (all jobs): an artifact that only attempt 1 made is not found in attempt 2, on GitHub and in lci.
- `--failed`: a static job name with a matrix; a leg that uploads the same artifact name again on attempt 2.
- Task cache: line continuation, `shell:` wrapper, step output path, include-only matrix, file that appears later (`test ! -f X`), background step
  script, go.mod of `go-version-file`, input globs `src`, `src/`, `./src/**`; pytest data/conftest/pyproject, go:embed, testdata, a symlinked
  golden file and a composite action script when the inputs name them.
- `--isolate` slots: `.gitattributes` added or removed (eol, working-tree-encoding, ident, nested), folder to symlink and back, a tracked file edited
  with the same size and time, chmod, empty folders, git config/hooks/exclude/attributes/branches/tags/refs/stash, a nested repository, a
  read-only folder, hard links, a case-only rename, `node_modules`, RUNNER_TEMP and `../x`: the next run starts clean.

## Ruled out (documented limits)

- Tags or other refs read by `git rev-parse`, `git log`, a script file; host env, tool versions, time, network, ignored files of a leaf job: ADR 0037.
- Run number or attempt read in a local composite action: ADR 0108.
- `for f in ci/*.sh`, `D=ci; bash $D/x.sh` (a path that the script builds), a folder name (`pytest tests`), Makefile or package.json that a tool
  finds, `cd "$VAR"`, a wrapper that runs git: ADR 0103 contract.
- Files that a step left in a reused `node_modules`: ADR 0071.
- `__pycache__` under an input glob turns the task cache off after the first run: ADR 0103 (a waste, not an error).

## Not tested

- Windows and WSL. Container jobs (no Docker). `--pr`, `--workflow-run` replays. dotnet and rust setup shims with reuse (task cache is off for them;
  duplicate-legs from code only). duplicate-legs with new fixtures (code reading only: background steps turn it off, #910 and #723 are in).
- `cache: gradle` in finding 3 was run in lci only.

## Filing (orchestrator)
- pj1-pj5 reproduced again by the orchestrator and filed.
- pj6 not filed: ADR 0103 documents that `inputs` are git pathspecs and that a file the globs miss is the user's to declare. A warning for a glob with no match would be a feature request.
