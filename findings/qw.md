# QW: setup-bun, psf/black, setup-uv shims vs the real actions

lci build: main 138b83f2 on Windows and WSL (`lci version`: `0.0.0-dev+138b83f2`). Source checked: main e363bbc7
(no commit in `internal/shims` or `internal/runner` after 138b83f2 touches uv, bun or black). Same code at 5b2d0a9
(source read: `Call.Input` trims, no black summary/python check, bun matched with the generic `MatchVersion`, no
matcher engine), so no finding is main only. Host tools: Windows bun 1.4.5 (npm), uv 0.13.15; WSL uv 0.13.15 and
bun 1.4.5 on a private PATH entry of the QW driver (`/tmp/qw-bun`; WSL has no bun). The
QW driver (copy of `uv_tool.py`) runs Windows and WSL one after the other with private tool caches
(`%TEMP%\qw-tc`, `/tmp/qw-tc`, via `LCI_TOOL_CACHE`). The harness command on both sides is
`lci run --json --os-policy strict --no-cache --parallel 1`. Repro prerequisite: uv 0.13.15 and bun 1.4.5 on PATH.

## 1. setup-uv shim adds no `python` problem matcher: a Python traceback in a later step gives an error annotation on GitHub, none in lci

- OS: both. lci main 138b83f2.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49481418469 (jobs 152325580169 ubuntu,
  152325580462 windows). Also run 49480412849 (fixture `qw-uv`, jobs `matcher` with `@v6.8.0` and `@v6.4.3`).
- Expected (GitHub): every setup-uv tag (checked v1.0.0 to v10.4.2 in `src/setup-uv.ts`) prints
  `##[add-matcher].../.github/python.json` (owner `python`, the same pattern as setup-python's matcher). From
  v6.5.0 the input `add-problem-matchers` (default `true`) can turn it off; before v6.5.0 it is always added. A
  later step that prints `  File "app.py", line 1, in <module>` and `    raise ValueError('qw matcher probe')`
  gets the error annotation `qw matcher probe` at `app.py:1` (both OS; `@v6.4.3` too).
- Actual (lci): no annotation. The step and job pass on both sides; only the annotation differs.
- Minimal fixture: `qw-min-uvmatch`

```yaml
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6.8.0
        with: {version: "0.13.15", enable-cache: false}
      - run: |
          echo '  File "app.py", line 1, in <module>'
          echo "    raise ValueError('qw matcher probe')"
```

- Repro: `lci run --json --os-policy strict --no-cache --parallel 1` in a clone of branch `fx/qw-min-uvmatch`
  (uv 0.13.15 on PATH); the job result has no annotation `qw matcher probe`.
- Likely cause: `internal/runner/matcher.go:644` `shimMatchers` adds matchers for setup-node, setup-python,
  setup-go and setup-java only; it has no `astral-sh/setup-uv` case and does not read `add-problem-matchers`.
- Severity: low (annotations only; a job with setup-uv and no setup-python loses the Python error annotations).
- Duplicate check: "setup-uv matcher" on sankalphs/lci and Sathvikar01/lci: none. #96
  (closed) added the matchers of the other setup shims.

## 2. setup-uv `version: ==X.Y.Z` (v5-v7) and `version: vX.Y.Z` (v5-v10) pass in lci; setup-uv downloads that literal text and fails with 404

- OS: both. lci main 138b83f2.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49482991812 (`@v6.8.0`; jobs 152330831886
  ubuntu `==0.13.15`, 152330831876 ubuntu `v0.13.15`, 152330831729 windows `==0.13.15`, 152330831337 windows
  `v0.13.15`) and https://github.com/sankalphs/lci-difftest/actions/runs/49483376447 (`@v5.4.2`, `@v7.6.0`,
  `@v10.4.2`; e.g. jobs 152332103826 ubuntu v5.4.2 `==`, 152332103887 ubuntu v7.6.0 `==`, 152332103961 ubuntu
  v10.4.2 `v`).
