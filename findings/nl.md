# NL: the machine and shell setup of real developers, lci main e0abca6

Linux only (Ubuntu 24.04 host and containers). The GitHub side is the plain run of each fixture; lci ran with one host setting at a time. This file and `issues-nl.json` are written by `findings/nl_write.py`.

## 1. setup-node with asdf, Volta or nodenv: lci says "node 22", but a step in a subfolder with its own version file runs Node 20: the shim keeps the version manager on PATH (false green)

- Key nl1, fixture `nl-min-nodeshim`. OS: linux.
- Duplicate check: dd.py "asdf|nodenv|mise", "volta", "nvm": only version file parsing (#368, #581, #645).

Minimal workflow (fixture `nl-min-nodeshim`; `legacy/` has `.tool-versions`, `.node-version` and `volta.node` in `package.json`, all 20.20.2):

```yaml
name: nl-min-nodeshim
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: { node-version: 22 }
      - run: echo "DIFF::root=$(node -v | cut -d. -f1)"
      - working-directory: legacy      # legacy/.tool-versions still says 20
        run: |
          echo "DIFF::legacy=$(node -v | cut -d. -f1)"
          npm test -s                  # planted bug: `assert { type: 'json' }` is a syntax error in Node 22
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51405063489: `root=v22`, `legacy=v22`, the job fails (planted: Node 22 has no import assertions). lci without a version manager gives the same.

**Actual (lci run --isolate), with Node 22 as the default of the version manager:**

| on PATH | `root` | `legacy` | job |
|---|---|---|---|
| plain node 22 | v22 | v22 | failure |
| asdf 0.18.0 shims | v22 | **v20** | **success** |
| Volta 2.0.2 | v22 | **v20** | **success** |
| nodenv 1.6.2 shims | v22 | **v20** | **success** |

`mismatch` is false, `notes` and `warnings` are empty, and `--strict` passes too. The default mode and `--isolate` give the same.

The `node` of these tools is a small program that picks a version by the current folder at each start. The shim runs `node --version` once in the workspace root, sees 22, and leaves PATH as it is. A later step in another folder gets another version. So "setup-node: node 22" is true only for the folder where the shim looked. It also changes in time: with `setup-node` before `actions/checkout` and a `.tool-versions` with 20 in the root, the steps before the checkout run 22 and the steps after it run 20 (asdf, `--isolate` and `--hosted`; the step output still says v22.24.0).

setup-python does not have this problem: it asks for `sys.executable` and makes the venv from the real interpreter (checked with pyenv 2.6.5: all steps are right).

**Likely cause:** `internal/shims/setup.go:setup` and `probeSimple`: when a host tool matches, `fromCache` returns before it adds a PATH entry, and nothing resolves the program. For node the shim could ask for `process.execPath` in the same probe and put that folder first on PATH, as it does for a node of the tool cache. go, bun and uv use the same `probeSimple` (asdf has shims for them too; not tested).

**Repro**

```sh
git clone -q -b fx/nl-min-nodeshim https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-nodeshim
# asdf with nodejs 22.24.0 and 20.20.2 installed, "nodejs 22.24.0" in ~/.tool-versions
PATH="$HOME/.asdf/shims:$PATH" lci run --json --no-cache --isolate    # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. (Linux) On an Alpine (musl) machine setup-node puts the glibc build of Node on PATH: `sh` skips it and runs the Node of the image, so a `node: [20, 22]` matrix tests 22 twice and lci reports "node 20.20.2" (false green)

- Key nl2, fixture `nl-min-musl`. OS: linux.
- Duplicate check: dd.py "musl": #992 is the job container (exit 255), not lci itself on Alpine.

Minimal workflow (fixture `nl-min-musl`):

```yaml
name: nl-min-musl
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    strategy: { fail-fast: false, matrix: { node: [20, 22] } }
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: { node-version: '${{ matrix.node }}' }
      - run: echo "DIFF::node=$(node -v | cut -d. -f1)"
      - run: node test.mjs         # planted bug: Node 20 has no global WebSocket
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51408081695: `node=v20` and `node=v22`; `test (20)` fails (planted).

**Actual (lci in an Alpine dev container with Node 22, git and no bash):** exit 0, `ok: true`. Both legs print `DIFF::node=v22` and pass. The log of leg 20 says `actions/setup-node: using the local node 20.20.2 at <tool cache>/node/20.20.2/x64/bin/node (lci tool cache)`. `mismatch` is false, there is no note, and `--strict` passes. `lci doctor` says for a literal `node-version: 20`: `node 20.20.2 from the lci tool cache matches 20`.

1. lci takes `linux-x64` from nodejs.org, which needs glibc. Alpine has no `/lib64/ld-linux-x86-64.so.2`, so the program cannot start ("No such file or directory").
2. For busybox `sh` (and dash) this error means "not in this folder", so it goes on in PATH and finds `/usr/local/bin/node` of the image, version 22.

This is only possible without bash, which `alpine` and `node:*-alpine` do not have; lci then uses `sh` for the default shell. With bash the step should fail instead (not tested). NixOS has no loader at that path either (not tested).

Containers of the test host have no internet, so the tool cache was filled with `lci tools install node@20` on Ubuntu and mounted with `LCI_TOOL_CACHE`. The download itself on Alpine was not run. The code has no check of the C library.

**Likely cause:** `internal/toolcache/release.go:98` returns `linux-<arch>` for each Linux, and `internal/shims/toolchain.go:fromCache` takes the version from the folder name and never starts the program. One `node --version` with the program of the tool cache would find it; the shim could then keep the host node with the mismatch warning, as after a failed download. unofficial-builds.nodejs.org has musl builds.

**Repro**

```sh
git clone -q -b fx/nl-min-musl https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-musl
# Dockerfile: FROM node:22-alpine + "RUN apk add git"; a static lci (CGO_ENABLED=0) as in the releases
docker run --rm -v "$PWD:/w" -w /w -v "$(command -v lci):/usr/local/bin/lci:ro" <image> lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). The container ran a static build of the same commit. 5b2d0a9 was not tested here.

