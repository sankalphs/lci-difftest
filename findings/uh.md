# UH: real-world workflows (lci 5b2d0a9, Windows + WSL Ubuntu-26.04)

Area: CI of small real open-source projects, copied into fixtures with workflows close to upstream.
Driver: `python findings/uh_tool.py run <fx>` (private `LCI_TOOL_CACHE`: `%TEMP%\uh-tc`, WSL `/var/tmp/uh-tc`;
git `http.postBuffer=1048576`). `findings/uh_envstep.py` inserts the first step that moves tool caches under
`runner.temp` (the runner context is not allowed in workflow/job `env:`, so it writes `GITHUB_ENV`).

Upstream projects:

| fixture | upstream | commit | license |
|---|---|---|---|
| uh-its | https://github.com/pallets/itsdangerous | 672971d66a2ef9f85151e53283113f33d642dabd | BSD-3-Clause |
| uh-svcs | https://github.com/hynek/svcs | ada600054af6afe0d84a971167385b150e20a560 | MIT |
| uh-ms | https://github.com/vercel/ms | 4ff48cec099f0514c3e9bbca18706c9c21122bfb | MIT |
| uh-color | https://github.com/fatih/color | 820c6ebc21b06a3a5328297d556a87f91556e577 | MIT |

## Findings

