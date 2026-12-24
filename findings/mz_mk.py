"""Writes findings/issues-mz.json and findings/mz_c<issue>.md (texts of child MZ). Run from the repo root."""
import json
G = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def clone(fx):
    return ('git clone -q --single-branch -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r\n'
            'git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s\n' % (fx, fx))


issues = []
issues.append(dict(key='mz1', fx='mz-min-nodetest', label='bug',
title='lci started by a Node test (`node --test`, `npm test`) gives `NODE_TEST_CONTEXT` to the steps: each `node --test` of the workflow skips all its test files and exits 0 (false green, also with --isolate and --hosted, and from the leg cache later)',
body='''Minimal workflow (fixture `mz-min-nodetest`; `test/sum.test.mjs` has a test that fails):

```yaml
name: mz-min-nodetest
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: node --test test/*.test.mjs      # planted bug: a test fails
      - if: always()
        run: echo "DIFF::context=${NODE_TEST_CONTEXT:-none}"
```

`ci/workflows.test.mjs` is a test of the project that starts lci: `spawnSync('lci', ['run', '--json', ...])`, then `assert.strictEqual(r.status, 0)`.

**Expected (GitHub):** %s51519070867: `test` fails with exit code 1, `DIFF::context=none`. lci started from the shell gives the same.

**Actual (lci):**

| started with | `test` |
|---|---|
| shell, `--isolate` | failure, as on GitHub |
| `node --test ci/workflows.test.mjs`, `--isolate` | **success**, lci exits 0 |
| the same with `--isolate=false` or `--hosted` | **success** |
| the same with the leg cache on, then `lci run --json --isolate` from the shell | **success** (`cached`) |

`node --test` sets `NODE_TEST_CONTEXT=child-v8` for each test file that it starts. lci passes it to the steps. A `node --test` that finds this variable takes itself for a recursive call, runs no test file and exits 0. So the step is green without one test, `warnings` and `gaps` are empty, and the pass goes into the leg cache, where a run from the shell finds it.

Same kind as #1092 (npm), #1126 (make) and #1125 (cargo). The effect is stronger here: no test runs at all. The general rule on the host environment is ADR 0032.

**Likely cause:** `internal/runner/step.go:processEnv` starts from the environment of the lci process. lci could drop `NODE_TEST_CONTEXT` from it; a runner never has it.

**Repro**

```sh
%slci run --json --no-cache --isolate; echo "exit $?"       # exit 1, as on GitHub
npm test; echo "exit $?"                                 # lci exit 0
LCI_ARGS=--isolate npm test                              # the same, and the pass is stored
lci run --json --isolate; echo "exit $?"                 # exit 0 from the cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Node 22. 5b2d0a9 behaves the same, so this is not "(main only)".
''' % (G, clone('mz-min-nodetest'))))

