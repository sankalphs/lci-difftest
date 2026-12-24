#!/usr/bin/env python3
"""ME: writes findings/issues-me.json (issue texts)."""
import json, os
R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
VER = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
SAME = VER + '5b2d0a9 behaves the same, so this is not "(main only)".\n'
def repro(fx, extra=''): return f"**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest, with a private HOME; the script makes a new repository\nbash fixtures/{fx}/repro.sh /tmp/{fx}{extra}\n```\n\n"
I = []
I.append(dict(key='me1', fx='me-min-genfile', label='bug', title="--isolate: a commit that changes a source but forgets its committed generated file passes: in a reused slot only the changed file is new, so `make` generates it again; GitHub tests the committed file (false green, and a false red when the generator is not installed)", body='''Minimal workflow (fixture `me-min-genfile`); `schema_gen.sh` and `grammar_tab.txt` are generated files that are committed:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: make                        # schema_gen.sh: schema.txt
      - run: sh ./test.sh                # fails when schema_gen.sh does not have the fields of schema.txt
  tool:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: make grammar_tab.txt        # grammar_tab.txt: grammar.y, needs a generator that is not installed
```

Commit 1 is good. Commit 2 adds a field to `schema.txt` (the new `schema_gen.sh` is forgotten) and a comment to `grammar.y` (no new table is needed).

**Expected (GitHub):** ''' + R + '''51467520179: the checkout writes all files new, in the order of their names, so the generated files are not older than their sources. `make` prints `is up to date` in both jobs; `test` fails (`schema_gen.sh is old`) and `tool` passes.

**Actual (lci), commit 1 and then commit 2:**

| command | `test` | `tool` |
|---|---|---|
| `lci run --isolate` (slot of the run of commit 1) | **success** (`generate schema_gen.sh`) | **failure** (`make: my-bison: No such file or directory`) |
| `LCI_SLOTS=0 lci run --isolate --no-cache` | failure | success |

Both results are the opposite of GitHub. `warnings` and `gaps` are empty. The first run of a repository is right; each later commit that touches only one side is wrong. The default mode (shared work tree) gives the same two wrong results after the edit, and `lci push` isolates by default, so it has the wrong result too.

**When it happens:** each repository that commits generated files next to a make rule or another rule that compares file times: `parser.y` and `parser.c`, `configure.ac` and `configure`, `api.proto` and `api_pb2.py`, `.po` and `.mo` files.

**Likely cause:** `internal/shims/fresh.go` (`scrubClone` and the checkout into the reused clone): git writes only the files that differ from the last commit. ADR 0122 keeps the old times on purpose, for the Go test cache; it does not name this effect. #966 has the same cause, but there a file from actions/cache is compared with the tracked files; here only tracked files are read, so a limit to jobs with a cache step would not help. Possible: when the checkout changed files, give all tracked files one time (for example the time of the checkout), or do that only when the tested commit is not the commit of the last run.

Limit: on GitHub the result depends on the order in which git writes the files. When the generated file sorts before its source, the times can be equal or the other way round; this was not measured.

''' + repro('me-min-genfile') + SAME))
I.append(dict(key='me2', fx='me-min-downcache', label='bug', title="A dependency that GitHub cannot download passes: `npm ci`, `go run` and `cargo --offline` take it from the download caches of the user (company registry in `package-lock.json`, private Go module, removed `cargo fetch` step), also with --isolate and --hosted (false green)", body='''Minimal workflow (fixture `me-min-downcache`):

```yaml
on: push
jobs:
  npm:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cd web && npm ci            # package-lock.json: "resolved": "https://npm.corp.example/ms/-/ms-2.1.3.tgz"
  go:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cd svc && go run .          # go.mod: require git.corp.example/team/greet v1.2.0
  cargo:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cd rs && cargo run --locked --offline       # the step "cargo fetch" was removed
```

**Expected (GitHub):** ''' + R + '''51467729758: all three jobs fail. The runner has no such package and cannot reach the hosts.

**Actual (lci):**

| state of the home folder | `lci run --isolate --no-cache` | `lci run --hosted --no-cache` |
|---|---|---|
| new HOME | exit 1, three failures | not run |
| after daily work (`npm install ms`, `go mod tidy` against the company proxy, `cargo fetch`) | **exit 0**, three successes | **exit 0**, three successes |

`gaps` and `warnings` are empty and parity is `complete`.

**When it happens:** a lock file that was made on a machine with a company mirror names that mirror in each `resolved` line, a common reason for the first red run of a repository; a new dependency on a private module; a version that was removed from the registry. npm looks up the tarball by its `integrity` hash, whatever the URL is, and Go and cargo do not ask the network for a module that is there. In a walk over real npm packages (`findings/me.md`) a changed URL in `package-lock.json` was missed in every mode, each time.

At the command line, not in a workflow: `bundle install` also passes with a private `source` when the gem is installed; `uv sync --frozen` is right (its cache is per index).

**Design:** ADR 0087 and ADR 0144 say that files in the home folder stay between jobs and that tools use the real one; they do not say that a job can pass without its dependency being available. #1122, #1171 and #1192 are about results and tools in the home folder, #1098 about settings of the user; none covers the packages themselves.

**Possible:** for `--hosted` (and `lci push`) give the package managers cache folders of lci (`npm_config_cache`, `GOMODCACHE`, `CARGO_HOME` for the registry), filled only by lci runs; or a check that needs no download: a gap when `package-lock.json` has a `resolved` host that is not the configured registry, or when `go.mod` names a module that `GOPRIVATE` or `GONOSUMDB` of the user matches.

''' + repro('me-min-downcache') + SAME))
I.append(dict(key='me3', fx='me-min-nmpatch', label='bug', title="reuse: [npm-ci]: a step that changes `node_modules` after `npm ci` (`patch`, `patch-package`, a generated client, a copied stub) is still in effect in the next run: the patch step fails (false red), and a job whose patch step was removed passes (false green), also with --isolate", body='''Minimal workflow (fixture `me-min-nmpatch`), with `reuse: [npm-ci]` in `.lci.yml`:

```yaml
on: push
jobs:
  patched:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci
      - run: patch node_modules/ms/index.js < ms.patch
      - run: node -p "require('ms')('1 fortnight')"
  unpatched:                   # commit 2 removes the patch step of this job; the code still needs it
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci
      - run: node -e "if (require('ms')('1 fortnight') !== 1209600000) throw new Error('fortnight is unknown')"
```

**Expected (GitHub, commit 2):** ''' + R + '''51468477088: `patched` passes, `unpatched` fails.

**Actual (lci run --isolate, commit 1 and then commit 2):**

| command | `patched` | `unpatched` |
|---|---|---|
| commit 2, `lci run --isolate` | **failure** (`Reversed (or previously applied) patch detected!`) | **success** |
| commit 2, `lci run --isolate --no-cache` | success | failure |

Both jobs have the opposite result of GitHub, with `steps_reused: 2` and no warning. In the shared work tree the same happens; there the second job of the first run fails already. With `reuse: [npm-ci-snapshot]` and `--isolate` both results are right, because the snapshot is taken before the next step runs.

A second case, shared work tree only (fixture `me-min-nmtracked`): a folder below `node_modules` that is committed (`!node_modules/own` in `.gitignore`). `npm ci` deletes it, so GitHub fails (''' + R + '''51468485138), and so does the first `lci run`. In the next run `npm ci` is reused, the folder is there, and the run is green.

**Design:** ADR 0071 says that the reused `node_modules` "keeps what earlier steps wrote into it (tool caches such as `node_modules/.cache`)" and that manual edits are not detected. For tool caches that is a speed question. Here a normal step of the workflow changes installed files, so the result is wrong from the second run on, and a user who sees "Reversed patch" has no hint about the reuse.

**Likely cause:** `internal/runner/reuse.go`, `(*npmInstall).current`: it checks the key, the hash of `node_modules/.package-lock.json` and that each listed file exists. A changed or an added file is not seen. Possible: keep size and modification time of each file in the marker and compare them (ADR 0100 does this for snapshots), and count entries that are not in the list and not in `.cache`; or write the marker at the end of the job only when `node_modules` is unchanged since `npm ci`.

''' + repro('me-min-nmpatch', ' --isolate') + SAME))
I.append(dict(key='me4', fx='me-min-nmjobs', label='bug', title="(main only) --isolate with reuse: [npm-ci]: in a run with artifacts a job gets the `node_modules` of ANOTHER job, with the changes that job made: a missing `prisma generate` step passes in the first run (false green)", body='''Minimal workflow (fixture `me-min-nmjobs`), with `reuse: [npm-ci]` in `.lci.yml`:

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci
      - run: mkdir -p node_modules/generated && echo 'module.exports = 1' > node_modules/generated/index.js     # as "prisma generate" does
      - run: echo 1.2.3 > version.txt
      - uses: actions/upload-artifact@v4
        with: {name: version, path: version.txt}
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/download-artifact@v4
        with: {name: version}
      - run: npm ci
      - run: node -e "require('generated')"        # the generate step is missing in this job
```

**Expected (GitHub):** ''' + R + '''51469717067: `test` fails with `Cannot find module 'generated'`.

**Actual (lci, a new clone and a new HOME):**

| command | `build` | `test` |
|---|---|---|
| first run, `lci run --isolate` | success | **success**, `reused: [ci.yml/test]` |
| `lci run --isolate --no-cache` | success | failure |

No warning and no gap. Without the artifact steps the first run is right, because each job then has its own slot.

This is the usual form of a missing setup step ("it works in the build job"), and it is what `--isolate` is for.

**Likely cause:** ADR 0195 gives all jobs with artifact steps one workspace slot. `internal/shims/fresh.go:parkNodeModules` moves the `node_modules` of the last leg of the slot to `<slot>/nm`, and `internal/runner/reuse.go:unpark` moves it back for the `npm ci` step of the next leg. ADR 0122 made that for the last run of the same leg; now it is another job of the same run. Possible: keep the parked folder per leg in the run workspace, or use the snapshot of ADR 0100 there. The next run of one job is the same problem without artifacts (the finding on `patch` and `node_modules`, fixture `me-min-nmpatch`); a check of changed files would close both.

''' + repro('me-min-nmjobs') + VER + 'lci 5b2d0a9 behaves as GitHub in the first and in the later runs of this fixture.\n'))
I.append(dict(key='me5', fx='me-min-homeenv', label='bug', title="(main only) --isolate: jobs of a run with artifacts now have the same workspace path, so state in the home folder that is named after the path goes from job to job: a job without `pipenv install` passes, and `go test` prints `(cached)`, in the first run (false green)", body='''Minimal workflows (fixtures `me-min-homeenv` and `me-min-gotestjobs`; no `.lci.yml`):

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q pipenv==2024.4.0
      - run: pipenv install --deploy
      - run: pipenv run python -c "import six; print(six.__version__)" > version.txt
      - uses: actions/upload-artifact@v4
        with: {name: version, path: version.txt}
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/download-artifact@v4
        with: {name: version}
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q pipenv==2024.4.0
      - run: pipenv run python -c "import six"        # "pipenv install" is missing in this job
```

`me-min-gotestjobs` has the same form: job `test` starts a server, runs `go test ./...` and uploads a report; job `coverage` downloads it and runs `go test ./...` without the server.

**Expected (GitHub):** ''' + R + '''51470447240: `test` fails with `ModuleNotFoundError: No module named 'six'`. ''' + R + '''51470879574: `coverage` fails (exit 1, `DIFF::cached=0`).

**Actual (`lci run --isolate --no-cache`, first run, new clone and new HOME):**

| | `me-min-homeenv`, job `test` | `me-min-gotestjobs`, job `coverage` |
|---|---|---|
| GitHub | failure | failure |
| lci main e0abca6 | **success** | **success** (`ok example.com/m (cached)`) |
| lci 5b2d0a9 | failure | failure |

`gaps` and `warnings` are empty. In the same way (lci only) a package that job `build` installs with `hatch run pip install` or `poetry run pip install` is there in job `test`.

#1171 and #1122 describe such state for a later run or commit. This is new and more common: it needs no earlier run, no kept home folder and no change, only one upload and one download in the workflow, and "the setup step is missing in the second job" is the mistake that `--isolate` is there to find.

**Likely cause:** ADR 0195: a job with an artifact step takes the one workspace of the run, `<temp>/lci-slots/<hash of repository, OS>/w/<name>`; before, each job had its own path, and pipenv, hatch and poetry (`<project>-<hash of the path>`) and the Go test cache (folder of the package) kept the jobs apart. The path has to be equal for the data in artifacts, so the home side needs the limit. Possible: for a leg in the run workspace set `WORKON_HOME`, `HATCH_DATA_DIR` and `POETRY_VIRTUALENVS_PATH` to its temp folder when the job does not set them, and let test results in the Go cache expire at the start of the leg.

''' + repro('me-min-homeenv') + "```sh\nbash fixtures/me-min-gotestjobs/repro.sh /tmp/me-min-gotestjobs\n```\n\n" + VER + 'lci 5b2d0a9 behaves as GitHub in both fixtures.\n'))
I.append(dict(key='me6', fx='me-min-npmsub', label='bug', title="reuse: [npm-ci]: the `package.json` of a workspace that is a second clone or a submodule is not in the key: `npm ci` is reused after the library gets a new dependency that the lock file does not have (false green)", body='''Minimal workflow (fixture `me-min-npmsub`), with `reuse: [npm-ci]` in `.lci.yml`, `"workspaces": ["packages/*"]` in `package.json` and `packages/lib` in `.gitignore`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: rm -rf ./packages/lib && git clone -q --depth 1 -b "$(cat lib.branch)" https://github.com/<owner>/<library> packages/lib
      - run: npm ci
      - run: node -p "require('@x/lib')()"
```

Commit 1 uses version a of the library. Commit 2 changes only `lib.branch` to version b, whose `package.json` has a new dependency; `package-lock.json` was not updated.

**Expected (GitHub, commit 2):** ''' + R + '''51471656032 fails: `npm ci` stops with `Missing: is-number@7.0.0 from lock file`.

**Actual (lci, commit 1 and then commit 2):**

| command | commit 2 |
|---|---|
| `lci run` | **exit 0**, `steps_reused: 1` |
| `lci run --isolate` | **exit 0**, `steps_reused: 1` |
| `lci run --no-cache`, `lci run --isolate --no-cache` | exit 1, the message of GitHub |

No gap and no warning. `reuse: [npm-ci-snapshot]` is right in both modes (`npm ci` runs again and fails).

With the library as a git submodule (`submodules: true`, tested only with lci), the default mode with `reuse: [npm-ci]` is wrong in the same way after a submodule bump; `--isolate` is right there.

**Likely cause:** `internal/runner/reuse.go`, `npmManifests`: the key has the manifests that `git ls-files -c -o --exclude-standard` lists. That leaves out ignored folders and does not go into a nested repository or a submodule. #559 closed this for the `package.json` of the project directory only. npm reads the `package.json` of each workspace. Possible: also read the `package.json` of each folder that the `workspaces` patterns match and of each `"link": true` target in the lock file, whatever git says about it. The check for install scripts uses the same list: when version b of the library has a `postinstall` script that makes a file, `lci run --isolate` skips `npm ci` and the job fails with `MODULE_NOT_FOUND` (false red); with `--no-cache` it passes (tested only with lci).

''' + repro('me-min-npmsub') + "It clones two small branches of the same repository (`fx/me-lib-a`, `fx/me-lib-b`).\n\n" + SAME))
json.dump(I, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'issues-me.json'), 'w'), indent=1); print([(x['key'], len(x['body']), len(x['title'])) for x in I])
