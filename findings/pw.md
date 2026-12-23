# PW: codebases in new languages (Elixir, Erlang, Nim, R, Babashka, Prolog, Haxe, Zig, Deno, Solidity, Racket, Pascal)

lci main e0abca6, Linux (Ubuntu 24.04). Linux only.

## pw1: --isolate: a job with `container:` and actions/checkout fails with "sh: command not found" as soon as its workspace is reused (the second run, or the second artifact job of the first run) (false red)

Minimal workflow (fixture `pw-min-ctrslot`):

```yaml
name: min-ctrslot
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::build=$(cat VERSION)"
          mkdir dist && cp VERSION dist/
      - uses: actions/upload-artifact@v4
        with: { name: dist, path: dist }
  test:
    needs: build
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4
        with: { name: dist, path: dist }
      - run: echo "DIFF::test=$(cat dist/VERSION)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51269005816, both jobs green, `DIFF::build=1.4.0`, `DIFF::test=1.4.0`.

**Actual (lci, `--isolate`):** the first `run:` step after the checkout fails, although the image has `sh`:

```
##[error]sh: command not found
##[error]shell sh: sh is not on PATH in the job container: program not found (run: lci doctor --json)
```

- First run: job `build` passes, job `test` fails. Jobs with artifacts share one workspace (ADR 0195), so `test` reuses the clone of `build`.
- Each later run: already `build` fails (3 of 3). A container job without artifacts is right in the first run and wrong from the second on (one slot per leg, ADR 0122).
- `LCI_SLOTS=0`: green each time. `lci push` isolates by default (ADR 0109), so a second push of a repository with a container job is affected.
- The hint is wrong too: lci drops the text of docker, so the user looks for a missing shell.

**Cause:** the job container starts before the steps, with a bind mount of the empty workspace. Then `internal/shims/fresh.go:reuseSlot` removes that directory (`os.Remove(dir)`) and renames the old clone into its place. The mount of the container still points to the removed directory. Each `docker exec` whose working directory is the workspace then ends with exit 128:

```
OCI runtime exec failed: exec failed: unable to start container process: current working directory is outside of container mount namespace root
```

`internal/executor/docker.go:lookPath` is the first such exec and turns every error into "is not on PATH". Seen with a wrapper that logs the docker calls, and with docker alone (`docker run -d -v d:/w -w /w`, replace `d` with another directory, `docker exec`).

A possible fix: in a leg with a job container, move the entries of the old clone into the existing directory (rename each entry) and keep the directory itself; or mount the parent of the workspace, as GitHub mounts `/__w`. `lookPath` can also keep the error text of docker.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest, on a Linux host with docker
python3 harness/linux_host.py all pw-min-ctrslot   # pushes fx/pw-min-ctrslot, runs lci, compares
# or by hand
git clone -q -b fx/pw-min-ctrslot https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pw-min-ctrslot
lci run --json --isolate --no-cache                    # job test fails; run it again: job build fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29. 5b2d0a9 has the bug from the second run on; that main fails in the first run is new with the run workspace of ADR 0195. This is not "main only".

## pw2: actions/cache between a job container and the host, or in an Alpine/busybox image: GitHub misses or cannot save (no zstd, no GNU tar), lci always hits (false green)

Minimal workflow (fixture `pw-min-ctrcache`):

```yaml
name: min-ctrcache
on: push
jobs:
  host:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir vendor && echo dep > vendor/dep.txt
      - uses: actions/cache/save@v4
        with: { path: vendor, key: 'host-${{ github.run_id }}' }
  debian:
    runs-on: ubuntu-latest
    container: python:3.12-slim
    steps:
      - run: mkdir vendor && echo dep > vendor/dep.txt
      - uses: actions/cache/save@v4
        with: { path: vendor, key: 'debian-${{ github.run_id }}' }
  alpine:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: mkdir vendor && echo dep > vendor/dep.txt
      - uses: actions/cache/save@v4
        with: { path: vendor, key: 'alpine-${{ github.run_id }}' }
  use:
    needs: [host, debian, alpine]
    strategy:
      fail-fast: false
      matrix:
        image: ['', 'python:3.12-slim', 'alpine:3.20']
    runs-on: ubuntu-latest
    container: ${{ matrix.image }}
    steps:
      - uses: actions/cache/restore@v4
        id: h
        with: { path: vendor, key: 'host-${{ github.run_id }}' }
      - run: echo "DIFF::host=${{ steps.h.outputs.cache-hit }} $(ls vendor)"; rm -rf vendor
      - uses: actions/cache/restore@v4
        id: d
        with: { path: vendor, key: 'debian-${{ github.run_id }}' }
      - run: echo "DIFF::debian=${{ steps.d.outputs.cache-hit }} $(ls vendor)"; rm -rf vendor
      - uses: actions/cache/restore@v4
        id: a
        with: { path: vendor, key: 'alpine-${{ github.run_id }}' }
      - run: echo "DIFF::alpine=${{ steps.a.outputs.cache-hit }} $(ls vendor)"
      - run: cat vendor/dep.txt
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270211499. `cache-hit` of the three caches in the three legs of `use`:

| saved in | restored on the host | in `python:3.12-slim` | in `alpine:3.20` |
|---|---|---|---|
| host | true | miss | miss |
| `python:3.12-slim` | miss | true | "Failed to restore", miss |
| `alpine:3.20` | miss | miss | miss |

All three legs fail at `cat vendor/dep.txt` (exit 1).

- The cache version has the compression method. The host has `zstd`; most images (`*-slim`, `node:22-bookworm`, `*-alpine`) do not, so the action uses gzip there. The two never see the caches of each other.
- With busybox tar (all Alpine images without the package `tar`) nothing is saved: `/bin/tar: unrecognized option: posix`, then the warning annotations `Failed to save: "/bin/tar" failed with error: The process '/bin/tar' failed with exit code 1` and `Cache save failed.` The step stays green. A restore of an entry that matches the version fails in the same way (`unrecognized option: P`) and counts as a miss.

**Actual (lci):** `true` in all nine cells, the run is green and gives no warning.

This is a common shape: one host job installs the dependencies and fills the cache, the container jobs restore it with `fail-on-cache-miss: true` or go on without an install step. The run is green in lci and red on GitHub. The projects `pw-ex` (Elixir, https://github.com/sankalphs/lci-difftest/actions/runs/51269205211) and `pw-erl` (Erlang, https://github.com/sankalphs/lci-difftest/actions/runs/51269683824) showed it: each `actions/cache` step in an Alpine image is a miss on GitHub in every run, and lci tests the hit path only.

**Likely cause:** `internal/shims/cache.go:entryVersion`. The version is made of the paths only (the comment at `cacheEntry` names the compression, but it is not used), and the shim does not look at the image. In a job container it could ask once for `zstd` and `tar --version` (`docker exec`), add gzip or zstd to the version, and skip save and restore with GitHub's warning when tar is not GNU tar.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest, on a Linux host with docker
python3 harness/linux_host.py all pw-min-ctrcache   # pushes fx/pw-min-ctrcache, runs lci, compares
# or by hand
git clone -q -b fx/pw-min-ctrcache https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pw-min-ctrcache
lci run --json --isolate --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29. 5b2d0a9 does the same, so this is not "main only".

## pw3: Job container without git: the checkout is GitHub's source archive, so files with `export-ignore` are missing, `export-subst` is applied and `sparse-checkout` is ignored; lci has the full work tree (false green)

Minimal workflow (fixture `pw-min-nogit`; `.gitattributes`: `/tests export-ignore` and `/VERSION export-subst`, `VERSION`: `commit: $Format:%H$`):

```yaml
name: min-nogit
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: ${{ matrix.image }}
    strategy:
      fail-fast: false
      matrix: { image: ['', 'alpine:3.20', 'alpine/git:v2.49.1'] }
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::version=$(sed 's/[0-9a-f]\{40\}/SHA/' VERSION)"
          echo "DIFF::files=$(ls -A | sort | tr '\n' ' ')"
          echo "DIFF::mtime=$([ tests/run.sh -nt VERSION ] && echo newer; [ -d .git ] && echo git || echo nogit)"
      - run: sh tests/run.sh
  sparse:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
        with: { sparse-checkout: docs }
      - run: test ! -d src
      - uses: actions/checkout@v4
        id: sub
        continue-on-error: true
        with: { path: b, submodules: true }
      - run: 'echo "DIFF::sub=${{ steps.sub.outcome }}"'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51270450870. In an image without git, actions/checkout downloads the archive of the commit ("The repository will be downloaded using the GitHub REST API"). GitHub makes this archive with `git archive`, so:

- `alpine:3.20`: `tests/` is not in the workspace, and `VERSION` has the SHA (`DIFF::version=commit: SHA`). `sh tests/run.sh` fails with exit 2.
- Job `sparse`: `sparse-checkout: docs` has no effect, `src/` is there, and `test ! -d src` fails with exit 1.
- The legs on the host and in `alpine/git` have the work tree, green.

**Actual (lci):** all legs have the work tree with `tests/`, `VERSION` is `commit: $Format:%H$`, sparse checkout is applied. The run is green (false green).

`export-ignore` for tests, docs and CI files is usual in PHP, Elixir, R and other libraries, because it keeps the files out of the source package. Their test job in an Alpine image finds no tests on GitHub.

pt9 of this round (no `.git`, `submodules: true` fails) has the same root: lci always uses the git of the host. The three effects here are not in that report; a fix that only leaves out `.git` does not cover them. #377 is the same archive rule for remote actions.

**Likely cause:** `internal/shims/fresh.go:freshCheckout` runs git on the host and does not look for git (2.18 or higher) in the job container. A fix could use `git archive <sha>` for this case.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest, on a Linux host with docker
python3 harness/linux_host.py all pw-min-nogit   # pushes fx/pw-min-nogit, runs lci, compares
# or by hand
git clone -q -b fx/pw-min-nogit https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pw-min-nogit
lci run --json --isolate --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29. 5b2d0a9 does the same, so this is not "main only".

## pw4: Job container: upload-artifact and download-artifact follow absolute symlinks on the host: linked files are missing from the artifact or come from the host, and a download through a link can write to the host (false green and false red)

Minimal workflow (fixture `pw-min-ctrlink`):

```yaml
name: min-ctrlink
on: push
jobs:
  up:
    runs-on: ubuntu-latest
    container: python:3.12-slim
    steps:
      - run: |
          mkdir -p build dist /opt/lib
          echo app > build/app; echo lib > /opt/lib/mylib.so
          ln -s "$PWD/build/app" dist/app
          ln -s /opt/lib/mylib.so dist/mylib.so
          ln -s /etc/os-release dist/os-release
          cp build/app dist/plain
      - uses: actions/upload-artifact@v4
        with: { name: dist, path: dist }
  down:
    needs: up
    if: '!cancelled()'
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - run: mkdir -p /opt/pw-target && ln -s /opt/pw-target app
      - uses: actions/download-artifact@v4
        with: { name: dist, path: app }
      - run: |
          echo "DIFF::files=$(ls app/ | tr '\n' ' ')"
          echo "DIFF::os=$(. app/os-release; echo $ID)"
          test -s app/app && test -s app/mylib.so
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51272177380, green. The actions run in the container, so each link has its target there. The artifact has 4 files (`app mylib.so os-release plain`), `os-release` is the one of the image (`DIFF::os=debian`), and the download through `app -> /opt/pw-target` works.

**Actual (lci):**

- Upload: `stored 2 files as artifact dist`, step green, no warning. `app` (link to `/__w/.../build/app`, which is what `ln -s "$PWD/build/app"` makes) and `mylib.so` are missing. `os-release` is there with the content of the **host** (`NAME="Ubuntu"`, not Debian).
- Download: `mkdir <workspace>/app: file exists`, the step fails.
- When the target of the link exists on the host, the download writes there. With `ln -s /tmp dl` in the container and `download-artifact` with `path: dl`, the file was in `/tmp` of the host after the run, and the container did not see it. So such a link could also overwrite files of the host (not tried).

pt1 of this round (paths like `~` and `/tmp/x` in the `path:` input) has the same root, but a fix that maps the input does not cover this: here the input is a relative path in the workspace.

**Likely cause:** `internal/shims/artifact_shims.go` (`collect` and the walk, `os.Stat` follows the link on the host) and the extraction in `internal/shims/artifacts.go`. In a job container, a link target must go through the mounts (`HostPath`); a target outside every mount is a file of the container (`docker cp`), or an error that says so, never a file of the host.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest, on a Linux host with docker
python3 harness/linux_host.py all pw-min-ctrlink   # pushes fx/pw-min-ctrlink, runs lci, compares
# or by hand
git clone -q -b fx/pw-min-ctrlink https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pw-min-ctrlink
lci run --json --isolate --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29. 5b2d0a9 does the same, so this is not "main only".

## pw5: (low) The warnings `No files were found with the provided path` of upload-artifact and `Cache save failed.` of cache/save are not in `result.annotations`; on GitHub they are warning annotations

Minimal workflow (fixture `pw-min-warnann`):

```yaml
name: min-warnann
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/upload-artifact@v4        # if-no-files-found: warn is the default
        with: { name: junit, path: reports/ }
      - uses: actions/cache/save@v4
        with: { path: .no-such-dir, key: 'none-${{ github.run_id }}' }
      - run: echo "::warning::from a run step"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51272889503, green with three warning annotations: `No files were found with the provided path: reports/. No artifacts will be uploaded.`, `Cache save failed.` and `from a run step`.

**Actual (lci):** `result.annotations` has only `from a run step`. For upload-artifact the text is a `##[warning]` line in the step log only. For cache/save the log says `cache: not saved: key ... exists, or no files match path`: no warning at all, and the text does not say which of the two it is.

ADR 0039 says that each warning which the action itself gives is a warning annotation (#99), and lci does this for other actions. A test report that is not written (a wrong path, or a test runner that crashed early) is visible on GitHub's run page by this annotation; the `--json` user of lci sees nothing. With `if-no-files-found: error` the error is an annotation in lci too.

**Likely cause:** `internal/shims/artifact_shims.go`, case `"warn"`: `res.Warning = msg` (the field for lci's own text) in place of `res.Warnings`. `internal/shims/cache.go`: the save without files only logs.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest, on a Linux host with docker
python3 harness/linux_host.py all pw-min-warnann   # pushes fx/pw-min-warnann, runs lci, compares
# or by hand
git clone -q -b fx/pw-min-warnann https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pw-min-warnann
lci run --json --isolate --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), docker 29. 5b2d0a9 does the same, so this is not "main only".

## Comment candidate (for pt1, when it is filed)

A cache with `~` that a host job saves and a container job restores (fixture `pw-min-ctrcachehome`, image `mariadb:11`, which has zstd and GNU tar): GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51272620705 says `cache-hit=true`, but the files are in `/.pwdeps`, not in `~/.pwdeps`: the archive has paths relative to the workspace (`../../../.pwdeps`), and the depth of `/home/runner/work/r/r` and `/__w/r/r` differs. lci also says `true`; the files are in the home of the host user, so `~` in the container is empty in both, for another reason. A fix that maps `~` to `/github/home` makes this case a false green; only container-to-container caches of `~` work on GitHub.

## Same bug as another child

- pw1 is pv1 (`pv-min-container`), so it is not in issues-pw.json. New here, to add to that issue: with artifact jobs already the second container job of the FIRST run fails (GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51269005816, fixture `pw-min-ctrslot`), and the text of docker that lci drops.
- `container.env` / mapping expressions (pt4), root-owned files as a normal user (pt2), empty `container.env` values (pu20), paths outside the mounts (pt1), `--user` (pt10), `/__w/<clone>` (pt13): all seen again in the projects below, not reported here. For pt2 see `pw-min-ctrroot` (GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51271780469, green).
- pu20 as a false green: `pw-erl`, `ERLFLAGS: ''` in `container.env` and `sh -eu`: GitHub fails "parameter not set" (exit 2), lci passes.

## Fixtures

lci with `--isolate` and `LCI_SLOTS=0` (else pw1 hides everything), root user.

| fixture | project | linux |
|---|---|---|
| pw-ex | Elixir: mix format, warnings, 3 partitions, own JUnit formatter, escript in an Erlang image | pw2, pt1; else match |
| pw-erl | Erlang: reusable workflow, matcher for erlc, eunit surefire, escript, cache | pw2, pu20, matcher file dropped on GitHub without `.git` (known, ph) |
| pw-nim | Nim: matrix with exclude/include, `sh -eo pipefail`, JUnit in a named volume, static binary used on the host | match, except `sh -o pipefail` on the host (dash of the test host is older: environment) |
| pw-r | R: `shell: Rscript {0}`, R CMD build and check, locale and time zone matrix from job outputs | pw3 (sparse-checkout) |
| pw-bb | Babashka: `shell: bb {0}` in a composite action, order-dependent test, uberjar read by a host job | pt10 only |
| pw-pl | Prolog: reusable workflow called twice, stand-alone binary run in another image | pt4 in the first form; second form match |
| pw-hx | Haxe: matrix of objects from a container job, JS and Python output run on the host | match |
| pw-zig | Zig from PyPI: Debug/ReleaseFast, overflow panic, cross builds run in Alpine | match |
| pw-deno | Deno and solc from npm: coverage, JUnit, YAML anchors, ABI as job output | match |
| pw-rkt | Racket and Free Pascal: composite report action with both images and the host | match |
| pw-min-ctrslot, pw-min-ctrcache, pw-min-nogit, pw-min-ctrlink, pw-min-warnann | minimal | pw1 to pw5 |
| pw-min-ctrroot, pw-min-ctrcachehome | minimal | match as root (see above) |

What matched in all projects: failing steps and exit codes (1, 2, 3, 7, 64, 126, 127), a failure swallowed by a pipe in `sh -e` and `bash -e`, `continue-on-error`, outputs and multi-line outputs, needs results, artifact file lists, modes after download (0644), checksums of artifacts between jobs, matrix from outputs, TZ and locale tests, fail-fast in `pw-zig`.

Also run: `--isolate=false` for pw-ex, pw-nim, pw-bb, pw-hx and pw-deno. Differences: the shared workspace (documented), `checkout` with `path:` (documented). `pw-deno` and `pw-zig` twice with slots: same result as GitHub (in `pw-zig` one leg is cancelled earlier by fail-fast, because lci runs the legs one after the other).

## Runs as a normal user (uid 1001, docker group)

pw-ex, pw-erl, pw-nim, pw-bb and pw-min-ctrroot. All runs of 07:01 to 07:04 UTC were made while `/etc` was unreadable for normal users; all were repeated after 07:05 with new clones, with the same differences (one difference of the old build, "invalid object name 'warning'" at checkout, was from `/etc` and is gone). No finding rests on a run of that window: pw1 to pw5 come from runs as root. pw-r does not run there: its branch filter needs `fx/**`.

## Not verified, environment

- `docker exec` gives umask 0000 on this host also without lci (GitHub: 0022), so files made in containers are 0666/0777. File modes made by container steps were not compared.
- `nimpretty` is not in the slim image (exit 127 on both). ghcr.io images could not be pulled (blob host refused by the proxy), so no Gleam and no Nushell. Dart, Julia, Crystal and Swift were not tried (time and size).
- Job summaries were written but GitHub has no API to read them; not compared.
- No fixture has `pwsh`: the image has none here.

## Filing (orchestrator)
- pw2-pw5 are #1039-#1042, comments on #1028 (pw1) and #990.
