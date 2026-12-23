#!/usr/bin/env python3
"""NW: writes findings/issues-nw.json from the texts below."""
import json, os
R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
V = '\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). %s\n\nFound by differential testing (lci on Linux against GitHub-hosted runners); the fixture is the branch `fx/%s` of sankalphs/lci-difftest.\n'
OLD = '5b2d0a9 behaves the same with `--isolate`, so this is not "(main only)".'
HOMEDOC = 'ADR 0087 lists "a file in `$HOME` stays for the next job" as a known gap, and ADR 0144 puts back only `~/.gemrc`, `~/.m2/toolchains.xml`, the rustup settings and the global git config. '


def yml(fx):
    return '```yaml\n' + open('fixtures/%s/.github/workflows/ci.yml' % fx).read() + '```\n'


def clone(fx, extra=''):
    return '''export HOME=$(mktemp -d)                 # keep it out of your own home
git config --global user.name me; git config --global user.email me@example.invalid
%sgit clone -q -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s
''' % (extra, fx, fx)


JV = 'export JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS -Duser.home=$HOME" GRADLE_USER_HOME=$HOME/.gradle   # Java does not read HOME\n'
AB = '''U=https://github.com/sankalphs/lci-difftest.git
git clone -q -b fx/%(f)s-a $U a && git clone -q -b fx/%(f)s-b $U b && cd a
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%(f)s-a
lci run --isolate --no-cache --json > /dev/null; echo "good commit: exit $?"                    # 0
git rm -rqf . && (cd ../b && git archive HEAD) | tar x && git add -A && git commit -qm bug
lci run --isolate --no-cache --json > /dev/null; echo "commit with the bug: exit $?"            # 0, GitHub: red
'''


def ab(f, jv=''):
    return clone('x').split('git clone')[0] + jv + AB % {'f': f}


I = []
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def add(key, fx, title, body, old=OLD):
    I.append({'key': key, 'fx': fx, 'title': title, 'body': body.strip('\n') + '\n' + V % (old, fx), 'label': 'bug'})


add('nw1', 'nw-min-once',
    'Setup steps that append to `~/.cargo/config.toml`, `pip.conf` or `~/.aws/credentials`, or clone into `~`, fail from the second `lci run` on, also with --isolate and --hosted (false red); cargo and pip of the user then fail in every project, no warning',
    'Minimal workflow (fixture `nw-min-once`, usual setup lines of CI jobs):\n\n' + yml('nw-min-once') + '''
**Expected (GitHub):** ''' + R + '''51438353495: all six jobs are green, in each run, because each job starts with an empty home folder.

**Actual (lci), the same commit two times with `--no-cache`:** the first run is green, the second run and each run after it is red. It is the same with `lci run`, `--isolate` and `--hosted`. `warnings` and `gaps` are empty in both runs.

| Step | Second run |
|---|---|
| `printf '[net]...' >> ~/.cargo/config.toml` | exit 101, `TOML parse error ... duplicate key` |
| `printf '[global]...' >> ~/.config/pip/pip.conf` | exit 2, `section 'global' already exists` |
| `printf '[ci]...' >> ~/.aws/credentials` | botocore: `ConfigParseError: Unable to parse config file` (measured alone; in the workflow above the job already stops at `pip install`, because of the pip.conf of the other job) |
| `git clone <url> ~/nw-tool` | exit 128, `destination path ... already exists and is not an empty directory` |
| `mkdir ~/nw-bin && ln -s ...` | exit 1, `File exists` |
| `uv venv ~/.venvs/ci` | exit 2, `A virtual environment already exists` |

The first three rows are worse than a red job. The broken file is the one of the user, so after the second run `cargo check` in any other project says `could not load Cargo configuration`, and `pip list` says `Configuration file could not be loaded`. Both were checked outside lci. When the user already has a `[net]` table in that file, the first run is enough (checked with cargo by hand). Nothing in the lci output names the file.

With the leg cache on, a second run at the same commit reuses the pass, so the failure comes with the next commit and looks like its fault.

A line with `>>` in a shell profile has a quiet form of this: the file gets one more line in each run. A new `~/.bash_profile` also hides `~/.profile` of the user in each login shell (bash reads only the first of them; checked by hand).

**Design:** ''' + HOMEDOC + '''#1164 is about login files that a job overwrites; here nothing is overwritten, and the damage is a config file that no longer parses.

**Likely cause:** `internal/runner/homefiles.go`, `homeFilePaths`: the list does not have these files. Adding `~/.cargo/config.toml`, `~/.config/pip/pip.conf`, `~/.pip/pip.conf`, `~/.aws/config`, `~/.aws/credentials`, `~/.npmrc`, `~/.config/go/env`, `~/.bundle/config`, `~/.gradle/gradle.properties`, `~/.profile`, `~/.bash_profile` and `~/.bashrc` would put them back at the end of the run with the warning that exists. The other three rows need a home folder of the leg for `--isolate` or `--hosted`, or at least a warning that names the new top-level entries in the home folder.

**Repro**

```sh
''' + clone('nw-min-once') + '''lci run --json --isolate --no-cache > /dev/null; echo "exit $?"     # 0
lci run --json --isolate --no-cache > /dev/null; echo "exit $?"     # 1; GitHub: green
cargo check --manifest-path rs/Cargo.toml                          # the user's own cargo: could not load Cargo configuration
```
''')

