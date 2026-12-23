"""Writes findings/pu.md, findings/issues-pu.json and findings/pu_c99.md."""
import json, os, glob
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
SAME = 'Not main only: 5b2d0a9 behaves the same.'
F = []
def files(fx, skip=()):
    out = []
    for p in sorted(glob.glob(f'{R}/fixtures/{fx}/**', recursive=True, include_hidden=True), key=lambda p: ('/.github/workflows/' not in p, p)):
        rel = os.path.relpath(p, f'{R}/fixtures/{fx}')
        if not os.path.isfile(p) or rel in skip or rel == 'difftest.json': continue
        t = open(p).read().rstrip()
        out.append(f'`{rel}`:\n\n```{"yaml" if rel.endswith(("yml", "yaml")) else ""}\n{t}\n```')
    return '\n\n'.join(out)
def add(fx, title, exp, act, cause, vers=SAME, dup='none found.', hand='lci run --json --os-policy strict --no-cache', note='', label='bug', skip=()):
    k = f'pu{len(F) + 1}'
    b = f'Minimal workflow (fixture `{fx}`):\n\n{files(fx, skip)}\n\n**Expected (GitHub):** {exp}\n\n**Actual (lci):** {act}\n\n**Likely cause:** {cause}\n\n' + (note + '\n\n' if note else '') + \
        f'**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares\n# or by hand\ngit clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\n{hand}\n```\n\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29.10.1. {vers}\n'
    F.append((dict(key=k, fx=fx, title=title, body=b, label=label), dup))

add('pu-min-rebuild', 'A Dockerfile action used twice in a job, or by parallel legs, fails with "No such image: sha256:..." (exit 125) when docker uses the containerd image store (default in Docker 29) (false red)',
 RUN + '51268168669: both jobs succeed, all main and post steps run.',
 'in `twice` the post step of the first use fails: `docker: Error response from daemon: No such image: sha256:...`, exit 125. With `--parallel 4` main and post steps of the matrix legs fail too (3 of 3 runs). Background steps with one Dockerfile action fail in the same way at the default `--parallel` (fixture `pu-x2`, job `bgsame`, ' + RUN + '51270336760, one run).',
 '`internal/executor/docker.go:BuildImage`: each build gives the shared tag `lci-action-<hash>:latest` to its own image and lci then runs the image ID. A second build of the same Dockerfile gives another ID (the build attestation differs), the tag moves, and the containerd image store removes the image that has no tag any more. Measured by hand: two `docker build -t x --iidfile f .` of one directory give two IDs and `docker image inspect` of the first fails; with `--provenance=false` both IDs are the same. A tag per build that is removed when the leg closes would also solve it when the files change between the builds.',
 hand='docker info -f "{{.DriverStatus}}"      # io.containerd.snapshotter.v1\nlci run --json --os-policy strict --no-cache\nlci run --json --os-policy strict --no-cache --parallel 4')

add('pu-min-context', 'Docker action with `image: docker/Dockerfile` or `image: ../../../Dockerfile`: lci builds with the action directory as context, GitHub with the directory of the Dockerfile; `COPY` fails (false red)',
 RUN + '51268103798: both jobs succeed. The build context is the directory of the Dockerfile. The same for a repository action (`pu-rem`, ' + RUN + '51267526409).',
 'the build stops at `COPY` (file not found) and the step fails. The form with `../..` is how a repository tests the image in its root.',
 '`internal/executor/docker.go:BuildImage` runs `docker build -f <dir>/<dockerfile> <dir>`; the last argument must be the directory of the Dockerfile.')

add('pu-min-pull', 'Images of `docker://` steps and of repository docker actions are pulled or built only when the step runs; GitHub does it before the first step, also under `if: false` and `continue-on-error`, and fails the job (false green)',
 RUN + '51268163310: all four jobs fail. GitHub adds "Pull <image>" and "Build <owner/repo@ref>" steps before the first step. When one fails (after 3 tries), the job fails and only `always()` / `failure()` steps run; `steps.m.outcome` is `skipped`.',
 'exit 0, all four jobs pass: an image built by an earlier step works, a missing image under `continue-on-error` or `if: false` does not matter.',
 '`internal/runner/docker.go:dockerStep` and `dockerAction` pull and build in the step. `internal/runner/leg.go` has a job setup check for refs that do not resolve (`unresolvedStep`), but none for images.',
 note='A `docker://` step in a local composite action is pulled when the composite starts: a missing image under `if: false` fails the composite before its first step (`pu-sv2`, `url.yml`). A repository action with `image: alpine:3.20` (no `docker://`) fails "Set up job" on GitHub; lci fails only the step (`pu-rem`, ' + RUN + '51267526409). The action `sankalphs/lci-difftest/bf` is on branch `fx/pu-lib`.')

