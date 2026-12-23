# PU: service containers and docker actions, lci main e0abca6

Linux only (Ubuntu 24.04 host, docker 29.10.1 with the containerd image store). Every expected value is measured on GitHub. lci ran as root on this host. Six fixtures
(`pu-real4`, `pu-da1`, `pu-da2`, `pu-sv1`, `pu-real3`, `pu-cli`) also ran in lci as a normal user (uid 1001), with no new difference. The main only status comes from a run of each
minimal fixture with 5b2d0a9. `findings/pu_write.py` writes this file, `issues-pu.json` and `pu_c99.md`.

Auxiliary branch: `fx/pu-lib` (action library without workflows, used by `pu-rem`, `pu-da2` and `pu-min-pull`). It must stay. `fx/pu-x1` is a first version of `pu-x2` that lci refuses (two `env:` keys that differ in case only; GitHub refuses it too); it has no fixture and is not needed.

## 1. A Dockerfile action used twice in a job, or by parallel legs, fails with "No such image: sha256:..." (exit 125) when docker uses the containerd image store (default in Docker 29) (false red)

- Key pu1. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-rebuild`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  twice:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./a/hook
      - uses: ./a/hook
  legs:                      # with lci run --parallel 4 the main step fails too
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {n: [1, 2, 3, 4]}}
    steps:
      - uses: actions/checkout@v5
      - uses: ./a/hook
```

`a/hook/Dockerfile`:

```
FROM alpine:3.20
COPY *.sh /
RUN chmod +x /*.sh
```

`a/hook/action.yml`:

```yaml
name: hook
runs: {using: docker, image: Dockerfile, entrypoint: /main.sh, post-entrypoint: /post.sh}
```

`a/hook/main.sh`:

```
#!/bin/sh
echo DIFF::main=ran
```

`a/hook/post.sh`:

```
#!/bin/sh
echo DIFF::post=ran
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268168669: both jobs succeed, all main and post steps run.

**Actual (lci):** in `twice` the post step of the first use fails: `docker: Error response from daemon: No such image: sha256:...`, exit 125. With `--parallel 4` main and post steps of the matrix legs fail too (3 of 3 runs). Background steps with one Dockerfile action fail in the same way at the default `--parallel` (fixture `pu-x2`, job `bgsame`, https://github.com/sankalphs/lci-difftest/actions/runs/51270336760, one run).

**Likely cause:** `internal/executor/docker.go:BuildImage`: each build gives the shared tag `lci-action-<hash>:latest` to its own image and lci then runs the image ID. A second build of the same Dockerfile gives another ID (the build attestation differs), the tag moves, and the containerd image store removes the image that has no tag any more. Measured by hand: two `docker build -t x --iidfile f .` of one directory give two IDs and `docker image inspect` of the first fails; with `--provenance=false` both IDs are the same. A tag per build that is removed when the leg closes would also solve it when the files change between the builds.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-rebuild   # pushes fx/pu-min-rebuild, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-rebuild https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-rebuild
docker info -f "{{.DriverStatus}}"      # io.containerd.snapshotter.v1
lci run --json --os-policy strict --no-cache
lci run --json --os-policy strict --no-cache --parallel 4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 2. Docker action with `image: docker/Dockerfile` or `image: ../../../Dockerfile`: lci builds with the action directory as context, GitHub with the directory of the Dockerfile; `COPY` fails (false red)

- Key pu2. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-context`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  sub:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./action}]
  self:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./.github/actions/self}]
