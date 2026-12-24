#!/usr/bin/env python3
"""Writes findings/issues-ml.json, findings/ml_c<N>.md and findings/ml.md."""
import json, os
F = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(F)
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". The same with `--isolate`.\n'
def wf(fx, p='.github/workflows/w.yml'): return '```yaml\n' + open(f'{R}/fixtures/{fx}/{p}').read().rstrip('\n') + '\n```\n'
def repro(fx): return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json --os-policy strict --no-cache
```

'''
I = []
def issue(key, fx, title, expected, actual, cause, dup, extra=''):
    b = f'Minimal workflow (fixture `{fx}`):\n\n{wf(fx)}\n**Expected (GitHub):** {expected}\n\n**Actual (lci):** {actual}\n\n{extra}**Likely cause:** {cause}\n\n{repro(fx)}{V}'
    I.append(({'key': key, 'fx': fx, 'title': title, 'body': b, 'label': 'bug'}, dup))

issue('ml1', 'ml-min-optfold',
  '(Linux) `options: >` / `command: >` of a service or job container and `args: >` of a `docker://` step: the last value keeps the line break (`invalid argument "256m\\n"`) (false red)',
  U + '51492565132: all four jobs pass, `DIFF::command=PONG`. A block scalar with `>` or `|` ends in a line break, and the runner has none of it in the `docker create` / `docker run` line. (`>-` and `|-` make no such line break.)',
  '''the line break is a part of the last argument:

- `service`: `invalid argument "20\\n" for "--health-retries" flag: strconv.ParseInt: parsing "20\\n": invalid syntax`
- `container`: `invalid argument "256m\\n" for "-m, --memory" flag: invalid suffix`
- `docker_step`: the step fails, `grep` looks for a file `/etc/passwd\\n`
- `command`: redis gets the port `"6380\\n"` and stops with `argument couldn't be parsed into an integer`. The service is gone when the step runs `docker exec` (the job itself is green, because the pipe hides the exit code).

When the last option is free text (`--label b=2`, `--hostname`), nothing fails, but the value has a line break in it.''',
  '`internal/runner/leg.go:evalContainer` trims only `image`; `Options`, `Command`, `Entrypoint`, `Ports` and `Volumes` go on as written. `internal/runner/docker.go:dockerStep` gives `args` untrimmed to `executor.SplitArgs`, which (as .NET does) splits only at blanks and tabs. Trim the text before the split. A line break in the middle must stay: GitHub gives `["a\\n", "b"]` for `"a\\n b\\n"`.',
  'kw.py `options`+`newline`, `trailing newline`; dd.py: none.',
  '''The same cause, measured in other fixtures:

| Field | Value | GitHub | lci |
|---|---|---|---|
| `volumes` item | `/x:/a\\n` | target `/a` | target `/a\\n` |
| `volumes` item | leading blank | works | the job fails: invalid volume name |
| `ports` item | `' 18143:80 '` | works | `invalid containerPort: 80 ` |
| service `entrypoint` | `' sleep'` | works | executable not found |
| `options` | ends in `\\r\\n` | works | `invalid argument "256m\\r\\n"` |
| `args` of a `docker://` step | ends in `\\n\\n`, `\\r\\n`, U+00A0, U+2003 | trimmed | kept |
| `args` from an expression, or from an input of a local composite action | ends in `\\n` | trimmed | kept |

''' + f'Runs: {U}51490552338 (`ml-svc3`), {U}51490808303 (`ml-svc5`), {U}51492936425 (`ml-mix2`).\n\n')