## 3. (Linux) setup-python on Debian/Ubuntu without `python3-venv`: the job runs in the system Python with all apt packages, so a missing `pip install` passes; the JSON result and `lci doctor` do not say it (false green)

- Key nl3, fixture `nl-min-novenv`. OS: linux.
- Duplicate check: dd.py "ensurepip|python3-venv": #565, #756, #1101 are about the content of the venv, not a missing one.

Minimal workflow (fixture `nl-min-novenv`):

```yaml
name: nl-min-novenv
on: push
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.11' }
      - run: python check.py      # planted bug: no `pip install pyyaml`
  install:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: { python-version: '3.11' }
      - run: pip install -q idna==3.10 && python -c 'import idna; print("DIFF::idna=" + idna.__version__)'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51407337326: `lint` fails with `ModuleNotFoundError: No module named 'yaml'` (planted), `install` passes.

**Actual (lci on Debian 12 with git, Python 3.11 and `python3-yaml`, no `python3-venv`):** both the other way round. `lint` is `success`; `install` fails with `pip: command not found`.

Debian and Ubuntu do not install `python3-venv` with `python3`, and dev container images such as `node:20-bookworm` do not have it. `python -m venv` then fails, and the shim falls back to `/usr/bin/python3` "with its installed packages".

ADR 0076 describes this fallback and says "the step logs why". But only the log of a passed step has it:

- `result.shimmed[]` has `mismatch: false`, `warning: ""` and `notes: []`; `result.warnings` is empty.
- `--strict` passes.
- `lci doctor` says `python 3.11.2 matches 3.11`, `ok: true`.

So the user, or an agent that reads the JSON, sees a normal green job, while the README promises "setup-python then makes a clean venv for the job".

**Likely cause:** `internal/shims/setup.go:pythonVenv` writes the reason with `c.Host.Log` only. Better choices: treat a host Python without `ensurepip` as no match and take the one of the tool cache (uv), as for a wrong version; or make the venv with `--without-pip`, which works on such a machine and hides the apt packages. In any case the result needs a `warning`, and `doctor` could test `import ensurepip`.

**Repro**

```sh
git clone -q -b fx/nl-min-novenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-novenv
# on Debian 12, or in a container of node:20-bookworm with python3-yaml:
python3 -c 'import ensurepip'            # ModuleNotFoundError
lci run --json --no-cache --isolate      # lint: success
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). The container ran Debian 12 with a static build of the same commit. 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. setup-python: `PYTHONPATH` and the active virtual environment (`VIRTUAL_ENV`, `CONDA_PREFIX`) of the user go into the "clean" job: a package that is not installed is found, and `poetry install` works in, and changes, the environment of the user (false green, also with --isolate)