```

`.github/actions/self/action.yml`:

```yaml
name: image of the repository
runs: {using: docker, image: ../../../Dockerfile}
```

`Dockerfile`:

```
FROM alpine:3.20
COPY app/main.sh /main.sh
ENTRYPOINT ["sh", "/main.sh"]
```

`action/action.yml`:

```yaml
name: in a sub directory
runs: {using: docker, image: docker/Dockerfile}
```

`action/docker/Dockerfile`:

```
FROM alpine:3.20
COPY run.sh /run.sh
ENTRYPOINT ["sh", "/run.sh"]
```

`action/docker/run.sh`:

```
echo DIFF::sub=ran
```

`app/main.sh`:

```
echo DIFF::self=ran
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268103798: both jobs succeed. The build context is the directory of the Dockerfile. The same for a repository action (`pu-rem`, https://github.com/sankalphs/lci-difftest/actions/runs/51267526409).

**Actual (lci):** the build stops at `COPY` (file not found) and the step fails. The form with `../..` is how a repository tests the image in its root.

**Likely cause:** `internal/executor/docker.go:BuildImage` runs `docker build -f <dir>/<dockerfile> <dir>`; the last argument must be the directory of the Dockerfile.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-context   # pushes fx/pu-min-context, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-context https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-context
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 3. Images of `docker://` steps and of repository docker actions are pulled or built only when the step runs; GitHub does it before the first step, also under `if: false` and `continue-on-error`, and fails the job (false green)

- Key pu3. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-pull`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  built_here:                          # the image exists only after step 2
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: docker build -q -t pu-min-pull:ci .
      - uses: docker://pu-min-pull:ci
  soft:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::first=ran"
      - {id: m, uses: 'docker://alpine:nosuchtag-lci', continue-on-error: true}
      - {if: always(), run: 'echo "DIFF::always=${{ steps.m.outcome }} ${{ job.status }}"'}
  skipped:
    runs-on: ubuntu-latest
    steps:
      - {uses: 'docker://alpine:nosuchtag-lci', if: github.ref == 'refs/heads/release'}
      - run: echo "DIFF::next=ran"
  remote_build:                        # RUN exit 7 in the Dockerfile of the action
    runs-on: ubuntu-latest
    steps:
      - {uses: 'sankalphs/lci-difftest/bf@fx/pu-lib', if: false}
      - {uses: 'sankalphs/lci-difftest/bf@fx/pu-lib', continue-on-error: true}
      - run: echo "DIFF::next=ran"
```

`.lci.yml`:

```yaml
remote_actions: true
```

`Dockerfile`:

```
FROM alpine:3.20
CMD ["echo", "DIFF::local=ran"]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268163310: all four jobs fail. GitHub adds "Pull <image>" and "Build <owner/repo@ref>" steps before the first step. When one fails (after 3 tries), the job fails and only `always()` / `failure()` steps run; `steps.m.outcome` is `skipped`.

**Actual (lci):** exit 0, all four jobs pass: an image built by an earlier step works, a missing image under `continue-on-error` or `if: false` does not matter.

**Likely cause:** `internal/runner/docker.go:dockerStep` and `dockerAction` pull and build in the step. `internal/runner/leg.go` has a job setup check for refs that do not resolve (`unresolvedStep`), but none for images.

A `docker://` step in a local composite action is pulled when the composite starts: a missing image under `if: false` fails the composite before its first step (`pu-sv2`, `url.yml`). A repository action with `image: alpine:3.20` (no `docker://`) fails "Set up job" on GitHub; lci fails only the step (`pu-rem`, https://github.com/sankalphs/lci-difftest/actions/runs/51267526409). The action `sankalphs/lci-difftest/bf` is on branch `fx/pu-lib`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-pull   # pushes fx/pu-min-pull, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-pull https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-pull
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 4. A service that does not start: GitHub still runs the `always()`, `failure()` and `cancelled()` steps, lci runs no step

- Key pu4. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-svcfail`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  sick:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', options: --health-cmd "false" --health-interval 1s --health-retries 2}
    steps:
      - run: echo "DIFF::test=ran"
      - {if: failure(), run: 'echo "DIFF::notify=ran ${{ job.status }}"'}
      - {if: always(), run: 'echo "DIFF::cleanup=ran $(docker inspect -f "{{.State.Status}}" ${{ job.services.db.id }})"'}
  noimage:
    runs-on: ubuntu-latest
    services: {db: {image: 'alpine:nosuchtag-lci'}}
    steps:
      - {if: always(), run: 'echo "DIFF::cleanup=ran ${{ job.status }}"'}
  slow:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    services: {db: {image: 'redis:7-alpine', options: --health-cmd "false" --health-interval 300s}}
    steps:
      - run: echo "DIFF::test=ran"
      - {if: always(), run: 'echo "DIFF::cleanup=ran ${{ job.status }}"'}
      - {if: cancelled(), run: 'echo "DIFF::cancelled=ran"'}
  jobcontainer:
    runs-on: ubuntu-latest
    container: alpine:3.20
    services: {db: {image: 'redis:7-alpine', options: --health-cmd "false" --health-interval 1s --health-retries 2}}
    steps:
      - {if: always(), run: 'echo "DIFF::cleanup=ran ${{ job.status }}"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268194440: after "Initialize containers" fails, `if: always()` and `if: failure()` steps run with `job.status` = `failure` (`cancelled` after the job timeout), and `job.services.db.id` names the container, which still runs. So a "print the service logs" or notify step works.

**Actual (lci):** the job result is the same (failure or cancelled), but the job has no steps. The same for an unhealthy service, a missing image, a bad option, a used port, a failed login, a job timeout or a fail-fast cancel while the services start (`pu-svctx`, `ff.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/51268886390), and with a job container.

**Likely cause:** `internal/runner/leg.go`: `prepareFailed` ends the leg; the step loop does not start.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-svcfail   # pushes fx/pu-min-svcfail, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-svcfail https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-svcfail
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 5. Services start in alphabetical order; GitHub starts them in file order, so a service that needs an earlier one fails (false red)

- Key pu5. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-order`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      redis: {image: 'redis:7-alpine'}
      app: {image: 'redis:7-alpine', command: redis-cli -h redis ping}   # needs redis, exits when it cannot connect
    steps:
      - run: sleep 2; echo "DIFF::app=$(docker logs ${{ job.services.app.id }} 2>&1 | head -1 | cut -c1-37)"
      - run: test "$(docker inspect -f '{{.State.ExitCode}}' ${{ job.services.app.id }})" = 0
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268150077: `redis` starts first, `app` prints `PONG` and exits with 0.

**Actual (lci):** `app` starts before `redis` exists: `Could not connect to Redis at redis:6379`, the job fails (4 of 4 runs).

**Likely cause:** `internal/executor/docker.go:startContainers` sorts the names (`sort.Strings`) because `Spec.Services` is a map. The key order of `toJSON(job.services)` differs for the same reason.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-order   # pushes fx/pu-min-order, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-order https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-order
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 6. Expressions for a whole service, for `services:`, or for `env:`, `ports:` and `volumes:` of a service make lci refuse the file (or take the mapping as an image name); GitHub runs them (false red)

- Key pu6. OS: linux.
- Duplicate check: #166 (closed) is the literal image shorthand. pt4 of this round is the same gap for `container:`; one fix can cover both.

Minimal workflow (fixture `pu-min-svcexpr`):

`.github/workflows/env.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{image: 'redis:7-alpine', env: {A: one}}]}}
    services:
      db: {image: "${{ matrix.image }}", env: "${{ matrix.env }}"}
    steps: [{run: 'echo "DIFF::env=$(docker exec ${{ job.services.db.id }} printenv A)"'}]
