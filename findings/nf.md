# NF: web apps, browser tests and network, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is from GitHub. Written by `findings/nf_write.py`.

## 1. lci started by npm (`npm run ci`, `npm exec`, `pnpm run`) gives npm's environment to the steps, also with --isolate and --hosted: `node_modules/.bin` of the user is on PATH, so a step without `npm ci` or `npx` passes (false green), and `npm install -g` of a step writes into the user's own global packages

- Key nf1. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-npmpath`):

```yaml
name: nf-min-npmpath
on: push
jobs:
  noinstall:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: json5 a.json5        # planted bug: no `npm ci`, no `npx`
  nonpx:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci --no-audit --no-fund
      - run: json5 a.json5        # planted bug: no `npx`
  global:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-node@v5
        with: { node-version: 24 }
      - run: npm install -g is-ci@4.1.0 && which is-ci | sed 's/.*bin/bin/' && is-ci
  env:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::npm=$(env | grep -ciE '^(npm_(lifecycle|package|command|execpath)|INIT_CWD)')"
```

`package.json` has `json5` as a dev dependency and the script `"ci": "lci run --json --no-cache --isolate"`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51386780744: `noinstall` and `nonpx` fail with exit 127 (`json5: command not found`), `global` passes, `DIFF::npm=0`. lci started from the shell gives the same.

**Actual (lci), started with `npm run ci` in a clone with installed packages:** `ok: true`, all four jobs pass, no warning.

1. npm puts `<clone>/node_modules/.bin` (and the same folder of each parent) first on the PATH of a script. The steps inherit it, also in an isolated workspace that has no `node_modules`. `--hosted` and `pnpm run ci` give the same result.
2. Without `--no-cache` the false pass goes into the leg cache: a later `lci run --isolate` from the shell reports `noinstall` and `nonpx` as `success:cached`.
3. npm also sets `npm_config_prefix`. It wins over the prefix that the setup-node shim gives the leg, so `npm install -g is-ci` in job `global` (Node 24) installs into the Node of the user (Node 22) and stays there after the run. A workflow with `npm install -g npm@10` would change the user's npm. Started from the shell, the package goes into the leg and is gone afterwards.
4. `DIFF::npm=8`: `npm_lifecycle_event`, `npm_package_*`, `INIT_CWD` and others reach the steps; `npm run -s` also sets `npm_config_loglevel=silent` for each npm of the workflow.

ADR 0032 gives the host environment to the steps on purpose, but these variables come from the program that started lci, not from the machine. lci already removes such values in another case: the PSModulePath of pwsh 7 (#778).

**Likely cause:** `internal/runner/step.go:processEnv` starts from `internal/executor/local.go:Environ()`, which changes only the temp variables and PSModulePath. When `npm_execpath` or `npm_lifecycle_event` is set, lci could drop the `npm_*` variables that npm sets and `INIT_CWD`, and the leading `.../node_modules/.bin` and `node-gyp-bin` entries of PATH.

**Repro** (case 3 changes the global packages of the npm that is used; `npm rm -g is-ci` afterwards)

```sh
git clone -q -b fx/nf-min-npmpath https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-npmpath
npm ci
lci run --json --no-cache --isolate     # noinstall and nonpx fail, as on GitHub
npm run -s ci                           # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Not tested: yarn, a git hook of husky, Windows.

## 2. (Linux) A daemon that sets its process title (gunicorn --daemon with setproctitle, redis-server --daemonize, php-fpm) lives on after the job and after the run: the next job and the next run test the old server (false green)

- Key nf2. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-title`):

```yaml
name: nf-min-title
on: push
jobs:
  old:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: { python-version: '3.12' }
      - run: pip install -q gunicorn==23.0.0 setproctitle==1.3.7
      - run: |
          printf 'def app(e, s):\n    s("200 OK", []); return [b"old"]\n' > app.py
          gunicorn app:app -b 127.0.0.1:8098 --daemon
          curl -sf --retry 20 --retry-connrefused --retry-delay 1 http://127.0.0.1:8098
  new:
    needs: old
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: { python-version: '3.12' }
      - run: pip install -q gunicorn==23.0.0 setproctitle==1.3.7
      - run: |
          echo 'import no_such_module   # the planted bug: the app does not start' > app.py
          gunicorn app:app -b 127.0.0.1:8098 --daemon
          curl -sf --retry 5 --retry-connrefused --retry-delay 1 http://127.0.0.1:8098
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51386771450: `new` fails with exit 7 (connection refused). Each job has its own machine, so the server of `old` is gone.

