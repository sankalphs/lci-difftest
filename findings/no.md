# NO: real packages with their own workflows, lci main e0abca6

Linux only (Ubuntu 24.04 host, 4 CPUs, root, behind a proxy). Scripts: `findings/no_tools/`.

**Collection.** 1,468 package names tried, 458 have workflows (144 crates, 164 Go modules, 86 PyPI, 43 npm, 21 gems), 865 workflow files. 286 of them fit licence and size and have at least one job with allowed actions only. Packagist: not read (its archives are on a host that this environment refuses).

**Rank by number of projects:** no1 24, #933 4, no4 4 (+1), no5 3, no2 2, no3 1.

## 1. setup-python: Python 3.8 and 3.9 do not exist for `ubuntu-latest` (now Ubuntu 26.04): GitHub fails the step, lci installs them and the job is green (false green)

- Key no1. Fixture `no-min-py39`. OS: linux.
- Duplicate check: dd.py `was not found for`, `python+3.8`, `python+3.9`, `26.04`, and issues-*.json up to #1163: none. #486, #363 and #55 (closed) are about version texts and architectures, #933 (open) is the same kind for setup-go@v1.

Minimal workflow (fixture `no-min-py39`):

```yaml
on: push
jobs:
  py:
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, ubuntu-24.04]
        python: ["3.8", "3.9", "3.10"]
    steps:
      - uses: actions/setup-python@v6
        with: {python-version: "${{ matrix.python }}"}
      - run: python -c "import sys; print('DIFF::v=%d.%d' % sys.version_info[:2])"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51416699838):** the step fails on `ubuntu-latest` for 3.8 and 3.9: `The version '3.9' with architecture 'x64' was not found for Ubuntu 26.04.` 3.10 passes, and all three pass on `ubuntu-24.04`. In https://github.com/sankalphs/lci-difftest/actions/runs/51413078263 (`no-pyver`) 3.8 and 3.9 also pass on `ubuntu-22.04`, and 3.7 passes on `ubuntu-22.04` only.

**Actual (lci):** all 6 legs are `success`, with Python 3.8 and 3.9 from the lci tool cache, no gap and no warning.

**Impact:** `ubuntu-latest` moved to Ubuntu 26.04, and the versions that setup-python can download depend on the image. In a collection of 458 packages with workflows, 64 projects use setup-python on `ubuntu-latest` and 24 of them ask for 3.8 or 3.9 there (30 legs for 3.9, 12 for 3.8). Each of these matrix legs fails on GitHub now and passes locally. With the default `fail-fast: true` GitHub also cancels the other legs. A real project of the collection shows it (`no-p-reqmock`, https://github.com/sankalphs/lci-difftest/actions/runs/51413189777, job `oldest`): GitHub fails at setup-python, lci goes on to the tests.

**Likely cause:** `internal/shims/setup.go` and `internal/toolcache/python.go:InstallPython` take any version that uv or the host has. The shim does not know which versions the actions/python-versions manifest has for the image of the `runs-on` label. A table per image (as `hostedImages` in `internal/planner/os.go`) with the first and last minor version, or the manifest, would give a failed step or at least a gap.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all no-min-py39   # pushes fx/no-min-py39, runs lci, compares
# or by hand
git clone -q -b fx/no-min-py39 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/no-min-py39
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes too, so this is not "(main only)": the image of `ubuntu-latest` changed on GitHub.

## 2. (main only) (Linux) setup-node with Node 5 or older: every `npm` command fails with exit code 127 (`exec: .../_lci/node/4.9.1-x64/bin/node: not found`) (false red)

- Key no2. Fixture `no-min-node4`. OS: linux.
- Duplicate check: `npm+wrapper`, `nodePrefix`, `NPM_CONFIG_PREFIX`: #1140 (nvm refuses the variable) and #595 (closed) come from the same commit, not this.

Minimal workflow (fixture `no-min-node4`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        node: ["0.12", 4, 5, 6]
    steps:
      - uses: actions/setup-node@v6
        with: {node-version: "${{ matrix.node }}"}
      - run: echo "DIFF::node=$(node --version)"
      - run: echo "DIFF::npm=$(npm --version)"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51413816715):** npm 2.15.11 (Node 0.12 and 4), 3.8.6 (Node 5), 3.10.10 (Node 6).

**Actual (lci):** `npm` prints nothing for 0.12, 4 and 5: `<temp>/_lci/node/4.9.1-x64/bin/npm: 2: exec: <temp>/_lci/node/4.9.1-x64/bin/node: not found`. A plain `run: npm install` ends with exit code 127. Node 6 is right.

**Impact:** 2 of 458 collected projects have a Node 4 leg (0.10 and 0.12 too). In one of them, run as a fixture (`no-n-reusify`, https://github.com/sankalphs/lci-difftest/actions/runs/51413028149), the leg `4.x` passes on GitHub and fails in lci, and fail-fast then cancels the three other legs of the job.

**Likely cause:** `internal/shims/toolchain.go:nodePrefix` (commit 7344c279) links `npm` into a prefix directory of the leg. Its comment says that the script starts with `#!/usr/bin/env node`. The `npm-cli.js` of Node 0.10, 0.12, 4 and 5 starts with `#!/bin/sh` and `exec "`dirname "$0"`/node" "$0" "$@"`, so it looks for `node` beside the link, and the prefix has none. A `node` link in the prefix (or a launcher as on Windows) would fix it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all no-min-node4   # pushes fx/no-min-node4, runs lci, compares
# or by hand
git clone -q -b fx/no-min-node4 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/no-min-node4
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes (npm 2.15.11, 2.15.11, 3.8.6, 3.10.10), so this is "(main only)".