```

`.github/workflows/ports.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{ports: ['16379:6379']}]}}
    services:
      db: {image: 'redis:7-alpine', ports: "${{ matrix.ports }}"}
    steps: [{run: 'echo "DIFF::ports=${{ job.services.db.ports[6379] }}"'}]
```

`.github/workflows/service.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db: ${{ fromJSON('{"image":"redis:7-alpine","ports":["16381:6379"]}') }}
    steps: [{run: 'echo "DIFF::service=${{ job.services.db.ports[6379] }}"'}]
```

`.github/workflows/services.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{db: redis, services: {db: {image: 'redis:7-alpine', ports: ['16380:6379']}}}, {db: none, services: {}}]}}
    services: ${{ matrix.services }}
    steps: [{run: 'echo "DIFF::services=${{ job.services.db.ports[6379] }}"'}]
```

`.github/workflows/volumes.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{volumes: ['/tmp:/hosttmp']}]}}
    services:
      db: {image: 'redis:7-alpine', volumes: "${{ matrix.volumes }}"}
    steps: [{run: 'echo "DIFF::volumes=$(docker inspect -f "{{len .HostConfig.Binds}}" ${{ job.services.db.id }})"'}]
```

**Expected (GitHub):** all five files run: `service.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51268187562, `env.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51268187518, `volumes.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51268187556, `services.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51268187481, `ports.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51268187459. An empty mapping from the matrix gives a leg without services.

**Actual (lci):** `env.yml`, `ports.yml`, `volumes.yml` and `services.yml` are refused: "cannot unmarshal !!str `${{ mat...` into map[string]string" (or `[]string`, `map[string]*model.ContainerSpec`). `service.yml` fails with "service db: docker run: ... invalid reference format".

**Likely cause:** `internal/act/model/workflow.go:ContainerSpec` has plain Go types for these fields; its `UnmarshalYAML` takes a scalar as the image. `internal/runner/leg.go:evalContainer` interpolates strings only.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-svcexpr   # pushes fx/pu-min-svcexpr, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-svcexpr https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-svcexpr
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 refuses the files with the same messages.


## 7. Expressions in a service id or in a key of a service `env:` are not evaluated (false red)

- Key pu7. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-svckeys`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{db: cache, var: SIZE}]}}
    services:
      "${{ matrix.db }}":
        image: redis:7-alpine
        env: {"DB_${{ matrix.var }}": '5'}
    steps:
      - run: echo "DIFF::id=${{ job.services.cache.id != null }}"
      - run: echo "DIFF::env=$(docker exec ${{ job.services.cache.id }} printenv DB_SIZE)"
  envkey:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', env: {"DB_${{ github.event_name }}": '5'}}
    steps:
      - run: docker exec ${{ job.services.db.id }} printenv DB_push
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270142727: the service `cache` from the matrix exists, and `DB_SIZE` and `DB_push` are set in the containers.

**Actual (lci):** the job with the id from the matrix fails: "invalid container name (lci-...-${{ matrix.db }})". In `envkey` the variable `DB_push` is not set and the step fails.

**Likely cause:** `internal/runner/leg.go:containerSpecs` and `evalContainer` evaluate the values, not the keys. The id is also put in the container name (`startContainers`), so an id such as `dbé` fails too; GitHub runs it (`pu-svid`, `id-uni.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/51268559711). A name from the hash of the leg and a number would avoid that.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-svckeys   # pushes fx/pu-min-svckeys, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-svckeys https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-svckeys
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 8. `credentials:` of a service with empty values (secrets that are not set) pass in lci; GitHub fails the job before the first step (false green)

- Key pu8. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-cred`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db:
        image: redis:7-alpine
        credentials: {username: '${{ secrets.PU_NOT_SET_USER }}', password: '${{ secrets.PU_NOT_SET_PASS }}'}
    steps:
      - run: echo "DIFF::test=ran"
      - {if: always(), run: 'echo "DIFF::always=ran"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268110180: the job fails with "The template is not valid. ... Unexpected value ''" for both keys. No step runs, also not the `always()` step.

**Actual (lci):** exit 0: lci skips the login and runs all steps. A pull request from a fork, or a repository without the secrets, shows the GitHub result.

**Likely cause:** `internal/runner/leg.go:evalContainer` accepts an empty `username` and `password`. Only an empty password already fails in lci (at the login).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-cred   # pushes fx/pu-min-cred, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-cred https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-cred
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 9. A service volume below `${{ github.workspace }}` sees the files of the repository; on GitHub the workspace is empty when services start, and checkout then fails (false green)

- Key pu9. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-seed`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:16-alpine
        env: {POSTGRES_PASSWORD: dummy}
        volumes: ["${{ github.workspace }}/db/init:/docker-entrypoint-initdb.d"]
        options: --health-cmd "pg_isready -h 127.0.0.1" --health-interval 1s --health-retries 30
    steps:
      - uses: actions/checkout@v5
      - run: docker exec ${{ job.services.db.id }} psql -U postgres -c 'select * from seeded'
