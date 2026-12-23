# PP: test runners, linters and reporters that detect CI, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tools: `findings/pp_pub.py <fixture>` (publishes a fixture with a
real history on top of `fx/<fixture>-base`), `findings/pp_cmp.py <fixture> [name] [-v]` (compares jobs, steps, markers and annotations without
paths and times), `findings/pp_write.py` (writes this file and `issues-pp.json`).

## 1. --isolate: `origin/main` in a `fetch-depth: 0` checkout is the local `main` of the developer, not the remote branch: `git diff origin/main...HEAD` tests the wrong changes (false green)

- Key pp1. OS: linux.
- Duplicate check: #120 (closed) added the remote branches that have no local branch of the same name; when both exist, the local one wins. No issue about that.

Minimal workflow (fixture `pp-min-originmain`; `fx/pp-min-originmain-base` stands for `main`):

```yaml
on: push
env: {MAIN: origin/fx/pp-min-originmain-base}     # stands for origin/main
jobs:
  changed:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5, with: {fetch-depth: 0}}
      - run: |
          echo "DIFF::main=$(git log -1 --format=%s $MAIN)"
          echo "DIFF::files=$(git diff --name-only $MAIN...HEAD | paste -sd,)"
      - run: if ! git diff --quiet $MAIN...HEAD -- pkg; then echo "pkg changed, its tests fail"; exit 1; fi
```

History: `main` = "chore: base", then on the pushed branch "feat: change pkg" and "ci: workflow". The developer made the feature commit on the local `main` first and branched from it, so the local `main` is one commit ahead of `origin/main` (never pushed).

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51264217692 (`failure`). `origin/main` is the branch on GitHub: `main=chore: base of pp-min-originmain`, `files=.github/workflows/w.yml,pkg/a.txt`, the tests of `pkg` run and fail.

**Actual (lci run --isolate):** exit 0, `ok: true`. `main=feat: change pkg`, `files=.github/workflows/w.yml`: the change of `pkg` is not seen and its tests do not run. Every "only what changed" tool reads the same ref (`jest --changedSince=origin/main`, `vitest --changed origin/main`, `turbo --affected`, `nx affected`, `changeset status --since`). `lci push` isolates by default (ADR 0109), so the push guard is green.

The other direction is the everyday case, a local `main` that is behind (fixture `pp-min-originstale`): a job that checks `git merge-base --is-ancestor origin/main HEAD` ("branch must be up to date") fails on GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51264758693) and passes in lci, although the clone has the newer `origin/main`. In the same run a local branch and a local tag that were never pushed are visible in lci as `origin/pp-never-pushed` and `pp-never-pushed`, and not on GitHub.

Without `--isolate`, both fixtures give the GitHub result: the steps then see the real `refs/remotes/origin/*`.

**Likely cause:** `internal/shims/fresh.go`: the depth 0 fetch uses the refspec `+refs/heads/*:refs/remotes/origin/*` on the local repository, and `remoteOnlySpecs` leaves out each `refs/remotes/origin/<name>` that has a local branch ("A local branch ... wins over a remote one of the same name"). ADR 0082 writes the rule down but not this effect. For every branch but the tested one, `refs/remotes/origin/<name>` of the source is what GitHub has; a local branch without a remote one is not on GitHub.

**Repro**

```sh
git clone -q -b fx/pp-min-originmain https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pp-min-originmain
git branch fx/pp-min-originmain-base HEAD~1        # the local main is one commit ahead
lci run --json --os-policy strict --no-cache --isolate
```

For `pp-min-originstale` use the same commands with `git branch fx/pp-min-originstale-base HEAD~1` (there the local main is one commit behind).

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. --isolate: `git fetch --unshallow` and `git fetch --deepen` in a step get no history for a commit that is not pushed yet: the step passes, the clone stays shallow, the next git step fails (false red)

- Key pp2. OS: linux.
- Duplicate check: No issue has "unshallow" or "deepen". #451 and #225 are about the shallow checkout itself.

Minimal workflow (fixture `pp-min-unshallow`; the usual step after a default checkout, before `git describe`, setuptools-scm or a diff against main):

