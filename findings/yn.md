# YN: input handling of the setup-* and psf/black shims

lci `0.0.0-dev+5b2d0a9` on Windows and in WSL (Ubuntu-26.04). Real-action sources read: setup-node v4/v6,
setup-python v5/v6, setup-go v5/v6, setup-java v4, setup-uv v6, psf/black 26.12.0.

Each minimal fixture has one setup step per matrix leg (`continue-on-error: true`), then prints
`DIFF::outcome` and one output. Reproduce any of them with
`python harness/difftest.py all <fixture>` from `D:\Coding\lci-difftest`.
To see the lci notes: in the harness clone, run `lci run --json --no-cache` and read `result.shimmed[]`.

## 1. setup-python and setup-go accept an explicit empty boolean input (`check-latest: ''`, `cache: ''`); GitHub fails the step (false green)

- OS: both. Severity: medium. This is a false green. An empty value often comes from `${{ inputs.x }}` in a reusable workflow.
- Fixture: `yn-min-emptybool` (branch `fx/yn-min-emptybool`). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839057017

```yaml
- uses: actions/setup-python@v5
  with: { python-version: '3.13', check-latest: '' }      # also update-environment: ''
- uses: actions/setup-go@v6
  with: { go-version: '1.22.12', cache: '' }              # also check-latest: '' (cache: false)
```

- Expected (GitHub): the step fails on both OSes. The runner passes `''` as the value, not the action default, and `getBooleanInput` throws:
  `##[error]Input does not meet YAML 1.2 "Core Schema" specification: check-latest`
  (`update-environment`, `cache` are the same). Jobs: ubuntu py_check_latest
  https://github.com/sankalphs/lci-difftest/actions/runs/47839057017/job/146697569865, windows go_cache
  https://github.com/sankalphs/lci-difftest/actions/runs/47839057017/job/146697570253
  (also in `yn-py` run 47838164752 for `allow-prereleases: ''`).
- Actual (lci, Windows and Linux): all 4 steps pass. There is no warning and no note.
- Likely cause: `boolInput` (`internal/shims/artifact_shims.go:357`) puts `""` in the false case, and `setup.go:727` (go `cache`) does the same. `c.Input` does not tell an explicit `''` from an absent input. Fix: when the key is in `c.Inputs`, read `''` as an invalid value.
- Duplicate check: "explicit empty input", "getBooleanInput", "check-latest" on both repos. Related, but not the same: #262 (artifact shims read explicit `''` as absent) and Sathvikar01 #831/#902/#570 (fixed `maybe`, not `''`).

## 2. setup-uv `activate-environment` is not read as a YAML boolean: `maybe` and `''` pass; GitHub fails the step (false green)

- OS: both. Severity: low.
- Fixture: `yn-min-emptybool`, legs `uv_activate_maybe` and `uv_activate_empty`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839057017 (job 146697570433, job 146697569997).

```yaml
- uses: astral-sh/setup-uv@v6
  with: { activate-environment: maybe }    # also ''
```
- Expected (GitHub): `TypeError: Input does not meet YAML 1.2 "Core Schema" specification: activate-environment`. `src/utils/inputs.ts` reads it with `getBooleanInput` at module load, so the step fails for any input set.
- Actual (lci): the step passes. For `maybe` lci gives only the note `activate-environment is not applied; no virtual environment is made or activated`. For `''` it gives nothing.
- Likely cause: `ignoredInputs["uv"]` (`internal/shims/setup.go:474`) only gives a note. Fix: validate the value with the YAML 1.2 rule before the note, for setup-uv v6 and later (the majors where the input exists).
- Duplicate check: "activate-environment" finds only #181 (v5 python-version activation). Same class as #353 (bun `no-cache`).

## 3. `architecture` aliases (`amd64`, `x86_64`) match the host in lci; setup-python/node/go fail on GitHub (false green)

- OS: both. Severity: medium-low. It is silent: no mismatch, no warning, no note.
- Fixture: `yn-min-arch`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839064947

