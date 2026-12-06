"""Build issues-ze.json and the #57/#99 comments from the child ZE findings (findings/ze.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

lock_body = f"""## Problem

setup-node `cache:` finds the root lockfile with one `os.Stat` per default name. setup-node lists the workspace and compares exact names.

```yaml
# root has package.json and Package-lock.json (capital P)
- uses: actions/checkout@v4
- id: case
  continue-on-error: true
  uses: actions/setup-node@v4
  with: {{ node-version: 20, cache: npm }}
- run: rm Package-lock.json && mkdir package-lock.json && echo x > package-lock.json/x
  shell: bash
- id: dir
  continue-on-error: true
  uses: actions/setup-node@v4
  with: {{ node-version: 20, cache: npm }}
- if: always()
  shell: bash
  run: |
    echo "DIFF::case=[${{{{ steps.case.outputs.cache-hit }}}}]/${{{{ steps.case.outcome }}}}"
    echo "DIFF::dir=[${{{{ steps.dir.outputs.cache-hit }}}}]/${{{{ steps.dir.outcome }}}}"
```

- Expected (GitHub, {R}47707545898, both OSes):
  - `case=[]/failure`: `##[error]Dependencies lock file is not found in D:\\a\\lci-difftest\\lci-difftest. Supported file patterns: package-lock.json,npm-shrinkwrap.json,yarn.lock` (`findLockFile`: `fs.readdirSync` + exact `includes`).
  - `dir=[false]/success`: the name is in the listing; `hashFiles` of the directory hashes the file inside.
- Actual (lci):
  - Windows: `case=[false]/success` (NTFS stat ignores case). Same for pnpm: `PNPM-LOCK.yaml` passes ({R}47706971243, GitHub `false/failure`).
  - Both OSes: `dir=[]/failure`, `dependencies lock file is not found ...`.
  - An empty directory `package-lock.json` fails on both sides, but GitHub says `Some specified paths were not resolved, unable to cache dependencies.`

Likely cause: `internal/shims/setup.go:1169-1174` (`checkCacheDeps`) stats each name and skips directories. `goCacheDeps` (`:1278-1288`) already uses `os.ReadDir` and an exact name; do the same here.

Related: Sathvikar01/lci#258, #259."""

poetry_body = f"""## Problem

```yaml
# root has poetry.lock; poetry is not on PATH (GitHub image and lci hosts)
- uses: actions/checkout@v4
- id: sp
  continue-on-error: true
  uses: actions/setup-python@v5
  with: {{ python-version: '3.12', cache: poetry }}
- if: always()
  run: echo "DIFF::poetry=[${{{{ steps.sp.outputs.cache-hit }}}}]/${{{{ steps.sp.outcome }}}}"
```

- Expected (GitHub, {R}47708289794; also {R}47707536184 job `poetry`): `poetry=[]/failure` on both OSes. setup-python runs `poetry config cache-dir`: `##[error]Unable to locate executable file: poetry. Please verify either the file path exists or the file can be found within a directory specified by the PATH environment variable. ...`
- Actual (lci, Windows and WSL): `poetry=[false]/success`, `##[notice]cache is not restored (no action cache locally)`. A green step that GitHub fails.

Likely cause: `internal/shims/setup.go:1155-1160` (`checkCacheDeps`) checks the package manager program only for `tool == "node"`; `pmCommands` (`:1294`) has only pnpm and yarn. setup-python's poetry cache needs `poetry` on PATH. (pipenv needs no program; both sides pass.)

Related: #318 (the same check for setup-node pnpm/yarn), ADR 0086."""

c99 = f"""Also from the differential tests (fixture `ze-min-shim-annot` in sankalphs/lci-difftest): errors and warnings of the setup-* **shims** give no annotations.

- GitHub ({R}47707550341) annotates each leg: `error` "Dependencies lock file is not found in <workspace>. Supported file patterns: package-lock.json,npm-shrinkwrap.json,yarn.lock" (setup-node `cache: npm`, no lockfile) and `warning` "Restore cache failed: Dependencies file is not found in <workspace>. Supported file pattern: go.sum" (setup-go, no go.sum).
- lci: `result.json` has no annotations; the text is only a `##[error]` log line, the step error or `result.shimmed[].warning`. Same in every shim cache case (node, pnpm, python, go, java). A real action's `::error::` is annotated, so only shim messages are missing.
- Cause: `internal/runner/annotation.go:88-160` makes annotations only from workflow commands; a shim's error / `res.Warning` (`internal/shims/setup.go:737-742`) goes to the log only.
- Text: node and python shim messages start lower-case and drop the final period (`dependencies lock file is not found in ...`, `some specified paths were not resolved, unable to cache dependencies`, `no file in ... matched to [...]`); GitHub: `Dependencies ...`, `Some ... dependencies.`, `No file in ...`. Go/java texts match. (`setup.go:1153`, `:1165`, `:1174`, `:1195`.)"""

c57 = f"""More post-step cache checks that GitHub runs and lci does not (fixtures `ze-py`, `ze-dotnet`, `ze-java` in sankalphs/lci-difftest):

- setup-python `cache: pipenv` with no virtualenv made: `##[error]Cache folder path is retrieved for pipenv but doesn't exist on disk: /home/runner/.local/share/virtualenvs` (Windows `C:\\Users\\runneradmin\\.virtualenvs`). {R}47707536184 job `pipenv`.
- setup-dotnet `cache: true` (real action), no NuGet restore: `##[error]Cache folder path is retrieved for .NET CLI but doesn't exist on disk: /home/runner/.nuget/packages/` — this FAILS the job on both OSes ({R}47707540851). In lci (`remote_actions: true`) the real action gets no cache service, prints `The runner was not able to contact the cache service. Caching will be skipped`, skips its lock-file checks (missing / unmatched `packages.lock.json` pass; GitHub fails), `cache-hit` is empty (GitHub `false`), the post step passes, and `result.gaps` is `[]`. So a green lci run hides a red GitHub job with no gap.
- setup-java `cache: maven`/`gradle` without a build: post warnings only (`Path Validation Error: Path(s) specified in the action for caching do(es) not exist, hence no cache is being saved.`); the job stays green ({R}47706985920).
- setup-node with no npm command and setup-go with no go command: GitHub's post steps pass with no annotation (match)."""

issues = [
    {'key': 'ze1-setup-node-lockfile-name', 'fx': 'ze-min-node-lockroot',
     'title': 'setup-node cache: root lockfile found by stat: other letter case passes on Windows, a directory named package-lock.json fails',
     'body': lock_body},
    {'key': 'ze2-setup-python-poetry-missing', 'fx': 'ze-min-py-poetry',
     'title': 'setup-python cache: poetry passes when poetry is not installed; GitHub fails the step (Unable to locate executable file: poetry)',
     'body': poetry_body},
]
json.dump(issues, open('issues-ze.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('ze_c99.md', 'w', encoding='utf-8').write(c99)
open('ze_c57.md', 'w', encoding='utf-8').write(c57)
print(len(issues))
