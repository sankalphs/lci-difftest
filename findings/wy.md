# WY findings: Python projects (setup-python, setup-uv, uv, venv)

lci 5b2d0a9 (Windows 11 host and WSL Ubuntu 26.04) against GitHub-hosted runners (ubuntu-latest is Ubuntu 26.04 now). All five findings are also in the source at HEAD eb984809.

## 1. setup-python `python-version` input: `!=3.12`, `>=3.11,<3.13` (comma), `latest`, `stable` pass in lci; GitHub fails the step (false green)

- OS: both. Severity: medium (false green; `lci push` posts green for a job that always fails on GitHub).
- lci version: 5b2d0a9 (Windows and WSL).
- Fixture: `wy-pyspec` (17 input forms, one job each). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48026625443
  - `ne` (`!=3.12`): job https://github.com/sankalphs/lci-difftest/actions/runs/48026625443/job/147340805487: `##[error]The version '!=3.12' with architecture 'x64' was not found for Ubuntu 26.04.`
  - `comma` (`>=3.11,<3.13`): job .../job/147340805519: `##[error]The version '>=3.11,<3.13' with architecture 'x64' was not found ...`
  - `latest`: job .../job/147340805533: `##[error]The version 'latest' with architecture 'x64' was not found ...`; `stable`: job .../job/147340805467, same error.
  - Windows legs fail the same way (jobs 147340805641, 147340805663, 147340805730, 147340805530).
