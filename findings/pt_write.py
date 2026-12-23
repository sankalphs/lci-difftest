"""Writes findings/pt.md and findings/issues-pt.json."""
import glob, json, os
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
SAME = 'lci 5b2d0a9 behaves the same, so this is not "(main only)".'
F = []
def yml(fx):
    fs = sorted(glob.glob(f'{R}/fixtures/{fx}/.github/workflows/*.yml'))
    return '\n\n'.join(f'`{os.path.basename(p)}`:\n\n```yaml\n{open(p).read().rstrip()}\n```' for p in fs)
def add(fx, title, exp, act, cause, vers=SAME, dup='none found.', extra=''):
    b = f'Minimal workflow (fixture `{fx}`):\n\n{yml(fx)}\n\n**Expected (GitHub):** {exp}\n\n**Actual (lci):** {act}\n\n**Likely cause:** {cause}\n\n**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares\n# or by hand (Docker needed)\ngit clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r\nlci run --json --no-cache\n```\n{extra}\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. {vers}\n'
    F.append((dict(key=f'pt{len(F)+1}', fx=fx, title=title, body=b, label='bug'), dup))

add('pt-min-shimpaths',
 'Job container: the artifact and cache shims read and write the file system of the host: `~` is the home of the host user, `/tmp/x` and `/__w/...` are host paths (false red; host files can get into artifacts, downloads land in the host home)',
 f'{RUN}51270579619 (`success`). The actions run in the container: all three uploads and the cache save find their files; `artifact=tmp home`, `cache=true home`.',
 '''`build` fails: `No files were found with the provided path` for `/__w/<repo>/<repo>/dist` (a path that an earlier step wrote to `$GITHUB_OUTPUT` from `$PWD`), for `/tmp/pt-report` and for `~/.pt-cache`. `use` prints `artifact= ` and `cache= `.

It is not only a missing file. When the path exists on the host, lci uses it. By hand, with a marker directory in the home of the user that runs lci, `upload-artifact` with `path: ~/<dir>` in a container job stored the file of the host user, `cache/save` saved it, and `download-artifact` with `path: ~/<dir>` wrote into the home directory of the host user.''',
 '`internal/shims/artifact_shims.go`: `nodeHomedir` asks the step env for `HOME`, which is not in the container env that lci reads, and falls back to `os.UserHomeDir()` of the host; `pathLine` / `absPath` take an absolute path as a host path. The cache shim uses the same functions. `executor/docker.go:HostPath` already maps mounted container paths back; a path outside every mount needs a copy from or to the container.',
 dup='none found. The fixture `pw-min-ctrlink` (child PW) is near: links to container paths in an artifact.')

add('pt-min-ctrrootfiles',
 'Job container, lci run by a normal user: download-artifact, cache restore, upload-artifact and a second checkout fail with "permission denied" on files that a step wrote as root in the container (false red)',
 f'{RUN}51271687205 (`success`). The steps and the actions both run as root in the container: `files=hi c`, `o=success success`, `again=clean readme`.',
 '''As a normal user (uid 1000, in the docker group), the shims run on the host as that user and cannot touch the root-owned files:

- `upload-artifact`: `open <workspace>/rep/report.txt: permission denied` (`mktemp` makes the file 0600).
- `download-artifact` into a directory that a step made: `open <workspace>/rep/f: permission denied`.
- `cache/restore` into such a directory: `open <workspace>/.ptc/f: permission denied`.
- `--isolate`, second `actions/checkout`: `checkout: clean the workspace: unlinkat <workspace>/gen/x/f: permission denied`, the job fails.

The last three were seen with `umask 022` at the start of the steps (the usual umask of a container; the Docker daemon of the test machine gives 0000) and repeated 3 times out of 3 on a clean clone. When root runs lci the uploads, the downloads and the cache pass, so a CI of lci that runs as root does not see this.''',
 '`internal/executor/docker.go`: the files are given back to the host user only in `close()`, at the end of the leg. The shims in between need it too (a `chown` through the job container before a shim that reads or writes the workspace, or the file work done through the container).',
 vers='5b2d0a9 fails the same way for the download and the cache restore (shared tree), so this is not "(main only)".',
 dup='no filed issue. The fixture `pw-min-ctrroot` (child PW) tests the same thing: file only one of the two. ADR 0088 says that a *step* after a docker step sees root-owned files, as on GitHub; here GitHub has no error, because its actions run as root in the container.',
 extra='\nRun it as a normal user, not as root. Without `--isolate` the `again` job also prints `kept changed`: that is the shared working tree (documented), not this bug.\n')

