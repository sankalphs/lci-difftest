# PV: state that survives with `--isolate` over jobs, runs and commits, lci main e0abca6

Linux only (Ubuntu 24.04). Expected values are from GitHub. Tools: `findings/pv_tool.py` (about 60 kinds of left-over state, one by one, and a
seeded fuzz of commit sequences, slots against `LCI_SLOTS=0`), `findings/pv_seq.py` (changes of the source repository), `findings/pv_run.py`
(fixtures with one commit per run), `findings/pv_write.py` (writes this file).

Event: from 06:47 to 07:04 UTC an early version of the fuzz followed a link out of its test folder and changed `/etc` of the shared container (mode 0644, some files); it was repaired, all PV results of that time were repeated, and the fuzz now checks each target and runs only as a user that is not root.

## 1. --isolate: from the second run on, every step after the checkout of a `container:` job fails with "sh is not on PATH in the job container"; the slot moves the workspace away under the bind mount (false red)

- Key pv1. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-container`):

```yaml
name: pv-min-container
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::a=$(cat a.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270607668: green, `DIFF::a=2`.

**Actual (lci, `--isolate`):** the first run is green. In the second and each later run the checkout says `reused the workspace of the last run of this leg`, and the next step fails:

```
##[error]shell sh: sh is not on PATH in the job container: program not found (run: lci doctor --json)
```

The message and its hint are wrong too: the image has `sh`. With `LCI_SLOTS=0` each run is green.

**When it happens:** each run after the first of any job with `container:` and a checkout into the workspace root, also at the same commit. `lci push` isolates by default, so this is the normal case for such a repository.

**Likely cause** (from the source): `internal/executor/docker.go` `startJob` bind-mounts the empty slot workspace before the first step. `internal/shims/fresh.go` `reuseSlot` then removes that directory and renames `prev` to its path. The container keeps the removed directory, so `docker exec -w <workspace>` fails, and `lookPath` reads each error as "not on PATH". Moving the entries of `prev` into the existing directory, or no reuse for a leg with a container, would avoid it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-container    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-container   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. --isolate: in a partial clone (`git clone --filter=blob:none`) the checkout of a commit that is not pushed fails with "missing blob object ... remote did not send all necessary objects" (false red)

- Key pv2. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-partial`):

```yaml
name: pv-min-partial
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::a=$(cat a.txt)"
```

The workflow is only a default checkout. The source repository is a clone made with `--filter=blob:none`, with a commit that is not pushed.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51269911799: green, `DIFF::a=3`.

**Actual (lci, `--isolate`):** the checkout step fails:

```
fatal: missing blob object '02fd5e9f...'
error: remote did not send all necessary objects
```

The missing blob is an old version of `a.txt`, which the tested commit does not need. It fails with and without slots (`LCI_SLOTS=0`). A `--filter=tree:0` clone fails too (`bad tree object`). When the same commit is on `origin`, the run is green, and so is a checkout with `fetch-depth: 0`.

**When it happens:** each run with an unpushed commit when a file of the repository has an older version, which is almost every repository. `lci push` tests the commit before the push, so a user of a partial clone cannot get a green push.

**Likely cause:** `internal/shims/fresh.go`: `fastFetch` declines a partial clone, and `git fetch --depth=1` from the source then checks the connectivity through the alternates (`shareObjects`). The clone has no promisor remote, so an object that the source left out is an error. #225 (shallow source) is the same family; `shareObjects` handles only the shallow case.

**Repro**

```sh
python3 findings/pv_run.py local pv-min-partial
# or by hand
git clone -q --filter=blob:none -b fx/pv-min-partial https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pv-min-partial
git commit -q --amend --no-edit --reset-author    # a commit that is not pushed
lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. --isolate with `fetch-depth: 0`: when the last tested commit is gone from the local repository (pruned after an amend, or a new clone at the same path), every later checkout fails with "bad object HEAD" (false red that stays)

- Key pv3. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-prune`):

```yaml
name: pv-min-prune
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {fetch-depth: 0}
      - run: echo "DIFF::log=$(git log --format=%s | paste -sd,)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51269918868: green.

**Actual (lci, `--isolate`):** run lci, amend the commit, remove the old one with `git gc --prune=now`, run lci again:

```
checkout: reused the workspace of the last run of this leg; only changed files are written
fatal: bad object HEAD
error: <repository> did not send all necessary objects
```

Each later run fails in the same way, also after new commits, until the user deletes the slot folder in the temp directory. The error does not name that folder. `LCI_SLOTS=0` is green.

**When it happens:** (a) amend, rebase or a deleted branch, and then a prune of the old commit; git does this by itself only after its expiry time, so mostly for a slot that was not used for some weeks; (b) delete the repository and clone it again at the same path, when the last tested commit was never pushed. Form (b) also happened by accident in this test work. Shallow checkouts (the default) are not affected.

**Likely cause:** `internal/shims/fresh.go` `scrubClone` keeps `HEAD` detached at the last tested commit. A full-history slot reads its objects only through `objects/info/alternates`, so that commit goes with the source. The failed fetch returns an error and does not fall back to a new clone, and `slot.close` keeps the clone with its marker.

**Repro**

```sh
git clone -q -b fx/pv-min-prune https://github.com/sankalphs/lci-difftest.git r && cd r
git commit -q --amend --no-edit --reset-author
lci run --json --no-cache --isolate    # green
git commit -q --amend --no-edit --date=now
git reflog expire --expire=now --all && git gc -q --prune=now
lci run --json --no-cache --isolate    # red, and in each later run
# or: python3 findings/pv_seq.py prune0 reclone0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. (Linux) --isolate: files of another owner in the slot (`docker run -v "$PWD:/src"` as root, `sudo chown -R`) make the checkout of the second run fail; later runs leave a temp workspace behind each time (false red)

- Key pv4. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-rootfiles`):