- Expected (GitHub): setup-uv `resolveVersion` takes a request that `tc.isExplicitVersion` accepts as it is
  (`semver.clean` drops `=` and `v`), so the download URL holds the raw text:
  `Downloading uv from "https://github.com/astral-sh/uv/releases/download/==0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz"`,
  `##[error]Unexpected HTTP response: 404`; the step fails. Results per tag (both OS):

  | request | v5.4.2 | v6.8.0 | v7.6.0 | v10.4.2 |
  |---|---|---|---|---|
  | `==0.13.15` | failure | failure | failure | success (v10 `normalizeVersionSpecifier` drops `==`) |
  | `v0.13.15` | failure | failure | failure | failure (`Could not find artifact for version v0.13.15 ... uv.ndjson`) |

  A version file is different: `getUvVersionFromFile` drops a leading `==`, so `required-version = "==0.13.15"`
  works on GitHub (not part of this finding). The same step after an earlier setup-uv step in the job passed on
  GitHub (`uv-version` output `==0.13.15`), because the tool cache then holds 0.13.15 (fixture `qw-uv`): the
  minimal fixture uses one setup-uv step per job.
- Actual (lci): every cell is `success`, `uv-version` `0.13.15`, no warning and no version gap (false green).
- Minimal fixture: `qw-min-uveq` (v6.8.0), `qw-min-uveq2` (v5.4.2, v7.6.0, v10.4.2)

```yaml
      - uses: astral-sh/setup-uv@v6.8.0
        with: {version: "==0.13.15", enable-cache: false}   # or "v0.13.15"
```

- Repro: `lci run --json --os-policy strict --no-cache --parallel 1` in a clone of branch `fx/qw-min-uveq` (uv
  0.13.15 on PATH); the run is green.
- Likely cause: `internal/shims/version.go:462` `matchOne` reads `==`/`=` as equality and `parseVersion` drops a
  leading `v` for every tool; the uv shim (`internal/shims/setup.go:1219`) has no rule for an explicit-looking
  request that setup-uv passes to the download unchanged.
- Severity: medium (false green: the workflow cannot install uv on GitHub).
- Duplicate check: "uv ==", "uv version prefix", "uv 404" on both repos: none. #489 (closed) and
  Sathvikar01/lci#690 are about version files. ADR 0041 lists the match forms but has no rule for a uv request
  that setup-uv sends to the download unchanged.

## 3. setup-bun v1 shim reads `bun-version` as a semver range; v1 sends it to bun.sh/download: `1.4.x`, `^1.4.0` fail, `1.4` is 1.4.0

- OS: both. lci main 138b83f2.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49481658551 (jobs 152326373092 ubuntu,
  152326373938 windows) and https://github.com/sankalphs/lci-difftest/actions/runs/49480736452 (fixture `qw-bun`,
  job `v1`, also `>=1.4.5`, `v1.4.5`, `bun-v1.4.5`).
- Expected (GitHub, `oven-sh/setup-bun@v1.2.2`): `getDownloadUrl` builds
  `https://bun.sh/download/<bun-version>/<os>/<arch>?avx2=true&profile=false` and the server resolves the text:

  | bun-version | GitHub v1.2.2 | lci (host bun 1.4.5) |
  |---|---|---|
  | `1.4.x` | failure `Error: Unexpected HTTP response: 400` | success, 1.4.5, no warning |
  | `^1.4.0` | failure (400) | success, 1.4.5, no warning |
  | `>=1.4.5` | failure (400) | success, 1.4.5, no warning |
  | `1.4` | success, `bun-version` 1.4.0 | success, 1.4.5, no warning |
  | `bun-v1.4.5` | success, 1.4.5 | success with a version-mismatch gap |
  | `v1.4.5`, `1.4.5` | success, 1.4.5 | success, 1.4.5 (match) |

- Actual (lci): see the table: three false greens, a silent version difference (1.4 = 1.4.x locally, exactly
  1.4.0 on GitHub), and a false version gap for `bun-v1.4.5`.
- Minimal fixture: `qw-min-bunv1`