```yaml
on: push
jobs:
  unshallow:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git fetch --prune --unshallow
      - run: |
          echo "DIFF::shallow=$(git rev-parse --is-shallow-repository)"
          echo "DIFF::commits=$(git log --format=%s | paste -sd,)"
      - run: git diff --name-only origin/fx/pp-min-unshallow-base...HEAD
  deepen:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git fetch --deepen=1
      - run: git diff --name-only HEAD~1
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51262864561 (`success`). `shallow=false`, `commits=ci: workflow,feat: a,chore: base of pp-min-unshallow`, and both diffs work.

**Actual (lci run --isolate, HEAD not pushed yet):** `git fetch --prune --unshallow` and `git fetch --deepen=1` exit 0, but `shallow=true` and `commits=ci: workflow`. The next steps fail with exit code 128: `fatal: origin/fx/pp-min-unshallow-base...HEAD: no merge base` and `fatal: ambiguous argument 'HEAD~1': unknown revision or path not in the working tree.`

A commit that is not pushed is the normal state for lci: `lci push` tests it before the push, with `--isolate` by default (ADR 0109). When the same commit is already on GitHub the workflow passes in lci, so a repeat after the push hides the problem. `git fetch origin $GITHUB_SHA` fails too (`upload-pack: not our ref`; larger fixture `pp-fetch`, https://github.com/sankalphs/lci-difftest/actions/runs/51261668721).

Without `--isolate` the `unshallow` job is red as well: the working tree has the full history (ADR 0040), and git refuses with `fatal: --unshallow on a complete repository does not make sense` (exit 128). So no mode runs this workflow. The history warning of lci (`internal/cli/gitwarn.go`, `unshallowRe`) takes a step with `--unshallow` or `--deepen` as correct and says nothing.

**Likely cause:** `internal/shims/fresh.go`: the shallow clone is made self-contained (`ownObjects`, #451) and its `origin` is the GitHub URL. The server does not know the shallow boundary commit, so it sends no parents and git reports no error. The parents are only in the local repository.

**Repro**

```sh
git clone -q -b fx/pp-min-unshallow https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pp-min-unshallow
git commit -q --amend --no-edit --reset-author --date=2026-01-01T00:00:00   # a commit that GitHub does not have
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. --isolate with `fetch-depth: 0`: the clone has no objects of its own (`objects/info/alternates`), so go-git, isomorphic-git and git in a `docker run -v "$PWD:/src"` step do not find the commits (false red)

- Key pp3. OS: linux.
- Duplicate check: #451 (closed) made only the shallow checkouts self-contained. No issue about tools that do not read alternates.

Minimal workflow (fixture `pp-min-alternates`):

```yaml
on: push
jobs:
  isomorphic-git:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5, with: {fetch-depth: 0}}
      - {uses: actions/setup-node@v5, with: {node-version: 22.21.1}}
      - run: npm ci
      - run: node log.mjs                 # git.log({ fs, dir: '.' })
  go-git:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5, with: {fetch-depth: 0}}
      - {uses: actions/setup-go@v6, with: {go-version: 1.25.4, cache: false}}
      - run: go run .                     # git.PlainOpen, then Log from HEAD
        working-directory: go
  docker-run:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5, with: {fetch-depth: 0}}
      - run: docker run --rm -v "$PWD:/src" -w /src alpine/git:v2.49.1 -c safe.directory=/src log --oneline
  plain-git:                              # control: the git command line works
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5, with: {fetch-depth: 0}}
      - run: echo "DIFF::commits=$(git log --oneline | wc -l)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51265650222 (`success`): each job sees the 3 commits.

**Actual (lci run --isolate):** 3 of 4 jobs fail, only the control job `plain-git` passes.

- `isomorphic-git` 1.45.16: `NotFoundError: Could not find 6ec466c583c8aa667738d355fd7df8fac7b71185.`
- `go-git` v5.16.4: `log object not found` (`Repository.Log` from HEAD)
- `docker-run`: the alternates file names a directory of the host that is not in the container, so git in the container ends with `fatal: bad object HEAD`

Without `--isolate` all 4 jobs pass. With the default `fetch-depth: 1` isomorphic-git works too, because that clone gets its own pack (#451; fixture `pp-isogit`, https://github.com/sankalphs/lci-difftest/actions/runs/51263778410).

**Likely cause:** `internal/shims/fresh.go`: a full-history clone keeps `.git/objects/info/alternates` with the path of the source repository (ADR 0082: "a full-history checkout keeps the alternates", for speed). The git command line follows the file; libraries with an own object reader and a container with only the workspace mounted do not. actions/checkout makes a clone with its own objects.

**Repro**

```sh
git clone -q -b fx/pp-min-alternates https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pp-min-alternates
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. setup-python: site-packages is below the RUNNER_TEMP of the leg, so its path differs between legs that run in parallel; `coverage combine` in a later job fails with "No source for code" (false red)