add('nw2', 'nw-min-userconfig',
    'User settings that one job writes (`npm config set legacy-peer-deps`, `go env -w`, `gradle.properties`, `~/.bash_profile`) apply to every later job and run, also with --isolate and --hosted: jobs that fail on GitHub pass (false green)',
    'Minimal workflow (fixture `nw-min-userconfig`). In each pair the first job changes a setting for itself; the second job does not have it:\n\n' + yml('nw-min-userconfig') + '''
**Expected (GitHub):** ''' + R + '''51439004097. **Actual (`lci run`, `--isolate` and `--hosted`, new HOME):** no warning, no gap, parity `complete`.

| Job | Setting of the earlier job | File | GitHub | lci |
|---|---|---|---|---|
| `npm` | `npm config set legacy-peer-deps true` | `~/.npmrc` | failure (`ERESOLVE`) | **success** |
| `go` | `go env -w GOFLAGS=-mod=mod` | `~/.config/go/env` | failure (`missing go.sum entry`) | **success** |
| `gradle` | `apiUrl=...` in `gradle.properties` | `~/.gradle/gradle.properties` | failure (`apiUrl is not set`) | **success** |
| `profile` | `export API_URL=...`, `shell: bash -l {0}` | `~/.bash_profile` | failure | **success** |
| `bundle` | `bundle config set --global without test` | `~/.bundle/config` | success | **failure** (gems of the group `test` are missing) |

The settings also stay after the run, so they change the next run at any commit, and the tools of the user: their own `npm install` accepts peer conflicts from then on, and their own `go build` may edit `go.mod` and `go.sum`.

**Design:** ''' + HOMEDOC + '''#1164 lists some `config set` commands for what they do to the user after the run; the wrong results of later jobs are not in it. #1098 is about settings that the user made.

**Likely cause:** `internal/runner/homefiles.go`, `homeFilePaths` has none of these files. Putting them back at the end of the run fixes the later runs and the user's tools. For later jobs of the same run they would have to be put back at the end of each leg, or the leg needs its own files: `NPM_CONFIG_USERCONFIG`, `GOENV` and `BUNDLE_USER_CONFIG` name them without a new home folder (not tested).

**Repro**

```sh
''' + clone('nw-min-userconfig', JV) + '''lci run --json --isolate --no-cache > /dev/null
grep -h -A3 '"key"' $(ls -d .git/lci/runs/*/ | tail -1)result.json | grep -E 'key|status'    # npm, go, gradle, profile passed
```

It needs npm, Go, Ruby and Gradle on the machine; a job whose tool is missing fails.
''')

