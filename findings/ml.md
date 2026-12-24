# ML: job containers, services and docker actions down to the docker command line, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Generators: `findings/ml_gen_*.py`; text of this file and the issues: `findings/ml_write.py`.

## 1. (Linux) `options: >` / `command: >` of a service or job container and `args: >` of a `docker://` step: the last value keeps the line break (`invalid argument "256m\n"`) (false red)

- Key ml1. OS: linux.
- Duplicate check: kw.py `options`+`newline`, `trailing newline`; dd.py: none.

Minimal workflow (fixture `ml-min-optfold`):

```yaml
on: push
jobs:
  service:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services:
      redis:
        image: redis:7-alpine
        options: >
          --health-cmd "redis-cli ping"
          --health-interval 1s
          --health-retries 20
    steps:
      - run: echo "DIFF::service=healthy"
  container:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container:
      image: alpine:3.20
      options: |
        --cpus 1 --memory 256m
    steps:
      - run: echo "DIFF::container=ran"
  command:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services:
      redis:
        image: redis:7-alpine
        command: >
          redis-server
          --port 6380
    steps:
      - run: sleep 1; docker exec ${{ job.services.redis.id }} redis-cli -p 6380 ping | sed 's/^/DIFF::command=/'
  docker_step:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    steps:
      - uses: docker://alpine:3.20
        with:
          args: >
            grep -c root
            /etc/passwd
      - run: echo "DIFF::docker_step=passed"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492565132: all four jobs pass, `DIFF::command=PONG`. A block scalar with `>` or `|` ends in a line break, and the runner has none of it in the `docker create` / `docker run` line. (`>-` and `|-` make no such line break.)

**Actual (lci):** the line break is a part of the last argument:

- `service`: `invalid argument "20\n" for "--health-retries" flag: strconv.ParseInt: parsing "20\n": invalid syntax`
- `container`: `invalid argument "256m\n" for "-m, --memory" flag: invalid suffix`
- `docker_step`: the step fails, `grep` looks for a file `/etc/passwd\n`
- `command`: redis gets the port `"6380\n"` and stops with `argument couldn't be parsed into an integer`. The service is gone when the step runs `docker exec` (the job itself is green, because the pipe hides the exit code).

When the last option is free text (`--label b=2`, `--hostname`), nothing fails, but the value has a line break in it.

The same cause, measured in other fixtures:

| Field | Value | GitHub | lci |
|---|---|---|---|
| `volumes` item | `/x:/a\n` | target `/a` | target `/a\n` |
| `volumes` item | leading blank | works | the job fails: invalid volume name |
| `ports` item | `' 18143:80 '` | works | `invalid containerPort: 80 ` |
| service `entrypoint` | `' sleep'` | works | executable not found |
| `options` | ends in `\r\n` | works | `invalid argument "256m\r\n"` |
| `args` of a `docker://` step | ends in `\n\n`, `\r\n`, U+00A0, U+2003 | trimmed | kept |
| `args` from an expression, or from an input of a local composite action | ends in `\n` | trimmed | kept |

Runs: https://github.com/sankalphs/lci-difftest/actions/runs/51490552338 (`ml-svc3`), https://github.com/sankalphs/lci-difftest/actions/runs/51490808303 (`ml-svc5`), https://github.com/sankalphs/lci-difftest/actions/runs/51492936425 (`ml-mix2`).

**Likely cause:** `internal/runner/leg.go:evalContainer` trims only `image`; `Options`, `Command`, `Entrypoint`, `Ports` and `Volumes` go on as written. `internal/runner/docker.go:dockerStep` gives `args` untrimmed to `executor.SplitArgs`, which (as .NET does) splits only at blanks and tabs. Trim the text before the split. A line break in the middle must stay: GitHub gives `["a\n", "b"]` for `"a\n b\n"`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ml-min-optfold   # pushes fx/ml-min-optfold, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/ml-min-optfold https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ml-min-optfold
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". The same with `--isolate`.