No new lci bug. 11 fixtures (4 projects, 4 planted-bug variants, 2 Windows-leg variants, 1 --isolate variant). Every
conclusion difference is a known issue, an ADR design limit or the host environment (table below, Notes).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| uh-itsd (runs 48217303591, 48217303597) | MATCH | conclusions match; markers differ: PyPy leg runs CPython 3.14 (ADR 0041), typing picks 3.14 not 3.15 (ADR 0073), .tox shared by legs (no --isolate) |
| uh-svcs (run 48218088981) | (ubuntu-only; skipped) | conclusions match; coverage fails for another cause (shared work tree, see Notes); 3.15 leg gets 3.14 (#116, fixed after 5b2d0a9); alls-green failure has no exit code (#494) |
| uh-ms (runs 48218990402, 48218990213) | MATCH (6 Windows legs, node 20/22/24) | every leg red at `Setup pnpm`: WSL has no `node` on PATH, `pnpm install` cannot start (host environment; GitHub images ship node) |
| uh-color (run 48218997473) | (ubuntu-only) | MATCH (setup-go@v7 go.mod 1.25.0, dominikh/staticcheck-action, go test -race) |
| uh-itsd-bug (runs 48220276137, 48220274930) | MATCH (Windows legs only; ubuntu jobs skipped) | conclusions match; the plants hit on both sides: `tests.yaml/3.10` failure (`datetime.UTC`) and `pre-commit.yaml/main` failure (ruff F401) in gh.json and linux.json. `typing` is red on both sides as in the uh-itsd baseline (not from the plant). Markers as uh-itsd |
| uh-color-bug (run 48220281726) | (ubuntu-only) | conclusions match (staticcheck U1000 red, `go vet` green); failed composite step has no exit code (#494); 62 min wall time = host standby (Kernel-Power 506/507), lci run 55.7 s |
| uh-ms-bug (runs 48220311114, 48220311143) | MATCH (Node 20 legs red: `Set.prototype.union`; 22/24 green) | host environment as uh-ms |
| uh-svcs-bug (run 48220291518) | (ubuntu-only) | shared mode: both test legs green in lci, red on GitHub (sdist lacks tests/ifaces.py; lci legs see the work-tree copy): design, ADR 0030/0109 (see Notes) |
| uh-ms-winq (run 48234552685) | MATCH (format, lint, attw (tsdown + `npm pack`) green; typecheck red on the planted type error) | host environment as uh-ms |
| uh-itsd-winpc (run 48234561264) | MATCH (same 8 pre-commit hook results; ruff red) | MATCH |
| uh-svcs-iso (run 48220302547) | (ubuntu-only) | --isolate: first try failed in baipp (`/tmp/baipp` left by an earlier run, new uv refuses an existing venv: host state, see #429); after removing the /tmp dirs, rerun (out_uh_5.log): conclusions and markers match (test legs red as on GitHub); only #494 |

## Comment candidates

- **#200** (closed 2026-12-09, after 5b2d0a9; check the fix covers shims): posts of *shimmed* actions inside a remote
  composite. hynek/setup-cached-uv@v2.6.0 (inner `actions/cache@v6` "Load uv cache"): GitHub has one step
  `Post Run hynek/setup-cached-uv@v2.6.0`; lci 5b2d0a9 has `Post Load uv cache` (inner step name), and no post step at
  all in a leg where the cache key hit exactly (GitHub still shows the post, "Cache hit occurred on the primary key").
  Same for build-and-inspect-python-package (`Post Setup uv cache` vs `Post Run hynek/build-and-inspect-python-package@v3.0.2`)
  and dominikh/staticcheck-action (`Post Run actions/cache@0057852...`). Runs 48218088981, 48218997473. Low.
- **#494**: real third-party composites lose the exit code: re-actors/alls-green@v1.3.0 (GitHub "Process completed with
  exit code 1", lci "step 1 (...) of re-actors/alls-green@v1.3.0 failed", no code) and dominikh/staticcheck-action@v1.4.1
  (run 48220281726). Already the issue; only extra real-world evidence.
- **#429** (design, shared OS temp): real actions write fixed `/tmp` paths (`/tmp/baipp`, `/tmp/baipp-uv_cache_dir`,
  `/tmp/scu-uv-cache`); a second run of hynek/build-and-inspect-python-package@v3.0.2 on the same host fails in
  `uv venv /tmp/baipp` ("A virtual environment already exists"). A per-leg TMPDIR would not help (absolute paths).
  Evidence only, no change asked.

## Notes

- The runner context is not allowed in workflow- or job-level `env:` on GitHub, so the "tool caches under
  runner.temp" setting is a first step that writes `GITHUB_ENV` (`findings/uh_envstep.py`). Linux legs also get
  `HOME=$RUNNER_TEMP/home`, because uv/hatch/pre-commit installers write under `~`. Home-write check: a marker-file
  scan after uh-itsd, then a time scan (`find -newermt`, depth 4-5) at the end from 08:00 IST (WSL clock is UTC:
  02:45). First run 08:26 IST, last leg 11:27 IST. Unchanged on both hosts: .bashrc/.profile, ~/.config/uv,
  ~/.cache/{uv,pre-commit}, ~/.local/{bin,share/uv,share/virtualenv,share/pnpm}, ~/go, ~/setup-pnpm, ~/.npm
  (`~/.local/bin/uv` is still the host 0.13.13); %LOCALAPPDATA%\pypa, pnpm*, %USERPROFILE%\setup-pnpm, %APPDATA%\uv,
  .npmrc, .gitconfig; lci `repos` on both hosts. Writes found, none from the fixtures:
  - WSL ~/.config/go/telemetry 08:27-08:30 IST: go1.24.4/1.24.6; uh-color uses go 1.25.0 from the private tool
    cache, and only Python legs ran then. Windows %APPDATA%\go\telemetry 08:25: go1.24.x; no Windows Go leg.
  - WSL ~/.cache/go-build 11:28 IST and ~/.cache/pip 11:33-11:46 IST: after the last leg ended (11:27).
  - %LOCALAPPDATA%\npm-cache 10:07: keys @openai/codex, opencode, @playwright/mcp (user tooling).
  - %LOCALAPPDATA%\uv\cache\builds-v0\.tmpLnw4vr (10:06) and .tmpHEF74l (10:14): empty `uv run` ephemeral
    overlays (no packages) of host uv 0.8.13; the only Windows leg then was uh-ms-winq (node/pnpm, no uv).
    simple-v16/pypi 11:23: paramiko, cryptography, bcrypt, pynacl, invoke; no fixture uses them.
  Other children ran on the same hosts, so these come from other processes. Nothing deleted. WSL
  /tmp/baipp, /tmp/baipp-uv_cache_dir and /tmp/scu-uv-cache do not exist at the end.
- Wall times: uh-svcs-iso rerun 1233 s (shared mode 124 s) and uh-itsd-winpc 704 s / 1526 s are not triaged.
  Kernel-Power 506/507 shows standby only 08:54-09:56, so standby does not explain them. The network failed in
  that period (git clone exit 128 in out_uh_6/7.log), and the step timings went with the deleted work clones.
- WSL has no `tree` and sudo needs a password: the env step puts a tiny `tree` stand-in on `GITHUB_PATH` there, so
  `hynek/build-and-inspect-python-package` does not run `sudo apt-get install tree` (#208).
- Upstream bitrot (both sides red, not lci): itsdangerous `typing` on GitHub picks Python 3.15 for
  `requires-python >=3.10` and its locked typing_extensions fails to import there; lci picks the host 3.14 (ADR 0073)
  and fails later, in pyright's nodeenv (WSL has no node: host environment).
- svcs (default mode, no --isolate): the `tests` jobs have no checkout and run `tar xf dist/*.tar.gz
  --strip-components=1; rm -rf src`. lci runs them in the working tree (ADR 0030), so the run deletes the tracked
  `src/` of the user's clone and overwrites files with the sdist copies; the later `coverage` job (with checkout,
  ADR 0040: no clean) then fails in `uv run` (hatchling: no `svcs` package dir). GitHub gives each job a fresh
  workspace. Design (ADR 0030/0040; BRIEF: no clean without --isolate), but a real CI that a user runs with plain
  `lci run` destroys uncommitted-safe but tracked sources with no warning. Possible enhancement: warn when a
  job's steps delete or change tracked files, or when a job without checkout writes into the tree.
- svcs-bug shows the false-green side of the same design: the sdist lacks `tests/ifaces.py`; GitHub's test jobs
  (no checkout, sdist only) fail with ModuleNotFoundError; lci shared-mode legs still have the work-tree copy and
  pass. `lci push` isolates by default (ADR 0109), and `result.workspace` says `shared` (ADR 0091), so this is the
  documented limit of plain `lci run`, not a gate bug.
- hynek/build-and-inspect-python-package writes the fixed paths `/tmp/baipp`, `/tmp/baipp-uv_cache_dir`, and
  hynek/setup-cached-uv `/tmp/scu-uv-cache`. On one host these persist between runs (GitHub: fresh VM). A second run
  then fails in `uv venv /tmp/baipp` ("A virtual environment already exists"). Host state; lci cannot isolate a fixed
  /tmp path without containers (ADR 0002; related #429, shared OS temp dir).
- The pnpm/action-setup default `dest: ~/setup-pnpm` writes under the real home in lci (os.homedir); the fixtures set
  `dest:` under runner.temp. Not a bug (ADR 0087 HOME is the real home).
- Python `.coverage.*`, `.tox`, `node_modules` and `dist` are shared by all legs in shared mode (markers `tox_envs`):
  ADR 0030 design.

- Downloads: the private tool caches hold ~0.4 GB (Windows) and ~1.7 GB unpacked (WSL: Python 3.10-3.15, go 1.25.0,
  node 20/22); with per-leg pnpm stores and uv caches under runner.temp the total download is over the ~1 GB budget
  (estimate 1.3-1.5 GB), mostly 16 Windows pnpm installs of ~40 MB. No more fixtures were added after this.
- out_uh_1..7.log are driver logs (no tokens; checked).
- Branch fx/uh-its (first publish, my marker step had a broken YAML line; runs 48217022587/48217021044) is stale; the
  fixture was renamed to uh-itsd (BRIEF: no orphan re-publish). Its out/uh-its dir is stale too.
- Rerun: `python findings/uh_tool.py run <fx>` (private caches; wipe after with `python findings/uh_tool.py wipe`).
  Before rerunning uh-svcs*, delete WSL `/tmp/baipp*` and `/tmp/scu-uv-cache` (see Notes above).

## Checked and matching

- Third-party actions run through `remote_actions: true`: astral-sh/setup-uv@v6.1.0 (pinned SHA), pnpm/action-setup@v4
  (`run_install: true`, before setup-node), hynek/build-and-inspect-python-package@v3.0.2 (composite: setup-python,
  curl uv installer, actions/cache, 3 upload-artifact, step summary), hynek/setup-cached-uv@v2.6.0 (composite with
  `runner.os` branches, gacts/run-and-post-run under a false if:), dominikh/staticcheck-action@v1.4.1 (composite:
  setup-go, cache, go install, add-matcher), re-actors/alls-green@v1.3.0 (`toJSON(needs)`), pre-commit-ci/lite-action.
- Run-time matrix from a job output (`fromJson(needs.build-package.outputs...)`), artifacts across jobs
  (`download-artifact@v8` by name and by `pattern:` + `merge-multiple`, `upload-artifact@v7` with
  `include-hidden-files`), `if: always()` aggregator job, `if: ${{ failure() }}` upload, step summary writes.
- setup-python v5/v7 version requests (`3.10`-`3.15`, `python-version-file: pyproject.toml`, `.python-version-default`),
  setup-node v4 `cache: pnpm` with node 20/22/24 on Windows (right versions: the Node 20-only planted failure is red
  only on Node 20), setup-go@v7 `go-version-file: go.mod`, `go mod tidy` + `git status` tree check, `go test -race`.
- tox (tox-uv, uv-venv-lock-runner), pre-commit on Linux and Windows (8 hooks, same pass/fail), biome, tsc, jest
  (node and edge-runtime env), tsdown + attw (`npm pack`) on Windows.
- No home writes attributed to the fixtures (WSL clean; Windows writes in Notes come from other processes or cannot
  be attributed).
- Cited issues #39, #96, #116, #200, #202, #208, #429, #494 are all closed after the 5b2d0a9 build
  (2026-12-06T21:12Z): no regression candidate.

## Ruled out

- uh-color-bug WSL wall time 3751 s: the host was in modern standby 08:54-09:56 local (Kernel-Power 506/507); the lci
  run itself took 55.7 s.
- A `uv: command not found` line seen during triage came from my own `wsl bash -c 'uv --version'` (non-login PATH),
  not from lci; the raw step log has no such line.
- uh-ms-winq / uh-itsd-winpc first attempt: git clone and `gh api` failed (exit 128 / 1) for a few minutes
  (transient network); rerun of the same SHAs passed.
- PyPy leg on CPython: ADR 0041 (other implementations cannot be checked; a note says so).
- `requires-python >=3.10` picks the host 3.14, GitHub the newest 3.15.2: ADR 0073 (a matching host tool wins).
- 3.15 + `allow-prereleases` not downloaded (`~3.15.0-0` refused by uv): #116 (closed 2026-12-07, after 5b2d0a9).
- Default step names with raw `${{ }}` (tox step, staticcheck inner step): #202. Raw `::add-matcher::` text: #96.
- Skipped run-time-matrix job `Tests & Mypy API on ${{ matrix.python-version }}` "only in lci" on the Windows side:
  harness pairing (the job is ubuntu-only and skipped under strict OS policy; GitHub has no Windows job). The
  unexpanded name for a skipped job matches GitHub's form (#39).