- Actual (lci, Windows and WSL): all four steps `success`, `python-version` output set, a venv of the host python on PATH. `!=3.12` and `>=3.11,<3.13` give no note and no mismatch (`using the local python 3.11.9`). `latest`/`stable` give only `##[notice]cannot check the alias latest; found python 3.11.9`. `--strict` was not run.
- Related low part (same fixture): `===3.12` is read by GitHub as `=3.12` (node-semver strips `=` and `v` before the version) and gives 3.12; lci says `##[notice]cannot read the version request "===3.12"; found python 3.11.9` and runs the job on 3.11 (Windows) / 3.14 (WSL), as a pass.
- Same rule in a version file (`wy-pyfile`, run https://github.com/sankalphs/lci-difftest/actions/runs/48026635721): `pyproject.toml` `requires-python = "!=3.11"` is dropped by setup-python (`Extracted !=3.11 from ver/ne.toml`, then `##[warning]The python-version input is not set. The version of Python currently in PATH will be used.`, no outputs, no `pythonLocation`); lci takes it as a request: `python-version`/`python-path` outputs, `pythonLocation`, a venv (job .../job/147340840328). Note: `>=3.10,!=3.11.*` IS accepted by setup-python (3.15.2) and lci matches there.
- Minimal workflow (fixture `wy-min-pyspec`):
  ```yaml
  on: push
  jobs:
    spec:
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
          v: ['!=3.12', '>=3.11,<3.13', 'latest']
      runs-on: ${{ matrix.os }}
      steps:
        - uses: actions/setup-python@v5
          with:
            python-version: ${{ matrix.v }}
        - run: python -VV
  ```
- Minimal run: https://github.com/sankalphs/lci-difftest/actions/runs/48027288611 (all 6 jobs fail on GitHub; all 6 legs pass in lci on Windows and WSL).
- Reproduce: `git clone -b fx/wy-min-pyspec https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Expected: the step fails as on GitHub (`version ... was not found`), or at least a mismatch (fails under `--strict`).
- Likely cause: `internal/shims/version.go` `MatchVersion`/`matchAll`: for python the request is read with PEP 440 additions (`!=` in `matchOne`, `,` as a separator in `matchAll` line 399) that node-semver does not have; setup-python passes the input to `semver` unchanged (only version files get `,` -> ` `, and invalid file ranges are dropped). `aliases` (`latest`, `stable`, ...) are node/go aliases; setup-python has none. ADR 0041 lists "pip forms (`~=`, `==3.12.*`, commas)" as matched: for setup-python only `==3.12.*` is valid semver (`=` + `=3.12.*`).
- Duplicate check: #366 (`~=` read as PEP 440, open) is the same root (PEP 440 vs node-semver) for another operator; #55 covers requests lci cannot read (mismatch), not requests lci reads but GitHub refuses. Searches "!=", "python-version latest", "comma" on sankalphs/lci and Sathvikar01/lci: no match. Could be filed as one issue or as a comment on #366.

## 2. setup-python shim applies `pip-version` / `pip-install` to majors that do not have them (v5: both; v6.0.0 and v7: `pip-install`): false red, and pip is changed

- OS: both. Severity: medium (false red; with a valid value the job runs on another pip than on GitHub).
- lci version: 5b2d0a9.
- Inputs per tag (action.yml): v5 has neither; `v6.0.0` has `pip-version` only; v6 (v6.3.0) has both; v7 removed `pip-install` (release v7.0.0 "Remove the pip-install input", actions/setup-python#1336). GitHub warns `Unexpected input(s) 'pip-install', valid inputs are [...]` and ignores the input.
- Fixture `wy-pipmajor` (one job per case, python 3.12). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48026644585
  - `p5bad` (`@v5`, `pip-version: abc`): GitHub step success with the warning (job 147340868379); lci step fails (`invalid pip-version "abc"`).
  - `p5ver` (`@v5`, `pip-version: 23.1.2`): GitHub pip stays the default (`pip_pinned=no`, job 147340868150); lci installs pip 23.1.2 (`pip_pinned=yes`).
  - `p5inst` (`@v5`), `p600inst` (`@v6.0.0`), `p7inst` (`@v7`) with `pip-install: ./wy-no-such-dir`: GitHub success with the warning (jobs 147340868183, 147340868246, 147340868236); lci fails the step (`failed to install pip packages`).
  - Controls match: `@v6` `pip-install` fails on both; `@v6`/`@v7` `pip-version` pins on both.
- Minimal workflow (fixture `wy-min-pipmajor`):
  ```yaml
  jobs:
    v5-pip-version:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/setup-python@v5
          with: {python-version: '3.12', pip-version: '23.1.2'}
        - run: python -m pip --version   # GitHub: default pip; lci: 23.1.2
    v7-pip-install:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/setup-python@v7
          with: {python-version: '3.12', pip-install: ./no-such-dir}   # GitHub: warning, success; lci: step fails
  ```
- Minimal run: https://github.com/sankalphs/lci-difftest/actions/runs/48027298788 (GitHub: v5 pip not pinned, v7 pip-install success with the warning; lci: pinned, v7 job fails, Windows and WSL).
- Reproduce: `git clone -b fx/wy-min-pipmajor https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Expected: inputs that the action version does not declare are ignored (a warning), as for #50.
- Likely cause: `internal/shims/setup.go` `pipVersion` (line ~1001) and `pipInstall` (line ~1022) run for every ref; no `actionMajor(c.Uses)` / tag check (the features came from Sathvikar01/lci#198 and Sathvikar01/lci#231 for v6).
- Duplicate check: #50 (closed) is the same class (newer-major rules on older majors) for other rules; #320 is about refused refs. Searches "pip-version", "pip-install" on both repos: only Sathvikar01/lci#198 / Sathvikar01/lci#231 (feature missing). No duplicate.

## 3. setup-uv v10: `version-file: .tool-versions` with a `python` line does not set `UV_PYTHON` (and the `python-version` output)

- OS: both. Severity: medium-low (uv runs the project on another python than on GitHub; no note).
- lci version: 5b2d0a9 (HEAD eb984809 has the same code: `toolVersions` in `internal/shims/versionfile.go` reads only the uv line).
- setup-uv v10.0.0 (astral-sh/setup-uv#996, "Read Python version from .tool-versions"): when neither `python-version` nor `UV_PYTHON` is set, the `python` entry of the selected `.tool-versions` is exported as `UV_PYTHON`. v7 does not (control matches).
- Fixture `wy-uvfile` job `tv10` (`tv/.tool-versions` = `uv 0.8.13` / `python 3.12.4`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48027739086, jobs 147344563091 (ubuntu) and 147344562988 (windows): log `Set UV_PYTHON to 3.12.4`, `UV_PYTHON=3.12.4`, output `python-version=3.12.4`.
- Actual (lci, both hosts): `UV_PYTHON` empty, `python-version` output = the python of `uv python find` (3.14.7 Windows, 3.12.16 WSL). No note.
- Minimal workflow (fixture `wy-min-uvfile`, job `tool-versions`):
  ```yaml
  - uses: actions/checkout@v4
  - uses: astral-sh/setup-uv@v10.4.2
    with:
      version-file: tv/.tool-versions   # "uv 0.8.13\npython 3.12.4"
      enable-cache: false
  - run: echo "UV_PYTHON=$UV_PYTHON"     # GitHub 3.12.4, lci empty
  ```
- Minimal run: https://github.com/sankalphs/lci-difftest/actions/runs/48028125539 (jobs 147345885155 / 147345885606: `UV_PYTHON=3.12.4`; jobs 147345885732 / 147345885660: uv 0.8.13, success). lci (Windows and WSL): `UV_PYTHON` empty; `pyproject-dependency` fails.
- Reproduce: `git clone -b fx/wy-min-uvfile https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Likely cause: `internal/shims/setup.go` uv branch (UV_PYTHON only from the `python-version` input, line ~878); the version-file reader returns only the uv version. Needs a v10+ rule (`actionMajor(c.Uses) >= 10`): python entry -> `UV_PYTHON` and the `python-version` output, unless `python-version` input or `UV_PYTHON` in the env.
- Duplicate check: "setup-uv tool-versions", "UV_PYTHON" on both repos: none. #50 (closed) is the opposite direction (newer rules on older majors).

## 4. setup-uv `version-file` with uv pinned as a dependency (pyproject `dependencies`, `requirements.txt`, `uv.lock`): lci fails the step or cannot read it; GitHub installs that uv

- OS: both. Severity: medium for pyproject (false red), low for the other two (wrong uv with a notice/gap).
- lci version: 5b2d0a9; same code on HEAD.
- setup-uv docs (advanced-version-configuration.md): `version-file` may be a `pyproject.toml`/`uv.toml` with `required-version`, or uv "defined as a dependency in `pyproject.toml` or `requirements.txt`", or `uv.lock`.
- Fixture `wy-uvfile`, run https://github.com/sankalphs/lci-difftest/actions/runs/48027739086 (all GitHub jobs success, log `Found version for uv in .../deps/pyproject.toml: 0.8.13`, same for `req/requirements.txt` and `lock/uv.lock`):
  - `deps` (`deps/pyproject.toml`, `dependencies = ["uv==0.8.13"]`, no `[tool.uv]`): jobs 147344563141 / 147344563014. lci (both hosts): step fails `##[error]Could not determine uv version from file: deps/pyproject.toml` (false red).
  - `req` (`requirements.txt` = `# tools` / `uv==0.8.13`): lci `##[notice]cannot read the version request "uv==0.8.13"`, a version gap; WSL runs uv 0.13.13 (GitHub 0.8.13).
  - `lock` (`uv.lock` with `[[package]] name = "uv" version = "0.8.13"`): lci reads the first line: `##[notice]cannot read the version request "version = 1"`; WSL runs 0.13.13.
- Minimal workflow (fixture `wy-min-uvfile`, job `pyproject-dependency`):
  ```yaml
  - uses: actions/checkout@v4
  - uses: astral-sh/setup-uv@v10.4.2
    with:
      version-file: deps/pyproject.toml   # [project] dependencies = ["uv==0.8.13"]
      enable-cache: false
  ```
- Expected: uv 0.8.13 is the request (lci: match or mismatch), the step passes.
- Likely cause: `internal/shims/versionfile.go` `parseVersionFile` case `pyproject.toml`/`uv.toml` for uv (line ~101) reads only `[tool.uv] required-version` and returns no request; the explicit-file rule (Sathvikar01/lci#690) then fails the step. `requirements.txt` and `uv.lock` fall to `default: firstLine`.
- Duplicate check: Sathvikar01/lci#690 (explicit version file without a pin accepted) made lci fail here; Sathvikar01/lci#649 (required-version in default files). No issue for uv-as-dependency files.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wy-pyspec | 4 false greens (ne, comma, latest, stable) + teq minor | same |
| wy-pyfile | ne (dropped request) + teq | ne; exact/teq (3.12.4 has no Ubuntu 26.04 build on GitHub: environment) |
| wy-pipmajor | 4 diffs (finding 2) | same (+ echo step fails after the shim failure: WSL /usr/bin/python has no pip, environment) |
| wy-pyenv (rerun, run 48028929494) | Python.h not under pythonLocation | python3.pc and Python.h not under pythonLocation; `noenv` shown as diff only because the harness got an empty GitHub log for job 147348616440 (`gh run view --log` has the same 13 values as lci) |
| wy-min-pyspec | 3 diffs (finding 1) | 3 diffs (finding 1) |
| wy-min-pipmajor | 2 diffs (finding 2) | 2 diffs (finding 2) |
| wy-uv (1st, `@v10`) | GitHub refused `setup-uv@v10` (no major tag): #320 | same |
| wy-uv (`@v10.4.2`) | env keys (finding 5), cache-hit (#41), v10 leg red: shared .venv (design) | env keys (finding 5), cache-hit (#41) |
| wy-uvfile | tv10 (3), deps/req/lock (4), version/python-find env diffs | same |
| wy-min-uvfile | 2 diffs (findings 3, 4) | same |
| wy-venv | base pip list (GitHub image pipx etc.), python3 = Store stub (#52) | MATCH |

## Comment candidates

- **#445** (setup-java failed dep-file check drops outputs and env) has a setup-python twin: `wy-pipmajor` `p6inst` (`@v6`, `pip-install: ./wy-no-such-dir`, `continue-on-error: true`). GitHub sets up python 3.12 before pip-install fails (`Successfully set up CPython (3.12.16)`, then `##[error]Failed to install pip packages`), and the next step's `python -m pip --version` is pip 26.3 (job https://github.com/sankalphs/lci-difftest/actions/runs/48026644585/job/147340868367). lci drops the PATH/env of the failed step: the next step uses the host python (WSL `/usr/bin/python`, no pip: the step fails; Windows host 3.11 by chance passes).
- **#320** `astral-sh/setup-uv@v10` (also `@v8`, `@v9`): setup-uv has no major tags since v8; GitHub fails Set up job (`Unable to resolve action astral-sh/setup-uv@v10, unable to find version v10`, run https://github.com/sankalphs/lci-difftest/actions/runs/48027307548, also the matrix leg with that step under `if: false`); lci runs the shim, green.
- **#366** if finding 1 is not filed alone: the same PEP 440 vs node-semver root also covers `!=` and commas in the input (false green) and `===` (wrong python).


## Notes

- Not tested: `cache: pip|pipenv|poetry` with `cache-dependency-path` (heavily filed: #57, #152, ADR 0086), pypy/graalpy (ADR 0041 cannot check), setup-uv `activate-environment`/`venv-path` and `enable-cache: true` (ADR 0069 notes; #41), pipx (not on the lci hosts), `allow-prereleases` (#116), `--strict` runs.
- ADR 0086 consequence (pythonLocation is the venv): besides `LD_LIBRARY_PATH`, `PKG_CONFIG_PATH` (`$pythonLocation/lib/pkgconfig`) has no `python3.pc` and `$pythonLocation/include` has no `Python.h` (GitHub: both there; `wy-pyenv`, run https://github.com/sankalphs/lci-difftest/actions/runs/48026653880). `pkg-config python3` / CMake builds that read these find nothing or the system python. Design (ADR 0086 s021); a doc note at most.
- (low, not confirmed beyond the env keys) setup-uv does not export `UV_PYTHON_INSTALL_DIR`; uv python downloads in later steps go to the user's home and persist

  - OS: both. Severity: low (state outside the run, ADR 0087 home; GitHub keeps them in `RUNNER_TEMP`).
  - GitHub (setup-uv v7 and v10.4.2, both OS): `Set UV_PYTHON_INSTALL_DIR to /home/runner/work/_temp/uv-python-dir` (`D:\a\_temp\uv-python-dir`). Fixture `wy-uv`, run https://github.com/sankalphs/lci-difftest/actions/runs/48027729714 (jobs 147344531692, 147344531855): `env_keys=UV_PYTHON,UV_PYTHON_INSTALL_DIR,` (Windows also `UV_TOOL_BIN_DIR,UV_TOOL_DIR`).
  - lci: `env_keys=UV_PYTHON,` only. A `uv run`/`uv python install` that needs a python then writes `~/.local/share/uv/python` (`%APPDATA%\uv\python`), which stays after the run. In the first wy-uv run lci's uv 0.8.13 on Windows downloaded cpython-3.14.0rc2 for `UV_PYTHON=3.14` (into my own `UV_PYTHON_INSTALL_DIR` under RUNNER_TEMP, so nothing was left in home).
  - ADR 0069 says the Windows `UV_TOOL_DIR`/`UV_TOOL_BIN_DIR` defaults are not set (design); `UV_PYTHON_INSTALL_DIR` is not mentioned.
  - Duplicate check: "UV_PYTHON_INSTALL_DIR" on both repos: none. Sathvikar01/lci#650 is about the tool-dir inputs. Could be a comment on #41 (UV_CACHE_DIR) instead.

- Not tested (risk to the shared tool cache): `pip-version` with `update-environment: false` runs pip in the selected interpreter itself (ADR 0086), which in lci is a host or shared tool-cache python, so a pin persists across runs and repositories (GitHub: one ephemeral runner). `pip-install` with `update-environment: false` installs into the python on PATH (the user's python). Possible comment on #427 / ADR 0076.
- setup-uv dropped its major tags in v8 (release v8.0.0 "Remove update-major-minor-tags workflow"): `astral-sh/setup-uv@v8`/`@v9`/`@v10` fail "Unable to resolve action" on GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/48027307548) and run green in lci. This is #320 (unresolvable ref); worth a comment there, as this is a likely real-world mistake.
- setup-python v7 adds `mirror`/`mirror-token` (python download source); lci downloads with uv and ignores them (not tested).

## Checked and matching

- setup-python@v5 input forms: `v3.12`, `3.12.x`, `>= 3.12 <3.13`, `3.12 || 3.13`, `=3.12`, `==3.12`, `3.12.*`, `~3.12.0`, `>3.12 <3.14` (3.13), `<=3.12 >=3.12`, `^3.12.0 <3.13`, `3.12.X`.
- setup-python@v6 pyproject forms: `>=3.12,<3.13`, `==3.12.*`, `== 3.12`, poetry `>=3.12,<3.13`, `>=3.10,!=3.11.*`, `>=3.12.0a1,<3.13`, `>=3.12.dev0,<3.13`, `>=3.12.post1,<3.13` (all accepted on both).
- setup-python@v6 `freethreaded: true` + 3.13 and `3.13t`: output `3.13.xt`, GIL off, both hosts (from cached 3.13t builds).
- `astral-sh/setup-uv` v7 and v10.4.2 with `python-version: '3.14'`: `UV_PYTHON`; `uv run --locked pytest` pass, planted failing test fails (exit 1), `uv sync --locked` with a planted lock drift fails, on both hosts.
- setup-uv v7 `.tool-versions`: no `UV_PYTHON` on both (control for finding 3).
- `python -m venv` in the workspace (plain, `--system-site-packages`, `--without-pip`, activate): same on Linux; Windows same except the environment items in Ruled out.
- setup-python@v6 `update-environment: false` (3.12): no pythonLocation/Python*_ROOT_DIR/PKG_CONFIG_PATH/LD_LIBRARY_PATH/VIRTUAL_ENV, `python-path` runs 3.12, output 3.12, on both hosts (run https://github.com/sankalphs/lci-difftest/actions/runs/48028929494).
- pythonLocation, Python_ROOT_DIR, Python2/3_ROOT_DIR, PKG_CONFIG_PATH set; LD_LIBRARY_PATH on Linux only; no VIRTUAL_ENV.

## Ruled out

- `==3.12.4` / `===3.12.4` in pyproject fail on GitHub ubuntu-latest only because actions/python-versions has no 3.12.4 build for Ubuntu 26.04; lci downloads with uv (ADR 0073). Environment.
- `sys.prefix`/`python-path` in a venv, `pythonLocation` = venv: ADR 0076/0086.
- `cache-hit` output set with `enable-cache: false` (setup-uv): #41, fixed after 5b2d0a9.
- Windows `python3` after setup-python is the Microsoft Store stub (venv has no python3.exe at 5b2d0a9): #52, fixed by 40a03d94 after 5b2d0a9.
- wy-uv Windows `v10` leg red in lci: the shared workspace keeps `proj/.venv` of the previous leg, whose interpreter was in that leg's deleted RUNNER_TEMP (`Querying Python ... failed with exit status 103`). Shared workspace is design (`--isolate`).
- `pip list` of the GitHub Windows python has argcomplete, click, pipx, ... (image), `python-version` output of setup-uv (`uv python find`) and uv versions differ by host: environment.
- `latest-known`, `uv==0.8.13`, `version = 1` notices: uv version mismatch is ADR 0069 design (no uv download); only the reading is in finding 4.
- pipx is not on either lci host (GitHub images have it): missing tool, not tested further.
