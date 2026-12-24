# LU: test and data tools that keep state between runs or write what they expect (Linux)

lci main e0abca6, Ubuntu 24.04. Every repro block was run as written in a new clone and a new home folder with e0abca6, 5b2d0a9 and the branch of the open pull request (batch 13, 8d724e65): all three behave the same, so nothing is "(main only)". The table of `lu-state` was run with e0abca6 only.

State in the home folder or in `/tmp` reaches every mode. State in the repository folder reaches only the default mode. lci has no list of such folders: `leftFilesWarning` compares the ignored files before and after a red run, and `homefiles.go` guards three home files.

## Tool and scenario

F = failure, S = success, - = not run. "dev state" = the user worked with the tool before. Wrong results are bold.

| tool | where the state is | GitHub | clean clone, empty home, `--isolate` | dev state, default | dev state, `--isolate` | dev state, `--hosted` | goes to |
|---|---|---|---|---|---|---|---|
| Airflow (`db reset`, `Variable.get`) | `~/airflow` | F | F | **S, data lost** | **S, data lost** | **S, data lost** | lu1 |
| dbt with DuckDB | `~/.dbt/profiles.yml` | F | F | **S, table replaced** | **S, table replaced** | **S** | lu2 |
| psql | `~/.pgpass` | F | F | - | **S** | **S** | lu2 |
| nbconvert, nbmake, papermill: kernel, start-up file | `~/.local/share/jupyter`, `~/.ipython` | F | F | **S** | **S** | **S** | lu3 |
| nbconvert: `allow_errors` | `~/.jupyter` | F | F | **S** | **S** | **S** | lu3 |
| matplotlib, new font | `~/.cache/matplotlib` | S | S | **F** | **F** | **F** | lu4 |
| matplotlib, rcParams | `~/.config/matplotlib/matplotlibrc` | F | F | **S** | **S** | **S** | comment #1273 |
| rspec `--tag ~slow` | `~/.rspec` | F | F | **S** | **S** | **S** | comment #1273 |
| nltk data | `~/nltk_data` | F | F | **S** | **S** | **S** | comment #1273 |
| PIT history | `/tmp/*_pitest_history.bin` | F | F | - | **S** | **S** | comment #1436 |
| JMH, two legs, `--parallel 2` | `/tmp/jmh.lock` | S | **F** | - | **F** | S | comment #1436 |
| DVC run cache | global `cache.dir` | F | F | - | **S** | **S** | comment #1122 |
| `go test -fuzz` corpus | `$GOCACHE/fuzz` | S | S | - | **F** | **F** | comment #1122 |
| jest and eslint cache with `reuse: [npm-ci]` | `node_modules/.cache` | F | F | - | **S** (2nd run) | - | comment #1267 |
| JaCoCo, gcov gates | `target/jacoco.exec`, `*.gcda` | F | F | **S** (1st run) | F | - | comment #1230 |
| mutmut, StrykerJS, coverage `-a`, nyc `--no-clean`, jest cache, DVC, alembic with SQLite | repository folder | F | F | **S** (2nd run) | F | - | comment #1230 |
| pytest-benchmark `--benchmark-compare-fail` | `.benchmarks/` | F (no base) | F | F, other reason (regression) | F | - | - |
| actions/cache of a home path | whole folder of the user is saved | S | S | - | S, 239 MB in `.git/lci` | - | comment #1470 |

## Matches

