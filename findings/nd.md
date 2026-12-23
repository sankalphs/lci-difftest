# ND: infrastructure, data and code-generation projects, lci main e0abca6

Linux only (Ubuntu 24.04 host, steps as root). Every expected value is measured on GitHub. Tools: `findings/nd_run.py` (one clone per mode; commit A twice, harmless commit B, commit C that must turn red, C again with `--no-cache`),
`findings/nd_ann.py` (annotations), `findings/nd_write.py` (writes this file, `issues-nd.json`, `nd_c<N>.md`). Modes: S shared, I `--isolate`, R shared with result reuse and kept caches, P `--isolate --parallel 3` with result reuse and kept caches.

## 1. (main only for the restore error) `--parallel`: legs that restore the same actions/cache path below HOME at the same time fail with "file exists"; GitHub is green

- Key nd1. OS: linux.
- Duplicate check: none found (dd.py "parallel+restore", "busy"; grep "file exists", "Text file busy", "writeRestored" in issues-*.json). #492 is the fix that brought it in.

Minimal workflow (fixture `nd-min-cachehome`, run with `--isolate --parallel 4`):

```yaml
name: parallel legs restore one cache below HOME
on: push
jobs:
  seed:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p ~/.nd-min/bin ~/.nd-min/lib
          cp "$(readlink -f "$(command -v python3)")" ~/.nd-min/bin/tool
          for i in $(seq 1500); do echo "$i" > ~/.nd-min/lib/$i.txt; done
      - uses: actions/cache/save@v4
        with: {path: ~/.nd-min, key: 'nd-min-${{ github.run_id }}'}
  use:
    needs: seed
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix: {leg: [1, 2, 3, 4]}
    steps:
      - uses: actions/cache/restore@v4
        with: {path: ~/.nd-min, key: 'nd-min-${{ github.run_id }}', fail-on-cache-miss: true}
      - run: |
          echo "DIFF::files=$(ls ~/.nd-min/lib | wc -l) $(cat ~/.nd-min/lib/*.txt | wc -l)"
          for i in 1 2 3 4 5; do ~/.nd-min/bin/tool --version > /dev/null; done
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51381632913 (`success`): all four legs print `files=1500 1500`.

**Actual (lci):** 2 to 4 of the 4 legs fail in the restore step, other legs in each run:

```
restore cache nd-min-<run id>: open ~/.nd-min/lib/372.txt: file exists
```

Red in 4 of 4 runs. The path is below HOME, which all legs share, also with `--isolate`. Tool folders and package caches (`~/.cache/...`, `~/.npm`, `~/.nd-tools`) in a matrix have this shape. In a Terraform project (`nd-tf`, a composite action that caches the tool folder, `--isolate --parallel 3 --actions-cache persist`) the same race also gave `Text file busy` (exit 126) when one leg ran the binary that another leg was replacing, and `save cache ...: EOF` in the post step.

**Likely cause:** `internal/shims/cache_archive.go:605` (`writeRestored`): it removes what is at the path and then opens it with `O_CREATE|O_EXCL` (line 624). When another leg makes the file between the two calls, the open fails and the restore fails. This came with 108c6bdd (the fix of #492). A temporary file in the same directory that is renamed over the target keeps #492 fixed, has no such window, and does not touch a binary that is running.

The documented limit on parallel legs is about writes to one work tree; HOME is shared by `--isolate` too. The default `--parallel` is 1, so only parallel runs are hit.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nd-min-cachehome   # pushes fx/nd-min-cachehome, runs lci, compares
# or by hand
git clone -q -b fx/nd-min-cachehome https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nd-min-cachehome
lci run --json --os-policy strict --no-cache --isolate --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), 4 of 4 runs red. 5b2d0a9: 3 of 3 runs green, so this is (main only).

## 2. setup-python: the `sqlite3` module of lci's cached CPython has other SQLite build options (32766 variables, no `DELETE ... LIMIT`, no `soundex`): SQL that passes on GitHub fails

- Key nd2. OS: linux.
- Duplicate check: none found (dd.py "sqlite"; grep in issues-*.json). #756 is the same class, closed for the `test` package only.

Minimal workflow (fixture `nd-min-sqlite`; the version in the name of the last step is wrong, GitHub passes it too):

```yaml
name: sqlite of setup-python
on: push
jobs:
  py:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {python: ['3.10', '3.12', '3.14']}}
    steps:
      - uses: actions/setup-python@v6
        with: {python-version: '${{ matrix.python }}'}
      - name: insert many rows in one statement
        shell: python
        run: |
          import sqlite3
          c = sqlite3.connect(":memory:")
          c.execute("create table t(a, b)")
          rows = [(i, str(i)) for i in range(20000)]
          print("DIFF::maxvar=%s" % c.execute("pragma compile_options").fetchall().count(("MAX_VARIABLE_NUMBER=250000",)))
          c.execute("insert into t values " + ",".join(["(?,?)"] * len(rows)), [v for r in rows for v in r])
          print("DIFF::rows=%d" % c.execute("select count(*) from t").fetchone())
      - name: delete with a limit
        if: ${{ !cancelled() }}
        shell: python
        run: |
          import sqlite3
          c = sqlite3.connect(":memory:")
          c.execute("create table t(a)"); c.executemany("insert into t values (?)", [(i,) for i in range(9)])
          c.execute("delete from t order by a limit 4")
          print("DIFF::left=%d" % c.execute("select count(*) from t").fetchone())
      - name: soundex
        if: ${{ !cancelled() }}
        shell: python
        run: |
          import sqlite3
          print("DIFF::soundex=%s" % sqlite3.connect(":memory:").execute("select soundex('robert')").fetchone())
      - name: SQLite 3.46 syntax (the runner has 3.45)
        if: ${{ !cancelled() }}
        shell: python
        run: |
          import sqlite3
          print("DIFF::new=%s" % sqlite3.connect(":memory:").execute("select json_pretty('[]'), 1_000").fetchall())
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51382760003 (`success`): `maxvar=1`, `rows=20000`, `left=5`, `soundex=R163` with 3.10, 3.12 and 3.14.

