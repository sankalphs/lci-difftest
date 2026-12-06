# Findings ze: built-in dependency caches of setup-* actions

lci `0.0.0-dev+5b2d0a9` (Windows host and WSL `~/.local/bin/lci`, same build). Harness `all`, default args.

## 1. setup-node `cache:` finds the root lockfile with a stat per name: other letter case passes on Windows, a directory named `package-lock.json` fails

- OS: (a) windows; (b) both.
- Minimal workflow (`fixtures/ze-min-node-lockroot`, root has `package.json` and `Package-lock.json`, capital P):
  ```yaml
  - uses: actions/checkout@v4
  - id: case
    continue-on-error: true
    uses: actions/setup-node@v4
    with: { node-version: 20, cache: npm }
  - run: rm Package-lock.json && mkdir package-lock.json && echo x > package-lock.json/x
  - id: dir
    continue-on-error: true
    uses: actions/setup-node@v4
    with: { node-version: 20, cache: npm }
  - if: always()
    run: |
      echo "DIFF::case=[${{ steps.case.outputs.cache-hit }}]/${{ steps.case.outcome }}"
      echo "DIFF::dir=[${{ steps.dir.outputs.cache-hit }}]/${{ steps.dir.outcome }}"
  ```
- Reproduce: `python harness/difftest.py all ze-min-node-lockroot` (or `git clone -b fx/ze-min-node-lockroot https://github.com/sankalphs/lci-difftest && lci run --json`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47707545898):
  - (a) `case=[]/failure` on Windows and Linux: `##[error]Dependencies lock file is not found in D:\a\lci-difftest\lci-difftest. Supported file patterns: package-lock.json,npm-shrinkwrap.json,yarn.lock`. setup-node `findLockFile` does `fs.readdirSync(workspace)` and `rootContent.includes(name)`, which compares exact names.
  - (b) `dir=[false]/success` on both OSes. The name is in the listing, so it is taken. `glob.hashFiles` of the directory hashes the file inside.
