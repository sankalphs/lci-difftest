# MC: codebases whose CI decides by history, by numbers or by a database (Linux)

lci main e0abca6, Ubuntu 24.04, git 2.43.0, Docker 29. Every finding was also run with 5b2d0a9: none is "(main only)".

## mc1. A commit that is already pushed: `github.event.before` is the commit itself and `commits` is empty, so jobs that test only what the push changed test nothing: `lci run` is green and `lci status` says "ready" for a broken commit (false green)

Minimal workflow (fixture `mc-min-pushedrange`):

```yaml
on: push
jobs:
  changed:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - env:
          BEFORE: ${{ github.event.before }}
          CREATED: ${{ github.event.created }}
        run: |
          if [ "$CREATED" = true ]; then list=$(ls -d core docs)
          else list=$(git diff --name-only "$BEFORE" "$GITHUB_SHA" | cut -d/ -f1 | grep -xE 'core|docs' | sort -u || true); fi
          echo "DIFF::tested=$(echo $list)"
          for p in $list; do echo "test $p"; sh $p/test.sh; done      # core/test.sh fails (planted)
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51459243094 (`failure`): `before_is_after=false`, `tested=core docs`. The event of a push has the tip before that push, so the changed packages are tested.

**Actual (lci):** two commits, "good" (on `origin/main`) and "break core":

| state | exit | `before == after` | tested | job |
|---|---|---|---|---|
| before `git push` | 1 | false | core | failure |
| after `git push` (`origin/main` is HEAD), `lci run` | **0** | **true** | nothing | success |
| the same, `lci run --rerun last` | **0** | **true** | nothing | success |
| the same, `lci run --isolate` | **0** | **true** | nothing | success |

After it `lci status` says `post   ready`, although the run before the push failed for the same commit. `warnings` is empty. Seen in the same state with a commit that breaks a package: `turbo run test --affected` with `TURBO_SCM_BASE: ${{ github.event.before }}`, `nx affected --base=${{ github.event.before }}` and `jest --changedSince=${{ github.event.before }}` run no test and pass. `github.event.commits` is empty too: a job with `if: contains(join(github.event.commits.*.message, ' '), '[e2e]')` runs before the push and is skipped after it.

**When it happens:** push first, then `lci run` and `lci post` for the status; a clone of a pushed branch; a second run after the push to look at a failure of GitHub.

**Design:** ADR 0023 has the rule for `paths:` ("An empty diff is unknown, not no-match: a re-run of an already pushed commit must not drop path-filtered workflows"), so the workflow runs, but its steps get the empty range. ADR 0108 calls `--rerun` a rerun; by the GitHub docs a rerun uses the commit and ref of the first event (a rerun was not made for this report).

**Likely cause:** `internal/git/git.go` `PushRange`: `before` is `refs/remotes/<remote>/<branch>` also when that is HEAD. Possible: take the value before the last push from the reflog (`refs/remotes/origin/main@{1}`, entry `update by push`), keep the range of the first run in the run record for `--rerun`, and else warn that the push range is empty.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository
bash fixtures/mc-min-pushedrange/repro.sh /tmp/mc1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## mc2. (enhancement) A run with uncommitted changes does not say so: `git diff $BEFORE $SHA` and `nx affected` do not test the edit, a file without `git add` passes (false green), `git diff --exit-code` after a generator fails (false red)

Minimal workflows (fixtures `mc-min-dirtytree` and `mc-min-gendiff`):

```yaml
on: push
jobs:
  changed:           # tests the packages that `git diff --name-only $BEFORE $GITHUB_SHA` lists, all for a new branch
    ...              # core/test.sh fails: the planted edit
  helper:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: sh docs/build.sh       # calls docs/helper.sh, which was never added to git
  generated:         # mc-min-gendiff
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: tr a-z A-Z < schema.txt > generated.txt      # code generator
      - run: git diff --exit-code                         # is the committed file up to date?