add('pu-min-svcfail', 'A service that does not start: GitHub still runs the `always()`, `failure()` and `cancelled()` steps, lci runs no step',
 RUN + '51268194440: after "Initialize containers" fails, `if: always()` and `if: failure()` steps run with `job.status` = `failure` (`cancelled` after the job timeout), and `job.services.db.id` names the container, which still runs. So a "print the service logs" or notify step works.',
 'the job result is the same (failure or cancelled), but the job has no steps. The same for an unhealthy service, a missing image, a bad option, a used port, a failed login, a job timeout or a fail-fast cancel while the services start (`pu-svctx`, `ff.yml`, ' + RUN + '51268886390), and with a job container.',
 '`internal/runner/leg.go`: `prepareFailed` ends the leg; the step loop does not start.')

add('pu-min-order', 'Services start in alphabetical order; GitHub starts them in file order, so a service that needs an earlier one fails (false red)',
 RUN + '51268150077: `redis` starts first, `app` prints `PONG` and exits with 0.',
 '`app` starts before `redis` exists: `Could not connect to Redis at redis:6379`, the job fails (4 of 4 runs).',
 '`internal/executor/docker.go:startContainers` sorts the names (`sort.Strings`) because `Spec.Services` is a map. The key order of `toJSON(job.services)` differs for the same reason.')

add('pu-min-svcexpr', 'Expressions for a whole service, for `services:`, or for `env:`, `ports:` and `volumes:` of a service make lci refuse the file (or take the mapping as an image name); GitHub runs them (false red)',
 'all five files run: `service.yml` ' + RUN + '51268187562, `env.yml` ' + RUN + '51268187518, `volumes.yml` ' + RUN + '51268187556, `services.yml` ' + RUN + '51268187481, `ports.yml` ' + RUN + '51268187459. An empty mapping from the matrix gives a leg without services.',
 '`env.yml`, `ports.yml`, `volumes.yml` and `services.yml` are refused: "cannot unmarshal !!str `${{ mat...` into map[string]string" (or `[]string`, `map[string]*model.ContainerSpec`). `service.yml` fails with "service db: docker run: ... invalid reference format".',
 '`internal/act/model/workflow.go:ContainerSpec` has plain Go types for these fields; its `UnmarshalYAML` takes a scalar as the image. `internal/runner/leg.go:evalContainer` interpolates strings only.',
 vers='Not main only: 5b2d0a9 refuses the files with the same messages.', dup='#166 (closed) is the literal image shorthand. pt4 of this round is the same gap for `container:`; one fix can cover both.')

add('pu-min-svckeys', 'Expressions in a service id or in a key of a service `env:` are not evaluated (false red)',
 RUN + '51270142727: the service `cache` from the matrix exists, and `DB_SIZE` and `DB_push` are set in the containers.',
 'the job with the id from the matrix fails: "invalid container name (lci-...-${{ matrix.db }})". In `envkey` the variable `DB_push` is not set and the step fails.',
 '`internal/runner/leg.go:containerSpecs` and `evalContainer` evaluate the values, not the keys. The id is also put in the container name (`startContainers`), so an id such as `dbé` fails too; GitHub runs it (`pu-svid`, `id-uni.yml`, ' + RUN + '51268559711). A name from the hash of the leg and a number would avoid that.')

add('pu-min-cred', '`credentials:` of a service with empty values (secrets that are not set) pass in lci; GitHub fails the job before the first step (false green)',
 RUN + '51268110180: the job fails with "The template is not valid. ... Unexpected value \'\'" for both keys. No step runs, also not the `always()` step.',
 'exit 0: lci skips the login and runs all steps. A pull request from a fork, or a repository without the secrets, shows the GitHub result.',
 '`internal/runner/leg.go:evalContainer` accepts an empty `username` and `password`. Only an empty password already fails in lci (at the login).')