- Key pp4. OS: linux.
- Duplicate check: #703 (closed, ADR 0195) gave artifact jobs one workspace path; site-packages is not in the workspace. ADR 0162 made RUNNER_TEMP stable only for legs that run one after the other.

Minimal workflow (fixture `pp-min-covtemp`; a matrix uploads coverage data of the installed package, a last job combines it):

```yaml
on: push
jobs:
  test:
    strategy: {matrix: {shard: [1, 2]}}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: actions/setup-python@v6, with: {python-version: '3.13'}}
      - run: pip install -q coverage==7.18.0 pytest==9.2.0 .   # not editable: calc is in site-packages
      - run: coverage run -m pytest -q tests/test_${{ matrix.shard }}.py
      - uses: actions/upload-artifact@v4
        with: {name: "cov-${{ matrix.shard }}", path: .coverage.*, include-hidden-files: true}
  report:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: actions/setup-python@v6, with: {python-version: '3.13'}}
      - run: pip install -q coverage==7.18.0 .
      - {uses: actions/download-artifact@v4, with: {pattern: cov-*, merge-multiple: true}}
      - run: coverage combine -q
      - run: coverage report --fail-under=100
  lint:                          # with --isolate this job holds the first temp dir
    runs-on: ubuntu-latest
    steps: [{run: sleep 20}]
```

`pyproject.toml` has `[tool.coverage.run]` with `source = ["calc"]` and `parallel = true`; each shard covers one half of `calc`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51263006125 (`success`). site-packages is `/opt/hostedtoolcache/Python/3.13.x/x64/lib/python3.13/site-packages` in each job, so the data files name the same source file and the report has 100 %.

**Actual (lci run --parallel 2):** `coverage report` exits 1:

```
No source for code: '/tmp/lci-temp-1/_lci/python/venv-641a70f3/lib/python3.13/site-packages/calc/__init__.py'
```

The combine job runs with `/tmp/lci-temp-0`. The same with `--isolate --parallel 2` (3 of 3 runs): the test legs wait for the one run workspace (ADR 0195), but another job (`lint`) holds the first temp directory. With `--parallel 1` and no other lci process on the host the workflow passes; a second lci run at the same time (two agents, two repositories) is enough to break it, because the temp slots are shared by all lci processes.

Every absolute path of an installed package that goes to another job has this problem (coverage data and XML, tracebacks in reports, compiled extension or build caches).

**Likely cause:** `internal/shims/setup.go` puts the job venv in `<RUNNER_TEMP>/_lci/python/venv-<hash>` (ADR 0076), and `internal/executor/tempslot.go:takeTempSlot` gives legs that run at the same time different slots `lci-temp-<n>` (ADR 0162, which names only a cache miss as the effect). The run workspace of ADR 0195 would need the same rule for the temp directory or the venv.

**Repro**

```sh
git clone -q -b fx/pp-min-covtemp https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pp-min-covtemp
lci run --json --os-policy strict --no-cache --parallel 2
```

Repeat it when `pip install .` of the two legs collides in the shared `build/` folder (the legs share one working tree without `--isolate`), or add `--isolate`.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Fixtures