## 2. (Linux) `volumes:` of a job container or service: GitHub knows only the mode `:ro` (any letter case) and drops every other one, so `:ro,z` is writable there; lci mounts it read-only or fails with `invalid mode: RO` (false red)

- Key ml2. OS: linux.
- Duplicate check: kw.py `ro,z`, `volumes`; pu.md has one line on `ro,z` of a service in its list of open points, no issue was made from it.

Minimal workflow (fixture `ml-min-volmode`):

```yaml
on: push
jobs:
  container:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container:
      image: alpine:3.20
      volumes: ['ml-a:/a:ro,z', 'ml-b:/b:ro']
    steps:
      - run: echo x > /a/f && echo "DIFF::ro_z=writable"
      - run: "! touch /b/f && echo 'DIFF::ro=read-only'"
  service:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services:
      web: {image: 'alpine:3.20', volumes: ['ml-c:/conf:ro,z'], command: 'sh -c "chown -R nobody /conf && exec sleep 300"'}
    steps:
      - run: sleep 2; docker exec ${{ job.services.web.id }} true && echo "DIFF::service=running"
  upper:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container: {image: 'alpine:3.20', volumes: ['ml-d:/d:RO']}
    steps:
      - run: "! touch /d/f && echo 'DIFF::upper=read-only'"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492571237: all jobs pass. `:ro,z` is a writable mount (`DIFF::ro_z=writable`, and the `chown` of the service works), `:ro` and `:RO` are read-only.

**Actual (lci):** all three jobs fail:

- `container`: `can't create /a/f: Read-only file system`, the step fails
- `service`: the `chown` fails, the container ends, `docker exec` fails
- `upper`: `docker: Error response from daemon: invalid mode: RO`, the job fails

A workflow that writes to such a volume works on GitHub and fails in lci. The other way round, a workflow that relies on `:ro,z` to protect a folder looks right in lci and is not protected on GitHub.