**Actual (lci, shared and --isolate):** `new` passes: `curl` prints `old`, the answer of the server of the first job. The gunicorn master is still there after `lci run`, and answers on the port in the next run too. No warning.

The same happens in a project with a composite action that starts the API (fixture `nf-api`, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51385996471): there the contract tests of the next job talk to the old server and its old database, a false red. Seen after `lci run` or in `/proc`:

| start | variable in `/proc/<pid>/environ` | after the run |
|---|---|---|
| `python3 -m http.server &`, also with `setsid` | yes | gone |
| Chrome with `--remote-debugging-port`, also with `setsid` | yes | gone |
| `gunicorn --daemon` (package setproctitle installed) | no | **lives** |
| `redis-server --daemonize yes` | no | **lives** |
| `php-fpm -D` | no | not run in a workflow |

**Likely cause:** `internal/proctree/tracked_linux.go:KillTracked` finds the processes of a leg by `RUNNER_TRACKING_ID` in `/proc/<pid>/environ`. A program that sets a long title writes it over the memory of its arguments and its environment, so the variable is no longer there; as a daemon it has also left the process group. ADR 0030 says that a process that cleared the variable is not found, as on GitHub. But this process did not clear it, and on GitHub the machine ends with the job. A child subreaper (`PR_SET_CHILD_SUBREAPER` in the step helper or in lci), a cgroup, or a record of the descendants during the leg would find it.

**Repro**

```sh
git clone -q -b fx/nf-min-title https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-title
lci run --json --no-cache --isolate     # ok: true
curl -s http://127.0.0.1:8098               # old
kill "$(pgrep -of 'gunicorn: master')"
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives the same pass, so this is not "(main only)".

## 3. (Linux) SIGHUP (closed terminal, lost ssh) or SIGKILL during a run: the background servers of the steps live on, and the next run tests the old server (false green)

- Key nf3. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-hup`):

```yaml
name: nf-min-hup
on: push
jobs:
  smoke:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          node server.js > server.log 2>&1 &
          curl -sf --retry 5 --retry-connrefused --retry-delay 1 http://localhost:3927/
      - run: sleep 10
```

`server.js` of the fixture has the planted bug: version 2 stops at its start.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51390034563: `smoke` fails, exit 7.

**Actual (lci):** first run with a good `server.js` (it answers `v1`), ended during `sleep 10`; then a run with the broken one:

| end of the first run | server after it | second run |
|---|---|---|
| SIGHUP (exit 129) | **lives**, its parent is init | **success**, `curl` prints `v1` |
| SIGKILL (exit 137) | **lives** | **success**, `v1` |
| SIGTERM (exit 130) | gone | failure, as on GitHub |

SIGHUP 3 of 3 with `--isolate`, 1 of 1 without; SIGKILL 1 of 1 and SIGTERM 1 of 1 in each mode. No warning. Every later run is green too, until the user finds the process.

**Likely cause:** `cmd/lci/main.go` gives `signal.NotifyContext` only `os.Interrupt` and `SIGTERM`, so nothing calls `localWorkspace.Close` at a SIGHUP. #1063 (containers) and #1076 (`~/.gitconfig`) have the same cause and other effects; one handler for SIGHUP fixes that part of all three. For SIGKILL the next run would have to look for processes whose `RUNNER_TRACKING_ID=lci_...` belongs to a run that is no longer there, for example with the ids in the state directory.

**Repro**

```sh
git clone -q -b fx/nf-min-hup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-hup
cp server.js bug.js
echo 'require("http").createServer((q, r) => r.end("v1")).listen(3927)' > server.js
lci run --json --no-cache --isolate & sleep 4; kill -HUP $!; wait
cp bug.js server.js; rm bug.js
lci run --json --no-cache --isolate          # ok: true; the log of step 2 has v1
```