```yaml
name: pv-min-rootfiles
on: push
jobs:
  docker:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker run --rm -v "$PWD:/src" -w /src alpine:3.20 sh -c 'mkdir -p dist && cp a.txt dist/'
      - run: echo "DIFF::dist=$(cat dist/a.txt)"
  chown:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sudo chown -R 1000:1000 .     # for a container that runs as uid 1000
      - run: echo "DIFF::a=$(cat a.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51269925535: both jobs are green; a new runner has no files of an earlier run.

**Actual (lci, `--isolate`):**

- Job `docker`, lci run by a normal user (not root): run 1 is green. The checkout of run 2 fails: `checkout: clean the workspace: unlinkat .../dist/a.txt: permission denied`. From run 3 on it is green again. Then the slot cannot be used any more, and two of the next runs left a new `lci-ws-*` folder with files of root in the temp directory, which the user cannot delete without `sudo`.
- Job `chown`, lci run by root: run 2 fails with `fatal: detected dubious ownership in repository at <slot>`, run 3 is green. The slot folder itself keeps the other owner. (`chown` of only some tracked files gives no error, but the next job sees that owner.)

With `LCI_SLOTS=0` both jobs are green in each run.

**When it happens:** any job that builds with `docker run -v "$PWD:..."` in an image that runs as root and writes into a folder of the workspace, on a Linux host with a normal user. lci gives the files of its own job containers and docker actions back to the user; a `docker run` in a step gets no such fix.

**Likely cause:** `internal/shims/fresh.go` `freshCheckout`: after the failed `scrubClone`, the default case tries to empty the same folder and returns its error. #428 fixed this only for folders without the write bit. A leg that cannot clean its slot could use a new temp workspace, as `openSlot` does.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-rootfiles    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-rootfiles   # the same with LCI_SLOTS=0
```

The harness ran as root, which shows job `chown`. For job `docker`, run lci as a user who is not root and can use docker. The runs of job `docker` as uid 1000 used a repository with the same steps.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. --isolate: a Unix socket or named pipe that a step leaves in the workspace survives in the reused slot: the server of the next run fails with "Address already in use", `mkfifo` with "File exists" (false red)

- Key pv5. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-socket`):

```yaml
name: pv-min-socket
on: push
jobs:
  socket:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          python3 server.py app.sock &
          curl -s --retry 20 --retry-all-errors --retry-delay 1 --max-time 20 --unix-socket app.sock http://localhost/
  fifo:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          mkfifo pipe
          cat a.txt > pipe &
          echo "DIFF::a=$(cat pipe)"