## 3. An unknown key directly below `on.workflow_dispatch:` (`secrets:`, `branches:`, `outputs:`) or `on.workflow_run.paths` makes lci refuse the workflow; GitHub runs it on push (false red)

- Key no3. Fixture `no-min-dispkeys`. OS: linux.
- Duplicate check: #158 (closed, other events), #1156 (input `type:` and `options:`), no issue for a key directly below `workflow_dispatch:` or for `workflow_run.paths`.

Minimal workflow (fixture `no-min-dispkeys`, one file for each key):

```yaml
on:
  push:
  workflow_dispatch:
    secrets: {TOKEN: {required: false}}      # also: branches: [main], outputs: {o: {value: x}}
  # run-paths.yml: workflow_run: {workflows: [other], paths: ["src/**"]}
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran=yes"
```

**Expected (GitHub):** the push runs all four files with success: https://github.com/sankalphs/lci-difftest/actions/runs/51416707298 (`secrets`), https://github.com/sankalphs/lci-difftest/actions/runs/51416707312 (`branches`), https://github.com/sankalphs/lci-difftest/actions/runs/51416707286 (`outputs`), https://github.com/sankalphs/lci-difftest/actions/runs/51416707283 (`workflow_run.paths`).

**Actual (lci):** exit 2, `config.workflow_invalid`: `on.workflow_dispatch: Unexpected value 'branches' (and 3 more invalid file(s))`. With other valid workflows in the repository they run, but the exit code is 1 (`no-onkeys`).

**Impact:** 1 of 458 collected projects has it (`secrets:` below `workflow_dispatch:`, copied from `workflow_call:`).

Limits, measured in `no-onkeys`: an unknown key below `workflow_call:` is refused by both. The unknown `type:` of an input is #1156. #158 (closed) fixed the same for the extra filter keys of other events.

**Likely cause:** `internal/act/schema/workflow_schema.json`: `workflow-dispatch-mapping` allows only `inputs`, and `workflow-run-mapping` has no `paths`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all no-min-dispkeys   # pushes fx/no-min-dispkeys, runs lci, compares
# or by hand
git clone -q -b fx/no-min-dispkeys https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/no-min-dispkeys
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 refuses the files too, so this is not "(main only)".

## 4. (low) A step name that ends in an expression with an empty value: GitHub keeps the blank before it (`Setup Go `), lci cuts it; a step `run: ${{ x }}` with an empty value is named `run` on GitHub and `''` in lci

- Key no4. Fixture `no-min-stepname`. OS: linux.
- Duplicate check: #204 and #776 (closed) cover other name cases.

Minimal workflow (fixture `no-min-stepname`):