End the old server afterwards (its pid holds port 3927).

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 was not run here; it has no handler for SIGHUP either (see #1063).

## 4. --isolate: the workspace is below `/tmp`, so tools that ignore `/tmp/` in a path find no tests (`jest --passWithNoTests` is green), and node and npm use a `/tmp/node_modules` or `/tmp/package.json` of the machine (false green and false red)

- Key nf4. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-tmppath`):

```yaml
name: nf-min-tmppath
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci --no-audit --no-fund
      - run: npm test       # one planted failing test
```

`package.json` has `"test": "jest --passWithNoTests"` and `"testPathIgnorePatterns": ["/node_modules/", "/tmp/"]` (the project has a git-ignored `tmp/` folder). `test/sum.test.js` fails.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51390783707: `npm test` fails, exit 1. The workspace is `/home/runner/work/<repo>/<repo>`.

**Actual (lci run --isolate, and `lci push`, which isolates by default):** success. The workspace is `/tmp/lci-slots/<hash>/w/<repo>`, and Jest compares its patterns with the absolute path:

```
> jest --passWithNoTests
No tests found, exiting with code 0
```

With the clone outside `/tmp`, `--isolate=false` fails as on GitHub.

**Second effect** (fixture `nf-min-tmpdep`, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51392339236: `missing` fails, `install` passes). Tools that look in the parent folders reach the temp folder, which other programs and other users write to. With a `node_modules` that holds `is-number` and a `package.json` in the temp folder:

| job | GitHub | lci --isolate |
|---|---|---|
| `missing`: `require("is-number")`, not in `package.json` | failure | **success** |
| `install`: `npm install is-number` in a workspace without `package.json` | success | **failure**: npm installs into the `node_modules` of the temp folder, and the package stays there for later runs |

Without these two entries both jobs match GitHub. On GitHub no parent of the workspace has such files, and only the job can write them.

**Likely cause:** `internal/executor/slot.go` and `freshWorkspace` (`internal/executor/local.go`) take `os.TempDir()` as the parent. The user cache folder, or the layout that `--hosted` uses (`$HOME/work/<repo>/<repo>`), has no `/tmp/` in the path and belongs to the user alone. ADR 0122 and ADR 0195 choose the temp folder but do not name this effect. A user can set `TMPDIR` as a work-around.

**Repro**

```sh
git clone -q -b fx/nf-min-tmppath https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-tmppath
lci run --json --no-cache --isolate=false   # fails (clone outside /tmp)
lci run --json --no-cache --isolate         # ok: true
# second effect, with a private temp folder in place of /tmp
git clone -q -b fx/nf-min-tmpdep https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-tmpdep
mkdir ../t && (cd ../t && npm init -y && npm install is-number@7.0.0)
TMPDIR=$(realpath ../t) lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes the first fixture too, so this is not "(main only)".

## 5. (Linux) A second user of the machine (or the user after one `sudo lci run`) gets no slots, without a message: `/tmp/lci-slots` belongs to the first user. Each isolated job then has another workspace path, and `playwright merge-reports` of the shards fails (false red)

- Key nf5. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-slotuser`):

```yaml
name: nf-min-slotuser
on: push
jobs:
  shard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mkdir blob; echo "{\"testDir\":\"$PWD/e2e\"}" > blob/report.json   # as the blob report of Playwright
      - uses: actions/upload-artifact@v4
        with: { name: blob, path: blob }
  merge:
    needs: shard
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/download-artifact@v5
        with: { name: blob, path: all }
      - run: grep -F "\"$PWD/e2e\"" all/report.json
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51389752719: both jobs pass; each job has the same workspace path.

**Actual (lci run --isolate):**

| who runs lci | `merge` |
|---|---|
| the user who owns `/tmp/lci-slots` | success |
| another user (uid 1000, while root owns `/tmp/lci-slots`) | **failure**, 3 of 3 |
| the same uid 1000 with `TMPDIR` set to a folder of its own | success |

`warnings` is empty. The log of the checkout shows `/tmp/lci-ws-<random>/...` in place of `/tmp/lci-slots/...`. Found with a Playwright suite (fixture `nf-e2e`, 3 shards, blob reports and a merge job; green merge on GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51387201179):

```
Error: Blob reports being merged were recorded with different test directories, and
merging cannot proceed.
Found directories:
/tmp/lci-ws-958302805/nf-e2e/e2e
/tmp/lci-ws-2140587420/nf-e2e/e2e
```

So the fix for #703 (one workspace path for the jobs with artifacts, ADR 0195) works only for the first user who ran lci on the machine. The reuse of the clone (ADR 0122) is also lost. `RUNNER_TEMP` has the same problem: `/tmp/lci-temp-<n>.lock` has mode 0600, and the first lock file that cannot be opened ends the search, so each leg has a random path (ADR 0162 wants a stable one).

**Likely cause:** `internal/executor/slot.go:slotLock` makes `<temp>/lci-slots` with mode 0755 and returns no slot when `MkdirAll` fails; `internal/executor/tempslot.go:takeTempSlot` returns nil at the first `OpenFile` error. The ADRs accept a temp workspace "when the slot cannot be made", but here it can never be made. The uid in the folder name (`lci-slots-<uid>`), or the user cache folder, fixes it; a warning would help when a slot cannot be made.

**Repro** (two users of one machine)

```sh
sudo -u alice sh -c 'cd /home/alice/any-repo && lci run --isolate'    # makes /tmp/lci-slots
# as bob
git clone -q -b fx/nf-min-slotuser https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-slotuser
lci run --json --no-cache --isolate      # merge fails
TMPDIR=$(mktemp -d) lci run --json --no-cache --isolate            # merge passes
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no common path for artifact jobs at all (#703), so this is not "(main only)". Tested with root as the first and uid 1000 as the second user.

## 6. (enhancement) A port that is already in use on this machine gives a false green: the server of the step does not start, the readiness loop reaches the dev server of the user or the server of a parallel leg, and lci says nothing

- Key nf6. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-port`):