```

`db/init/01.sql`:

```
CREATE TABLE seeded(x int);
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268181071: docker makes `db/init` as root before the checkout. postgres finds no init script, and `actions/checkout` fails: "EACCES: permission denied, rmdir '.../db/init'". With a top level directory the checkout passes, but the service still has an empty directory and the init SQL did not run (`pu-real1`, job `seeded`, https://github.com/sankalphs/lci-difftest/actions/runs/51267733114).

**Actual (lci):** exit 0: the init script runs and the table exists. The same with `--isolate` and `--hosted` (checked by hand).

**Likely cause:** the workspace is ready before `startContainers` (`internal/executor/docker.go`). In the shared workspace this follows from the design (ADR 0030, ADR 0040), but `--isolate` and `--hosted` make their own workspace and could start the services before they fill it. For the shared mode a warning for a service volume with a host path in the workspace would help.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-seed   # pushes fx/pu-min-seed, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-seed https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-seed
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 10. `options: --name x` of a service or a job container: container and network stay after the run, and the next run fails with "Conflict. The container name is already in use"

- Key pu10. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-name`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', options: --name pu-min-name, volumes: ['pu-min-name-data:/data']}
    steps:
      - run: echo "DIFF::keys=$(docker exec pu-min-name redis-cli dbsize)"
      - run: docker exec pu-min-name sh -c 'redis-cli set k v && redis-cli save'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268143250: the job passes, on each run.

**Actual (lci):** the first run passes, but the container `pu-min-name` still runs after lci has ended, and its network stays. The second run fails: "Conflict. The container name \"/pu-min-name\" is already in use".

**Likely cause:** `internal/executor/docker.go`: `close` removes containers by the name that lci gave (`d.names`). A `--name` in the options comes later on the command line and wins. Remove by container ID too, or by a label.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-name   # pushes fx/pu-min-name, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-name https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-name
lci run --json --os-policy strict --no-cache   # passes, container stays
docker ps
lci run --json --os-policy strict --no-cache   # fails
docker rm -f pu-min-name
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 11. Named volumes of services keep their data between lci runs; GitHub starts each job with an empty volume

- Key pu11. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-vol`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', volumes: ['pu-min-vol-data:/data']}
    steps:
      - run: |
          n=$(docker exec ${{ job.services.db.id }} redis-cli dbsize); echo "DIFF::keys=$n"
          docker exec ${{ job.services.db.id }} sh -c 'redis-cli set k v && redis-cli save'
          test "$n" = 0
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268212485: `dbsize` is 0 on each run.

**Actual (lci):** the first run passes. The second run finds the key of the first one and fails (`test 1 = 0`). A database service with `volumes: [pgdata:/var/lib/postgresql/data]` keeps its tables: migrations that fail on an empty database pass, and inserts fail as duplicates.

**Likely cause:** `internal/executor/docker.go:containerArgs` passes `name:/path` as it is, so the volume is global on the host. A name per leg (removed in `close`) gives the GitHub result. Volumes of two parallel legs are shared too. Not listed as a limit in ADR 0081, 0087 or 0088.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-vol   # pushes fx/pu-min-vol, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-vol https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-vol
lci run --json --os-policy strict --no-cache   # passes
lci run --json --os-policy strict --no-cache   # fails
docker volume rm pu-min-vol-data
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 12. With `--parallel 2`, matrix legs or jobs with the same fixed host port fail with "port is already allocated"; on GitHub each job has its own machine (false red)

- Key pu12. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-port`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    strategy: {fail-fast: false, matrix: {n: [1, 2]}}
    services: {db: {image: 'redis:7-alpine', ports: ['6379:6379']}}
    steps:
      - run: sleep 3; echo "DIFF::ran=${{ matrix.n }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268157086: both legs pass.

**Actual (lci):** with `--parallel 2` one leg fails: "Bind for 0.0.0.0:6379 failed: port is already allocated". With the default of one leg at a time both pass.

**Likely cause:** `internal/executor/docker.go:startContainers` has no lock for host ports. ADR 0081 says "Use fixed `ports:` mappings" and does not name this limit. Legs with the same fixed host port could wait for each other, as legs of `--hosted` do for the runner layout.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-port   # pushes fx/pu-min-port, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-port https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-port
lci run --json --os-policy strict --no-cache --parallel 2
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 13. Docker actions: RUNNER_TEMP is an unmounted host path; GitHub mounts it at `/github/runner_temp` (false red)

- Key pu13. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-rtemp`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: ./a, with: {out: "${{ runner.temp }}/r.txt"}}
      - run: echo "DIFF::file=$(tr '\n' , < "$RUNNER_TEMP/r.txt")"
```

`a/action.yml`:

```yaml
name: rtemp
inputs: {out: {description: file, required: true}}
runs: {using: docker, image: 'docker://alpine:3.20', args: [sh, -c, 'echo "DIFF::rt=$RUNNER_TEMP $INPUT_OUT"; echo report > "$INPUT_OUT" && echo more >> "$RUNNER_TEMP/r.txt"']}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268175834: `RUNNER_TEMP` is `/github/runner_temp`, an input with `${{ runner.temp }}/r.txt` becomes `/github/runner_temp/r.txt`, and the next step reads both lines from the file.

**Actual (lci):** the container gets the host path of the temp directory, which does not exist there: the write fails and the step with it.

**Likely cause:** `internal/executor/docker.go:imageMounts` has no mount for RUNNER_TEMP. ADR 0081 and the comment at `RunImage` say that RUNNER_TEMP stays a host path "as on GitHub"; that is no longer so.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-rtemp   # pushes fx/pu-min-rtemp, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-rtemp https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-rtemp
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 14. (main only) Docker action: `::add-matcher::/github/workspace/...` fails the step with "Could not find file"; and `::error file=/github/workspace/...` keeps the container path

- Key pu14. OS: linux.
- Duplicate check: none found. pt14 of this round is the opposite case in a job container (a file that GitHub cannot see).

Minimal workflow (fixture `pu-min-matcher`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./a}, {run: echo "DIFF::next=ran"}]
```

`a/action.yml`:

```yaml
name: lint
runs:
  using: docker
  image: docker://alpine:3.20
  args: [sh, -c, "echo '::add-matcher::/github/workspace/a/m.json'; sleep 1; echo 'ERR app/x.c:3 planted'; echo '::error file=/github/workspace/app/x.c,line=2::direct'"]
