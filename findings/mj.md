# MJ: unusual names and content in a repository, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. The generators of the fixtures are in `findings/mj_gen/` (`python3 findings/mj_gen/genN.py`, started in that folder, writes `fixtures/mj-*`). Fixtures with file names that a Windows checkout cannot hold are not in `fixtures/`; the generator or the branch `fx/<name>` has them.

## 1. (Linux) Job container: a `working-directory` with a blank, a local JavaScript action in a folder with a blank, or `main: 'main file.js'` fails on GitHub; lci runs them (false green)

- Key mj1. OS: linux.
- Duplicate check: none found; nearest #1005 (builtins as shell) and #1007 (Dockerfile folder).

Minimal workflow (fixture `mj-min-ctrblank`; the job `host` has the same steps without `container:`):

```yaml
on: push
jobs:
  container:
    runs-on: ubuntu-latest
    container: debian:12-slim
    steps:
      - uses: actions/checkout@v4
      - id: wd
        continue-on-error: true
        working-directory: my app
        run: sh test.sh
      - id: dir                          # .github/actions/my act/action.yml: using: node20, main: index.js
        continue-on-error: true
        uses: ./.github/actions/my act
      - id: main                         # .github/actions/act/action.yml: using: node20, main: 'main file.js'
        continue-on-error: true
        uses: ./.github/actions/act
      - run: echo "DIFF::outcome=${{ steps.wd.outcome }} ${{ steps.dir.outcome }} ${{ steps.main.outcome }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51484171872: in the container job `DIFF::outcome=failure failure failure`, in the job `host` `success success success`. The runner puts the paths into the `docker exec` command line without quotes:

- `wd`: `Error response from daemon: No such container: app` (exit 1)
- `dir`: `Error: Cannot find module '/__w/lci-difftest/lci-difftest/.github/actions/my'`
- `main`: `Error: Cannot find module '/__w/lci-difftest/lci-difftest/.github/actions/act/main'`

**Actual (lci):** `success success success` in both jobs. A project with a folder `my app` that adds `container:` to a job is green in lci and red on GitHub.

More cases of the same kind:

- https://github.com/sankalphs/lci-difftest/actions/runs/51483741724 (`mj-ctr`): also a tab or a `"` in the working directory, and a `run` step of a composite action with such a `working-directory`. Not affected, in both tools: the host job, the `volumes:` and `env:` of the container with blanks, the arguments of `docker://` steps.
- https://github.com/sankalphs/lci-difftest/actions/runs/51485730028 (`mj-ctr3`, job `dq`): a `GITHUB_PATH` entry with a `"` makes every later step of a container job fail (`'docker exec' requires at least 2 arguments`); lci runs them. Entries with blanks, `$`, `'`, `;`, a backslash or backquotes work in both.

**Likely cause:** `internal/executor/docker.go`: the step is started with an argument list (`exec -w <dir>`, the script path as one argument), so blanks are kept. Idea: fail (or warn) when the directory or the script path of a step in a job container has a blank, a tab or a `"`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mj-min-ctrblank   # pushes fx/mj-min-ctrblank, runs lci, compares
# or by hand
git clone -q -b fx/mj-min-ctrblank https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-ctrblank
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. (low) actions/cache: a path that starts with `-`, or a file name with a backslash escape (`a\tb.txt`) or a newline, cannot be saved on GitHub (tar fails, warning, next restore misses); lci saves it and hits

- Key mj2. OS: linux.
- Duplicate check: none found; nearest #1039 (tar and zstd in containers).