```yaml
name: nf-min-port
on: push
jobs:
  smoke:
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo 'require("./no-such-module")' > server.js      # planted bug: the server does not start
          PORT=3917 node server.js > server.log 2>&1 &
          curl -sf --retry 5 --retry-connrefused --retry-delay 1 http://localhost:3917/
  versions:
    runs-on: ubuntu-latest
    strategy: { fail-fast: false, matrix: { v: [1, 2] } }
    steps:
      - run: |
          node -e 'require("http").createServer((q, r) => r.end("v${{ matrix.v }}")).listen(3918)' &
          sleep 2; test "$(curl -s localhost:3918)" = v${{ matrix.v }}
          sleep 3
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51388700032: `smoke` fails (the server does not start, planted), both `versions` legs pass. Nothing else listens on a runner.

**Actual (lci):**

| state of the machine | `smoke` | `versions (1)` | `versions (2)` |
|---|---|---|---|
| nothing listens | failure | success | success |
| the dev server of the user listens on 3917, `--isolate` | **success** | success | success |
| `--isolate --parallel 2` (2 of 2) | failure | success | **failure** (leg 2 talks to the server of leg 1) |

`warnings` is empty in each run. The first case is common: the user has `npm run dev` on 3000 or 5173 while lci runs, and the CI job starts its server on the same port. The end-to-end tests then test the working copy or an old build, not the commit. In the second case a test that does not check the version is a false green.

**Design:** steps are host processes, so they share the network of the machine; that is known. But the README ("Known limits") names OS, tools and services, not ports, and `docs/getting-started.md` says that green means "at this commit". #1016 is the same collision for service containers, where docker at least reports it. Two possible signs:

- at the start of a run, compare the ports in the `run:` scripts and `env:` (`localhost:3917`, `PORT=3917`, `--port 3917`) with the listening sockets of the machine, and add a warning that names the port and the process;
- after a step that failed or that left a background process, name `EADDRINUSE` / "Address already in use" in its output.

A line about ports next to `parallel:` in the README helps too.

**Repro**

```sh
git clone -q -b fx/nf-min-port https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-port
python3 -m http.server 3917 & 
lci run --json --no-cache --isolate --job smoke     # ok: true
kill %1
lci run --json --no-cache --isolate --parallel 2    # versions (2) fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 was not run; it starts steps as host processes too.

## 7. (enhancement) Exported variables and the `~/.npmrc` of the user change results, also with --isolate and --hosted: `DATABASE_URL`, `DISPLAY` and `legacy-peer-deps=true` give false greens, `NODE_ENV=production` a false red; lci does not name them

- Key nf7. OS: linux.
- Duplicate check: `dd.py`, findings/issues-*.json, no match.

Minimal workflow (fixture `nf-min-hostenv`):