add('pt-min-nodealpine',
 'Job container on Alpine (musl): a local JavaScript action fails with "exec /__t/node/.../bin/node: no such file or directory" (exit 255); GitHub runs it (false red)',
 f'{RUN}51270572206 (`success`). The runner sees the Alpine image and uses its own musl build of node: `action=ran`, `o=1`.',
 '`./action: running with node 24.24.0 from the lci tool cache`, then `exec /__t/node/24.24.0/x64/bin/node: no such file or directory`; the step and the job fail. The image `node:22-alpine` even has a working node. The same action works in lci in `debian:12-slim` and `node:22-bookworm` (fixture `pt-ctr3`).',
 '`internal/runner/action.go:actionNode`: when the node of the image is not the major version of `runs.using`, lci takes the glibc build from its tool cache. In a musl image it needs a musl build of node, or the node of the image with a version note.',
 dup='none found. ADR 0081 says that node actions use the node of the image; the tool cache node came later.')

add('pt-min-ctrexpr',
 'Job container from an expression: `container: ${{ matrix.container }}` with a mapping fails with "invalid reference format", and `env:`, `volumes:` or `ports:` as an expression makes lci refuse the file; GitHub runs all of them (false red)',
 f'{RUN}51270481170, {RUN}51270481150 and {RUN}51270481148 (all `success`): `v=b alpine`, `v=c debian`, `v=b`, `v=dir`. `container`, and each of `env`, `volumes` and `ports`, can be an expression that gives a mapping or a sequence (`fromJSON(...)` or a matrix value).',
 '''- `matrix.yml`: `prepare workspace: job container: docker run: exit status 125: docker: invalid reference format`. The mapping is turned into the text `Object` and used as the image.
- `env.yml`: ``cannot unmarshal !!str `${{ mat...` into map[string]string``. `volumes.yml`: the same into `[]string`. The files are invalid, so none of their jobs run.''',
 '`internal/act/model/workflow.go` (`ContainerSpec` has fixed Go types for `env`, `ports`, `volumes`), `internal/workflow/load.go:convertContainer` and `internal/runner/leg.go:evalContainer`, which evaluates the container expression to a string only.',
 dup='none found. The same gap for `services:` is reported apart (fixture `pu-min-svcexpr`).')

add('pt-min-ctrparent',
 'Job container: the parent of the workspace is not mounted: `../build`, `runner.workspace` and `RUNNER_WORKSPACE` do not work, and `working-directory: lnk/..` is cleaned as text (false red)',
 f'{RUN}51270523483 (`success`): `sibling=hi`, `rw=hi`, `lnk=a`. GitHub mounts the whole work directory at `/__w`, so what a step writes beside the checkout is there in the next step, and `runner.workspace` as a working directory is translated.',
 'All three jobs differ. `sibling` and `runner_workspace` fail (a `working-directory` beside the workspace, and `RUNNER_WORKSPACE`, a host path that does not exist in the container; the CMake starter workflow builds in `${{ runner.workspace }}/build`). `symlink` prints `lnk=workspace`: the path is cleaned before the link is resolved.',
 '`internal/executor/docker.go`: `jobMounts` mounts only `/__w/<name>/<name>`, not `/__w/<name>`; `toCtr` uses `filepath.Rel` and `path.Join`, which clean `..` as text.',
 dup='#329 (closed) is `lnk/..` on the host; #427 (closed) is the emptying of `runner.workspace`. Neither is about a container.')

add('pt-min-ctruv',
 'Job container: setup-python cannot install a version (it looks for uv inside the image, although the host has it) and setup-uv always fails; an image with another python only gets a warning (false red)',
 f'{RUN}51271174784 (`success`): python 3.12 in `ubuntu:24.04`, python 3.13 in `python:3.12-slim`, and `uv` in `ubuntu:24.04`.',
 '''With uv on the PATH of the host:

- `ubuntu:24.04`: `python is not installed or not on PATH (requested 3.12); lci could not get python 3.12 into the tool cache: uv is not installed`. The job fails.
- `python:3.12-slim`, version 3.13: the same notice and `requested python 3.13 (python-version), found 3.12.16`; the step passes and the next step runs with 3.12.
- `setup-uv`: `uv is not installed or not on PATH`.

setup-node, setup-go and setup-java install into the tool cache in the same images.''',
 '`internal/shims/toolchain.go` (near line 497): `c.Host.LookPath("uv")`. In a container job this searches the PATH of the container. uv runs on the host here, so the lookup must be on the host. With an image that has uv, lci finds the path in the image and starts it on the host: `fork/exec /usr/local/bin/uv: no such file or directory` (`astral/uv:python3.12-bookworm-slim`, fixture `pt-ctr5`).')