```yaml
      - uses: oven-sh/setup-bun@v1.2.2
        with: {bun-version: "1.4.x", no-cache: true}   # also "^1.4.0", "1.4"
```

- Repro: `lci run --json --os-policy strict --no-cache --parallel 1` in a clone of branch `fx/qw-min-bunv1` (bun
  1.4.5 on PATH); the run is green.
- Likely cause: `internal/shims/setup.go:809` checks the request with the setup-bun v2 rules (`bunRequestError`,
  compare-versions) for v2 and later only; for v1 the generic `MatchVersion` (`internal/shims/version.go:288`)
  reads node-semver ranges, which the bun.sh download endpoint does not take. ADR 0069 does not describe v1.
- Severity: medium (false green on `@v1` with a range; v1 is old but still pinned in workflows).
- Duplicate check: "setup-bun v1", "setup-bun range", "bun.sh" on both repos: only #601 (closed; v1 `bun-path` and
  `bun-version-file`) and #352 (closed; v2 rejected specs). Different cause.

## 4. psf/black `@26.12.0` on Python 3.10 (with `version:` of an older black) passes in lci; the action's `main.py` imports `tomllib` at the top and fails

- OS: both. lci main 138b83f2.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49482184176 (jobs 152328131952 ubuntu,
  152328132441 windows). Control in run 49479911283 (fixture `qw-black`, job `py310`): `psf/black@26.10.0` with the
  same inputs passes on GitHub.
- Expected (GitHub): action 26.12.0 `action/main.py` line 6 is `import tomllib` (26.10.0 and earlier import it
  inside the pyproject function). On Python 3.10 the step fails before it installs black:
  `ModuleNotFoundError: No module named 'tomllib'`, `##[error]Process completed with exit code 1.`
- Actual (lci): the shim makes a venv with the Python 3.10 on PATH, installs `black[colorama]==24.4.2` and black
  passes: job success (false green). Without `version:` both sides fail (black 26.12.0 needs Python 3.11), so the
  difference needs a `version:` (or `use_pyproject`, not applied by lci) that selects a black for Python 3.10.
- Minimal fixture: `qw-min-blacktoml`

```yaml
      - uses: actions/setup-python@v5
        with: {python-version: "3.10"}
      - uses: psf/black@26.12.0
        with: {src: ok/good.py, version: "24.4.2"}
```

- Repro: `lci run --json --os-policy strict --no-cache --parallel 1` in a clone of branch `fx/qw-min-blacktoml`;
  the run is green.
- Likely cause: `internal/shims/black.go:44` takes any python on PATH; the action's own Python requirement of the
  pinned tag (3.11+ from 26.12.0, for `tomllib`) is not checked.
- Severity: low (needs an old Python and a pinned older black).
- Duplicate check: "tomllib", "black python version", "black 3.10" on both repos: none.

## 5. (low) psf/black `version` with leading blanks passes in lci; the action passes the raw input to pip, which refuses `black[colorama] 24.4.2`

- OS: both. lci main 138b83f2.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49482700015 (jobs 152329861815 ubuntu,
  152329861382 windows).
- Expected (GitHub): the composite step gets `INPUT_VERSION: ${{ inputs.version }}` untrimmed; `VERSION[0]` is a
  blank, so no `==` is added: `Installing black[colorama] 24.4.2...`,
  `ERROR: Invalid requirement: 'black[colorama] 24.4.2': Expected end or semicolon ...`,
  `##[error]Failed to install Black.`; the step fails. (`version: "24.4.2 "` with a trailing blank passes on both.)
- Actual (lci): `Call.Input` trims the value, the shim installs `black[colorama]==24.4.2` and the step passes.
- Minimal fixture: `qw-min-blackvlead`

```yaml
      - uses: psf/black@26.12.0
        with: {src: ok/good.py, version: " 24.4.2"}
```

- Repro: `lci run --json --os-policy strict --no-cache --parallel 1` in a clone of branch `fx/qw-min-blackvlead`;
  the run is green.