```

**Expected (GitHub, the edits committed and pushed):** https://github.com/sankalphs/lci-difftest/actions/runs/51460320733: `changed` fails (`tested=core docs`) and `helper` fails (no `docs/helper.sh`). https://github.com/sankalphs/lci-difftest/actions/runs/51461509970: `generated` passes.

**Actual (lci):** the edit of `core/test.sh` (and of `schema.txt` with its new `generated.txt`) is not committed, `docs/helper.sh` is untracked, `origin/main` is one commit behind HEAD:

| job | GitHub | `lci run` | `lci run --isolate` |
|---|---|---|---|
| `changed` | failure | **success** (`tested=docs`) | **success** (`tested=docs`) |
| `helper` | failure | **success** | **success** |
| `generated` | success | **failure** | **failure** |

In the green runs `ok` is true, `parity` is `complete`, `warnings` is empty and the text output has no word about the changes. Only `result.cache.off: dirty-tree` and, with `--isolate`, a line in the log of the checkout step hint at it. After `git commit -a` the job `changed` fails and `helper` is still green, as the file is still untracked. `nx affected -t test --base=<before> --head=HEAD` also passes without a test for an uncommitted edit; `turbo --affected` and `jest --changedSince` do see edits.

**Design:** ADR 0121 says that lci tests what the user sees and that the changes stay uncommitted, and the guard refuses a dirty tree, so no wrong status is posted. So this is a request. #1203 is the same gap for the `paths:` filter of a workflow. Possible:

- a warning for each run on a dirty tree that names the first files, the untracked ones by themselves ("not in git: docs/helper.sh");
- with `--isolate`, commit the copied tree in the clone of the leg (a child of HEAD) and give its SHA as `github.sha` / `event.after`: then the commit range, `git diff --exit-code` and `git ls-files` are as after the push.

**Likely cause:** `internal/shims/fresh.go` (the copied changes go back to "uncommitted"), `internal/cli/cmd_run.go` (`dirtyRunWarning` is only for changes that the run made).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository
bash fixtures/mc-min-dirtytree/repro.sh /tmp/mc2
git clone -q -b fx/mc-min-gendiff https://github.com/sankalphs/lci-difftest.git r && cd r
echo 'users carts' > schema.txt; echo 'USERS CARTS' > generated.txt
lci run --json; lci run --json --isolate       # exit 1; GitHub is green when both files are committed
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## mc3. (enhancement) Shared mode: a tool cache of an earlier run in the repository folder (`.turbo`, `.nx`, `.testmondata`, a sqlite file) lets a broken commit pass, without a warning, and `lci status` says "ready" (false green)

Minimal workflow (fixture `mc-min-stalecache`); `.turbo` and `.testmondata*` are in `.gitignore`:

```yaml
on: push
jobs:
  turbo:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm ci --no-audit --no-fund
      - run: npx turbo run test          # the test reads ../../shared/config.json, which is outside its package
  testmon:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q pytest==8.3.4 pytest-testmon==2.1.3
      - run: pytest --testmon py || { rc=$?; [ $rc = 5 ] && exit 0; exit $rc; }      # the test reads py/config.json