issues.append(dict(key='mz2', fx='mz-min-ctrlc', label='bug',
title='(main only for Ctrl-C) (Linux) Ctrl-C under nox, tox, poe or a Python script with `subprocess.run`: the parent kills lci after a fraction of a second, and the running step goes on to its end: a deploy finishes after the user stopped it',
body='''Minimal workflow (fixture `mz-min-ctrlc`; `deploy.py` writes `part N` to `deploy.log` each second, 25 times):

```yaml
name: mz-min-ctrlc
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: git config --global user.name release-bot
      - run: python3 deploy.py
      - run: echo "DIFF::parts=$(grep -c part deploy.log)"
```

`ci.py` of the project is `subprocess.run(["lci", "run", "--json", "--no-cache"])`.

**Expected:** the workflow itself is green on GitHub (%s51520545749, `DIFF::parts=25`). A cancelled run stops its step there: SIGINT, 7.5 s, SIGTERM, 2.5 s, kill (ADR 0140 and 0163). lci does the same when the user presses Ctrl-C in a plain shell.

**Actual,** Ctrl-C 4 s after the start, in a terminal:

| lci started with | parts when the command ended | parts 24 s later | `user.name` in `~/.gitconfig` |
|---|---|---|---|
| shell | 14 | 14 | restored |
| `python3 ci.py` (`subprocess.run`) | 6 | **25** | **`release-bot`** |
| `nox -s ci` | 6 | **25** | **`release-bot`** |
| `subprocess.run([...], timeout=4)`, no Ctrl-C | 4 | **25** | **`release-bot`** |

With `--isolate` and `--hosted`, `deploy.py` also still runs 12 s after the Ctrl-C (`python3 -c` with `subprocess.run`).

After a Ctrl-C, Python's `subprocess.run` waits 0.25 s for the child and then sends SIGKILL. nox, tox and poe have a similar rule: in a second test with a shell loop as the step, the parent was gone after 0.6 s (tox), 0.9 s (nox) and 1.7 s (poe), lci too, and the step lived on. lci needs up to 10 s to stop a step, so it never gets there. The terminal shows the prompt again, and nothing says that the deploy goes on.

#1094 (background servers live on), #1076 (`~/.gitconfig`) and #1063 (containers) name SIGKILL as a cause. This is another effect, the running step itself, and it needs no `kill -9` by the user, only Ctrl-C under a usual launcher.

**Main only:** 5b2d0a9 kills the step at once at a Ctrl-C, so it stops with `ci.py` and `nox` too (4 parts, and 4 later); `user.name` stays wrong there as well. The row with `timeout=4` is the same in 5b2d0a9. The likely change is the grace time of ADR 0140.

**Likely cause:** `internal/executor/spawn_unix.go:spawnMain`: the step helper does not notice the death of lci. It could ask the kernel for a signal (`PR_SET_PDEATHSIG`) or watch a pipe that lci holds open, and then stop its process group itself, first with SIGINT, then SIGTERM, then SIGKILL.

**Repro** (sets `user.name` in `~/.gitconfig`: use a HOME for the test, or set it back)

```sh
%s(sleep 4; printf '\\003'; sleep 2) | script -qec 'python3 ci.py' /dev/null > /dev/null    # or start it by hand and press Ctrl-C after 4 seconds
grep -c part deploy.log            # about 6
sleep 25; grep -c part deploy.log  # 25
git config --global user.name      # release-bot
rm deploy.log
python3 -c 'import subprocess; subprocess.run(["lci", "run", "--no-cache"], timeout=4)'
grep -c part deploy.log; sleep 25; grep -c part deploy.log    # about 4, then 25
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Python 3.13, nox and tox 4 from PyPI (December 2026). `make`, `just`, `task`, `npm`, `pnpm`, `yarn`, `bun`, `go run`, `gradle`, `mvn`, `uv run`, `poetry run`, `hatch run`, `invoke` and `pre-commit` are right: lci ends its work there, for some of them after the prompt is back.
''' % (G, clone('mz-min-ctrlc'))))

issues.append(dict(key='mz3', fx='mz-min-ctrlz', label='bug',
title='(low, Linux) Ctrl-Z and later `fg`: the time that lci was stopped counts for `timeout-minutes`, although the step ran on and passed: "timed out after 1 minutes" (false red)',
body='''Minimal workflow (fixture `mz-min-ctrlz`):

```yaml
name: mz-min-ctrlz
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: sleep 4; echo "DIFF::test=passed"
        timeout-minutes: 1
      - run: echo "DIFF::next=yes"
```

**Expected (GitHub):** %s51521959125: green, the step takes 4 seconds.

**Actual (lci):** SIGTSTP (Ctrl-Z) after 2 s, SIGCONT (`fg`) after 65 s: exit 1, `the step timed out after 1 minutes (timeout-minutes)`, `reason: failure:timeout`. The log of the step shows that it was done long before:

```
done
##[error]The action 'Run sleep 4; echo done' has timed out after 1 minutes.
```

(This log is from a local test with `echo done` and SIGSTOP.) 4 of 4 runs: three on main, one with 5b2d0a9.

Ctrl-Z stops only lci: each step has a session of its own, so it runs on and ends. When lci continues, the timer is over and the end of the step is there too; lci takes the timer. A user who stops lci to look at something in the same shell gets a red run. Not tested: `timeout-minutes` of the job.

**Likely cause:** `internal/runner/control.go` (`context.WithTimeoutCause`) and the wait in `internal/executor`: when both events are there, the end of the step should win. As an alternative lci could catch SIGTSTP, stop the process groups of the steps, and add the pause to the limits.

**Repro**

```sh
%slci run --json --no-cache > out.json & sleep 2; kill -TSTP $!; sleep 63; kill -CONT $!; wait $!; echo "exit $?"    # exit 1
lci run --json --no-cache > out.json; echo "exit $?"    # exit 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".
''' % (G, clone('mz-min-ctrlz'))))

