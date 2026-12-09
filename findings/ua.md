# UA: lci-only shortcuts that skip or reuse work (duplicate legs, task cache, fast venv)

lci 0.0.0-dev+5b2d0a9 (Windows and WSL Ubuntu-26.04). Area: `reuse: [duplicate-legs]` (ADR 0072),
`task_cache` (ADR 0103), setup-python fast venv (ADR 0076/0080). Each shortcut is on only in the fixture's
`.lci.yml`.

Tooling: `harness/local.py` always passes `--no-cache`, and that flag turns off both shortcuts. So UA uses
`findings/ua_tool.py`. It publishes one push per commit, so GitHub runs each commit. It runs lci without
`--no-cache` in one clone per host (`findings/ua_local.py`, state stays in `<clone>/.git/lci`) and uses the
harness `gh`/`compare`. Out dirs: `out/<fx>.<k>[label]`. Extra runs at one commit with a host env var set, plus a
`--no-cache` control run, are in `ua.json` `extra`. Repro: `python findings/ua_tool.py all <fixture>`.

## 1. (Windows, LCI_PYTHON_VENV=0) duplicate-legs: matrix values in setup-python pip-install/pip-version are not compared; a leg with other packages takes the first leg's result

- OS: Windows (Linux: setup-python legs never dedupe, see Notes). Severity: medium (false red and false green; `lci push` can post green).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48208019606 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/48207219940 (first fixture).
- Expected (GitHub): `pipver windows-latest 25.1` success (pip 25.1); `pipinst windows-latest [iniconfig]` success.
- Actual (lci, Windows): both `failure`, reason `failure:duplicate`, error `not run: leg 2 (pipver windows-latest 25.0)
  ran the same steps with the same tools and failed (reuse: duplicate-legs, ADR 0072)`. The setup-python step of the
  reused leg ran and installed pip 25.1 / iniconfig, and then the run step was `skip:duplicate`. The order
  The reversed order `pipv: ['25.1', '25.0']` gives a false green: leg 25.0 is `success:duplicate`, the run is
  `ok: true` (GitHub: leg 25.0 fails; https://github.com/sankalphs/lci-difftest/actions/runs/48208947545,
  fixture `fixtures/ua-min-dup-pip2`). `pipinst-b` in ua-dup-pip shows the same for `pip-install` (run 48207219940;
  not isolated there: the host user site had `idna`).
- Cause: `internal/runner/duplicate.go:154`: setup-* shims before the comparison point are not scanned. `dupState`
  (`duplicate.go:197`) holds only the env context, `GITHUB_PATH`, the steps context and the job status. `pip-install` and
  `pip-version` (`internal/shims/setup.go:940`, `:961`) change the interpreter's site-packages, which none of these
  holds. ADR 0072 says that the state "holds the tools that they found". It does not hold the packages.
- Reach: the legs dedupe only when setup-python makes no per-leg venv: `LCI_PYTHON_VENV=0` (ADR 0076 recommends it
  for `pip install --user`), or a python where the venv cannot be made. With the venv on, the venv path is under the
  per-leg `RUNNER_TEMP`, so the legs never dedupe (Notes).
- Minimal fixture `fixtures/ua-min-dup-pip` (`.lci.yml`: `reuse: [duplicate-legs]`; `ua.json`:
  `private_tool_cache: true`, because pip-install writes into the tool-cache python):

```yaml
on: push
env: {PIP_NO_CACHE_DIR: "1", PYTHONNOUSERSITE: "1", LCI_PYTHON_VENV: "0"}
jobs:
  pipver:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest], pipv: ['25.0', '25.1']}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-python@v6
        with: {python-version: '3.13', pip-version: '${{ matrix.pipv }}'}
      - run: python -c "import pip, sys; sys.exit(1 if pip.__version__ == '25.0' else 0)"
```

- Duplicate check: no match (`duplicate`, `reuse`, `pip-install`, `pip-version` on sankalphs/lci and Sathvikar01/lci).
  Related: #487 (pip inputs on other majors), Sathvikar01/lci#555 (call legs with other inputs), Sathvikar01/lci#723.

## 2. task_cache: `cd sub && bash ./check.sh` keys ./check.sh at the step's working directory, not under sub/; a changed sub/check.sh reuses the old pass (false green)

