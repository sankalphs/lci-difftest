# Findings zn: realistic CI workflows of popular project types (pnpm monorepo, npm+tsc app, Python lib, uv project, Go service, Rust crate, CI glue)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). The harness runs lci with `--os-policy strict`.

## 1. setup-uv@v5 `python-version` does not create and activate `.venv` (no VIRTUAL_ENV, `uv pip install` fails)

- OS: both (Windows and Linux).
- lci version: `lci 0.0.0-dev+5b2d0a9`.
- Found in: `zn-uv-proj` (`venv_set` GitHub=yes lci=no on all 4 legs), run https://github.com/sankalphs/lci-difftest/actions/runs/47721587200.
- Minimal fixture: `fixtures/zn-min-uv-v5-venv`, run https://github.com/sankalphs/lci-difftest/actions/runs/47721969561.

```yaml
on: push
jobs:
  v5:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          python-version: "3.12"
      - run: |
          echo "DIFF::venv_set=$( [ -n "$VIRTUAL_ENV" ] && echo yes || echo no)"
          echo "DIFF::venv_dir=$( [ -d .venv ] && echo yes || echo no)"
      - id: pip
        continue-on-error: true
        run: uv pip install "iniconfig==2.0.0"
      - id: imp
        continue-on-error: true
        run: python -c "import iniconfig, sys; print(sys.prefix != sys.base_prefix)"
```

- Steps to reproduce: `git clone -b fx/zn-min-uv-v5-venv https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`. Or `python harness/difftest.py all zn-min-uv-v5-venv`.
- Expected (GitHub, both OS): setup-uv@v5 prints `Set UV_PYTHON to 3.12` and `Activating python venv...`. It makes `.venv` in the workspace, sets `VIRTUAL_ENV=<workspace>/.venv`, and puts the venv bin/Scripts directory on PATH. `venv_set=yes`, `venv_dir=yes`, `uv pip install` without `--system` passes, `python` is the venv python (`in_venv=True`). setup-uv v5 has no `activate-environment` input: `python-version` alone activates.
- Actual (lci, both OS): only `UV_PYTHON=3.12` is set. `venv_set=no`, `venv_dir=no`. `uv pip install iniconfig` fails with exit 2: `error: No virtual environment found for Python 3.12; run \`uv venv\` to create an environment, or pass \`--system\` to install into a non-virtual environment`. The import step fails with exit 1: `ModuleNotFoundError: No module named 'iniconfig'`. The lci result has `notes: []` and `warnings: []` for the setup-uv step. lci gives no note, because the "activate-environment is not applied" note fires only for an explicit `activate-environment` input.
- Control (same run, job `v6-control`): setup-uv@v6 with only `python-version` does not activate (`activate-environment` defaults to false). GitHub and lci both print `venv_set=no`, `venv_dir=no`. So the gap is the v5 rule.
- Impact: a common v5 workflow (`setup-uv@v5` + `python-version`, then `uv pip install -r ...` / `pytest`) fails locally and passes on GitHub, or runs against another Python.
- Likely cause: `internal/shims/setup.go:829-835` (uv case) sets only `UV_PYTHON` and the `python-version` output; `internal/shims/setup.go:474` notes `activate-environment` only when the input is given. ADR 0069 says "python-version sets UV_PYTHON, as the action does"; that is true for v6+, not v5. A fix needs `actionMajor(c.Uses) < 6` (as at setup.go:1604/1637): run `uv venv` (the action runs `uv venv` in the working directory), export `VIRTUAL_ENV`, prepend the bin dir; or at least give the note.
- Duplicate check: sankalphs/lci and Sathvikar01/lci searched for "setup-uv", "setup-uv venv", "setup-uv activate", "VIRTUAL_ENV uv", "activate-environment". No match. Close but different: #50 C (setup-uv v5/v6 `python-version` output), #41 (cache-hit / UV_CACHE_DIR), closed #651 (python-version output). Worth an issue.

## 2. (comment candidate for #57) setup-uv@v6 post step: GitHub fails "Cache path ... does not exist on disk", lci passes

