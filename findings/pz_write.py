#!/usr/bin/env python3
"""Writes pz.md, issues-pz.json and pz_c1006.md."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GH = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker 29. '
SAME = '5b2d0a9 behaves the same, so this is not "(main only)".'


def show(n, *files):
    out = []
    for f in ('.github/workflows/ci.yml',) + files:
        t = open(os.path.join(R, 'fixtures', n, f)).read().strip()
        out.append(('' if f.endswith('ci.yml') else '`' + f + '`:\n\n') + '```yaml\n' + t + '\n```')
    return '\n\n'.join(out)


def clone(n, cmds):
    return ('**Repro** (as a normal user in the `docker` group)\n\n```sh\ngit clone -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r\n%s\n```\n' % (n, cmds))


F = [
 ('pz1', 'pz-min-ctrchown', ['compose.yml'],
  'At the end of a leg with a job container or docker step, lci runs `chown -R` on the whole repository of the user, also with --isolate: a git-ignored database folder of a dev container (`./pgdata`) gets another owner and the running database breaks',
  '**Expected (GitHub):** ' + GH + '51279229816: green. The workflow does not touch `pgdata/`. lci must not change files that the workflow did not write.\n\n'
  '**Actual (lci, run by a normal user):** the run is green, but afterwards all files of the repository belong to the user (uid 1000), also the git-ignored folder `pgdata/`, which the postgres container of the developer owns (uid 70, mode 700). The database that runs beside it stops working:\n\n'
  '```\nFATAL:  could not open file "global/pg_filenode.map": Permission denied\n```\n\n'
  '| run | owner of `pgdata` before | after |\n|---|---|---|\n| job `container` | 70 | 1000 |\n| job `docker-step` | 70 | 1000 |\n| job `container`, `--isolate` | 70 | 1000 |\n| job `docker-step`, `--isolate` | 70 | 70 |\n\n'
  'With `--isolate` it happens in the runs in which the container job works (see #1028).\n\n'
  '**Second effect, false red** (fixture `pz-min-parchown`, green on GitHub: ' + GH + '51279246632): with `--parallel 2` and no `--isolate`, the first leg that ends takes the files of a leg that still runs. Leg 2 runs `initdb` as `postgres` and starts the server later; 4 of 4 clean runs failed:\n\n'
  '```\npg_ctl: could not open PID file "/__w/.../pg2/postmaster.pid": Permission denied\n```\n\n'
  '**Third effect:** `chown` also sets the ctime of every file of the repository, so git must read all files again at the next `git status`.\n\n'
  '**Likely cause:** `internal/executor/docker.go` `dockerState.close` runs `chown -R <uid>:<gid>` on every mount of the job container. `jobMounts` holds the workspace and, for an isolated leg, also `spec.Root` (the repository of the user, mounted for the object store). `RunImage` records the same `chown -R` for `imageMounts`. Only files that the leg wrote should change: for example only files of uid 0 (`find <mount> -uid 0 -exec chown -h ...`) that did not exist at the start, and never `spec.Root` of an isolated leg, which could be mounted read-only.\n\n'
  'Not tested, from the source only: with rootless Docker or `userns-remap`, uid 1000 in the container is another uid on the host, so this `chown -R` would give the whole repository to a uid that is not the user.\n',
  clone('pz-min-ctrchown', 'docker compose up -d; sleep 5; sudo stat -c "%u %n" pgdata    # 70\nlci run --json --no-cache --job container\nstat -c "%u %n" pgdata                                       # your uid\ndocker compose exec db psql -U postgres -c "select 1"        # FATAL: ... Permission denied'), SAME, 'bug'),
 ('pz2', 'pz-min-devdb', ['compose.yml'],
  '`docker compose` steps use the compose project of the developer, also with --isolate: `docker compose down -v` in a workflow deletes the local dev database volume, and the tests run against the dev data',
  '**Expected (GitHub):** ' + GH + '51279237682: green with `DIFF::users=0`; the job has its own empty database.\n\n'
  '**Actual (lci):** compose takes the project name from the folder name. The workspace of lci has the same folder name as the repository, also with `--isolate` (`<slot>/w/<repo>`), so the steps get the project that the developer started with `docker compose up` in the repository:\n\n'
  '- `docker compose up -d` in the workflow says `Container ...-db-1 Running` and the steps read and change the data of the developer (false red here: the database is not empty; a test that runs `flushall` or drops tables does it to the dev data).\n'
  '- The usual last step `docker compose down -v` removes the dev container and its volume. After the run the local data is gone:\n\n'
  '```\n Volume shop_data Removed\n Network shop_default Removed\n```\n\n'
  'Seen in a shared run and in a run with `--isolate`. lci gives no warning.\n\n'
  '**When it happens:** each repository with a compose file that is used for development and in CI, which is a very common setup.\n\n'
  '**Likely cause:** `internal/runner/env.go` / `internal/executor/local.go` set per-leg values for `RUNNER_TEMP` and `TMPDIR`, but nothing for compose. A leg could get its own project name (`COMPOSE_PROJECT_NAME=lci-<leg id>`, unless the workflow or the host sets it), and lci could remove what is left of that project at the end of the leg (see the issue about docker objects that stay). A `name:` in the compose file is weaker than the variable, so that case is covered too; `container_name:` is not.\n',
  clone('pz-min-devdb', 'docker compose up -d && sleep 1 && docker compose exec db redis-cli set user:dev bob\nlci run --json --no-cache --isolate\ndocker volume ls | grep data      # the volume of the dev project is gone'), SAME, 'bug'),
 ('pz3', 'pz-min-compose', ['compose.yml', 'app/Dockerfile'],
  'Containers, compose projects, networks and images that steps make with the docker CLI stay for the next leg, job and run: `docker compose up` tests the old image (false green), `docker run --name` and `docker network create` fail (false red), an image of another job is found (false green)',
  '`app/selftest.sh` fails on purpose for version 2.\n\n'
  '**Expected (GitHub):** ' + GH + '51276681647: each job has a new machine. `e2e (2)` fails (`DIFF::v=2`), both `names` legs are green, `smoke` fails with exit code 125 (the image `pz-myapp:ci` was built in another job).\n\n'
  '**Actual (lci):**\n\n'
  '| leg | GitHub | lci | why |\n|---|---|---|---|\n'
  '| `e2e (2)` | failure, version 2 | **success**, version 1 | `docker compose up -d` finds the container of leg 1 (`Running`) and builds nothing |\n'
  '| `names (api)` | success | **failure** | `network with name ci-net already exists` |\n'
  '| `smoke` | failure | **success** | the image of job `build` is in the local docker |\n\n'
  'The same happens from run to run, which is worse: after a commit that breaks the app, `docker compose up -d` in the next `lci run` still uses the image and the container of the last run, and the end-to-end test is green for code that was never built. `--no-cache` and `--isolate` do not change this. A cancelled run leaves the container of a foreground `docker run --name x` too, so the next run finds the name in use.\n\n'
  'With `--parallel 2` legs also overwrite the tags of each other: `docker build -t app:test --build-arg V=${{ matrix.v }}` and then `docker run app:test` gave version 1 in leg 2 (one run, with `--isolate`).\n\n'
  'After the run the containers, networks and images are still there and hold their ports.\n\n'
  '**Likely cause:** `internal/executor/local.go` `Close` kills the processes of a leg and `docker.go` `close` removes only the containers and the network that lci made. Nothing removes, or reports, what the docker CLI of a step made. ADR 0081 and the docs do not name this limit. Possible: read `docker events` (or compare `docker ps -a`, `network ls`, `volume ls` and the image tags) for legs that run `docker`, remove what the leg made at its end, or at least add a warning to the result and run legs with `docker` commands one at a time.\n\n'
  'Related: #1015 (named volumes of services), #1014 (`options: --name`); both are about containers that lci starts.\n',
  clone('pz-min-compose', 'lci run --json --no-cache    # e2e (2) and smoke are green, names (api) is red\ndocker compose -p pz-shop down -v --rmi local; docker rm -f -v ci-redis; docker network rm ci-net; docker rmi pz-myapp:ci'), SAME, 'bug'),
 ('pz4', 'pz-min-imgtag', [],
  'Leg cache: a cached pass of a job that uses a container image stays green when the tag points to a new image (`docker pull`, a rebuilt local image, a new base image) (false green)',
  '**Expected (GitHub):** ' + GH + '51279215109: both jobs run with the image that `busybox:1` names now (1.37) and fail.\n\n'
  '**Actual (lci):** when the jobs passed once with an older image of the same tag, each later run at the same commit is `success:cached`, also after `docker pull busybox:1`. With `--no-cache` both jobs fail as on GitHub.\n\n'
  'Seen with the image in `container:`, `services:`, `uses: docker://...`, the `FROM` of a local Dockerfile action and `docker run` in a step. From the source only, not tested: under `--hosted`, which pulls job and service images at each run, a hit skips the pull too.\n\n'
  '**Why it matters:** "the base image changed" is the usual reason for CI to turn red with no commit. The task cache already refuses these jobs with the reason `a container or service job: an image tag can change` (`internal/runner/taskcache.go` `taskOff`); the leg cache, which is on by default, has no such rule. The list of what the key does not hold in ADR 0037 does not name images.\n\n'
  '**Likely cause:** `internal/runner/cache.go` `legCacheKeys`: the key holds the text of the workflow (through the tree), not the image. It could hold the image ID of each `container:`, `services:` and `docker://` image (one `docker image inspect` call), and a leg that builds an image or runs `docker` could stay out of the cache.\n',
  clone('pz-min-imgtag', 'docker pull busybox:1.36 && docker tag busybox:1.36 busybox:1\nlci run --json               # green\ndocker pull busybox:1        # the tag now names 1.37\nlci run --json               # success:cached (false green)\nlci run --json --no-cache    # both jobs fail'), SAME, 'bug'),
 ('pz5', 'pz-min-dupcmd', [],
  '`reuse: [duplicate-legs]`: a matrix value that is used only in `command:` or `entrypoint:` of a service is not seen, so the other legs take the result of the first one and do not run (false green)',
  '`.lci.yml`:\n\n```yaml\nreuse: [duplicate-legs]\n```\n\n'
  '**Expected (GitHub):** ' + GH + '51276693896: `test (200)` and `entry (false)` fail.\n\n'
  '**Actual (lci):** both are `success` with reason `success:duplicate`; their steps are `skip:duplicate`. `lci run --no-cache`, which turns the reuse off, gives the result of GitHub.\n\n'
  'A matrix value in `image:`, `options:`, `ports:` or `env:` of the service is seen: these legs run.\n\n'
  '**Likely cause:** `internal/runner/duplicate.go` `newDupJob`: the loop over the job container and the services scans `Image`, `Options`, `Env`, `Credentials`, `Ports` and `Volumes`, but not `Command` and `Entrypoint`. ADR 0072 says that every field that reads the matrix counts.\n',
  clone('pz-min-dupcmd', 'lci run --json               # test (200): success:duplicate\nlci run --json --no-cache    # test (200) fails'), SAME, 'bug'),
 ('pz6', 'pz-min-hup', [],
  'Job and service containers stay after SIGHUP (closed terminal, lost ssh), SIGKILL or a second Ctrl-C, and no later run removes them: a service with a fixed port then fails in every run with "port is already allocated"',
  '**Expected (GitHub):** ' + GH + '51276707580: green; a cancelled job never has an effect on the next one.\n\n'
  '**Actual (lci):**\n\n'
  '| end of `lci run` while the step runs | what stays |\n|---|---|\n'
  '| SIGINT or SIGTERM to lci | nothing |\n'
  '| SIGHUP (the terminal or the ssh session is closed) | lci dies at once (exit 129); job container, service container, network, root-owned files of the step in the repository |\n'
  '| SIGKILL (time limit of an agent, out of memory) | the same |\n'
  '| Ctrl-C in a terminal, and again 0.15 to 0.6 s later | in 6 of 11 runs the network; in one of them also both containers |\n\n'
  'The step in the container goes on. Every later run fails before its first step, until the user finds and removes the containers by hand:\n\n'
  '```\nprepare workspace: service redis: docker run: exit status 125: ... Bind for 0.0.0.0:16379 failed: port is already allocated\n```\n\n'
  'The message does not say that the port belongs to a container of an earlier lci run. Without a fixed port nothing fails, but containers with `tail -f /dev/null` and networks pile up; docker has address space for only about 30 networks by default.\n\n'
  '**Likely cause:** `cmd/lci/main.go` gives `signal.NotifyContext` only `os.Interrupt` and `SIGTERM`, so SIGHUP ends lci with no cleanup. The docker CLI calls of `internal/executor/docker.go` `close` (`rm -f`, `network rm`) run in the process group of lci, so a second Ctrl-C in the terminal kills them. Nothing removes the containers of a dead lci: they have no label with the run or the pid. With a label (`lci.pid`, `lci.run`), `lci run` could remove at its start the containers whose process is gone.\n',
  clone('pz-min-hup', 'lci run --json --no-cache & sleep 6; kill -HUP $!    # or -KILL\ndocker ps                      # lci-...-job, lci-...-redis\nlci run --json --no-cache      # port is already allocated\ndocker rm -f -v <the two lci-... containers>; docker network rm <their github_network_...>'), '5b2d0a9 has no handler for SIGHUP either (from the source; not run there).', 'bug'),
 ('pz7', 'pz-min-wtgit', [],
  'In a linked git worktree or a submodule, git does not work in container jobs, docker actions and `docker run -v "$PWD:..."` steps: "fatal: not a git repository: .../.git/worktrees/..." (false red)',
  '**Expected (GitHub):** ' + GH + '51276701393: all three jobs are green; the checkout has its own `.git` folder.\n\n'
  '**Actual (lci run in a folder made by `git worktree add`):** all three jobs fail with exit code 128:\n\n'
  '```\nfatal: not a git repository: /home/me/r/.git/worktrees/feature\n```\n\n'
  'The same commit in the main work tree is green, and so is `--isolate` in the worktree (tested with the container job).\n\n'
  '**When it happens:** `lci run` without `--isolate` in a linked worktree (coding agents often work in one) when a tool in a container reads git: `git describe`, setuptools-scm, `go build` with VCS stamping, linters for changed files. A submodule folder has the same kind of `.git` file (not tested).\n\n'
  '**Likely cause:** `.git` in a linked worktree is a file with the path of `<main>/.git/worktrees/<name>`. `internal/executor/docker.go` `jobMounts` and `imageMounts` mount only the workspace, so that path does not exist in the container. Mounting the common git directory at its own path would fix the job container and docker steps, as `jobMounts` already does with the repository root of an isolated leg. For a `docker run` in a step, lci can only warn or isolate the leg.\n',
  clone('pz-min-wtgit', 'lci run --json --no-cache                        # green\ngit worktree add ../r2 -b other && cd ../r2\nlci run --json --no-cache                        # 3 of 3 jobs fail'), SAME, 'bug'),
 ('pz8', 'pz-min-scratch', ['act/Dockerfile'],
  'A docker action whose image has no `chown` (`FROM scratch`, distroless) leaves files of root in the repository of the user; with --isolate the checkout of the second run fails with "permission denied" (false red)',
  '`act/gen` is a small static program that writes `dist/app` (source: `act/gen.c`), as a Go or Rust action on `scratch` or distroless does.\n\n'
  '**Expected (GitHub):** ' + GH + '51280193955: green.\n\n'
  '**Actual (lci, run by a normal user):**\n\n'
  '- Shared workspace: the run is green, but `dist/` in the repository belongs to root. The user cannot delete it: `git clean -fdx` says `warning: failed to remove dist/app: Permission denied`.\n'
  '- `--isolate` (main only): run 1 is green, run 2 fails in the checkout and no step runs. Later runs are green, but the slot cannot be used any more and an `lci-ws-*` folder with files of root stays in the temp folder.\n\n'
  '```\n##[error]checkout: clean the workspace: unlinkat .../lci-slots/<id>/w/scr/dist/app: permission denied\n```\n\n'
  'With an `alpine` image in the same action lci gives the files back.\n\n'
  '**Likely cause:** `internal/executor/docker.go` `RunImage` records `docker run --entrypoint chown <image of the step>`, and `close` tries each image of the leg until one works. When no image of the leg has `chown`, nothing is given back, with no message. A fallback is needed: any other local image that has `chown`, or a small static helper (lci itself, mounted into the container). #1031 is about files that a `docker run` in a step makes; here lci started the container.\n',
  clone('pz-min-scratch', 'lci run --json --no-cache; ls -l dist               # root\nlci run --json --no-cache --isolate                 # green\nlci run --json --no-cache --isolate                 # checkout: permission denied'), 'With 5b2d0a9 the files of root stay in the repository too; the red `--isolate` run is main only (no slots in 5b2d0a9).', 'bug'),
 ('pz9', 'pz-min-cacheuser', [],
  'Job container: a cache restore gives all files to root and drops the setuid bit; GitHub keeps the owner, so a service user (www-data, postgres) cannot read its files (false red)',
  '**Expected (GitHub):** ' + GH + '51279619231: green, `DIFF::after=www-data 700 www-data 600`. The cache action runs tar as root in the container, and tar keeps owner and mode.\n\n'
  '**Actual (lci run by root):** the restore is a hit, then the last step fails with exit code 2:\n\n'
  '```\nDIFF::after=root 700 root 600\nsh: 1: cannot create data/db: Permission denied\n```\n\n'
  'A file with mode 4755 comes back as 0755 (fixture `pz-mix1`, job `cache_r`, ' + GH + '51276990513). For a normal user the save step already fails on these files (#991), so a fix of #991 must keep the owner too.\n\n'
  '**When it happens:** a job container that caches data of another user, for example a prepared database folder. Without a container GitHub restores as the runner user, and lci matches.\n\n'
  '**Likely cause:** `internal/shims/cache_archive.go` writes the tar header with `fi.Mode().Perm()` and no uid or gid (ADR 0094), and the restore does not set an owner.\n',
  '**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest, as root\npython3 harness/linux_host.py all pz-min-cacheuser\n```\n', '5b2d0a9 fails in the same step, so this is not "(main only)".', 'bug'),
 ('pz10', 'pz-min-ctrchown', [],
  '(low) Container jobs and docker steps fail when the path of the repository has a colon: `docker: invalid spec: ... too many colons`',
  '**Expected (GitHub):** ' + GH + '51279229816: green; the path of the local folder has no effect on the workflow.\n\n'
  '**Actual (lci in a folder named `co:lon`, also with `--isolate`):** the job container does not start, and a docker step ends with exit code 125:\n\n'
  '```\nprepare workspace: job container: docker run: exit status 125: docker: invalid spec: /tmp/r/co:lon:/__w/co:lon/co:lon: too many colons\n```\n\n'
  'Folders with a blank or a non-ASCII name, and a start through a symlink, work.\n\n'
  '**Likely cause:** `internal/executor/docker.go` `mountArgs` writes `-v host:ctr`. `--mount type=bind,source=...,target=...` takes a colon. `toCtr` also splits each value at `:` before it looks for the host path.\n',
  '**Repro**\n\n```sh\ngit clone -b fx/pz-min-ctrchown https://github.com/sankalphs/lci-difftest.git co:lon && cd co:lon\nlci run --json --no-cache\n```\n', SAME, 'bug'),
]
C1006 = ('More data on this one (differential testing, lci main e0abca6, Linux, Docker 29 with the containerd image store): it also happens between two lci processes. '
         'When two `lci run` start at the same time in one clone, in 3 of 3 tries one of them failed at a Dockerfile action with `No such image: sha256:...` (exit 125) and the other one was green, also with `--isolate`. '
         'So a lock in one process is not enough; a tag for each build, or `docker run` with the tag of its own build, would cover it.\n')
TAIL = open(os.path.join(R, 'findings', 'pz_tail.md')).read()
issues, md = [], ['# PZ: container jobs, services and docker actions together with result reuse, isolation, cancel and state, lci main e0abca6\n',
                  'Linux only (Ubuntu 24.04 host, Docker 29.10.1). Every expected value is from GitHub. `findings/pz_write.py` writes this file and `issues-pz.json`.\n']
for i, (k, fx, files, title, body, rep, ver, label) in enumerate(F, 1):
    text = 'Minimal workflow (fixture `%s`):\n\n%s\n\n%s\n%s\n%s%s' % (fx, show(fx, *files), body, rep, V, ver)
    issues.append({'key': k, 'fx': fx, 'title': title, 'body': text, 'label': label})
    md.append('## %d. %s\n\n- Key %s. OS: linux.\n- Duplicate check: none found (`dd.py`, findings/issues-p*.json).\n\n%s\n' % (i, title, k, text))
json.dump(issues, open(os.path.join(R, 'findings', 'issues-pz.json'), 'w'), indent=1)
open(os.path.join(R, 'findings', 'pz.md'), 'w').write('\n'.join(md) + '\n' + TAIL)
open(os.path.join(R, 'findings', 'pz_c1006.md'), 'w').write(C1006)