```yaml
on: push
jobs:
  names:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{k: a, e: ""}]}}
    steps:
      - {name: "Run ${{ matrix.e }}", run: echo ran}
      - {name: "Quoted ", run: echo quoted}
      - {name: " Lead ${{ matrix.k }} ", run: echo lead}
      - run: "${{ matrix.e }}"
```

| step | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51417884015) | lci |
|---|---|---|
| `Run ${{ matrix.e }}` (also skipped, and with `env.NONE`) | `Run ` | `Run` |
| `"Quoted "`, `" Lead ${{ matrix.k }} "` | `Quoted`, `Lead a` | the same |
| `run: ${{ matrix.e }}` without a name | `run` | `''` |

So GitHub trims the text of `name:` before it evaluates the expressions, not the result.

**Impact:** display only: `failures[].step_name` and tools that pair the steps with GitHub's jobs API by name. 4 of 458 collected projects have such a name in at least one leg (a matrix key with a typing error, or a leg without the key: `Setup Go ${{ matrix.go-version }}`), 1 has the `run:` case.

**Likely cause:** `internal/workflow/types.go:FormatStepName`: `strings.TrimRight(name, " \t")` on the evaluated name (commit 89ab5cca). #204 and #776 (both closed) are the earlier name cases. The empty `run:` name returns `""` at the start of the same function.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all no-min-stepname   # pushes fx/no-min-stepname, runs lci, compares
# or by hand
git clone -q -b fx/no-min-stepname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/no-min-stepname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives `Run ` as GitHub does (and does not trim `Quoted `), so the first case is "(main only)"; the `run:` case is not (5b2d0a9 shows the raw `Run ${{ matrix.e }}`).

## 5. Hatch and Pipenv keep the project environment in HOME under the path of the project: after a dependency is removed, the next `lci run` still imports it, also with --isolate and --hosted (false green)

- Key no5. Fixture `no-min-envhome-b`. OS: linux.
- Duplicate check: `HOME`, `hatch`, `pipenv`, `virtualenvs`: only nd4 (poetry with `virtualenvs.create false`). ADR 0087 lists files in `$HOME` as a known gap in general.

Minimal workflow (fixtures `no-min-envhome-a` and `no-min-envhome-b`: the same files, but `b` has no dependency on `iniconfig` although `src/app/__init__.py` has `import iniconfig`):

```yaml
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: "3.12"}
      - run: pip install ${{ matrix.tool }}
      - run: ${{ matrix.run }}
# hatch:  hatch run python -c "import app"
# pipenv: pipenv install && PYTHONPATH=src pipenv run python -c "import app"
# poetry: poetry install && poetry run python -c "import app"
```