- OS: both. Same run as finding 1: https://github.com/sankalphs/lci-difftest/actions/runs/47721969561, job `v6-control`.
- Workflow: `astral-sh/setup-uv@v6` with only `python-version: "3.12"`, then a step that does not use uv.
- Expected (GitHub, both OS): `enable-cache` defaults to `auto` (true on GitHub-hosted runners). `Post Run astral-sh/setup-uv@v6` fails: `##[error]Cache path /home/runner/work/_temp/setup-uv-cache does not exist on disk. This likely indicates that there are no dependencies to cache. Consider disabling the cache input if it is not needed.` The job is `failure`.
- Actual (lci, both OS): no post step, job `success`.
- Duplicate check: sankalphs/lci and Sathvikar01/lci searched for "setup-uv post", "does not exist on disk", "uv cache post". No match.
- Note: #57 covers this kind of post-step cache check for setup-python pip (comments add pipenv/dotnet/java). setup-uv is not listed there. #41 covers setup-uv `enable-cache`/`UV_CACHE_DIR`. Suggest a comment on #57 (or #41), not a new issue.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zn-py-lib | MATCH (1 gap: setup-python version-mismatch) | 2 diffs: nox/tox py311 (known gap #566), pre-commit composite exit code (minor, zj) | https://github.com/sankalphs/lci-difftest/actions/runs/47716111329 |
| zn-go-svc | 2 diffs: needs.test.result under strict (design), setup-go cache-hit (cache state) | 2 diffs: #39 skipped matrix expansion, JS action exit code (minor) | https://github.com/sankalphs/lci-difftest/actions/runs/47716116588 |
| zn-ts-mono | GitHub and lci both refuse `length()` (fixture error) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47716106191 |
| zn-glue | same `length()` error; 2nd push gave no GitHub run (see notes) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47716120779 |
| zn-ts-app | 1 diff: `wd` marker (fixture artifact) | 3 diffs: no node in WSL for a job without setup-node (env), `wd` marker | https://github.com/sankalphs/lci-difftest/actions/runs/47717317348 |
| zn-rust-crate | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47717321528 |
| zn-glue2 | 1 diff: alls-green composite exit code (minor) | 2 diffs: same; `status` fail-fast cancel (timing) | https://github.com/sankalphs/lci-difftest/actions/runs/47721577772 |
| zn-ts-mono2 | MATCH | setup job fails: no node in WSL (env) | https://github.com/sankalphs/lci-difftest/actions/runs/47721582395 |
| zn-ts-mono3 | MATCH | 1 diff: setup-node cache-hit (cache state) | https://github.com/sankalphs/lci-difftest/actions/runs/47721974149 |
| zn-uv-proj | 2 diffs: finding 1 | 6 diffs: finding 1; uv version (design, ADR 0069 never downloads) | https://github.com/sankalphs/lci-difftest/actions/runs/47721587200 |
| zn-min-uv-v5-venv | finding 1, finding 2 | finding 1, finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/47721969561 |

Summary: 11 fixtures. MATCH: zn-rust-crate (both), zn-ts-mono2/3 Windows, zn-py-lib Windows. The pnpm monorepo (pnpm/action-setup remote + setup-node `cache: pnpm`, `pnpm -r test` bail and `--no-bail`, `--filter`, `fromJSON` dynamic matrix, job-level `continue-on-error` from a matrix value, aggregator with `needs.*.result`), the Rust crate (fmt, clippy -D warnings, feature matrix, MSRV), the dynamic-matrix glue (job `timeout-minutes` and `continue-on-error` from `fromJSON` values, step timeout, `re-actors/alls-green`), pytest/junit/coverage gate, ruff/mypy, pre-commit/action, tox, golangci-lint-action, `go vet`, `-race`, build tags and a GOOS/GOARCH build matrix all match apart from the items below. Limits: no job-level `timeout-minutes` fired in any fixture (only a step timeout, `step-timeout` legs: GitHub and lci both `failure` under `continue-on-error`), and `any_cancelled` was never true, so a timed-out or cancelled need in an aggregator is not covered.