add('pu-min-seed', 'A service volume below `${{ github.workspace }}` sees the files of the repository; on GitHub the workspace is empty when services start, and checkout then fails (false green)',
 RUN + '51268181071: docker makes `db/init` as root before the checkout. postgres finds no init script, and `actions/checkout` fails: "EACCES: permission denied, rmdir \'.../db/init\'". With a top level directory the checkout passes, but the service still has an empty directory and the init SQL did not run (`pu-real1`, job `seeded`, ' + RUN + '51267733114).',
 'exit 0: the init script runs and the table exists. The same with `--isolate` and `--hosted` (checked by hand).',
 'the workspace is ready before `startContainers` (`internal/executor/docker.go`). In the shared workspace this follows from the design (ADR 0030, ADR 0040), but `--isolate` and `--hosted` make their own workspace and could start the services before they fill it. For the shared mode a warning for a service volume with a host path in the workspace would help.')

add('pu-min-name', '`options: --name x` of a service or a job container: container and network stay after the run, and the next run fails with "Conflict. The container name is already in use"',
 RUN + '51268143250: the job passes, on each run.',
 'the first run passes, but the container `pu-min-name` still runs after lci has ended, and its network stays. The second run fails: "Conflict. The container name \\"/pu-min-name\\" is already in use".',
 '`internal/executor/docker.go`: `close` removes containers by the name that lci gave (`d.names`). A `--name` in the options comes later on the command line and wins. Remove by container ID too, or by a label.',
 hand='lci run --json --os-policy strict --no-cache   # passes, container stays\ndocker ps\nlci run --json --os-policy strict --no-cache   # fails\ndocker rm -f pu-min-name')

add('pu-min-vol', 'Named volumes of services keep their data between lci runs; GitHub starts each job with an empty volume',
 RUN + '51268212485: `dbsize` is 0 on each run.',
 'the first run passes. The second run finds the key of the first one and fails (`test 1 = 0`). A database service with `volumes: [pgdata:/var/lib/postgresql/data]` keeps its tables: migrations that fail on an empty database pass, and inserts fail as duplicates.',
 '`internal/executor/docker.go:containerArgs` passes `name:/path` as it is, so the volume is global on the host. A name per leg (removed in `close`) gives the GitHub result. Volumes of two parallel legs are shared too. Not listed as a limit in ADR 0081, 0087 or 0088.',
 hand='lci run --json --os-policy strict --no-cache   # passes\nlci run --json --os-policy strict --no-cache   # fails\ndocker volume rm pu-min-vol-data')

add('pu-min-port', 'With `--parallel 2`, matrix legs or jobs with the same fixed host port fail with "port is already allocated"; on GitHub each job has its own machine (false red)',
 RUN + '51268157086: both legs pass.',
 'with `--parallel 2` one leg fails: "Bind for 0.0.0.0:6379 failed: port is already allocated". With the default of one leg at a time both pass.',
 '`internal/executor/docker.go:startContainers` has no lock for host ports. ADR 0081 says "Use fixed `ports:` mappings" and does not name this limit. Legs with the same fixed host port could wait for each other, as legs of `--hosted` do for the runner layout.',
 hand='lci run --json --os-policy strict --no-cache --parallel 2')

add('pu-min-rtemp', 'Docker actions: RUNNER_TEMP is an unmounted host path; GitHub mounts it at `/github/runner_temp` (false red)',
 RUN + '51268175834: `RUNNER_TEMP` is `/github/runner_temp`, an input with `${{ runner.temp }}/r.txt` becomes `/github/runner_temp/r.txt`, and the next step reads both lines from the file.',
 'the container gets the host path of the temp directory, which does not exist there: the write fails and the step with it.',
 '`internal/executor/docker.go:imageMounts` has no mount for RUNNER_TEMP. ADR 0081 and the comment at `RunImage` say that RUNNER_TEMP stays a host path "as on GitHub"; that is no longer so.')

add('pu-min-matcher', '(main only) Docker action: `::add-matcher::/github/workspace/...` fails the step with "Could not find file"; and `::error file=/github/workspace/...` keeps the container path',
 RUN + '51268137418: the step passes. The matcher gives an error at `app/x.c` line 3, and the `::error` command one at `app/x.c` line 2.',
 'the step fails: "Unable to process command \'::add-matcher::/github/workspace/a/m.json\' successfully. Could not find file \'/github/workspace/a/m.json\'." The `::error` annotation has `file: /github/workspace/app/x.c`.',
 '`internal/runner/matcher.go:matcherPath` and `matchFile` map container paths only in a job container (`Container.ID`). A docker step needs the mounts of `internal/executor/docker.go:imageMounts`. The same mapping is missing for `file=` of the commands.',
 vers='Main only for the failed step: on 5b2d0a9 the step passes (it ignores the matcher). The path in `::error file=` is the same on 5b2d0a9.', dup='none found. pt14 of this round is the opposite case in a job container (a file that GitHub cannot see).')