- Actual (lci):
  - (a) Windows: `case=[false]/success`. Linux matches.
  - (b) both OSes: `dir=[]/failure`, `##[error]dependencies lock file is not found in ...`.
  - The same happens with pnpm on Windows: `PNPM-LOCK.yaml` in the root passes (`ze-nodepm` `pnpm_case`, GitHub `false/failure`, lci `true/success`, run https://github.com/sankalphs/lci-difftest/actions/runs/47706971243).
  - An empty directory `package-lock.json` fails on both sides, but the text differs. GitHub: `Some specified paths were not resolved, unable to cache dependencies.` lci: `dependencies lock file is not found ...` (`ze-node` `lockdirempty`).
- Likely cause: `internal/shims/setup.go:1169-1174` (`checkCacheDeps`). It runs `os.Stat(filepath.Join(c.Workspace, f))` for each default name. That stat ignores case on NTFS, and the loop skips directories. The action takes the first default name in an exact-name directory listing, then hashes it. A hash of `""` gives "Some specified paths were not resolved". `goCacheDeps` (`:1278-1288`) already does it the action's way (`os.ReadDir` plus an exact name).
- Duplicate check: `gh issue list --state all --search` with "lock file is not found", "lockfile case", "package-lock.json directory" and "setup-node lockfile", in sankalphs/lci and Sathvikar01/lci. Nearest results: Sathvikar01/lci#258 (v6 auto-cache validation) and #259 (absolute cache-dependency-path). Neither matches.

## 2. setup-python `cache: poetry` passes when poetry is not installed; GitHub fails the step

- OS: both.
- Minimal workflow (`fixtures/ze-min-py-poetry`, root has `poetry.lock`; poetry is not on PATH on GitHub or on the lci hosts):
  ```yaml
  - uses: actions/checkout@v4
  - id: sp
    continue-on-error: true
    uses: actions/setup-python@v5
    with: { python-version: '3.12', cache: poetry }
  - if: always()
    run: echo "DIFF::poetry=[${{ steps.sp.outputs.cache-hit }}]/${{ steps.sp.outcome }}"
  ```
- Reproduce: `python harness/difftest.py all ze-min-py-poetry`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47707536184 job `poetry`; minimal fixture: https://github.com/sankalphs/lci-difftest/actions/runs/47708289794): `poetry=[]/failure` on both OSes. setup-python runs `poetry config cache-dir` for the cache paths:
  - Linux: `##[error]Unable to locate executable file: poetry. Please verify either the file path exists or the file can be found within a directory specified by the PATH environment variable. Also check the file mode to verify the file is executable.`
  - Windows: the same text, but it ends with `Also verify the file has a valid extension for an executable file.`
  - The post step then warns `Cache paths are empty. Please check the previous logs and make sure that the python version is specified`.
- Actual (lci): `poetry=[false]/success`, with `##[notice]cache is not restored (no action cache locally)`.
- Likely cause: `internal/shims/setup.go:1155-1160` (`checkCacheDeps`). The "program not found" check runs only for `tool == "node"`, and `pmCommands` (`:1294`) has only pnpm and yarn. setup-python's poetry cache also needs `poetry` on PATH (`poetry config cache-dir`, `poetry config virtualenvs.in-project`). pipenv needs no program, and the run confirms it: the main step passes on both sides.
- Duplicate check: "poetry" and "setup-python poetry" in sankalphs/lci and Sathvikar01/lci: no results. The newest sankalphs/lci issues (#134-#150) do not match either. Related design: ADR 0086 (dependency file checks), #318 (the same check for setup-node pnpm/yarn).

## 3. Errors and warnings of the setup-* shims give no annotations; GitHub annotates them, and the text differs in case and punctuation

- OS: both.
- Minimal workflow (`fixtures/ze-min-shim-annot`, an empty root):
  ```yaml
  - uses: actions/checkout@v4
  - id: node
    continue-on-error: true
    uses: actions/setup-node@v4
    with: { node-version: 20, cache: npm }    # no lockfile: error
  - uses: actions/setup-go@v5
    with: { go-version: '1.24' }              # no go.sum: warning
  ```
- Reproduce: `python harness/difftest.py all ze-min-shim-annot && python findings/o_annot_cmp.py ze-min-shim-annot`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47707550341): the check run of each leg has these annotations:
  - `error` "Dependencies lock file is not found in <workspace>. Supported file patterns: package-lock.json,npm-shrinkwrap.json,yarn.lock"
  - `warning` "Restore cache failed: Dependencies file is not found in <workspace>. Supported file pattern: go.sum"
- Actual (lci): `result.json` has no `annotations` at all. The messages are only a `##[error]` log line, the step `error`, or `result.shimmed[].warning`.
  - The same holds in every shim fixture (`ze-node`, `ze-nodepm`, `ze-py`, `ze-go`, `ze-java`): GitHub annotates each cache error or warning, and lci has none (`out/ze-*/annotations.md`).
  - Control: the tool does read lci annotations. In `ze-dotnet` run 1, the real `setup-dotnet` action (not a shim) wrote `::error::Failed to install dotnet ...`, and the compare listed it as "only lci". So only shim messages are missing.
- Text: the node and python shim messages start with a lower-case letter and drop the final period. GitHub has a capital letter and a period:

  | lci | GitHub |
  |---|---|
  | `dependencies lock file is not found in ...` | `Dependencies lock file is not found in ...` |
  | `some specified paths were not resolved, unable to cache dependencies` | `Some specified paths were not resolved, unable to cache dependencies.` |
  | `no file in ... matched to [...], make sure you have checked out the target repository` | `No file in ... matched to [...], ...` |

  The go and java messages already match.
- Likely cause:
  - `internal/runner/annotation.go:88-160`: annotations come only from `::error/::warning/::notice` workflow commands of a step. A shim's returned error or its `res.Warning` (`internal/shims/setup.go:737-742`) goes to the log only.
  - Text: the Go error style in `setup.go:1153`, `:1165`, `:1174` and `:1195`. `:1139` (java) keeps the capital with a `nolint` note.
- Duplicate check: the newest issues (#134-#150) do not match. #99 (runner-made annotations missing: deprecations, set-env, summary limit, fail-fast) and #96 (problem matchers) are the same family, but neither names shim errors or warnings. "annotation shim" and "annotations setup" searches in both repos find nothing more. The orchestrator can merge this into #99.

## Extends #57 (post-step cache checks are not emulated), not new findings

GitHub post steps of the same kind as #57. lci runs no post step for the setup-node/python/go/java shims.
- setup-python `cache: pipenv`, no virtualenv made: `##[error]Cache folder path is retrieved for pipenv but doesn't exist on disk: /home/runner/.local/share/virtualenvs` (Windows `C:\Users\runneradmin\.virtualenvs`). Run 47707536184, job `pipenv`. My step had `continue-on-error`, so the job stayed green.
- setup-dotnet `cache: true` (the real action on GitHub), no NuGet package restored: `##[error]Cache folder path is retrieved for .NET CLI but doesn't exist on disk: /home/runner/.nuget/packages/`. This failed the job `ok` on both OSes (run 47707540851). lci runs the real action (`remote_actions: true`), and its post step passes: `Post Run actions/setup-dotnet@v4` is `success`, because the action saved no cache state without a cache service. The job is green, and `result.gaps` is empty on both hosts. See Ruled out.
- setup-java `cache: maven`/`gradle` without a build: post warnings only. `Error: Path Validation Error: Path(s) specified in the action for caching do(es) not exist, hence no cache is being saved.`, plus `Error retrieving key from state.` after a failed main step. The job stays green (run 47706985920).
- setup-node `cache: npm` with no npm command (`nonpm`) and setup-go with no go command (`nogo`): the GitHub post steps passed with no annotation, so these match.

## Ruled out (not reported)

- `ze-dotnet` with `remote_actions: true`: the real `actions/setup-dotnet@v4` runs, and lci gives it no cache service (no `ACTIONS_CACHE_URL`/`ACTIONS_RESULTS_URL`; design, see `findings/y.md` "Ruled out", ADR 0042). Results:
  - The action prints `::warning::The runner was not able to contact the cache service. Caching will be skipped`.
  - It skips its lock file checks: `nomatch` and `missing` give `success` in lci, `failure` on GitHub.
  - `cache-hit` is empty (GitHub `false`). The post step runs and passes, where GitHub fails it (see "Extends #57").
  - lci records no gap for any of this (`result.gaps` is `[]` on both hosts), so a green lci run hides a red GitHub job.
  - lci has no setup-dotnet shim (f.md "Ruled out"). A shim that checks the lock file as for setup-node would close this. That is an enhancement, not a bug.
- Environment: on the first run, the real setup-dotnet tried to install into `C:\Program Files\dotnet` (Windows) or a root-owned dir (WSL) and failed with `Permission denied`. GitHub runners are admin. I fixed the fixture with `DOTNET_INSTALL_DIR=$RUNNER_TEMP/zedotnet`.
- setup-dotnet looks for `packages.lock.json` in the workspace root only, so a lock file in `app/` gives "Dependencies lock file is not found". This was my fixture error on the first run, and both sides matched it after the fix.
- `cache-hit` in a second job of the same run (`ze-node` `again`): GitHub restores the cache the first job saved, so the value is `true`. lci gives `false` (no action cache, ADR 0042; f.md:191, s.md:84). I compared only "set or empty", which matches.
- Deprecation annotations on GitHub (`Node.js 20 is deprecated ...`, `setup-java v4 is deprecated ...`) are #99/#62.
- `##[notice]cache is not restored (no action cache locally)` is a log-only note of lci's design.
- The first run of `ze-py` failed to load on all sides. My YAML had an unquoted `: ` in a run line, so GitHub ran 0 jobs too. I fixed it and ran it again.

## Matched (both OSes unless noted)

- setup-node npm:
  - `cache-hit=false` on a first run; "set" in a second job.
  - `cache-dependency-path` with several lines (one missing), `mono/*/package-lock.json`, an absolute workspace path and a directory (`mono/a`).
  - `!` negation that excludes all fails. No match fails, and a path outside the workspace fails (hashFiles ignores it).
  - Other letter case in `cache-dependency-path` (`MONO/A/PACKAGE-LOCK.JSON`): Windows passes and Linux fails on both sides.
  - Missing lockfile fails. Shrinkwrap only passes, and an empty shrinkwrap passes.
  - No `cache` input gives an empty `cache-hit`.
- setup-node yarn 1.22.22 and pnpm 9.15.0 (installed under `RUNNER_TEMP`, no global install): root and `sub/` lockfiles, a `**/pnpm-lock.yaml` glob, `cache: npm` with only `yarn.lock`, missing yarn.lock/pnpm-lock.yaml, and a pnpm dependency path with no match. Linux was a full MATCH.
- setup-python:
  - pip: install and test, and `cache-hit=false`. Several dependency paths (one missing). `APP/REQUIREMENTS.TXT` and `app/Requirements.txt` with the default glob: Windows passes, Linux fails.
  - Failures: a path outside the workspace, missing requirements (pyproject fallback text), an empty requirements file (passes).
  - pipenv: the main step passes without pipenv. pipenv and poetry `cache-dependency-path` with no match fail.
- setup-go `@v5`:
  - An empty `go.sum` hashes (`cache-hit=false`). `cache: false` gives an empty `cache-hit`. The `**/go.sum` glob, several lines and a directory pass. `SUB/GO.SUM` passes on Windows only.
  - A `go.sum` directory with one file passes (`cache-hit` set): the name is in the listing, and the file inside hashes.
  - Warnings with empty `cache-hit`: a path with no match, a root `Go.sum`, a missing `go.sum`, and `SUB/GO.SUM` on Linux.
- setup-java `@v4`:
  - maven and gradle `cache-hit=false`. No `cache` gives an empty `cache-hit`. Several lines, and gradle `gproj/*.gradle`.
  - A path with no match, sbt with no files, and a missing pom fail.
  - `MVNPROJ/POM.XML` and `mvnproj/POM.xml` pass on Windows and fail on Linux.
- Planted failures (npm test, pnpm run, unittest, go test, java): the same step fails, and the same job conclusions. The dotnet `red` job was not compared: GitHub `ok` failed in its post step, so GitHub skipped `red`.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ze-node | 2 diffs: `rootcase`, `lockdir` (finding 1) | 1 diff: `lockdir` (finding 1) | 47706966175 |
| ze-nodepm | 1 diff: `pnpm_case` (finding 1) | MATCH | 47706971243 |
| ze-py (run 1) | YAML error in my fixture (all sides) | same | 47706975895 |
| ze-py | 1 diff: `poetry` (finding 2) | 1 diff: `poetry` (finding 2) | 47707536184 |
| ze-go | MATCH | MATCH | 47706980688 |
| ze-java | MATCH (version-mismatch gap: host JDK) | MATCH | 47706985920 |
| ze-dotnet (run 1) | install permission (environment) | same | 47706991105 |
| ze-dotnet | 5 diffs (no cache service, ruled out) | 5 diffs (same) | 47707540851 |
| ze-min-node-lockroot | 2 diffs (finding 1) | 1 diff (finding 1) | 47707545898 |
| ze-min-shim-annot | MATCH markers; annotations differ (finding 3) | same | 47707550341 |
| ze-min-py-poetry | 1 diff: `poetry` (finding 2); `poetry_on_path=no` both | same | 47708289794 |

Annotations: `python findings/o_annot_cmp.py <fixture>` writes `out/<fixture>/annotations.md`. In every shim fixture, lci has 0 annotations (finding 3).

Tool cache: lci used node 20.20.2 and go 1.24.x from the shared tool caches on both hosts. I cannot tell whether these runs added them. yarn, pnpm and the dotnet SDK went to `RUNNER_TEMP` only, and no fixture runs `corepack enable` or `npm -g`.