```yaml
name: nf-min-hostenv
on: push
jobs:
  config:                         # planted bug: DATABASE_URL is not set in the workflow
    runs-on: ubuntu-latest
    steps:
      - run: node -e 'if (!process.env.DATABASE_URL) throw Error("DATABASE_URL is not set")'
  peer:                           # planted bug: conflicting peer dependencies
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci --no-audit --no-fund
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cd b && npm ci --no-audit --no-fund && npx --no-install json5 --version
  headed:                         # planted bug: a visible browser window without xvfb-run
    runs-on: ubuntu-latest
    steps:
      - run: timeout 20 ${CHROME_BIN:-google-chrome} --no-sandbox --user-data-dir=$RUNNER_TEMP/p --remote-debugging-port=9377 about:blank & sleep 6; curl -sf localhost:9377/json/version
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51388710087: `config`, `peer` and `headed` fail (planted), `build` passes. lci with a clean environment gives the same.

**Actual (lci run --isolate) with these settings of a developer:**

| setting | job | GitHub | lci |
|---|---|---|---|
| `DATABASE_URL` exported (direnv, `.envrc`, shell profile) | `config` | failure | **success** |
| `legacy-peer-deps=true` in the user `.npmrc` | `peer` | failure (`ERESOLVE`) | **success** |
| `NODE_ENV=production` exported | `build` | success | **failure** (npm leaves the dev dependencies out) |
| `DISPLAY` (any desktop) | `headed` | failure (no display) | **success** |

`warnings` and `gaps` are empty. `--hosted` gives the same for the first three; its `DISPLAY` case was not tested. A `DATABASE_URL` of the user is also a danger: a test job that resets its database then resets the development database.

**Design:** ADR 0032 puts the host environment below the environment of the workflow on purpose, and the home folder is the real one (ADR 0087). So this is a request, as for the global git config (#1079). The README does not name it under "Known limits". Possible signs:

- a warning for the variables that a runner never has and that change results when they are set: `NODE_ENV`, `NODE_OPTIONS`, `DISPLAY`, `DATABASE_URL`, `PORT`, and each variable that a `run:` script or a tracked `.env*` file names and the workflow does not set;
- for `npm ci` and `npm install`, a warning that names `legacy-peer-deps`, `force`, `omit`, `ignore-scripts` and `engine-strict` in the user npmrc;
- with `--hosted`, which stands for a GitHub-hosted runner, an environment of only PATH, HOME, the locale, the proxy variables and what lci sets.

**Repro**

```sh
git clone -q -b fx/nf-min-hostenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nf-min-hostenv
lci run --json --no-cache --isolate                                    # config, peer and headed fail
echo legacy-peer-deps=true > ../rc
DATABASE_URL=x NODE_ENV=production NPM_CONFIG_USERCONFIG=$(realpath ../rc) lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes `config` with the variable too.

## Fixtures

Modes: S shared, I `--isolate`, P `--isolate --parallel 2`, U uid 1000, H `--hosted`. "match" = same job results and `DIFF::` lines, or a difference explained below.

| fixture | GitHub run | lci |
|---|---|---|
| nf-front (vite, vitest, jsdom, snapshots, preview server, artifacts with dotfiles) | 51385992051 | S match, P twice match, U P match |
| nf-api (WSGI API, gunicorn, composite action that leaves a server, contract tests) | 51385996471 | finding 2; P: port shared by two jobs (finding 6) |
| nf-ws (WebSocket and server-sent events, background step, hung client, timeout) | 51386005398 | S, I match but `[::1]` (this container has no IPv6) |
| nf-tls (own CA, client certificate, NODE_EXTRA_CA_CERTS, SSL_CERT_FILE, expired certificate) | 51386012592 | I match; S and U: curl reads the CURL_CA_BUNDLE of this container |
| nf-edge (reverse proxy over unix sockets, concurrently, start-server-and-test, wait-on) | 51386018231 | I match; S: a socket file of the first job stays in the shared work tree (documented limit) |
| nf-e2e (Playwright, 3 shards, retries, axe, blob reports, merge job, report in the summary) | 51387201179 | S match but a new baseline of shard 2 is seen by shard 3 (documented limit), P twice match, H U match; I U: finding 5. Annotations equal but for path and time |
| nf-full (node:sqlite, seed data, WAL files as artifact, time zone) | 51387209528 | S, P twice match |
| nf-shapes (hung browser with timeout and retry, vite/esbuild/webpack dev servers, 1500 small files and special names, redis service with a host server) | 51388605632 | S match; U P without docker: a race of the fixture in `dev-servers` |
| nf-nginx (nginx container before two host servers) | 51392261238 | S, P match |
| nf-karma (Karma with CHROME_BIN, coverage threshold, size budget action) | 51392271028 | S, P match |
| nf-asgi (FastAPI, uvicorn --reload, unix socket in RUNNER_TEMP, SSE, WebSocket, OpenAPI contract) | 51392278088 | S, P match |

## Ruled out

- A git-ignored `.env.local`, a stale `dist/` and `node_modules/.vite`: shared mode sees ignored files (README, ADR 0037, ADR 0071).
- `sudo server &` of a normal user: lci cannot signal a process of root, so it may stay after the run. Not verified: no passwordless sudo here.
- Step `timeout-minutes: 0.2` is no limit; not compared with GitHub.

## Filing (orchestrator)
- nf1-nf7 are #1092-#1098, all repeated. nf1 case 3 also happened in my repeat: `is-ci` went into the Node of the machine (removed). nf-min-tmppath: the clone for the shared control must not be below /tmp or /var/tmp (the pattern is `/tmp/`).