issue('ml2', 'ml-min-volmode',
  '(Linux) `volumes:` of a job container or service: GitHub knows only the mode `:ro` (any letter case) and drops every other one, so `:ro,z` is writable there; lci mounts it read-only or fails with `invalid mode: RO` (false red)',
  U + '51492571237: all jobs pass. `:ro,z` is a writable mount (`DIFF::ro_z=writable`, and the `chown` of the service works), `:ro` and `:RO` are read-only.',
  '''all three jobs fail:

- `container`: `can't create /a/f: Read-only file system`, the step fails
- `service`: the `chown` fails, the container ends, `docker exec` fails
- `upper`: `docker: Error response from daemon: invalid mode: RO`, the job fails

A workflow that writes to such a volume works on GitHub and fails in lci. The other way round, a workflow that relies on `:ro,z` to protect a folder looks right in lci and is not protected on GitHub.''',
  '`internal/executor/docker.go:containerArgs` gives the text of the item to `docker run -v`. The runner splits the item and builds its own `-v "source":"target"`, with `:ro` only when the third part is exactly that (`OrdinalIgnoreCase`).',
  'kw.py `ro,z`, `volumes`; pu.md has one line on `ro,z` of a service in its list of open points, no issue was made from it.',
  '''More items, seen in `docker inspect` of a service (''' + U + '51490552338, `ml-svc3`, and ' + U + '''51490801067, `ml-svc4`):

| Item | GitHub | lci |
|---|---|---|
| `src:/a:ro,z`, `:ro,cached`, `:Z,ro`, `:ro,rslave` | read-write | read-only |
| `src:/a:nonsense` | read-write | `invalid mode: nonsense` |
| `src:/a:` | read-write | `empty section between colons` |
| `:/a` | anonymous volume | `empty section between colons` |

''')

issue('ml3', 'ml-min-dockerhost',
  '(Linux) `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_TLS_VERIFY` in the `env:` of a job or step, or in GITHUB_ENV, break every later step of a job container and every docker step on GitHub; lci runs them (false green)',
  U + '''51492576791: the jobs `job_env`, `docker_step` and `platform` fail. The runner starts the steps with its own docker CLI, and the CLI has the variables of the step:

- `job_env`, `docker_step`: `failed to connect to the docker API at tcp://docker:2375: lookup docker ...`
- `steps`: `DIFF::steps=failure failure failure success`: `DOCKER_TLS_VERIFY` (`open .../.docker/ca.pem: no such file or directory`), `DOCKER_CONTEXT` (`context "staging": context not found`), the step after the GITHUB_ENV line; an empty `DOCKER_HOST` in the step repairs it
- `platform`: `DOCKER_DEFAULT_PLATFORM: linux/arm64` makes the runner pull the arm64 image: `exec /bin/echo: exec format error`

Only `container_env` works: `container.env` goes to `docker create -e` and does not reach the CLI.''',
  'all five jobs are green, and `DIFF::steps=success success success success`. The first form (job container, a `docker:dind` service and `DOCKER_HOST` in the job `env:`) is a usual one, copied from other CI systems. It is green in lci and cannot work on GitHub.',
  '`internal/executor/docker.go:cliEnvKey` puts these variables on the command line (`-e KEY=VALUE`) so that they do not change the docker CLI of lci (ADR 0081). That is right for `container.env` and for the daemon that lci uses. For the env of a step it hides an error of the workflow. lci need not run its CLI against another daemon: it is enough to fail the step (or to warn) when the env of a step in a job container, or of a docker step, has a non-empty `DOCKER_HOST`, `DOCKER_CONTEXT` or `DOCKER_TLS_VERIFY`.',
  'kw.py `DOCKER_HOST`, `DOCKER_CONTEXT`: only #1052 (values readable with `ps`; it proposes another way to pass the values, not a check) and ADR 0081 (the reason for the split, nothing on the result of GitHub).',
  f'''More of the same: a bad `DOCKER_API_VERSION` and `DOCKER_CUSTOM_HEADERS` also fail the step on GitHub ({U}51491190934, `ml-exec1`, job `cli`). `uses: actions/checkout` in a job container fails too ({U}51492822798, `ml-mix1`, job `clico`), and so does a docker action with a Dockerfile ({U}51492936425, `ml-mix2`, job `build`).

''')

