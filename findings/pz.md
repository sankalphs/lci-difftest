# PZ: container jobs, services and docker actions together with result reuse, isolation, cancel and state, lci main e0abca6

Linux only (Ubuntu 24.04 host, Docker 29.10.1). Every expected value is from GitHub. `findings/pz_write.py` writes this file and `issues-pz.json`.

## 1. At the end of a leg with a job container or docker step, lci runs `chown -R` on the whole repository of the user, also with --isolate: a git-ignored database folder of a dev container (`./pgdata`) gets another owner and the running database breaks

- Key pz1. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-ctrchown`):

```yaml
on: push
jobs:
  container:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
      - run: echo hello
  docker-step:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker://alpine:3.20
        with: {args: echo hello}
```

`compose.yml`:

```yaml
services:
  db:
    image: postgres:16-alpine
    environment: {POSTGRES_PASSWORD: dev}
    volumes: ['./pgdata:/var/lib/postgresql/data']
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51279229816: green. The workflow does not touch `pgdata/`. lci must not change files that the workflow did not write.

**Actual (lci, run by a normal user):** the run is green, but afterwards all files of the repository belong to the user (uid 1000), also the git-ignored folder `pgdata/`, which the postgres container of the developer owns (uid 70, mode 700). The database that runs beside it stops working:

```
FATAL:  could not open file "global/pg_filenode.map": Permission denied
```

| run | owner of `pgdata` before | after |
|---|---|---|
| job `container` | 70 | 1000 |
| job `docker-step` | 70 | 1000 |
| job `container`, `--isolate` | 70 | 1000 |
| job `docker-step`, `--isolate` | 70 | 70 |

With `--isolate` it happens in the runs in which the container job works (see #1028).

**Second effect, false red** (fixture `pz-min-parchown`, green on GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51279246632): with `--parallel 2` and no `--isolate`, the first leg that ends takes the files of a leg that still runs. Leg 2 runs `initdb` as `postgres` and starts the server later; 4 of 4 clean runs failed:

```
pg_ctl: could not open PID file "/__w/.../pg2/postmaster.pid": Permission denied
```

**Third effect:** `chown` also sets the ctime of every file of the repository, so git must read all files again at the next `git status`.

**Likely cause:** `internal/executor/docker.go` `dockerState.close` runs `chown -R <uid>:<gid>` on every mount of the job container. `jobMounts` holds the workspace and, for an isolated leg, also `spec.Root` (the repository of the user, mounted for the object store). `RunImage` records the same `chown -R` for `imageMounts`. Only files that the leg wrote should change: for example only files of uid 0 (`find <mount> -uid 0 -exec chown -h ...`) that did not exist at the start, and never `spec.Root` of an isolated leg, which could be mounted read-only.

Not tested, from the source only: with rootless Docker or `userns-remap`, uid 1000 in the container is another uid on the host, so this `chown -R` would give the whole repository to a uid that is not the user.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-ctrchown https://github.com/sankalphs/lci-difftest.git r && cd r
docker compose up -d; sleep 5; sudo stat -c "%u %n" pgdata    # 70
lci run --json --no-cache --job container
stat -c "%u %n" pgdata                                       # your uid
docker compose exec db psql -U postgres -c "select 1"        # FATAL: ... Permission denied
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. `docker compose` steps use the compose project of the developer, also with --isolate: `docker compose down -v` in a workflow deletes the local dev database volume, and the tests run against the dev data

- Key pz2. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-devdb`):

```yaml
on: push
jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker compose up -d
      - run: |
          sleep 1
          echo "DIFF::users=$(docker compose exec -T db redis-cli dbsize)"
          docker compose exec -T db redis-cli set user:1 ann
          test "$(docker compose exec -T db redis-cli dbsize)" = 1
      - if: always()
        run: docker compose down -v
```

`compose.yml`:

```yaml
services:
  db:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes: ['data:/data']
volumes: {data: {}}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51279237682: green with `DIFF::users=0`; the job has its own empty database.

**Actual (lci):** compose takes the project name from the folder name. The workspace of lci has the same folder name as the repository, also with `--isolate` (`<slot>/w/<repo>`), so the steps get the project that the developer started with `docker compose up` in the repository:

- `docker compose up -d` in the workflow says `Container ...-db-1 Running` and the steps read and change the data of the developer (false red here: the database is not empty; a test that runs `flushall` or drops tables does it to the dev data).
- The usual last step `docker compose down -v` removes the dev container and its volume. After the run the local data is gone:

```
 Volume shop_data Removed
 Network shop_default Removed
```

Seen in a shared run and in a run with `--isolate`. lci gives no warning.

**When it happens:** each repository with a compose file that is used for development and in CI, which is a very common setup.

**Likely cause:** `internal/runner/env.go` / `internal/executor/local.go` set per-leg values for `RUNNER_TEMP` and `TMPDIR`, but nothing for compose. A leg could get its own project name (`COMPOSE_PROJECT_NAME=lci-<leg id>`, unless the workflow or the host sets it), and lci could remove what is left of that project at the end of the leg (see the issue about docker objects that stay). A `name:` in the compose file is weaker than the variable, so that case is covered too; `container_name:` is not.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-devdb https://github.com/sankalphs/lci-difftest.git r && cd r
docker compose up -d && sleep 1 && docker compose exec db redis-cli set user:dev bob
lci run --json --no-cache --isolate
docker volume ls | grep data      # the volume of the dev project is gone
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. Containers, compose projects, networks and images that steps make with the docker CLI stay for the next leg, job and run: `docker compose up` tests the old image (false green), `docker run --name` and `docker network create` fail (false red), an image of another job is found (false green)

- Key pz3. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-compose`):

```yaml
on: push
jobs:
  e2e:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {version: ['1', '2']}}
    env: {VERSION: '${{ matrix.version }}'}
    steps:
      - uses: actions/checkout@v4
      - run: docker compose up -d
      - run: |
          docker compose exec -T web cat /version
          echo "DIFF::v=$(docker compose exec -T web cat /version)"
          docker compose exec -T web sh /selftest.sh
  names:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {suite: [unit, api]}}
    steps:
      - run: docker network create ci-net
      - run: docker run -d --name ci-redis --network ci-net redis:7-alpine
      - run: docker run --rm --network ci-net redis:7-alpine sh -c 'sleep 1; redis-cli -h ci-redis ping'
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t pz-myapp:ci app
  smoke:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: docker run --rm pz-myapp:ci sh -c 'echo started'