**Expected (GitHub):** `a` passes (https://github.com/sankalphs/lci-difftest/actions/runs/51422171148). `b` fails in all three legs with `No module named 'iniconfig'` (https://github.com/sankalphs/lci-difftest/actions/runs/51422178090).

**Actual (lci), in one clone: run `a`, take the dependency out, run again:**

| run | hatch | pipenv | poetry |
|---|---|---|---|
| `a`: `lci run`, `--isolate`, `--hosted` | success | success | success |
| `b`: `lci run`, uncommitted, committed and a second time | success (wrong) | success (wrong) | failure |
| `b`: `lci run --isolate`, after an earlier `--isolate` run of `a` | success (wrong) | success (wrong) | failure |
| `b`: `lci run --hosted`, after an earlier `--hosted` run of `a` | success (wrong) | success (wrong) | failure |

There is no gap and no warning; the JSON of a `--hosted` run says `parity: complete`. The first run on a new path is right.

**Impact:** a dependency that was removed, or renamed, from `pyproject.toml` is the usual packaging mistake that CI has to find. 3 of 458 collected projects use hatch in their workflows, none uses pipenv. In one of them, run as a fixture (`no-p-hatchvcs-dep`), GitHub fails both legs and lci passes them in shared mode, from the leg cache of that wrong pass, and with `--isolate`.

**Likely cause:** hatch uses `~/.local/share/hatch/env/virtual/<project>/<hash of the path>` and pipenv `~/.local/share/virtualenvs/<project>-<hash of the path>`. Both only add packages. The path is the same in each run: the work tree, or the stable slot of `--isolate` (ADR 0122). ADR 0087 lists "a file in `$HOME` stays for the next job" as a known gap, and setup-python already makes its own environment for each leg (ADR 0076). The setup-python shim could also point `HATCH_DATA_DIR` and `WORKON_HOME` to the temp directory of the leg when the job does not set them. At least `--isolate` and `--hosted` should not reuse them.

To see it by hand, clone `fx/no-min-envhome-a`, run lci, copy `pyproject.toml` and `Pipfile` of `fx/no-min-envhome-b` over it, and run lci again (`findings/no_tools/bugrun.py no-min-envhome-a no-min-envhome-b --iso-first` does all steps). The commands below run `b` alone and give the right result.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all no-min-envhome-b   # pushes fx/no-min-envhome-b, runs lci, compares
# or by hand
git clone -q -b fx/no-min-envhome-b https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/no-min-envhome-b
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes too (`--isolate` on the same slot state), so this is not "(main only)".

## Fixture runs

| fixture | GitHub runs | jobs | result |
|---|---|---|---|
| no-g-ff3 | https://github.com/sankalphs/lci-difftest/actions/runs/51412056478 | 1 | difference: `actions/setup-go@v1` fails on GitHub, #933 (comment no_c933.md) |
| no-g-ff4 | https://github.com/sankalphs/lci-difftest/actions/runs/51412045792 | 1 | MATCH, red on both (gofmt) |
| no-g-gointernal | https://github.com/sankalphs/lci-difftest/actions/runs/51412065589 | 2 | MATCH, red on both |
| no-g-jwt | https://github.com/sankalphs/lci-difftest/actions/runs/51413093205 | 3 | MATCH |
| no-g-lo | https://github.com/sankalphs/lci-difftest/actions/runs/51413825015 | 4 | MATCH, red on both (does not compile) |
| no-g-semver | https://github.com/sankalphs/lci-difftest/actions/runs/51412038990 51412038944 | 4 | MATCH |
| no-g-yaml | https://github.com/sankalphs/lci-difftest/actions/runs/51413835481 | 5 | MATCH |
| no-min-dispkeys | https://github.com/sankalphs/lci-difftest/actions/runs/51416707298 51416707283 51416707312 51416707286 | 4 | no3 |
| no-min-dispsec | https://github.com/sankalphs/lci-difftest/actions/runs/51411541661 51411541504 | 2 | no3 |
| no-min-load | https://github.com/sankalphs/lci-difftest/actions/runs/51411539610 51411539813 51411539524 51411539790 ... | 7 | MATCH |
| no-min-node4 | https://github.com/sankalphs/lci-difftest/actions/runs/51413816715 | 4 | no2 |
| no-min-py39 | https://github.com/sankalphs/lci-difftest/actions/runs/51416699838 | 6 | no1 |
| no-min-stepname | https://github.com/sankalphs/lci-difftest/actions/runs/51417884015 | 1 | the harness strips names, so it says MATCH; the raw names differ: no4 |
| no-n-exit | https://github.com/sankalphs/lci-difftest/actions/runs/51412996665 | 4 | MATCH |
| no-n-json | https://github.com/sankalphs/lci-difftest/actions/runs/51413020962 | 5 | MATCH |
| no-n-reusify | https://github.com/sankalphs/lci-difftest/actions/runs/51413028149 | 9 | difference: no2 (leg 4.x) |
| no-n-trans | https://github.com/sankalphs/lci-difftest/actions/runs/51413012744 | 3 | MATCH |
| no-n-uri | https://github.com/sankalphs/lci-difftest/actions/runs/51413005481 | 7 | MATCH, red on both with the same failed tests |
| no-onkeys | https://github.com/sankalphs/lci-difftest/actions/runs/51411878397 51411878289 51411878370 51411878530 ... | 19 | no3 (5 files) and #1156 (1 file); 13 other files match |
| no-p-config | https://github.com/sankalphs/lci-difftest/actions/runs/51413195660 | 3 | job lint: pydoctor cannot read docs.python.org (environment); both test legs match |
| no-p-environ | https://github.com/sankalphs/lci-difftest/actions/runs/51413121617 51413120580 51413120756 | 6 | 4 of 6 jobs match; I stopped the run (tox environments of 1.8 GB, over my disk limit), so 3.13 and lint are not compared |
| no-p-hatchvcs | https://github.com/sankalphs/lci-difftest/actions/runs/51413847281 | 2 | MATCH |
| no-p-more | https://github.com/sankalphs/lci-difftest/actions/runs/51413203244 | 2 | leg 3.11 red on both at the same step; fail-fast cancels leg 3.13 in lci before it starts, on GitHub it had ended (timing) |
| no-p-nodeenv | https://github.com/sankalphs/lci-difftest/actions/runs/51413128475 51413128508 | 6 | MATCH |
| no-p-ref | https://github.com/sankalphs/lci-difftest/actions/runs/51413179175 | 9 | MATCH, `style` red on both (18 errors) |
| no-p-reqmock | https://github.com/sankalphs/lci-difftest/actions/runs/51413189721 51413189777 | 2 | difference: no1 (job oldest, Python 3.8). lci then fails one test that reads the CA variable of this host (environment) |
| no-p-tenacity | https://github.com/sankalphs/lci-difftest/actions/runs/51413855913 | 5 | MATCH |
| no-p-typing | https://github.com/sankalphs/lci-difftest/actions/runs/51413138090 | 6 | docs: intersphinx hosts refused (environment); 5 of 6 jobs match, with the artifact hand-over |
| no-p-waitress | https://github.com/sankalphs/lci-difftest/actions/runs/51413146521 | 5 | docs: docs.python.org (environment); test and coverage: 3 tests need IPv6, which this host does not have (environment); lint matches (red on both) |
| no-p-zipp | https://github.com/sankalphs/lci-difftest/actions/runs/51413170738 | 4 | 3 jobs: the stdlib `test` package (#756) comes from www.python.org, refused here (environment); docs: docs.python.org (environment); diffcov red on both |
| no-pyver | https://github.com/sankalphs/lci-difftest/actions/runs/51413078263 | 12 | no1; 3.6 and 3.7 are not available to lci here: reported as version gap |
| no-pyver2 | https://github.com/sankalphs/lci-difftest/actions/runs/51413084575 | 13 | version gaps reported by lci (2.7, 3.5, 3.16, PyPy: hosts refused here); no silent difference |
| no-r-byteorder | https://github.com/sankalphs/lci-difftest/actions/runs/51414894773 | 3 | MATCH |
| no-r-crc | https://github.com/sankalphs/lci-difftest/actions/runs/51414902568 | 1 | MATCH |
| no-r-probe | https://github.com/sankalphs/lci-difftest/actions/runs/51414909881 | 4 | MATCH |
| no-r-tar | https://github.com/sankalphs/lci-difftest/actions/runs/51414918078 | 3 | MATCH, red on both (tests/archives is not in the package); `required-checks` too |

Bug fixtures, compared with `bugrun.py` in one clone: green run with the cache on, the edit uncommitted, committed, the same again, `--isolate`:

| fixture | edit | GitHub run | GitHub | lci |
|---|---|---|---|---|
| no-g-semver-bug | wrong condition in the source | https://github.com/sankalphs/lci-difftest/actions/runs/51414842796 | red | all 5 runs equal to GitHub |
| no-n-json-bug | safe mode returns the object | https://github.com/sankalphs/lci-difftest/actions/runs/51414851392 | red | all 5 runs equal to GitHub |
| no-p-tenacity-bug | `>=` to `>` | https://github.com/sankalphs/lci-difftest/actions/runs/51414860731 | red | all 5 runs equal to GitHub |
| no-n-exit-bug | removeListener call removed; the tests of the project do not see it | https://github.com/sankalphs/lci-difftest/actions/runs/51414866957 | green | all 5 runs equal to GitHub |
| no-n-trans-bug | null check changed | https://github.com/sankalphs/lci-difftest/actions/runs/51414876283 | red | all 5 runs equal to GitHub |
| no-n-trans-rm | a test fixture file removed | https://github.com/sankalphs/lci-difftest/actions/runs/51419231318 | red | all 5 runs equal to GitHub |
| no-p-hatchvcs-bug | option name changed; the tests of the project do not see it | https://github.com/sankalphs/lci-difftest/actions/runs/51414886895 | green | all 5 runs equal to GitHub |
| no-r-crc-bug | wrong constant | https://github.com/sankalphs/lci-difftest/actions/runs/51419223558 | red | all 5 runs equal to GitHub |
| no-p-config-bug | `any` to `all` | https://github.com/sankalphs/lci-difftest/actions/runs/51423232334 | red | both test legs red as on GitHub in all 4 runs; lint red in lci only (environment, as without the edit) |
| no-p-hatchvcs-dep | a dependency removed from pyproject.toml: **false green in all runs, no5** | https://github.com/sankalphs/lci-difftest/actions/runs/51420677754 | red | green in all runs after the edit (fourth run from the leg cache): no5 |
| no-min-envhome-b | no5 | https://github.com/sankalphs/lci-difftest/actions/runs/51422178090 | red | hatch and pipenv green, poetry red: no5 |
| no-min-envhome-a | the start state for no5 | https://github.com/sankalphs/lci-difftest/actions/runs/51422171148 | green | green |

With `fail-fast` the leg that fails first can differ (lci runs the legs of one work tree one after the other); such rows count as equal.

## Static pass (all 865 files, push, pull_request, schedule, workflow_dispatch)

- 1,294 jobs: legs, job names, `runs-on` and decided job `if:` are equal to my own expander (`expand.mjs`); one difference (the order of an include leg) was a fault of the expander, GitHub agrees with lci (`no-min-load`).
- 22,938 steps: names and 2,717 decided step `if:` values are equal, except the blanks of no4 (the expander trims names).
- @actions/workflow-parser refuses 7 files. GitHub accepts six of them and lci too (null filters in 4 projects, `merge_group` with extra keys in 2: `no-min-load`). lci refuses only the file of no3.
- 5b2d0a9 against e0abca6: only known improvements (null filters #256, names, shims, notes, containers).

## Notes, no issue written

- `lci plan --event workflow_dispatch` without `--workflow` ends with exit 2 when one workflow has a required input: 30 of 458 projects. The message says what to do.
- 8 projects use removed versions of the cache and artifact actions (`unsupported:invalid-step`, #320); 7 use checkout `path:`; 51 have jobs that call a workflow of another repository. lci reports each of them as a gap or as unsupported.
- `::debug::` lines are in the step log of lci and not in GitHub's (#984).

## Ruled out

- The red jobs that are marked "environment" in the table: the log of each was read. The cause is a host that the proxy refuses (docs.python.org, www.python.org, documentation sites), no IPv6, or the CA variable of this host.
- The Rust fixtures ran with a private `RUSTUP_HOME`; `rustup default` and `rustup update` in steps change the toolchains of the user (#209, ADR 0144), so this was not tested again.

## Not verified

- Packagist projects, Ruby projects as real runs (of the 21 gems only 2 jobs use allowed actions alone, and neither tests the gem on a plain runner), and Rust jobs with nightly or beta.
- 27 projects ran; a planted bug was compared for 8 of them (10 edits), not for each one. Projects that are red on GitHub without an edit got none.
- The versions in no1 come from two GitHub fixtures, not from the manifest file. Tags of setup-python other than v6 were seen once (v4, `no-p-reqmock`).
- no5 for Windows, and why poetry gives the right result (the job fails with the same import error as on GitHub; the cause was not looked at).
- jobs that were left out of the fixtures: publish and deploy jobs, macOS and Windows legs, jobs with marketplace actions, sudo and apt steps.

## Filing (orchestrator)
- no1-no5 are #1167-#1171, comment on #933. All repeated on e0abca6 and 5b2d0a9.
- no5 corrected: poetry has the same false green with `--isolate` and `--hosted` (5 of 5 runs, also 5b2d0a9). In the default mode it fails only because of the untracked poetry.lock of the first run. The issue has the right table and a repro that shows the bug; the table above is the older one.
- fixtures/no-g-jwt is not in main: the package holds its own public test keys (private key files). Its run is in the table above.
- findings/no_tools: set the two /path/to values before use.
