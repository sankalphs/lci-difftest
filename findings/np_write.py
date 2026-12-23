"""Write issues-np.json, the np_c*.md comments and np.md."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def wf(n): return '```yaml\n' + open(f'{H}/../fixtures/{n}/.github/workflows/w.yml').read().rstrip() + '\n```\n'
def clone(n): return f'git clone -q -b fx/{n} https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{n}\n'
V = '\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".\n'
I = []
def add(fx, title, body, label='bug'): I.append(dict(key=f'np{len(I)+1}', fx=fx, title=title, body=body, label=label))

add('np-min-homelogin', 'A deploy job destroys the logins of the user: `echo "$KEY" > ~/.ssh/id_ed25519`, `base64 -d > ~/.kube/config` and `docker logout` work in the real home folder, also with --isolate and --hosted; their only private SSH key is then an empty file, without a warning, and the deploy job is green',
f'''Minimal workflow (fixture `np-min-homelogin`). The `deploy` job has the usual lines of a deploy job:

{wf('np-min-homelogin')}
**Expected (GitHub):** {R}51418865154: each job has a new home folder. `deploy` passes, `notify` fails (planted: no login in that job), `mirror` passes.

**Actual (lci run, default mode and --isolate --hosted), HOME is a private folder with dummy files:** `deploy` and `notify` pass, `mirror` fails. `warnings` and `gaps` are empty, parity is `complete`. The files of the user after the run (the secrets are not given, so each value is empty):

| File | Before | After |
|---|---|---|
| `~/.ssh/id_ed25519` | the private key of the user | **one empty line** |
| `~/.ssh/known_hosts` | 2 hosts | the 1 host of the job |
| `~/.kube/config` | the clusters of the user | **0 bytes** |
| `~/.aws/credentials` | profiles `default` and `work` | `default` with empty values, `work` is gone |
| `~/.npmrc` | the npm login | an empty token |
| `~/.docker/config.json` | logins for ghcr.io and docker.io | the ghcr.io login is gone (`docker logout`) |

A private key has no other copy. The only sign is `result.missing_secrets`, which names the secrets and not the files.

Three effects of the same cause:

1. **Loss of data** (above). With `--secret NAME` the real value is written, and stays in the home folder as plain text after the run.
2. **False green:** a later job without its own login passes (`notify`), in this run and in each later run.
3. **False red:** a job that expects a new home folder fails: `mkdir ~/.ssh` ("File exists"), `ssh-keygen -f ~/.ssh/id_ed25519` (asks to overwrite). `docker context create` and `docker buildx create --name` pass in the first run and fail in each later run ("already exists").

These commands also change what the user's own tools do after the run (each tested by hand with `--isolate`):

| Command in a step | What the user has after the run |
|---|---|
| `kubectl config use-context ci` | their next `kubectl` goes to the cluster of the job |
| `docker context use`, `docker buildx create --use` | their next `docker` command goes to the host of the job |
| `gcloud config configurations create ci` | `ci` is the active configuration |
| `npm config set registry`, `pip config set global.index-url`, `composer config -g`, `bundle config --global` | the registry or the login of the job |
| `git config --global credential.helper store` with `> ~/.git-credentials` | `~/.gitconfig` is put back with a warning, **`~/.git-credentials` is replaced** without one |
| `gpg` with a new secret key, `ssh-add` | the CI key is in their keyring and in their ssh-agent |

**When it happens:** each `lci run` in a repository that has a deploy or release job on `push`. `lci push` isolates the legs, but that does not change the home folder.

**Design:** ADR 0087 names "a file in `$HOME` stays for the next job" as a known gap, and ADR 0144 puts back `~/.gemrc`, `~/.m2/toolchains.xml`, the rustup default and the global git config, and says that other files stay, "a guard cannot know which file of the home is config and which is a cache". That is right for `~/.cargo`, but the login files are a short and known list. No ADR names the loss of a key, and "Known limits" of the README does not say that steps write in the real home folder.

**Likely cause:** `internal/runner/homefiles.go`, `homeFilePaths`: the list has no login file. Possible changes, from small to large:

- add the login files to that list, so they are put back with the warning that exists: `~/.ssh/*`, `~/.kube/config` (and `KUBECONFIG`), `~/.aws/{{config,credentials}}`, `~/.docker/config.json`, `~/.npmrc`, `~/.yarnrc.yml`, `~/.pypirc`, `~/.netrc`, `~/.git-credentials`, `~/.config/gcloud`, `~/.config/pip/pip.conf`, `~/.cargo/credentials.toml`, `~/.gem/credentials`, `~/.m2/settings.xml`, `~/.composer/auth.json`, `~/.gnupg`. After SIGKILL they stay changed (#1076), so a copy on disk is better than one in memory;
- before the run, a warning for a `run:` step that names one of these paths, or `docker login|logout`, `kubectl config`, `aws configure`;
- with `--hosted` (or a new option), a home folder of the leg.

**Repro** (dummy key, HOME is private)

```sh
{clone('np-min-homelogin')}mkdir -p ../h/.ssh ../h/.kube && echo MY-ONLY-KEY > ../h/.ssh/id_ed25519 && echo mine > ../h/.kube/config
HOME="$(cd ../h && pwd)" lci run --json --no-cache --isolate
cat ../h/.ssh/id_ed25519; wc -c ../h/.kube/config      # an empty line; 0 bytes
```
{V}''')

add('np-min-privimage', '`container:`, `services:` and `docker://` with a private image and no `credentials:` pass: lci pulls with the docker login of the user (`~/.docker/config.json`), also with --isolate and --hosted; GitHub fails with "denied" (false green)',
f'''Minimal workflow (fixture `np-min-privimage`; the image name stands for a private package: GitHub gives the same `denied` for it):

{wf('np-min-privimage')}
**Expected (GitHub):** {R}51418873677: all three jobs fail before the first step: `Error response from daemon: error from registry: denied`, `Docker pull failed with exit code 1`. A runner has no login. The workflow needs `credentials:` (and `packages: read`).

**Actual (lci run), checked by hand with the same three jobs, a registry with a password on 127.0.0.1 and a private HOME:**

| HOME | `container:` | `services:` | `docker://` |
|---|---|---|---|
| no docker login | failure | failure | failure |
| `~/.docker/config.json` has a login for that registry | **success** | **success** | **success** |

The image was removed from the machine before each run. `warnings` and `gaps` are empty. `--isolate` and `--hosted` give the same.

A local docker action with `FROM <private image>` is the same case: in the fixture `np-min-cloudlogin` the job makes its own registry with a password; the build fails on GitHub ({R}51415896173, `docker=from failure, push failure`) and passes in lci with the login of the user (`from success`).

**When it happens:** the team moves its CI image to a private package, or forgets `credentials:` in a new workflow. Each developer has done `docker login ghcr.io`, so the job is green on each machine and red on GitHub. This is different from #1144: here lci itself makes the pull, not a command of a step. #1012 is about `credentials:` with empty values.

**Likely cause:** `internal/executor/docker.go`: `config` is the `DOCKER_CONFIG` for `credentials:`, and `""` is "the host's". For an image of the workflow without `credentials:`, lci could pull with an empty `DOCKER_CONFIG`, as the runner does. If the login of the user is wanted for private setups, a gap or a warning ("pulled with the docker login of this machine, no `credentials:`") would stop the green status.

**Repro** (needs docker; a local registry stands for ghcr.io)

```sh
mkdir t && cd t && git init -q -b main && mkdir -p .github/workflows h/none h/own h/me/.docker
docker run --rm httpd:2-alpine htpasswd -Bbn u dummy > h/htpasswd
docker run -d --name reg -p 127.0.0.1:5010:5000 -v "$PWD/h/htpasswd:/htpasswd:ro" -e REGISTRY_AUTH=htpasswd -e REGISTRY_AUTH_HTPASSWD_REALM=r -e REGISTRY_AUTH_HTPASSWD_PATH=/htpasswd registry:2 && sleep 1
echo dummy | docker --config h/own login -u u --password-stdin 127.0.0.1:5010
docker pull alpine:3.20 && docker tag alpine:3.20 127.0.0.1:5010/ci:1 && docker --config h/own push 127.0.0.1:5010/ci:1 && docker rmi 127.0.0.1:5010/ci:1
printf 'on: push\\njobs:\\n  c:\\n    runs-on: ubuntu-latest\\n    container: 127.0.0.1:5010/ci:1\\n    steps: [{{run: echo ran}}]\\n' > .github/workflows/w.yml
echo h > .gitignore && git add . && git commit -qm i && git remote add origin https://github.com/o/r.git
HOME=$PWD/h/none lci run --json --no-cache        # failure
docker rmi 127.0.0.1:5010/ci:1; cp h/own/config.json h/me/.docker/
HOME=$PWD/h/me lci run --json --no-cache          # success
docker rm -f reg
```
{V}''')

add('np-min-impl', 'setup-python with `pypy3.11` or `graalpy` runs CPython, and setup-java with `semeru`, `graalvm`, `zulu`, ... runs any JDK of that major: no gap, no warning, parity `complete`, also with --strict and --hosted (false green)',
f'''Minimal workflow (fixture `np-min-impl`; `A.java` reads a HotSpot option with `HotSpotDiagnosticMXBean`, which OpenJ9 refuses):

{wf('np-min-impl')}
**Expected (GitHub):** {R}51419681311: `python (pypy3.11)` fails (`module 'sys' has no attribute 'getrefcount'`) and `java (semeru)` fails (`OpenJ9 doesn't support the API`). The other legs pass.

**Actual (lci run, plain, --strict and --hosted):** exit 0, all legs pass. `warnings` and `gaps` are empty, parity is `{{"status": "complete", "gaps": 0}}`, so nothing stops a green status.

| Leg | GitHub runs | lci runs |
|---|---|---|
| `pypy3.11` | pypy, **failure** | **cpython 3.13**, success |
| `graalpy-24.2` | graalpy | cpython 3.13 |
| `semeru` 21 | Eclipse OpenJ9, **failure** | the OpenJDK 21 of the host, success |
| `graalvm` 21 | Oracle GraalVM with `native-image` | the OpenJDK 21 of the host, no `native-image` |

Zulu, Corretto, Microsoft, Oracle, Liberica, JetBrains, Dragonwell, SapMachine and Kona 21 also run the JDK of the host (checked in lci only). The output `distribution` still says `Zulu`, `IBM_Semeru`, and so on.

**When it happens:** libraries with C extensions or tricks with the interpreter have a PyPy leg in the matrix (`python: ['3.12', '3.13', 'pypy3.11']`). It exists only to find what CPython does not show. The leg in lci tests CPython one more time and reports it as the PyPy leg.

**Design:** ADR 0041 says that `pypy` and `graalpy` "cannot be checked: a note says so". It is `cannot check pypy3.11 (only CPython is checked); found python 3.13.18` in `result.shimmed[].notes` and in the log of the step; for Java there is no note at all. ADR 0090 came later: what a run did not test as GitHub does is a gap, and another version of the same tool is one (`version:actions/setup-python`, `failure:version-mismatch`). `distribution: zulu` with `java-version: '17'` on a host with only JDK 21 is such a gap and makes the parity `incomplete`; `pypy3.11` on CPython 3.13 is not, and the difference is larger. ADR 0171 says that other distributions keep the host JDK "and the mismatch warning", but the warning looks at the version only.

**Likely cause:** `internal/shims/version.go`: `pypy` and `graalpy` give `MatchUnknown` with a note, and only a mismatch is a gap. The probe already runs the interpreter, so it can read `sys.implementation.name`; for Java, `java -XshowSettings:properties` gives `java.vm.name` and `java.vendor`. Another implementation should be a mismatch (gap, and failure with `--strict`). For Java, `semeru` and `graalvm` matter most; the other vendors are HotSpot builds, for which a warning may be enough.

**Repro**

```sh
{clone('np-min-impl')}lci run --json --no-cache --strict
```
{V}''')

json.dump(I, open(f'{H}/issues-np.json', 'w'), indent=1, ensure_ascii=False)

C = {}
C[1144] = f'''More tools, same cause: each command in a step that needs a login takes the one of the user. Two fixtures, no secret and no login step in any job. The servers are on 127.0.0.1 inside the job, all logins are dummies, HOME is private.

Fixture `np-min-cloudlogin` (GitHub {R}51415896173) and `np-logins` (GitHub {R}51415910099): **all 13 jobs fail on GitHub** and nothing reaches a server. lci with an empty HOME gives the same. With the login files below, lci is green in all of them, with an empty `warnings` and `gaps`, in the default mode, with `--isolate` and with `--hosted`:

| Command of the step | Login that it takes | What it did in lci |
|---|---|---|
| `aws s3 cp` (`AWS_ACCESS_KEY_ID: ${{{{ secrets.X }}}}` is set to an empty value) | `~/.aws/credentials` | `PUT /np-prod/app.txt` |
| `kubectl delete` | current context of `~/.kube/config` | `DELETE .../configmaps/old` |
| Python `kubernetes`, `load_kube_config()` | the same | `DELETE /api/v1/namespaces/old` |
| Google client library, `google.auth.default()` | `~/.config/gcloud/application_default_credentials.json` | `DELETE /storage/v1/b/np-prod` |
| `docker push`, `docker build` with a private `FROM` | `~/.docker/config.json` | image pushed; base image pulled |
| `cargo publish` | `~/.cargo/credentials.toml` | crate published |
| `gem push` | `~/.gem/credentials` | gem published |
| `mvn deploy:deploy-file` | `<server>` in `~/.m2/settings.xml` | artifact uploaded |
| `composer update` (private repository) | `auth.json` of composer | private package found |
| `curl --netrc-optional -T` | `~/.netrc` | file uploaded |
| `psql -w` | `~/.pgpass` | `drop table` ran |
| `gpg --detach-sign` | the default key in `~/.gnupg` | signed with the key of the user |
| `ssh-add -l` (so also `ssh`, `git` and `rsync` over SSH) | `SSH_AUTH_SOCK` | the key of the user is offered |

The first two are worse than a publish: a deploy job with a misspelled secret, or a repository without the secrets, works on the production account or the current cluster of the developer. An empty `AWS_ACCESS_KEY_ID` is the state that lci itself makes for a secret that is not set, and the AWS tools then go on to the profile file.

`result.missing_secrets` names the two AWS secrets (when the job names secrets at all), but it is not a gap, and the job is `success`.

What could help, without a change for private installs (`npm ci`, `pip install`, `go mod download`):

1. a job that runs, has a name in `missing_secrets`, and is still green: make that a gap. This needs no list of tools and covers the usual case (login step or `env:` with a secret that is not set);
2. a `login:<job>` gap or a warning for a `run:` step with a command that writes elsewhere: the list of this issue, and `aws`, `kubectl`, `helm`, `gcloud`, `az`, `terraform apply`, `docker push`, `mvn deploy`, `gradle publish`, `ssh`, `rsync`;
3. with `--hosted`, which stands for a GitHub-hosted runner, point the login variables to empty files of the leg: `AWS_SHARED_CREDENTIALS_FILE`, `AWS_CONFIG_FILE`, `KUBECONFIG`, `CLOUDSDK_CONFIG`, `DOCKER_CONFIG`, `NPM_CONFIG_USERCONFIG`, `GNUPGHOME`, `PGPASSFILE`, `NETRC`, and remove `SSH_AUTH_SOCK`.

Not tested: `az`, `terraform`, `helm`, `gcloud` with an account, `gradle publish`, keyring. The case that a step *writes* these files is a separate finding (fixture `np-min-homelogin`), and so is the pull of a private `container:` image by lci itself (fixture `np-min-privimage`).

Tested with lci main e0abca6 on Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (`np-min-cloudlogin`).
'''
C[1098] = f'''One more file of the user that changes results, also with `--isolate`: `~/.cargo/config.toml`. Fixture `np-min-cargohome`: the job `build` runs `cargo build --release && ./target/release/np`; the job `test` has a planted bug, a test that needs the AVX2 target feature, which the build does not enable.

| `[build]` in `~/.cargo/config.toml` | job | GitHub ({R}51419301672) | lci |
|---|---|---|---|
| (no file) | `build` / `test` | success / failure | success / failure |
| `target-dir = "<one folder for all projects>"` | `build` | success | **failure** (`./target/release/np: No such file or directory`) |
| `rustflags = ["-C", "target-cpu=native"]` | `test` | failure | **success** |

Both settings are usual on a developer machine. `warnings` is empty.

Tested with lci main e0abca6 on Linux (Ubuntu 24.04).
'''
C[50] = f'''Still so on main e0abca6 (Linux): setup-go@v5 with `go-version-file: .tool-versions` (`golang 1.24.4`). GitHub fails with `Unable to find Go version 'golang 1.24.4 ...'`, {R}51416881538 (fixture `np-gowork`, leg `v5, .tool-versions`); lci installs go 1.24.4 and the job goes on, without a gap. Only v6 and later read `.tool-versions`. The case is in an earlier comment here. The cause is `internal/shims/versionfile.go`, the case `tool == "go" && base == ".tool-versions"`, which does not look at the major version.
'''
for n, t in C.items(): open(f'{H}/np_c{n}.md', 'w').write(t)

M = ['''# NP: logins and cloud tools of the user; setup shims with small real projects, lci main e0abca6

Linux only (Ubuntu 24.04 host). Dummy logins only, HOME always private, every server on 127.0.0.1 inside the job. No cloud and no public registry was contacted with a login. Written by `findings/np_write.py`.
Comments: `np_c1144.md` (table of 13 tools), `np_c1098.md`, `np_c50.md` (#50 is closed).
''']
for n, x in enumerate(I, 1):
    M.append(f"## {n}. {x['title']}\n\n- Key {x['key']}. OS: linux. Label: {x['label']}.\n- Duplicate check: `dd.py`, findings/issues-*.json: no match (related issues are named in the text).\n\n{x['body']}\n")
M.append(f'''## Fixtures

| fixture | GitHub run | lci (Linux) |
|---|---|---|
| np-min-homelogin | {R}51418865154 | np1 (diffs `notify`, `mirror`) |
| np-min-privimage | {R}51418873677 | same conclusions without a login; with one: np2 |
| np-min-impl | {R}51419681311 | np3 |
| np-min-cloudlogin | {R}51415896173 | MATCH with an empty HOME; with logins: comment #1144 |
| np-logins | {R}51415910099 | same with an empty HOME (by hand); with logins: comment #1144 |
| np-min-cargohome | {R}51419301672 | MATCH; with `~/.cargo/config.toml`: comment #1098 |
| np-gowork | {R}51416881538 | only `v5, .tool-versions` differs: comment #50 |
| np-pylist | {R}51417219370 | `pip3.12` after a list of versions is the pip of 3.13 (lci gives a `version:` gap); `python3.14` in the 3.13t leg is a tool of the runner image |
| np-javafile | {R}51417500159 | only a list of versions differs (`JAVA_HOME_17_X64`): known as pd15, with a gap |
| np-dotnetws | {R}51419113110 | only `dotnet --version` outside the repository differs (newer SDK of the runner image) |
| np-pnpmws | {R}51417890508 | MATCH |
| np-berry | {R}51417898824 | MATCH |
| np-bunlock | {R}51419310839 | MATCH |
| np-shimmix | {R}51420260671 | only python 3.12.7 differs: no build for the Ubuntu 26.04 image of GitHub; lci has a `version:` gap |

## Equal on GitHub and in lci

- setup-go v5 and v6: `go.work` with a toolchain line, `go.mod`, `.tool-versions` (v6), `GOTOOLCHAIN`, a module that needs a newer Go, workspace tests, `go tool`, in a composite action with a matrix and `-race`.
- setup-python: a list of 3 versions (`python3.11` to `python3.13` on PATH, output, nox and tox with these interpreters), pyproject.toml `requires-python` in a composite action, 3.13t and 3.14t (GIL off, a wheel with a C extension for the right ABI), two setups in one job, `.python-version` with 2 lines, `mise.toml`.
- setup-java v5: `.sdkmanrc` (also without `distribution`), `.tool-versions`, `.java-version`, Maven tests with the selected JDK.
- setup-dotnet v5: `dotnet-version: 8.0.x` with `global.json` (`rollForward: latestFeature`), NuGet.config, tests for net8.0 and net9.0 (planted bug on net8.0 only).
- corepack: pnpm 10 from `packageManager`, setup-node `cache: pnpm`, workspace with a catalog, frozen lock file, `pnpm deploy --prod`, an undeclared dependency (planted), `yarn` refused in a pnpm project; yarn 4 with PnP and zero installs, `--immutable --immutable-cache --check-cache`; setup-node v5 with `packageManager: pnpm` and no pnpm; `volta.extends`.
- setup-bun v2: `packageManager`, workspaces, a `bun.lock` that is out of date (planted).
- `np-pnpmws` and `np-berry` also with `--isolate`, a second run with the leg cache, and shared mode after it.

## Not verified

- Hosts that the proxy refuses: downloads.python.org (PyPy), dl.deno.land, api.sdkman.io, aka.ms (setup-dotnet with `dotnet-quality`), repo.yarnpkg.com (yarn came from the npm registry), corretto.aws and api.azul.com, releases.astral.sh, bun releases on github.com. So no PyPy, Corretto, Zulu or Semeru ran here; what they do is from the GitHub runs.
- setup-ruby, setup-deno, R and Julia: lci has no shim, and the rules of this round leave out actions without one.
- `az`, `terraform`, `helm`, `gcloud` with an account, keyring, `gradle publish`, NuGet logins, GOPROXY logins, a real `ssh` connection.
- `lci push` (not allowed here): the text on it in np1 is from ADR 0109 and the `--isolate` runs.
- Files of a private image on ghcr.io: np2 uses a name that gives `denied` on GitHub, and a local registry for lci.
''')
open(f'{H}/np.md', 'w').write('\n'.join(M))