```yaml
- uses: actions/setup-python@v5
  with: { python-version: '3.13', architecture: amd64 }     # also x86_64
- uses: actions/setup-node@v4
  with: { node-version: 20.18.0, architecture: amd64 }
- uses: actions/setup-go@v6
  with: { go-version: 1.22.12, architecture: x86_64, cache: false }
```

- Expected (GitHub), all legs fail on both OSes:
  - `The version '3.13' with architecture 'amd64' was not found for Ubuntu 26.04.` (python, also `x86_64`)
  - `Unable to find Node version '20.18.0' for platform linux and architecture amd64.`
  - `Unable to find Go version '1.22.12' for platform linux and architecture x86_64.`

  The actions use the value as given: python and node compare it with the manifest/dist arch names (`x64`, `x86`, `arm64`). setup-go v6 `src/system.ts` `getArch` maps only `x64`, `x32` and `arm`. Other `NormArch` aliases (`aarch64`, `i686`, `armv7l`, ...) were not run. On an x64 host they normalize to another arch, so lci probably reports a mismatch there, not a silent pass.
- Actual (lci): all 8 legs pass. `result.shimmed[].mismatch` is false, with no warning.
- Likely cause: `NormArch` (`internal/shims/setup.go:486`) maps the input with the GOARCH/uname aliases before the compare at `setup.go:657`. Fix: use `NormArch` only for the host side. Treat an input that is not an arch name of that action as a mismatch, or fail the step as the action does.
- Duplicate check: "architecture", "amd64", "NormArch" on both repos. Sathvikar01 #101/#870/#903 compare the arch, but not the aliases. No duplicate.

## 4. A byte order mark in `pyproject.toml` / `package.json` is stripped by lci; setup-python and setup-node fail on GitHub (false green)

- OS: both. Severity: low. Windows editors and PowerShell 5 `-Encoding UTF8` write a BOM.
- Fixture: `yn-min-bom`. Files: `py/pyproject.toml` = BOM + `[project]\nrequires-python = ">=3.12"`; `node/package.json` = BOM + `{"name": "x", "engines": {"node": "20.18.0"}}`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839075495

```yaml
- uses: actions/setup-python@v5
  with: { python-version-file: py/pyproject.toml }
- uses: actions/setup-node@v4
  with: { node-version-file: node/package.json }
```
- Expected (GitHub), both OSes:
  - setup-python@v5 `python-version-file: py/pyproject.toml`: `##[error]Unknown character "65279" at row 1, col 2, pos 1:` (the TOML parser refuses the BOM). Step fails.
  - setup-node@v4 `node-version-file: node/package.json`: `JSON.parse` refuses the BOM, so the action takes the whole trimmed text as the version: `Unable to find Node version '{"name": "x", "engines": {"node": "20.18.0"}}' ...`. Step fails.
- Actual (lci): both steps pass (`outcome=success`). Node selects v20.18.0 (`node_pinned=yes`). The leg did not print the python version. No note.
- Likely cause: `requestFrom` (`internal/shims/setup.go:408`), `parseVersionFile` (`versionfile.go:43`) and `nodeManifestVersion` (`versionfile.go:278`) remove `\ufeff` before they parse. `nodeAutoCache` already knows that JSON.parse refuses a BOM (`setup.go:1224`). Plain files (.nvmrc, .python-version) are probably fine, because JS `trim()` strips the BOM too. That is from reading the source, not from a run.
- Duplicate check: "BOM", "byte order mark" find only #309/#285 (other areas). No duplicate.

## 5. setup-python `.tool-versions` is read by words, not with the action's regex: another interpreter is selected

- OS: both. Severity: medium-low. The step passes on both sides, but lci selects a different python, sets outputs that GitHub leaves empty, or the reverse.
- Fixture: `yn-min-py-tv` (setup-python@v5). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839085261

| file (content) | GitHub (v5; v6 has the same parser) | lci |
|---|---|---|
| `two/.tool-versions` (`python 3.13 3.12`, asdf several versions) | `No Python version found` + PATH python, `python-version` output empty | 3.13, output set |
| `comment/.tool-versions` (`python 3.13 # pinned`) | same as above: no version | 3.13, output set |
| `nospace/.tool-versions` (`python3.13`) | 3.13 | note `has no python version; using the tool on PATH`, no output |
| `named/ci.tool-versions` (`python 3.13`) | read as .tool-versions (`versionFile.match('.tool-versions')` is a substring regex): 3.13 | read as a plain file: note `cannot read the version request "python 3.13"`, host python (3.11 Windows / 3.14 WSL) |