- Key nl4, fixture `nl-min-pyleak`. OS: linux.
- Duplicate check: dd.py "PYTHONPATH", "VIRTUAL_ENV", "CONDA": none. #1098 has other variables and does not touch the venv promise; #1102 is about the base python.

Minimal workflow (fixture `nl-min-pyleak`):

```yaml
name: nl-min-pyleak
on: push
jobs:
  src:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.12' }
      - run: python tests/test_acme.py      # planted bug: no `pip install .` and no PYTHONPATH
  poetry:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.12' }
      - run: pip install -q poetry==2.2.1
      - run: cd svc && poetry install -q
      - run: cd svc && poetry run python svc.py      # planted bug: `six` is not declared
  env:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: { python-version: '3.12' }
      - run: echo "DIFF::set=$(env | cut -d= -f1 | grep -E '^(PYTHONPATH|VIRTUAL_ENV)$' | sort | xargs)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51405083874: `src` and `poetry` fail with `ModuleNotFoundError` (planted), `DIFF::set=` is empty. lci with neither variable gives the same.

**Actual (lci run --isolate):**

| state of the shell that starts lci | `src` | `poetry` |
|---|---|---|
| nothing set | failure | failure |
| `export PYTHONPATH=$PWD/src` (direnv, IDE, ROS `setup.bash`) | **success** | failure |
| a venv is active (`VIRTUAL_ENV`, its `bin` on PATH) with `six` in it | failure | **success** |
| a conda environment is active (`CONDA_PREFIX`, `CONDA_DEFAULT_ENV`) with `six` in it | failure | **success** |

`warnings` and `notes` are empty.

1. `PYTHONPATH` wins over the site-packages of every venv. The path is the working copy of the user, so also with `--isolate` the test does not use the files of the checkout but those of the user.
2. Poetry uses an active environment in place of its own. `poetry install` of the job wrote `idna 3.10` into the venv and the conda environment of the user (it was 3.9 or not there before), and the environment stays changed after the run. `poetry sync` should also remove the packages that the project does not list (not tested).

To run lci from a shell with an active venv is the normal case for a Python developer.

**Design:** ADR 0032 passes the host environment on, but ADR 0076 makes promises for this shim: "An undeclared dependency fails under lci, as on the hosted runner" and "`VIRTUAL_ENV` is not set, as on the hosted runner". Neither holds here.

**Likely cause:** `internal/shims/setup.go:pythonVenv` and `pythonEnv` set only the new variables. The shim (or `internal/runner/step.go:processEnv`) could drop `PYTHONPATH`, `PYTHONHOME`, `VIRTUAL_ENV`, `CONDA_PREFIX` and `CONDA_DEFAULT_ENV` when they come from the host and not from the workflow, and the `bin` folder of that environment from PATH.

**Repro**

```sh
git clone -q -b fx/nl-min-pyleak https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-pyleak
PYTHONPATH=$PWD/src lci run --json --no-cache --isolate      # src: success
python3 -m venv /tmp/uv1 && . /tmp/uv1/bin/activate && pip install -q six
lci run --json --no-cache --isolate                          # poetry: success
pip list                                                     # idna is new
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. (Linux) `BASH_ENV` of the user runs before every `run:` step and undoes setup-node: a `node: [20, 22]` matrix runs 22 twice while lci reports 20; an exported `CDPATH` or shell function breaks or hides errors of `cd` (false green, also with --isolate)