add('pu-min-image', 'Local docker action: `image: alpine:3.20` and `image: Docker://...` run on GitHub and fail in lci; `image: Containerfile` fails on GitHub and passes in lci',
 RUN + '51268130533: `bare` and `upper` pass, `cfile` fails.',
 '`bare` and `upper` fail (lci tries to build a Dockerfile of that name), `cfile` passes.',
 '`internal/runner/docker.go:dockerAction` tests only for the prefix `docker://`, with case. On GitHub a local action takes the value as a Dockerfile only when the name looks like one (`Dockerfile`, `Dockerfile.dev` and `dev.Dockerfile` do, in both), else as an image.',
 note='A repository action with `image: alpine:3.20` is an error on GitHub (see the finding on pull and build before the first step).')

add('pu-min-actpath', 'GITHUB_ACTION_PATH of docker steps: empty for a `docker://` step in a composite action, where GitHub gives the directory of the composite; set for a job level docker action, where GitHub does not set it',
 RUN + '51268089328: in the composite both the `docker://` step and the nested docker action have `/github/workspace/./c`, so `cat $GITHUB_ACTION_PATH/data.txt` works. At job level the variable is not set.',
 'the `docker://` step has an empty value and `cat` fails (false red). The nested action has its own directory, and the job level action has `/github/workspace/d`.',
 '`internal/runner/docker.go:dockerAction` sets `GITHUB_ACTION_PATH` to its own directory; `dockerStep` sets nothing. Both need the path of the composite action around them, if any.')

add('pu-min-term', 'Step timeout of a docker step: lci kills the container at once; GitHub sends SIGINT, then SIGTERM, and the process can end cleanly',
 RUN + '51268200045: the trap of the container prints `int` and `term` and writes `done.txt`; the next step reads it.',
 'no signal reaches the process; `done.txt` does not exist, so reports or data that the process writes at its end are lost.',
 '`internal/executor/docker.go:RunImage` runs `docker rm -f` when the context ends. `docker kill -s INT`, then `-s TERM` with the graces of a normal step, then `rm -f` gives the GitHub result.')

add('pu-min-stale', '`--hosted`: `docker://` steps and docker actions use an old local image; only job and service containers are pulled',
 RUN + '51271076421: `step=busybox` and `from=busybox`. GitHub runs `docker pull` for the step and has no local copy for the `FROM`.',
 'when the local tag is old, `lci run --hosted` prints `step=stale` and `from=stale`. A service with the same tag gets the image of the registry.',
 '`internal/executor/docker.go`: `RunImage` does not use `pullArgs`, and `BuildImage` has no `--pull`. An image that an earlier step built must stay usable as `FROM`, so `--pull` for each build is not right.',
 hand='docker tag alpine:3.20 busybox:1.35-musl      # an old local copy\nlci run --json --os-policy strict --no-cache --hosted\ndocker rmi busybox:1.35-musl')

add('pu-min-ctrrunner', '`runner.temp`, `runner.tool_cache` and `runner.workspace` are empty in the `env:` of a service or job container',
 RUN + '51270152873: the three values are set (host paths) in both containers; `job.status` is empty there.',
 'the three values are empty; `job.status` is `success`. An `env:` such as `CACHE: ${{ runner.temp }}/x` becomes `/x` without a message.',
 '`internal/runner/leg.go`: `containerSpecs` runs before the workspace exists, and the paths are put in the context later (`c.Runner["temp"], ...`).')

add('pu-min-emptyenv', 'An empty value in the `env:` of a service or job container: GitHub leaves the variable unset, or gives the value of the runner; lci sets it empty',
 RUN + '51268116200: `EMPTY=unset CI=true` in both containers. GitHub writes `-e EMPTY` without a value, so docker takes the variable of the runner process.',
 '`EMPTY= CI=`: images that test `${VAR-default}` or whether the variable exists act in another way.',
 '`internal/executor/docker.go:containerArgs` passes `-e KEY` with `KEY=` in the environment of the docker CLI.')