add('pt-min-ctrpath',
 'Job container: after a `GITHUB_PATH` entry, GitHub ignores `PATH` from a step `env:` and from `GITHUB_ENV`; lci uses it (false green)',
 f'{RUN}51270529859 (`failure`). Once a step has used `GITHUB_PATH`, the PATH of each `docker exec` is the added entries and then the PATH of the image: `step_env=/opt/add:/usr/local/sbin:...`, no `/opt/env`. `t` is not found (exit code 127).',
 '`step_env=/opt/add:/opt/env:/usr/bin:/bin`, and `/opt/env` is also in the PATH after `GITHUB_ENV`. `t` runs and the job is green.',
 '`internal/runner/step.go:withPaths` puts the entries before the PATH of the step. In a job container the rest must be the PATH of the container, not of the step.',
 dup='none found. #124 is an entry that is added twice to a PATH that already starts with it.')

add('pt-min-ctrwsenv',
 'Job container: `${{ github.workspace }}` in `container.env`, and after the first `:` of a list in a step `env:`, stays a host path on GitHub; lci translates it (false green)',
 f'{RUN}51270557780 (`failure`). `github.workspace` is `/home/runner/work/...`, which does not exist in the container. The runner translates a step env value only when the value starts with the path, and only there; it does not translate `container.env`. `in_workspace=no`, `import mb` fails.',
 '`in_workspace=yes`, `ma=ok`, `mb=ok`; both jobs are green.',
 '`internal/executor/docker.go:toCtr` maps each part of a `:` list, and `exec` applies `ctrEnv` to the whole env, with the values of `container.env` in it.',
 dup='none found. The same function has this effect in docker actions (fixture `pu-min-envpath`).')

add('pt-min-ctrnogit',
 'Job container without git: GitHub\'s checkout downloads the files with the REST API (no `.git`, `submodules: true` fails); lci passes and leaves a `.git` (false green)',
 f'{RUN}51270516931 and {RUN}51270516964 (both `failure`). `gitdir=no` even with `fetch-depth: 0`; the next step cannot read `.git/HEAD`. With `submodules: true` the checkout fails: `Input \'submodules\' not supported when falling back to download using the GitHub REST API.`',
 '`gitdir=yes`, both files green. This is the usual surprise with `node:*-alpine`, `*-slim` and `debian` images: versions from git, `git describe` in a build plugin or a lint of changed files work in lci only.',
 '`internal/shims/checkout.go`: the checkout uses the git of the host and does not look for git (2.18 or higher) in the image. In a shared working tree `.git` cannot go away (documented), but `submodules:` and `ssh-key:` can fail as on GitHub, and a warning that GitHub makes no `.git` would show the rest. `--isolate` can leave `.git` out.',
 vers='Same result with `--isolate`. ' + SAME)

add('pt-min-ctruser',
 'Job container with a user that is not the runner user (`options: --user node`, or `USER` in the image): checkout and upload-artifact fail with EACCES on GitHub and pass in lci (false green)',
 f'{RUN}51270549492 (all three jobs `failure`), for example `EACCES: permission denied, open \'/__w/_temp/_runner_file_commands/...\'`. The actions run as the user of the container, and the directories belong to uid 1001.',
 'All three jobs are green: the shims run on the host as the user that runs lci. setup-node behaves the same (fixture `pt-ctr4`).',
 'the shims do not look at the user of the job container. `docker exec <job> id -u`, asked once per leg, is enough to know that an action could not write the file command files.',
 vers='In 5b2d0a9 the shims pass too, but the run steps then fail, because `RUNNER_TEMP` was 0700 (#624).')

add('pt-min-ctrhome',
 'Job container: `HOME` from a job or step `env:` or from `GITHUB_ENV` is ignored, HOME is always `/github/home` (false red)',
 f'{RUN}51270487831 (`success`): `home=/root` in both jobs. `env: {{HOME: /root}}` is the known workaround for images whose tools live in `/root` (for example Playwright with Firefox).',
 '`home=/github/home` in both jobs; the steps fail.',
 '`internal/executor/docker.go:exec` appends `HOME=/github/home` after the env of the step. On GitHub it is the env of the container (`docker create -e HOME=/github/home`), which a step value overrides.')

add('pt-min-entrypoint',
 '`container.options: --entrypoint ...` breaks the job container; GitHub overrides it (false red)',
 f'{RUN}51270564501 (`success`). The runner puts its own `--entrypoint "tail"` after the options of the user. `--entrypoint ""` is a common setting for images with an entrypoint.',
 '`--entrypoint ""`: `docker run: exit status 127`, no step runs. `--entrypoint /bin/sh`: the container ends at once and the first step fails.',
 '`internal/executor/docker.go:startJob`: `--entrypoint tail` comes before the options, so the option of the user wins. Put it after `containerArgs`.')

