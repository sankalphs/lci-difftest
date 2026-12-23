# PT: jobs that run in a container, lci main e0abca6

Linux only (Ubuntu 24.04 host, Docker). Every expected value is measured on GitHub. `findings/pt_write.py` writes this file and `issues-pt.json`.

## 1. Job container: the artifact and cache shims read and write the file system of the host: `~` is the home of the host user, `/tmp/x` and `/__w/...` are host paths (false red; host files can get into artifacts, downloads land in the host home)

- Key pt1. OS: linux.
- Duplicate check: none found. The fixture `pw-min-ctrlink` (child PW) is near: links to container paths in an artifact.

Minimal workflow (fixture `pt-min-shimpaths`):

`artifact.yml`:

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    container: debian:12-slim
    outputs: {out: '${{ steps.b.outputs.out }}'}
    steps:
      - id: b
        run: |
          mkdir -p dist /tmp/pt-report ~/.pt-cache
          echo ws > dist/f; echo tmp > /tmp/pt-report/f; echo home > ~/.pt-cache/f
          echo "out=$PWD/dist" >> "$GITHUB_OUTPUT"                 # /__w/<repo>/<repo>/dist
      - {uses: actions/upload-artifact@v4, with: {name: pwd, path: '${{ steps.b.outputs.out }}', if-no-files-found: error}}
      - {if: always(), uses: actions/upload-artifact@v4, with: {name: tmp, path: /tmp/pt-report, if-no-files-found: error}}
      - {if: always(), uses: actions/upload-artifact@v4, with: {name: home, path: ~/.pt-cache, include-hidden-files: true, if-no-files-found: error}}
      - {if: always(), uses: actions/cache/save@v4, with: {path: ~/.pt-cache, key: 'pt-min-${{ github.run_id }}'}}
  use:
    needs: build
    if: always()
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - {continue-on-error: true, uses: actions/download-artifact@v4, with: {name: tmp, path: /tmp/pt-dl}}
      - {continue-on-error: true, uses: actions/download-artifact@v4, with: {name: home, path: ~/pt-dl}}   # lci: writes to the home of the host user
      - {id: c, uses: actions/cache/restore@v4, with: {path: ~/.pt-cache, key: 'pt-min-${{ github.run_id }}'}}
      - run: |
          echo "DIFF::artifact=$(cat /tmp/pt-dl/f) $(cat ~/pt-dl/f)"
          echo "DIFF::cache=${{ steps.c.outputs.cache-hit }} $(cat ~/.pt-cache/f)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270579619 (`success`). The actions run in the container: all three uploads and the cache save find their files; `artifact=tmp home`, `cache=true home`.

**Actual (lci):** `build` fails: `No files were found with the provided path` for `/__w/<repo>/<repo>/dist` (a path that an earlier step wrote to `$GITHUB_OUTPUT` from `$PWD`), for `/tmp/pt-report` and for `~/.pt-cache`. `use` prints `artifact= ` and `cache= `.

It is not only a missing file. When the path exists on the host, lci uses it. By hand, with a marker directory in the home of the user that runs lci, `upload-artifact` with `path: ~/<dir>` in a container job stored the file of the host user, `cache/save` saved it, and `download-artifact` with `path: ~/<dir>` wrote into the home directory of the host user.

**Likely cause:** `internal/shims/artifact_shims.go`: `nodeHomedir` asks the step env for `HOME`, which is not in the container env that lci reads, and falls back to `os.UserHomeDir()` of the host; `pathLine` / `absPath` take an absolute path as a host path. The cache shim uses the same functions. `executor/docker.go:HostPath` already maps mounted container paths back; a path outside every mount needs a copy from or to the container.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-shimpaths   # pushes fx/pt-min-shimpaths, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-shimpaths https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. Job container, lci run by a normal user: download-artifact, cache restore, upload-artifact and a second checkout fail with "permission denied" on files that a step wrote as root in the container (false red)

- Key pt2. OS: linux.
- Duplicate check: no filed issue. The fixture `pw-min-ctrroot` (child PW) tests the same thing: file only one of the two. ADR 0088 says that a *step* after a docker step sees root-owned files, as on GitHub; here GitHub has no error, because its actions run as root in the container.

Minimal workflow (fixture `pt-min-ctrrootfiles`):

`ci.yml`:

```yaml
on: push
jobs:
  up:
    runs-on: ubuntu-latest
    container: debian:12-slim                     # the steps run as root
    steps:
      - run: mkdir -p rep .ptc; f=$(mktemp); echo hi > $f; mv $f rep/report.txt; echo c > .ptc/f; chmod 700 .ptc; ls -la rep   # mktemp: mode 0600
      - {uses: actions/upload-artifact@v4, with: {name: rep, path: rep, if-no-files-found: error}}
      - {uses: actions/cache/save@v4, with: {path: .ptc, key: 'pt-root-${{ github.run_id }}'}}
  down:
    needs: up
    if: always()
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - run: rm -rf rep .ptc; mkdir -p rep .ptc            # root-owned
      - {id: d, continue-on-error: true, uses: actions/download-artifact@v4, with: {name: rep, path: rep}}
      - {id: c, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: .ptc, key: 'pt-root-${{ github.run_id }}'}}
      - run: echo "DIFF::files=$(cat rep/report.txt) $(cat .ptc/f)"; echo "DIFF::o=${{ steps.d.outcome }} ${{ steps.c.outcome }}"
  again:
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p gen/x; echo 1 > gen/x/f; echo changed > README.md
      - uses: actions/checkout@v4                          # cleans what the container wrote
      - run: echo "DIFF::again=$([ -e gen ] && echo kept || echo clean) $(cat README.md)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271687205 (`success`). The steps and the actions both run as root in the container: `files=hi c`, `o=success success`, `again=clean readme`.

**Actual (lci):** As a normal user (uid 1000, in the docker group), the shims run on the host as that user and cannot touch the root-owned files:

- `upload-artifact`: `open <workspace>/rep/report.txt: permission denied` (`mktemp` makes the file 0600).
- `download-artifact` into a directory that a step made: `open <workspace>/rep/f: permission denied`.
- `cache/restore` into such a directory: `open <workspace>/.ptc/f: permission denied`.
- `--isolate`, second `actions/checkout`: `checkout: clean the workspace: unlinkat <workspace>/gen/x/f: permission denied`, the job fails.

The last three were seen with `umask 022` at the start of the steps (the usual umask of a container; the Docker daemon of the test machine gives 0000) and repeated 3 times out of 3 on a clean clone. When root runs lci the uploads, the downloads and the cache pass, so a CI of lci that runs as root does not see this.

**Likely cause:** `internal/executor/docker.go`: the files are given back to the host user only in `close()`, at the end of the leg. The shims in between need it too (a `chown` through the job container before a shim that reads or writes the workspace, or the file work done through the container).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrrootfiles   # pushes fx/pt-min-ctrrootfiles, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrrootfiles https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

Run it as a normal user, not as root. Without `--isolate` the `again` job also prints `kept changed`: that is the shared working tree (documented), not this bug.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. 5b2d0a9 fails the same way for the download and the cache restore (shared tree), so this is not "(main only)".

## 3. Job container on Alpine (musl): a local JavaScript action fails with "exec /__t/node/.../bin/node: no such file or directory" (exit 255); GitHub runs it (false red)

- Key pt3. OS: linux.
- Duplicate check: none found. ADR 0081 says that node actions use the node of the image; the tool cache node came later.

Minimal workflow (fixture `pt-min-nodealpine`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: node:22-alpine
    steps:
      - uses: actions/checkout@v4
      - {id: a, uses: ./action, with: {x: '1'}}
      - run: echo "DIFF::o=${{ steps.a.outputs.o }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270572206 (`success`). The runner sees the Alpine image and uses its own musl build of node: `action=ran`, `o=1`.

**Actual (lci):** `./action: running with node 24.24.0 from the lci tool cache`, then `exec /__t/node/24.24.0/x64/bin/node: no such file or directory`; the step and the job fail. The image `node:22-alpine` even has a working node. The same action works in lci in `debian:12-slim` and `node:22-bookworm` (fixture `pt-ctr3`).

**Likely cause:** `internal/runner/action.go:actionNode`: when the node of the image is not the major version of `runs.using`, lci takes the glibc build from its tool cache. In a musl image it needs a musl build of node, or the node of the image with a version note.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-nodealpine   # pushes fx/pt-min-nodealpine, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-nodealpine https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. Job container from an expression: `container: ${{ matrix.container }}` with a mapping fails with "invalid reference format", and `env:`, `volumes:` or `ports:` as an expression makes lci refuse the file; GitHub runs all of them (false red)

- Key pt4. OS: linux.
- Duplicate check: none found. The same gap for `services:` is reported apart (fixture `pu-min-svcexpr`).

Minimal workflow (fixture `pt-min-ctrexpr`):

`env.yml`:

```yaml
on: push
jobs:
  env:
    strategy: {matrix: {include: [{image: 'alpine:3.20', env: {A: b}}]}}
    runs-on: ubuntu-latest
    container: {image: '${{ matrix.image }}', env: '${{ matrix.env }}'}
    steps: [{run: 'echo "DIFF::v=$A"'}]