add('pu-min-nohealth', '(low) `options: --no-healthcheck` (and `-d`) of a service pass in lci; GitHub fails the job at "Initialize containers" (false green)',
 RUN + '51271070183: the job fails. The runner\'s `docker inspect` with `{{if .Config.Healthcheck}}{{print .State.Health...` ends with exit code 1. `options: -d` fails too, because GitHub uses `docker create` (`pu-x3`, job `detach`, ' + RUN + '51270854633).',
 'exit 0, the service runs and the steps pass.',
 '`internal/executor/docker.go`: `waitHealthy` reads `.State.Health` only, and `startContainers` uses `docker run -d`.', dup='none found. pt15 of this round is `--detach` for a job container.')

add('pu-min-twoports', '(low) `job.services.<id>.ports[...]` for a container port that is mapped twice: GitHub gives the last mapping, lci the first',
 RUN + '51268206455: `18082`.', '`18081`.', '`internal/executor/docker.go:parsePorts` keeps the first host port of a container port.')

add('pu-min-envpath', '(low) Host paths in the `env:` and inputs of a docker step: lci cleans the path and maps each part of a `:` list; GitHub replaces only a value that starts with the path and keeps the rest',
 RUN + '51268122753: `/github/workspace/` keeps its last slash and `/github/workspace/x/../y` stays as it is. In a list only the first path is mapped: `/github/workspace/a:/home/runner/work/<repo>/<repo>/b` (`pu-da2`, ' + RUN + '51266875636).',
 '`/github/workspace`, `/github/workspace/y` and `/github/workspace/a:/github/workspace/b`. A tool that needs the last slash (rsync, a prefix) acts in another way, and a list that is broken on GitHub works in lci (false green).',
 '`internal/executor/docker.go:toCtr` splits at `:` and uses `path.Join`.', dup='none found. pt8 of this round is the list case in a job container.')

add('pu-min-args', '(low) `runs.args` of a docker action: an item that ends in a backslash takes the next items with it on GitHub, and an empty (null) item is an empty argument; lci passes each item as it is and drops the null',
 RUN + '51268096299: `backslash` has 2 arguments (`--dir`, `C:\\out" --flag x`), `nullarg` has 4 (`a`, empty, `b`, empty).',
 '4 arguments and 2 arguments.',
 'GitHub puts each item in double quotes, joins them and splits the line again (.NET rules). `internal/runner/docker.go:dockerAction` hands over the list; joining with quotes and `executor.SplitArgs` gives the same result. Null items are lost when `internal/workflow/action.go` reads `args`.')

add('pu-min-svclogs', '(enhancement) lci does not keep the logs of service containers; GitHub prints them at the end of each job',
 RUN + '51271083255: the job fails with a `curl` error, and the step "Stop containers" shows "Print service container logs" with `planted: cannot open config.yml`.',
 'the job fails too, but the message of the service is not in the output of lci and not in the files of the stored run. The container is gone, so the cause cannot be read later. lci shows the last 20 lines only when a health check says unhealthy.',
 '`internal/executor/docker.go:close` removes the containers without `docker logs`. A log file for each service, named in `result.failures`, would let an agent see the cause.', label='enhancement')

json.dump([f for f, _ in F], open(f'{D}/issues-pu.json', 'w'), indent=1, ensure_ascii=False)

C99 = f'''Checked on main e0abca6 (Linux): annotations that the runner makes for docker steps and services differ. The step and job results match.

| case | GitHub | lci |
|---|---|---|
| Dockerfile of a local action does not build (`pu-da1`, job `buildfail`) | error `Docker build failed with exit code 1` | none |
| service is unhealthy (`pu-sv1`, job `sick`) | errors `Failed to initialize container redis:7-alpine` and `One or more containers failed to start.` | none |
| image of a service does not exist (`pu-sv1`, job `noimg`) | error `Docker pull failed with exit code 1`, and a warning for each of 2 retries | none |
| bad service option (`pu-sv1`, job `badopt`) | error `Exit code 125 returned from process: file name '/usr/bin/docker', ...` | none |
| docker action gets `with: args` and `with: entrypoint` that it does not declare (`pu-da1`, job `dump`) | none | warning `Unexpected input(s) 'args', 'entrypoint', valid inputs are [...]` |
| action that is only a Dockerfile, with `foo` and `args` (`pu-da1`, job `forms`) | warning `Unexpected input(s) 'foo', valid inputs are ['entryPoint', 'args']` | warning `Unexpected input(s) 'foo', 'args', valid inputs are ['']` |

Runs: `pu-da1` {RUN}51266255805, `pu-sv1` {RUN}51266262044.

Repro: `python3 harness/linux_host.py all pu-da1 pu-sv1`, then `python3 findings/ph_ann.py pu-da1 pu-sv1` in sankalphs/lci-difftest.
'''
open(f'{D}/pu_c99.md', 'w').write(C99)