add('pt-min-ctrrepodir',
 '(low) Job container: the workspace is `/__w/<clone folder>/<clone folder>`, not `/__w/<repo>/<repo>`; a literal path fails when the clone has another name (false red)',
 f'{RUN}51271181023 (`success`): `file=hi`.',
 '`cd: can\'t cd to /__w/lci-difftest/lci-difftest`, exit code 2, when the clone is in a folder with another name (`git clone <url> r`, a git worktree). The same with `--isolate`; `--hosted` works.',
 '`internal/executor/docker.go:jobMounts`: `name := filepath.Base(ws)`. The container path does not depend on the host, so it can use the name from `github.repository`.')

add('pt-min-ctrmatcher',
 '(low) Job container: `::add-matcher::` with a file that exists only in the container (`/tmp/m.json`) passes in lci; GitHub fails the step (false green)',
 f'{RUN}51270500736 (`failure`): `Unable to process command \'::add-matcher::/tmp/m.json\' successfully.` and `Could not find file \'/tmp/m.json\'.` The runner reads the file on the host.',
 'the line is only printed; the step and the job are green.',
 '`internal/runner/matcher.go:loadMatchers` returns without an error when `HostPath` finds no mount for the path. A rooted path outside every mount can give the same error as a missing file.',
 dup='#356 (closed) is a missing or invalid matcher file on the host.')

add('pt-min-ctrdetach',
 '(low) `container.options: --detach` (or `-d`) passes in lci; GitHub fails the job (false green)',
 f'{RUN}51270473852 (`failure`). The runner uses `docker create`, which does not know the flag: `Exit code 125 returned from process: file name \'/usr/bin/docker\', arguments \'create ...\'`.',
 'the job is green.',
 '`internal/executor/docker.go:startJob` uses `docker run -d`. `docker create` and `docker start` give the errors of GitHub for all flags that only `run` has.')

add('pt-min-ctrshell',
 '(low) Job container: a custom `shell:` whose program is a builtin of sh (`echo {0}`, `test -s {0}`) is "not on PATH"; and the stdin of a step is /dev/null, not a pipe',
 f'{RUN}51270544761 (`success`): `o=success success success`, `stdin=pipe`.',
 '`o=failure success failure` (`echo is not on PATH in the job container`), `stdin=char`. Both programs exist as files in the image.',
 '`internal/executor/docker.go:lookPath` runs `command -v`, which prints the bare name for a builtin, and lci needs a path that starts with `/`. For stdin: `exec` calls `docker exec` without `-i`; the runner uses `docker exec -i`.',
 dup='none found. #61 (closed) is the stdin of a step on the host.')

add('pt-min-ctrleft',
 '(low) Job container: after a step timeout lci kills every process of the step; on GitHub they live on into the next steps (false green)',
 f'{RUN}51270495641 (`failure`): the server of the step that timed out still holds port 8080: `port=EADDRINUSE`.',
 '`port=free`, green. Seen in three fixtures (`pt-min-ctrleft`, `pt-ctr3`, `pt-ctr4`).',
 '`internal/executor/docker.go:killExec` stops all processes with the marker of the step. That was a decision (ADR 0081), but since #741 (ADR 0178) lci leaves such processes alive on the host, as GitHub does. The container path did not follow. If the decision stands for containers, please close this one.',
 dup='#741 (closed) is the same on the host. ADR 0081 introduced the kill in the container.')

T = [
 ('pt-ctr1', 'shells, env, options, node action', 'differs: pt11, pt12, empty env (PU)'),
 ('pt-ctr2', 'shims, user, git, life cycle, expressions', 'differs: pt1, pt4, pt5, pt9, pt11, credentials (PU). One run cancelled by me, see notes'),
 ('pt-ctr3', 'artifacts, node action per image, timeouts, options', 'differs: pt1, pt3, pt17, empty env (PU)'),
 ('pt-ctr4', 'users, literal paths, background steps, called workflow', 'differs: pt10, pt13, pt17, empty env (PU); `match.yml` is invalid YAML (my mistake), redone in pt-real1'),
 ('pt-ctr5', 'setup actions per image, legs that share a volume, odd exits and file commands', 'differs: pt6; shared tree and one leg at a time (documented)'),
 ('pt-real1', 'python matrix, go, node, C, matchers, with planted failures', 'python, go and node equal; C differs only by git "dubious ownership" (lci run as root, environment)'),
 ('pt-min-ctrsetuppy', 'first form of pt6', 'differs: pt6'),
 ('pt-min-ctruid', '`--user 1001` and `--user node`', '`--user 1001` fails for a host user that is not uid 1001, see notes'),
 ('pt-min-ctrname', '`options: --name`', 'first run equal; second run fails, see notes'),
]
json.dump([f for f, _ in F], open(f'{D}/issues-pt.json', 'w'), indent=1, ensure_ascii=False)
def runs(fx):
    try: u = sorted(x['url'].split('/')[-1] for x in json.load(open(f'{R}/out/{fx}/gh.json'))['runs'])
    except Exception: return '51266520337 (cancelled) and the other runs of the branch'
    return ', '.join(u)