- Key nl5, fixture `nl-min-bashenv`. OS: linux.
- Duplicate check: dd.py "BASH_ENV", "CDPATH", "SHELLOPTS", "BASH_FUNC": none.

Minimal workflow (fixture `nl-min-bashenv`; `generated/` is git-ignored and exists only in the working copy of the user):

```yaml
name: nl-min-bashenv
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    strategy: { fail-fast: false, matrix: { node: [20, 22] } }
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: { node-version: '${{ matrix.node }}' }
      - run: echo "DIFF::node=$(node -v | cut -d. -f1)"
      - run: node test.mjs         # planted bug: Node 20 has no global WebSocket
  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cd generated && ls    # planted bug: `generated` is git-ignored and not built here
  path:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          dir=$(cd src && pwd)
          echo "DIFF::lines=$(echo "$dir" | wc -l)"
          cd "$dir"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51407319754: `test (20)` prints v20 and fails (planted), `test (22)` passes, `docs` fails (planted: no folder `generated`), `path` passes. lci with a clean environment gives the same.

**Actual (lci run --isolate):**

| variable of the user | `test (20)` | `docs` | `path` |
|---|---|---|---|
| none | v20, failure | failure | success |
| `BASH_ENV=~/.bash_env` with the asdf line `export PATH=~/.asdf/shims:$PATH` | **v22, success** | failure | success |
| `export CDPATH=.:<the clone>` | v20, failure | **success** (lists the folder of the user's clone) | **failure** (`$(cd src && pwd)` has two lines) |

`mismatch` is false and `warnings` is empty.

1. GitHub and lci start bash with `--noprofile --norc`, so that no file of the user runs. `BASH_ENV` is the one startup file that these options do not turn off. The file then puts another tool in front of the PATH that the shim made. It should do the same to each setup action (pyenv, rbenv, `conda activate`; not tested). Dev container images set it: the README of nvm shows `ENV BASH_ENV ~/.bash_env` for Docker. With nvm the step fails, see the `NPM_CONFIG_PREFIX` issue of this round.
2. bash also takes `CDPATH`, `SHELLOPTS`, `BASHOPTS` and exported functions (`BASH_FUNC_cd%%`) from the environment. With `SHELLOPTS=nounset` or an exported `cd` function that prints the folder, steps failed that pass on GitHub. With an exported `SHELLOPTS`, a `bash script.sh` in a step also inherits `errexit` and `pipefail` of the step.

No other shell variable of a list of 30 changed a step in a wrong way: `ENV`, `IFS`, `PS4`, `TMOUT`, `PROMPT_COMMAND`, `GLOBIGNORE`, `GREP_OPTIONS`, `PAGER`, `LESS`, `COLUMNS`, `TERM`, `FORCE_COLOR`, a closed stdin, and so on.

**Likely cause:** `internal/runner/step.go:processEnv` starts from the environment of the lci process. Four names and one prefix are enough: `BASH_ENV`, `CDPATH`, `SHELLOPTS`, `BASHOPTS`, `BASH_FUNC_*`, when the workflow does not set them. They configure the shell of the user, not the machine, so ADR 0032 loses nothing.

**Repro**

```sh
git clone -q -b fx/nl-min-bashenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-bashenv
mkdir generated && touch generated/a
CDPATH=.:$PWD lci run --json --no-cache --isolate              # docs: success, path: failure
echo 'export PATH=/usr/bin:$PATH' > ~/be                       # any folder with another node
BASH_ENV=~/be lci run --json --no-cache --isolate              # test (20) runs that node
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. setup-java and setup-go: `~/.mavenrc`, `org.gradle.java.home` and `go env -w GOTOOLCHAIN` of the user select another version than the shim reports: Maven compiles with JDK 21 in a `java-version: 17` job (false green)