- OS: both. Severity: medium (false green; `lci push` posts green).
- GitHub: commit 2 https://github.com/sankalphs/lci-difftest/actions/runs/48208042815 (minimal; commit 1 run
  48208024358). First fixture ua-tc1: commit 2 run 48207251413, commit 3 (README only) run 48207269008.
- Expected: commit 2 changes `sub/check.sh` to `exit 1`. GitHub job `cdsub` fails.
- Actual: `success`, `success:cached`, warning `task cache: tc.yml/cdsub: hit: reused the pass of run ... (2 input
  files unchanged)`. The control job `wdsub` (the same script through `working-directory: sub`) misses with
  `1 input file(s) changed: sub/check.sh` and fails, as on GitHub.
- Cause: `internal/cli/taskcache.go:243-249` (`runInputs`): each word of the script goes through
  `repoFile(root, wd, word)` with the step's working directory only. `./check.sh` is looked up at the root, is not
  there, and is dropped (`repoFile` returns "", so no `<none>` entry either). `cd`, `pushd`, `(cd x; ...)` are not
  followed. ADR 0103 lists as mandatory "each repository file that a `run` step names as a word (`./scripts/test.sh`,
  `tests/x.py`, relative to the step's `working-directory`)". So the ADR fixes the base directory; `cd` is not in the
  ADR's contract list either. The step names the file, the key does not hold it, and no warning tells the user to
  declare it. Design question or bug: the orchestrator decides. Repro: `python findings/ua_tool.py all ua-min-tc-cd`.
- Minimal fixture `fixtures/ua-min-tc-cd` (2 commits; `.lci.yml`: `task_cache: [{job: tc.yml/cdsub, inputs: ["src/**"]}]`):

```yaml
jobs:
  cdsub:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: cd sub && bash ./check.sh
```

- Duplicate check: none. Related mandatory-file issues: Sathvikar01/lci#819, Sathvikar01/lci#820, Sathvikar01/lci#848,
  Sathvikar01/lci#875, Sathvikar01/lci#876, Sathvikar01/lci#888, Sathvikar01/lci#889 (all other forms).

## 3. (Windows) task_cache: host env vars read as cmd `%NAME:~0,3%` or the pwsh `env:NAME` drive (Get-Item) are not in the key; a changed value reuses the pass

- OS: cmd/pwsh forms Windows; `printenv` both. Severity: low.
- GitHub (same commit, the job passes): https://github.com/sankalphs/lci-difftest/actions/runs/48208052892. A host
  env var has no GitHub side, so the oracle is `lci run --no-cache` at the same commit and with the same env.
- Actual: after a pass, a run with `UA_B=badx` (cmd `if "%UA_B:~0,3%"=="bad" exit /b 1`) is `success:cached`
  (`hit: ... (2 input files unchanged)`). With `--no-cache` the same run fails. The same holds for `UA_C`
  (`(Get-Item env:UA_C).Value`). Control: `$UA_E` misses with `changed: env UA_E` and fails. (`printenv UA_A` and
  `[Environment]::GetEnvironmentVariable('UA_D')` also hit; they are in Ruled out as ADR 0103 contract.)
- Cause: `internal/cli/taskcache.go:213` `runEnvRE` matches only `$NAME`, `${NAME`, `$env:NAME`, `${env:NAME}` and
  `%NAME%`. The cmd substring/replace form `%NAME:...%` and the pwsh `env:` drive without `$` are the shell's own
  reads, as `%NAME%` and `$env:NAME` are.
- Repro: `python findings/ua_tool.py all ua-min-tc-env`; minimal fixture `fixtures/ua-min-tc-env` (extra runs `e`..`dn`
  in `ua.json`). Duplicate check: none. Related:
  Sathvikar01/lci#896 (`${env:NAME}`, fixed).

## 4. setup-python fast venv (ADR 0080): the template's .pth files do not run, so on Python 3.11 `import distutils` is the stdlib module, not setuptools' (GitHub and full venv)

- OS: both. Severity: low (false red with `-W error`, other distutils module).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48208059415 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/48207291865.
- With `python-version: '3.11'`:

| marker | GitHub | lci (Windows and Linux) |
|---|---|---|
| `distutils.__file__` from | setuptools (`distutils-precedence.pth`) | stdlib |
| `python -W error -c "import distutils"` | ok | fail (DeprecationWarning) |