```

`compose.yml`:

```yaml
name: pz-shop
services:
  web:
    build:
      context: app
      args:
        VERSION: ${VERSION}
```

`app/Dockerfile`:

```yaml
FROM alpine:3.20
ARG VERSION
RUN echo "$VERSION" > /version
COPY selftest.sh /
CMD ["sleep", "600"]
```

`app/selftest.sh` fails on purpose for version 2.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51276681647: each job has a new machine. `e2e (2)` fails (`DIFF::v=2`), both `names` legs are green, `smoke` fails with exit code 125 (the image `pz-myapp:ci` was built in another job).

**Actual (lci):**

| leg | GitHub | lci | why |
|---|---|---|---|
| `e2e (2)` | failure, version 2 | **success**, version 1 | `docker compose up -d` finds the container of leg 1 (`Running`) and builds nothing |
| `names (api)` | success | **failure** | `network with name ci-net already exists` |
| `smoke` | failure | **success** | the image of job `build` is in the local docker |

The same happens from run to run, which is worse: after a commit that breaks the app, `docker compose up -d` in the next `lci run` still uses the image and the container of the last run, and the end-to-end test is green for code that was never built. `--no-cache` and `--isolate` do not change this. A cancelled run leaves the container of a foreground `docker run --name x` too, so the next run finds the name in use.

With `--parallel 2` legs also overwrite the tags of each other: `docker build -t app:test --build-arg V=${{ matrix.v }}` and then `docker run app:test` gave version 1 in leg 2 (one run, with `--isolate`).

After the run the containers, networks and images are still there and hold their ports.

**Likely cause:** `internal/executor/local.go` `Close` kills the processes of a leg and `docker.go` `close` removes only the containers and the network that lci made. Nothing removes, or reports, what the docker CLI of a step made. ADR 0081 and the docs do not name this limit. Possible: read `docker events` (or compare `docker ps -a`, `network ls`, `volume ls` and the image tags) for legs that run `docker`, remove what the leg made at its end, or at least add a warning to the result and run legs with `docker` commands one at a time.

Related: #1015 (named volumes of services), #1014 (`options: --name`); both are about containers that lci starts.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-compose https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache    # e2e (2) and smoke are green, names (api) is red
docker compose -p pz-shop down -v --rmi local; docker rm -f -v ci-redis; docker network rm ci-net; docker rmi pz-myapp:ci
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. Leg cache: a cached pass of a job that uses a container image stays green when the tag points to a new image (`docker pull`, a rebuilt local image, a new base image) (false green)

- Key pz4. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-imgtag`):