```

`a/m.json`:

```
{"problemMatcher":[{"owner":"pu","pattern":[{"regexp":"^ERR (\\S+):(\\d+) (.*)$","file":1,"line":2,"message":3}]}]}
```

`app/x.c`:

```
1
2
3
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268137418: the step passes. The matcher gives an error at `app/x.c` line 3, and the `::error` command one at `app/x.c` line 2.

**Actual (lci):** the step fails: "Unable to process command '::add-matcher::/github/workspace/a/m.json' successfully. Could not find file '/github/workspace/a/m.json'." The `::error` annotation has `file: /github/workspace/app/x.c`.

**Likely cause:** `internal/runner/matcher.go:matcherPath` and `matchFile` map container paths only in a job container (`Container.ID`). A docker step needs the mounts of `internal/executor/docker.go:imageMounts`. The same mapping is missing for `file=` of the commands.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-matcher   # pushes fx/pu-min-matcher, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-matcher https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-matcher
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Main only for the failed step: on 5b2d0a9 the step passes (it ignores the matcher). The path in `::error file=` is the same on 5b2d0a9.


## 15. Local docker action: `image: alpine:3.20` and `image: Docker://...` run on GitHub and fail in lci; `image: Containerfile` fails on GitHub and passes in lci

- Key pu15. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-image`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  bare:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./bare}]
  upper:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./upper}]
  cfile:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./cfile}]
```

`bare/action.yml`:

```yaml
name: bare
runs: {using: docker, image: 'alpine:3.20', args: [echo, "DIFF::bare=ran"]}
```

`cfile/Containerfile`:

```
FROM alpine:3.20
ENTRYPOINT ["echo", "DIFF::cfile=ran"]
```

`cfile/action.yml`:

```yaml
name: cfile
runs: {using: docker, image: Containerfile}
```

`upper/action.yml`:

```yaml
name: upper
runs: {using: docker, image: 'Docker://alpine:3.20', args: [echo, "DIFF::upper=ran"]}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268130533: `bare` and `upper` pass, `cfile` fails.

**Actual (lci):** `bare` and `upper` fail (lci tries to build a Dockerfile of that name), `cfile` passes.

**Likely cause:** `internal/runner/docker.go:dockerAction` tests only for the prefix `docker://`, with case. On GitHub a local action takes the value as a Dockerfile only when the name looks like one (`Dockerfile`, `Dockerfile.dev` and `dev.Dockerfile` do, in both), else as an image.

A repository action with `image: alpine:3.20` is an error on GitHub (see the finding on pull and build before the first step).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-image   # pushes fx/pu-min-image, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-image https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-image
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 16. GITHUB_ACTION_PATH of docker steps: empty for a `docker://` step in a composite action, where GitHub gives the directory of the composite; set for a job level docker action, where GitHub does not set it

- Key pu16. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-actpath`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {id: top, uses: ./d}, {id: comp, uses: ./c}]
```

`c/action.yml`:

```yaml
name: c
runs:
  using: composite
  steps:
    - {uses: 'docker://alpine:3.20', with: {args: 'sh -c "echo DIFF::url.path=[$GITHUB_ACTION_PATH]; cat $GITHUB_ACTION_PATH/data.txt"'}}
    - {id: nested, uses: ./d}
```

`c/data.txt`:

```
DIFF::data=read
```

`d/action.yml`:

```yaml
name: d
runs: {using: docker, image: 'docker://alpine:3.20', args: [sh, -c, 'echo "DIFF::$GITHUB_ACTION.path=[$GITHUB_ACTION_PATH]"']}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268089328: in the composite both the `docker://` step and the nested docker action have `/github/workspace/./c`, so `cat $GITHUB_ACTION_PATH/data.txt` works. At job level the variable is not set.

**Actual (lci):** the `docker://` step has an empty value and `cat` fails (false red). The nested action has its own directory, and the job level action has `/github/workspace/d`.

**Likely cause:** `internal/runner/docker.go:dockerAction` sets `GITHUB_ACTION_PATH` to its own directory; `dockerStep` sets nothing. Both need the path of the composite action around them, if any.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-actpath   # pushes fx/pu-min-actpath, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-actpath https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-actpath
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 17. Step timeout of a docker step: lci kills the container at once; GitHub sends SIGINT, then SIGTERM, and the process can end cleanly

- Key pu17. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-term`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5}
      - id: t
        uses: docker://alpine:3.20
        timeout-minutes: 1
        continue-on-error: true
        with: {args: "sh -c \"trap 'echo DIFF::sig=term; echo flushed > done.txt; exit 0' TERM; trap 'echo DIFF::int=int' INT; sleep 300 & while :; do wait; done\""}
      - {if: always(), run: 'echo "DIFF::file=$(cat done.txt)"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268200045: the trap of the container prints `int` and `term` and writes `done.txt`; the next step reads it.

**Actual (lci):** no signal reaches the process; `done.txt` does not exist, so reports or data that the process writes at its end are lost.

**Likely cause:** `internal/executor/docker.go:RunImage` runs `docker rm -f` when the context ends. `docker kill -s INT`, then `-s TERM` with the graces of a normal step, then `rm -f` gives the GitHub result.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-term   # pushes fx/pu-min-term, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-term https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-term
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 18. `--hosted`: `docker://` steps and docker actions use an old local image; only job and service containers are pulled

- Key pu18. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-stale`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: docker://busybox:1.35-musl
        with: {args: 'sh -c "echo DIFF::step=$(test -e /etc/alpine-release && echo stale || echo busybox)"'}
      - uses: actions/checkout@v5
      - uses: ./a
```