add('nw3', 'nw-min-localrepo-b',
    '`mvn install` and `publishToMavenLocal` of an earlier commit or job stay in `~/.m2`: a version bump that forgets one module, and a job that never builds the library, pass, also with --isolate, --hosted and a new HOME (false green)',
    '''Minimal workflow (fixtures `nw-min-localrepo-a` and `nw-min-localrepo-b`). In `a`, `core` has version 1.0.0 and `app` needs `core:1.0.0`. In `b`, `core` goes to 1.1.0 and the dependency in `app` is forgotten. `b` also adds a job that builds only an app, without its library:

''' + yml('nw-min-localrepo-b') + '''
**Expected (GitHub):** `a` ''' + R + '''51438325942 is green. `b` ''' + R + '''51438335817: `maven`, `gradle` and `maven-app` fail, because the artifact is in no repository.

**Actual (lci), run `a`, then `b`, in one clone:**

| Job of `b` | GitHub | lci (default, `--isolate`, `--hosted`) | lci `--isolate`, new home for Java |
|---|---|---|---|
| `maven` (`mvn install` of two modules) | failure | **success** | failure |
| `gradle` (`publishToMavenLocal`, then the app with `mavenLocal()`) | failure | **success** | failure |
| `maven-app` (needs `core2`, which only job `maven-core` installs) | failure | **success** | **success** |
| `maven-core` | success | success | success |

`warnings` and `gaps` are empty, parity is `complete`. The first two rows need an earlier run, which each developer has. The third row is wrong in the first run too, because the two jobs share `~/.m2`.

A forgotten dependency version after a bump, and a new job that forgets to install the sibling module, are usual mistakes in multi-module builds. After one good run lci cannot find them until `~/.m2/repository/<group>` is removed by hand.

**A new HOME does not help here:** Java takes `user.home` from the user database and not from `$HOME`. So `HOME=... lci run`, or `env: HOME:` in a job, still uses the real `~/.m2`. Any fix for `--isolate` or `--hosted` that only sets `HOME` leaves Maven and Gradle as they are.

**Design:** ADR 0144 names `~/.m2/repository` as a cache that stays. That is right for downloads. An artifact that `install` put there is a build result: Maven writes `maven-metadata-local.xml` beside it, and `_remote.repositories` in its version folder names no remote.

**Likely fix:** at the end of a leg, or before an isolated one, warn about (or remove) the artifact folders with a new or changed `maven-metadata-local.xml`. Maven 3.9 also has `-Dmaven.repo.local.tail`, so a leg could have an empty repository of its own in front and read the shared one behind it (not tested).

**Repro**

```sh
''' + ab('nw-min-localrepo', JV) + '''```

It needs Maven, Gradle and a JDK 17 or newer.
''')