```

`matrix.yml`:

```yaml
on: push
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        container:
          - {image: 'alpine:3.20', env: {A: b}, options: --hostname pt}
          - {image: 'debian:12-slim', env: {A: c}}
    runs-on: ubuntu-latest
    container: ${{ matrix.container }}
    steps: [{run: 'echo "DIFF::v=$A $(. /etc/os-release; echo $ID)"'}]
```

`volumes.yml`:

```yaml
on: push
jobs:
  volumes:
    strategy: {matrix: {include: [{image: 'alpine:3.20', volumes: ['/ptvol']}]}}
    runs-on: ubuntu-latest
    container: {image: '${{ matrix.image }}', volumes: '${{ matrix.volumes }}'}
    steps: [{run: 'echo "DIFF::v=$([ -d /ptvol ] && echo dir)"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270481170, https://github.com/sankalphs/lci-difftest/actions/runs/51270481150 and https://github.com/sankalphs/lci-difftest/actions/runs/51270481148 (all `success`): `v=b alpine`, `v=c debian`, `v=b`, `v=dir`. `container`, and each of `env`, `volumes` and `ports`, can be an expression that gives a mapping or a sequence (`fromJSON(...)` or a matrix value).

**Actual (lci):** - `matrix.yml`: `prepare workspace: job container: docker run: exit status 125: docker: invalid reference format`. The mapping is turned into the text `Object` and used as the image.
- `env.yml`: ``cannot unmarshal !!str `${{ mat...` into map[string]string``. `volumes.yml`: the same into `[]string`. The files are invalid, so none of their jobs run.

**Likely cause:** `internal/act/model/workflow.go` (`ContainerSpec` has fixed Go types for `env`, `ports`, `volumes`), `internal/workflow/load.go:convertContainer` and `internal/runner/leg.go:evalContainer`, which evaluates the container expression to a string only.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrexpr   # pushes fx/pt-min-ctrexpr, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrexpr https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. Job container: the parent of the workspace is not mounted: `../build`, `runner.workspace` and `RUNNER_WORKSPACE` do not work, and `working-directory: lnk/..` is cleaned as text (false red)

- Key pt5. OS: linux.
- Duplicate check: #329 (closed) is `lnk/..` on the host; #427 (closed) is the emptying of `runner.workspace`. Neither is about a container.

Minimal workflow (fixture `pt-min-ctrparent`):

`ci.yml`:

```yaml
on: push
jobs:
  sibling:                                 # out-of-source build beside the checkout
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - run: mkdir ../build && echo hi > ../build/f
      - {working-directory: ../build, run: 'echo "DIFF::sibling=$(cat f)"'}
  runner_workspace:                        # CMake starter workflow: ${{ runner.workspace }}/build
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - run: mkdir "$RUNNER_WORKSPACE/build" && echo hi > "$RUNNER_WORKSPACE/build/f"
      - {working-directory: '${{ runner.workspace }}/build', run: 'echo "DIFF::rw=$(cat f)"'}
  symlink:                                 # lnk/.. is the parent of the target
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - run: mkdir -p a/b && touch a/mark && ln -sfn a/b lnk
      - {working-directory: lnk/.., run: 'echo "DIFF::lnk=$([ -f mark ] && echo a || echo workspace)"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270523483 (`success`): `sibling=hi`, `rw=hi`, `lnk=a`. GitHub mounts the whole work directory at `/__w`, so what a step writes beside the checkout is there in the next step, and `runner.workspace` as a working directory is translated.

**Actual (lci):** All three jobs differ. `sibling` and `runner_workspace` fail (a `working-directory` beside the workspace, and `RUNNER_WORKSPACE`, a host path that does not exist in the container; the CMake starter workflow builds in `${{ runner.workspace }}/build`). `symlink` prints `lnk=workspace`: the path is cleaned before the link is resolved.

**Likely cause:** `internal/executor/docker.go`: `jobMounts` mounts only `/__w/<name>/<name>`, not `/__w/<name>`; `toCtr` uses `filepath.Rel` and `path.Join`, which clean `..` as text.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrparent   # pushes fx/pt-min-ctrparent, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrparent https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. Job container: setup-python cannot install a version (it looks for uv inside the image, although the host has it) and setup-uv always fails; an image with another python only gets a warning (false red)

- Key pt6. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-ctruv`):

`ci.yml`:

```yaml
on: push
jobs:
  python:
    runs-on: ubuntu-latest
    container: ubuntu:24.04                  # no python in the image
    steps:
      - {uses: actions/setup-python@v5, with: {python-version: '3.12'}}
      - run: python -c 'import sys; print("DIFF::py=%d.%d" % sys.version_info[:2])'
  otherpython:
    runs-on: ubuntu-latest
    container: python:3.12-slim
    steps:
      - {uses: actions/setup-python@v5, with: {python-version: '3.13'}}
      - run: python -c 'import sys; print("DIFF::py=%d.%d" % sys.version_info[:2]); sys.exit(sys.version_info[:2] != (3, 13))'
  uv:
    runs-on: ubuntu-latest
    container: ubuntu:24.04
    steps:
      - {uses: astral-sh/setup-uv@v6, with: {enable-cache: false}}
      - run: uv --version > /dev/null && echo "DIFF::uv=ok"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271174784 (`success`): python 3.12 in `ubuntu:24.04`, python 3.13 in `python:3.12-slim`, and `uv` in `ubuntu:24.04`.

**Actual (lci):** With uv on the PATH of the host:

- `ubuntu:24.04`: `python is not installed or not on PATH (requested 3.12); lci could not get python 3.12 into the tool cache: uv is not installed`. The job fails.
- `python:3.12-slim`, version 3.13: the same notice and `requested python 3.13 (python-version), found 3.12.16`; the step passes and the next step runs with 3.12.
- `setup-uv`: `uv is not installed or not on PATH`.

setup-node, setup-go and setup-java install into the tool cache in the same images.

**Likely cause:** `internal/shims/toolchain.go` (near line 497): `c.Host.LookPath("uv")`. In a container job this searches the PATH of the container. uv runs on the host here, so the lookup must be on the host. With an image that has uv, lci finds the path in the image and starts it on the host: `fork/exec /usr/local/bin/uv: no such file or directory` (`astral/uv:python3.12-bookworm-slim`, fixture `pt-ctr5`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctruv   # pushes fx/pt-min-ctruv, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctruv https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 7. Job container: after a `GITHUB_PATH` entry, GitHub ignores `PATH` from a step `env:` and from `GITHUB_ENV`; lci uses it (false green)

- Key pt7. OS: linux.
- Duplicate check: none found. #124 is an entry that is added twice to a PATH that already starts with it.

Minimal workflow (fixture `pt-min-ctrpath`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: mkdir -p /opt/env /opt/add; printf '#!/bin/sh\necho env\n' > /opt/env/t; chmod +x /opt/env/t; echo /opt/add >> "$GITHUB_PATH"
      - {id: s, continue-on-error: true, env: {PATH: '/opt/env:/usr/bin:/bin'}, run: 'echo "DIFF::step_env=$PATH"; t'}
      - run: echo "PATH=/opt/env:$PATH" >> "$GITHUB_ENV"
      - {id: g, continue-on-error: true, run: 'echo "DIFF::github_env=$PATH"; t'}
      - run: echo "DIFF::outcome=${{ steps.s.outcome }} ${{ steps.g.outcome }}"
      - run: t                                # GitHub: t not found
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270529859 (`failure`). Once a step has used `GITHUB_PATH`, the PATH of each `docker exec` is the added entries and then the PATH of the image: `step_env=/opt/add:/usr/local/sbin:...`, no `/opt/env`. `t` is not found (exit code 127).

**Actual (lci):** `step_env=/opt/add:/opt/env:/usr/bin:/bin`, and `/opt/env` is also in the PATH after `GITHUB_ENV`. `t` runs and the job is green.

**Likely cause:** `internal/runner/step.go:withPaths` puts the entries before the PATH of the step. In a job container the rest must be the PATH of the container, not of the step.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrpath   # pushes fx/pt-min-ctrpath, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrpath https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 8. Job container: `${{ github.workspace }}` in `container.env`, and after the first `:` of a list in a step `env:`, stays a host path on GitHub; lci translates it (false green)

- Key pt8. OS: linux.
- Duplicate check: none found. The same function has this effect in docker actions (fixture `pu-min-envpath`).

Minimal workflow (fixture `pt-min-ctrwsenv`):

`ci.yml`:

```yaml
on: push
jobs:
  container_env:
    runs-on: ubuntu-latest
    container: {image: 'alpine:3.20', env: {OUT: '${{ github.workspace }}/out'}}
    steps:
      - run: mkdir -p "$OUT"; echo x > "$OUT/f"; echo "DIFF::in_workspace=$([ -f out/f ] && echo yes || echo no)"
      - run: test -f out/f                   # GitHub: fails, OUT is /home/runner/work/... in the container
  list:
    runs-on: ubuntu-latest
    container: python:3.12-slim
    steps:
      - run: mkdir -p a b; echo > a/ma.py; echo > b/mb.py
      - {env: {PYTHONPATH: '${{ github.workspace }}/a:${{ github.workspace }}/b'}, run: 'python -c "import ma" && echo "DIFF::ma=ok"; python -c "import mb" && echo "DIFF::mb=ok"'}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270557780 (`failure`). `github.workspace` is `/home/runner/work/...`, which does not exist in the container. The runner translates a step env value only when the value starts with the path, and only there; it does not translate `container.env`. `in_workspace=no`, `import mb` fails.

**Actual (lci):** `in_workspace=yes`, `ma=ok`, `mb=ok`; both jobs are green.

**Likely cause:** `internal/executor/docker.go:toCtr` maps each part of a `:` list, and `exec` applies `ctrEnv` to the whole env, with the values of `container.env` in it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrwsenv   # pushes fx/pt-min-ctrwsenv, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrwsenv https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 9. Job container without git: GitHub's checkout downloads the files with the REST API (no `.git`, `submodules: true` fails); lci passes and leaves a `.git` (false green)

- Key pt9. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-ctrnogit`):

`gitdir.yml`:

```yaml
on: push
jobs:
  gitdir:
    runs-on: ubuntu-latest
    container: node:22-alpine
    steps:
      - {uses: actions/checkout@v4, with: {fetch-depth: 0}}
      - run: echo "DIFF::gitdir=$([ -e .git ] && echo yes || echo no)"
      - run: node -e 'console.log("HEAD is", require("fs").readFileSync(".git/HEAD","utf8"))'
```

`submodules.yml`:

```yaml
on: push
jobs:
  submodules:
    runs-on: ubuntu-latest
    container: node:22-alpine                # no git in the image
    steps:
      - {uses: actions/checkout@v4, with: {submodules: true}}
      - run: echo "DIFF::ran=yes"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270516931 and https://github.com/sankalphs/lci-difftest/actions/runs/51270516964 (both `failure`). `gitdir=no` even with `fetch-depth: 0`; the next step cannot read `.git/HEAD`. With `submodules: true` the checkout fails: `Input 'submodules' not supported when falling back to download using the GitHub REST API.`

**Actual (lci):** `gitdir=yes`, both files green. This is the usual surprise with `node:*-alpine`, `*-slim` and `debian` images: versions from git, `git describe` in a build plugin or a lint of changed files work in lci only.

**Likely cause:** `internal/shims/checkout.go`: the checkout uses the git of the host and does not look for git (2.18 or higher) in the image. In a shared working tree `.git` cannot go away (documented), but `submodules:` and `ssh-key:` can fail as on GitHub, and a warning that GitHub makes no `.git` would show the rest. `--isolate` can leave `.git` out.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrnogit   # pushes fx/pt-min-ctrnogit, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrnogit https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. Same result with `--isolate`. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 10. Job container with a user that is not the runner user (`options: --user node`, or `USER` in the image): checkout and upload-artifact fail with EACCES on GitHub and pass in lci (false green)

- Key pt10. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-ctruser`):

`ci.yml`:

```yaml
on: push
jobs:
  checkout:
    runs-on: ubuntu-latest
    container: {image: 'node:22-alpine', options: --user node}
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::ran=yes"
  imageuser:                                 # USER curl_user in the image
    runs-on: ubuntu-latest
    container: curlimages/curl:8.11.0
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::ran=yes"
  upload:
    runs-on: ubuntu-latest
    container: {image: 'node:22-alpine', options: --user node}
    steps:
      - {uses: actions/upload-artifact@v4, with: {name: hn, path: /etc/hostname}}
      - run: echo "DIFF::ran=yes"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270549492 (all three jobs `failure`), for example `EACCES: permission denied, open '/__w/_temp/_runner_file_commands/...'`. The actions run as the user of the container, and the directories belong to uid 1001.

**Actual (lci):** All three jobs are green: the shims run on the host as the user that runs lci. setup-node behaves the same (fixture `pt-ctr4`).

**Likely cause:** the shims do not look at the user of the job container. `docker exec <job> id -u`, asked once per leg, is enough to know that an action could not write the file command files.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctruser   # pushes fx/pt-min-ctruser, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctruser https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. In 5b2d0a9 the shims pass too, but the run steps then fail, because `RUNNER_TEMP` was 0700 (#624).

## 11. Job container: `HOME` from a job or step `env:` or from `GITHUB_ENV` is ignored, HOME is always `/github/home` (false red)

- Key pt11. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-ctrhome`):

`ci.yml`:

```yaml
on: push
jobs:
  env:
    runs-on: ubuntu-latest
    container: alpine:3.20
    env: {HOME: /root}                    # the known workaround for tools that need the real home (firefox, rustup, playwright)
    steps:
      - run: echo "DIFF::home=$HOME"; test "$HOME" = /root
  github_env:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: echo "HOME=/root" >> "$GITHUB_ENV"
      - run: echo "DIFF::home=$HOME"; test "$HOME" = /root
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270487831 (`success`): `home=/root` in both jobs. `env: {HOME: /root}` is the known workaround for images whose tools live in `/root` (for example Playwright with Firefox).

**Actual (lci):** `home=/github/home` in both jobs; the steps fail.

**Likely cause:** `internal/executor/docker.go:exec` appends `HOME=/github/home` after the env of the step. On GitHub it is the env of the container (`docker create -e HOME=/github/home`), which a step value overrides.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrhome   # pushes fx/pt-min-ctrhome, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrhome https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 12. `container.options: --entrypoint ...` breaks the job container; GitHub overrides it (false red)

- Key pt12. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-entrypoint`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    strategy: {fail-fast: false, matrix: {opt: ['--entrypoint ""', --entrypoint /bin/sh]}}
    runs-on: ubuntu-latest
    container: {image: 'alpine:3.20', options: '${{ matrix.opt }}'}
    steps: [{run: 'echo "DIFF::ran=yes"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270564501 (`success`). The runner puts its own `--entrypoint "tail"` after the options of the user. `--entrypoint ""` is a common setting for images with an entrypoint.

**Actual (lci):** `--entrypoint ""`: `docker run: exit status 127`, no step runs. `--entrypoint /bin/sh`: the container ends at once and the first step fails.

**Likely cause:** `internal/executor/docker.go:startJob`: `--entrypoint tail` comes before the options, so the option of the user wins. Put it after `containerArgs`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-entrypoint   # pushes fx/pt-min-entrypoint, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-entrypoint https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 13. (low) Job container: the workspace is `/__w/<clone folder>/<clone folder>`, not `/__w/<repo>/<repo>`; a literal path fails when the clone has another name (false red)

- Key pt13. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-ctrrepodir`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - uses: actions/checkout@v4
      - run: cd /__w/lci-difftest/lci-difftest && echo "DIFF::file=$(cat f.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271181023 (`success`): `file=hi`.

**Actual (lci):** `cd: can't cd to /__w/lci-difftest/lci-difftest`, exit code 2, when the clone is in a folder with another name (`git clone <url> r`, a git worktree). The same with `--isolate`; `--hosted` works.

**Likely cause:** `internal/executor/docker.go:jobMounts`: `name := filepath.Base(ws)`. The container path does not depend on the host, so it can use the name from `github.repository`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrrepodir   # pushes fx/pt-min-ctrrepodir, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrrepodir https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 14. (low) Job container: `::add-matcher::` with a file that exists only in the container (`/tmp/m.json`) passes in lci; GitHub fails the step (false green)

- Key pt14. OS: linux.
- Duplicate check: #356 (closed) is a missing or invalid matcher file on the host.

Minimal workflow (fixture `pt-min-ctrmatcher`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: |
          echo '{"problemMatcher":[{"owner":"pt","pattern":[{"regexp":"^E: (.*)$","message":1}]}]}' > /tmp/m.json
          echo "::add-matcher::/tmp/m.json"
          echo "E: broken"
      - run: echo "DIFF::ran=yes"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270500736 (`failure`): `Unable to process command '::add-matcher::/tmp/m.json' successfully.` and `Could not find file '/tmp/m.json'.` The runner reads the file on the host.

**Actual (lci):** the line is only printed; the step and the job are green.

**Likely cause:** `internal/runner/matcher.go:loadMatchers` returns without an error when `HostPath` finds no mount for the path. A rooted path outside every mount can give the same error as a missing file.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrmatcher   # pushes fx/pt-min-ctrmatcher, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrmatcher https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 15. (low) `container.options: --detach` (or `-d`) passes in lci; GitHub fails the job (false green)

- Key pt15. OS: linux.
- Duplicate check: none found.

Minimal workflow (fixture `pt-min-ctrdetach`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: {image: 'alpine:3.20', options: --detach --hostname pt}
    steps: [{run: 'echo "DIFF::ran=yes"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270473852 (`failure`). The runner uses `docker create`, which does not know the flag: `Exit code 125 returned from process: file name '/usr/bin/docker', arguments 'create ...'`.

**Actual (lci):** the job is green.

**Likely cause:** `internal/executor/docker.go:startJob` uses `docker run -d`. `docker create` and `docker start` give the errors of GitHub for all flags that only `run` has.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrdetach   # pushes fx/pt-min-ctrdetach, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrdetach https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 16. (low) Job container: a custom `shell:` whose program is a builtin of sh (`echo {0}`, `test -s {0}`) is "not on PATH"; and the stdin of a step is /dev/null, not a pipe

- Key pt16. OS: linux.
- Duplicate check: none found. #61 (closed) is the stdin of a step on the host.

Minimal workflow (fixture `pt-min-ctrshell`):

`ci.yml`:

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - {id: e, continue-on-error: true, shell: 'echo DIFF::echo=ran {0}', run: x}
      - {id: t, continue-on-error: true, shell: 'time sh -e {0}', run: 'echo "DIFF::time=ran"'}
      - {id: p, continue-on-error: true, shell: 'test -s {0}', run: x}
      - run: echo "DIFF::o=${{ steps.e.outcome }} ${{ steps.t.outcome }} ${{ steps.p.outcome }}"
      - run: echo "DIFF::stdin=$([ -p /dev/stdin ] && echo pipe || { [ -c /dev/stdin ] && echo char; })"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270544761 (`success`): `o=success success success`, `stdin=pipe`.

**Actual (lci):** `o=failure success failure` (`echo is not on PATH in the job container`), `stdin=char`. Both programs exist as files in the image.

**Likely cause:** `internal/executor/docker.go:lookPath` runs `command -v`, which prints the bare name for a builtin, and lci needs a path that starts with `/`. For stdin: `exec` calls `docker exec` without `-i`; the runner uses `docker exec -i`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrshell   # pushes fx/pt-min-ctrshell, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrshell https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 17. (low) Job container: after a step timeout lci kills every process of the step; on GitHub they live on into the next steps (false green)

- Key pt17. OS: linux.
- Duplicate check: #741 (closed) is the same on the host. ADR 0081 introduced the kill in the container.

Minimal workflow (fixture `pt-min-ctrleft`):

`ci.yml`:

```yaml
on: push
jobs:
  timeout:
    runs-on: ubuntu-latest
    container: node:22-alpine
    steps:
      - {id: t, continue-on-error: true, timeout-minutes: 1, run: 'node -e "require(\"http\").createServer((q,r)=>r.end()).listen(8080)"'}
      - run: node -e 'require("http").createServer().listen(8080).on("error",e=>{console.log("DIFF::port="+e.code);process.exit(1)}).on("listening",()=>{console.log("DIFF::port=free");process.exit()})'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270495641 (`failure`): the server of the step that timed out still holds port 8080: `port=EADDRINUSE`.

**Actual (lci):** `port=free`, green. Seen in three fixtures (`pt-min-ctrleft`, `pt-ctr3`, `pt-ctr4`).

**Likely cause:** `internal/executor/docker.go:killExec` stops all processes with the marker of the step. That was a decision (ADR 0081), but since #741 (ADR 0178) lci leaves such processes alive on the host, as GitHub does. The container path did not follow. If the decision stands for containers, please close this one.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pt-min-ctrleft   # pushes fx/pt-min-ctrleft, runs lci, compares
# or by hand (Docker needed)
git clone -q -b fx/pt-min-ctrleft https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## Fixtures

| fixture | purpose | linux | GitHub runs |
|---|---|---|---|
| `pt-min-shimpaths` | pt1 | differs | 51270579619 |
| `pt-min-ctrrootfiles` | pt2 | differs | 51271687205 |
| `pt-min-nodealpine` | pt3 | differs | 51270572206 |
| `pt-min-ctrexpr` | pt4 | differs | 51270481148, 51270481150, 51270481170 |
| `pt-min-ctrparent` | pt5 | differs | 51270523483 |
| `pt-min-ctruv` | pt6 | differs | 51271174784 |
| `pt-min-ctrpath` | pt7 | differs | 51270529859 |
| `pt-min-ctrwsenv` | pt8 | differs | 51270557780 |
| `pt-min-ctrnogit` | pt9 | differs | 51270516931, 51270516964 |
| `pt-min-ctruser` | pt10 | differs | 51270549492 |
| `pt-min-ctrhome` | pt11 | differs | 51270487831 |
| `pt-min-entrypoint` | pt12 | differs | 51270564501 |
| `pt-min-ctrrepodir` | pt13 | differs | 51271181023 |
| `pt-min-ctrmatcher` | pt14 | differs | 51270500736 |
| `pt-min-ctrdetach` | pt15 | differs | 51270473852 |
| `pt-min-ctrshell` | pt16 | differs | 51270544761 |
| `pt-min-ctrleft` | pt17 | differs | 51270495641 |
| `pt-ctr1` | shells, env, options, node action | differs: pt11, pt12, empty env (PU) | 51266119476, 51266119477, 51266119496 |
| `pt-ctr2` | shims, user, git, life cycle, expressions | differs: pt1, pt4, pt5, pt9, pt11, credentials (PU). One run cancelled by me, see notes | 51266520285, 51266520307, 51266520319, 51266520337, 51266520348, 51266520372, 51266520401, 51266520411, 51266520420, 51266520426, 51266520543, 51266520578 |
| `pt-ctr3` | artifacts, node action per image, timeouts, options | differs: pt1, pt3, pt17, empty env (PU) | 51268771427, 51268771479, 51268771513, 51268771521, 51268771575, 51268771613, 51268771645 |
| `pt-ctr4` | users, literal paths, background steps, called workflow | differs: pt10, pt13, pt17, empty env (PU); `match.yml` is invalid YAML (my mistake), redone in pt-real1 | 51269697025, 51269698744, 51269700585, 51269702728, 51269705186, 51269705350, 51269705727, 51269705858, 51269705892 |
| `pt-ctr5` | setup actions per image, legs that share a volume, odd exits and file commands | differs: pt6; shared tree and one leg at a time (documented) | 51270926693, 51270926787 |
| `pt-real1` | python matrix, go, node, C, matchers, with planted failures | python, go and node equal; C differs only by git "dubious ownership" (lci run as root, environment) | 51270088843, 51270088849, 51270088876, 51270088922, 51270088925 |
| `pt-min-ctrsetuppy` | first form of pt6 | differs: pt6 | 51270536995 |
| `pt-min-ctruid` | `--user 1001` and `--user node` | `--user 1001` fails for a host user that is not uid 1001, see notes | 51271693507 |
| `pt-min-ctrname` | `options: --name` | first run equal; second run fails, see notes | 51270509305 |

## Shared with PU (not in issues-pt.json)

- `options: --name X`: the first run is green, but the container and its network stay after the run, because `docker.go:close` removes `lci-<id>-job` by name. The next run fails: `Conflict. The container name ... is already in use`. Fixture `pt-min-ctrname`, https://github.com/sankalphs/lci-difftest/actions/runs/51270509305. Same function as `pu-min-name`.
- An empty `container.env` value (`X: ''`, an unset secret) is not set on GitHub and is `''` in lci. https://github.com/sankalphs/lci-difftest/actions/runs/51266119477. `pu-min-emptyenv` has a job container case.
- `credentials` from unset secrets: GitHub fails "Set up job", lci is green. `pu-min-cred` has the service case.
- Named volumes stay from run to run.

## Shared with PW

- pt2 and `pw-min-ctrroot` are the same finding; pt1 and `pw-min-ctrlink` have the same cause.

## Notes

- `options: --user 1001` is the documented recipe for a job container that is not root. For a host user with another uid the workspace is not writable: `can't create new.txt: Permission denied` (`pt-min-ctruid`, https://github.com/sankalphs/lci-difftest/actions/runs/51271693507 is green). It follows from mounting the working tree of the user; a warning would help. Not filed.
- setup-java writes no `~/.m2/settings.xml` in a container. lci prints a notice (documented for the host, where it protects the files of the user; in a container it would be safe). Not filed.
- A step `timeout-minutes: 0.2` is cut to 0, which means no limit, on both sides. My first run of `pt-ctr2` waited on it, so I cancelled it on GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51266520337).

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

## Filing (orchestrator)
- pt1-pt16 are #990-#1005. pt4 also has pu6, pt8 has pu23, pt15 has pu21. pt17 is a comment on #741 (ADR 0081 chose it). `pt_write.py` makes the texts from before the merge. Upload part of pt2 repeated as uid 1000.