- Likely cause: `internal/shims/shims.go:130` `Call.Input` trims every input; the black action is a composite
  action that reads its inputs untrimmed (setup-* JS actions trim with `core.getInput`, so the trim is right
  there). Other black inputs read as exact text (`jupyter`, `use_pyproject`, `summary`: `== "true"`) have the same
  cause, but a blank around them changes no outcome that a marker can show.
- Severity: low.
- Duplicate check: "black trim" on both repos: none.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qw-black | lci leg not run (clone timed out: `Failed to connect to github.com:443`); covered by the min fixtures | diffs: black tomllib (`o_new2410`), black lead blank (`o_vlead`), summary counts (ADR 0082, ruled out) | https://github.com/sankalphs/lci-difftest/actions/runs/49479911283 |
| qw-uv | diffs: `==0.13.15` output text (tool cache, see uv `==`/`v`), `UV_TOOL_DIR`/`UV_TOOL_BIN_DIR` (ADR 0069), uv-path/uvx-path `.exe` (Notes); annotations: uv matcher | diffs: `==0.13.15` output text; annotations: uv matcher | https://github.com/sankalphs/lci-difftest/actions/runs/49480412849 |
| qw-bun | diffs: bun v1 range (v1), `again` cache-hit (Notes), bun-path `bun.cmd` (host npm bun, env) | diffs: bun v1 range, `again` cache-hit | https://github.com/sankalphs/lci-difftest/actions/runs/49480736452 |
| qw-min-uvmatch | uv matcher (annotation); uv-path base `uv` vs `uv.exe` | uv matcher (annotation) | https://github.com/sankalphs/lci-difftest/actions/runs/49481418469 |
| qw-min-bunv1 | bun v1 range | bun v1 range | https://github.com/sankalphs/lci-difftest/actions/runs/49481658551 |
| qw-min-blacksum | summary count (ADR 0082, ruled out) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49481928645 |
| qw-min-blacktoml | black tomllib | black tomllib | https://github.com/sankalphs/lci-difftest/actions/runs/49482184176 |
| qw-min-blackvlead | black lead blank | black lead blank | https://github.com/sankalphs/lci-difftest/actions/runs/49482700015 |
| qw-min-uveq | uv `==`/`v` (`==0.13.15`, `v0.13.15`); `==0.13` MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/49482991812 |
| qw-min-uveq2 | uv `==`/`v` (v5.4.2, v7.6.0, v10.4.2 `v`); v10.4.2 `==` MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/49483376447 |

## Comment candidates

- **#62** (checked on main 138b83f2): the node version part is fixed (ADR 0043), but the runner warning that #62
  lists as expected is still missing. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49481418469
  (fixture `qw-min-uvmatch`, both OS) has the job warning `Node.js 20 is deprecated. The following actions target
  Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, astral-sh/setup-uv@v6.8.0`; lci gives
  no such annotation. Both actions are shims in lci; a real `using: node20` action was not checked here. No ADR
  documents the missing warning.

## Notes

- The uv matcher difference could also be a comment on #96 (closed; matchers of the other setup shims). It is written as a new
  finding because setup-uv was never in #96's list and the input `add-problem-matchers` (v6.5.0+) needs its own rule.
- (low, not written as a finding) setup-uv `uv-path`/`uvx-path` on Windows: GitHub gives `<dir>\uv` and `<dir>\uvx`
  (no `.exe`, `addUvToPathAndOutput` joins `uv`), lci gives the host `...\uv.exe`/`...\uvx.exe`. Invoking either
  works; `test -f` in Git Bash matched (`uvpath_isfile`). Fixture `qw-min-uvmatch`, job 152325580462.
- (not written) setup-bun v2: a second setup-bun step with the same pinned version in a job gives `cache-hit: true`
  on GitHub (`Using existing Bun installation`, the `~/.bun/bin/bun` of the first step); lci gives `false`. Taken as
  the setup-* cache-hit design (ADR 0041/0086). Fixture `qw-bun` step `again`.