```

`server.py` binds `socketserver.UnixStreamServer("app.sock", ...)`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51269932086: green.

**Actual (lci, `--isolate`):** run 1 is green; run 2 and each later run fail:

```
OSError: [Errno 98] Address already in use
mkfifo: cannot create fifo 'pipe': File exists
```

`LCI_SLOTS=0` is green in each run.

**When it happens:** a job that starts a server on a socket in the workspace root or in a folder with tracked files. lci stops the server at the end of the job, so the server does not remove its socket. A socket in a folder that has only untracked files goes, because git removes the whole folder.

**Likely cause:** `internal/shims/fresh.go` `scrubClone` relies on `git clean -ffdxq`. git does not list sockets and pipes as untracked files, so they stay and `git status` does not show them.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-socket    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-socket   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. --isolate: files that `git lfs pull` or `git-crypt unlock` (a git filter) wrote in one job stay in the reused slot: a job without that step reads the real content, not the pointer (false green)

- Key pv6. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-filter`):

```yaml
name: pv-min-filter
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: unlock (what git-crypt unlock and git lfs pull do)
        run: |
          git config filter.crypt.clean 'tr A-Z a-z'
          git config filter.crypt.smudge 'tr a-z A-Z'
          rm secret.env
          git checkout -- secret.env
      - run: grep ^TOKEN= secret.env && sleep 2      # the build
      - uses: actions/upload-artifact@v4
        with: {name: build, path: a.txt}
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4
        with: {name: build, path: in}
      - run: |
          echo "DIFF::secret=$(cat secret.env)"
          echo "DIFF::status=$(git status --porcelain secret.env)"
      - run: grep ^TOKEN= secret.env      # needs the unlock step, but the job does not have it
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270382097: job `test` has a new checkout: `DIFF::secret=token=dummy`, `DIFF::status=`, exit 1.

**Actual (lci, `--isolate`):** `DIFF::secret=TOKEN=DUMMY`, `DIFF::status= M secret.env`, green, in 3 of 3 runs. `LCI_SLOTS=0` is red as on GitHub.

**With real git-lfs** (local only, git-lfs is on the host; `git lfs pull` with the object already in `.git/lfs`): the next run of the same leg finds the real file instead of the pointer after a checkout with `lfs: false`, 5 of 5. `git-crypt` itself was not tested; its unlock also sets a filter in `.git/config` and checks the files out again.

**When it happens:** between jobs of one run when they share the run workspace (ADR 0195), else from run to run of the same leg. It hides a missing `git lfs pull` or unlock step. For a filter in the local config the job must last more than about a second: git compares the content again when the file and the index are of the same second. The same happens after a step with a local `core.autocrlf` or `.git/info/attributes` checked files out again.

**Likely cause:** `internal/shims/fresh.go` `scrubClone`: the stat data in the index fits the files that the filter wrote, so `update-index --refresh` and `git checkout --force` take them as unchanged. #476 handles only a changed `.gitattributes`. The scrub sees the old `.git/config` and could write all files again when it has `filter.*`, `core.autocrlf` or `core.eol`, or when `info/attributes` or `.git/lfs` is there.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-filter    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-filter   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Between jobs of one run: main only (5b2d0a9 has no run workspace). From run to run of one leg: 5b2d0a9 has it too (checked with git-lfs).

## 7. (main only) --isolate: a reused slot keeps the commits of earlier runs in `.git/shallow`: `git fetch --deepen=N` in a step fails with "error in object: unshallow <sha>" (false red)

- Key pv7. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-deepen`):

```yaml
name: pv-min-deepen
on: push
jobs:
  deepen:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: git fetch --deepen=1
      - run: echo "DIFF::changed=$(git diff --name-only HEAD~1)"
  main:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: git fetch --no-tags --depth=3 origin "$GITHUB_REF"
      - run: echo "DIFF::commits=$(git log --format=%s | paste -sd,)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51269991141: green, `DIFF::changed=a.txt`.

**Actual (lci, `--isolate`):** with each commit already on GitHub, runs 1 and 2 are green, and from run 3 on job `deepen` fails with exit code 128: `fatal: error in object: unshallow <sha of an earlier run>`. `.git/shallow` has one line per earlier run instead of one. `LCI_SLOTS=0` is green in each run.

**When it happens:** a job with `git fetch --deepen=N` after the default checkout, when a commit of an earlier run is on GitHub. #977 is a different fault of the same command: there the tested commit itself is not pushed, the fetch passes and brings nothing. Job `main` (`git fetch --depth=3 origin <ref>`) agrees with GitHub.

**Likely cause:** `internal/shims/fresh.go`: `scrubClone` keeps `.git/shallow`, `fastFetch` adds the new commit to the old lines, and `ownObjects` (#451) then deletes the objects of the old commits. The server answers `unshallow` for an old line, and git does not find that object. Only the boundary of the new fetch should stay in the file.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-deepen    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-deepen   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Main only: 5b2d0a9 is green in all 5 runs.

## 8. --isolate with `fetch-depth: 0`: after a step ran `git fetch --depth=1 origin <branch>`, the next run starts as a shallow repository, so tools that refuse a shallow clone fail (false red)

- Key pv8. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-shallowmark`):

