# NR: jobs that change or use the machine, and large or old repositories (Linux)

lci main e0abca6, Ubuntu 24.04, run as root on a shared machine. Compared with 5b2d0a9 where a finding says so. Steps that change the machine ran only in a throwaway ubuntu:24.04 container without network, with fake `docker` and `swapoff`. ubuntu-latest is now Ubuntu 26.04.1.

## nr1. (Linux) Variables of the runner image (`JAVA_HOME_17_X64`, `VCPKG_INSTALLATION_ROOT`, `AGENT_TOOLSDIRECTORY`, `ANDROID_HOME`) are empty in lci without a word: `git -C "$VCPKG_INSTALLATION_ROOT" reset --hard` resets the user's own repository, `rm -rf "$AGENT_TOOLSDIRECTORY"/*` becomes `rm -rf /bin /boot ...`, and `"$JAVA_HOME_17_X64/bin/java"` runs the system Java (false green)

Minimal workflow (fixture `nr-min-imagevars`):

```yaml
name: nr-min-imagevars
on: push
jobs:
  jdk17:                                       # planted bug: getFirst() of a List is new in Java 21
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          "$JAVA_HOME_17_X64/bin/javac" -d "$RUNNER_TEMP/o" App.java
          "$JAVA_HOME_17_X64/bin/java" -cp "$RUNNER_TEMP/o" App
  ports:                                       # correct on GitHub: updates the vcpkg folder of the image
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          git -C "$VCPKG_INSTALLATION_ROOT" fetch -q --depth 1 origin HEAD
          git -C "$VCPKG_INSTALLATION_ROOT" reset -q --hard FETCH_HEAD
          git status --short
          echo "DIFF::same_commit=$([ "$(git rev-parse HEAD)" = "$GITHUB_SHA" ] && echo yes || echo no)"
```