- `==0.13` (setup-uv v6.8.0 input and `required-version` in a file) resolves to 0.13.15 on GitHub, not PEP 440's
  0.13.0: lci matches.
- The minimal black fixtures set no `BLACK_CACHE_DIR`, so a rerun writes black's cache in home: on Windows
  `%LOCALAPPDATA%\black\black\Cache\26.12.0` (3 existing files changed, left in place); on WSL `~/.cache/black`
  (created by the run, deleted after).
- Not run: setup-bun `canary`/`latest` (aliases cannot be checked, ADR 0069); cache legs (`no-cache: false`,
  `enable-cache: true`) to create no GitHub caches; setup-uv `working-directory`, `activate-environment`,
  `enable-cache` (notes by ADR 0069); black `jupyter` and `use_pyproject` (ADR 0082).
- Driver: `findings/qw_tool.py`, with `findings/qw_bun_wsl.sh` (puts bun 1.4.5 in `/tmp/qw-bun` on WSL).
- `out_qw_1.log` holds the first run (3 fixtures), `out_qw_2.log` the minimal fixtures, `out_qw_3.log` `qw-min-uveq2`.

## Checked and matching

- setup-uv v6.8.0 (both OS): `version` `0.13.15`, `~=0.13.0`, `>=0.13,<0.14`, `0.13.x`, `0.13`, `=0.13.15`,
  `==0.13`, `version-file` with `required-version = "==0.13"`; outputs `uv-version`, `cache-hit` (empty with
  `enable-cache: false`); env `UV_PYTHON`/`VIRTUAL_ENV` unset, `UV_CACHE_DIR` set; `uv`/`uvx` on PATH;
  `python-version: 3.12` sets `UV_PYTHON=3.12`, no `VIRTUAL_ENV`, no `python-version` output; `@v5.4.2` `==0.13`;
  `@v6` `==0.13`; setup-uv v10.4.2 `==0.13.15`.
- setup-bun v2.2.0 (both OS): `1.4.5`, `v1.4.5`, `=1.4.5`, `>=1.4.5`, `>1.4.4 <1.4.6`, `1.4.5 || 1.3.0`,
  `1.4.0 - 1.4.5` (all 1.4.5); `bun-v1.4.5` fails on both; a two-line `.bun-version` fails on both; outputs
  `bun-version`, `bun-revision`, `bun-download-url`, `cache-hit` (first step, `no-cache: true`); `bun`/`bunx` on PATH.
- setup-bun v1.2.2: `1.4.5`, `v1.4.5` match.
- psf/black 26.12.0 (lci side WSL only: the Windows leg of `qw-black` did not run; the min black fixtures pass
  the formatted check on Windows too): `--check` on formatted (pass) and unformatted code (fail) match; `version: "24.4.2 "`
  (trailing blank) passes on both; `@26.10.0` with `version: 24.4.2` on Python 3.10 passes on both; `@26.12.0`
  without `version` on Python 3.10 fails on both; `summary: false` writes nothing on both.

## Ruled out

- psf/black writes no job summary in lci (GitHub: the default `summary: true` appends black's output in a
  `` ```python `` block). Now confirmed on GitHub: a later step finds the `step_summary_*` files with `` ```python ``
  and `would be left unchanged` in the runner's file-command directory (`qw-min-blacksum`, run 49481928645, jobs
  152327275554 / 152327275699: 2 files on GitHub (file + scrubbed copy), 0 in lci). Documented in ADR 0082 ("The
  `summary` of the job summary is not written"), so not a finding.
- setup-uv on Windows does not export `UV_TOOL_DIR`/`UV_TOOL_BIN_DIR` defaults: ADR 0069.
- setup-uv `activate-environment`, `working-directory`, `enable-cache`: notes by ADR 0069.
- setup-uv `Empty workdir detected` warning: not compared; lci's workspace is the user's repo without a checkout
  (ADR 0040).
- setup-bun `bun-path` basename `bun.cmd` on Windows: the host bun is the npm shim (environment).