```

The commit changes a value in the two JSON files, so both tests fail. turbo and testmon do not see such an input; on GitHub that does not matter, as there is no cache.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51459251486: `turbo` and `testmon` fail.

**Actual (lci):** the commit before it was tested with `lci run`, then the broken commit:

| command | exit | `turbo` | `testmon` | warnings |
|---|---|---|---|---|
| `lci run --no-cache` | **0** | **success** (cache hit) | **success** (no test selected) | none |
| `lci run --no-cache --isolate` | 1 | failure | failure | none |

`lci status` after the first command: `post   ready`. The leg cache has no part in it.

Also seen in the shared workspace: `nx run-many -t test` with `.nx/`; a Django job with `db.sqlite3` in the repository has 4 rows in the second run where GitHub has 2 (https://github.com/sankalphs/lci-difftest/actions/runs/51460700398, fixture `mc-db3`); `coverage combine` takes a `.coverage` file that another run left (4 files, GitHub 3; https://github.com/sankalphs/lci-difftest/actions/runs/51459644133, fixture `mc-gates`).

**Design:** the shared workspace is ADR 0030 / 0091, and the README says that a file of one job is there in the next job. This is about a file of an earlier run: it hides the bug in the very job that made it, and nothing says so. The warning that exists (`jobs left ignored files in the shared workspace`) comes only when the run failed and only for files that are new in this run, so it is silent in the case that matters.

**Possible:** in a green shared run, name ignored files that were there before the run and that a known tool reads as a result cache (`.turbo/`, `.nx/`, `.testmondata`, `.eslintcache`, `*.tsbuildinfo`, `.coverage*`, `*.sqlite3`) and point to `--isolate`; or let `lci status` / `lci post` ask for an isolated run when such files exist.

**Likely cause:** `internal/cli/cache.go` `leftFilesWarning` and its call in `internal/cli/cmd_run.go` (`!res.OK`, only `after` minus `before`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository
bash fixtures/mc-min-stalecache/repro.sh /tmp/mc3
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## mc4. Shared mode: `git fetch --depth=1 origin main` in a step turns the full clone of the user into a shallow one, for good and without a message: `git log`, `git describe` and `git blame` lose the history, and later jobs and runs fail (false red)

Minimal workflow (fixture `mc-min-shallowclone`):

```yaml
on: push
jobs:
  changed:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: |
          git fetch --no-tags --depth=1 origin main       # the usual step before "test only what changed"
          git diff --name-only FETCH_HEAD HEAD
  version:
    runs-on: ubuntu-latest
    needs: changed
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: test "$(git rev-parse --is-shallow-repository)" = false     # as tools that refuse a shallow clone do
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51459657098: both jobs pass. Each job has its own clone, and it is gone after the job.

**Actual (lci run, default mode):** `version` fails, and the repository of the user has changed:

| | before `lci run` | after |
|---|---|---|
| `git rev-parse --is-shallow-repository` | false | **true** |
| `git rev-list --count HEAD` | 6 | **2** |
| `git describe` | `v1.0-4-g4602777` | **`fatal: No tags can describe ...`** |

It stays so: the next shared run fails in the same way. `warnings` is empty in every run. The user gets the history back only with `git fetch --unshallow` (checked), when he finds the cause. With `--isolate` both jobs pass and the clone of the user does not change.

**Design:** #1074 has the other traces of a job in the repository (commit, tag, config, worktree); there the user can see a new commit or tag. Here a step that only reads takes the history away. ADR 0040 says that checkout fetches nothing, not that a fetch of a step works on the clone of the user.

**Likely cause:** the steps run in the work tree with the real `.git`, and nothing compares it before and after. Possible: check `.git/shallow` at the end of a leg and restore it (the objects are still there: without the file the clone has its 6 commits and `git describe` works again), or warn and name `git fetch --unshallow`; and let `gitwarn.go` name `git fetch --depth` in the shared mode.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository and a local bare remote
bash fixtures/mc-min-shallowclone/repro.sh /tmp/mc4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## mc5. Shared mode: `origin/<branch>` of the pushed branch is the old tip or missing; on GitHub it is the tested commit: a "skip if not the newest commit" guard skips the job (false green), `git merge-base --is-ancestor $GITHUB_SHA origin/main` fails (false red)

Minimal workflow (fixture `mc-min-originself`):