| Fixture | GitHub run | Result on Linux |
|---|---|---|
| pp-js (vitest 5.1.2, jest 30.5.2, mocha 12, node --test, tsc, eslint 10, ci-info, env-ci, is-ci, std-env; summaries, snapshots, coverage) | 51259122173 | MATCH (44 annotations), also with --isolate; only times, test order, the shared tree of ADR 0040 |
| pp-js2 (biome ci, oxlint, stylelint, prettier, knip, cspell, lint-staged, husky, playwright, ava, listr2, ora, @actions/core and @actions/github) | 51260552396 | MATCH (50 annotations), also with --isolate |
| pp-py (pytest 9.2 with annotate-failures, xdist, cov, split, rerunfailures; unittest, xmlrunner, ruff, mypy, flake8, pylint, black, setuptools-scm, git describe) | 51259523923 | MATCH (72 annotations), also with --isolate; venv path (ADR 0076), COLUMNS in xdist workers (readline of the python build) |
| pp-py2 (hypothesis, inline-snapshot, syrupy, md-report, sugar, tox, nox, basedpyright, ty, pre-commit, codespell, yamllint, sphinx, bandit, build, twine) | 51260861279 | MATCH (36 annotations), also with --isolate |
| pp-go (go vet, go test, gotestsum formats, staticcheck, gofmt) | 51259798573 | MATCH (25 annotations), also with --isolate; package order |
| pp-rs (cargo check, test, doc tests, insta in CI, clippy, fmt) | 51259805501 | MATCH; `cargo fmt --check` has colour codes when the host has TERM (ADR 0032) |
| pp-rbphp (rspec, rspec-github, rubocop, minitest, simplecov; phpunit, paratest, phpstan, php-cs-fixer, phpcs, ci-detector) | 51265049933 | MATCH (15 annotations); host versions |
| pp-color (FORCE_COLOR, CLICOLOR_FORCE, PY_COLORS with the matchers and reporters; fds, /dev/stdout, signals) | 51264535823 | MATCH; gh prints ESC as `^[`; ulimit of the host |
| pp-pty (`shell: script ... bash {0}`, pty.spawn, tty tests, commands with CR) | 51263436614 | MATCH |
| pp-multi (three pythons in one setup-python, tox, nox, uv, uvx) | 51263429872 | MATCH but python 3.14 (gap `version:actions/setup-python`; probably a download host that this container refuses) |
| pp-piplist, pp-min-nestedvenv, pp-pyloc (preinstalled packages, venv with system site packages, cache of pythonLocation) | 51265318133, 51265701801, 51263011603 | MATCH; `pip install --user` fails (ADR 0076), dbm.gnu, tkinter (python build) |
| pp-git (diff, merge-base, describe, jest --changedSince, vitest --changed, turbo --affected, nx affected, commitlint, changeset, biome --changed, lint-staged --diff at depth 0, 1, 2) | 51261310565 | MATCH with --isolate |
| pp-fetch (fetch in a step: --unshallow, --deepen, base, $GITHUB_SHA, pull) | 51261668721 | pp2 |
| pp-cov, pp-min-covtemp | 51262069507, 51263006125 | pp4 |
| pp-isogit, pp-min-alternates | 51263778410, 51265650222 | pp3 |
| pp-min-originmain, pp-min-originstale | 51264217692, 51264758693 | pp1 |
| pp-min-unshallow | 51262864561 | pp2 |

Not filed: the host env goes to the steps (ADR 0032), so `CLAUDECODE` or `AI_AGENT` of an agent session and `TERM` reach the tools; these runs had them
removed (TERM=xterm-256color). `actions/cache` or a composite upload of data with workspace paths under `--isolate` is a limit named in ADR 0195.

Remote branches: `fx/pp-*`, plus the base branches `fx/pp-git-base`, `fx/pp-fetch-base`, `fx/pp-isogit-base`, `fx/pp-min-unshallow-base`,
`fx/pp-min-originmain-base`, `fx/pp-min-originstale-base`, `fx/pp-min-alternates-base` (keep the `pp-min-*` ones for the repros).

## Filing (orchestrator)
- pp1-pp4 filed after a second run of the by-hand repros (same results).
