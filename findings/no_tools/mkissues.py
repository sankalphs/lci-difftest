"""NO: writes findings/issues-no.json"""
import json
V = "\n\n**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {f}   # pushes fx/{f}, runs lci, compares\n# or by hand\ngit clone -q -b fx/{f} https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{f}\nlci run --json --os-policy strict --no-cache\n```\n\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). {v}\n\nFound by differential testing (lci on Linux against GitHub-hosted runners); the fixture is the branch `fx/{f}` of sankalphs/lci-difftest."
R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
I = []
def add(key, fx, title, body, v): I.append(dict(key=key, fx=fx, title=title, body=body.strip() + V.format(f=fx, v=v), label='bug'))
add('no1', 'no-min-py39', "setup-python: Python 3.8 and 3.9 do not exist for `ubuntu-latest` (now Ubuntu 26.04): GitHub fails the step, lci installs them and the job is green (false green)", f"""
Minimal workflow (fixture `no-min-py39`):

```yaml
on: push
jobs:
  py:
    runs-on: ${{{{ matrix.os }}}}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, ubuntu-24.04]
        python: ["3.8", "3.9", "3.10"]
    steps:
      - uses: actions/setup-python@v6
        with: {{python-version: "${{{{ matrix.python }}}}"}}
      - run: python -c "import sys; print('DIFF::v=%d.%d' % sys.version_info[:2])"
```

**Expected (GitHub, {R}51416699838):** the step fails on `ubuntu-latest` for 3.8 and 3.9: `The version '3.9' with architecture 'x64' was not found for Ubuntu 26.04.` 3.10 passes, and all three pass on `ubuntu-24.04`. In {R}51413078263 (`no-pyver`) 3.8 and 3.9 also pass on `ubuntu-22.04`, and 3.7 passes on `ubuntu-22.04` only.

**Actual (lci):** all 6 legs are `success`, with Python 3.8 and 3.9 from the lci tool cache, no gap and no warning.

**Impact:** `ubuntu-latest` moved to Ubuntu 26.04, and the versions that setup-python can download depend on the image. In a collection of 458 packages with workflows, 64 projects use setup-python on `ubuntu-latest` and 24 of them ask for 3.8 or 3.9 there (30 legs for 3.9, 12 for 3.8). Each of these matrix legs fails on GitHub now and passes locally. With the default `fail-fast: true` GitHub also cancels the other legs. A real project of the collection shows it (`no-p-reqmock`, {R}51413189777, job `oldest`): GitHub fails at setup-python, lci goes on to the tests.

**Likely cause:** `internal/shims/setup.go` and `internal/toolcache/python.go:InstallPython` take any version that uv or the host has. The shim does not know which versions the actions/python-versions manifest has for the image of the `runs-on` label. A table per image (as `hostedImages` in `internal/planner/os.go`) with the first and last minor version, or the manifest, would give a failed step or at least a gap.
""", "5b2d0a9 passes too, so this is not \"(main only)\": the image of `ubuntu-latest` changed on GitHub.")
add('no2', 'no-min-node4', "(main only) (Linux) setup-node with Node 5 or older: every `npm` command fails with exit code 127 (`exec: .../_lci/node/4.9.1-x64/bin/node: not found`) (false red)", f"""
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
        with: {{node-version: "${{{{ matrix.node }}}}"}}
      - run: echo "DIFF::node=$(node --version)"
      - run: echo "DIFF::npm=$(npm --version)"
```

**Expected (GitHub, {R}51413816715):** npm 2.15.11 (Node 0.12 and 4), 3.8.6 (Node 5), 3.10.10 (Node 6).

**Actual (lci):** `npm` prints nothing for 0.12, 4 and 5: `<temp>/_lci/node/4.9.1-x64/bin/npm: 2: exec: <temp>/_lci/node/4.9.1-x64/bin/node: not found`. A plain `run: npm install` ends with exit code 127. Node 6 is right.

**Impact:** 2 of 458 collected projects have a Node 4 leg (0.10 and 0.12 too). In one of them, run as a fixture (`no-n-reusify`, {R}51413028149), the leg `4.x` passes on GitHub and fails in lci, and fail-fast then cancels the three other legs of the job.

**Likely cause:** `internal/shims/toolchain.go:nodePrefix` (commit 7344c279) links `npm` into a prefix directory of the leg. Its comment says that the script starts with `#!/usr/bin/env node`. The `npm-cli.js` of Node 0.10, 0.12, 4 and 5 starts with `#!/bin/sh` and `exec "`dirname "$0"`/node" "$0" "$@"`, so it looks for `node` beside the link, and the prefix has none. A `node` link in the prefix (or a launcher as on Windows) would fix it.
""", "5b2d0a9 passes (npm 2.15.11, 2.15.11, 3.8.6, 3.10.10), so this is \"(main only)\".")
add('no3', 'no-min-dispkeys', "An unknown key directly below `on.workflow_dispatch:` (`secrets:`, `branches:`, `outputs:`) or `on.workflow_run.paths` makes lci refuse the workflow; GitHub runs it on push (false red)", f"""
Minimal workflow (fixture `no-min-dispkeys`, one file for each key):

```yaml
on:
  push:
  workflow_dispatch:
    secrets: {{TOKEN: {{required: false}}}}      # also: branches: [main], outputs: {{o: {{value: x}}}}
  # run-paths.yml: workflow_run: {{workflows: [other], paths: ["src/**"]}}
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran=yes"
```

**Expected (GitHub):** the push runs all four files with success: {R}51416707298 (`secrets`), {R}51416707312 (`branches`), {R}51416707286 (`outputs`), {R}51416707283 (`workflow_run.paths`).

**Actual (lci):** exit 2, `config.workflow_invalid`: `on.workflow_dispatch: Unexpected value 'branches' (and 3 more invalid file(s))`. With other valid workflows in the repository they run, but the exit code is 1 (`no-onkeys`).

**Impact:** 1 of 458 collected projects has it (`secrets:` below `workflow_dispatch:`, copied from `workflow_call:`).

Limits, measured in `no-onkeys`: an unknown key below `workflow_call:` is refused by both. The unknown `type:` of an input is #1156. #158 (closed) fixed the same for the extra filter keys of other events.

**Likely cause:** `internal/act/schema/workflow_schema.json`: `workflow-dispatch-mapping` allows only `inputs`, and `workflow-run-mapping` has no `paths`.
""", "5b2d0a9 refuses the files too, so this is not \"(main only)\".")
add('no4', 'no-min-stepname', "(low) A step name that ends in an expression with an empty value: GitHub keeps the blank before it (`Setup Go `), lci cuts it; a step `run: ${{ x }}` with an empty value is named `run` on GitHub and `''` in lci", f"""
Minimal workflow (fixture `no-min-stepname`):

```yaml
on: push
jobs:
  names:
    runs-on: ubuntu-latest
    strategy: {{matrix: {{include: [{{k: a, e: ""}}]}}}}
    steps:
      - {{name: "Run ${{{{ matrix.e }}}}", run: echo ran}}
      - {{name: "Quoted ", run: echo quoted}}
      - {{name: " Lead ${{{{ matrix.k }}}} ", run: echo lead}}
      - run: "${{{{ matrix.e }}}}"
```

| step | GitHub ({R}51417884015) | lci |
|---|---|---|
| `Run ${{{{ matrix.e }}}}` (also skipped, and with `env.NONE`) | `Run ` | `Run` |
| `"Quoted "`, `" Lead ${{{{ matrix.k }}}} "` | `Quoted`, `Lead a` | the same |
| `run: ${{{{ matrix.e }}}}` without a name | `run` | `''` |

So GitHub trims the text of `name:` before it evaluates the expressions, not the result.

**Impact:** display only: `failures[].step_name` and tools that pair the steps with GitHub's jobs API by name. 4 of 458 collected projects have such a name in at least one leg (a matrix key with a typing error, or a leg without the key: `Setup Go ${{{{ matrix.go-version }}}}`), 1 has the `run:` case.

**Likely cause:** `internal/workflow/types.go:FormatStepName`: `strings.TrimRight(name, " \\t")` on the evaluated name (commit 89ab5cca). #204 and #776 (both closed) are the earlier name cases. The empty `run:` name returns `""` at the start of the same function.
""", "5b2d0a9 gives `Run ` as GitHub does (and does not trim `Quoted `), so the first case is \"(main only)\"; the `run:` case is not (5b2d0a9 shows the raw `Run ${{ matrix.e }}`).")
add('no5', 'no-min-envhome-b', "Hatch and Pipenv keep the project environment in HOME under the path of the project: after a dependency is removed, the next `lci run` still imports it, also with --isolate and --hosted (false green)", f"""
Minimal workflow (fixtures `no-min-envhome-a` and `no-min-envhome-b`: the same files, but `b` has no dependency on `iniconfig` although `src/app/__init__.py` has `import iniconfig`):

```yaml
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {{python-version: "3.12"}}
      - run: pip install ${{{{ matrix.tool }}}}
      - run: ${{{{ matrix.run }}}}
# hatch:  hatch run python -c "import app"
# pipenv: pipenv install && PYTHONPATH=src pipenv run python -c "import app"
# poetry: poetry install && poetry run python -c "import app"
```

**Expected (GitHub):** `a` passes ({R}51422171148). `b` fails in all three legs with `No module named 'iniconfig'` ({R}51422178090).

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
""", "5b2d0a9 passes too (`--isolate` on the same slot state), so this is not \"(main only)\".")
json.dump(I, open('/path/to/lci-difftest/findings/issues-no.json', 'w'), indent=1, ensure_ascii=False)
