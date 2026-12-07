# zr findings: Docker features (container, services, docker steps and actions)

lci version: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2 (linux/amd64)`.

Scope: the question is not "does lci run the container" (ADR 0002 says no) but "does lci tell the truth":
is each feature a gap, refused at load, or silently run? Is `ok` correct? Does `lci push` post green?

## Summary of the truth check

Each row has a GitHub run and lci results on both hosts. Not run: a valid `credentials:` login, a non-matrix
expression image. Not comparable: `job.container.*`, `job.services.*.ports` and `runner.os` in a container job (lci
does not run the job, so it has no value).

| feature | lci on both hosts | gap? | verdict |
|---|---|---|---|
| `container:` string / mapping (env, ports, volumes, options) | job `unsupported:container` | `job:<key>` | correct |
| `container:` in a called reusable job | called job unsupported | `job:m.yml/call/c` | correct |
| `services:` mapping, ports, health options, service + container | job `unsupported:services` / `:container` | `job:<key>` | correct |
| `uses: docker://alpine:3.20` (args, entrypoint) | step skipped `unsupported:docker-action` | `action:docker://alpine:3.20` | correct |
| local Dockerfile action, `image: docker://` action, Dockerfile-only dir | step skipped | `action:./<dir>` | correct |
| docker action created by an earlier step (`appearedAction`) | step skipped | `action:./gen` | correct |
| `docker://` step in a local and in a remote composite | composite runs, inner step skipped | `action:docker://...` under the outer job | correct |
| Dockerfile action in a local composite (`./act-comp-df` uses `./act-df`) | inner step skipped | `action:./act-df` | correct |
| remote Dockerfile action with `pre-entrypoint`/`post-entrypoint` (`remote_actions: true`) | step skipped, no Pre/Post | `action:sankalphs/lci-difftest/act-df` | correct |
| gaps after a leg-cache run (clean clone of `zr-dockerstep`, `lci run --json` twice, second run `legs_cached: 5`) | same 12 gaps, `parity` incomplete | yes | correct (Windows) |
| load shapes: unknown container key, env list, scalar ports/volumes, list options, bad credentials key, `container`/`services` on a `uses:` job, `env` in container image, `shell` on a docker step, sequence service `command` | refused at load | n/a | correct (GitHub refuses all; messages differ only) |
| service mapping without `image` | job runs on host, exit 0 | **none** | **F3** |
| `container`/`services`/`docker://` on `windows-latest` | gap; docker-step job = success | yes, but acceptable | **F1** |
| job that `needs` an unsupported job | `skip:needs-unsupported` | **none** | **F2** |
| `container: ${{ matrix.img }}` / service image from matrix with one `''` leg | whole job unsupported | one job gap | **F4** (fails closed, low) |

Other notes (not findings):
- A job with `if: always()` that needs an unsupported job runs and sees `needs.<id>.result == 'skipped'` and empty outputs
  (GitHub: `success`/`failure` and the real outputs). A `needs: mx` + `if: failure()` job is `skip:if-false` (GitHub ran
  it because the windows leg of `mx` failed). The root job gap is listed, so this is covered by the root gap, but see F2.
- `steps.<id>.outcome` of a skipped docker step is `skipped` (GitHub `success`); a later step that reads a file the docker
  step wrote takes the other branch (`made=no`), so the planted `exit 5` in `zr-dockerstep` passes in lci. The step gap
  is listed; design (ADR 0002/0090).
- Docker on PATH: `hostDocker` (`internal/cli/cmd_plan.go:63`) returns "" unless GOOS is linux, so Docker Desktop on the
  Windows host changes nothing (confirmed: same gaps). In WSL with the default (interop) PATH, `docker` is Docker
  Desktop's shim script `/mnt/c/Program Files/Docker/Docker/resources/bin/docker`; it prints "could not be found in this
  WSL 2 distro" and exits 0, but its output is not `linux`, so lci keeps docker off. The harness WSL PATH has no docker.
  The ADR 0081 run path (Linux host with a docker daemon) could not be tested here.