o = ['# PT: jobs that run in a container, lci main e0abca6\n\nLinux only (Ubuntu 24.04 host, Docker). Every expected value is measured on GitHub. `findings/pt_write.py` writes this file and `issues-pt.json`.\n']
for f, dup in F:
    o.append(f"\n## {f['key'][2:]}. {f['title']}\n\n- Key {f['key']}. OS: linux.\n- Duplicate check: {dup}\n\n{f['body']}")
o.append('\n## Fixtures\n\n| fixture | purpose | linux | GitHub runs |\n|---|---|---|---|\n')
for f, _ in F: o.append(f"| `{f['fx']}` | {f['key']} | differs | {runs(f['fx'])} |\n")
for fx, p, r in T: o.append(f'| `{fx}` | {p} | {r} | {runs(fx)} |\n')
o.append(f"""
## Shared with PU (not in issues-pt.json)

- `options: --name X`: the first run is green, but the container and its network stay after the run, because `docker.go:close` removes `lci-<id>-job` by name. The next run fails: `Conflict. The container name ... is already in use`. Fixture `pt-min-ctrname`, {RUN}51270509305. Same function as `pu-min-name`.
- An empty `container.env` value (`X: ''`, an unset secret) is not set on GitHub and is `''` in lci. {RUN}51266119477. `pu-min-emptyenv` has a job container case.
- `credentials` from unset secrets: GitHub fails "Set up job", lci is green. `pu-min-cred` has the service case.
- Named volumes stay from run to run.

## Shared with PW

- pt2 and `pw-min-ctrroot` are the same finding; pt1 and `pw-min-ctrlink` have the same cause.

## Notes

- `options: --user 1001` is the documented recipe for a job container that is not root. For a host user with another uid the workspace is not writable: `can't create new.txt: Permission denied` (`pt-min-ctruid`, {RUN}51271693507 is green). It follows from mounting the working tree of the user; a warning would help. Not filed.
- setup-java writes no `~/.m2/settings.xml` in a container. lci prints a notice (documented for the host, where it protects the files of the user; in a container it would be safe). Not filed.
- A step `timeout-minutes: 0.2` is cut to 0, which means no limit, on both sides. My first run of `pt-ctr2` waited on it, so I cancelled it on GitHub ({RUN}51266520337).

## Environment effects that are not bugs

- The Docker daemon of the test machine gives containers umask 0000.
- git "dubious ownership": lci as root does not show it. lci as uid 1001 gives the result of GitHub.

## Runs repeated

`/etc` of the test machine had wrong modes from 06:59 to 07:04 UTC (another test). All runs as a normal user in that time and from 06:47 were repeated after the repair, with the same results; pt2 quotes the repeated runs.

## Matched

Default shell and custom shells with a real path; `defaults.run`; missing shells; exit codes 42, 137, 139, 143; `GITHUB_PATH` order; `hashFiles`; composite actions; job and step timeouts, `always()` and `cancelled()`, fail-fast; background processes across steps; an image that does not exist or has no `tail`; `--init`, `--tmpfs`, `--hostname`, `--cpus`, `--memory`, `--ulimit`, `--shm-size`, `--add-host`, `--env`; ports and volumes as literals; image from needs, inputs and matrix; empty image; job outputs and summary; setup-node, setup-go and setup-java in glibc images; `job.container.id`; containers and networks after SIGINT and SIGTERM; the message with `LCI_DOCKER=0`.

## Not verified

- Two container legs at the same time were run only for fail-fast (`--parallel 3`); no test of port or volume conflicts in parallel.
- `lci run --failed`, and reuse of container legs from the leg cache.
- Private registry credentials that work, and images for another CPU.
- Nothing was tested on Windows or WSL.
""")
open(f'{D}/pt.md', 'w').write(''.join(o))
print(len(F), 'issues')