More items, seen in `docker inspect` of a service (https://github.com/sankalphs/lci-difftest/actions/runs/51490552338, `ml-svc3`, and https://github.com/sankalphs/lci-difftest/actions/runs/51490801067, `ml-svc4`):

| Item | GitHub | lci |
|---|---|---|
| `src:/a:ro,z`, `:ro,cached`, `:Z,ro`, `:ro,rslave` | read-write | read-only |
| `src:/a:nonsense` | read-write | `invalid mode: nonsense` |
| `src:/a:` | read-write | `empty section between colons` |
| `:/a` | anonymous volume | `empty section between colons` |

**Likely cause:** `internal/executor/docker.go:containerArgs` gives the text of the item to `docker run -v`. The runner splits the item and builds its own `-v "source":"target"`, with `:ro` only when the third part is exactly that (`OrdinalIgnoreCase`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ml-min-volmode   # pushes fx/ml-min-volmode, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/ml-min-volmode https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ml-min-volmode
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". The same with `--isolate`.

## 3. (Linux) `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_TLS_VERIFY` in the `env:` of a job or step, or in GITHUB_ENV, break every later step of a job container and every docker step on GitHub; lci runs them (false green)

- Key ml3. OS: linux.
- Duplicate check: kw.py `DOCKER_HOST`, `DOCKER_CONTEXT`: only #1052 (values readable with `ps`; it proposes another way to pass the values, not a check) and ADR 0081 (the reason for the split, nothing on the result of GitHub).

Minimal workflow (fixture `ml-min-dockerhost`):

```yaml
on: push
jobs:
  job_env:                       # the usual set-up for a docker:dind service
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container: alpine:3.20
    env: {DOCKER_HOST: 'tcp://docker:2375'}
    steps:
      - run: echo "DIFF::job_env=ran"
  container_env:                 # the form that works on GitHub
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container: {image: 'alpine:3.20', env: {DOCKER_HOST: 'tcp://docker:2375'}}
    steps:
      - run: echo "DIFF::container_env=$DOCKER_HOST"
  steps:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container: alpine:3.20
    steps:
      - {id: tls, continue-on-error: true, env: {DOCKER_TLS_VERIFY: '1'}, run: echo ran}
      - {id: context, continue-on-error: true, env: {DOCKER_CONTEXT: staging}, run: echo ran}
      - {id: file, continue-on-error: true, run: 'echo "DOCKER_HOST=tcp://docker:2375" >> "$GITHUB_ENV"'}
      - {id: next, continue-on-error: true, run: echo ran}
      - {id: undo, continue-on-error: true, env: {DOCKER_HOST: ''}, run: echo ran}
      - if: always()
        env: {DOCKER_HOST: ''}
        run: echo "DIFF::steps=${{ steps.tls.outcome }} ${{ steps.context.outcome }} ${{ steps.next.outcome }} ${{ steps.undo.outcome }}"
  docker_step:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    env: {DOCKER_HOST: 'tcp://docker:2375'}
    steps:
      - uses: docker://alpine:3.20
        with: {args: 'echo DIFF::docker_step=ran'}
  platform:                      # set for a later docker build
    runs-on: ubuntu-latest
    timeout-minutes: 4
    env: {DOCKER_DEFAULT_PLATFORM: linux/arm64}
    steps:
      - uses: docker://alpine:3.20
        with: {args: 'echo DIFF::platform=ran'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492576791: the jobs `job_env`, `docker_step` and `platform` fail. The runner starts the steps with its own docker CLI, and the CLI has the variables of the step:

- `job_env`, `docker_step`: `failed to connect to the docker API at tcp://docker:2375: lookup docker ...`
- `steps`: `DIFF::steps=failure failure failure success`: `DOCKER_TLS_VERIFY` (`open .../.docker/ca.pem: no such file or directory`), `DOCKER_CONTEXT` (`context "staging": context not found`), the step after the GITHUB_ENV line; an empty `DOCKER_HOST` in the step repairs it
- `platform`: `DOCKER_DEFAULT_PLATFORM: linux/arm64` makes the runner pull the arm64 image: `exec /bin/echo: exec format error`

Only `container_env` works: `container.env` goes to `docker create -e` and does not reach the CLI.

**Actual (lci):** all five jobs are green, and `DIFF::steps=success success success success`. The first form (job container, a `docker:dind` service and `DOCKER_HOST` in the job `env:`) is a usual one, copied from other CI systems. It is green in lci and cannot work on GitHub.

More of the same: a bad `DOCKER_API_VERSION` and `DOCKER_CUSTOM_HEADERS` also fail the step on GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51491190934, `ml-exec1`, job `cli`). `uses: actions/checkout` in a job container fails too (https://github.com/sankalphs/lci-difftest/actions/runs/51492822798, `ml-mix1`, job `clico`), and so does a docker action with a Dockerfile (https://github.com/sankalphs/lci-difftest/actions/runs/51492936425, `ml-mix2`, job `build`).

**Likely cause:** `internal/executor/docker.go:cliEnvKey` puts these variables on the command line (`-e KEY=VALUE`) so that they do not change the docker CLI of lci (ADR 0081). That is right for `container.env` and for the daemon that lci uses. For the env of a step it hides an error of the workflow. lci need not run its CLI against another daemon: it is enough to fail the step (or to warn) when the env of a step in a job container, or of a docker step, has a non-empty `DOCKER_HOST`, `DOCKER_CONTEXT` or `DOCKER_TLS_VERIFY`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ml-min-dockerhost   # pushes fx/ml-min-dockerhost, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/ml-min-dockerhost https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ml-min-dockerhost
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". The same with `--isolate`.

## 4. (Linux) `toJSON(job)`, `job.*` and `fromJSON(toJSON(job))` have only the `id` of a service: `ports` and `network` are missing (`job.services.<id>.ports` itself is right)

- Key ml4. OS: linux.
- Duplicate check: kw.py `toJSON(job)`, `job.services`; #94 (closed) is about other keys of the context.

Minimal workflow (fixture `ml-min-svcjson`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services:
      redis: {image: 'redis:7-alpine', ports: ['18191:6379']}
    env: {SVC: redis, J: job}
    steps:
      - uses: actions/checkout@v5
      - env: {JOB: '${{ toJSON(job) }}'}               # connection data for a test script
        run: echo "DIFF::tojson_job=$(echo "$JOB" | python3 -c 'import json,sys;s=json.load(sys.stdin)["services"]["redis"];print(sorted(s),s.get("ports"))')"
      - env:
          A: ${{ toJSON(job.services) != '{}' && fromJSON(toJSON(job.services)).redis.ports['6379'] }}
          B: ${{ job['services'].redis.ports['6379'] }}
          C: ${{ job.services[env.SVC].ports['6379'] }}
          D: ${{ job.services[format('{0}is', 'red')].ports[6379] }}
          E: ${{ join(job.services.*.network) != '' }}
          F: ${{ join(job.services.*.ports.*, ',') }}
          G: ${{ fromJSON(toJSON(job)).services.redis.ports['6379'] }}
          H: ${{ (job).services.redis.ports['6379'] }}
          I: ${{ join(job.*.redis.ports.*, ',') }}
          K: ${{ (job.services || job).redis.ports['6379'] }}
          L: ${{ JOB.Services.REDIS.Ports['6379'] }}
          M: ${{ toJSON(job.services.redis.ports) != 'null' }}
          N: ${{ contains(toJSON(job.*), '18191') }}
          O: ${{ job.services.redis['ports']['6379'] }}
        run: |
          for k in A B C D E F G H I K L M N O; do eval "echo \"DIFF::$k=\$$k\""; done
      - uses: ./c
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51494920449: `DIFF::tojson_job=['id', 'network', 'ports'] {'6379': '18191'}`, `G=18191`, `I=18191`, `N=true`, `composite=18191 1`.

**Actual (lci):** `DIFF::tojson_job=['id'] None`, `G=` and `I=` are empty, `N=false`, `composite=18191 0`. The other 10 expressions (`job['services']`, `job.services[env.SVC]`, `toJSON(job.services)`, `(job).services`, `job.services.*.ports.*`, ...) match. A step or a script that gets `toJSON(job)` and reads the host port of a service from it fails with a missing key, or uses an empty port. (`c/action.yml` is a composite action that prints `job.services.redis.ports['6379']` and searches the port in `toJSON(job)`.)

**Likely cause:** `internal/expr/expr.go:jobContext` fills `services` with `{"id": id}` only. `internal/expr/envcase.go:jobServices` has all three values, but it rewrites only the text `job.services`. Use the same map in `jobContext`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ml-min-svcjson   # pushes fx/ml-min-svcjson, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/ml-min-svcjson https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ml-min-svcjson
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". The same with `--isolate`.

## 5. (low, Linux) Fields of `container:` and `services:` that GitHub puts into the docker command line as text: a repeated `ports` item, `"..."` around `image` or `entrypoint`, `image: --platform linux/amd64 alpine` work on GitHub and fail in lci (false red)

- Key ml5. OS: linux.
- Duplicate check: kw.py `ports`+`duplicate`, `--platform`: pu22 is about a container port with two host ports, #1004 about `-d`.

Minimal workflow (fixture `ml-min-svcfields`):

```yaml
on: push
jobs:
  ports:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services: {s: {image: 'redis:7-alpine', ports: ['18171:6379', '18171:6379', ' 18172:6379 ']}}
    steps: [{run: 'echo "DIFF::ports=$(docker port ${{ job.services.s.id }} | grep -v : -c) started"'}]
  image:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services: {s: {image: '"redis:7-alpine"'}}
    steps: [{run: 'echo "DIFF::image=started"'}]
  platform:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container: {image: '--platform linux/amd64 alpine:3.20'}
    steps: [{run: 'echo "DIFF::platform=started"'}]
  entrypoint:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services: {s: {image: 'redis:7-alpine', entrypoint: '"redis-server"', command: '--port 6390'}}
    steps: [{run: 'echo "DIFF::entrypoint=started"'}]
  attach:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services: {s: {image: 'redis:7-alpine', options: '-a stdout'}}
    steps: [{run: 'echo "DIFF::attach=started"'}]
  sigproxy:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    container: {image: 'alpine:3.20', options: '--sig-proxy=false'}
    steps: [{run: 'echo "DIFF::sigproxy=started"'}]
  detachkeys:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    services: {s: {image: 'redis:7-alpine', options: '--detach-keys ctrl-x'}}
    steps: [{run: 'echo "DIFF::detachkeys=started"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51492619827: `ports`, `image`, `platform`, `entrypoint` and `attach` start. `sigproxy` and `detachkeys` fail in "Initialize containers" (`unknown flag: --sig-proxy`, `unknown flag: --detach-keys`); these two are more cases of #1004.

**Actual (lci):** the five jobs fail before the first step, `sigproxy` and `detachkeys` pass:

- `ports`: `invalid containerPort: 6379 ` for the item with blanks. The repeated item alone also fails: the port is already in use. GitHub has one `-p` for equal items.
- `image`: `invalid reference format`
- `platform`: `unknown flag: --platform linux/amd64 alpine:3.20`. This is a known way to choose the platform of a job container.
- `entrypoint`: `exec: "\"redis-server\"": executable file not found`
- `attach` (`options: -a stdout`): `conflicting options: cannot specify both --attach and --detach`

Also `docker:// alpine:3.20` (blank after the prefix) and two ports in one item (`18146:80 -p 18147:81`) work on GitHub only (https://github.com/sankalphs/lci-difftest/actions/runs/51490808303, `ml-svc5`; https://github.com/sankalphs/lci-difftest/actions/runs/51490552338, `ml-svc3`).

**Likely cause:** `internal/executor/docker.go` (`startContainers`, `startJob`) uses an argument list and `docker run -d`. The runner writes `docker create ... <options> ... <image> <command>` as one text, and .NET splits it. `SplitArgs` on `image` and `entrypoint`, a set for `ports`, and `docker create` + `docker start` give the results of GitHub.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ml-min-svcfields   # pushes fx/ml-min-svcfields, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/ml-min-svcfields https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ml-min-svcfields
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". The same with `--isolate`.

## Comments for existing issues

- #64: `findings/ml_c64.md`
- #997: `findings/ml_c997.md`
- #1004: `findings/ml_c1004.md`
- #1008: `findings/ml_c1008.md`
- #1018: `findings/ml_c1018.md`
- #1026: `findings/ml_c1026.md`
- #1233: `findings/ml_c1233.md`
- #1275: `findings/ml_c1275.md`
- #1281: `findings/ml_c1281.md`

## Runs and what matched

| Fixture | Run | Jobs | Content |
|---|---|---|---|
| ml-svc1 | 51490538785 | 7 | which fields accept null, blank, boolean, wrong types; `w.yml` of this fixture is not valid (my error), the `o-*.yml` files are |
| ml-svc3, ml-svc4, ml-svc5 | 51490552338, 51490801067, 51490808303 | 103 | every field of a service, read back with `docker inspect`: about 150 values |
| ml-exec1 | 51491190934 | 18 | env, working-directory, custom shells, GITHUB_ENV, GITHUB_PATH, DOCKER_* in a job container |
| ml-act1 | 51491494485 | 12 | args, entrypoint, env and inputs of docker steps and docker actions |
| ml-path1, ml-path2 | 51491880406, 51492134933 | 5 | host paths in step env, inputs, args, outputs, annotations, hashFiles |
| ml-img1 | 51492128039 | 26 | images: user, entrypoint, no bash, no sh, HOME, digest, HEALTHCHECK, options |
| ml-mix1, ml-mix2 | 51492822798, 51492936425 | 25 | numbers and expressions in fields, called workflow, owners of files, trimmed text |
| ml-mix4 | 51493778443 | 7 | runner variables that a workflow sets, annotations per image, GITHUB_ENV |
| ml-mix5 | 51494380974 | 20 | services that end or get unhealthy, `job` context, `defaults.run`, mounts |
| ml-mix6 | 51496229271 | 11 | job container stopped, removed or restarted by a step; background processes; stdin. The last five jobs were run one by one with `lci run --job` |
| ml-min-ctrtimeout | 51499385762 | 4 | job and step timeout in a container, with and without a `trap`: same result |
| ml-min-ctrhome | 51497948230 | 6 | `HOME` in a job container: #1000 again |

Matched: command and entrypoint quoting (all forms but the ones in issue 5), env values with quotes, line breaks, tabs, unicode and 20 kB, `options` with tabs, quotes and `$VAR`, `--network host`, `--rm`, `--pull never`, unknown flags, numbers as options, digest, `docker://` prefix in any letter case; odd names and values in the env of container and docker steps; about 30 working directories; most of 30 custom shells; PATH additions; precedence of `container.env`; images curl, git, redis, nginx, distroless debug, busybox, mailpit; `--user`, `--read-only`, `--init`; services that exit, fail or restart; health checks that fail, time out or are `none`; six services; service names in any letter case; owners of files that a container step makes.

Modes: `--isolate` gives the default result in ml-svc3, ml-svc4, ml-svc5, ml-exec1, ml-act1, ml-path1, ml-path2, ml-img1 and the minimal fixtures, except for the text of the workspace path; the ml-mix fixtures ran in the default mode only. `--parallel 3` (ml-exec1, ml-img1, ml-mix4, ml-act1) has no difference. `--hosted` was tried on ml-min-ownimage and ml-min-optfold only.

## Seen again, not reported

`HOME` from the `env:` of a step, of the job or from GITHUB_ENV in a job container (#1000; the fixture `ml-min-ctrhome` shows that JavaScript actions and `job.env` are the same case, `container.env` and `options: -e HOME` are not affected), empty values in `container.env` (pu20), RUNNER_TEMP and RUNNER_TOOL_CACHE in docker steps, RUNNER_WORKSPACE in a job container (#994), GITHUB_ACTION_PATH of docker actions (pu16), a `"` in GITHUB_PATH (#1275), missing `/__e`.

## Small differences, not filed

- A checkout in an image without git: tracked files have mode 664 on GitHub (archive download), 644 in lci (ml-mix5, job `umask`).
- `image: 'Dockerfile '` of a docker action is an image name on GitHub (ml-act1, one run); an env name with `=` in a service (`FOO=x: bar`) is `FOO=x=bar` on GitHub, `FOO=x` in lci (ml-svc5).
- `$0` of a step with a custom `sh -c` form is `sh` on GitHub, `/bin/sh` in lci.
- `ports: ['[::1]:18151:80']` works on GitHub and fails here; this machine may have no IPv6, so it is not verified.

## Not verified

- `ml-mix6`: the part with a JavaScript action does not run in lci, because `alpine:3.20` has no node (known: lci uses the node of the image). The posts after a stopped container are compared by the conclusion of the job only.
- ml-path1 and ml-path2: the docker action `./dk` is refused by both (contexts in `runs.env` that are not allowed there, my error); ml-mix1 covers the arguments.
- Images that need a registry other than Docker Hub and gcr.io, private images, ARM images, rootless docker, podman.
- setup actions inside containers (see nt.md, pt.md).

## Filing (orchestrator)
- #1302-#1306 (ml1 #1302, ml2 #1303, ml3 #1304, ml4 #1305, ml5 #1306). Comments #64, #997, #1004, #1008, #1018, #1026, #1233, #1275, #1281. All minimal fixtures of the issues and comments and ml-path1 repeated on e0abca6 (default, --isolate) and 5b2d0a9 (default).