- ADR 0081 says `job.services.<id>.ports` is not set, ADR 0087 says it is; not testable without docker.

## F1. `container:`, `services:` and `docker://` steps on a `windows-latest` job: GitHub always fails the job; lci lists an acceptable gap and the docker-step job is green

- OS: both (Windows legs on the Windows host; the same plan on Linux).
- Minimal workflow (`fixtures/zr-min-ctrwin/.github/workflows/w.yml`):

```yaml
name: w
on: push
jobs:
  ctr:
    runs-on: windows-latest
    container: alpine:3.20
    steps:
      - run: echo ok
  svc:
    runs-on: windows-latest
    services:
      web:
        image: nginx:alpine
    steps:
      - run: echo ok
  step:
    runs-on: windows-latest
    steps:
      - uses: docker://alpine:3.20
        with:
          args: echo hi
  lin:
    runs-on: ubuntu-latest
    steps:
      - uses: docker://alpine:3.20
        with:
          args: echo hi
```

- Steps: `python harness/difftest.py all zr-min-ctrwin`. Guard probe (Windows host, scratch repo, committed, clean tree,
  no push): a workflow with only the jobs `step` and `lin` above, and this `.lci.yml`:

```yaml
accept_skips:
  - action:docker://alpine:3.20
  - runs-on:ubuntu-latest
```

  then `lci run --json` (exit 0, `parity: {status: accepted, gaps: 2, unaccepted: 0}`, `step` and `lin` success) and
  `lci status --json --local` (`guard: null`, clean).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47721080959): `ctr` and `svc` fail in Set up
  job with `Container operations are only supported on Linux runners`; `step` fails at the docker step with
  `Value cannot be null. (Parameter 'container')`; `lin` passes. The windows failures are certain and known from the file.
- Actual (lci, Windows host): `ctr`, `svc` = `unsupported` (gap `job:...`); `step` = **success**, docker step skipped,
  gap `action:docker://alpine:3.20`. The gap id has no OS or job in it, so the entry that a user adds for the Linux job
  (`accept_skips: [action:docker://alpine:3.20]`) also accepts the windows job: guard probe gives
  `parity: accepted`, `guard: null`, so `lci push` would post a green `lci` status for a commit whose windows job is red
  on GitHub. Same in `zr-dockerstep` (`dwin`, run 47720281965), `zr-more` (`mxstep` / `mx` windows legs, run
  47721063922), `zr-container` (`win`, run 47720272257), `zr-services` (`winsvc`, run 47720276999).
- Severity split: the real hole is the gap id. `action:docker://alpine:3.20` has no job or OS in it, and a matrix job
  `mx` (ubuntu + windows legs) has one id `job:m.yml/mx` for both legs. So the accept entry for the Linux use also
  accepts the windows use, which GitHub always fails. `ctr` and `svc` alone need an explicit accept of that job id,
  which is a weaker case (the user names the job).
- No ADR documents this: `docs/decisions` has no rule for a container, service or docker step with a Windows label
  (only 0002/0081 "unsupported on Windows hosts").
- Likely cause: `internal/planner/steps.go:109-111` (`classify`: `docker://` is unsupported/run by `b.opt.Docker` only)
  and `internal/planner/plan.go:708-713` (`containerOn`/`servicesOn`) do not look at the leg OS. GitHub's rule is that
  a container job, a service and a docker action need a Linux runner; lci could fail these legs at plan time (as it does
  for other "GitHub fails Set up job" cases, compare #150). From the source (planner and runner read, not testable here):
  `internal/runner/docker.go`, `leg.go` and `step.go` have no label-OS check either, so on a Linux host with docker
  (ADR 0081) a substituted `windows-latest` leg would run the container/docker step and pass.
- Duplicate check: none on sankalphs/lci ("container windows", "docker windows-latest", "Container operations Linux") or
  Sathvikar01/lci. Related: #150 (GitHub fails Set up job, lci gap only).

## F2. A job skipped because it needs an unsupported (container/services) job is not a gap: accepting the container job makes `lci push` green while the dependent job never ran

- OS: both (guard probe on the Windows host and in a clean WSL clone: same result).
- Not Docker-specific: any job with `skip:needs-unsupported` has no gap (the root can be any unsupported job:
  container, services, an unavailable remote reusable workflow, ...). Docker jobs are just the common root.
- Minimal workflow (`fixtures/zr-min-needsgap`, with `.lci.yml` `accept_skips: [job:w.yml/build]`):

```yaml
name: w
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: echo build
  test:
    needs: build
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - name: planted failure
        run: exit 1
  lint:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::lint=ran"
```

- Steps: `python harness/difftest.py all zr-min-needsgap`; guard probe in a scratch clone (same file, committed,
  clean tree): `lci run --json`, `lci status --json --local`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47721317974): `build` passes in the container, both `test` legs fail (`exit 1`). The run is red.