```yaml
on: push
jobs:
  container:
    runs-on: ubuntu-latest
    container: busybox:1
    steps:
      - run: |
          busybox | head -n 1
          busybox | head -n 1 | grep -F 'v1.36'
  step:
    runs-on: ubuntu-latest
    steps:
      - uses: docker://busybox:1
        with:
          args: busybox grep -q v1.36 /bin/busybox
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51279215109: both jobs run with the image that `busybox:1` names now (1.37) and fail.

**Actual (lci):** when the jobs passed once with an older image of the same tag, each later run at the same commit is `success:cached`, also after `docker pull busybox:1`. With `--no-cache` both jobs fail as on GitHub.

Seen with the image in `container:`, `services:`, `uses: docker://...`, the `FROM` of a local Dockerfile action and `docker run` in a step. From the source only, not tested: under `--hosted`, which pulls job and service images at each run, a hit skips the pull too.

**Why it matters:** "the base image changed" is the usual reason for CI to turn red with no commit. The task cache already refuses these jobs with the reason `a container or service job: an image tag can change` (`internal/runner/taskcache.go` `taskOff`); the leg cache, which is on by default, has no such rule. The list of what the key does not hold in ADR 0037 does not name images.

**Likely cause:** `internal/runner/cache.go` `legCacheKeys`: the key holds the text of the workflow (through the tree), not the image. It could hold the image ID of each `container:`, `services:` and `docker://` image (one `docker image inspect` call), and a leg that builds an image or runs `docker` could stay out of the cache.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-imgtag https://github.com/sankalphs/lci-difftest.git r && cd r
docker pull busybox:1.36 && docker tag busybox:1.36 busybox:1
lci run --json               # green
docker pull busybox:1        # the tag now names 1.37
lci run --json               # success:cached (false green)
lci run --json --no-cache    # both jobs fail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. `reuse: [duplicate-legs]`: a matrix value that is used only in `command:` or `entrypoint:` of a service is not seen, so the other legs take the result of the first one and do not run (false green)

- Key pz5. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-dupcmd`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {clients: [100, 200]}}
    services:
      redis:
        image: redis:7-alpine
        command: redis-server --maxclients ${{ matrix.clients }}
    steps:
      - run: |
          docker exec ${{ job.services.redis.id }} redis-cli config get maxclients | tail -n 1 | tee n.txt
          echo "DIFF::n=$(cat n.txt)"
          test "$(cat n.txt)" -le 100
  entry:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {bin: [redis-server, 'false']}}
    services:
      redis:
        image: redis:7-alpine
        entrypoint: ${{ matrix.bin }}
    steps:
      - run: |
          sleep 1
          test "$(docker inspect -f '{{.State.Running}}' ${{ job.services.redis.id }})" = true
```

`.lci.yml`:

```yaml
reuse: [duplicate-legs]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51276693896: `test (200)` and `entry (false)` fail.

**Actual (lci):** both are `success` with reason `success:duplicate`; their steps are `skip:duplicate`. `lci run --no-cache`, which turns the reuse off, gives the result of GitHub.

A matrix value in `image:`, `options:`, `ports:` or `env:` of the service is seen: these legs run.

**Likely cause:** `internal/runner/duplicate.go` `newDupJob`: the loop over the job container and the services scans `Image`, `Options`, `Env`, `Credentials`, `Ports` and `Volumes`, but not `Command` and `Entrypoint`. ADR 0072 says that every field that reads the matrix counts.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-dupcmd https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json               # test (200): success:duplicate
lci run --json --no-cache    # test (200) fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. Job and service containers stay after SIGHUP (closed terminal, lost ssh), SIGKILL or a second Ctrl-C, and no later run removes them: a service with a fixed port then fails in every run with "port is already allocated"

- Key pz6. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-hup`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: redis:7-alpine
    services:
      redis:
        image: redis:7-alpine
        ports: ['16379:6379']
    steps:
      - run: |
          umask 022
          mkdir -p dist; echo built > dist/app.txt
          sleep 15
          redis-cli -h redis ping
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51276707580: green; a cancelled job never has an effect on the next one.