```yaml
name: pv-min-shallowmark
on: push
jobs:
  version:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {fetch-depth: 0}
      - run: |
          echo "DIFF::shallow=$(git rev-parse --is-shallow-repository)"
          test ! -f .git/shallow      # setuptools-scm, GitVersion and lerna stop here
      - run: git fetch --no-tags --depth=1 origin fx/pp-min-originmain-base      # a baseline of another branch
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271137662: green, `DIFF::shallow=false`.

**Actual (lci, `--isolate`):** run 1 is green; run 2 and each later run have `DIFF::shallow=true` and fail. `LCI_SLOTS=0` is green in each run. The history of HEAD is complete; only the mark is wrong.

**When it happens:** a full-history job that also fetches a baseline with a depth, when the local repository does not have the fetched commit (the branch moved on the remote, or it is a `--single-branch` clone, as in the repro). When the source has the commit, the checkout removes the mark.

**Likely cause:** `internal/shims/fresh.go` `scrubClone` keeps `.git/shallow`; `freshCheckout` then relies on `git fetch --unshallow` from the source, which ignores a line whose commit it does not have.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-shallowmark    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-shallowmark   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 9. --isolate: `${{ github.workspace }}` in the `volumes:` of a service is the working tree of the user, not the workspace of the job: the service does not see what the steps build (false red)

- Key pv9. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-svcvol`):

```yaml
name: pv-min-svcvol
on: push
jobs:
  web:
    runs-on: ubuntu-latest
    services:
      web:
        image: nginx:1.27-alpine
        ports: ['18080:80']
        volumes: ['${{ github.workspace }}:/usr/share/nginx/html:ro']
    steps:
      - uses: actions/checkout@v4
      - run: mkdir dist && echo built > dist/index.html      # the build
      - run: echo "DIFF::page=$(curl -sf http://localhost:18080/dist/index.html)"
      - run: curl -sf http://localhost:18080/dist/index.html
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270601328: green, `DIFF::page=built`.

**Actual (lci, `--isolate`):** `curl` fails with exit code 22 (404) in each run. `docker inspect` shows the bind mount `<working tree>:/usr/share/nginx/html`, while the steps run in the slot workspace. `LCI_SLOTS=0` gives the same result, so this is not about reuse.

Without `:ro` the service writes into the working tree of the user (follows from the mount; not tested).

**When it happens:** each isolated run of a job whose service mounts the workspace or a folder below it, for example a web server that serves the build output.

**Likely cause:** `internal/runner/leg.go`: `containerSpecs(lr.j, lr.ctx, &spec)` evaluates the volumes before the executor has made the workspace, so `github.workspace` is still the repository root. The volumes of a job `container:` go through the same call; that form was not tested.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-svcvol    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-svcvol   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 10. (low, main only) --isolate: the HEAD reflog of a reused slot names the commit of the last run, so `git fsck` fails with "invalid reflog entry" (false red)

- Key pv10. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-fsck`):