issue('ml4', 'ml-min-svcjson',
  '(Linux) `toJSON(job)`, `job.*` and `fromJSON(toJSON(job))` have only the `id` of a service: `ports` and `network` are missing (`job.services.<id>.ports` itself is right)',
  U + "51494920449: `DIFF::tojson_job=['id', 'network', 'ports'] {'6379': '18191'}`, `G=18191`, `I=18191`, `N=true`, `composite=18191 1`.",
  "`DIFF::tojson_job=['id'] None`, `G=` and `I=` are empty, `N=false`, `composite=18191 0`. The other 10 expressions (`job['services']`, `job.services[env.SVC]`, `toJSON(job.services)`, `(job).services`, `job.services.*.ports.*`, ...) match. A step or a script that gets `toJSON(job)` and reads the host port of a service from it fails with a missing key, or uses an empty port. (`c/action.yml` is a composite action that prints `job.services.redis.ports['6379']` and searches the port in `toJSON(job)`.)",
  '`internal/expr/expr.go:jobContext` fills `services` with `{"id": id}` only. `internal/expr/envcase.go:jobServices` has all three values, but it rewrites only the text `job.services`. Use the same map in `jobContext`.',
  "kw.py `toJSON(job)`, `job.services`; #94 (closed) is about other keys of the context.")

issue('ml5', 'ml-min-svcfields',
  '(low, Linux) Fields of `container:` and `services:` that GitHub puts into the docker command line as text: a repeated `ports` item, `"..."` around `image` or `entrypoint`, `image: --platform linux/amd64 alpine` work on GitHub and fail in lci (false red)',
  U + '51492619827: `ports`, `image`, `platform`, `entrypoint` and `attach` start. `sigproxy` and `detachkeys` fail in "Initialize containers" (`unknown flag: --sig-proxy`, `unknown flag: --detach-keys`); these two are more cases of #1004.',
  '''the five jobs fail before the first step, `sigproxy` and `detachkeys` pass:

- `ports`: `invalid containerPort: 6379 ` for the item with blanks. The repeated item alone also fails: the port is already in use. GitHub has one `-p` for equal items.
- `image`: `invalid reference format`
- `platform`: `unknown flag: --platform linux/amd64 alpine:3.20`. This is a known way to choose the platform of a job container.
- `entrypoint`: `exec: "\\"redis-server\\"": executable file not found`
- `attach` (`options: -a stdout`): `conflicting options: cannot specify both --attach and --detach`''',
  '`internal/executor/docker.go` (`startContainers`, `startJob`) uses an argument list and `docker run -d`. The runner writes `docker create ... <options> ... <image> <command>` as one text, and .NET splits it. `SplitArgs` on `image` and `entrypoint`, a set for `ports`, and `docker create` + `docker start` give the results of GitHub.',
  'kw.py `ports`+`duplicate`, `--platform`: #1026 (pu22 family) is about a container port with two host ports, #1004 about `-d`.',
  f'Also `docker:// alpine:3.20` (blank after the prefix) and two ports in one item (`18146:80 -p 18147:81`) work on GitHub only ({U}51490808303, `ml-svc5`; {U}51490552338, `ml-svc3`).\n\n')
I[-1] = (I[-1][0], I[-1][1].replace('#1026 (pu22 family)', 'pu22'))