`a/Dockerfile`:

```
FROM busybox:1.35-musl
ENTRYPOINT ["sh", "-c", "echo DIFF::from=$(test -e /etc/alpine-release && echo stale || echo busybox)"]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271076421: `step=busybox` and `from=busybox`. GitHub runs `docker pull` for the step and has no local copy for the `FROM`.

**Actual (lci):** when the local tag is old, `lci run --hosted` prints `step=stale` and `from=stale`. A service with the same tag gets the image of the registry.

**Likely cause:** `internal/executor/docker.go`: `RunImage` does not use `pullArgs`, and `BuildImage` has no `--pull`. An image that an earlier step built must stay usable as `FROM`, so `--pull` for each build is not right.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-stale   # pushes fx/pu-min-stale, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-stale https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-stale
docker tag alpine:3.20 busybox:1.35-musl      # an old local copy
lci run --json --os-policy strict --no-cache --hosted
docker rmi busybox:1.35-musl
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 19. `runner.temp`, `runner.tool_cache` and `runner.workspace` are empty in the `env:` of a service or job container

- Key pu19. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-ctrrunner`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  service:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', env: {T: '${{ runner.temp }}', C: '${{ runner.tool_cache }}', W: '${{ runner.workspace }}', E: '${{ runner.environment }}', O: '${{ runner.os }}', D: '${{ runner.debug }}', S: '${{ job.status }}'}}
    steps:
      - run: docker exec ${{ job.services.db.id }} sh -c 'echo "DIFF::vals=temp=${T:+set} cache=${C:+set} ws=${W:+set} env=${E:+set} os=${O:+set} status=[$S]"'
  container:
    runs-on: ubuntu-latest
    container: {image: 'alpine:3.20', env: {T: '${{ runner.temp }}', C: '${{ runner.tool_cache }}', W: '${{ runner.workspace }}'}}
    steps:
      - run: echo "DIFF::vals=temp=${T:+set} cache=${C:+set} ws=${W:+set}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270152873: the three values are set (host paths) in both containers; `job.status` is empty there.

**Actual (lci):** the three values are empty; `job.status` is `success`. An `env:` such as `CACHE: ${{ runner.temp }}/x` becomes `/x` without a message.