- Actual (lci): `build` unsupported (gap `job:w.yml/build`, accepted), `test` = `skipped` `skip:needs-unsupported`,
  `lint` success. `gaps` lists only `job:w.yml/build`; `parity: {status: accepted, gaps: 1, unaccepted: 0}`;
  `lci status` guard = null and the description is `passed locally on windows: 1 job, 1 job unsupported`
  (WSL: `passed locally on linux: 1 job, 1 job unsupported`, same parity and gaps) (the skipped
  `test` job is not counted). `lci push` would post a green `lci` status. ADR 0090 says green means "every selected job
  ran on this machine, or the repository named each gap in accept_skips"; `test` neither ran nor was named.
  The same holds for `dep` in `zr-container` and `aftercall` in `zr-more` (GitHub ran both; no gap in lci).
- Likely cause: `internal/runner/gaps.go:22-25` adds a `job` gap only for `StatusUnsupported`; a job with reason
  `skip:needs-unsupported` (`internal/planner/plan.go:649-650`, ADR 0026) gets none. Fix idea: a `job:` gap for each
  `needs-unsupported` job (or make the gap of the root list its dependents).
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci ("needs-unsupported", "needs unsupported gap",
  "dependent job skipped gap"). Related: Sathvikar01/lci #11 (closed; reusable-workflow false pass).

## F3. A service without `image` passes in lci (job runs on the host, no gap); GitHub refuses the file: "Container image cannot be empty"

- OS: linux (the Windows host skips the `ubuntu-latest` job under `--os-policy strict`; `lci plan` on Windows also plans
  it as `run`).
- Minimal workflow (`fixtures/zr-min-svcnoimage/.github/workflows/l4.yml`):

```yaml
name: l4
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    services:
      s:
        ports: [80]
    steps:
      - run: echo hi
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::l4_ok=yes"
```

- Steps: `python harness/difftest.py all zr-min-svcnoimage`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47721071833, also 47720782484): no jobs,
  `Invalid workflow file: .github/workflows/l4.yml#L1 (Line: 8, Col: 9): Container image cannot be empty`.