```yaml
on: push
jobs:
  latest-only:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: |
          tip=$(git rev-parse --verify -q "origin/$GITHUB_REF_NAME" || echo none)
          if [ "$tip" != "$GITHUB_SHA" ]; then echo "a newer commit is there: skip the release check"; exit 0; fi
          echo "DIFF::check=ran"; exit 1        # planted bug in the release check
  on-branch:         # release only commits of the branch
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: git merge-base --is-ancestor "$GITHUB_SHA" "origin/$GITHUB_REF_NAME"
  changed:           # depth 1: actions/checkout makes origin/<branch> here too
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git branch -r --contains HEAD | grep -q "origin/$GITHUB_REF_NAME"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51460314305. **Actual (lci run before the push):**

| job | GitHub | lci, `origin/<branch>` at the old tip or missing | lci --isolate |
|---|---|---|---|
| `latest-only` | failure (`check=ran`) | **success** (skipped) | failure |
| `on-branch` | success | **failure** (exit 1; 128 `Not a valid object name` for a new branch) | success |
| `changed` | success | **failure** | success |

`warnings` is empty. The same ref is the base of `turbo --affected`, `nx affected` and `git diff origin/main...HEAD` in a push to `main`: on GitHub that range is empty (a common bug of such workflows: nothing is tested after a merge), in lci it holds the commits of the push, so lci does not show it.

**Design:** ADR 0040 says that the checkout shim fetches nothing and changes nothing in the shared workspace, and the README names the history and the identity as the differences. This ref is not named, and the job gets no warning. #976 is the opposite case (`--isolate`, a branch that is not the pushed one).

**Likely cause:** `internal/shims/checkout.go` leaves the refs of the user as they are; the isolated checkout (`internal/shims/fresh.go`) writes `refs/remotes/origin/<branch>` at the tested commit. The ref of the user must not move, so possible is a warning when a `run:` script reads `origin/<branch>` or `origin/$GITHUB_REF_NAME` of the pushed branch in the shared mode, with the hint `--isolate`.

**Repro**

```sh
git clone -q -b fx/mc-min-originself https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mc-min-originself
lci run --json --no-cache               # latest-only: success, the others fail
lci run --json --no-cache --isolate     # as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## mc6. Service containers are named after the service id, not the image: `docker ps --filter name=postgres` finds nothing for `db: {image: postgres:16}` (false red), or it finds the postgres of the developer and the step writes into that database

Minimal workflow (fixture `mc-min-svcname`):

```yaml
on: push
jobs:
  by-image:             # the service id is `db`, the image is postgres
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:16-alpine
        env: {POSTGRES_PASSWORD: pw}
        options: --health-cmd pg_isready --health-interval 2s --health-retries 10
    steps:
      - run: docker exec "$(docker ps -q --filter name=postgres)" psql -U postgres -c 'create table t (id int)'
  by-id:                # the service id is `postgres`, the image has another name
    runs-on: ubuntu-latest
    services:
      postgres:
        image: redis:7-alpine
    steps:
      - run: docker exec "$(docker ps -q --filter name=postgres)" true
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51460688093: `by-image` passes (1 container found), `by-id` fails (0 found). The runner puts the name of the image, not the id of the service, into the container name (in this run `<32 hex>_postgres16alpine_<6 hex>` and `<32 hex>_redis7alpine_<6 hex>`).

**Actual (lci):**

| containers of the user | `by-image` | `by-id` |
|---|---|---|
| none | **failure**: 0 found, `invalid container name or ID: value is empty` | **success**: 1 found |
| `myapp-postgres-1` (a dev database) runs, `--isolate` | success, but **the table `t` is in the dev database** | failure (2 found) |

In the second row the step used the only container that matches, the one of the user. With a `psql ... -c 'drop schema public cascade'` or a restore of a dump in that place, the development data is gone, and the run is green.

**Likely cause:** `internal/executor/docker.go` `startContainers`: `--name` is `lci-<id>-<service id>`. The network already has GitHub's name (`github_network_<hex>`). The runner's form `<hex>_<image without punctuation>_<hex>` gives the same result as GitHub for the filter; the filter can then still match a container of the user as well, but the step gets two ids and fails instead of writing into the wrong one.

**Repro**

```sh
git clone -q -b fx/mc-min-svcname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mc-min-svcname
lci run --json --no-cache                       # by-image fails, by-id passes
docker run -d --name myapp-postgres-1 -e POSTGRES_PASSWORD=pw postgres:16-alpine     # the dev database
lci run --json --no-cache --isolate             # by-image passes
docker exec myapp-postgres-1 psql -U postgres -c '\dt'       # table t
docker rm -f -v myapp-postgres-1
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## mc7. Shared mode: the local `main` of the user is in the way of steps that make one: `git branch --track main origin/main` fails with "already exists" (false red), and `git fetch origin +main:main` moves it, so unpushed commits leave the branch