Minimal workflow (fixture `mj-min-cachetar`, shortened):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p ./-cache d1 d2 d3
          echo x > ./-cache/x.txt; echo x > 'd1/a\tb.txt'; echo x > "d2/$(printf 'a\nb.txt')"; echo x > d3/ab.txt
      - uses: actions/cache/save@v4
        with: {path: '-cache', key: 'dash-${{ github.run_id }}'}
      # ... the same for d1/* (backslash), d2/* (newline), d3/* (control), then actions/cache/restore@v4 with the same keys
      - run: echo 'DIFF::dash=${{ steps.dash.outputs.cache-hit }}'   # ...
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51484179002: `dash`, `backslash` and `newline` are empty (no hit), `control` is `true`. The save steps are green with a warning, `Failed to save: "/usr/bin/tar" failed with error: The process '/usr/bin/tar' failed with exit code 2`:

- `-cache`: `manifest.txt:1: unrecognized option`
- `a\tb.txt` (a backslash and a `t`): `d1/a\tb.txt: Cannot stat: No such file or directory`
- newline: `d2/a: Cannot stat`, `b.txt: Cannot stat`

The action writes the paths into `manifest.txt` and starts `tar --files-from manifest.txt`; GNU tar reads a line that starts with `-` as an option, unquotes backslash escapes and splits at a newline.

**Actual (lci):** all four are `true`, no warning. The cache never works on GitHub, and lci does not show it. With a guard such as `if: steps.x.outputs.cache-hit == 'true'` or `fail-on-cache-miss: true` the result of the job differs.

Measured with 28 forms in https://github.com/sankalphs/lci-difftest/actions/runs/51482701472 (`mj-cachetar`). Only names that are in the manifest count: with `path: d1` (the folder) the files in it are archived in both tools.

**Likely cause:** `internal/shims/cache.go` and `internal/shims/cache_archive.go` (`writeArchive`) write the archive in Go from the list of paths. Idea: refuse to save, with GitHub's warning, when a manifest line starts with `-`, has a newline, or has a backslash sequence that tar unquotes.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mj-min-cachetar   # pushes fx/mj-min-cachetar, runs lci, compares
# or by hand
git clone -q -b fx/mj-min-cachetar https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-cachetar
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. (low, Linux) Artifacts: a file name with a backslash comes back as a folder (`ns\Class.html` -> `ns/Class.html`), and control characters come back as other characters, on GitHub; lci keeps the names

- Key mj3. OS: linux.
- Duplicate check: none found; #267 is about artifact names, #807 about names that are not Unicode.