- Key nl6, fixture `nl-min-homever`. OS: linux.
- Duplicate check: dd.py "mavenrc|java.home", "go env -w|GOENV": none for this cause (#117 is the go-version output).

Minimal workflow (fixture `nl-min-homever`):

```yaml
name: nl-min-homever
on: push
jobs:
  java:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-java@v5
        with: { distribution: temurin, java-version: 17 }
      - run: echo "DIFF::java=$(java -XshowSettings:properties -version 2>&1 | sed -n 's/ *java.specification.version = //p')"
      - run: echo "DIFF::mvn=$(mvn -v 2>/dev/null | sed -n 's/^Java version. \([0-9]*\).*/\1/p')"
      - run: mvn -q -B compile      # planted bug: `List.getFirst()` is new in Java 21
  go:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-go@v5
        with: { go-version: '1.22', cache: false }
      - run: cd gomod && echo "DIFF::go=$(go version | grep -o 'go1\.[0-9]*')"
      - run: cd gomod && go build ./...      # planted bug: `slices.Sorted` is new in Go 1.23
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51405092524: `java=17`, `mvn=17`, `go=go1.22`; both jobs fail (planted). lci with an empty home folder gives the same.

**Actual (lci run --isolate) with usual files in the home folder:**

| file | reported by the shim | used | job |
|---|---|---|---|
| `~/.mavenrc`: `JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64` | java 17, `DIFF::java=17` | **`DIFF::mvn=21`** | **success** |
| `~/.gradle/gradle.properties`: `org.gradle.java.home=<JDK 21>` | java 17 | `gradle -v`: Launcher JVM 17, **Daemon JVM 21**; `JavaVersion.current()` is 21 | (by hand, with the file in `GRADLE_USER_HOME`) |
| `go env -w GOTOOLCHAIN=go1.25.14`, setup-go@v5 | go 1.22.12 | **`DIFF::go=go1.25`** | **success** |

`mismatch` is false and `warnings` is empty in each run, so a matrix over Java 17 and 21 tests one JDK twice and looks complete.

- `mvn` reads `~/.mavenrc` after the environment, so it wins over the `JAVA_HOME` that the shim sets. Many guides for macOS and Linux tell users to set `JAVA_HOME` in that file.
- setup-go v6 and later export `GOTOOLCHAIN=local`, so only v5 and earlier are affected. An exported `GOTOOLCHAIN` in the shell gives the same.

**Likely cause:** the shims look only at the program (`java -version`, and `go version` with `GOTOOLCHAIN=local`, `internal/shims/setup.go:Probe`), not at what the build tool will use. setup-java could set `MAVEN_SKIP_RC=1` for the later steps (the switch of `mvn` for this file) and add a note for `org.gradle.java.home`. setup-go v5 and earlier could export `GOTOOLCHAIN=auto`, the value of a runner, when the host has another one.

**Repro**

```sh
git clone -q -b fx/nl-min-homever https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-homever
echo 'JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64' > ~/.mavenrc
GOTOOLCHAIN=go1.25.14 lci run --json --no-cache --isolate     # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has the same effect, but it did not download a JDK: it warned "requested java 17, found 21", so there the wrong version was visible. The missing warning is (main only) for Java.

## 7. (main only) (Linux) After setup-node, every `nvm use` fails with exit code 11: the shim sets `NPM_CONFIG_PREFIX`, which nvm refuses (false red)

- Key nl7, fixture `nl-min-nvmuse`. OS: linux.
- Duplicate check: dd.py "NPM_CONFIG_PREFIX", "nvm": #45 (the reason for the variable), #595 and #1092 are other effects.

Minimal workflow (fixture `nl-min-nvmuse`):

```yaml
name: nl-min-nvmuse
on: push
jobs:
  two:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-node@v5
        with: { node-version: 20 }
      - run: echo "DIFF::first=$(node -v | cut -d. -f1)"
      - name: test also with the oldest supported Node
        run: |
          . "$NVM_DIR/nvm.sh"
          nvm install 18 > nvm.log 2>&1
          nvm use 18 > /dev/null
          echo "DIFF::second=$(node -v | cut -d. -f1)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51405101208: green, `first=v20`, `second=v18`. The image has nvm and sets `NVM_DIR`.

**Actual (lci on a machine with nvm, `NVM_DIR` set, Node 22 as the default):** the second step fails:

```
nvm is not compatible with the "NPM_CONFIG_PREFIX" environment variable: currently set to "<RUNNER_TEMP>/_lci/node/20.20.2-x64"
Run `unset NPM_CONFIG_PREFIX` to unset it.
##[error]Process completed with exit code 11.
```

ADR 0138 gives each leg its own prefix, and names it in `NPM_CONFIG_PREFIX`. That is right for `npm install -g`, but nvm checks this variable before each `nvm use`. When nvm has a default version, already `. "$NVM_DIR/nvm.sh"` runs `nvm use`, so a step that only loads nvm fails too. A user with nvm.sh in `BASH_ENV` (the README of nvm shows it for Docker) gets this in every bash step after a setup-node that uses the tool cache.

With a Node of the host that matches, the shim sets no variable and the step passes.

**Likely cause:** `internal/shims/toolchain.go:nodePrefix` (`res.Env["NPM_CONFIG_PREFIX"]`). nvm looks at `NPM_CONFIG_PREFIX` in any case and at the npmrc files that it knows. A prefix without that variable, for example an `npmrc` that only the npm launcher of the leg reads, would avoid it (not tried).

**Repro**

```sh
git clone -q -b fx/nl-min-nvmuse https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-nvmuse
export NVM_DIR=$HOME/.nvm     # nvm with a default version that is not 20
lci run --json --no-cache --isolate
```

In the harness report lci fails with exit code 1, as the test host has no `NVM_DIR`; exit code 11 is from the run by hand.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). With 5b2d0a9 the run is green (`second=v18`).

## 8. (enhancement) The time zone and the language of the machine reach the steps, also with --hosted: a test that passes only in New York or only on a German machine is green (false green)

- Key nl8, fixture `nl-min-tz`. OS: linux.
- Duplicate check: dd.py "time zone", "locale", "C.UTF-8", "LANG": only #1081 (Gradle daemon). #1098 names other variables.

Minimal workflow (fixture `nl-min-tz`):

```yaml
name: nl-min-tz
on: push
jobs:
  date:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: node date.test.js      # planted bug: passes only where the author lives (New York)
  number:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: node number.test.js    # planted bug: passes only on a German machine
  env:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::tz=$(date +%Z) lang=$LANG umask=$(umask)"
```

`date.test.js` expects `2/28` for `2026-03-01T03:00:00Z` in local time; `number.test.js` expects `1.234,5` from `(1234.5).toLocaleString()`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51407311170: `date` and `number` fail (planted), `DIFF::tz=UTC lang=C.UTF-8 umask=0022`.

**Actual (lci with `TZ=America/New_York LC_ALL=de_DE.UTF-8`):** `ok: true`, all jobs pass, `DIFF::tz=EST lang=`. `warnings` is empty. The default mode, `--isolate` and `--hosted` give the same.

This is the most common "works on my machine" for date code, and nearly each developer has a time zone other than UTC. The other direction is a false red: tests with snapshots of dates, `sort` and `ls` order, messages of tools in another language, or `awk` with a decimal comma.

**Design:** ADR 0032 passes the host environment on, and the README says "This machine, not hosted runners", so this is a request, as #1079 and #1098. But the README also says that `--hosted` "comes closest to ubuntu-latest", with the runner paths and umask 022. The time zone and language are two more values of the image, and cheap to set: `TZ=UTC` and `LANG=C.UTF-8` without `LC_*` and `LANGUAGE`, when the workflow does not set them. For the other modes a line under "Known limits", or a warning when `TZ` or the zone of the machine is not UTC, would help.

The zone of a machine normally comes from `/etc/localtime`, not from `TZ`. The test used `TZ`, because it did not change the machine.

**Likely cause:** `internal/runner/imageos.go:imageVars` sets only `ImageOS` and `ImageVersion` under `--hosted`.

**Repro**

```sh
git clone -q -b fx/nl-min-tz https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-tz
TZ=America/New_York LC_ALL=de_DE.UTF-8 lci run --json --no-cache --hosted
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 9. (enhancement) Shared mode: files in the folders above the repository change the build: a `go.work` or `node_modules` in the parent folder gives a module that is not in `go.mod` or `package.json` (false green)

- Key nl9, fixture `nl-min-parent`. OS: linux.
- Duplicate check: dd.py "go.work", "parent folder", "node_modules+parent": #1095 is `/tmp` with --isolate, #1106 the search for workflows.

Minimal workflow (fixture `nl-min-parent`):

```yaml
name: nl-min-parent
on: push
jobs:
  go:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: go build ./...        # planted bug: go.mod has no `require example.com/lib`
  node:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: node app.js           # planted bug: `acme-lib` is not in package.json
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51407349240: both jobs fail (planted). lci in a clone with nothing above it gives the same.

**Actual (lci run, default mode), when the parent folder has the usual files of a developer who works on several repositories:**

```
src/go.work              use ( ./app ./lib )
src/lib/                 module example.com/lib
src/node_modules/acme-lib
src/app/                 the clone
```

`ok: true`, both jobs pass, `warnings` is empty. With `--isolate` both fail, as on GitHub.

A `go.work` above the clones is the way that the Go documentation shows for work on two modules at once. The app then builds against the local, unpublished lib. go, node, npm, cargo, MSBuild, NuGet, ESLint and pytest all look in the parent folders for their files; only the first two were tested.

**Design:** the README names the shared working tree ("a file that one job writes is still there in the next job") and recommends `--isolate`; `lci push` isolates by default. So this is a request: name the files above the repository in that paragraph, or add a warning when `go.work`, `node_modules`, `Cargo.toml`, `NuGet.config` or `Directory.Build.props` is in a parent folder and a selected job is not isolated. `lci doctor` could say it too.

**Repro**

```sh
mkdir src && cd src
git clone -q -b fx/nl-min-parent https://github.com/sankalphs/lci-difftest.git app && cd app
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-parent
mkdir -p ../lib ../node_modules/acme-lib && touch ../node_modules/acme-lib/index.js
printf 'module example.com/lib\n\ngo 1.22\n' > ../lib/go.mod
printf 'package lib\n\nfunc New() int { return 1 }\n' > ../lib/l.go
printf 'go 1.24\n\nuse (\n\t./app\n\t./lib\n)\n' > ../go.work
lci run --json --no-cache              # ok: true
lci run --json --no-cache --isolate    # both jobs fail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 was not tested.

## 10. (low) `lci doctor` says `ok: true` in a repository that git refuses ("dubious ownership", root in a dev container): each `lci run`, `plan` and `status` there exits 3

- Key nl10, fixture `nl-min-box`. OS: linux.
- Duplicate check: dd.py "dubious|safe.directory", "doctor": #382 made `run` refuse; doctor is not mentioned.

Any repository that belongs to another user, such as a bind mount in a dev container that runs as root (fixture `nl-min-box`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/51407371497, green; doctor has no GitHub side).

**Expected:** `lci doctor` fails its required `git` check, with the fix that `lci run` gives. ADR 0044: "`doctor --json` answers 'can this machine run these workflows'".

**Actual:**

| command | exit code | result |
|---|---|---|
| `lci doctor --json` | **0** | `ok: true`, check `git`: `ok: true`, `found on PATH` |
| `lci run --json`, `lci plan --json`, `lci status --json` | 3 | `env.git_refused`: `git refuses the repository at ...: fatal: detected dubious ownership`, hint `git config --global --add safe.directory ...` |

So an agent that runs `lci doctor` first gets a green light, and then nothing works. The error of `run` itself is good.

Also seen in containers: the error for a Python that lci cannot download names `winget install --id astral-sh.uv -e` on Linux (`internal/shims/toolchain.go:20`), and the fixes on Alpine are `sudo apt-get install ...`.

**Likely cause:** `internal/doctor/checks.go:checkGit` tests only the program. A `git rev-parse --git-dir` in the start folder would find it.

**Repro** (as root)

```sh
git clone -q -b fx/nl-min-box https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nl-min-box
chown 1000 . .git
lci doctor --json; echo $?     # 0
lci run --json; echo $?        # 3
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 was not tested.

## Fixtures

| fixture | GitHub run | plain lci run | with the host setting |
|---|---|---|---|
| nl-min-nodeshim | 51405063489 | MATCH | differs (nl1) |
| nl-min-musl | 51408081695 | MATCH | differs on Alpine (nl2) |
| nl-min-novenv | 51407337326 | MATCH | differs on Debian without python3-venv (nl3) |
| nl-min-pyleak | 51405083874 | MATCH | differs (nl4) |
| nl-min-bashenv | 51407319754 | MATCH | differs (nl5) |
| nl-min-homever | 51405092524 | MATCH | differs (nl6) |
| nl-min-nvmuse | 51405101208 | no nvm on the test host (gap) | differs (nl7) |
| nl-min-tz | 51407311170 | MATCH, but `LANG` (nl8) | differs (nl8) |
| nl-min-parent | 51407349240 | MATCH | differs (nl9) |
| nl-min-box | 51407371497 | MATCH | containers, doctor (nl10) |
| nl-min-goflags | 51408091063 | MATCH | comment for #1098 |
| nl-min-tmplhook | 51408100860 | MATCH | comment for #1079 |
| nl-min-uvpip | 51407301498 | GitHub fails, lci passes | duplicate of #1102 (`uv-plain`) |
| nl-shellprobe | 51405460388 | MATCH | 37 shell settings, see below |
| nl-pyver | 51407359692 | MATCH but `site` (4 folders in the venv of Ubuntu's own Python) | same with pyenv 2.6.5 and conda |

## Ruled out or equal

- pyenv shims and an active conda environment with setup-python 3.10 and 3.12: every step, subfolder with `.python-version`, composite action, `pip`, `python -m pip`, `python -m venv`, a C extension; default mode and `--isolate`.
- lci started from zsh, fish and dash: the same steps and values.
- No effect on lci itself or its shims: `ENV`, `IFS`, `PS4`, `PROMPT_COMMAND`, `GLOBIGNORE`, `GREP_OPTIONS`, `GREP_COLORS`, `CLICOLOR_FORCE`, `FORCE_COLOR`, `NO_COLOR`, `PAGER`, `GIT_PAGER`, `LESS`, `EDITOR`, `COLUMNS`, `TERM` (dumb, unset), `USER`/`SHELL` unset, `SHELL=fish`, wrong `PWD`, `ulimit -s 256`, `ulimit -n 64`, stdin and stderr closed, `PYTHONVERBOSE`, `PYTHONINSPECT`, `PYTHONUTF8=0`, `NODE_OPTIONS=--trace-warnings`, `GOFLAGS=-v`, `GIT_TRACE`, `GIT_LITERAL_PATHSPECS`, `LC_ALL=tr_TR.UTF-8`.
- umask 002 and 077 reach the steps; the README promises umask 022 only for `--hosted`.
- setup-uv with `UV_PYTHON` or an active venv: `python-version` wins.
- Containers: root, uid without a passwd entry (`HOME=/`), uid 1000, a read-only root with a tmpfs on `/tmp`: runs as on the host. A read-only root without `/tmp`: clear `setup.workspace` error. No git (`alpine`, `debian:12-slim`, `node:22-alpine`, `python:3.12-slim`): `env.tool_missing`, exit 3, and doctor says it. Missing node or python: `env.tool_missing` with a fix. Repository of another uid: `env.git_refused` (but see nl10 for doctor). No bash: `sh -e`, as the runner does.

## Not verified

- The download of a tool on Alpine (containers have no internet; the tool cache was mounted). bash on Alpine. NixOS.
- setup-dotnet, setup-ruby, sdkman, corepack, NuGet.config, `~/.m2/settings.xml`, `~/.cargo/config.toml`, fnm. rustup is in #1125.
- A login shell in the passwd file, a terminal as stdin.

## Filing (orchestrator)
- nl1-nl10 are #1134-#1143, comments on #1079 and #1098. All repeated (nl1 with nodenv only, also on 5b2d0a9; nl6 without the Gradle part; nl7 is green on 5b2d0a9). For nl9 the temp folder must not be below the folder with node_modules. nl-min-uvpip is part of #1102 and is not filed.