for i in issues:
    assert len(i['title']) <= 256, (i['key'], len(i['title']))
    i['body'] += '\nFound by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.\n'
json.dump(issues, open('findings/issues-mz.json', 'w'), indent=1, ensure_ascii=False)
V = '\nlci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same.\n'
C = {}
C[1092] = '''**Also from a husky hook** (named "not tested" above), and with yarn and bun.

husky 9 runs each hook with `PATH="node_modules/.bin:$PATH"` (`husky/husky`, the script behind `.husky/_/h`). The entry is relative, so in a step it means `node_modules/.bin` of the current folder of the step. A `.husky/pre-push` with `lci run` is the usual way to run checks before a push in a JavaScript project.

Fixture `mz-min-husky`: job `lint` runs `npm ci` and then `json5 a.json5` (planted bug: no `npx`).

| started with | `lint` |
|---|---|
| GitHub (%s51519278968) | failure, 127 (`json5: command not found`) |
| shell, `lci run --isolate` | failure |
| `git push` with `.husky/pre-push`: `lci run --json --no-cache --isolate` | **success** |

`warnings` and `gaps` are empty. The filter that this issue proposes (absolute `.../node_modules/.bin`) has to drop the relative entry too.

```sh
%snpm ci
git init -q --bare ../origin.git && git remote set-url --push origin "$PWD/../origin.git"
lci run --json --no-cache --isolate; echo "exit $?"    # exit 1
git push origin HEAD; echo "exit $?"                  # ok: true, the push goes out
```

`yarn run` (1.22), `yarn run` (4.9, Plug'n'Play) and `bun run` (1.4) give the same false pass for a tool of the project without `npx`; yarn 4 puts wrappers of these tools into a temp folder on PATH, not into `node_modules/.bin`, and also sets `NODE_OPTIONS`. These three were tested with local projects without a GitHub run of their own.
''' % (G, clone('mz-min-husky')) + V
C[1137] = '''**Two more tools that work in, and change, the active environment of the user: `uv pip install` and `pipenv`.** Fixture `mz-min-venv`, lci started from a shell with an active venv that has `six` and `idna 3.10`:

| job | GitHub (%s51519101471) | lci, no venv | lci, active venv |
|---|---|---|---|
| `uv`: setup-uv, `uv pip install -q idna==3.9` (planted bug: no `uv venv`, no `--system`) | failure, exit 2 | failure | **success** |
| `pipenv`: setup-python 3.12, `pipenv install`, `pipenv run python -c "import six"` (planted bug: `six` is not in the Pipfile) | failure, exit 1 | failure | **success** |

Tested with `--isolate`; job `uv` also with `--hosted`. After the run the venv of the user has `idna 3.9`: the step installed the package there. `warnings` is empty. Job `uv` has no setup-python, so a fix only in the setup-python shim does not reach it.

`uv run lci run` and `poetry run lci run` set `VIRTUAL_ENV` and PATH in the same way, and so do `pdm run`, `poe` and conda: with these, a job without setup-python finds modules and tools of the environment of the user (`python3 -c "import x"`), checked with a local project.

```sh
%spython3 -m venv ../uservenv && . ../uservenv/bin/activate && pip install -q six idna==3.10
lci run --json --no-cache --isolate      # uv: success, pipenv: success
pip list | grep idna                     # idna 3.9
deactivate
lci run --json --no-cache --isolate      # uv: failure, pipenv: failure
```

(Job `tool` of the fixture depends on whether the machine has its own `pytest`; do not count it.)
''' % (G, clone('mz-min-venv')) + '\nlci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same for job `uv`; `pipenv` was not run with it.\n'
C[1358] = '''**More launchers that hand the ignored `.env` of the user to the steps:** `just` with `set dotenv-load`, Task with `dotenv: ['.env']`, `uv run --env-file .env`, and honcho (a foreman clone). Fixture `mz-min-dotenv`: the job runs `test -n "$API_KEY"`, and `API_KEY` is only in `.env`.

| started with | job `key` |
|---|---|
| GitHub (%s51521669072) | failure |
| shell, `lci run --isolate` | failure |
| `just ci`, `task ci`, `uv run --env-file .env lci run ...`, `honcho start` | **success** |
| `uv run --env-file .env lci run --hosted` | **success** |
| `bun run ci` | failure (bun does not give `.env` to the script) |

`warnings` and `gaps` are empty. `just` and Task are usual homes for a `ci` target. These programs leave no marker variable of their own that lci could look at (honcho sets `HONCHO_PROCESS_NAME`), so a list of launchers does not help here. A warning could: the value of a variable of the lci process is the same as in an ignored `.env` file of the repository, and the workflow does not set it.

```sh
%secho API_KEY=dummy > .env
lci run --json --no-cache --isolate      # failure
just ci                                  # success; the same with: task ci
uv run --no-project --env-file .env lci run --json --no-cache --isolate      # success
```
''' % (G, clone('mz-min-dotenv')) + '\nlci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same with `just`; the others were not run with it.\n'
C[1098] = '''Seven more exported variables, each measured alone with `--isolate` (fixture `mz-min-exports`, one job per variable):

| exported by the user | job | GitHub (%s51519096648) | lci |
|---|---|---|---|
| `PYTHONBREAKPOINT=0` | a left `breakpoint()` | failure | **success** |
| `LD_LIBRARY_PATH=/opt/x/lib:` (the usual `export LD_LIBRARY_PATH=/opt/x/lib:$LD_LIBRARY_PATH` with nothing in it before: the empty part is the current folder) | a program without an rpath, `cannot open shared object file` | failure, 127 | **success** |
| `SOURCE_DATE_EPOCH=315532800` (`nix develop` and `nix-shell` set it) | two builds must be equal, `__TIME__` is in the program | failure | **success** |
| `NODE_PATH=<global modules>` | `require("dayjs")` without an install | failure | **success** |
| `RUST_TEST_THREADS=1` | two tests write one file | failure, 101 | **success** |
| `CARGO_TARGET_DIR=<one folder>` | `cargo build && ./target/debug/rs` | success | **failure** |
| `MAKEFLAGS=-j8` | a Makefile without one dependency | success | **failure** |

The five false greens were also set together with `--hosted`: exit 0, all seven jobs green. `warnings` and `gaps` are empty.

```sh
%slci run --json --no-cache --isolate; echo "exit $?"      # exit 1: five jobs fail, as on GitHub
npm install --prefix ../gl dayjs
PYTHONBREAKPOINT=0 LD_LIBRARY_PATH=/opt/x/lib: SOURCE_DATE_EPOCH=315532800 NODE_PATH=$PWD/../gl/node_modules RUST_TEST_THREADS=1 lci run --json --no-cache --hosted; echo "exit $?"      # exit 0
CARGO_TARGET_DIR=$PWD/../ct MAKEFLAGS=-j8 lci run --json --no-cache --isolate      # target and make fail too
```
''' % (G, clone('mz-min-exports')) + '\nlci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same with the five false greens; the two false reds were not run with it.\n'
C[1141] = '''**The other direction, without any setting of the user: no `LANG` at all.** cron, systemd units, `env -i` and most containers (`docker exec`, dev containers, sandboxes of agents) have no locale variable. GitHub always has `LANG=C.UTF-8`. Then programs in the steps work in ASCII, and correct code fails (fixture `mz-min-nolang`):

| job | GitHub (%s51519083587) | lci with `LANG=C.UTF-8` | lci without `LANG` |
|---|---|---|---|
| `bash`: `title='naïve fix'; [ "${#title}" -le 9 ]` | success, `len=9` | success | **failure** (bytes, not characters) |
| `ruby`: `File.read("lib/hello.txt").match?(/Zürich/)` | success | success | **failure** |
| `java`: output `Café Zürich` compared with a file | success | success | **failure** |

The same with `--isolate`, `--hosted` and in the default mode, no warning. This part has a cheap fix without a question of taste: when none of `LC_ALL`, `LC_CTYPE` and `LANG` is set, set `LANG=C.UTF-8` for the steps, as the runner does.

```sh
%sLANG=C.UTF-8 lci run --json --no-cache --isolate; echo "exit $?"                         # exit 0
env -u LANG -u LC_ALL -u LC_CTYPE lci run --json --no-cache --hosted; echo "exit $?"      # exit 1
```
''' % (G, clone('mz-min-nolang')) + V
C[1357] = '''**One more variable: `GIT_EDITOR`.** Claude Code exports `GIT_EDITOR=true` to its commands, and git itself sets `GIT_EDITOR=:` for the `pre-commit` hook of `git commit -m`. A step that would open an editor then passes. Fixture `mz-min-giteditor`: `git commit -q --amend` without `--no-edit` (planted bug).

| started with | job `amend` |
|---|---|
| GitHub (%s51521242035) | failure: `Terminal is dumb, but EDITOR unset` |
| shell, `lci run --isolate` | failure |
| `GIT_EDITOR=true`, `--isolate` and `--hosted` | **success** |
| `git commit -m x` with `lci run --isolate` in `.git/hooks/pre-commit` | **success** |

It is not a marker of an agent, so a filter by the names in this issue does not catch it. A runner never has it.

```sh
%slci run --json --no-cache --isolate; echo "exit $?"                       # exit 1
GIT_EDITOR=true lci run --json --no-cache --hosted; echo "exit $?"        # exit 0
printf '#!/bin/sh\\nlci run --json --no-cache --isolate\\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
echo 1 > n.txt && git add n.txt && git commit -m "add n"                   # ok: true, the commit is made
```
''' % (G, clone('mz-min-giteditor')) + V.replace('behaves the same', 'behaves the same with `GIT_EDITOR=true`; the hook was not run with it')
C[1073] = '''**The same endless start with `pre-commit` hooks that a user writes by hand, when a step commits.** Workflows that format the code and commit the result are common. In the default mode the step runs in the repository of the user, so its `git commit` runs `.git/hooks/pre-commit`, which starts lci again, and so on. A fix in the hook of `lci hook install` alone does not reach this; a check of `LCI_RUN_ID` in `lci run` itself would.

Fixture `mz-min-giteditor` (job `amend` has `git commit -q --amend`; on GitHub no hook runs: %s51521242035). The hook below stops at depth 3; without its second line it does not end:

```sh
%scat > .git/hooks/pre-commit <<'E'
#!/bin/sh
echo "depth ${MZ_DEPTH:-0}" >> .git/depth.txt
[ "${MZ_DEPTH:-0}" -lt 3 ] || exit 0
export MZ_DEPTH=$(( ${MZ_DEPTH:-0} + 1 ))
lci run --json --no-cache > /dev/null
E
chmod +x .git/hooks/pre-commit
echo 1 > n.txt && git add n.txt && git commit -m "add n"
cat .git/depth.txt                  # depth 0, 1, 2, 3
```

With `--isolate` in the hook only `depth 0` is there, as the workspace of the leg has no hooks. But when the hook folder is set on the command line (`git -c core.hooksPath=<folder> commit`), git passes that in `GIT_CONFIG_PARAMETERS`, lci gives it to the steps, and the start is endless with `--isolate` too. That form was seen only with a local test: several hundred processes in 90 seconds.
''' % (G, clone('mz-min-giteditor')) + '\nlci main e0abca6, Linux (Ubuntu 24.04). Not run with 5b2d0a9.\n'
for n, t in C.items():
    open('findings/mz_c%d.md' % n, 'w').write(t)