add('nw4', 'nw-min-toolhome',
    'A tool that one job installs in the home folder (`go install`, `cargo install`, `pip install --user`, `composer global`, `~/.local/bin`) is there for every later job and run: a job without that step passes, also with --isolate and --hosted (false green)',
    '''Minimal workflow (fixture `nw-min-toolhome`, one of its eight pairs):

```yaml
  go-setup:
    steps:
      - uses: actions/checkout@v5
      - run: cd go && go install ./nwtool && "$(go env GOPATH)/bin/nwtool"
  go:
    needs: go-setup
    steps:
      - uses: actions/checkout@v5
      - run: '"$(go env GOPATH)/bin/nwtool"'       # planted: not installed in this job
```

**Expected (GitHub):** ''' + R + '''51441463545: each `-setup` job is green and each second job fails. **Actual (`lci run`, `--isolate` and `--hosted`, new HOME):** the second jobs pass, with no warning and no gap.

| Pair | Installed with | Where it stays | GitHub, second job | lci, second job |
|---|---|---|---|---|
| `script` | copy to `~/.local/bin` | `~/.local/bin` | failure, 127 | **success** |
| `go` | `go install ./nwtool` | `~/go/bin` | failure, 127 | **success** |
| `cargo` | `cargo install --path` | `~/.cargo/bin` | failure, 127 | **success** |
| `pip` | `pip install --user` with the system Python | `~/.local/lib/python3.x` | failure | **success** |
| `gem` | `gem install --user-install` | `~/.local/share/gem` | failure | **success** |
| `composer` | `composer global require` | `~/.config/composer` | failure | **success** |
| `conan` | `conan create` | `~/.conan2` | failure | **success** |
| `playwright` | `npx playwright install` | `~/.cache/ms-playwright` | failure | not measured (download refused on the test machine) |

A job that was copied without its install step is a very usual mistake. The same happens over commits: when a commit removes the install step, or renames the tool, the job still passes with the tool of an earlier run.

**Design:** ''' + HOMEDOC + '''The npm global folder is already per leg since ADR 0138 (#45), for this reason, when lci downloaded the Node; with a Node of the machine `npm install -g` still changes that one (documented there). #1103 is the other direction (these folders are not on PATH in lci).

**Possible fix:** a warning is enough to find it: compare the names in `~/.local/bin`, `~/go/bin`, `~/.cargo/bin` and `~/.dotnet/tools` before and after each leg, and name a file that a leg made and a later leg could use. For `--isolate` and `--hosted`, `GOBIN` and `CARGO_INSTALL_ROOT` in the temp folder of the leg keep the download caches shared (not tested).

**Repro**

```sh
''' + clone('nw-min-toolhome') + '''lci run --json --isolate --no-cache > /dev/null
grep -h -A3 '"key"' $(ls -d .git/lci/runs/*/ | tail -1)result.json | grep -E 'key|status'
```
''')

add('nw5', 'nw-min-appstate-b',
    'The program under test finds its own files of an earlier run in `~/.config`: an end-to-end test (`login`, then `whoami`) passes for a commit that no longer saves the login, also with --isolate and --hosted (false green)',
    '''Minimal workflow (fixtures `nw-min-appstate-a` and `nw-min-appstate-b`, a small command line program that keeps its login in `~/.config/nw-notes/login.json`):

''' + yml('nw-min-appstate-b') + '''
The bug of `b`: `login` writes to `~/.config/nwnotes`, `whoami` reads `~/.config/nw-notes`.

**Expected (GitHub):** `a` ''' + R + '''51439406815 is green, `b` ''' + R + '''51439414595 fails with `not logged in`.

**Actual (lci), run `a`, then `b`:** both green with `lci run`, `--isolate` and `--hosted`; `whoami` reads the file that commit `a` wrote. `warnings` and `gaps` are empty. With a new HOME `b` is red.

This is not about a tool of the job but about the code under test: command line tools, desktop programs and libraries with a cache in the home folder (config, token, SQLite file, "first start" marker). Tests for first start and for schema changes are the ones that need an empty home. When the developer uses the program himself, the test also reads and changes his real data.

**Design:** ''' + HOMEDOC + '''`--isolate` gives a new workspace and `--hosted` is described as closest to `ubuntu-latest`, but neither names this limit in its output or in "Known limits" of the README.

**Possible fix:** with `--isolate` and `--hosted`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME` and `XDG_STATE_HOME` would help only for programs that read them, and GitHub does not set them. A home folder of the leg with links to the known caches (`~/.cargo/registry`, `~/.npm`, `~/.cache`, `~/.m2/repository`) is closer to GitHub. A warning that names new folders below `~/.config` and `~/.local/share` would already show it.

**Repro**

```sh
''' + ab('nw-min-appstate') + '''```
''')

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    json.dump(I, open('findings/issues-nw.json', 'w'), indent=1, ensure_ascii=False)
    for x in I:
        print(x['key'], len(x['title']), len(x['body']))