```yaml
- uses: actions/setup-python@v5
  with: { python-version-file: two/.tool-versions }   # each file of the table, one per leg
```

- GitHub regex (`src/utils.ts` getVersionInputFromToolVersions): `^\s*python\s*v?\s*(?<version>[^\s]+)\s*$`, lines starting with `#` skipped.
- Likely cause: `toolVersions` (`internal/shims/versionfile.go:221`) takes `strings.Fields(l)[1]` when `f[0]` is the plugin name. `plainPythonFile`/`parseVersionFile` (`versionfile.go:53`, `:137`) compare the base name with `.tool-versions` exactly.
- Duplicate check: "tool-versions" on both repos: #43 (java), Sathvikar01 #812 (java distribution). No duplicate.

## 6. setup-python `~=3.12` (input or `requires-python`) is read as PEP 440 in lci; the action reads it as node-semver `~3.12` (3.12.x)

- OS: both. Severity: low-medium. lci reports a match it does not have: GitHub gives 3.12.x, lci gives 3.13 (Windows) or 3.14 (WSL) with no mismatch.
- Fixture: `yn-min-py-tilde` (`pyproject.toml` `requires-python = "~=3.12"`, and `python-version: '~=3.12'`). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839093026 (`minor=3.12` in all 4 jobs).
```yaml
- uses: actions/setup-python@v5
  with: { python-version-file: pyproject.toml }   # requires-python = "~=3.12"; also python-version: '~=3.12'
```

- Expected (GitHub): `semver.validRange('~=3.12', loose)` reads `~` + `=3.12`, which is `>=3.12.0 <3.13.0`. The action selects 3.12.x.
- Actual (lci): `minor=3.13` (Windows) / `3.14` (WSL). No note.
- Likely cause: `matchOne` case `"~="` (`internal/shims/version.go:463`) uses PEP 440 compatible release (>=3.12, <4). For setup-python, `~=X.Y` should be `~X.Y`, as the action reads it. The `~=` case looks deliberate, but no origin issue was found.
- Duplicate check: "requires-python", "~=", "PEP 440", "compatible release" on both repos: Sathvikar01 #154/#270/#361/#783 are about which key is read, not the operator. No duplicate.

## 7. setup-go reads `.go-version` / `.tool-versions` more loosely than the action (comment lines, plugin name `go`, several versions)

- OS: both. Severity: medium-low. The comment and several-versions cases are false greens. With `go` as the plugin name, lci pins a version that GitHub ignores.
- Fixture: `yn-min-go-vfile` (setup-go@v6, `cache: false`). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839102736

```yaml
- uses: actions/setup-go@v6
  with: { go-version-file: comment/.go-version, cache: false }   # each file of the table, one per leg
```

| file (content) | GitHub v6 | lci |
|---|---|---|
| `comment/.go-version` (`# pinned for CI\n1.22.12`) | fails: `Unable to find Go version '# pinned for CI\n1.22.12'` (any other file: `contents.trim()`) | passes, go 1.22.12 |
| `goname/.tool-versions` (`go 1.22.12`) | success, no version (regex `^golang\s+([^\n#]+)`): PATH go, `go-version` not 1.22.12 | go 1.22.12 |
| `two/.tool-versions` (`golang 1.22.12 1.21.4`) | fails: `Unable to find Go version '1.22.12 1.21.4'` | passes, go 1.22.12 |

- Likely cause: in `parseVersionFile` (`internal/shims/versionfile.go:114`), the default branch `firstLine` skips `#` lines. `toolVersionsNames["go"]` (`versionfile.go:22`) also takes `go`, and `toolVersions` takes only the second word.
- Duplicate check: ".go-version", "tool-versions" find #40/#53/#117/#141 (other setup-go cases). No duplicate. v5 behaves differently again: see the #50 comment candidate.