L = ['# PU: service containers and docker actions, lci main e0abca6', '', '''Linux only (Ubuntu 24.04 host, docker 29.10.1 with the containerd image store). Every expected value is measured on GitHub. lci ran as root on this host. Six fixtures
(`pu-real4`, `pu-da1`, `pu-da2`, `pu-sv1`, `pu-real3`, `pu-cli`) also ran in lci as a normal user (uid 1001), with no new difference. The main only status comes from a run of each
minimal fixture with 5b2d0a9. `findings/pu_write.py` writes this file, `issues-pu.json` and `pu_c99.md`.

Auxiliary branch: `fx/pu-lib` (action library without workflows, used by `pu-rem`, `pu-da2` and `pu-min-pull`). It must stay. `fx/pu-x1` is a first version of `pu-x2` that lci refuses (two `env:` keys that differ in case only; GitHub refuses it too); it has no fixture and is not needed.''', '']
for i, (f, dup) in enumerate(F, 1):
    L += [f'## {i}. {f["title"]}', '', f'- Key {f["key"]}. OS: linux.', f'- Duplicate check: {dup}', '', f['body'], '']
L += ['## Comment for #99', '', '`findings/pu_c99.md`: runner-made annotations of docker steps and services.', '', '## Notes, no findings', '',
'''- `volumes: ['x:/y:ro,z']` of a service is read-write on GitHub and read-only in lci (`pu-svid`, `vol-mode.yml`; one run).
- `job.container` of a job without container has an empty key `id` in lci.
- Docker actions get no `ACTIONS_*` variables in lci (ADR 0132, ADR 0139 give them to node actions only).
- The images `lci-action-*` stay after a run. After SIGKILL of lci its containers and network stay, and no later run removes them; SIGINT and SIGTERM clean up.
- Environment gaps: port 22 is in use on the GitHub runner (`pu-svid`, `port-sexa.yml`); files owned by root (this host runs lci as root); leftovers of an earlier job in the shared workspace (ADR 0030).''', '',
'## What matched', '',
'''- docker CLI in steps: build (multi-stage, target), run with `-v "$PWD:/w"`, compose up/run, exec, cp, stop and rm of a service, `docker context`, buildx builder.
- Services: random, fixed, range, udp and 127.0.0.1 ports, `-p` and `-P` in options, access by name from `docker run`, `docker://`, docker action, composite and job container, health wait, start period, `--restart`,
  service that exits, image from matrix or `vars`, empty image, quoted and folded options, `entrypoint` and `command`, called workflow with `inputs` and `secrets`, contexts that GitHub refuses (`env`, `secrets` in `image`).
- Docker actions: inputs, defaults, precedence of `args` and `entrypoint`, `.dockerignore`, shell form ENTRYPOINT, action with only a Dockerfile, outputs, GITHUB_ENV, GITHUB_PATH, GITHUB_STATE, masks, post env, `pre-if`, `post-if`, order of
  pre, main and post of repository actions, build failure with `continue-on-error`, build timeout, exit codes, 17 of 18 metadata forms (`pu-meta`).
- Planted failures of the four projects (`pu-real1` to `pu-real4`) were found by both, apart from the findings above.''', '',
'## Not verified', '',
'''- A real registry login; an image with its own HEALTHCHECK; mysql (mariadb was used); the leg cache (all runs used `--no-cache`).
- `pu-real3` job `integration` after the build context problem (the failure hides the rest).''', '', '## Fixtures', '', '| fixture | GitHub runs |', '|---|---|']
for p in sorted(glob.glob(f'{R}/fixtures/pu-*')):
    n = os.path.basename(p); g = f'{R}/out/{n}/gh.json'
    ids = [r['url'].split('/')[-1] for r in json.load(open(g))['runs']] if os.path.exists(g) else []
    L.append(f'| `{n}` | {RUN + ids[0] if ids else "no workflow (library branch)"}{" and %d more" % (len(ids) - 1) if len(ids) > 1 else ""} |')
open(f'{D}/pu.md', 'w').write('\n'.join(L) + '\n')