**Likely cause:** `internal/runner/leg.go`: `containerSpecs` runs before the workspace exists, and the paths are put in the context later (`c.Runner["temp"], ...`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-ctrrunner   # pushes fx/pu-min-ctrrunner, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-ctrrunner https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-ctrrunner
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 20. An empty value in the `env:` of a service or job container: GitHub leaves the variable unset, or gives the value of the runner; lci sets it empty

- Key pu20. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-emptyenv`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', env: {EMPTY: '', CI: '', FULL: x}}
    steps:
      - run: docker exec ${{ job.services.db.id }} sh -c 'echo "DIFF::vals=EMPTY=${EMPTY-unset} CI=${CI-unset} FULL=${FULL-unset}"'
  cont:
    runs-on: ubuntu-latest
    container: {image: 'alpine:3.20', env: {EMPTY: '', CI: '', FULL: x}}
    steps:
      - run: echo "DIFF::vals=EMPTY=${EMPTY-unset} CI=${CI-unset} FULL=${FULL-unset}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268116200: `EMPTY=unset CI=true` in both containers. GitHub writes `-e EMPTY` without a value, so docker takes the variable of the runner process.

**Actual (lci):** `EMPTY= CI=`: images that test `${VAR-default}` or whether the variable exists act in another way.

**Likely cause:** `internal/executor/docker.go:containerArgs` passes `-e KEY` with `KEY=` in the environment of the docker CLI.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-emptyenv   # pushes fx/pu-min-emptyenv, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-emptyenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-emptyenv
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 21. (low) `options: --no-healthcheck` (and `-d`) of a service pass in lci; GitHub fails the job at "Initialize containers" (false green)

- Key pu21. OS: linux.
- Duplicate check: none found. pt15 of this round is `--detach` for a job container.

Minimal workflow (fixture `pu-min-nohealth`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      db: {image: 'redis:7-alpine', options: --no-healthcheck}
    steps:
      - run: echo "DIFF::test=ran"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271070183: the job fails. The runner's `docker inspect` with `{{if .Config.Healthcheck}}{{print .State.Health...` ends with exit code 1. `options: -d` fails too, because GitHub uses `docker create` (`pu-x3`, job `detach`, https://github.com/sankalphs/lci-difftest/actions/runs/51270854633).

**Actual (lci):** exit 0, the service runs and the steps pass.

**Likely cause:** `internal/executor/docker.go`: `waitHealthy` reads `.State.Health` only, and `startContainers` uses `docker run -d`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-nohealth   # pushes fx/pu-min-nohealth, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-nohealth https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-nohealth
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 22. (low) `job.services.<id>.ports[...]` for a container port that is mapped twice: GitHub gives the last mapping, lci the first

- Key pu22. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-twoports`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services: {web: {image: 'nginx:1.27-alpine', ports: ['18081:80', '18082:80']}}
    steps:
      - run: echo "DIFF::port=${{ job.services.web.ports['80'] }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268206455: `18082`.

**Actual (lci):** `18081`.

**Likely cause:** `internal/executor/docker.go:parsePorts` keeps the first host port of a container port.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-twoports   # pushes fx/pu-min-twoports, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-twoports https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-twoports
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 23. (low) Host paths in the `env:` and inputs of a docker step: lci cleans the path and maps each part of a `:` list; GitHub replaces only a value that starts with the path and keeps the rest

- Key pu23. OS: linux.
- Duplicate check: none found. pt8 of this round is the list case in a job container.

Minimal workflow (fixture `pu-min-envpath`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: docker://alpine:3.20
        env:
          DIR: ${{ github.workspace }}/
          LIST: ${{ github.workspace }}/a:${{ github.workspace }}/b
          OPT: src:${{ github.workspace }}/b
          DOTS: ${{ github.workspace }}/x/../y
        with: {args: "sh -c \"echo DIFF::dir=$DIR; echo DIFF::list=$LIST | sed 's,:/[^:]*/,:HOST/,g;s,DIFF:HOST/,DIFF::list=/,'; echo DIFF::opt=$OPT | sed 's,:/[^:]*/,:HOST/,'; echo DIFF::dots=$DOTS\""}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268122753: `/github/workspace/` keeps its last slash and `/github/workspace/x/../y` stays as it is. In a list only the first path is mapped: `/github/workspace/a:/home/runner/work/<repo>/<repo>/b` (`pu-da2`, https://github.com/sankalphs/lci-difftest/actions/runs/51266875636).

**Actual (lci):** `/github/workspace`, `/github/workspace/y` and `/github/workspace/a:/github/workspace/b`. A tool that needs the last slash (rsync, a prefix) acts in another way, and a list that is broken on GitHub works in lci (false green).

**Likely cause:** `internal/executor/docker.go:toCtr` splits at `:` and uses `path.Join`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-envpath   # pushes fx/pu-min-envpath, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-envpath https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-envpath
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 24. (low) `runs.args` of a docker action: an item that ends in a backslash takes the next items with it on GitHub, and an empty (null) item is an empty argument; lci passes each item as it is and drops the null

- Key pu24. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-args`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  backslash:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./a}]
  nullarg:
    runs-on: ubuntu-latest
    steps: [{uses: actions/checkout@v5}, {uses: ./b}]
```

`a/action.yml`:

```yaml
name: args
inputs: {dir: {description: x, default: 'C:\out\'}}
runs:
  using: docker
  image: docker://alpine:3.20
  entrypoint: /github/workspace/a/show.sh
  args: ['--dir', '${{ inputs.dir }}', '--flag', 'x']
```

`a/show.sh`:

```
#!/bin/sh
i=0; for a in "$@"; do i=$((i+1)); echo "DIFF::arg$i=[$a]"; done; echo "DIFF::argc=$#"
```

`b/action.yml`:

```yaml
name: nullarg
runs: {using: docker, image: 'docker://alpine:3.20', entrypoint: /github/workspace/a/show.sh, args: [a, ~, b, ~]}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51268096299: `backslash` has 2 arguments (`--dir`, `C:\out" --flag x`), `nullarg` has 4 (`a`, empty, `b`, empty).

**Actual (lci):** 4 arguments and 2 arguments.

**Likely cause:** GitHub puts each item in double quotes, joins them and splits the line again (.NET rules). `internal/runner/docker.go:dockerAction` hands over the list; joining with quotes and `executor.SplitArgs` gives the same result. Null items are lost when `internal/workflow/action.go` reads `args`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-args   # pushes fx/pu-min-args, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-args https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-args
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## 25. (enhancement) lci does not keep the logs of service containers; GitHub prints them at the end of each job

- Key pu25. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pu-min-svclogs`):

`.github/workflows/w.yml`:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    services:
      api: {image: 'alpine:3.20', command: 'sh -c "echo planted: cannot open config.yml >&2; exit 1"', ports: ['18090:80']}
    steps:
      - run: sleep 2; curl -sf --noproxy '*' localhost:18090/health
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271083255: the job fails with a `curl` error, and the step "Stop containers" shows "Print service container logs" with `planted: cannot open config.yml`.

**Actual (lci):** the job fails too, but the message of the service is not in the output of lci and not in the files of the stored run. The container is gone, so the cause cannot be read later. lci shows the last 20 lines only when a health check says unhealthy.

**Likely cause:** `internal/executor/docker.go:close` removes the containers without `docker logs`. A log file for each service, named in `result.failures`, would let an agent see the cause.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pu-min-svclogs   # pushes fx/pu-min-svclogs, runs lci, compares
# or by hand
git clone -q -b fx/pu-min-svclogs https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pu-min-svclogs
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. Not main only: 5b2d0a9 behaves the same.


## Comment for #99

`findings/pu_c99.md`: runner-made annotations of docker steps and services.

## Notes, no findings

- `volumes: ['x:/y:ro,z']` of a service is read-write on GitHub and read-only in lci (`pu-svid`, `vol-mode.yml`; one run).
- `job.container` of a job without container has an empty key `id` in lci.
- Docker actions get no `ACTIONS_*` variables in lci (ADR 0132, ADR 0139 give them to node actions only).
- The images `lci-action-*` stay after a run. After SIGKILL of lci its containers and network stay, and no later run removes them; SIGINT and SIGTERM clean up.
- Environment gaps: port 22 is in use on the GitHub runner (`pu-svid`, `port-sexa.yml`); files owned by root (this host runs lci as root); leftovers of an earlier job in the shared workspace (ADR 0030).

## What matched

- docker CLI in steps: build (multi-stage, target), run with `-v "$PWD:/w"`, compose up/run, exec, cp, stop and rm of a service, `docker context`, buildx builder.
- Services: random, fixed, range, udp and 127.0.0.1 ports, `-p` and `-P` in options, access by name from `docker run`, `docker://`, docker action, composite and job container, health wait, start period, `--restart`,
  service that exits, image from matrix or `vars`, empty image, quoted and folded options, `entrypoint` and `command`, called workflow with `inputs` and `secrets`, contexts that GitHub refuses (`env`, `secrets` in `image`).
- Docker actions: inputs, defaults, precedence of `args` and `entrypoint`, `.dockerignore`, shell form ENTRYPOINT, action with only a Dockerfile, outputs, GITHUB_ENV, GITHUB_PATH, GITHUB_STATE, masks, post env, `pre-if`, `post-if`, order of
  pre, main and post of repository actions, build failure with `continue-on-error`, build timeout, exit codes, 17 of 18 metadata forms (`pu-meta`).
- Planted failures of the four projects (`pu-real1` to `pu-real4`) were found by both, apart from the findings above.

## Not verified

- A real registry login; an image with its own HEALTHCHECK; mysql (mariadb was used); the leg cache (all runs used `--no-cache`).
- `pu-real3` job `integration` after the build context problem (the failure hides the rest).

## Fixtures

| fixture | GitHub runs |
|---|---|
| `pu-cli` | https://github.com/sankalphs/lci-difftest/actions/runs/51266881325 |
| `pu-da1` | https://github.com/sankalphs/lci-difftest/actions/runs/51266255805 |
| `pu-da2` | https://github.com/sankalphs/lci-difftest/actions/runs/51266875636 |
| `pu-lib` | no workflow (library branch) |
| `pu-meta` | https://github.com/sankalphs/lci-difftest/actions/runs/51267532875 |
| `pu-min-actpath` | https://github.com/sankalphs/lci-difftest/actions/runs/51268089328 |
| `pu-min-args` | https://github.com/sankalphs/lci-difftest/actions/runs/51268096299 |
| `pu-min-context` | https://github.com/sankalphs/lci-difftest/actions/runs/51268103798 |
| `pu-min-cred` | https://github.com/sankalphs/lci-difftest/actions/runs/51268110180 |
| `pu-min-ctrrunner` | https://github.com/sankalphs/lci-difftest/actions/runs/51270152873 |
| `pu-min-emptyenv` | https://github.com/sankalphs/lci-difftest/actions/runs/51268116200 |
| `pu-min-envpath` | https://github.com/sankalphs/lci-difftest/actions/runs/51268122753 |
| `pu-min-image` | https://github.com/sankalphs/lci-difftest/actions/runs/51268130533 |
| `pu-min-matcher` | https://github.com/sankalphs/lci-difftest/actions/runs/51268137418 |
| `pu-min-name` | https://github.com/sankalphs/lci-difftest/actions/runs/51268143250 |
| `pu-min-nohealth` | https://github.com/sankalphs/lci-difftest/actions/runs/51271070183 |
| `pu-min-order` | https://github.com/sankalphs/lci-difftest/actions/runs/51268150077 |
| `pu-min-port` | https://github.com/sankalphs/lci-difftest/actions/runs/51268157086 |
| `pu-min-pull` | https://github.com/sankalphs/lci-difftest/actions/runs/51268163310 |
| `pu-min-rebuild` | https://github.com/sankalphs/lci-difftest/actions/runs/51268168669 |
| `pu-min-rtemp` | https://github.com/sankalphs/lci-difftest/actions/runs/51268175834 |
| `pu-min-seed` | https://github.com/sankalphs/lci-difftest/actions/runs/51268181071 |
| `pu-min-stale` | https://github.com/sankalphs/lci-difftest/actions/runs/51271076421 |
| `pu-min-svcexpr` | https://github.com/sankalphs/lci-difftest/actions/runs/51268187562 and 4 more |
| `pu-min-svcfail` | https://github.com/sankalphs/lci-difftest/actions/runs/51268194440 |
| `pu-min-svckeys` | https://github.com/sankalphs/lci-difftest/actions/runs/51270142727 |
| `pu-min-svclogs` | https://github.com/sankalphs/lci-difftest/actions/runs/51271083255 |
| `pu-min-term` | https://github.com/sankalphs/lci-difftest/actions/runs/51268200045 |
| `pu-min-twoports` | https://github.com/sankalphs/lci-difftest/actions/runs/51268206455 |
| `pu-min-vol` | https://github.com/sankalphs/lci-difftest/actions/runs/51268212485 |
| `pu-real1` | https://github.com/sankalphs/lci-difftest/actions/runs/51267733114 |
| `pu-real2` | https://github.com/sankalphs/lci-difftest/actions/runs/51267739368 |
| `pu-real3` | https://github.com/sankalphs/lci-difftest/actions/runs/51267745110 |
| `pu-real4` | https://github.com/sankalphs/lci-difftest/actions/runs/51267751758 |
| `pu-rem` | https://github.com/sankalphs/lci-difftest/actions/runs/51267526409 |
| `pu-sv1` | https://github.com/sankalphs/lci-difftest/actions/runs/51266262044 |
| `pu-sv2` | https://github.com/sankalphs/lci-difftest/actions/runs/51266268851 and 2 more |
| `pu-sv3` | https://github.com/sankalphs/lci-difftest/actions/runs/51266277779 and 3 more |
| `pu-svctx` | https://github.com/sankalphs/lci-difftest/actions/runs/51268886515 and 20 more |
| `pu-svid` | https://github.com/sankalphs/lci-difftest/actions/runs/51268559799 and 28 more |
| `pu-x2` | https://github.com/sankalphs/lci-difftest/actions/runs/51270336760 |
| `pu-x3` | https://github.com/sankalphs/lci-difftest/actions/runs/51270854633 |

## Filing (orchestrator)
- pu1-pu25 are #1006-#1027, without pu6 (in #993), pu21 (in #1004) and pu23 (in #997). Comment on #99. `pu_write.py` makes the texts from before the merge.
