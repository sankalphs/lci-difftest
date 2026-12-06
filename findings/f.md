# Findings: prefix `f` (setup action inputs, outputs, environment)

lci versions:
- Windows: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64, ldflags)`
- WSL: `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4062fdff3576ab3e6109373301aee273fb, 2026-12-06T10:21:13Z, go1.27.4, linux/amd64, buildinfo)`

Host tools: Windows python 3.11.9 on PATH (+ 3.14 by `py`), go 1.27.4, node 24.16.0, Oracle java 25.0.2, uv 0.8.13, no .NET SDK. WSL python 3.14.4, uv 0.13.13, Temurin 21 (`21.0.13.1`), dotnet SDK 8.0.428, no node/go. GitHub `ubuntu-latest` is now Ubuntu 26.04.

Reproduce any finding: `cd D:\Coding\lci-difftest; python harness/difftest.py all <fixture>`, or put the workflow in a git repo, commit, and run `lci run --no-cache --json`.
Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.

## 1. setup-node@v4/v5 reads `devEngines.runtime` from package.json; only v6 reads it

- OS: both. Fixture `f-min-node-devengines` (run 47645147139), also `f-node-files` (47644436865).
- Workflow:
  ```yaml
  # package.json: {"engines": {"node": "^22"}, "devEngines": {"runtime": {"name": "node", "version": "^20"}}}
  - uses: actions/checkout@v4
  - uses: actions/setup-node@v4
    id: n
    with:
      node-version-file: package.json
  - run: echo "${{ steps.n.outputs.node-version }}"
  ```
- Expected (GitHub): v4 and v5 use `engines.node`, so node 22. v6 uses `devEngines.runtime`, so node 20.
- Actual (lci): node 20 for v4, v5 and v6.
- Source: setup-node `src/util.ts` has `devEngines` only from v6 (`grep -c devEngines`: v4 0, v5 0, v6 4).
- Likely cause: `internal/shims/versionfile.go:236` `packageJSONNode` reads `devEngines.runtime` before `engines.node` for every action major. Gate it on `actionMajor(c.Uses) >= 6` (or 0).
- Duplicates: none for "devEngines" on either repo.

## 2. setup-node fails for a package.json that is valid JSON but not an object; setup-node reads it as a plain version file

- OS: both. Fixture `f-min-node-json-number` (run 47645151041).
- Workflow: `package.json` is the text `20`; `setup-node@v4` with `node-version-file: package.json`.
- Expected (GitHub): success, node 20. `JSON.parse` gives a number, which is not an object, so setup-node uses its line regex and gets `20`.
- Actual (lci): step fails: `package.json: json: cannot unmarshal number into Go value of type struct { DevEngines ...`.
- Likely cause: `internal/shims/versionfile.go:311` `isNodeManifest` treats every `package.json` as a manifest; `packageJSONNode` (`:249`) fails on a non-object. setup-node goes to the regex when the JSON value is not an object (or does not parse). Low impact (unusual file).
- Duplicates: none.

## 3. setup-python@v5 reads a plain version file as one string; lci uses the v6 rules (comment lines, empty file, Pipfile)

- OS: both. Fixture `f-min-py-v5-files` (run 47645155794), also `f-py-files` (47644431816).
- Workflow:
  ```yaml
  # comment/.python-version: "# pinned\n3.12\n"; empty/.python-version: empty; pipfile/Pipfile: [requires] python_version = "3.12"
  - uses: actions/setup-python@v5
    with:
      python-version-file: comment/.python-version   # also empty/.python-version, pipfile/Pipfile
  ```
- Expected (GitHub v5): all three fail. Comment file: `##[error]The version '# pinned` (the message goes on over lines); empty file: `##[error]versionSpec parameter is required`; Pipfile: `##[error]The version '[requires]`. With `setup-python@v6` the comment file and the Pipfile pass (v6 splits lines, skips `#` lines, and has `getVersionInputFromPipfileFile`). The empty file did not run with v6 here (unverified).
- Actual (lci): all three pass with v5: python 3.12 for the comment file and the Pipfile; the empty file is read as no request.
- Source: setup-python v5 `src/utils.ts` `getVersionInputFromPlainFile` = `[readFileSync(f).trim()]`; no Pipfile branch. v6 `getVersionsInputFromPlainFile` splits lines.
- Likely cause: `internal/shims/versionfile.go:74` (Pipfile), `:106` and `:145` `plainPythonVersions`, `:124` (empty = no request) give the same result for every major. Gate on `actionMajor(c.Uses)`.
- Duplicates: Sathvikar01/lci #232 (comment-only `.python-version`) and #778 (multiline `.python-version`) added this v6 behaviour; neither gates it by major. No issue for v5.

## 4. Windows: `$env:pythonLocation\python.exe` does not exist after setup-python (pythonLocation is the venv root)

- OS: windows (Linux matches: `$pythonLocation/bin/python` exists in the venv). Fixture `f-min-py-location` (run 47645159584), also `loc_has_python` in `f-py-spec`, `f-py-files`.
- Workflow:
  ```yaml
  - uses: actions/setup-python@v5
    with:
      python-version: '3.12'
  - shell: pwsh
    run: '& "$env:pythonLocation\python.exe" -V'
  ```
- Expected (GitHub): pass. On Windows the action's `pythonLocation` is the install root, which holds `python.exe` (and `Scripts\pip.exe`). `python3` is also on PATH (`f-chain`, `f-min-py-location`: `python3=found`).
- Actual (lci): step fails: `The term 'C:\Users\...\Temp\lci-...\_lci\python\venv\python.exe' is not recognized`. The venv python is in `venv\Scripts\python.exe`. `python3` is not found.
- Likely cause: `internal/shims/setup.go:1056` sets `pythonLocation` to the venv dir. The comment says `$pythonLocation/bin/python` is the python, which holds only for the Unix layout. On Windows the venv root has no `python.exe`. Fix idea: on Windows put a `python.exe` (and `python3.exe`) launcher in the venv root, or point pythonLocation to a root that has one. ADR 0086 says: "`pythonLocation` is the venv when lci makes one (ADR 0076), so `$pythonLocation/bin/python` and `python-path` are the python on PATH". That is true only for the Unix layout; no ADR covers `$pythonLocation\python.exe` on Windows.
- Duplicates: none (Sathvikar01 #195, #673, #567 are about other pythonLocation cases).

## 5. setup-go: `go-version-file` with no `go` line fails; setup-go warns and uses the go on PATH

- OS: both. Fixture `f-min-go-no-go-line` (run 47645168458), also `f-go-spec` planted `nogo` (47644446701).
- Workflow:
  ```yaml
  # go.mod: "module example.com/nogo\n"
  - uses: actions/checkout@v4
  - uses: actions/setup-go@v6
    id: g
    with:
      go-version-file: go.mod
      cache: false
  ```
- Expected (GitHub): success. Log: `Setup go version spec ` (empty), warning `go-version input was not specified. The action will try to use pre-installed version.`; `go-version` output is set.
- Actual (lci): step fails: `##[error]go.mod has no go version`.
- Likely cause: `internal/shims/versionfile.go:129` returns an error for an empty version for every tool except python. For go (go.mod/go.work) an empty version must be "no request", as for python at `:124`.
- Duplicates: none.

## 6. setup-uv@v5/v6 set a `python-version` output; the action adds it only in v7

- OS: both. Fixture `f-min-uv-python-output` (run 47645172964), also `f-uv-io` (47644454044).
- Workflow:
  ```yaml
  - uses: astral-sh/setup-uv@v6
    id: u
    with:
      enable-cache: false
      python-version: '3.12'
  - run: echo "[${{ steps.u.outputs.python-version }}]"
  ```
- Expected (GitHub): empty for v5 and v6 (their `action.yml` outputs are only uv-version, uv-path, uvx-path, cache-hit). v7 adds `python-version`.
- Actual (lci): v5 `3.14.7` (Windows) / `3.12.16` (Linux); v6 `3.12`.
- Likely cause: `internal/shims/setup.go:828-833` sets `python-version` for every major. Gate on `actionMajor(c.Uses) >= 7` (or 0).
- Duplicates: Sathvikar01/lci #651 (closed) added the output for v7; it did not gate by major.

## 7. A second setup-python step changes the interpreter of the first step's `python-path` output

- OS: both. Fixture `f-min-py-twice` (run 47645164174), also `f-chain` `p1_path_mm` (47644458109).
- Workflow:
  ```yaml
  - uses: actions/setup-python@v5
    id: p312
    with:
      python-version: '3.12'
  - uses: actions/setup-python@v5
    with:
      python-version: '3.13'
  - shell: bash
    run: '"$(cygpath -u "${{ steps.p312.outputs.python-path }}" 2>/dev/null || echo "${{ steps.p312.outputs.python-path }}")" -V'
  ```
- Expected (GitHub): Python 3.12. Each setup step has its own tool-cache python, so a job can test several pythons (tox/nox style) by `python-path`.
- Actual (lci): Python 3.13. Both steps use the same venv `RUNNER_TEMP/_lci/python/venv`. The second step runs `-m venv --clear` (or fastVenv) on it, so the first `python-path` now runs 3.13.
- Likely cause: `internal/shims/setup.go:1034` uses one fixed venv dir for every setup-python step; `:1046` clears it. ADR 0076 names the one dir (`-m venv --clear <RUNNER_TEMP>/_lci/python/venv`), but no ADR says what happens to an earlier step's `python-path`. Fix idea: one venv per python version (for example `venv-3.12.11`), or keep the dir when the version is the same (#230).
- Duplicates: Sathvikar01/lci #230 (closed) is about the same version twice (broken venv); this case (two versions) is not covered.

## 8. An unreadable version request (`not-a-version`, `3.12.x.1`) passes with only a note: no warning, no `version-mismatch` gap

- OS: both. Fixture `f-min-unreadable-version` (run 47645177389), also planted `junk` in `f-py-spec`, `f-node-spec`, `f-go-spec`.
- Workflow:
  ```yaml
  - uses: actions/setup-python@v5
    with:
      python-version: 'not-a-version'   # also '3.12.x.1'; setup-java/setup-go/setup-node with 'not-a-version'
  ```
- Expected (GitHub): each step fails: `##[error]The version 'not-a-version' with architecture 'x64' was not found for Ubuntu 26.04.` (and `for Windows 2025.`), `##[error]The version '3.12.x.1' with architecture 'x64' was not found for ...`, setup-java `##[error]The string 'not-a-version' is not valid SemVer notation for a Java version.`
- Actual (lci): each step passes. `result.shimmed[].warning` is empty and `notes` is `cannot read the version request "not-a-version"; found python 3.11.9`; `result.gaps` is empty. Verified: `lci run --no-cache --strict` passes the job (`1/1 jobs passed`). `3.12.x.1` gives no note at all and selects python 3.12.11 (it is read as 3.12.x).
- Note: a valid request that does not match (`3.12.99`) gives a warning plus a `failure:version-mismatch` gap (ADR 0041). An unreadable request is weaker than that, but GitHub always fails it, whatever tools the host has. It must be at least a mismatch (warning + gap), or a failure.
- Likely cause: `internal/shims/setup.go:622-623` (`MatchUnknown` adds only a note) and `internal/shims/version.go:321-322`. The four-part case: `matchOne` reads `3.12.x.1` as a valid range.
- Duplicates: related closed issues fixed single cases: Sathvikar01/lci #734 (java `1.8.0_391` was MatchUnknown), #161 (tabs in node ranges). No issue for the general case.

## 9. setup-java `version` output has no build; GitHub gives `21.0.13+2`

- OS: both. Fixture `f-min-java-version-build` (run 47645181099), also `f-java-io` `ver_has_build` (47644450355), v3, v4 and v5.
- Workflow:
  ```yaml
  - uses: actions/setup-java@v4
    id: j
    with:
      distribution: temurin
      java-version: '21'
  - run: echo "${{ steps.j.outputs.version }}"
  ```
- Expected (GitHub): `21.0.13+2` (Linux), `25.0.5+100000002.0` (Windows): the version with `+build`. The `path` output also has the build (`.../21.0.13-2/x64`).
- Actual (lci): `21.0.13.1` (WSL) and `25.0.2` (Windows): the bare `java -version` string, with no build.
- Likely cause: `internal/shims/setup.go:816` `res.Outputs["version"] = f.Raw`. The build is already read for pinned builds (`javaBuild`, `java.runtime.version`, `:1651`). The output can be `<version>+<build>` from that.
- Duplicates: none (Sathvikar01 #400 is about the path, not the version form).

## 10. setup-python `cache: pip`: GitHub fails the job in the post step when the pip cache dir does not exist; lci passes

- OS: windows confirmed in the minimal fixture; Linux in `f-py-spec` `pipcache` (47644425755). The Linux leg of the minimal fixture passed on GitHub, because the parallel `withpip` leg saved the same cache key first and `nopip` restored it (race).
- Workflow:
  ```yaml
  - uses: actions/checkout@v4          # requirements.txt exists
  - uses: actions/setup-python@v5
    with:
      python-version: '3.12'
      cache: pip
  - run: python -c "print('no pip install')"
  ```
- Expected (GitHub): job `failure`. `Post Run actions/setup-python@v5`: `##[error]Cache folder path is retrieved for pip but doesn't exist on disk: c:\users\runneradmin\appdata\local\pip\cache`. Fixture `f-min-py-pipcache-post` (run 47645185242).
- Actual (lci): job `success`. lci runs no post step for the shim ("cache is not restored (no action cache locally)").
- Likely cause: no post-step emulation in the setup shim (`internal/shims/setup.go:454-461` `ignoredInputs`, `:700-720`). Lower confidence: this can be accepted design (no action cache). But the main-step cache checks are emulated (ADR 0086), and this failure is deterministic when nothing restores a cache.
- Duplicates: none.

## Ruled out (not reported)

Declared gaps, no fixture needed:
- `actions/setup-dotnet` (all inputs, `dotnet-version` lists, `global-json-file`, `dotnet-version` output, `DOTNET_ROOT`): lci has no shim; the step is a remote action, skipped unless `remote_actions: true` (ADR 0010/0093). `b-remote` ran the real action and matched.
- setup-uv `version`: not installed (ADR 0069/0041 gap, `findings/a.md`). `badpin` (`required-version = "not a version"` in uv.toml) passes in lci for the same reason.
- setup-uv `activate-environment`: note "activate-environment is not applied" (`internal/shims/setup.go:472`).
- setup-java `java-package` (`jre`, invalid `jdk+fx+nope`): note "java-package is not checked" (`internal/shims/setup.go:467`). GitHub fails for the invalid value.
- setup-node `registry-url` (`NODE_AUTH_TOKEN`, `NPM_CONFIG_USERCONFIG`): declared gap, `findings/b.md`.

From the runs:
- A valid version that does not exist (`3.12.99`, `20.99.0`, `1.24.99`, java `99`), `architecture: sparc`: lci keeps the host tool with a warning and a `failure:version-mismatch` gap (ADR 0041/0073). It fails where no host tool exists (WSL node/go). Same as `findings/a.md`.
- Lists where the action takes one version (setup-node `node-version: "20\n22"`) and setup-java `java-version: "17\n21"` (GitHub installs both and sets `JAVA_HOME_17_X64`): lci gives a mismatch warning + gap (#566 rule). Design.
- setup-go `oldstable` on Windows: lci uses the host go 1.27 (stable); GitHub 1.26. ADR 0041: aliases cannot be checked, a note names the found version; ADR 0086: "`go-version: stable` or `oldstable` without a local go takes that release from go.dev". So with a host go, the host wins by design. WSL (no host go) matches.
- setup-node `20.18`: lci takes the cached `20.18.0` (an earlier leg downloaded it); GitHub `20.18.3`. ADR 0073: the tool cache wins before a download.
- `tv/.tool-versions` `python 3.12.4` on Linux: GitHub fails (`3.12.4 ... not found for Ubuntu 26.04`), lci downloads it with uv. Availability, not semantics.
- `cache-hit` `true` on GitHub for setup-go legs: legs of one run share the Actions cache. lci has no action cache (ADR 0042).
- GitHub Windows: `setup-go@v5` after `setup-go@v4` in one job failed with `EEXIST: file already exists, symlink 'D:\hostedtoolcache\...'`. A runner problem, not lci.
- setup-uv@v7 `python-version` output differs (GitHub Linux 3.14.4 with `UV_PYTHON=3.12` from an earlier step; lci 3.12.16): different managed pythons on the hosts; not reduced.
- setup-java on WSL: version shape `N.N.N.N` (host JDK `21.0.13.1`): environment.
- Exit code `-1` for failed `uses:` steps: harness noise.
- ADR 0042 (cache shims) has nothing about setup-python post steps (checked for finding 10).

Checked and matching: setup-python specs `3.x`, `>=3.11 <3.13`, `3.12`, `~3.12.0`, `3.12.x`, v4/v6, `check-latest`, outputs, `Python*_ROOT_DIR`, `PKG_CONFIG_PATH` (Linux), pip-cache dependency failures; pyproject PEP 621 (`>=3.11,<3.14`), poetry `^3.12`, `~=3.12`, `==3.12.*`, CRLF `.python-version`, malformed TOML, missing file; setup-node `.nvmrc` (`v20`, comment line, `node v20.18.0`), `.node-version`, `.tool-versions`, `volta.node` over `engines.node`, ranges `^20`, `20.x`, `>=18 <21`, `v20.18.0`, `20 || 22`, npm cache with dependency paths; setup-go `1.24.x`, `^1.23`, `>=1.22 <1.24`, `stable`, `1.24`, `GOTOOLCHAIN`, GOPATH/bin on PATH, missing version file; setup-java v3/v4/v5 `path`, `JAVA_HOME_<N>_X64`, maven/gradle/sbt cache checks, unknown distribution; setup-uv paths and `UV_PYTHON`; setup-python `update-environment: false` after an earlier setup (`f-chain`).

## Fixtures run

18 fixtures: 8 area fixtures + 10 `f-min-*`.

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| f-py-spec | 12 diffs: F4, F8, F10; rest design (mismatch warning) | 5 diffs: F8, F10; rest design | 47644425755 |
| f-py-files | 32 diffs: F3, F4 | 39 diffs: F3; `.tool-versions` 3.12.4 availability | 47644431816 |
| f-node-files | 10 diffs: F1, F2 | 10 diffs: F1, F2 | 47644436865 |
| f-node-spec | 6 diffs: F8; rest design, noise | 4 diffs: design (list, cached 20.18.0), noise | 47644441919 |
| f-go-spec | 27 diffs: F5, F8; GitHub EEXIST, oldstable alias, cache-hit | 4 diffs: F5, cache-hit | 47644446701 |
| f-java-io | 6 diffs: F9; list, java-package (design) | 6 diffs: same | 47644450355 |
| f-uv-io | 5 diffs: F6; uv version gap | 5 diffs: same | 47644454044 |
| f-chain | 2 diffs: F7, F4 (`python3`) | 1 diff: F7 | 47644458109 |
| f-min-node-devengines | F1 | F1 | 47645147139 |
| f-min-node-json-number | F2 | F2 | 47645151041 |
| f-min-py-v5-files | F3 | F3 | 47645155794 |
| f-min-py-location | F4 | MATCH | 47645159584 |
| f-min-py-twice | F7 | F7 | 47645164174 |
| f-min-go-no-go-line | F5 | F5 | 47645168458 |
| f-min-uv-python-output | F6 | F6 | 47645172964 |
| f-min-unreadable-version | F8 | F8 | 47645177389 |
| f-min-java-version-build | F9 | F9 | 47645181099 |
| f-min-py-pipcache-post | F10 | MATCH (cache race) | 47645185242 |

No area fixture fully matched on both sides. Only `f-min-py-location` (Linux) and `f-min-py-pipcache-post` (Linux) matched. They are reductions that target Windows.