- `lu-snap` (https://github.com/sankalphs/lci-difftest/actions/runs/51589533518), first run in a clean clone: jest and vitest with known, missing, obsolete and inline snapshots, jest with an empty `CI`, `--shard=1/2`, syrupy, pytest-regressions, inline-snapshot, approvaltests, hypothesis (same falsifying example, as the CI profile has a fixed seed and no database), pytest-split, Go golden files with `-update`, jqwik with its database file, `git diff --exit-code` after them. `CI` and `GITHUB_ACTIONS` are `true` on both sides. The only differences are files of other jobs in `git status` (one work tree, design).
- The second run in that clone, also with `--isolate`: pytest-regressions and the Go golden test pass, as the first run wrote their files and lci copies uncommitted files (ADR 0121, #1229). `lci status` says `guard.dirty_tree`, so nothing wrong can be posted.
- `lu-rust` (https://github.com/sankalphs/lci-difftest/actions/runs/51590860098): insta with known, missing and changed snapshots, `INSTA_UPDATE=new` and `always`, proptest: MATCH. The second run was not made.
- `lu-state-b` with `--isolate` after a run of `lu-state-a` in the same slots: all eight jobs as on GitHub.
- `HYPOTHESIS_STORAGE_DIRECTORY`, `.hypothesis` and `--lf`, `--ff`, `--sw`, `--nf`, ctest `--rerun-failed`, Testcontainers `.withReuse()`, the Gradle build cache: done before (mk, mi, mc, nw), not repeated.

## Known and not reported

- `go test` result cache (#1122), linter caches and settings (#1271, #1273), sqlite files and `.coverage` in the shared tree (#1230), containers that stay (#1060).

## Not tested

Verify and ApprovalTests in .NET, cargo-mutants, cargo-fuzz, Atheris, criterion, benchstat, size-limit, bundlesize, great_expectations, R testthat (no R here), Playwright screenshots, QuickCheck, fast-check, rspec `--only-failures`, jest `--onlyFailures`, Gradle and Maven rerun files, vitest results cache, dbt `partial_parse.msgpack`, pandas against polars versions, prisma (done in mi). asv and Prefect were tried and gave no usable fixture (`lu-home2` job `asv`, `lu-min-prefecthome`).

## Fixtures and runs

| fixture | GitHub | use |
|---|---|---|
| `lu-min-nbhome` | https://github.com/sankalphs/lci-difftest/actions/runs/51592369208 (failure) | lu3 |
| `lu-nb` | https://github.com/sankalphs/lci-difftest/actions/runs/51584435951 (failure) | lu3, three tools |
| `lu-min-dbthome` | https://github.com/sankalphs/lci-difftest/actions/runs/51586045892 (failure) | lu2 |
| `lu-min-pgpass` | https://github.com/sankalphs/lci-difftest/actions/runs/51589286301 (failure) | lu2 |
| `lu-min-airflowhome` | https://github.com/sankalphs/lci-difftest/actions/runs/51590070026 (failure) | lu1 |
| `lu-min-fontcache` | https://github.com/sankalphs/lci-difftest/actions/runs/51588318952 (success) | lu4 |
| `lu-min-testhome` | https://github.com/sankalphs/lci-difftest/actions/runs/51588325506 (failure) | comment #1273 |
| `lu-min-pithistory-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51586052516 (success) | comment #1436 |
| `lu-min-pithistory-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51586057273 (failure) | comment #1436 |
| `lu-min-jmhlock` | https://github.com/sankalphs/lci-difftest/actions/runs/51588795909 (success) | comment #1436 |
| `lu-min-dvcrun-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51586469806 (success) | comment #1122 |
| `lu-min-dvcrun-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51586476326 (failure) | comment #1122 |
| `lu-min-gofuzz-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51587058670 (success) | comment #1122 |
| `lu-min-gofuzz-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51587065674 (success) | comment #1122 |
| `lu-min-nmcache-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51589291628 (success) | comment #1267 |
| `lu-min-nmcache-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51589298083 (failure) | comment #1267 |
| `lu-min-covgate-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51591095044 (success) | comment #1230 |
| `lu-min-covgate-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51591103128 (failure) | comment #1230 |
| `lu-state-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51587916292 (failure) | comment #1230 |
| `lu-state-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51587922147 (failure) | comment #1230 |
| `lu-min-bigcache` | https://github.com/sankalphs/lci-difftest/actions/runs/51590569001 (success) | comment #1470 |
| `lu-snap` | https://github.com/sankalphs/lci-difftest/actions/runs/51589533518 (failure) | match |
| `lu-rust` | https://github.com/sankalphs/lci-difftest/actions/runs/51590860098 (failure) | match |
| `lu-testconf` | https://github.com/sankalphs/lci-difftest/actions/runs/51584442909 (failure) | obsolete draft |
| `lu-home2` | https://github.com/sankalphs/lci-difftest/actions/runs/51587589076 (failure) | obsolete draft |
| `lu-cov-a` | https://github.com/sankalphs/lci-difftest/actions/runs/51589906539 (success) | obsolete, same as covgate-a |
| `lu-cov-b` | https://github.com/sankalphs/lci-difftest/actions/runs/51589910585 (failure) | obsolete, same as covgate-b |
| `lu-min-prefecthome` | https://github.com/sankalphs/lci-difftest/actions/runs/51591110450 (failure) | obsolete draft |

The `-a` and `-b` pairs match alone; the state comes from the repro blocks. Run them with a private home folder: `lu-min-airflowhome` resets `~/airflow`, `lu-min-dbthome` writes to the target of `~/.dbt/profiles.yml`.

## lu1. `airflow db reset` or `db migrate` in a job works on the Airflow of the user (`~/airflow`), also with --isolate and --hosted: variables, connections and DAG runs are deleted without a word, and a DAG that GitHub fails passes (data loss, false green)

Minimal workflow (fixture `lu-min-airflowhome`; `dags/export.py` has `bucket = Variable.get("bucket")` at the top level, `check_dags.py` exits 1 when `DagBag("dags")` has import errors):

```yaml
name: lu-min-airflowhome
on: push
env:
  AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
  AIRFLOW__USAGE_DATA_COLLECTION__ENABLED: 'false'
jobs:
  dags:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q apache-airflow==2.10.4 -c https://raw.githubusercontent.com/apache/airflow/constraints-2.10.4/constraints-3.12.txt
      - run: airflow db migrate > /dev/null
      - run: python check_dags.py            # planted: nobody sets the variable "bucket" in this job
      - if: always()
        run: airflow db reset -y > /dev/null
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51590070026: the job fails, `KeyError: 'Variable bucket does not exist'`. The database is new in each job, so the reset at the end destroys nothing.

**Actual (`lci run --json --no-cache --isolate`),** the user has a local Airflow with the variable `bucket`:

| | GitHub | lci, no `~/airflow` | lci, with the Airflow of the user |
|---|---|---|---|
| job `dags` | failure | failure | **success** |
| `airflow variables list` of the user after the run | | | **`No data found`** (it was `bucket`) |

`ok` is true, `parity` is `complete`, `warnings` and `gaps` are empty. `airflow db reset` drops all tables of that database and makes them again, so the connections, the users and the history of DAG runs go with the variables (checked for the variable). Git does not have it, so it is lost for good. Without the reset step the job is still green, and `airflow db migrate` changes the schema of that database to the version of the job. The default mode and `--hosted` give the same two results (one run each).

**When it happens:** Airflow keeps its database and its settings in `~/airflow` when `AIRFLOW_HOME` is not set. On a runner this is an empty folder, so many workflows do not set the variable. A developer of DAGs has a local Airflow in the same place.

**Design:** ADR 0087 gives the steps the home folder of the user, and ADR 0144 puts back only `~/.gemrc`, `~/.m2/toolchains.xml` and the rustup settings. #1164 is the same reason for login files; there the workflow writes to a path in `~` that one can read in it. Here no line of the workflow names the home folder. #1274 is the loss of an ignored database in the repository folder in the shared mode; `--isolate` protects that one, but not this one.

**Possible:** set `AIRFLOW_HOME` to a folder in the temp folder of the leg when the job does not set it, at least with `--isolate` and `--hosted`. Checked by hand: with `AIRFLOW_HOME=<empty folder> lci run --isolate` the job fails as on GitHub and nothing is written to `~/airflow`. Or a warning before the run when a step calls `airflow` and `~/airflow/airflow.db` exists.

**Likely cause:** `internal/executor/local.go` (`tempEnv` sets a private temp folder for the leg, `HOME` and the folders that tools derive from it stay those of the user) and `internal/runner/homefiles.go` (the list of guarded files).

**Repro**

```sh
# in a new folder; private home
export HOME=$PWD/home; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --single-branch -b fx/lu-min-airflowhome https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lu-min-airflowhome
show() { jq -c '[.ok, .result.jobs[].status, .result.parity.status, .result.warnings]'; }
lci run --json --no-cache --isolate | show                                  # failure, as GitHub
python3.12 -m venv ../venv && ../venv/bin/pip install -q apache-airflow==2.10.4 -c https://raw.githubusercontent.com/apache/airflow/constraints-2.10.4/constraints-3.12.txt
af() { ../venv/bin/airflow "$@" 2> /dev/null; }
af db migrate > /dev/null; af variables set bucket prod > /dev/null         # the local Airflow of the user, in ~/airflow
echo "before: $(af variables list -o plain | tail -1)"
lci run --json --no-cache --isolate | show                                  # success
echo "after: $(af variables list -o plain | tail -1)"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not "(main only)": the repro block gives the same with 5b2d0a9 and with the branch of the open pull request (batch 13, 8d724e65). Airflow 2.10.4.

**Duplicate check:** titles of all findings/issues-*.json, grep over findings/ for the tool names; the nearest issues are named in the text.

## lu2. `dbt build` in a job without a profile uses `~/.dbt/profiles.yml`, also with --isolate and --hosted: GitHub fails, lci replaces the tables in the target of the user and is green; `psql` takes a missing password from `~/.pgpass` (data loss, false green)

Minimal workflow (fixture `lu-min-dbthome`; `profile: shop` in `dbt_project.yml`, one seed, one model `revenue`, one test):

```yaml
name: lu-min-dbthome
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    env: {DBT_SEND_ANONYMOUS_USAGE_STATS: 'false'}
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q dbt-core==1.9.4 dbt-duckdb==1.9.2 duckdb==1.2.2
      - run: dbt build            # planted: the job makes no profiles.yml
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51586045892: `Invalid value for '--profiles-dir': Path '~runner/.dbt' does not exist.`, the job fails.

**Actual (lci),** the user has `~/.dbt/profiles.yml` with a profile `shop` whose default target is `prod`, and there a table `revenue` with one row, `1000000`:

| command | job | `parity` | `warnings` | table `revenue` of the user after it |
|---|---|---|---|---|
| no `~/.dbt` | failure | complete | none | |
| `lci run --isolate`, then `lci run --hosted`; also the default mode | **success** | complete | none | **replaced: `12`**, the sum of the test seed |

A test run in an isolated workspace has written test data into the warehouse that the profile names. Here it is a DuckDB file; with a profile for Postgres, Snowflake or BigQuery it is a shared database (not tested). `dbt build` drops and replaces tables by name, and nothing in the workflow or in the answer of lci names the target.

**A second tool with the same result, without the writing:** `psql` and each other libpq program. The job has a `services: postgres` with a password and forgets `PGPASSWORD` (fixture `lu-min-pgpass`):

| | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51589286301) | lci `--isolate`, `--hosted`, with `localhost:*:*:postgres:postgres` in `~/.pgpass` |
|---|---|---|
| `psql -h localhost -p 55439 -U postgres -c 'select 1'` | failure, no password supplied | **success** |

**When it happens:** each developer who runs dbt by hand has `~/.dbt/profiles.yml` (it is the default place of dbt), and a forgotten or misspelled `--profiles-dir` or `DBT_PROFILES_DIR` is what a fresh machine has to find.

**Design:** ADR 0087 gives the steps the home folder of the user; private registries need that. #1144 is the same question for `npm publish` and `twine upload`, #1338 for `gh` and `git push`; ADR 0189 refuses the git and gh login when the job has no permission for it. Databases have no such rule and no warning.

**Possible:** set `DBT_PROFILES_DIR` to an empty folder and `PGPASSFILE` to an empty file for a leg with `--isolate` or `--hosted` when the job does not set them (not tested), or warn when a step calls `dbt` without `--profiles-dir` and `~/.dbt/profiles.yml` exists.

**Likely cause:** `internal/executor/local.go` passes `HOME` as it is; no warning in `internal/cli/cmd_run.go` looks at such files.

**Repro**

```sh
# in a new folder; private home
export HOME=$PWD/home; mkdir -p home/.dbt; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --single-branch -b fx/lu-min-dbthome https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lu-min-dbthome
lci run --json --no-cache --isolate | jq -c '[.ok, .result.jobs[].status]'          # [false,"failure"], as GitHub
printf 'shop:\n  target: prod\n  outputs:\n    prod: {type: duckdb, path: %s/warehouse.duckdb}\n' "$HOME" > ~/.dbt/profiles.yml
python3 -m venv ../venv && ../venv/bin/pip install -q duckdb==1.2.2
sql() { ../venv/bin/python -c "import duckdb,sys; print(duckdb.connect(sys.argv[1]).execute(sys.argv[2]).fetchall())" ~/warehouse.duckdb "$1"; }
sql "create table revenue as select 1000000 as total"                                # the real data of the user
for m in --isolate --hosted; do lci run --json --no-cache $m | jq -c '[.ok, .result.jobs[].status, .result.parity.status, .result.warnings]'; done
sql "from revenue"                                                                   # [(Decimal('12'),)]: replaced
```

```sh
# in a new folder; private home; needs docker and psql
export HOME=$PWD/home; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --single-branch -b fx/lu-min-pgpass https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lu-min-pgpass
show() { jq -c '[.ok, .result.jobs[].status, .result.parity.status, .result.warnings]'; }
lci run --json --no-cache --isolate | show                       # failure, as GitHub
echo 'localhost:*:*:postgres:postgres' > ~/.pgpass; chmod 600 ~/.pgpass
for m in --isolate --hosted; do lci run --json --no-cache $m | show; done
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not "(main only)": the repro block gives the same with 5b2d0a9 and with the branch of the open pull request (batch 13, 8d724e65). dbt 1.9.4 with DuckDB 1.2.2, psql 16.

**Duplicate check:** titles of all findings/issues-*.json, grep over findings/ for the tool names; the nearest issues are named in the text.

## lu3. Notebooks in a job run with the kernels, the start-up files and the Jupyter settings of the user (`~/.local/share/jupyter/kernels`, `~/.ipython`, `~/.jupyter`), also with --isolate and --hosted: 3 notebooks that fail on GitHub pass (false green)

Minimal workflow (fixture `lu-min-nbhome`):

```yaml
name: lu-min-nbhome
on: push
jobs:
  notebooks:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    strategy:
      fail-fast: false
      matrix: {nb: [kernel, startup, error]}
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q nbconvert==7.16.4 ipykernel==6.29.5
      - run: jupyter nbconvert --to notebook --execute --output-dir out nb/${{ matrix.nb }}.ipynb
```

| notebook | planted mistake | file in the home folder that hides it |
|---|---|---|
| `kernel` | the metadata name the kernel `shop` of the author; the job does not install it, and the notebook needs `six` | `python -m ipykernel install --user --name shop` writes `~/.local/share/jupyter/kernels/shop` |
| `startup` | `import json, math` is missing | `~/.ipython/profile_default/startup/00-imports.py` |
| `error` | an `assert` fails | `~/.jupyter/jupyter_nbconvert_config.json` with `allow_errors: true` |

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51592369208: all three fail (`No such kernel named shop`, `NameError: name 'json' is not defined`, `AssertionError: 6`).

**Actual (lci):**

| | `kernel` | `startup` | `error` | `ok` |
|---|---|---|---|---|
| empty home folder, `--isolate` | failure | failure | failure | false |
| the three files, default mode | **success** | **success** | **success** | **true** |
| the same, `--isolate` | **success** | **success** | **success** | **true** |
| the same, `--hosted` | **success** | **success** | **success** | **true** |

`parity` is `complete`, `warnings` and `gaps` are empty, and `lci status --local` says `post   ready`. `kernel` and `startup` pass in the same way with `pytest --nbmake` and `papermill`; `error` only with nbconvert (fixture `lu-nb`, GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51584435951).

The `kernel` case is more than a setting. The kernel of the user is the Python of another virtual environment, so the notebook runs with that Python and its packages, not with the Python of `setup-python` and the packages that the job installs. A missing line in `requirements.txt` is then not found, and a version matrix tests one and the same Python in each leg. "Kernel not found" is the most usual mistake of a notebook in CI, because Jupyter writes the name of the kernel of the author into the file.

**Design:** ADR 0087 gives the steps the home folder of the user. #1273 is about settings files of linters. This one also changes which interpreter runs, and one place of variables closes it.

**Possible:** set `JUPYTER_DATA_DIR`, `JUPYTER_CONFIG_DIR` and `IPYTHONDIR` to folders in the temp folder of the leg when the job does not set them. Checked by hand: with these three variables in front of `lci run --isolate`, all three jobs fail as on GitHub, with the files still in the home folder. Kernels that a job installs itself with `--user` or `--sys-prefix` should still be found, as each step of the leg gets the same folders (not tested).

**Likely cause:** `internal/executor/local.go` sets only the temp folder of the leg (`tempEnv`); the folders that Jupyter derives from `HOME` stay those of the user.

**Repro**

```sh
# in a new folder; private home
export HOME=$PWD/home; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --single-branch -b fx/lu-min-nbhome https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lu-min-nbhome
show() { jq -c '[.ok, (.result.jobs[].legs[] | .name + "=" + .status), .result.parity.status, .result.warnings]'; }
lci run --json --no-cache --isolate | show                          # 3 x failure, as GitHub
# what a person who works with notebooks has in the home folder
python3 -m venv ../venv && ../venv/bin/pip install -q ipykernel==6.29.5 six
../venv/bin/python -m ipykernel install --user --name shop          # the kernel of the project
mkdir -p ~/.ipython/profile_default/startup ~/.jupyter
echo 'import json, math' > ~/.ipython/profile_default/startup/00-imports.py
echo '{"ExecutePreprocessor": {"allow_errors": true}}' > ~/.jupyter/jupyter_nbconvert_config.json
for m in --isolate=false --isolate --hosted; do echo "$m"; lci run --json --no-cache $m | show; done
lci status --local | tail -1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not "(main only)": the repro block gives the same with 5b2d0a9 and with the branch of the open pull request (batch 13, 8d724e65). nbconvert 7.16.4, ipykernel 6.29.5, nbmake 1.5.4, papermill 2.6.0.

**Duplicate check:** titles of all findings/issues-*.json, grep over findings/ for the tool names; the nearest issues are named in the text.

## lu4. A job that installs a font and then draws with matplotlib fails when the user has made a plot before: matplotlib reads the old font list in `~/.cache/matplotlib`, also with --isolate and --hosted; GitHub is green (false red)

Minimal workflow (fixture `lu-min-fontcache`; `make.py` stands for a font file of the project or a download, `report.py` calls `font_manager.findfont("LuShop", fallback_to_default=False)`):

```yaml
name: lu-min-fontcache
on: push
jobs:
  report:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q matplotlib==3.9.4 fonttools==4.55.3
      - run: python make.py ~/.local/share/fonts/LuShop.ttf        # install the font of the project
      - run: python report.py                                      # matplotlib finds it by its name
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51588318952: green. The runner has no font list, so matplotlib makes one after the font is there.

**Actual (lci),** the user has imported `matplotlib.pyplot` once before:

| command | job |
|---|---|
| `lci run`, `lci run --isolate`, `lci run --hosted` | **failure**: `ValueError: Failed to find font LuShop` |
| `--isolate`, `~/.cache/matplotlib` moved away | success |

`warnings` is empty. The job stays red in each run, and the font is really there (`~/.local/share/fonts/LuShop.ttf`), so the message is hard to understand. Without `fallback_to_default=False` matplotlib only prints a warning like `findfont: Font family 'LuShop' not found` and draws with DejaVu Sans; an image comparison (`pytest-mpl`) should then fail (not tested).

`~/.cache/matplotlib/fontlist-v390.json` has a key of the matplotlib font manager version only, not of the fonts of the system or the Python environment. So the list of any project of the user counts for each job.

**When it happens:** projects with a corporate or CJK font, papers and reports, `pytest-mpl`; the usual steps are `cp fonts/*.ttf ~/.local/share/fonts` or an `apt-get install fonts-...`.

**Design:** ADR 0087 and ADR 0144: the home folder is shared because it holds caches that make a run fast. This cache takes a second to make, and an old one gives a wrong result. #1189 is about steps that fail in the second run because they append to a file; here the first run fails already, and the workflow writes nothing two times.

**Possible:** `MPLCONFIGDIR` in the temp folder of the leg when the job does not set it. Checked by hand: with `MPLCONFIGDIR=<empty folder> lci run --isolate` the job is green. It also closes the case of `~/.config/matplotlib/matplotlibrc` (see the comment on #1273).

**Likely cause:** `internal/executor/local.go`: `HOME` and `XDG_CACHE_HOME` of the user reach the steps, only the temp folder is private.

**Repro**

```sh
# in a new folder; private home
export HOME=$PWD/home XDG_CACHE_HOME=$PWD/home/.cache; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --single-branch -b fx/lu-min-fontcache https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lu-min-fontcache
python3 -m venv ../venv && ../venv/bin/pip install -q matplotlib==3.9.4
MPLBACKEND=Agg ../venv/bin/python -c "import matplotlib.pyplot"                       # the user made one plot before
show() { jq -c '[.ok, .result.jobs[].status, .result.parity.status, .result.warnings]'; }
for m in --isolate=false --isolate --hosted; do lci run --json --no-cache $m | show; done     # failure
lci logs ci.yml/report --step 5 | grep ^ValueError | cut -c1-120
mv ~/.cache/matplotlib ~/matplotlib-away
lci run --json --no-cache --isolate | show                                            # success, as GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not "(main only)": the repro block gives the same with 5b2d0a9 and with the branch of the open pull request (batch 13, 8d724e65). matplotlib 3.9.4.

**Duplicate check:** titles of all findings/issues-*.json, grep over findings/ for the tool names; the nearest issues are named in the text.

## Filing (orchestrator)
- #1480-#1483 (lu1 #1480, lu2 #1481, lu3 #1482, lu4 #1483). Comments #1122, #1230, #1267, #1273, #1436, #1470. All blocks repeated on three builds.