Minimal workflow (fixture `mc-min-localmain`):

```yaml
on: push
jobs:
  track:                    # makes a local main as the base of `nx affected`
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: git branch --track main origin/main
  fetch:                    # the same with a fetch, for `turbo --affected`
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git fetch --no-tags origin +main:main
```

**Expected (GitHub, a push of a feature branch):** https://github.com/sankalphs/lci-difftest/actions/runs/51461502680: both jobs pass. actions/checkout makes only the branch of the push.

**Actual (lci):** the user is on `feat`; his local `main` has the commit "c2" that is not pushed:

| command | `track` | `fetch` | local `main` after it |
|---|---|---|---|
| `lci run --isolate` | success | success | c2 |
| `lci run` | **failure**: `fatal: a branch named 'main' already exists` | success | **c1** (the remote tip) |

After the shared run "c2" is on no branch, only in the reflog. `warnings` is empty, and the text output names neither the branch nor the reason. Almost every developer has a local `main`, so `track` is red in each shared run.

**Design:** #1074 has the traces of a release job (commit, tag, config). It does not have a branch of the user that a step moves back, nor a failure in the first run because of the branches that the user already has.

**Likely cause:** the steps run in the work tree with the real `.git` (ADR 0030); `internal/cli/cmd_run.go` compares only the files. Possible: compare `for-each-ref refs/heads` before and after a shared run and name a moved branch with its old SHA; add `git branch --track`, `git branch -f` and a fetch with `:<branch>` to the checks of `gitwarn.go` with the hint `--isolate`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository and a local bare remote
bash fixtures/mc-min-localmain/repro.sh /tmp/mc7
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

**Duplicate check:** titles of all findings/issues-*.json and dd.py; nearest issues are named in the text.

## Comment candidates
- `mc_c1060.md`: Testcontainers `.withReuse()` keeps the old database (`mc-min-tcreuse`).
- `mc_c1097.md`: a service without `ports:` and a redis of the developer on localhost (`mc-min-noports`).
- `mc_c1147.md`: `jest --changedSince=origin/main` in a shallow checkout gets no warning (`mc-min-changedsince`).
- `mc_c1074.md`: a comparison with the base commit leaves the user on a detached HEAD (`mc-min-benchbase`).

## Fixtures