Minimal workflow (fixture `mj-min-artnames`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir out
          echo x > 'out/ns\Class.html'
          echo x > "out/$(printf 'a\tb.txt')"
          echo x > "out/$(printf 'c\033d.txt')"
          echo x > "out/$(printf 'e\177f.txt')"
          echo x > out/plain.txt
      - uses: actions/upload-artifact@v4
        with: {name: names, path: out}
      - uses: actions/download-artifact@v4
        with: {name: names, path: back}
      - run: find back -type f | cat -v
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51484185845: `back/ns/Class.html`, `back/a<U+25CB>b.txt` (tab), `back/c<U+2190>d.txt` (ESC), `back/e<U+2302>f.txt` (DEL), `back/plain.txt`. The same with download-artifact v4, v5, v6, v7 and v8. The upload step has no warning.

**Actual (lci):** `back/ns\Class.html`, `back/a<tab>b.txt`, `back/c<ESC>d.txt`, `back/e<DEL>f.txt`. A later step that reads `back/ns/Class.html` fails in lci and passes on GitHub, one that reads `back/ns\Class.html` the other way round. The backslash case occurs with reports that are named after PHP or .NET classes.

In https://github.com/sankalphs/lci-difftest/actions/runs/51482106768 (`mj-names`, 50 names) the other names that upload-artifact accepts come back unchanged in both tools, except a name of one U+202A, which GitHub loses.

**Likely cause:** probably the zip entries of ASCII names have no UTF-8 flag, so the unzip library of download-artifact reads them as CP437 (0x09 is U+25CB, 0x1B is U+2190, 0x7F is U+2302) and turns `\` into `/` (not checked in its source). `internal/shims/artifact_shims.go` (`storeArtifact`, `downloadArtifact`) keeps the name.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mj-min-artnames   # pushes fx/mj-min-artnames, runs lci, compares
# or by hand
git clone -q -b fx/mj-min-artnames https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-artnames
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 4. (low, Linux) A workflow file whose name has a control character, a newline or U+2028 is a startup failure on GitHub; lci runs it green

- Key mj4. OS: linux.
- Duplicate check: none found.

Fixture `mj-min-wfctl`: seven copies of one workflow in `.github/workflows/`, with other names:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps: [{run: 'echo DIFF::ran=1'}]
```

| file name | GitHub | lci |
|---|---|---|
| `plain.yml` | success (https://github.com/sankalphs/lci-difftest/actions/runs/51484191622) | success |
| `tab<U+0009>b.yml` | startup_failure (https://github.com/sankalphs/lci-difftest/actions/runs/51484191502) | success |
| `nl<U+000A>b.yml` | startup_failure (https://github.com/sankalphs/lci-difftest/actions/runs/51484191430) | success |
| `esc<U+001B>b.yml` | startup_failure (https://github.com/sankalphs/lci-difftest/actions/runs/51484191454) | success |
| `del<U+007F>b.yml` | startup_failure (https://github.com/sankalphs/lci-difftest/actions/runs/51484191494) | success |
| `nel<U+0085>b.yml` | startup_failure (https://github.com/sankalphs/lci-difftest/actions/runs/51484191530) | success |
| `ls<U+2028>b.yml` | startup_failure (https://github.com/sankalphs/lci-difftest/actions/runs/51484191500) | success |

**Expected (GitHub):** the run has no jobs and the conclusion `startup_failure`.

**Actual (lci):** exit 0, `ok: true`, all jobs run.

The other odd names that were tried behave the same in both tools (`mj-wf`): blanks, quotes, `$(x)`, `;`, `%20`, `<x>`, a backslash, `é`, an emoji, a leading `-`; files that end in `.YML` or `.Yaml` are ignored by both.

**Likely cause:** `internal/runner` / `internal/workflow` take each `*.yml` and `*.yaml` name as it is. Idea: report such a name as an invalid workflow file.

The files are not in `fixtures/` (a Windows checkout cannot hold the names); `findings/mj_gen/gen11.py` writes them, the branch `fx/mj-min-wfctl` has them.

**Repro**

```sh
git clone -q -b fx/mj-min-wfctl https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-wfctl
lci run --json --os-policy strict --no-cache      # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 5. (low) actions/cache: a cache key with a newline: the action prints the key, so GitHub runs a workflow command in it (`::error::` gives annotations, `::set-env` fails the step); lci does nothing

- Key mj5. OS: linux.
- Duplicate check: none found for actions/cache; #617 (closed) is the same thing for psf/black.

Minimal workflow (fixture `mj-min-cachecmd`, shortened):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    env:
      TITLE: |-
        line 1
        ::error title=from-key::DIFF marker from the key
    steps:
      - run: mkdir c && echo x > c/x
      - uses: actions/cache/restore@v4
        with: {path: c, key: "miss-${{ github.run_id }}-${{ env.TITLE }}"}
      # ... save and restore with such a key
      - id: seterr
        continue-on-error: true
        env: {T: "x\n::set-env name=Q::1"}
        uses: actions/cache/restore@v4
        with: {path: c, key: "m2-${{ github.run_id }}-${{ env.T }}"}
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51484198257: the annotation `DIFF marker from the key` once for each line in which the action prints the key, and `steps.seterr.outcome` is `failure`: ``Unable to process command '::set-env name=Q::1' successfully.`` The key itself is accepted: save and restore work.

**Actual (lci):** no annotation, and `steps.seterr.outcome` is `success`.

Such a key comes from a multi-line value, for example a commit message or a list of versions in the key. #617 fixed the same thing for the psf/black shim.

**Likely cause:** `internal/shims/cache.go`: the log lines of the shim are not read for workflow commands.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mj-min-cachecmd   # pushes fx/mj-min-cachecmd, runs lci, compares
# or by hand
git clone -q -b fx/mj-min-cachecmd https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-cachecmd
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 6. (Linux) `hashFiles` fails on GitHub when the search meets a file whose name is not valid UTF-8, also one that the pattern does not match (`**/ok.txt`); lci returns a hash (false green)

- Key mj6. OS: linux.
- Duplicate check: none found for hashFiles and actions/cache; #807 (closed) is upload-artifact.

Minimal workflow (fixture `mj-min-hashname`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p data lock; echo 1 > lock/ok.txt
          echo 2 > "$(printf 'data/caf\351.txt')"        # a Latin-1 name, as from an old archive
      - run: echo "DIFF::narrow=${{ hashFiles('lock/*.txt') }}"
      - run: echo "DIFF::all=${{ hashFiles('**/ok.txt') }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51486618502: `narrow` has a hash; the last step fails: `The template is not valid. .github/workflows/ci.yml (Line: 11, Col: 14): hashFiles('**/ok.txt') failed. Fail to hash files under directory '/home/runner/work/lci-difftest/lci-difftest'`. The job is red.

**Actual (lci):** both steps pass with a hash; the job is green. Test data with a Latin-1 or Shift-JIS name (made by a step, or tracked in git) and a common `hashFiles('**/package-lock.json')` are enough.

More cases, https://github.com/sankalphs/lci-difftest/actions/runs/51486286916 (`mj-nonutf`): `hashFiles('a/*')`, `hashFiles('b/**/*.txt')` and a folder name that is not UTF-8 (`hashFiles('c/**')`) fail too; `hashFiles('e/**')` beside such a file works.

The same names in actions/cache, https://github.com/sankalphs/lci-difftest/actions/runs/51486618482 (`cache.yml` of the fixture): `path: "a/*.txt"` saves `a/ok.txt` only, with no warning, and the restore gives 1 file; lci saves and restores 2. With `path: a` (the folder) both files are saved in both tools.

**Likely cause:** `internal/expr/hashfiles.go` and `internal/shims/cache.go` use the raw bytes of the name. On GitHub (likely, not checked in the source) Node.js reads the name with U+FFFD, and the `lstat` of that path fails with ENOENT. #807 is the same thing for upload-artifact.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mj-min-hashname   # pushes fx/mj-min-hashname, runs lci, compares
# or by hand
git clone -q -b fx/mj-min-hashname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-hashname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## 7. (low, Linux) Job container: a custom `shell:` with an absolute path that is only in the image (`/bin/ash -e {0}` in Alpine) fails on GitHub; lci runs it (false green)

- Key mj7. OS: linux.
- Duplicate check: none found; #1005 is about builtins, #331 about relative paths.

Minimal workflow (fixture `mj-min-ctrshell`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - {id: abs_ctr,  continue-on-error: true, shell: '/bin/ash -e {0}', run: echo tested}
      - {id: abs_both, continue-on-error: true, shell: '/bin/sh -e {0}',  run: echo tested}
      - {id: name,     continue-on-error: true, shell: 'ash -e {0}',      run: echo tested}
      # also: 'busybox sh -e {0}', '/bin/busybox sh -e {0}', '/bin/nope {0}'
      - run: echo 'DIFF::abs_ctr=${{ steps.abs_ctr.outcome }}'   # ...
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51485908560: `abs_ctr` is `failure`, with the message `Second path fragment must not be a drive or UNC name. (Parameter 'expression')`. `/bin/nope` fails with the same message. `/bin/sh` and `/bin/busybox` pass, and so do `ash` and `busybox` without a path.

**Actual (lci):** `abs_ctr` is `success`; the other five match.

It seems that the runner looks for an absolute path on the host machine first: `/bin/sh` and `/bin/busybox` pass, `/bin/ash` does not. https://github.com/sankalphs/lci-difftest/actions/runs/51485730028 (`mj-ctr3`) has 11 forms of a script `/tmp/s1` that a step made in the container: all fail on GitHub and pass in lci; the same script in a host job passes in both.

**Likely cause:** `internal/executor/docker.go:lookPath` looks in the container only. Idea: fail when the program of a custom shell is an absolute path that the host does not have. Which files the GitHub image has is not known to lci, so a warning may be the better choice.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mj-min-ctrshell   # pushes fx/mj-min-ctrshell, runs lci, compares
# or by hand
git clone -q -b fx/mj-min-ctrshell https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mj-min-ctrshell
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Comment candidates

- `mj_c909.md` (#909, open): six more forms of a script name that `task_cache` does not key, among them the loop over `ci/g*.sh`.
- `mj_c955.md` (#955, open): `hashFiles` with a name of more than 255 bytes fails on GitHub.
- `mj_c270.md` (#270, closed): `+(a|b)*` in the `pattern:` of download-artifact v4.
- `mj_c744.md` (#744, closed): the `lci logs` hint for a workflow file that starts with `-`; `lci run --job` with a comma or a backslash.

Too small for a comment:

- A no-break space at the start or end of a literal step name: GitHub trims it, lci keeps it (near #204). https://github.com/sankalphs/lci-difftest/actions/runs/51483314313
- U+FEFF at the start of a line of an action input: the action's `trim()` removes it, lci keeps it. https://github.com/sankalphs/lci-difftest/actions/runs/51483405156
- Docker action in a folder with a `"` in its name: `docker build` fails on GitHub, lci runs it. https://github.com/sankalphs/lci-difftest/actions/runs/51483412535
- A workflow file name of more than about 85 characters that lci writes as `%XX` in its log folder (`:`, `"`, `*`, `%`): the first step fails with "file name too long". No GitHub run made.

## Fixtures and what matched

| fixture | GitHub run | content | result |
|---|---|---|---|
| `mj-wf` | https://github.com/sankalphs/lci-difftest/actions/runs/51482087298 and others | 34 workflow file names | only control characters differ (mj4) |
| `mj-act`, `mj-act2` | https://github.com/sankalphs/lci-difftest/actions/runs/51482575368 | local actions and called workflows in folders with odd names | match |
| `mj-names` | https://github.com/sankalphs/lci-difftest/actions/runs/51482106768 | 50 file names in upload-artifact, hashFiles, cache | mj2, mj3; the refusals of upload-artifact match (other text, #765) |
| `mj-lit` | https://github.com/sankalphs/lci-difftest/actions/runs/51483308234 | the same names as literals in `path:`, `working-directory:`, `hashFiles` | match, but for mj2 and mj3 |
| `mj-text` | https://github.com/sankalphs/lci-difftest/actions/runs/51482112484 | 60 strings through matrix, env, `run:`, outputs, GITHUB_ENV, summary, inputs, artifact name, cache key | mj5, `mj_c955.md`; the rest matches |
| `mj-call` | https://github.com/sankalphs/lci-difftest/actions/runs/51483314321, https://github.com/sankalphs/lci-difftest/actions/runs/51483314465, https://github.com/sankalphs/lci-difftest/actions/runs/51483314313 | the strings through a called workflow; job and step names | match |
| `mj-tree2`, `mj-tree2-iso` | https://github.com/sankalphs/lci-difftest/actions/runs/51482873566, https://github.com/sankalphs/lci-difftest/actions/runs/51482878754 | tracked odd names, modes, 18 symlinks, CRLF, export-ignore, encodings, .gitignore; default and `--isolate` | match |
| `mj-c1...`, `mj-c2...` | https://github.com/sankalphs/lci-difftest/actions/runs/51482858934, https://github.com/sankalphs/lci-difftest/actions/runs/51482865931 | two branch names with shell and command text | match |
| `mj-sparse` | https://github.com/sankalphs/lci-difftest/actions/runs/51483405156 | sparse checkout with odd patterns, `--isolate` | match, but for U+FEFF |
| `mj-dock`, `mj-ctr`, `mj-ctr2`, `mj-ctr3` | https://github.com/sankalphs/lci-difftest/actions/runs/51483412535, https://github.com/sankalphs/lci-difftest/actions/runs/51483741724, https://github.com/sankalphs/lci-difftest/actions/runs/51485556247, https://github.com/sankalphs/lci-difftest/actions/runs/51485730028 | container jobs, docker actions, `docker://`, options, GITHUB_PATH, custom shells | mj1, mj7, known #1007 and #1026 |
| `mj-ctrup` | https://github.com/sankalphs/lci-difftest/actions/runs/51487473268 | hashFiles, artifact and cache of ten odd folders, host and container | match |
| `mj-long` | https://github.com/sankalphs/lci-difftest/actions/runs/51484450348 | names of 255 bytes, a key of 512, a step name of 3000 characters | match |
| `mj-match` | https://github.com/sankalphs/lci-difftest/actions/runs/51484828191 | file names in problem matchers and `::notice file=` | match (GitHub's web text shows ESC and NEL as `^[`, `^E`) |
| `mj-setup` | https://github.com/sankalphs/lci-difftest/actions/runs/51484833398 | setup-python, setup-node, setup-go and the black shim with version and lock files in odd folders, `pip-install` quoting | match |
| `mj-artpat2` | https://github.com/sankalphs/lci-difftest/actions/runs/51487466474 | 28 artifact names, 44 patterns | one pattern (`mj_c270.md`) |
| `mj-nonutf` | https://github.com/sankalphs/lci-difftest/actions/runs/51486286916 | names that are not UTF-8 | mj6 |

`mj-artpat` (fail-fast cancelled the uploads), `mj-ctrchk` (checkout `path:`, a known gap), `mj-min-hashbytes`, `mj-tree`, `mj-tree-iso` are first tries; use the later ones.

Checks with lci alone, no difference found (GitHub was not asked):

- `isofuzz.py`: 28 seeds, 12 to 15 random edits each with odd names; the `--isolate` tree is the same as the working tree. Also names of 255 bytes and names that are not UTF-8.
- `hostp.py`: 27 names for the repository folder, default and `--isolate`. A folder name that ends in a blank fails with `--isolate` (the fetch of the checkout); a folder name with `*` fails in upload-artifact, by its rule for names.
- `watch.py`: `lci watch` sees 17 odd names and leaves out 9 ignored ones.
- `cm.py`: 22 commit messages and 8 author names in `github.event`; the text output of `run`, `list`, `plan`, `status`, `trace` and `logs` had no raw escape character.
- `hints.py`: the printed hints were run; only a file name that starts with `-` fails.

## Not verified

- Commit titles, bodies and author names on GitHub: the harness writes them itself. This includes a message or author that is not UTF-8.
- `paths:` filters with odd file names (each fixture is one root commit).
- Unreadable files as a normal user (the host runs as root).
- LFS and a submodule without a URL (covered by older waves; the LFS file could not be pushed without its object).
- The causes named "likely" or "probably" in mj2, mj3, mj6 and mj7 were not checked in the source of the actions or the runner.
- With `--isolate`, mj1 to mj7 were run with lci main only (same result as the default mode), not with 5b2d0a9.

## Filing (orchestrator)
- #1275-#1281 (mj1 #1275, mj2 #1276, mj3 #1277, mj4 #1278, mj5 #1279, mj6 #1280, mj7 #1281). Comments #270 (closed), #744 (closed), #909, #955. Minimal fixtures repeated on e0abca6 and 5b2d0a9. The long name of #955 and the hint of #744 were not repeated.
