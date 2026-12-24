import json,os
R='https://github.com/sankalphs/lci-difftest/actions/runs/'
def tail(fx,extra='',flags=''):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json --os-policy strict --no-cache
{extra}```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".
'''
I=[]
def add(key,fx,title,body): I.append(dict(key=key,fx=fx,title=title,body=body,label='bug'))
add('mj1','mj-min-ctrblank','(Linux) Job container: a `working-directory` with a blank, a local JavaScript action in a folder with a blank, or `main: \'main file.js\'` fails on GitHub; lci runs them (false green)',
f'''Minimal workflow (fixture `mj-min-ctrblank`; the job `host` has the same steps without `container:`):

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
      - run: echo "DIFF::outcome=${{{{ steps.wd.outcome }}}} ${{{{ steps.dir.outcome }}}} ${{{{ steps.main.outcome }}}}"
```

**Expected (GitHub):** {R}51484171872: in the container job `DIFF::outcome=failure failure failure`, in the job `host` `success success success`. The runner puts the paths into the `docker exec` command line without quotes:

- `wd`: `Error response from daemon: No such container: app` (exit 1)
- `dir`: `Error: Cannot find module '/__w/lci-difftest/lci-difftest/.github/actions/my'`
- `main`: `Error: Cannot find module '/__w/lci-difftest/lci-difftest/.github/actions/act/main'`

**Actual (lci):** `success success success` in both jobs. A project with a folder `my app` that adds `container:` to a job is green in lci and red on GitHub.

More cases of the same kind:

- {R}51483741724 (`mj-ctr`): also a tab or a `"` in the working directory, and a `run` step of a composite action with such a `working-directory`. Not affected, in both tools: the host job, the `volumes:` and `env:` of the container with blanks, the arguments of `docker://` steps.
- {R}51485730028 (`mj-ctr3`, job `dq`): a `GITHUB_PATH` entry with a `"` makes every later step of a container job fail (`'docker exec' requires at least 2 arguments`); lci runs them. Entries with blanks, `$`, `'`, `;`, a backslash or backquotes work in both.

**Likely cause:** `internal/executor/docker.go`: the step is started with an argument list (`exec -w <dir>`, the script path as one argument), so blanks are kept. Idea: fail (or warn) when the directory or the script path of a step in a job container has a blank, a tab or a `"`.

'''+tail('mj-min-ctrblank'))
add('mj2','mj-min-cachetar','(low) actions/cache: a path that starts with `-`, or a file name with a backslash escape (`a\\tb.txt`) or a newline, cannot be saved on GitHub (tar fails, warning, next restore misses); lci saves it and hits',
f'''Minimal workflow (fixture `mj-min-cachetar`, shortened):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p ./-cache d1 d2 d3
          echo x > ./-cache/x.txt; echo x > 'd1/a\\tb.txt'; echo x > "d2/$(printf 'a\\nb.txt')"; echo x > d3/ab.txt
      - uses: actions/cache/save@v4
        with: {{path: '-cache', key: 'dash-${{{{ github.run_id }}}}'}}
      # ... the same for d1/* (backslash), d2/* (newline), d3/* (control), then actions/cache/restore@v4 with the same keys
      - run: echo 'DIFF::dash=${{{{ steps.dash.outputs.cache-hit }}}}'   # ...
```

**Expected (GitHub):** {R}51484179002: `dash`, `backslash` and `newline` are empty (no hit), `control` is `true`. The save steps are green with a warning, `Failed to save: "/usr/bin/tar" failed with error: The process '/usr/bin/tar' failed with exit code 2`:

- `-cache`: `manifest.txt:1: unrecognized option`
- `a\\tb.txt` (a backslash and a `t`): `d1/a\\tb.txt: Cannot stat: No such file or directory`
- newline: `d2/a: Cannot stat`, `b.txt: Cannot stat`

The action writes the paths into `manifest.txt` and starts `tar --files-from manifest.txt`; GNU tar reads a line that starts with `-` as an option, unquotes backslash escapes and splits at a newline.

**Actual (lci):** all four are `true`, no warning. The cache never works on GitHub, and lci does not show it. With a guard such as `if: steps.x.outputs.cache-hit == 'true'` or `fail-on-cache-miss: true` the result of the job differs.

Measured with 28 forms in {R}51482701472 (`mj-cachetar`). Only names that are in the manifest count: with `path: d1` (the folder) the files in it are archived in both tools.

**Likely cause:** `internal/shims/cache.go` and `internal/shims/cache_archive.go` (`writeArchive`) write the archive in Go from the list of paths. Idea: refuse to save, with GitHub's warning, when a manifest line starts with `-`, has a newline, or has a backslash sequence that tar unquotes.

'''+tail('mj-min-cachetar'))
add('mj3','mj-min-artnames','(low, Linux) Artifacts: a file name with a backslash comes back as a folder (`ns\\Class.html` -> `ns/Class.html`), and control characters come back as other characters, on GitHub; lci keeps the names',
f'''Minimal workflow (fixture `mj-min-artnames`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir out
          echo x > 'out/ns\\Class.html'
          echo x > "out/$(printf 'a\\tb.txt')"
          echo x > "out/$(printf 'c\\033d.txt')"
          echo x > "out/$(printf 'e\\177f.txt')"
          echo x > out/plain.txt
      - uses: actions/upload-artifact@v4
        with: {{name: names, path: out}}
      - uses: actions/download-artifact@v4
        with: {{name: names, path: back}}
      - run: find back -type f | cat -v
```

**Expected (GitHub):** {R}51484185845: `back/ns/Class.html`, `back/a<U+25CB>b.txt` (tab), `back/c<U+2190>d.txt` (ESC), `back/e<U+2302>f.txt` (DEL), `back/plain.txt`. The same with download-artifact v4, v5, v6, v7 and v8. The upload step has no warning.

**Actual (lci):** `back/ns\\Class.html`, `back/a<tab>b.txt`, `back/c<ESC>d.txt`, `back/e<DEL>f.txt`. A later step that reads `back/ns/Class.html` fails in lci and passes on GitHub, one that reads `back/ns\\Class.html` the other way round. The backslash case occurs with reports that are named after PHP or .NET classes.

In {R}51482106768 (`mj-names`, 50 names) the other names that upload-artifact accepts come back unchanged in both tools, except a name of one U+202A, which GitHub loses.

**Likely cause:** probably the zip entries of ASCII names have no UTF-8 flag, so the unzip library of download-artifact reads them as CP437 (0x09 is U+25CB, 0x1B is U+2190, 0x7F is U+2302) and turns `\\` into `/` (not checked in its source). `internal/shims/artifact_shims.go` (`storeArtifact`, `downloadArtifact`) keeps the name.

'''+tail('mj-min-artnames'))
add('mj4','mj-min-wfctl','(low, Linux) A workflow file whose name has a control character, a newline or U+2028 is a startup failure on GitHub; lci runs it green',
f'''Fixture `mj-min-wfctl`: seven copies of one workflow in `.github/workflows/`, with other names:

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps: [{{run: 'echo DIFF::ran=1'}}]
```

| file name | GitHub | lci |
|---|---|---|
| `plain.yml` | success ({R}51484191622) | success |
| `tab<U+0009>b.yml` | startup_failure ({R}51484191502) | success |
| `nl<U+000A>b.yml` | startup_failure ({R}51484191430) | success |
| `esc<U+001B>b.yml` | startup_failure ({R}51484191454) | success |
| `del<U+007F>b.yml` | startup_failure ({R}51484191494) | success |
| `nel<U+0085>b.yml` | startup_failure ({R}51484191530) | success |
| `ls<U+2028>b.yml` | startup_failure ({R}51484191500) | success |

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
''')
add('mj5','mj-min-cachecmd','(low) actions/cache: a cache key with a newline: the action prints the key, so GitHub runs a workflow command in it (`::error::` gives annotations, `::set-env` fails the step); lci does nothing',
f'''Minimal workflow (fixture `mj-min-cachecmd`, shortened):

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
        with: {{path: c, key: "miss-${{{{ github.run_id }}}}-${{{{ env.TITLE }}}}"}}
      # ... save and restore with such a key
      - id: seterr
        continue-on-error: true
        env: {{T: "x\\n::set-env name=Q::1"}}
        uses: actions/cache/restore@v4
        with: {{path: c, key: "m2-${{{{ github.run_id }}}}-${{{{ env.T }}}}"}}
```

**Expected (GitHub):** {R}51484198257: the annotation `DIFF marker from the key` once for each line in which the action prints the key, and `steps.seterr.outcome` is `failure`: ``Unable to process command '::set-env name=Q::1' successfully.`` The key itself is accepted: save and restore work.

**Actual (lci):** no annotation, and `steps.seterr.outcome` is `success`.

Such a key comes from a multi-line value, for example a commit message or a list of versions in the key. #617 fixed the same thing for the psf/black shim.

**Likely cause:** `internal/shims/cache.go`: the log lines of the shim are not read for workflow commands.

'''+tail('mj-min-cachecmd'))
add('mj6','mj-min-hashname','(Linux) `hashFiles` fails on GitHub when the search meets a file whose name is not valid UTF-8, also one that the pattern does not match (`**/ok.txt`); lci returns a hash (false green)',
f'''Minimal workflow (fixture `mj-min-hashname`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p data lock; echo 1 > lock/ok.txt
          echo 2 > "$(printf 'data/caf\\351.txt')"        # a Latin-1 name, as from an old archive
      - run: echo "DIFF::narrow=${{{{ hashFiles('lock/*.txt') }}}}"
      - run: echo "DIFF::all=${{{{ hashFiles('**/ok.txt') }}}}"
```

**Expected (GitHub):** {R}51486618502: `narrow` has a hash; the last step fails: `The template is not valid. .github/workflows/ci.yml (Line: 11, Col: 14): hashFiles('**/ok.txt') failed. Fail to hash files under directory '/home/runner/work/lci-difftest/lci-difftest'`. The job is red.

**Actual (lci):** both steps pass with a hash; the job is green. Test data with a Latin-1 or Shift-JIS name (made by a step, or tracked in git) and a common `hashFiles('**/package-lock.json')` are enough.

More cases, {R}51486286916 (`mj-nonutf`): `hashFiles('a/*')`, `hashFiles('b/**/*.txt')` and a folder name that is not UTF-8 (`hashFiles('c/**')`) fail too; `hashFiles('e/**')` beside such a file works.

The same names in actions/cache, {R}51486618482 (`cache.yml` of the fixture): `path: "a/*.txt"` saves `a/ok.txt` only, with no warning, and the restore gives 1 file; lci saves and restores 2. With `path: a` (the folder) both files are saved in both tools.

**Likely cause:** `internal/expr/hashfiles.go` and `internal/shims/cache.go` use the raw bytes of the name. On GitHub (likely, not checked in the source) Node.js reads the name with U+FFFD, and the `lstat` of that path fails with ENOENT. #807 is the same thing for upload-artifact.

'''+tail('mj-min-hashname'))
add('mj7','mj-min-ctrshell','(low, Linux) Job container: a custom `shell:` with an absolute path that is only in the image (`/bin/ash -e {0}` in Alpine) fails on GitHub; lci runs it (false green)',
f'''Minimal workflow (fixture `mj-min-ctrshell`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - {{id: abs_ctr,  continue-on-error: true, shell: '/bin/ash -e {{0}}', run: echo tested}}
      - {{id: abs_both, continue-on-error: true, shell: '/bin/sh -e {{0}}',  run: echo tested}}
      - {{id: name,     continue-on-error: true, shell: 'ash -e {{0}}',      run: echo tested}}
      # also: 'busybox sh -e {{0}}', '/bin/busybox sh -e {{0}}', '/bin/nope {{0}}'
      - run: echo 'DIFF::abs_ctr=${{{{ steps.abs_ctr.outcome }}}}'   # ...
```

**Expected (GitHub):** {R}51485908560: `abs_ctr` is `failure`, with the message `Second path fragment must not be a drive or UNC name. (Parameter 'expression')`. `/bin/nope` fails with the same message. `/bin/sh` and `/bin/busybox` pass, and so do `ash` and `busybox` without a path.

**Actual (lci):** `abs_ctr` is `success`; the other five match.

It seems that the runner looks for an absolute path on the host machine first: `/bin/sh` and `/bin/busybox` pass, `/bin/ash` does not. {R}51485730028 (`mj-ctr3`) has 11 forms of a script `/tmp/s1` that a step made in the container: all fail on GitHub and pass in lci; the same script in a host job passes in both.

**Likely cause:** `internal/executor/docker.go:lookPath` looks in the container only. Idea: fail when the program of a custom shell is an absolute path that the host does not have. Which files the GitHub image has is not known to lci, so a warning may be the better choice.

'''+tail('mj-min-ctrshell'))
json.dump(I,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','issues-mj.json'),'w'),indent=1,ensure_ascii=False)