**Actual (lci):** with a python from lci's tool cache (3.10 and 3.14 on this host) three steps fail with exit code 1:

```
sqlite3.OperationalError: too many SQL variables
sqlite3.OperationalError: near "order": syntax error
sqlite3.OperationalError: no such function: soundex
```

Bulk inserts (an ORM or pandas `to_sql(method="multi")`) and migrations that are green on GitHub are red here.

`3.12` was the python of the host here (Ubuntu's own package, linked to the system SQLite), so these three steps pass. Only its last step fails, as SQLite 3.45 has no `json_pretty`: that is a version difference of the host, not this issue.

**Likely cause:** `internal/toolcache/python.go:181` (`uv python install`) installs python-build-standalone, which has its own SQLite. GitHub's build uses the `libsqlite3` of the image, with the options of Debian and Ubuntu (`MAX_VARIABLE_NUMBER=250000`, `ENABLE_UPDATE_DELETE_LIMIT`, `SOUNDEX`, and also `ENABLE_COLUMN_METADATA`, `ENABLE_SESSION`, `ENABLE_PREUPDATE_HOOK`, `ENABLE_UNLOCK_NOTIFY`, `SECURE_DELETE`). It is the same class as #756 (no `test` package in that build). If the build cannot be changed, a note in the setup-python log would show the reason.

Another difference of the same build, seen in `nd-pysql` (https://github.com/sankalphs/lci-difftest/actions/runs/51382751106): no `_gdbm`, so `dbm.open` writes another format (`dbm.whichdb`: `dbm.gnu` on GitHub, `dbm.ndbm` here).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nd-min-sqlite   # pushes fx/nd-min-sqlite, runs lci, compares
# or by hand
git clone -q -b fx/nd-min-sqlite https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nd-min-sqlite
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. setup-python: the job gets the pip bundled with that Python (23.0.1 for 3.10, 24.0 for 3.12), GitHub has the current pip: `pip install --group` fails in lci

- Key nd3. OS: linux.
- Duplicate check: none found (dd.py "pip+version", "ensurepip", "dependency groups"; grep in issues-*.json). findings/wy.md notes another pip version only as a side effect of `pip-version`.

Minimal workflow (fixture `nd-min-pipgroup`; `pyproject.toml` has `[dependency-groups]` with `test = ["pytest==8.3.3"]`):

```yaml
name: dependency groups with the pip of setup-python
on: push
jobs:
  py:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {python: ['3.10', '3.12', '3.14']}}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v6
        with: {python-version: '${{ matrix.python }}'}
      - run: python -c "import pip; v = tuple(int(x) for x in pip.__version__.split('.')[:2]); print(pip.__version__); print('DIFF::has_groups=%s' % (v >= (25, 1)))"
      - run: python -m pip list --format json | python -c "import json,sys; print('DIFF::pkgs=' + ','.join('%s-%s' % (p['name'], p['version'].split('.')[0]) for p in json.load(sys.stdin)))"
      - run: pip install --group test
      - if: ${{ !cancelled() }}
        run: python -m pytest -q
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51383262897 (`success`): pip is 26.3.1 with 3.10, 3.12 and 3.14.

**Actual (lci):** pip is 23.0.1 with 3.10, 24.0 with 3.12 and 26.1.2 with 3.14. The first two legs are red:

```
no such option: --group
##[error]Process completed with exit code 2.
```

`--group` needs pip 25.1.

**Likely cause:** `internal/shims/pyvenv.py:29`: the template venv is made with `venv.EnvBuilder(with_pip=True)`, so its pip is the wheel that `ensurepip` of that Python brings. ADR 0080 compares the result with a full venv, not with the python of the hosted runner. The template is made once per interpreter, so an upgrade of pip there (with the bundled one as fallback when there is no network) would cost one download per interpreter.

Workaround: `python -m pip install -U pip` as a step.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nd-min-pipgroup   # pushes fx/nd-min-pipgroup, runs lci, compares
# or by hand
git clone -q -b fx/nd-min-pipgroup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nd-min-pipgroup
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. setup-python venv: `poetry install` with `virtualenvs.create false` and `uv pip install --system` write into lci's shared tool-cache python, and the job cannot import the packages

- Key nd4. OS: linux.
- Duplicate check: none found (dd.py "poetry", "uv pip", "virtualenvs", "--system"; grep in issues-*.json). #181 is about setup-uv with `python-version`; #566 is about nested venvs on Windows.

Minimal workflow (fixture `nd-min-poetrysys`):

```yaml
name: poetry without a virtual environment
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    env: {POETRY_VIRTUALENVS_CREATE: "false"}      # or: poetry config virtualenvs.create false
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v6
        with: {python-version: '3.14'}
      - name: guard, stop when the base python is not one of a tool cache
        run: python -c "import sys; sys.exit('toolcache' not in sys.base_prefix)"
      - run: pip install -q poetry==2.2.1
      - run: poetry install
      - run: python -c "import iniconfig; print('DIFF::import=ok')"
      - run: python -m pytest -q
  uv-plain:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: {python-version: '3.14'}
      - uses: astral-sh/setup-uv@v6
        with: {enable-cache: false}
      - run: uv pip install --dry-run iniconfig
      - if: always()
        run: uv run --no-project python -c "import sys; print('DIFF::uvrun=%d.%d %s' % (*sys.version_info[:2], sys.prefix == '$pythonLocation'))"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51384524813. `test` is green: `import=ok`, pytest passes. `uv-plain` is red with exit code 2: `error: No virtual environment found; run `uv venv` to create an environment, or pass `--system` to install into a non-virtual environment`.

**Actual (lci):** both are the other way round.

1. `test` fails (false red). `poetry install` exits 0, then `ModuleNotFoundError: No module named 'iniconfig'`. Poetry installed into the base python of the job venv.
2. The packages stay in the python of the tool cache (`~/.cache/lci/toolcache/python/cpython-3.14.6-.../site-packages`), for all later jobs, runs and repositories. ADR 0076 says "`pip install` no longer changes the host or the tool cache"; for these tools it still does. The first run of this fixture printed `Downgrading iniconfig (2.3.1 -> 2.0.0)`: it found a package that another repository had installed. `uv pip sync --system` removes such packages again.
3. `uv-plain` passes (false green): uv takes the python on PATH as a virtual environment.

`uv pip install --system` and `UV_SYSTEM_PYTHON=1`, the usual ways to use uv without a venv in CI, act like poetry in 1 and 2 (`nd-min-uvsystem`, https://github.com/sankalphs/lci-difftest/actions/runs/51383925033: on GitHub the python that `--system` finds is the python of the job, in lci it is not). When setup-python picks a python of the host, they aim at that one. Ubuntu's refuses (`The interpreter at /usr is externally managed`); a host python without that marker would probably be changed (not tried).

**Likely cause:** `internal/shims/setup.go:1755` (`pythonVenv`): the job gets a venv, and these tools leave a venv for its base prefix by design. A copy of the tool-cache python per job (or a clone with hard links that are not written through) would act as on GitHub. A smaller step is to make the tool-cache python externally managed (an `EXTERNALLY-MANAGED` file), so that the shared python is not changed and the step fails with a reason.

Workaround: `LCI_PYTHON_VENV=0` in the step env makes the import work, but the packages still stay in the tool cache: a later job that does not install them then passes.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nd-min-poetrysys   # pushes fx/nd-min-poetrysys, runs lci, compares
# or by hand
git clone -q -b fx/nd-min-poetrysys https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nd-min-poetrysys
# the installed packages stay in lci's python cache; use another HOME to keep yours clean
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. (low) `~/.local/bin`, `~/.cargo/bin` and `~/.dotnet/tools` are on PATH on GitHub; lci uses only the PATH of the host, so a tool installed there is "command not found"

- Key nd5. OS: linux.
- Duplicate check: none found (dd.py "user+bin", "local/bin"; grep in issues-*.json).

Minimal workflow (fixture `nd-min-userbin`):

```yaml
name: tools in the user bin folder
on: push
jobs:
  user:
    runs-on: ubuntu-latest
    steps:
      - name: install as many install scripts do (-b ~/.local/bin)
        run: |
          mkdir -p ~/.local/bin
          printf '#!/bin/sh\necho "DIFF::tool=ran"\n' > ~/.local/bin/nd-lint
          chmod +x ~/.local/bin/nd-lint
      - run: nd-lint
      - if: always()
        run: |
          for d in .local/bin .cargo/bin .dotnet/tools; do case ":$PATH:" in *":$HOME/$d:"*) echo "DIFF::p_$(echo $d | tr -d ./)=yes";; *) echo "DIFF::p_$(echo $d | tr -d ./)=no";; esac; done
          rm -f ~/.local/bin/nd-lint
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51383794900 (`success`): `tool=ran`; the three folders are on PATH before anything is installed.

**Actual (lci):** exit code 127, `nd-lint: command not found`, when the shell that started lci does not have the folder on PATH. With `--hosted` it is the same.

Install scripts that write to `~/.local/bin` or `~/.cargo/bin` work in the next step on GitHub without a `GITHUB_PATH` line. On a developer machine it depends on the login shell: Ubuntu's `~/.profile` adds `~/.local/bin` only when the folder was there at login.

The README says that lci runs on "this machine, not hosted runners", so this may be by design. The three folders at the end of PATH would not hide a tool of the host; a note after a 127 would help too.

**Likely cause:** the step PATH is the PATH of the lci process (ADR 0032, process environment). No code adds the folders of the image.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all nd-min-userbin   # pushes fx/nd-min-userbin, runs lci, compares
# or by hand
git clone -q -b fx/nd-min-userbin https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nd-min-userbin
lci run --json --os-policy strict --no-cache
```

Note: the harness sets another HOME, so a `~/.local/bin` of your real HOME on PATH does not count there. By hand, first check that `$HOME/.local/bin` is not on PATH. The fixture removes the one file that it makes.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Comments for open issues

- #966: `nd_c966.md` (false green without a cache in the job).
- #909: `nd_c909.md` (more word forms).

## Fixture runs

| fixture | GitHub run | linux |
|---|---|---|
| nd-tf | https://github.com/sankalphs/lci-difftest/actions/runs/51377113783 | I: MATCH. S, R: files left in the one work tree (by design). P: nd1 |
| nd-ansible | https://github.com/sankalphs/lci-difftest/actions/runs/51378029623 | I, P: only exit 2 for 4 (this host has no `ssh`, gap). S, R: left `target/` files (by design) |
| nd-cfnk8s | https://github.com/sankalphs/lci-difftest/actions/runs/51378357701 | S, I, R, P: MATCH |
| nd-data | https://github.com/sankalphs/lci-difftest/actions/runs/51378626236 | I, P: MATCH. S, R: left database files (by design); a `git diff` hash (index line has 8 digits in a big clone) |
| nd-ml | https://github.com/sankalphs/lci-difftest/actions/runs/51379683571 | I, P: MATCH. S, R: the pipeline finds its outputs of the last run and skips (by design) |
| nd-gen | https://github.com/sankalphs/lci-difftest/actions/runs/51380664299 | S, I, R, P: MATCH |
| nd-i18n | https://github.com/sankalphs/lci-difftest/actions/runs/51380988663 | S, I, R, P: MATCH |
| nd-envs | https://github.com/sankalphs/lci-difftest/actions/runs/51381201218 | I, P: MATCH, apart from the extra rows of the two callers (harness). S, R: tofu state left in the one work tree (by design) |
| nd-sys | https://github.com/sankalphs/lci-difftest/actions/runs/51381273507 | I, P: pid in a step name; root can write a 0444 file (gap: steps run as root here); after commit C `make` passes in a reused slot (comment for #966). S, R: left files (by design) |
| nd-pysql | https://github.com/sankalphs/lci-difftest/actions/runs/51382751106 | nd2; no libpython in LD_LIBRARY_PATH (documented); 3.12 is the host's Ubuntu python (gap) |
| nd-min-cachehome | https://github.com/sankalphs/lci-difftest/actions/runs/51381632913 | nd1 |
| nd-min-slotedit | https://github.com/sankalphs/lci-difftest/actions/runs/51381647173 | single run MATCH; second commit in a reused slot: comment for #966 |
| nd-min-tcforms | https://github.com/sankalphs/lci-difftest/actions/runs/51381660889 | `--no-cache` MATCH; reuse: comment for #909 |
| nd-min-sqlite | https://github.com/sankalphs/lci-difftest/actions/runs/51382760003 | nd2 |
| nd-min-pipgroup | https://github.com/sankalphs/lci-difftest/actions/runs/51383262897 | nd3 |
| nd-min-userbin | https://github.com/sankalphs/lci-difftest/actions/runs/51383794900 | nd5 |
| nd-min-uvsystem | https://github.com/sankalphs/lci-difftest/actions/runs/51383925033 | nd4 |
| nd-min-poetrysys | https://github.com/sankalphs/lci-difftest/actions/runs/51384524813 | nd4 |

## Break after a green run

In four projects every job has a planted bug, so commit C of `nd_run.py` says little there. `nd_green.py` first takes out the steps that fail (local commits, until the run is green), runs the green commit twice with result reuse, then breaks a step that passed. Every break turned the run red, the same as with `--no-cache`.

| fixture | mode | green | green again (reused jobs) | break | break `--no-cache` |
|---|---|---|---|---|---|
| nd-cfnk8s | R, P | 0 | 0 (4 legs) | 1 | 1 |
| nd-gen | R | 0 | 0 (none) | 1 | 1 |
| nd-gen | P | 0 | 0 (all 5) | 1 | 1 |
| nd-i18n | R, P | 0 | 0 (all 6) | 1 | 1 |
| nd-ml | R | 0 | 0 (2 jobs) | 1 | 1 |
| nd-ml | P | 0 | 0 (2 jobs) | 1 | 1 |

In the other projects commit C turns a job red that was green before: nd-tf (net, plan dev and prod), nd-envs (plan network of dev, and of prod with `--isolate`), nd-ansible (converge web), nd-data (migrate up and plain, with `--isolate`; in S and R `plain` is red from the second run on and `migrate up` stays green, as the database files of the last run are still there, by design). In nd-sys commit C (hand-edited generated file) turns `make` red in S and R, but it stays green with `--isolate`, also without caches: that is the comment for #966.

One repeat of nd-gen P at the same clone path failed at checkout with "bad object HEAD". That is #1030 (known); the result above is from a new path.

## Matched

- Annotations of nine projects, not `nd-pysql` (`nd_ann.py`), also problem matchers and `::error title=`.
- Dynamic matrix from a plan job, plan artifact to an apply job, job summaries, `continue-on-error` with a later gate, tool exit codes (terraform and tofu `-detailed-exitcode`, ansible, cfn-lint bit codes, kubeconform, opa, hadolint, sqlfluff, dbt, buf, papermill), a reusable workflow per environment that calls a matrix, a composite action for tool setup with a cache.
- "Generated files are up to date" checks for protobuf, OpenAPI, JSON Schema, GraphQL and message catalogs: the same hashes.
- CI detection, color, terminal size and encoding of the tools; pip-installed and npx tools; caches in HOME and XDG folders; sockets, locks, long paths, symlinks, WAL files.
- `lci run --failed` twice after a red run of `nd-tf` with `--isolate`: the same result as GitHub's full run.
- Result reuse: see the table in "Break after a green run".

## Ruled out, not reported

- Files that stay between jobs and runs in the shared mode (terraform and tofu state, database files, `target/`): one working tree by design (ADR 0040, README).
- `git diff` prints a longer index line in the shared mode: the clone of the harness repository has many objects, so git uses 8 digits.
- A program that embeds Python fails with exit code 127 (no libpython in `LD_LIBRARY_PATH`): documented in ADR 0086.
- `pip install --user` is refused in the venv: documented in ADR 0076.
- `terraform test | tee` without pipefail hides the failure on both sides.
- nd-envs has no stacks when the branch has an upstream with the same commit: my script, `github.event.before` is then the commit itself.

- `git fsck` in a reused slot: "invalid reflog entry": known, #1037.

## Gaps of this host, not verified

- The proxy refuses registry.terraform.io, checkpoint-api.hashicorp.com, get.helm.sh, www.python.org and releases.astral.sh: no provider downloads and no Helm charts.
- No `ssh`: an unreachable Ansible host gives exit code 2, not 4. Steps run as root: writing to a read-only file passes.
- setup-python `3.12` takes the Ubuntu package of this host, so nd2 could not be seen with 3.12.
- Windows and WSL were not run.

## Filing (orchestrator)
- nd1-nd5 are #1099-#1103; comments on #966 and #909. All repeated. nd1: 5b2d0a9 is not always green (3 of 11 runs red with "Text file busy", torn reads); only the "file exists" error of the restore is main only.