Annotations (`findings/o_annot_cmp.py` on zn-py-lib, zn-ts-mono3, zn-glue2, zn-go-svc, zn-uv-proj): the ruff `::error` (F401), the `version drift` and `nightly` `::warning` lines match. The other diffs are known: Node.js 20 deprecation and `The action 'step timeout guard' has timed out after 1 minutes.` only on GitHub (runner-made, #99); go vet `Len passes lock by value` only on GitHub Windows (setup-go problem matcher, #96); `Failed to restore/save: ... Cache Service Url not found` only in lci from golangci-lint-action (#161).

## Ruled out (environment, design or known)

- zn-py-lib `nox` linux: `setup-python` with a multi-line `python-version` (3.11, 3.12). GitHub puts every listed version on PATH (`python3.11` works, `tox -e py311` passes). lci selects only the last version and reports the gap `version:actions/setup-python failure:version-mismatch` (internal/shims/setup.go `requestFrom`, lci #566). Known, shown as a gap. Windows matched only because the host has Python 3.11 registered.
- Composite inner exit code: a failed step inside a remote composite (`pre-commit/action`, `re-actors/alls-green`) has no exit code in the lci result (GitHub=[1] lci=[]). Already noted as minor in zj.md.
- zn-go-svc `lint` (golangci-lint-action, a JS action): lci records exit code 1 for the failed node action, GitHub records none. Representation only; the outcome matches.
- zn-go-svc `build` matrix under a failed `needs`: GitHub shows one skipped job with the unexpanded name, lci expands 5 skipped legs (#39).
- zn-go-svc `integration (windows-latest)`: `needs.test.result` GitHub=failure, lci=success. The failing leg of `test` is the ubuntu `-race` leg; under `--os-policy strict` lci skips it on Windows, so the aggregate has only the Windows leg. Design (ADR 0008). Linux matched.
- setup-go / setup-node `cache-hit` GitHub=true lci=false (zn-go-svc vet windows, zn-ts-mono3 test linux): GitHub restored a cache saved by a parallel job or an earlier run. Cache state, not compared further.
- zn-glue2 `status (ubuntu-latest)` GitHub=cancelled lci=failure: the `status` matrix has default `fail-fast: true`. GitHub jobs API: the ubuntu leg ran every step (`failed?` failure at 00:20:46, `green` skipped, `Complete job` success) and completed at 00:20:49; the Windows leg failed and completed at 00:20:48. GitHub then marked the still-completing ubuntu leg `cancelled` (no cancel line in its log). A fail-fast race at job completion; under `--os-policy strict` each host runs one leg, so nothing cancels. Timing/os-policy.
- zn-ts-app / zn-ts-mono2 linux: a job with no setup-node runs `node`; GitHub ubuntu has node preinstalled, WSL has none (exit 127). Environment.
- zn-ts-app `wd` marker: my marker greps the workspace directory name for `app`; the lci work directory is `fx_zn-ts-app-<hash>`. Fixture artifact.
- zn-uv-proj linux `uv` 0.13.13 vs pinned 0.8.13: the setup-uv shim never downloads (ADR 0069) and reports `version:astral-sh/setup-uv failure:version-mismatch`. Design.
- Harness note (observed, cause not verified): after the first push of `fx/zn-glue` and `fx/zn-ts-mono`, the second force-push (an orphan commit; only the workflow file changed in content) started no GitHub run. Both workflows have `paths-ignore`. Wave 2 waited on GitHub and was stopped at the 40 min background limit; `zn-ts-app` and `zn-rust-crate` of that wave were compared afterwards with `difftest.py compare`. `fixtures/zn-ts-mono` and `fixtures/zn-glue` now hold the fixed content (same as the `*2` copies), but their table rows point at the first runs with the `length()` error. I reran the fixtures under new names (`zn-glue2`, `zn-ts-mono2`). Not compared with lci (lci has no force-push diff); a trap for other children: rename a fixture with `paths-ignore` instead of re-publishing it.

## Host side effects

- No new tool versions in the lci tool caches from these runs (a depth-2 before/after listing shows only Leiningen, clj-kondo, sbt, from other children). The node 20.18.0 and 20.20.2 directories (used by these pnpm jobs) hold no pnpm or yarn files on either host (#45 class checked).
- `pnpm/action-setup` (remote, run with `remote_actions: true`) writes pnpm 9.15.0 to `~/setup-pnpm` on both hosts (`C:\Users\sanka\setup-pnpm`, WSL `/home/sankalp/setup-pnpm`). Later runs of pnpm/action-setup reuse that directory.
- Go module cache: `github.com/google/go-cmp v0.7.0` in the host GOMODCACHE (Windows and WSL). `golangci-lint`, `pre-commit`, `nox`, `uv`, `pip` caches under WSL `~/.cache` (golangci-lint-action, pre-commit/action, nox, uv).
- Rust jobs set `RUSTUP_HOME=$RUNNER_TEMP/rustup` (as zj), so the host rustup default is unchanged.