E = 'lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same.\n'
C = {}
C[997] = f'''The lost slash also breaks steps of a **job container**, and there it gives a false red. Fixture `ml-min-slash`, GitHub {U}51492583194:

{wf('ml-min-slash')}
| Job | GitHub | lci |
|---|---|---|
| `container` | `container=found` | **failure**: the file is `outreport.txt` in the workspace, not `out/report.txt` |
| `docker_step` | `docker_step=found` | **failure**, the same |
| `parent` | the value is `/__w/<repo>/<repo>/../shared` | the same marker, but the value is the untranslated **host** path with `/../` (`filepath.Rel` leaves the mount), so the step makes a folder in the container that no other step or action sees |
| `url` | `url_outcome=failure`: the value starts with `file://`, so it stays a host path | `url_outcome=success`: the value is now `file:/__w/...` |

`"${{OUT}}report.txt"` with `OUT: ${{{{ github.workspace }}}}/out/` is a usual way to write it. Inputs and `env:` of JavaScript actions in a job container ({U}51491880406, `ml-path1`) and inputs of docker actions ({U}51492822798, `ml-mix1`) lose the slash too. `//` becomes `/`.

The url case is one more place where the split at `:` in `toCtr` changes a value that GitHub leaves alone. A custom `shell:` is another: with `defaults.run.shell: sh -e {{0}} ${{{{ github.workspace }}}}/x` in a job container, `$1` is the host path on GitHub and `/__w/...` in lci ({U}51494380974, `ml-mix5`, jobs `defs` and `comp`).

Fix for the slash: replace only the prefix of the text (`ctr + s[len(host):]`), without `filepath.Rel` and `path.Join`.

{E}'''
C[1233] = f'''One more effect of the name `lci-<id>-<service id>`: a service with the id `job` in a job that has a `container:` cannot start, because the job container has the name `lci-<id>-job`.

Fixture `ml-min-svcjob`, GitHub {U}51492589193 (`DIFF::job=reachable`):

{wf('ml-min-svcjob')}
lci: `Conflict. The container name "/lci-<id>-job" is already in use by container ...`, the job fails before the first step. The runner's form of the name (with a random part) has no such conflict. Other ids that were tried work.

{E}'''
C[1026] = f'''A `"` inside an item of `runs.args` breaks the item in the same way, and that is easier to meet than a backslash at the end: a JSON input with a quoted text in it.

Fixture `ml-min-argsjson`, GitHub {U}51492602957:

{wf('ml-min-argsjson')}
`notify/action.yml`:

{wf('ml-min-argsjson', 'notify/action.yml')}
`payload` of the first step is `{{"text": "Revert \\"add login\\""}}`, as `toJSON` makes it for the commit message of a revert.

- GitHub: the script gets 4 arguments, `{{"text": "Revert \\add`, `login\\"}}`, `--channel`, `ops`; `json.loads` fails and the job is red. The second payload, without inner quotes, arrives as it is.
- lci: 3 arguments, both steps pass (false green).

The runner writes a `\\` before each `"` but does not double a `\\` that is already there. More items in {U}51491494485 (`ml-act1`, step ids `l_jesc`, `l_tojson`, `l_tojson2`, `l_bsq`).

{E}'''
C[1004] = f'''More flags that `docker run` knows and `docker create` does not: `--sig-proxy=false` and `--detach-keys ctrl-x`. On GitHub the job fails in "Initialize containers" (`unknown flag: --sig-proxy`), in lci it passes. Fixture `ml-min-svcfields`, jobs `sigproxy` and `detachkeys`, GitHub {U}51492619827.

The other way round, `options: -a stdout` works on GitHub and fails in lci: `conflicting options: cannot specify both --attach and --detach` (job `attach`).

An `options:` text with a `"` that is not closed fails on GitHub, because the quote takes the rest of the command line with it; lci ends the quote at the end of the options and passes ({U}51490808303, `ml-svc5`, job `optq2`).

`docker create` and `docker start` in place of `docker run -d` fix the first two.

{E}'''
C[1275] = f'''The missing quotes work in the other direction too: text after a blank in `working-directory` is read as options of `docker exec`.

Fixture `ml-min-ctrwdq`, GitHub {U}51492607793, container job, step `opt`:

```yaml
- {{id: opt, working-directory: 'sub -u 1:1', run: 'echo "DIFF::uid=$(id -u)"'}}   # the folder `sub` exists
```

GitHub: success, `DIFF::uid=1`. lci: failure, there is no folder `sub -u 1:1`. `sub -e X=1` works on GitHub in the same way ({U}51491190934, `ml-exec1`). Nobody should write this; it only shows that a check for a blank has to look at more than the first word.

{E}'''
C[1281] = f'''A **relative** program in a custom `shell:` also differs in a job container. Runs: {U}51491190934 (`ml-exec1`, job `sh`) and {U}51492607793 (`ml-min-ctrwdq`).

| `shell:` in a job container | GitHub | lci |
|---|---|---|
| `tools/run {{0}}`, `./tools/run {{0}}` (file exists in the workspace) | failure: `Could not find a part of the path` | success |
| `./run.sh {{0}}` | success | success |
| `"sh" {{0}}` | success | **failure** |

`./run.sh {{0}}` in a **host** job is `failure` on GitHub and in lci main; 5b2d0a9 passed it.

lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same for the table.
'''
C[1008] = f'''The same for `container:` and `services:`, when an earlier **job** built the image. On GitHub each job has a new machine, so the pull fails; in lci the image is still there.

Fixture `ml-min-ownimage`, GitHub {U}51492595721:

{wf('ml-min-ownimage')}
GitHub: `build` passes, `test_container` and `test_service` fail in "Initialize containers" (`pull access denied for ml-myapp, repository does not exist or may require 'docker login'`). lci: all three jobs are green, also with `--isolate`. With `--hosted` both jobs fail as on GitHub, so this is a gap of the default mode. A `docker build -t app:ci .` in one job and `container: app:ci` in the next one is a usual first try.

Idea: warn (or fail) when the image of a `container:` or a service was made by a `docker build` / `docker tag` of the same run.

{E}'''
C[1018] = f'''The path of `::error file=` stays a container path in a **job container** too, where `file=$PWD/...` is more usual than in a docker action.

Fixture `ml-min-ctrannot`, GitHub {U}51492613074:

{wf('ml-min-ctrannot')}
| Line of the step | GitHub `path` | lci `file` |
|---|---|---|
| `::error file=$PWD/src/a.c` | `src/a.c` | `/__w/<repo>/<repo>/src/a.c` |
| `::error file=<github.workspace>/src/a.c` | `src/a.c` | `src/a.c` |
| `::error file=src/a.c` | `src/a.c` | `src/a.c` |

`::warning` and `::notice` do the same ({U}51493778443, `ml-mix4`).

The matcher has two more differences in a job container (`ml-mix4`, jobs `anngit` and `annalp`; both without a difference in a host job):

- A matcher line with the **host** path of the workspace (`${{{{ github.workspace }}}}/src/a.c:5`): `src/a.c` on GitHub in an image with git, no `file` in lci.
- In an image **without git** (`alpine:3.20`) `actions/checkout` makes no `.git`, and then no matcher annotation has a file on GitHub (the API shows `.github`). lci shows `src/a.c`.

Likely cause: `internal/runner/annotation.go:parseAnnotation` keeps the `file` property; the map from container to host path is only in `matcher.go:matchFile`.

lci main e0abca6, Linux (Ubuntu 24.04). The path of `::error file=` is the same on 5b2d0a9.
'''
C[64] = f'''The **post** step of a JavaScript action in a local composite action still has no `GITHUB_ACTION_PATH`. On GitHub it has the folder of the composite action, as in the main step.

GitHub {U}51491880406 (`ml-path1`, marker `nestpost_g`): `"GITHUB_ACTION_PATH": "<workspace>/./comp"`, in the host job and in the container job. lci: the variable is missing in both; in the main step it is there.

lci main e0abca6, Linux (Ubuntu 24.04). In 5b2d0a9 the variable is missing in the main step too, so the fix reached only the main step.
'''
json.dump([i for i, _ in I], open(f'{F}/issues-ml.json', 'w'), indent=1, ensure_ascii=False)
for n, t in C.items(): open(f'{F}/ml_c{n}.md', 'w').write(t)
out = ['# ML: job containers, services and docker actions down to the docker command line, lci main e0abca6\n',
 'Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Generators: `findings/ml_gen_*.py`; text of this file and the issues: `findings/ml_write.py`.\n']
for n, (i, dup) in enumerate(I, 1):
    out += [f"## {n}. {i['title']}\n", f"- Key {i['key']}. OS: linux.\n- Duplicate check: {dup}\n", i['body']]
out.append('## Comments for existing issues\n\n' + '\n'.join(f'- #{n}: `findings/ml_c{n}.md`' for n in sorted(C)) + '\n')
out.append(open(f'{F}/ml_tail.txt').read())
open(f'{F}/ml.md', 'w').write('\n'.join(out))