**Actual (lci):**

| end of `lci run` while the step runs | what stays |
|---|---|
| SIGINT or SIGTERM to lci | nothing |
| SIGHUP (the terminal or the ssh session is closed) | lci dies at once (exit 129); job container, service container, network, root-owned files of the step in the repository |
| SIGKILL (time limit of an agent, out of memory) | the same |
| Ctrl-C in a terminal, and again 0.15 to 0.6 s later | in 6 of 11 runs the network; in one of them also both containers |

The step in the container goes on. Every later run fails before its first step, until the user finds and removes the containers by hand:

```
prepare workspace: service redis: docker run: exit status 125: ... Bind for 0.0.0.0:16379 failed: port is already allocated
```

The message does not say that the port belongs to a container of an earlier lci run. Without a fixed port nothing fails, but containers with `tail -f /dev/null` and networks pile up; docker has address space for only about 30 networks by default.

**Likely cause:** `cmd/lci/main.go` gives `signal.NotifyContext` only `os.Interrupt` and `SIGTERM`, so SIGHUP ends lci with no cleanup. The docker CLI calls of `internal/executor/docker.go` `close` (`rm -f`, `network rm`) run in the process group of lci, so a second Ctrl-C in the terminal kills them. Nothing removes the containers of a dead lci: they have no label with the run or the pid. With a label (`lci.pid`, `lci.run`), `lci run` could remove at its start the containers whose process is gone.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-hup https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache & sleep 6; kill -HUP $!    # or -KILL
docker ps                      # lci-...-job, lci-...-redis
lci run --json --no-cache      # port is already allocated
docker rm -f -v <the two lci-... containers>; docker network rm <their github_network_...>
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 has no handler for SIGHUP either (from the source; not run there).

## 7. In a linked git worktree or a submodule, git does not work in container jobs, docker actions and `docker run -v "$PWD:..."` steps: "fatal: not a git repository: .../.git/worktrees/..." (false red)