```yaml
name: pv-min-fsck
on: push
jobs:
  fsck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: git fsck --no-dangling
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270003293: green.

**Actual (lci, `--isolate`):** the first run at each new commit fails: `error: HEAD: invalid reflog entry <sha of the last run>`, exit code 2. A second run at the same commit is green. `LCI_SLOTS=0` is green.

**Likely cause:** `internal/shims/fresh.go`: `scrubClone` deletes the reflogs but keeps `HEAD` at the last commit, so the checkout writes `moving from <old sha>`; `ownObjects` then deletes that commit. On GitHub the entry starts from an unborn branch.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-fsck    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-fsck   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Main only: 5b2d0a9 is green in 3 of 3 runs.

## 11. (low, main only) --isolate: after a step ran `git update-index --split-index`, the next checkout fails with "sharedindex...: index file open failed" (false red)

- Key pv11. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-p*.json).

Minimal workflow (fixture `pv-min-splitindex`):

```yaml
name: pv-min-splitindex
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sleep 2      # the build
      - run: |
          git status --short
          git update-index --split-index
          echo "DIFF::entries=$(git ls-files a.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51271484194: green.

**Actual (lci, `--isolate`):** every second run fails in the checkout with exit code 128: `fatal: .git/sharedindex.<hash>: index file open failed: No such file or directory`. `LCI_SLOTS=0` is green. Rare in real workflows. `core.splitIndex=true` alone did not show it.

**Likely cause:** `internal/shims/fresh.go`: `slotLeftovers` accepts a split index when `git ls-files -v` finds no flags, and `scrubClone` then deletes `.git/sharedindex.*` but keeps the `index` that needs it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the branch has one commit for each run
python3 findings/pv_run.py local pv-min-splitindex    # runs lci --isolate at each commit, oldest first, then again
python3 findings/pv_run.py local0 pv-min-splitindex   # the same with LCI_SLOTS=0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Main only: 5b2d0a9 is green in all 5 runs.

## Comment candidate

`findings/pv_c967.md` for #967 (two more forms).

## Fixtures

| fixture | finding | GitHub | lci at each commit, then again |
|---|---|---|---|
| pv-min-container | pv1 | green | green, red, red |
| pv-min-partial | pv2 | green | red in all 4 |
| pv-min-prune | pv3 | green | red after the prune (sequence by hand, `pv_seq.py`) |
| pv-min-rootfiles | pv4 | green | `chown` as root: green, red, green; `docker` as uid 1000: green, red, then green |
| pv-min-socket | pv5 | green | green, red, red |
| pv-min-filter | pv6 | red (`test`) | green in all 3 |
| pv-min-deepen | pv7 | green | green, green, red, red, red |
| pv-min-shallowmark | pv8 | green | green, red, red |
| pv-min-svcvol | pv9 | green | red in all 3 |
| pv-min-fsck | pv10 | green | green, red, green |
| pv-min-splitindex | pv11 | green | green, red, green, red, green |

## No difference between slots and `LCI_SLOTS=0`

- Left by a step: hooks and `core.hooksPath`, tags, notes, stash, replace refs, worktrees, orphan branch, extra remotes, lock files, unmerged index, staged and intent-to-add files, sparse index, `feature.manyFiles`, fsmonitor, untracked cache, read-only and mode 0 folders, odd file names, `core.fileMode=false` with `chmod`, deleted or damaged `.git` parts.
- Commits: edit, rename, case-only rename, mode, file to folder or link and back, `.gitignore`, `.gitattributes`, CRLF, binary files, amend, reset. About 300 runs of the repeated fuzz (as uid 1000) and 25 runs each at depth 1 and 0 with SIGKILL or SIGINT at a random moment; the only differences are forms of pv5 and a `git fsck` warning.
- Three lci processes at once on one repository, with artifact and other jobs: 24 of 24 runs green.
- A linked worktree with a blank in its path as the source; dirty tree, then clean.

## Ruled out or low

- A slot keeps `.git/description`, `objects/info/commit-graph` and `packs`, objects of earlier runs (full history), and a tracked file that is a hard link to a file outside of the workspace.

## Not tested

- ACLs and extended attributes (no tools on the host), git-crypt, LFS on GitHub (the push of a pointer without its object is refused), submodules added and removed, a second `path:` checkout in the slot sequences, processes that write after the job ends, change of `runs-on`, job id or matrix size (from the source: a new slot key), npm store and task cache (covered by VZ, UA and PJ), change between shared and isolated mode.

## Clean-up

No auxiliary branches or tags; each fx/pv-min-* branch belongs to a finding.

## Filing (orchestrator)
- pv1-pv11 are #1028-#1038, comment on #967. Job `docker` of pv4 repeated as uid 1000: run 2 fails, runs 1 and 3 pass.