`App.java` calls `List.of(1, 2).getFirst()`, which Java 17 does not have.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51426592438: `jdk17` fails (`App.java:3: error: cannot find symbol`), `ports` passes with `DIFF::same_commit=yes`: the reset acts on the vcpkg folder of the image. The image sets these variables on every ubuntu-latest job (https://github.com/sankalphs/lci-difftest/actions/runs/51424261562).

**Actual (lci run):** `ok: true`, no warning, no gap, and `lci status` reports the result as ready to post.

1. `ports` in the default (shared) mode: `git -C ""` means the current folder, so the two git commands act on the repository of the user. `reset --hard FETCH_HEAD` moved the user's branch to the default branch of `origin`, dropped a commit that was not pushed (only the reflog has it) and an edit that was not committed, and `--depth 1` made the clone shallow. The job is `success`, with `DIFF::same_commit=no`. With `--isolate` this happens in the workspace of the leg only.
2. `jdk17`: `"/bin/javac"` and `"/bin/java"` exist on a machine with a merged `/usr`, so the job tests the system Java (21 here) and passes. Also with `--isolate --hosted`.
3. In a throwaway container, `echo rm -rf "$AGENT_TOOLSDIRECTORY"/*` prints `rm -rf /bin /boot /dev /etc /home ...`, in the default mode and with `--isolate`. Steps that free disk space use lines of this form. With `--hosted` lci sets this variable, and the line is right.
4. `cd $ANDROID_HOME && ...` goes to the home of the user, in all three modes.

**When it happens:** the workflow reads a variable that the runner image sets and the machine does not have. lci could name such variables before the run: the list is fixed (`JAVA_HOME_<n>_X64`, `GOROOT_<v>_X64`, `ANDROID_*`, `VCPKG_INSTALLATION_ROOT`, `AGENT_TOOLSDIRECTORY`, `CHROMEWEBDRIVER`, `GECKOWEBDRIVER`, `EDGEWEBDRIVER`, `NVM_DIR`, `PIPX_*`, `SWIFT_PATH`, ...), and a job that reads one that is unset is not verified.

**Design:** README "Known limits" says that OS and tool versions can differ. It does not mention these variables. #68 (`ImageOS`) was the same kind for `--hosted`.

**Likely cause:** `internal/runner/env.go` sets `AGENT_TOOLSDIRECTORY` only when `r.opt.Hosted` is true, and nothing looks for the other names; `internal/cli/parity.go:parityWarnings` has no check for them.

**Repro**

```sh
git clone -q -b fx/nr-min-imagevars https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-imagevars
git commit -q --allow-empty -m "not pushed" && echo "// not committed" >> App.java
env -u JAVA_HOME_17_X64 -u VCPKG_INSTALLATION_ROOT lci run --json     # ok: true (needs a JDK 21 in /usr/bin)
git log --oneline -2; git status -s; git rev-parse --is-shallow-repository; git reflog -3
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr2. (Linux) A "free disk space" step runs for real on the user's machine: with passwordless sudo `lci run`, also `--isolate`, removes /usr/share/dotnet, the Android SDK, all unused docker images and the swap file and edits /etc/hosts, with no warning before or after; a later job then passes because of the changed /etc/hosts (false green)

Minimal workflow (fixture `nr-min-machine`):

```yaml
name: nr-min-machine
on: push
jobs:
  build:                                       # the usual lines of a job that needs disk space, a host name and swap
    runs-on: ubuntu-latest
    steps:
      - name: Safety of this fixture
        run: test "$RUNNER_ENVIRONMENT" = github-hosted || test -f /.nr-throwaway
      - name: Free disk space
        run: |
          sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc
          sudo docker image prune --all --force
      - name: Host name of the test server
        run: echo "127.0.0.1 db.nr.test" | sudo tee -a /etc/hosts
      - name: Swap
        run: sudo swapoff -a && sudo rm -f /swapfile && sudo fallocate -l 1M /swapfile
      - run: echo "DIFF::build=done"
  next:                                        # planted bug: the host name is not set in this job
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: getent hosts db.nr.test
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51426991054: `build` passes and `next` fails, because each job has a new machine.

**Actual (lci run), in a throwaway Ubuntu 24.04 container, user with `NOPASSWD` sudo, `docker` and `swapoff` replaced by programs that only write down their arguments:** exit 0, `ok: true`, `warnings: []`, `gaps: []`, `lci status` ready to post. `next` is `success`. Afterwards:

- `/usr/share/dotnet` and `/usr/local/lib/android` of the machine are gone,
- `/swapfile` is replaced by a file of 1 MB, `swapoff -a` was called,
- `docker image prune --all --force` was called, which removes every image that no container uses,
- `/etc/hosts` has the new line, so the next job and all later runs resolve `db.nr.test`.

`lci run --isolate` and `lci run --hosted` do the same. `lci push` isolates by default (ADR 0109), so it should do the same; not run.

A user whose sudo asks for a password is safe: the step fails at once with `sudo: a terminal is required to read the password` (no wait), also from a terminal where sudo was used a moment ago.

**When it happens:** passwordless sudo (many cloud and dev VMs, dev containers) or lci run as root in a container that has `sudo`. These lines are in many workflows, because hosted runners have little free disk space.

**Design:** ADR 0082 keeps `runner.environment` at `self-hosted` "because workflows run destructive clean-up steps (for example freeing disk space) only on github-hosted". Most workflows have no such `if:`. The README does not say that `sudo` steps change the machine. Different from #1144 and #1164 (home folder and logins): this is the system itself. A warning in `lci plan` and `lci run` for a step that calls `sudo`, `docker ... prune` or `swapoff`, or a refusal without a flag, would be enough to stop the surprise.

**Likely cause:** no check exists: `internal/cli/parity.go:parityWarnings` and `internal/cli/gitwarn.go:gitWarnings` read the scripts for other patterns only.

**Repro**

```sh
# only in a container or VM that you can throw away: the first step checks for this file
sudo touch /.nr-throwaway
git clone -q -b fx/nr-min-machine https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-machine
lci run --json --isolate; ls -d /usr/share/dotnet /usr/local/lib/android; tail -1 /etc/hosts
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr3. In a clone with the user's own `git sparse-checkout`, lci tests only the folders that are on disk: missing tests do not run, the run is green with no note, and the leg cache gives the pass to the full tree later (false green)

Minimal workflow (fixture `nr-min-sparse`):

```yaml
name: nr-min-sparse
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          for t in */test.sh; do echo "run $t"; bash "$t"; done
          echo "DIFF::packages=$(ls -d */ | tr -d '\n')"
```

`api/test.sh` passes, `web/test.sh` fails (planted bug).

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51424268947: `test` fails in `web/test.sh`.

**Actual (lci run) after `git sparse-checkout set .github api`:** `ok: true`, `DIFF::packages=api/`, no warning, no gap, tree clean, `lci status` ready to post.

- The pass is stored in the leg cache under the tree of HEAD. After `git sparse-checkout disable`, with `web/` on disk, `lci run` is `success:cached`. A second worktree of the same repository with all files gets it too.
- `lci run --isolate` and `--no-cache` with the full tree are right.
- Cone mode, `--no-cone`, a sparse index and a sparse checkout of one worktree give the same.

**When it happens:** a monorepo where people work with a sparse checkout, and a step that finds its input with a glob, `find`, `pytest`, `go test ./...`, a lint of the whole tree.

**Design:** ADR 0030/0040: the default mode uses the work tree of the user. ADR 0037 lets only a clean tree into the cache, because it is then equal to HEAD. That is not so here.

**Likely cause:** `internal/git/git.go:hiddenChanges`: a missing skip-worktree file is a hidden change (#221), except when `core.sparseCheckout` is true ("Sparse checkout leaves the file out on purpose"). For the cache and the guard, such a tree is not the tree of HEAD. A note, no cache, and a gap or a switch to an isolated leg would each be better than silence.

**Repro**

```sh
git clone -q -b fx/nr-min-sparse https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-sparse
git sparse-checkout set .github api
lci run --json                          # ok: true
git sparse-checkout disable
lci run --json                          # ok: true, success:cached
lci run --json --isolate --no-cache     # fails, as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr4. Shared workspace: a checkout step without `submodules: true` or `lfs: true` passes when the user's clone has the submodule or the LFS files, with no note; on GitHub the folder is empty and the files are pointers (false green)

Minimal workflow (fixture `nr-min-coinputs`):

```yaml
name: nr-min-coinputs
on: push
jobs:
  submodule:                                   # planted bug: submodules: true is missing
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: test -f lib/VERSION || { echo "lib is empty"; exit 1; }
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51424701529: `lib is empty`, exit 1.

**Actual (lci run) in a clone made with `--recurse-submodules`:** `ok: true`, no note in the step log, no warning, no gap, `lci status` ready to post. `lci run --isolate` fails, as on GitHub.

The same happens without `lfs: true` in a clone where git-lfs is installed (shared passes, `--isolate` gives the pointer files; checked with a local repository only, the proxy of the test machine refuses the LFS server), and with another filter driver such as git-crypt.

**When it happens:** the first workflow of a repository with submodules or LFS, or a new job in it, where the input is forgotten. This is one of the usual reasons for "works here, fails in CI".

**Design:** ADR 0040: the shared checkout is the tree of the user. The shim already reports the other direction (`submodules: true` and a submodule that is not there is the gap `unsupported:checkout-submodules`). The tree has a gitlink or a `filter=lfs` attribute, so lci can see that the checkout on GitHub differs, and say so.

**Likely cause:** `internal/shims/checkout.go:checkout` looks at submodules only when the input is set (`submodulesMode`, `pendingSubmodules`).

**Repro**

```sh
git init -q -b main lib.src && (cd lib.src && echo 2 > VERSION && git add VERSION && GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid GIT_AUTHOR_DATE='1700000000 +0000' GIT_COMMITTER_DATE='1700000000 +0000' git commit -q --no-gpg-sign -m 'version 2')
git clone -q -b fx/nr-min-coinputs https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-coinputs
git submodule init && git config submodule.lib.url "$PWD/../lib.src"
git -c protocol.file.allow=always submodule update
lci run --json                          # ok: true
lci run --json --isolate --no-cache     # fails, as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr5. Shared workspace: checkout with `submodules: true` passes when the commit of the submodule was never pushed, and the run is ready to post; GitHub fails the checkout ("not our ref")

Minimal workflow (fixture `nr-min-subunpushed`):

```yaml
name: nr-min-subunpushed
on: push
jobs:
  test:                                        # planted bug: the commit of lib was never pushed
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {submodules: true}
      - run: echo "DIFF::version=$(cat lib/VERSION)"
```

The gitlink of `lib` names a commit that exists only in the clone of the user.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51424709677: the checkout fails: `upload-pack: not our ref 461dab27...`, `Fetched in submodule path 'lib', but it did not contain 461dab27...`.

**Actual (lci run):** `ok: true`, `DIFF::version=2`, no warning, no gap, `lci status` ready to post. The step log only has the general notice that submodules are not updated in the shared workspace. `lci run --isolate` fails as GitHub does.

**When it happens:** commit in the submodule, commit in the parent, push of the parent only. git itself has `push.recurseSubmodules=check` for this mistake.

**Design:** #584 made other submodule states that GitHub refuses fail or be a gap in the shared workspace. A cheap local check exists: `git -C lib branch -r --contains <commit>` is empty when no remote branch that the clone knows has the commit.

**Likely cause:** `internal/shims/checkout.go:pendingSubmodules` reads only the first character of `git submodule status`: a submodule at the commit of the gitlink counts as done.

**Repro**

```sh
git init -q -b main lib.src && (cd lib.src && echo 2 > VERSION && git add VERSION && GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid GIT_AUTHOR_DATE='1700000000 +0000' GIT_COMMITTER_DATE='1700000000 +0000' git commit -q --no-gpg-sign -m 'version 2')
git clone -q -b fx/nr-min-subunpushed https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-subunpushed
git submodule init && git config submodule.lib.url "$PWD/../lib.src"
git -c protocol.file.allow=always submodule update
git config submodule.lib.url https://github.com/sankalphs/lci-difftest.git
lci run --json                          # ok: true
lci run --json --isolate --no-cache     # the checkout fails, as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr6. --isolate in a clone with the user's own `git sparse-checkout`: an uncommitted edit outside the sparse folders is not copied and the leg tests HEAD with no note; a new file there fails the checkout ("outside of your sparse-checkout definition")

Minimal workflow (fixture `nr-min-sparse`):

```yaml
name: nr-min-sparse
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          for t in */test.sh; do echo "run $t"; bash "$t"; done
          echo "DIFF::packages=$(ls -d */ | tr -d '\n')"
```

`web/test.sh` fails at HEAD (planted bug). The user has a sparse checkout with `api` only and writes a new `web/test.sh` that passes. `git status` shows ` M web/test.sh`.

**Expected:** ADR 0121: an isolated leg tests the uncommitted changes, "what the user sees on a dirty tree", and the log says how many paths were copied. GitHub at HEAD: https://github.com/sankalphs/lci-difftest/actions/runs/51424268947 (fails).

**Actual (lci run --isolate):**

1. The leg tests the old `web/test.sh` of HEAD and fails. No line says that the edit was left out. The other direction, an edit that breaks a test, is a false green for the edit.
2. With a new, untracked file `web/new.sh` the checkout step fails: `cannot read the uncommitted changes of the working tree: git add -A: exit status 1: The following paths and/or pathspecs matched paths that exist outside of your sparse-checkout definition`.

Related, same git command: an untracked folder that is a git repository without a commit (`git init tmp/x`) fails every isolated leg of a dirty tree with `'tmp/x/' does not have a commit checked out`.

**Likely cause:** `internal/shims/overlay.go:workingTree` runs `git add -A -- .` with a copy of the index, but without `--sparse`. The copy already clears the skip-worktree flag of present files; the sparse patterns still make `git add` leave them out. `git add --sparse` needs git 2.34.

**Repro**

```sh
git clone -q -b fx/nr-min-sparse https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-sparse
git sparse-checkout set .github api
mkdir -p web && echo 'exit 0' > web/test.sh && git status -s
lci run --json --isolate --no-cache     # fails with the old file, no note
git sparse-checkout set --no-cone '/*' '!/web/'; mkdir -p web; echo 'echo new' > web/new.sh
lci run --json --isolate --no-cache     # the checkout step fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr7. (Linux) A tool of the runner image that the machine does not have is not named when the script hides it: `if command -v shellcheck`, `$(yamllint ... | grep -c error)` pass without a check (false green, parity complete)

Minimal workflow (fixture `nr-min-hiddentool`):

```yaml
name: nr-min-hiddentool
on: push
jobs:
  guarded:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: bash scripts/lint.sh
  counted:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - id: lint
        run: echo "errors=$(yamllint -f parsable conf.yml | grep -c error)" >> "$GITHUB_OUTPUT"
      - if: steps.lint.outputs.errors != '0'
        run: echo "yamllint found ${{ steps.lint.outputs.errors }} errors"; exit 1
```

`scripts/lint.sh`:

```bash
if command -v shellcheck > /dev/null; then
  shellcheck scripts/*.sh
else
  echo "shellcheck is not installed, skipped"
fi
```

`scripts/clean.sh` has `rm -rf $1/build` and `conf.yml` has a key twice (planted bugs).

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51426586536: both jobs fail (SC2086; "yamllint found 1 errors").

**Actual (lci run) on a machine without shellcheck and yamllint:** `ok: true`, `warnings: []`, `gaps: []`, `parity: complete`, `lci status` ready to post. The only sign is a line in the step log of a step that passed: `yamllint: command not found`, or the text of the script. `--isolate --hosted` gives the same.

**When it happens:** a lint script that is shared with a pre-commit hook or a Makefile, a tool in a pipe or in `$( )`, `tool || true`.

**Design:** ADR 0089: `env.tool_missing` is for a step that failed with exit code 127 and one of a few known tools. README "Known limits" says that tools can differ. A passed step is the case where nobody looks at the log. Two cheap signs: `<name>: command not found` in the output of a passed step, and a name of a fixed list of image tools (shellcheck, yamllint, parallel, ant, aws, az, helm, kubectl, bazel, packer, ...) that a `run:` script calls and PATH does not have. The second does not see a call inside `scripts/lint.sh`; the first does not see `command -v`.

**Likely cause:** `internal/runner/missing.go:markMissingTool` runs only for a failed step, and `missingTool` knows only the tools of ADR 0089.

**Repro**

```sh
git clone -q -b fx/nr-min-hiddentool https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nr-min-hiddentool
command -v shellcheck yamllint          # must print nothing
lci run --json                          # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## nr8. (main only) --isolate with `fetch-depth: 0` in a clone with thousands of remote branches: the checkout takes 7 s with 5,000 branches and 36 s with 10,000 (quadratic); one wildcard refspec takes under 1 s

Minimal workflow (fixture `nr-min-manyrefs`):

```yaml
name: nr-min-manyrefs
on: push
jobs:
  full:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5            # a repository with thousands of branches
        with: {fetch-depth: 0}
      - run: git branch -r | wc -l
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51426124666: passes; the fetch of all 3,344 branches of the repository takes 3 s over the network.

**Actual (lci run --isolate):** the result is right, but the time of the local fetch grows with the square of the number of `refs/remotes/origin/*`:

| remote branches | lci run --isolate | `git fetch` of the same refs with one wildcard |
|---|---|---|
| 500 | 0.44 s | 0.08 s |
| 2,000 | 1.75 s | 0.12 s |
| 5,000 | 7.3 s | 0.33 s |
| 10,000 | 36.2 s | 0.75 s |
| 30,000 (and 5,000 tags) | not done after 100 s | |

Each leg with `fetch-depth: 0` pays this, on each run. The default `fetch-depth: 1` is fast with 30,000 branches.

**When it happens:** a clone of a large repository where branches are not deleted, and a job that needs the history (release notes, `git describe`, affected packages of a monorepo). `lci push` isolates by default, so the push waits.

**Likely cause:** `internal/shims/fresh.go:remoteOnlySpecs` gives one refspec for each remote branch, and `freshCheckout` passes them to `git fetch --prune --stdin`. git compares each ref with each refspec. `+refs/remotes/origin/*:refs/remotes/origin/*` with a negative refspec (`^refs/remotes/origin/<name>`, git 2.29) for the few names that a local branch wins would be linear.

**Repro**

```sh
git init -q -b main r && cd r && git config user.name t && git config user.email t@example.invalid
mkdir -p .github/workflows && printf 'on: push\njobs:\n  full:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n        with: {fetch-depth: 0}\n      - run: git branch -r | wc -l\n' > .github/workflows/w.yml
git add . && git commit -qm i && git remote add origin https://github.com/o/r.git
s=$(git rev-parse HEAD)
seq 1 5000 | sed "s|.*|create refs/remotes/origin/team/ticket-& $s|" | git update-ref --stdin && git pack-refs --all
time lci run --isolate --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 takes 0.1 s with 5,000 branches, but gives the job only one branch (#120), so the slow part came with that fix.

## Duplicate check

Searched the issue list (open and closed) and findings/issues-*.json for sudo, /etc/hosts, disk space, image variable, JAVA_HOME, sparse, submodule, lfs, fileMode, replace, tool missing, not installed, nested repository, branches. Nearest: #68 (nr1), #1144 and #1164 (nr2: home and logins only), #221 and #736 (nr3), #584 (nr4, nr5), none for nr6, ADR 0089 (nr7), #120 (nr8). The core.fileMode case is a comment for #210 (`nr_c210.md`).

## Fixtures

Modes: S shared, I `--isolate`, H `--hosted`, C container.

| fixture | GitHub run | lci |
|---|---|---|
| nr-state (clone states, driver `nr_state.py`) | 51422983012 | clean clone: S, I match; states below |
| nr-image (variables, tools and services of the image) | 51424261562 | not run with lci (system job uses sudo) |
| nr-image2 (sudo, swap, arm64 containers) | 51426565924 | not run with lci |
| nr-min-imagevars | 51426592438 | nr1 |
| nr-min-machine | 51426991054 | C: nr2; with a sudo password the step fails at once |
| nr-min-sparse | 51424268947 | full clone S, I match; nr3, nr6 |
| nr-min-coinputs | 51424701529 | I match; S nr4 |
| nr-min-subunpushed | 51424709677 | I match; S nr5; S without the submodule: gap `unsupported:checkout-submodules` (right) |
| nr-min-hiddentool | 51426586536 | S, I H: nr7 |
| nr-min-manyrefs | 51426124666 | I match (4.3 s); nr8 |

`nr-min-sudo` (run 51426575349) is a leftover branch: the first form of nr-min-machine, which failed on GitHub because the swap file was in use. nr-min-coinputs and nr-min-subunpushed need the nested repository `lib/` from `nr_mklib.sh` before a new publish.

## Matched

- Clone states, S, I, second cached run, `status`, `plan`: packed refs, commit-graph, bitmap, multi-pack-index, partial clone (blob:none, tree:0), depth 1, alternates, untracked cache, split index, index v4, grafts file, `core.symlinks=false`, linked worktree, `.git` file, 30,000 branches with the default depth, reftable (git 2.49).
- Dirty states are reported as dirty and tested as they are on disk: skip-worktree, assume-unchanged, intent-to-add, ignored but tracked, merge and cherry-pick conflicts. Rebase stop and bisect test the HEAD of that state.
- 20,044 files, 5,000 commits, a 60 MB file, long paths: 0.43 s S, 1.2 s I, 0.13 s cached, same content. 300 workflows with a 256-leg matrix: 9.9 s, both planted failures found.
- sudo that needs a password fails at once, also in a terminal with a fresh sudo ticket.

## Notes, not filed

- `git replace` of the HEAD commit: S tests the replaced content, cached and ready to post; I is right. Very rare.
- `core.checkStat=minimal` with the same size and time, and a stale fsmonitor hook: git itself calls the tree clean.
- SHA-256 repository: S works, `--isolate` fails ("couldn't find remote ref"). GitHub.com has no such repositories.
- `sudo -E` on GitHub is now sudo-rs: "-E is ignored", the variables do not arrive. With the sudo of Ubuntu 24.04 they can arrive. Difference of the OS version.
- arm64 containers do not run on ubuntu-latest without binfmt (`exec format error`). A machine with qemu set up would pass. Not tested with lci.

## Not verified

xvfb-run and DISPLAY (#1098 is near), apt-get and systemctl in a real run, git-lfs against GitHub (the proxy refuses the LFS server), `lci push` for nr2 (only `run` was run), Windows, WSL, macOS.

## Filing (orchestrator)
- nr1-nr8 are #1172-#1179, comment on #210. All repeated on e0abca6 and 5b2d0a9 (nr2 in a container without network, with stand-ins for sudo, docker and swapoff; nr8: 9.4 s with 5,000 branches, 5b2d0a9 0.2 s). The LFS part of nr4 was not repeated.