- Cause: `internal/shims/pyvenv.py:44` (and `internal/shims/pyvenv.go:64` on Windows) put the template's
  site-packages on `sys.path` with a plain path line in `_lci_pip.pth`. A path from a `.pth` line is not a site dir,
  so the `.pth` files in it (setuptools' `distutils-precedence.pth`) do not run. Control: a full ADR 0076 venv
  (`python -m venv` with ensurepip, host 3.11.9) gives `distutils` from setuptools, as GitHub. Fix idea: write
  `import site; site.addsitedir(...)` in `_lci_pip.pth`.
- Repro: `python findings/ua_tool.py all ua-min-venv`; minimal fixture `fixtures/ua-min-venv` (job `probe`). Duplicate
  check: none.

## 5. (Windows) setup-python venv: a nested `python -m venv --system-site-packages` sees the host interpreter's packages; GitHub's base python has none

- OS: Windows (the Linux base is a clean tool-cache python: match). Severity: low.
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48208059415, job `syssite windows-latest`.
- Expected: `six`, `requests` missing in the nested venv. Actual: both importable.
- Cause: ADR 0076 hides host packages from the job venv, but the base of that venv is the host python
  (`%LOCALAPPDATA%\Programs\Python\Python311`). A venv made from the job venv with `--system-site-packages` (also tox
  `sitepackages=true`, `virtualenv --system-site-packages`) uses the base's site-packages. ADR 0076's fix for Sathvikar01/lci#3
  (undeclared dependency passes) does not hold for it. Could be "host state" design. Repro: `python
  findings/ua_tool.py all ua-min-venv` (job `syssite`). Duplicate check: none.

## Fixtures

Windows/Linux = diffs against GitHub (a `skip:duplicate` / `success:cached` leg always has "steps differ" and missing
markers; these are not counted).

| fixture | windows | linux |
|---|---|---|
| ua-dup-pip | finding 1 (pipver, pipinst-b); pipinst-a confounded by the host user site (see Notes) | pipinst-b only: tool-cache leak with LCI_PYTHON_VENV=0 (no reuse) |
| ua-dup-misc | MATCH (conclusions; exit-code noise of `failure:duplicate` legs) | MATCH (same) |
| ua-tc1 (4 commits + 8 env runs) | finding 2 (commits 2, 3), finding 3 (runs a-d); flip/wdsub/revert MATCH | finding 2, finding 3 (`printenv`) |
| ua-venv | findings 4, 5; `reqvenv` (ADR 0076) | finding 4; `reqvenv` |
| ua-min-dup-pip | finding 1 (false red) | MATCH (legs not reused) |
| ua-min-dup-pip2 | finding 1 (false green, ok: true) | MATCH (legs not reused) |
| ua-min-tc-cd | finding 2 | finding 2 |
| ua-min-tc-env | finding 3 (4 forms) | finding 3 (`printenv`) |
| ua-min-venv | findings 4, 5 | finding 4 |

## Comment candidates

- **#487** (setup-python pip inputs): `pip-install`/`pip-version` also break `reuse: [duplicate-legs]` (finding 1) when
  the venv is off. File finding 1 separately or as a comment, as the orchestrator prefers.
- **#45** (shared tool cache): with `LCI_PYTHON_VENV=0` a setup-python `pip-install` in one leg installs into the shared
  tool-cache python, and later legs/jobs/runs import it (ua-dup-pip Linux `pipinst-b []` passed; GitHub failed).
  This is the ADR 0076 escape hatch, so the note fits #45 better than a new issue.

## Notes

- How lci labels a reused duplicate leg: leg `status` equals the finished leg's; `reason` `success:duplicate` or
  `failure:duplicate`. A failed one has `error` `not run: leg N (<name>) ran the same steps with the same tools and
  failed (reuse: duplicate-legs, ADR 0072)` and a setup hint. Steps from the comparison point on are `skipped`
  `skip:duplicate` (no exit codes, no logs, so no markers). `summary.legs_reused` counts them. `parity` stays
  `{"status": "complete", "gaps": 0}`: a reused leg is not a gap. Job outputs come from the first leg (`use-*` saw
  `o=same`, `result=success`, as GitHub).
- fail-fast with `max-parallel: 1` (ua-dup-misc `ff-*`): lci cancels legs b, c (`cancelled:fail-fast`) before the
  duplicate check, the same as GitHub. With `fail-fast: false` legs b are `failure:duplicate` (GitHub: failure).
- setup-python legs never dedupe with the venv on: the venv is under the per-leg `RUNNER_TEMP` (Windows
  `%TEMP%\lci-N\_lci\python\venv`), so `GITHUB_PATH` differs. On Linux, `RUNNER_TEMP/_lci/python/bin` is put first
  on PATH also with `LCI_PYTHON_VENV=0`, so Linux setup-python legs never dedupe. ADR 0072's DESI_DarkEnergy
  measurement (3 python legs -> 1) predates ADR 0076/0080. Today such legs all run: a performance note, not a parity
  bug.
- Outside UA (for the orchestrator): on Windows, `setup-python` with `python-version: '3.14'` logged
  `lci could not get python 3.14 into the tool cache: uv installed python 3.14, but no installed version matches 3.14`.
  It then used the host 3.11.9 with a mismatch warning. The run left `cpython-3.14.0rc2-windows-x86_64-none`
  (58 MiB) in the shared Windows tool cache: the host uv installed a 3.14 pre-release for the request `3.14`, and lci
  refused it as no match but kept it. The py launcher also lists a stale `C:\Python314` that does not exist. Not
  reduced; candidate for a setup-python/tool-cache child. Related: Sathvikar01/lci#515 (`installedPython()` skips +freethreaded dirs).
- ua-dup-pip `pipinst-a` on Windows: the leg without the package passed because `six` is in the host user site
  (`%APPDATA%\Python\Python313`), visible with `LCI_PYTHON_VENV=0`. The minimal fixture sets `PYTHONNOUSERSITE=1`.

## Checked and matching

- Duplicate-leg reads analysis: `strategy.job-index` in a bare step `if:`, `join(matrix.*, ',')`, an `include` extra
  key, and job `defaults.run.working-directory: ${{ matrix.dir }}`. Each leg ran. Conclusions match GitHub
  (ua-dup-misc, run 48207226688). Code review: `expr.References` lower-cases names and treats `matrix.*`,
  `matrix[expr]` and `toJSON(matrix)` as whole reads. Remote and local actions turn reuse off.
- Duplicate legs with job outputs used by a later job (`needs.X.outputs`, `needs.X.result`): match.
- Task cache: a cached failure is never reused. A broken input (commit 2) and a README-only commit (commit 3) both
  run and fail. A revert to the passed content (commit 4) hits the commit 1 pass, which GitHub confirms. Script named
  through `working-directory:` is keyed (ua-tc1 `flip`, `wdsub`, runs 48207233731..48207285640).
- Fast venv: same python set up twice in one job keeps packages installed in between (`twice`). `pip`, `pip3`,
  `pip3.11` launchers exist. `pip install --upgrade pip==25.1` through the `pip` launcher has the same exit code as
  GitHub on both OS.

## Not tested

- Editable installs (`pip install -e .`) after a source change, and a venv reused when `requirements*.txt`,
  `pyproject.toml`, `PIP_INDEX_URL` or `PIP_NO_BINARY` change: the per-leg venv is made with `--clear` at every
  setup-python step (ADR 0076), so nothing of the job venv outlives the leg; only the template (pip, setuptools) is
  reused. Not run as fixtures.
- Template creation under odd `PIP_*`/`PYTHON*` env (a cold template): needs a private tool cache and a python not on
  the host; skipped (a fallback could install into the host python).
- Task cache after a tool version change: needs a host tool upgrade in place; ADR 0103 keys path, size and mtime.

## Ruled out

- `PIP_REQUIRE_VIRTUALENV=true` + `pip install`: GitHub fails (the python is not a venv), lci passes. ADR 0076 design
  (the venv; in_venv family).
- Host env read by a program by itself (python `os.environ`) and test files under a named directory (`pytest tests`):
  ADR 0103 contract.
- Artifacts of the same name from two legs: GitHub accepts them from separate jobs (#85), so a reused leg changes
  nothing.
- Fast venv template packages cannot be uninstalled: `pip uninstall -y setuptools` (3.11) or `-y pip` prints
  `Not uninstalling ... outside environment`, exits 0, and the package stays (GitHub: removed). `pip list --local` hides
  pip (GitHub shows it). ADR 0080 states the uninstall refusal (ua-min-venv `probe`/`unpip`, run 48208059415).
- task_cache: `printenv NAME` (bash) and pwsh `[Environment]::GetEnvironmentVariable('NAME')` reads are not keyed
  (ua-min-tc-env runs `a`, `d`). ADR 0103 contract: "env variables that a program reads by itself".
- Leg/task cache entries were never edited by hand; each clone has its own state dir (`<clone>/.git/lci`).