| fixture | GitHub run | lci (harness, shared mode) |
|---|---|---|
| mc-db | 51458719195, 51458716944 | MATCH (`pg.yml` has `job.services` in a job `env:`: both refuse the file; no `timeout-minutes`, see Rule slips) |
| mc-db2 | 51459236528 | 1 diff: init scripts from the workspace (#1013), also with --isolate |
| mc-db3 | 51460700398 | MATCH (second shared run: 4 sqlite rows, see mc3) |
| mc-db4 | 51463484039 | known only: no `always()` step after an unhealthy service (#1009). `tuned` fails on both sides (label with a blank) |
| mc-db5 | 51463645049 | known only: `ports[5432]` mapped twice (#1025), empty env value (#1024); no IPv6 port in this container (environment) |
| mc-gates | 51459644133, 51459644154 | files of other legs in the shared workspace (README, ADR 0091); `tput cols` (TERM of the user); --isolate: only `tput` |
| mc-min-pushedrange | 51459243094 | MATCH in the harness (new branch), diff by hand: mc1 |
| mc-min-dirtytree | 51460320733 | MATCH committed, diff uncommitted: mc2 |
| mc-min-gendiff | 51461509970 | MATCH committed, diff uncommitted: mc2 |
| mc-min-stalecache | 51459251486 | MATCH in a new clone, diff in the second run: mc3 |
| mc-min-shallowclone | 51459657098 | diff: mc4 |
| mc-min-originself | 51460314305 | diff: mc5 |
| mc-min-svcname | 51460688093 | diff: mc6 |
| mc-min-localmain | 51461502680 | MATCH in the harness (no local main), diff by hand: mc7 |
| mc-min-tcreuse | 51462339822 | MATCH in the first run, diff with a container of an earlier run: comment #1060 |
| mc-min-noports | 51461893856 | MATCH, diff with a redis on the host: comment #1097 |
| mc-min-changedsince | 51462639644 | both fail in the harness (orphan branch), diff by hand: comment #1147 |
| mc-min-benchbase | 51462889244 | MATCH in the result, the repository of the user changes: comment #1074 |

## What matched
- Databases as services: postgres 15 and 16, mariadb 11, redis 7, mongo 7: server settings (`max_connections`, time zone, collation, sql_mode, `ssl`, ...), health checks, `ports[5432]` and `ports['5432']`, dynamic and fixed ports, `docker exec` by id, `docker run --network ${{ job.services.x.network }}`, network aliases, mounts and shm size, advisory locks, 90 connections, `TZ` of the service.
- Service settings (`mc-db4`, `mc-db5`): `command:` with `-c` options and quotes, `--tmpfs`, `--shm-size`, `--memory`, `--ulimit`, `--hostname`, labels, health start period, passwords with quotes, `$`, `%` and backslashes, YAML numbers and booleans as env values, an empty `image` for the sqlite leg, a service that exits at once.
- alembic, Django (sqlite and postgres, `test --parallel 2`, `makemigrations --check`), knex on mariadb, golang-migrate through the Go proxy, SQL migrations by `psql`: the same planted bugs are found.
- `--parallel 2`, `--isolate --parallel 3` with two database versions: no mix between legs. No volume left behind by services.
- Gates: coverage.py `fail_under`, parallel mode and `combine` over three pytest-split legs with artifacts, pytest-rerunfailures, junit merge, vitest shards with blob reports and `--merge-reports`, c8 and nyc thresholds, jest does not write a new snapshot (CI), size limit, `go test -race -coverprofile` with a threshold: with --isolate, `--parallel 3` and `--failed` as on GitHub.
- An isolated run does not see `.turbo`, `.nx` or `.testmondata`, and does not take the pass of a shared run from the leg cache.

## Ruled out
- A database at a literal `/tmp/x.db` stays for the next run: ADR 0030 names a literal `/tmp` path as shared.
- `reuse: [duplicate-legs]` with `strategy.job-index` shards: ADR 0072 excludes jobs that read `strategy` (read, not run).

## Rule slips
- `mc-db` was published without `timeout-minutes` (each job ended in under 2 minutes); all later fixtures have it.
- Two cases of `findings/mc.md` started a redis on 127.0.0.1:6379 and a container `dt-mc-myapp-postgres-1` for some seconds; both are removed. The first draft of `mc-min-noports` had `FLUSHALL`; it was changed to `PING` before any run.

## Leftovers
- Branches `fx/mc-*` (all fixtures above). No tags.
- Images: `mongo:7` and `postgres:15-alpine` were pulled for this round and removed. No container, network or volume is left.

## Not verified
- `HEAD^1` of `--event pull_request` (GitHub tests the merge commit): needs a pull request, which the rules forbid.
- A rerun on GitHub keeps `github.event.before` (mc1): from the GitHub docs, no rerun was made.
- dorny/paths-filter and tj-actions/changed-files: third-party actions are left out by the owner; only their git commands were used.
- lerna, pnpm filters, `vitest --changed`, pytest-picked, cargo and Go package lists, cargo llvm-cov, flyway, liquibase, prisma, eslint, mypy, ruff and tsc caches: not run.
- `sudo systemctl start postgresql` (the database of the runner image): changes the machine, not run.

## Filing (orchestrator)
- mc1-mc7 are #1228-#1234; comments on #1060, #1074, #1097, #1147. All repro scripts and the comment cases were repeated on e0abca6 and 5b2d0a9. Not repeated: nx, Django and coverage rows of mc3, the dirty-tree row of mc_c1074.
- Remove the Testcontainers container (label org.testcontainers=true) between builds, or the next run takes it.