- Actual (lci): exit 0, `l4.yml/a` and `l4.yml/ok` success; the service is treated as off (empty image, #405) and no
  gap is listed.
- Likely cause: load does not check that a service mapping has a non-empty literal `image` (`internal/workflow/load.go`
  services parse; `internal/planner/plan.go:1008` `servicesOn` treats the missing image as "off"). (Not tested: a literal `image: ''`.)
- Duplicate check: close to #162 (`container: {}` passes; GitHub "Container image cannot be empty"). The #162 body and
  zk.md do not list a service mapping without `image` (zk.md lists only `services: {}`/`[]` and the shorthand, #166).
  Suggest a comment on #162.

## F4. (low) Container or service image from the matrix: lci marks the whole job unsupported; GitHub runs the `''` leg on the host

- OS: both.
- Minimal workflow (`fixtures/zr-min-ctrmatrix/.github/workflows/w.yml`):

```yaml
name: w
on: push
jobs:
  a:
    strategy:
      matrix:
        img: ['alpine:3.20', '']
    runs-on: ubuntu-latest
    container: ${{ matrix.img }}
    steps:
      - run: echo "DIFF::leg_${{ matrix.img != '' && 'img' || 'host' }}=ran"
  b:
    strategy:
      matrix:
        svc: ['nginx:alpine', '']
    runs-on: ubuntu-latest
    services:
      web:
        image: ${{ matrix.svc }}
    steps:
      - run: echo "DIFF::svc_${{ matrix.svc != '' && 'on' || 'off' }}=ran"
```

- Steps: `python harness/difftest.py all zr-min-ctrmatrix`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47721076611): 4 legs pass; the `''` legs run
  (`leg_host=ran`, `svc_off=ran`). That the `''` leg runs on the host (not in a container) is shown by `zr-container`
  job `expr`: `expr_host_os=ubuntu` (https://github.com/sankalphs/lci-difftest/actions/runs/47720272257).
- Actual (lci, Linux): one job `unsupported:container` / `unsupported:services`, no legs; the host legs are not tested.
  Fails closed (gap listed), so it is coverage, not a false green.
- Likely cause: `internal/planner/plan.go:1032` `imageOn` counts any image that reads `matrix` as set, before the
  matrix is expanded; the check is per job, not per leg.
- Duplicate check: Sathvikar01/lci #629 (closed) asked for exactly this ("matrix jobs where container.image varies by
  matrix leg should evaluate container support per leg"); its fix covered only the empty literal. No sankalphs/lci issue.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zr-container | 1 diff (`win`: GitHub failure, lci unsupported) | diffs: all container jobs unsupported (gaps), `dep` needs-unsupported (F2), `after` sees `skipped`, `expr` host leg (F4) | 47720272257 |
| zr-services | 1 diff (`winsvc`, F1) | diffs: all services jobs unsupported (gaps), `after` sees `skipped`, `svcexpr` off leg (F4) | 47720276999 |
| zr-dockerstep | 1 diff (`dwin` GitHub failure, lci success, F1) | diffs: docker steps/actions skipped with gaps; planted `exit 5` passes (design) | 47720281965 |
| zr-load (12 load shapes) | lci refuses 11 files (exit 2); l4 F3 | same | 11 startup failures, e.g. 47720782484 (l4), 47720779863 (l1); l12 had no run in that push, see zr-min-svccommand |
| zr-more | diffs: `mx`/`mxstep` windows legs (F1) | diffs: called container job gap, `aftercall` needs-unsupported (F2), `failnotify` skip, composite/appeared docker gaps | 47721063922 (first push with a fixture bug: called.yml `outputs` at top level, both refused) |
| zr-min-svccommand | MATCH in effect (both refuse a sequence `command`; lci "Unknown Property command", GitHub "A sequence was not expected") | same | 47721068002 |
| zr-min-svcnoimage | MATCH (job skipped by os-policy) | 2 diffs (F3) | 47721071833 |
| zr-min-ctrmatrix | MATCH (ubuntu jobs not run) | 2 jobs diff (F4) | 47721076611 |
| zr-min-ctrwin | 3 diffs (F1) | `lin` docker step gap (design) | 47721080959 |
| zr-min-needsgap | `test` skipped needs-unsupported, GitHub windows leg failure (F2) | `test` skipped, GitHub ubuntu leg failure; `build` unsupported (F2) | 47721317974 |

## Incident (no lasting effect)

A WSL probe command passed `$d` through `wsl ... bash -c '...'`; the outer shell expanded it to empty, so `git init` and
`git add -A` ran in WSL `$HOME` (`/home/sankalp`). I stopped it during `git add` (no commit, no lci run). The new
`/home/sankalp/.git` (created 2026-12-07 00:20 UTC, no commits, 866 MB of loose objects) was removed. Nothing else in
`$HOME` changed (`mkdir`/`cp` failed on the empty path). Later WSL probes used `wsl --exec bash <script>`; they left `~/zr-needsgap-probe` and `~/zr-needsgap-out` in WSL.