## 8. setup-node version files: `.tool-versions` with a trailing comment passes, and package.json keys are matched case-insensitively

- OS: both. Severity: low.
- Fixture: `yn-min-node-vfile`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839113855

```yaml
- uses: actions/setup-node@v4
  with: { node-version-file: tv/.tool-versions }   # also case/package.json
```
  - `tv/.tool-versions` = `nodejs 20.18.0 # pinned`. GitHub: no line matches `^(?:node(js)?\s+)?v?([^\s]+)$`, so the whole text is the version: `Unable to find Node version 'nodejs 20.18.0 # pinned'`, and the step fails (job 146697771407). lci: passes with node 20.18.0. `toolVersions` (`versionfile.go:53`/`:221`) runs before the setup-node rules, so lci reads it as asdf.
  - `case/package.json` = `{"Engines": {"node": "20.18.0"}}`. GitHub: `manifest.engines` is undefined, so `##[warning]Could not determine node version ... Falling back` and the PATH node (job 146697771329). lci: node 20.18.0, because `packageJSONNode` (`versionfile.go:237`) unmarshals into a Go struct, and Go matches JSON keys case-insensitively. By code reading, the same applies to `Volta`/`NODE`/`DevEngines` (not run).
- Duplicate check: #51 (non-object package.json) and #50 (devEngines on v4/v5) are other cases. No duplicate.

## 9. psf/black shim on Windows runs `python3` (the Microsoft Store stub) instead of `python`: the step fails (false red)

- OS: Windows. Severity: medium on Windows hosts. The `python3.exe` App Execution Alias is on PATH by default on Windows 10/11, also when python.org Python is installed.
- Fixture: `yn-min-black` (only formatted files, no setup-python step). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47839121638
- Expected (GitHub, windows `default` job 146697800419): success. On Windows the action's composite step runs `python` (`if [ "$RUNNER_OS" == "Windows" ]; then runner="python"`).
- Actual (lci, Windows host where `where python3` = `...\WindowsApps\python3.exe` and `python` = python.org 3.11): every black step fails in 0.4 s:

```
Python was not found; run without arguments to install from the Microsoft Store, ...
##[error]psf/black: python -m venv exited with 9009: %!w(<nil>)
```

  (`lci logs t.yml/t --leg 4 --step 2`). A setup-python step before black does not help. In wave-1 `yn-black` (setup-python 3.12.4 first, run https://github.com/sankalphs/lci-difftest/actions/runs/47838200775), all 4 Windows lci legs also failed with the same stub error (`lci logs t.yml/t --leg 4 --step 3`). The reason: the lci setup-python venv on Windows has no `python3`, which is #52. So `python3` still resolves to the stub.

```yaml
- uses: actions/checkout@v4
- uses: psf/black@26.12.0          # ok.py is formatted
```

- Likely cause: `black` (`internal/shims/black.go:27`) looks up `python3` before `python` on every OS. Relation to #52: #52 is about the setup-python venv on Windows (no `python3`, no `pythonLocation\python.exe`). This finding happens with or without setup-python. Fixing #52 would hide it only after a setup-python step. Fix: on Windows use `python`, as the action does. lci already detects the Store stub elsewhere. Second, cosmetic bug: `black.go:43` formats a nil error with `%w`, which prints `%!w(<nil>)`.
- Duplicate check: "black python3", "black Windows", "Microsoft Store python" on both repos: Sathvikar01 #520 (venv reuse) only. No duplicate.

## 10. psf/black `src: ''` checks the workspace in lci; GitHub black fails (`One of 'SRC' or 'code' is required.`)

- OS: both (on the Windows host, finding 9 hides it). Severity: low (false green).
```yaml
- uses: psf/black@26.12.0
  with: { src: '' }                # only formatted files in the repo
```

- Fixture: `yn-min-black` leg `src_empty`. GitHub: failure on both OSes (ubuntu job 146697800238): `Usage: black [OPTIONS] SRC ...` / `One of 'SRC' or 'code' is required.`, exit 1. The action passes `shlex.split('')` = no paths.
- Actual (lci, WSL): success. lci runs `black --check --diff .`.
- Likely cause: `black.go:72` replaces an empty `src` with `.`. For `options`, the code checks whether the key is present (`c.Inputs["options"]`). `src` needs the same check.
- Duplicate check: "black src" finds Sathvikar01 #815 (shlex quoting). No duplicate.

## 11. psf/black `output-file` input is ignored with no note (no file written)

- OS: both. Severity: low. A later step that reads the file fails in lci only.
- Fixture: `yn-min-black` leg `output_file` (`output-file: black-out.txt`). GitHub (black 26.1.0 and later): `Black output written to black-out.txt`, and a later step sees the file (`outfile=yes`, ubuntu job 146697800492, windows job 146697799869).
```yaml
- uses: psf/black@26.12.0
  with: { output-file: black-out.txt }
- shell: bash
  run: test -f black-out.txt
```

- Actual (lci, WSL): the black step passes, but there is no file (`outfile=no`) and no note. On the Windows host, black fails first (finding 9), so the Windows side comes from code reading only.
- Likely cause: `black.go` does not read `output-file`. The composite step also writes the output to the step summary when `summary` is true (default), and lci does not, also without a note. The summary could not be compared through the API.
- Duplicate check: "output-file black" on both repos: none. ADR 0082 does not mention it.

## Comment candidates

- **#55** (unreadable request passes with a note): more forms that pass on the Windows host (host node), where GitHub fails. The WSL legs fail, because there is no host node and the download fails:
  - node `lts/bogus`: `Unable to find LTS release 'bogus' for Node version 'lts/bogus'.`
  - node `stable`: `Unable to find Node version 'stable'`
  - `.nvmrc` = `20.18.0 # LTS`: `Unable to find Node version '20.18.0 # LTS'`. lci note: `cannot read the version request "20.18.0 # LTS"; found node 24.16.0`.
  - setup-go@v6 `go-version: latest`: `Unable to find Go version 'latest' for platform linux and architecture x64.`. This passes on the Windows lci host (host go). It fails in WSL, where lci has no host go and the download fails. The `aliases` map (`version.go:246`) is shared by all tools, so `latest`/`node`/`stable`/`lts` pass for go/python too.

  Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47839113855 (`.nvmrc`), https://github.com/sankalphs/lci-difftest/actions/runs/47838174485 (`yn-node`: `lts/bogus`, `stable`), https://github.com/sankalphs/lci-difftest/actions/runs/47838184039 (`yn-go` `latest6`, job 146694541943).
- **#50** (newer-major rules on older majors): setup-go@v5 has no `.tool-versions` parser (`contents.trim()`). `golang 1.22.12` fails on GitHub: `Unable to find Go version 'golang 1.22.12'` (wave-1 `yn-go` `tv5`, https://github.com/sankalphs/lci-difftest/actions/runs/47838184039, jobs 146694541835 and 146694542165). `go 1.22.12` fails the same way (`'go 1.22.12'`, `yn-min-go-vfile` `v5_tool_versions`, job 146697735033). lci passes with go 1.22.12 in both cases.
- **setup-java `java-package: bogus`** (the shim gives the note `java-package is not checked`, by design in `ignoredInputs`): GitHub fails (`Could not find satisfied version for SemVer '25'.`, yn-min-java jobs 146703561001 and 146703560932). lci passes on both OSes. Also low: with `cache: bogus`, GitHub installs the JDK and sets the `version` output before the cache error. lci fails before it sets outputs, so with `continue-on-error` the `version` output is `25` on GitHub and empty in lci (`checkJavaCache` runs first, `setup.go:749`).
- **ADR 0082 / psf/black `use_pyproject`** (documented as "not applied, a note"): `use_pyproject: true` with no pyproject.toml fails on GitHub (`'with.use_pyproject' input requires a pyproject.toml file.`, job 146697800361), and it passes in lci (WSL). The same applies to a pyproject.toml without a `black` dependency. If the design stays, this is a false green to note in the ADR.

## Checked and matching

`yn-min-checks` (https://github.com/sankalphs/lci-difftest/actions/runs/47840546907) gave no diff on either OS:
- setup-node `check-latest: maybe` passes on both sides (the action compares strings, no error).
- setup-node `cache: bogus` fails on both sides (`Caching for 'bogus' is not supported`).
- setup-python `check-latest: maybe` fails on both sides (YAML 1.2 Core Schema error).
- setup-python with no version request passes on both sides, and `python-version` is empty on both.
- psf/black on a badly formatted file (`src: bad`) fails on both sides. On WSL, lci runs black and gets exit 1, as GitHub does. On the Windows host, lci fails earlier on the Store stub (finding 9). Neither side makes annotations other than the runner's exit-code line.

`yn-min-java` (setup-java@v4, https://github.com/sankalphs/lci-difftest/actions/runs/47840783002):
- These outcomes match: no `distribution` (`Input required and not supplied: distribution`), `distribution: bogus` (`No supported distribution was found for input bogus`), missing `java-version-file` (ENOENT), `cache: bogus` (fails on both sides), `.java-version` with a `#` comment line, `.java-version` with a BOM, and `check-latest: maybe` (setup-java uses its own string compare, no error).
- The java version differs on WSL (lci 21, GitHub 25). Here the WSL java on the clean PATH is Temurin 21, so lci reports a mismatch gap: environment.

Other matches from wave 1:
- setup-python `.tool-versions` `python v3.12.4` (Windows: both read 3.12.4).
- setup-node `package.json` `engines.node` as a number: both fail. GitHub: `versionSpec.includes is not a function`; lci: unmarshal error.
- setup-uv `enable-cache: True`: both pass.

Not run, by source reading only: setup-node/python `cache-dependency-path` globs, `token`, unknown inputs (the shims ignore them, as the actions do), and setup-java `overwrite-settings` (string compare in setup-java, like `check-latest`).

## Ruled out

- `yn-py`: `pyne` (`requires-python = ">=3.10,!=3.11.*"`): both select a python. The minor differs (GitHub 3.15, lci 3.13/3.14) because of host and tool-cache contents, not a parse difference.
- `yn-py`, `yn-black` ubuntu legs with `3.12.4`: GitHub has no 3.12.4 build for Ubuntu 26.04 (`not found for Ubuntu 26.04`). This is environment, so the minimal fixtures use `3.13`.
- `yn-py` Windows `ckempty` leg: the lci bash step died with `0xC000012D` (out of commit memory on the host). Linux and `yn-min-emptybool` confirm finding 1.
- Mismatch results (for example several `go-version` lines, `architecture: bogus`) are reported gaps by design, not findings.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| yn-py | diffs (findings 1, 3, 4, 5, 6) | diffs (same) |
| yn-node | diffs (3, 4, 8, #55) | diffs (3, 4, 8) |
| yn-go | diffs (1, 3, 7, #50, #55) | diffs (same) |
| yn-uv | diffs (2) | diffs (2) |
| yn-black | diffs (9: all lci legs hit the stub; 11) | GitHub setup-python 3.12.4 unavailable (env) |
| yn-min-emptybool | diffs (1, 2) | diffs (1, 2) |
| yn-min-arch | diffs (3) | diffs (3) |
| yn-min-bom | diffs (4) | diffs (4) |
| yn-min-py-tv | diffs (5) | diffs (5) |
| yn-min-py-tilde | diffs (6) | diffs (6) |
| yn-min-go-vfile | diffs (7, #50) | diffs (7, #50) |
| yn-min-node-vfile | diffs (8, #55) | diffs (8) |
| yn-min-black | diffs (9, 11) | diffs (10, 11, use_pyproject) |
| yn-min-checks | MATCH | MATCH |
| yn-min-java | diffs (java-package note; cache_bogus output) | diffs (same + java 21 env) |

Logs: `findings/out_yn_1.log` (wave 1), `out_yn_2.log` (reruns + compare), `out_yn_3.log` (minimal fixtures), `out_yn_4.log` (lci shim notes, Windows), `out_yn_5.log` (yn-min-checks, yn-min-java).
Large downloads: none locally (pip `black==26.12.0` only; all toolchain versions were already in both lci tool caches). GitHub downloaded Temurin 25 for yn-min-java.