- Key pz7. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-wtgit`):

```yaml
on: push
jobs:
  container:
    runs-on: ubuntu-latest
    container: alpine/git:v2.49.1
    steps:
      - uses: actions/checkout@v4
      - run: |
          git config --global --add safe.directory '*'
          git rev-parse HEAD
          echo "DIFF::files=$(git ls-files | wc -l)"
  docker-run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker run --rm -v "$PWD:/src" -w /src alpine/git:v2.49.1 -c safe.directory=* rev-parse HEAD
  docker-step:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker://alpine/git:v2.49.1
        with: {args: '-c safe.directory=* rev-parse HEAD'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51276701393: all three jobs are green; the checkout has its own `.git` folder.

**Actual (lci run in a folder made by `git worktree add`):** all three jobs fail with exit code 128:

```
fatal: not a git repository: /home/me/r/.git/worktrees/feature
```

The same commit in the main work tree is green, and so is `--isolate` in the worktree (tested with the container job).

**When it happens:** `lci run` without `--isolate` in a linked worktree (coding agents often work in one) when a tool in a container reads git: `git describe`, setuptools-scm, `go build` with VCS stamping, linters for changed files. A submodule folder has the same kind of `.git` file (not tested).

**Likely cause:** `.git` in a linked worktree is a file with the path of `<main>/.git/worktrees/<name>`. `internal/executor/docker.go` `jobMounts` and `imageMounts` mount only the workspace, so that path does not exist in the container. Mounting the common git directory at its own path would fix the job container and docker steps, as `jobMounts` already does with the repository root of an isolated leg. For a `docker run` in a step, lci can only warn or isolate the leg.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-wtgit https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache                        # green
git worktree add ../r2 -b other && cd ../r2
lci run --json --no-cache                        # 3 of 3 jobs fail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## 8. A docker action whose image has no `chown` (`FROM scratch`, distroless) leaves files of root in the repository of the user; with --isolate the checkout of the second run fails with "permission denied" (false red)

- Key pz8. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-scratch`):

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./act
      - run: cat dist/app
```

`act/Dockerfile`:

```yaml
FROM scratch
COPY gen /gen
ENTRYPOINT ["/gen"]
```

`act/gen` is a small static program that writes `dist/app` (source: `act/gen.c`), as a Go or Rust action on `scratch` or distroless does.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51280193955: green.

**Actual (lci, run by a normal user):**

- Shared workspace: the run is green, but `dist/` in the repository belongs to root. The user cannot delete it: `git clean -fdx` says `warning: failed to remove dist/app: Permission denied`.
- `--isolate` (main only): run 1 is green, run 2 fails in the checkout and no step runs. Later runs are green, but the slot cannot be used any more and an `lci-ws-*` folder with files of root stays in the temp folder.

```
##[error]checkout: clean the workspace: unlinkat .../lci-slots/<id>/w/scr/dist/app: permission denied
```

With an `alpine` image in the same action lci gives the files back.

**Likely cause:** `internal/executor/docker.go` `RunImage` records `docker run --entrypoint chown <image of the step>`, and `close` tries each image of the leg until one works. When no image of the leg has `chown`, nothing is given back, with no message. A fallback is needed: any other local image that has `chown`, or a small static helper (lci itself, mounted into the container). #1031 is about files that a `docker run` in a step makes; here lci started the container.

**Repro** (as a normal user in the `docker` group)

```sh
git clone -b fx/pz-min-scratch https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache; ls -l dist               # root
lci run --json --no-cache --isolate                 # green
lci run --json --no-cache --isolate                 # checkout: permission denied
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. With 5b2d0a9 the files of root stay in the repository too; the red `--isolate` run is main only (no slots in 5b2d0a9).

## 9. Job container: a cache restore gives all files to root and drops the setuid bit; GitHub keeps the owner, so a service user (www-data, postgres) cannot read its files (false red)

- Key pz9. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-cacheuser`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - run: |
          mkdir -m 700 data && echo 1 > data/db && chmod 600 data/db
          chown -R www-data:www-data data
          echo "DIFF::before=$(stat -c '%U %a' data data/db | tr '\n' ' ')"
      - uses: actions/cache/save@v4
        with: {path: data, key: 'data-${{ github.run_id }}'}
      - run: rm -rf data
      - uses: actions/cache/restore@v4
        with: {path: data, key: 'data-${{ github.run_id }}', fail-on-cache-miss: true}
      - run: |
          echo "DIFF::after=$(stat -c '%U %a' data data/db | tr '\n' ' ')"
          su www-data -s /bin/sh -c 'echo 2 >> data/db'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51279619231: green, `DIFF::after=www-data 700 www-data 600`. The cache action runs tar as root in the container, and tar keeps owner and mode.

**Actual (lci run by root):** the restore is a hit, then the last step fails with exit code 2:

```
DIFF::after=root 700 root 600
sh: 1: cannot create data/db: Permission denied
```

A file with mode 4755 comes back as 0755 (fixture `pz-mix1`, job `cache_r`, https://github.com/sankalphs/lci-difftest/actions/runs/51276990513). For a normal user the save step already fails on these files (#991), so a fix of #991 must keep the owner too.

**When it happens:** a job container that caches data of another user, for example a prepared database folder. Without a container GitHub restores as the runner user, and lci matches.

**Likely cause:** `internal/shims/cache_archive.go` writes the tar header with `fi.Mode().Perm()` and no uid or gid (ADR 0094), and the restore does not set an owner.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest, as root
python3 harness/linux_host.py all pz-min-cacheuser
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 fails in the same step, so this is not "(main only)".

## 10. (low) Container jobs and docker steps fail when the path of the repository has a colon: `docker: invalid spec: ... too many colons`

- Key pz10. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pz-min-ctrchown`):

```yaml
on: push
jobs:
  container:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
      - run: echo hello
  docker-step:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker://alpine:3.20
        with: {args: echo hello}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51279229816: green; the path of the local folder has no effect on the workflow.

**Actual (lci in a folder named `co:lon`, also with `--isolate`):** the job container does not start, and a docker step ends with exit code 125:

```
prepare workspace: job container: docker run: exit status 125: docker: invalid spec: /tmp/r/co:lon:/__w/co:lon/co:lon: too many colons
```

Folders with a blank or a non-ASCII name, and a start through a symlink, work.

**Likely cause:** `internal/executor/docker.go` `mountArgs` writes `-v host:ctr`. `--mount type=bind,source=...,target=...` takes a colon. `toCtr` also splits each value at `:` before it looks for the host path.

**Repro**

```sh
git clone -b fx/pz-min-ctrchown https://github.com/sankalphs/lci-difftest.git co:lon && cd co:lon
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. 5b2d0a9 behaves the same, so this is not "(main only)".

## Comment candidate

`findings/pz_c1006.md` for #1006 (two lci processes at once).

## Fixtures

Runs are below https://github.com/sankalphs/lci-difftest/actions/runs/.

| fixture | finding | GitHub run | GitHub | lci |
|---|---|---|---|---|
| pz-min-ctrchown | pz1, pz10 | 51279229816 | green | green, but the owner of `pgdata` changes; red in a folder with a colon |
| pz-min-parchown | pz1 | 51279246632 | green | red with `--parallel 2` as uid 1000, 4 of 4 |
| pz-min-devdb | pz2 | 51279237682 | green | red, dev volume deleted, when the dev project runs |
| pz-min-compose | pz3 | 51276681647 | e2e (2) and smoke red | e2e (2) and smoke green, names (api) red |
| pz-min-imgtag | pz4 | 51279215109 | both red | cached green after the tag moved |
| pz-min-dupcmd | pz5 | 51276693896 | test (200), entry (false) red | both `success:duplicate` |
| pz-min-hup | pz6 | 51276707580 | green | containers stay after SIGHUP; next run red |
| pz-min-wtgit | pz7 | 51276701393 | green | 3 of 3 jobs red in a linked worktree |
| pz-min-scratch | pz8 | 51280193955 | green | root files; second `--isolate` run red |
| pz-min-cacheuser | pz9 | 51279619231 | green | red |
| pz-mix1, pz-mix3 | exploration | 51276990513, 51278271528 | | see below |

The harness reports MATCH for pz-min-ctrchown, -parchown, -devdb, -dupcmd, -hup, -wtgit and -scratch: it runs lci as root in a clean clone, once and with `--no-cache`. Those findings need the commands of their repro.

Branches with no folder any more (renamed or replaced fixtures): fx/pz-min-tag (51276687511), fx/pz-min-cacheown (51279222814), fx/pz-mix2 (51278146620).

## No difference

- Outputs, env, state and post steps of docker actions with CRLF, UTF-8, latin1 and heredocs; `GITHUB_PATH`; nested composites with docker actions; background docker steps with wait and cancel.
- Called workflow with container and services over a matrix; `job.container.*` and `job.services.*`; forms of `working-directory`; `GITHUB_*` and `RUNNER_*` paths; `hashFiles` in container jobs.
- Artifact modes; an image passed on with `docker save`; docker CLI from a container job (`--volumes-from`, `--network container:`, compose on the job network); docker in a custom `shell:`; 25 values of `options:`.
- An API project (lint action, redis, python matrix, gate job): green in 3 of 3 runs with `--hosted`.
- One SIGINT or SIGTERM at 0.7 to 5 s, and SIGINT during the build of an action: nothing stays.

Differences that are known or come from the test setup: #990, #991, #1002, #1006, #1028, #1039; shared workspace (ADR 0030, 0040); lci as root.

## Not verified

- Rootless Docker and `userns-remap` (pz1), submodules (pz7), a cache hit under `--hosted` after a remote tag moved (pz4): from the source only.
- pz6 with 5b2d0a9 was not run. The second effect of pz1 was not run with 5b2d0a9.
- buildx cache together with actions/cache; Docker Desktop, macOS and Windows.

## Clean-up

A permission check refused the removal of the last leftovers of the pz6 signal test, so they are still there. Both containers run, and one holds host port 16379:

- containers `lci-f965aada400f-job`, `lci-f965aada400f-r`
- networks `github_network_f965aada400f`, `github_network_3c6d4c34a7e4`
- one anonymous volume of the redis container (`3b1d933002bc...`)
- `/tmp/pz-u`, which holds the folders that the job container mounts

Also left: image `lci-action-511ec2676975`. It is probably from an exploration run of PZ (same Dockerfile content), but the folder it was built from could not be confirmed.

## Filing (orchestrator)
- pz1-pz10 filed in order right after #1057, comment on #1006. All repeated as uid 1000 (pz9 as root, pz6 with SIGHUP and another port).
