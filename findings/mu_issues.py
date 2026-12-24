#!/usr/bin/env python3
"""Writes findings/issues-mu.json and the comment candidates findings/mu_c<N>.md."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def wf(fx):
    return open(os.path.join(HERE, '..', 'fixtures', fx, '.github', 'workflows', 'ci.yml')).read().rstrip('\n')


def clone(fx):
    return 'git clone -q --single-branch -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s' % (fx, fx)


ISSUES = [{'key': 'mu1', 'fx': 'mu-min-outpath, mu-min-outroot', 'label': 'bug',
 'title': '--isolate: a job output with an absolute path (`echo "app=$PWD/bin/app" >> "$GITHUB_OUTPUT"`) points into the workspace of the job that wrote it: a later job runs that file without an artifact (false green), or works in the wrong folder (false red)',
 'body': '''Minimal workflow (fixture `mu-min-outpath`; `src/app.sh` prints `app 1.4.0`, `bin/` is ignored by git):

```yaml
%s
```

**Expected (GitHub):** %s51506683932: `test` fails, exit code 1. Every job has the workspace path `/home/runner/work/<repo>/<repo>`, so the output names a file in the new checkout of job `test`, and that file does not exist.

**Actual (`lci run --isolate`):** exit 0, both jobs `success`, `gaps` and `warnings` empty, also in the first run of a new clone. The workspace of job `build` is still on the disk after the job, and `test` runs the file in it. So a missing upload-artifact and download-artifact pair is not found. `lci push` isolates by default.

**The other direction is a false red** (fixture `mu-min-outroot`): job `setup` finds the project and gives its folder as an output (`project=$(dirname "$(find "$PWD" -name app.sh)")`). Job `test` checks out, builds `api/bin/app` and runs `./bin/app` with `working-directory: ${{ needs.setup.outputs.project }}`. GitHub: %s51508516644, green. lci `--isolate`: the step runs in the checkout of job `setup`, which has no `bin/app`, exit 1.

| | `mu-min-outpath`, job `test` | `mu-min-outroot`, job `test` |
|---|---|---|
| GitHub | failure | success |
| `lci run --isolate` | **success** | **failure** |
| `LCI_SLOTS=0 lci run --isolate` | failure | **failure** (the folder is gone) |
| `lci run` (shared work tree) | success (known limit of this mode) | success |

**When it happens:** a job output, or any other value that goes from job to job, holds `$PWD`, `$GITHUB_WORKSPACE` or `${{ github.workspace }}`, and at least one of the two jobs has no artifact step. When both jobs have artifact steps they share one path since ADR 0195, and lci agrees with GitHub (fixture `mu-paths`, jobs `c-test` and `c-dest`: %s51506676503). In the same fixture job `last` reads a file of job `mixed`, which has no artifact step: failure on GitHub, success in lci.

**Near #1124**, which is about paths inside files that go through `actions/cache`. A rule for jobs with cache steps would not cover this one: these workflows have no cache and no artifact. ADR 0195 lists "paths in other data that goes from job to job" as not covered; it does not say that the later job then runs the files of the earlier job.

**Likely cause:** `internal/executor/slot.go:close` leaves the finished workspace at `w/<name>` until the next leg of the same slot, and `internal/runner/leg.go:sharesPath` gives the path of the run only to jobs with artifact steps. Moving the workspace to `prev` when the leg ends would make the false green red. The false red needs the same path in both jobs. A warning when an output of a needed job holds the workspace path of that leg would name both forms.

**Repro**

```sh
%s
lci run --json --no-cache --isolate               # exit 0; GitHub fails
LCI_SLOTS=0 lci run --json --no-cache --isolate   # exit 1
cd ..
%s
lci run --json --no-cache --isolate               # exit 1; GitHub passes
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same with both fixtures, so this is not "(main only)".
''' % (wf('mu-min-outpath'), RUN, RUN, RUN, clone('mu-min-outpath'), clone('mu-min-outroot').replace(' r && cd r', ' r2 && cd r2'))}]

ISSUES.append({'key': 'mu2', 'fx': 'mu-min-goneworkspace', 'label': 'bug',
 'title': 'A step that deletes the workspace folder (`rm -rf "$GITHUB_WORKSPACE"` as a clean-up): on GitHub each later action and the post step of checkout fail ("An error occurred trying to start process"); in lci they pass (false green)',
 'body': '''Two jobs of the fixture `mu-min-goneworkspace` (`--isolate`; the default mode was not run, there the step deletes the clone of the user):

```yaml
name: mu-min-goneworkspace
on: push
jobs:
  clean:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: test -f a.txt
      - run: rm -rf "$GITHUB_WORKSPACE"      # "clean up", copied from a self-hosted runner
        if: always()
  nextuses:
    runs-on: ubuntu-latest
    steps:
      - run: rmdir "$GITHUB_WORKSPACE"
      - uses: actions/checkout@v5
      - run: echo "DIFF::a=$(cat a.txt)"
```

**Expected (GitHub):** %s51509978188: both jobs fail.

- `clean`: every step of the file is green, then `Post Run actions/checkout@v5` fails and with it the job.
- `nextuses`: `Run actions/checkout@v5` fails.

```
##[error]An error occurred trying to start process '/home/runner/actions-runner/extracted/externals/node24/bin/node' with working directory '/home/runner/work/lci-difftest/lci-difftest'. No such file or directory
```

The runner starts node in the workspace, for main and post steps, and does not create the folder again.

**Actual (`lci run --isolate`):** both jobs `success` (`DIFF::a=1`), `gaps` and `warnings` empty. The same with `LCI_SLOTS=0`.

**What is right:** a `run:` step after the delete fails in lci as on GitHub (job `nextrun`); a job without a checkout has no post step and passes (job `nopost`); a step that deletes only the content of the folder passes on both sides (job `content`).

**When it happens:** any later step with an action that lci runs itself. The usual form is a last step that cleans up. The same happens on GitHub when the workspace is replaced by a file (seen in the generated fixtures `mu-g5`, job `j1`, and `mu-g106`, job `j4`). Only actions/checkout was tested as the later action.

**Likely cause** (from reading the source, not traced): the actions that lci has built in run in the lci process and need no working directory, and the built-in checkout creates the folder (`internal/shims/fresh.go`, `os.MkdirAll(dir)`) and has no post step.

**Likely fix:** before a built-in JavaScript action, and at the end of a job for each one that has a post step on GitHub, fail with the message of the runner when the workspace is not a folder.

**Repro**

```sh
%s
lci run --json --no-cache --isolate --job clean,nextuses    # exit 0; GitHub fails both jobs
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".
''' % (RUN, clone('mu-min-goneworkspace'))})

ISSUES.append({'key': 'mu3', 'fx': 'mu-min-lockeddir', 'label': 'bug',
 'title': '(Linux) --isolate: after a step leaves a tracked folder unreadable (`chmod 000 testdata/private`, a permission test), the checkout fails in every later run, also when the step is gone from the workflow (false red)',
 'body': '''Minimal workflow (fixture `mu-min-lockeddir`), lci run by a normal user (root ignores the file modes):

```yaml
%s
```

**Expected (GitHub):** %s51511688369: all three jobs are green. A new runner does not have the modes of an earlier job.

**Actual (`lci run --isolate`, a new clone and an own TMPDIR):**

| run | `unit` | `e2e` | `alone` |
|---|---|---|---|
| 1 | success | **failure** (checkout) | success |
| 2, 3 | **failure** (checkout) | skipped | **failure** (checkout) |
| 4, after a commit that takes the `chmod 000` out of both jobs | **failure** (checkout) | skipped | **failure** (checkout) |

```
warning: unable to access 'testdata/private/.gitattributes': Permission denied
error: unable to create file testdata/private/a.txt: Permission denied
##[error]checkout: git checkout -q --force -B main refs/remotes/origin/main: exit status 1
```

The slot does not repair itself: the jobs stay red until the user finds the slot folder in the temp directory and deletes it or sets its mode. Nothing in the output names that folder. With `LCI_SLOTS=0` all runs are green.

**When it happens:** any step that takes the read and search permission from a folder with tracked files and does not give it back: a test for "permission denied" handling, often without a cleanup because the runner is thrown away. Job `alone` shows that no artifact is needed (from run 2 on). With artifact jobs it is already in the first run (ADR 0195, they share one clone).

**What is right:** a tracked folder with mode 555, an untracked folder with mode 000, a tracked file with mode 000 and `chmod -R a-w .` (3 runs each, all green). A `.git` that a step made read-only (`chmod -R a-w .git`) fails in the same lasting way with `checkout: clean the workspace: unlinkat .../.git/description: permission denied`.

**Not #428:** that one is about untracked read-only folders and is fixed; the fix does not reach this case.

**Likely cause** (from reading the source): `internal/shims/fresh.go:scrubClone` calls `writableDirs` only when `git clean -ffdxq` fails. Here `git clean` succeeds, because the folder has no untracked files that it can see, and the `git checkout` after it fails; that error ends the step without a second try.

**Likely fix:** give all folders of a reused slot (`.git` too) the owner bits before the clean, or, when the checkout in a reused clone fails, empty the slot and clone again.

**Repro** (not as root)

```sh
%s
lci run --json --no-cache --isolate                # run 1: job e2e fails
lci run --json --no-cache --isolate                # run 2: jobs unit and alone fail, and so in each later run
LCI_SLOTS=0 lci run --json --no-cache --isolate    # green
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has it from run 2 on (run 1 is green there), so only the failure in the first run is new on main.
''' % (wf('mu-min-lockeddir'), RUN, clone('mu-min-lockeddir'))})

ISSUES.append({'key': 'mu4', 'fx': 'mu-min-autocrlf2, mu-min-crlfkept', 'label': 'bug',
 'title': '--isolate: after a step made CRLF files (`git config core.autocrlf true` + `git reset --hard`, or a changed `.gitattributes`), the next checkout in that slot keeps them: all tracked files are modified right after actions/checkout (false red)',
 'body': '''Minimal workflow (fixture `mu-min-autocrlf2`; its `.gitattributes` has only `*.bin binary`):

```yaml
%s
```

**Expected (GitHub):** %s51512979821: both jobs are green, `DIFF::crlf=0 of 5`. A job starts with a new clone.

**Actual (`lci run --isolate`):** job `unit` fails in the first run of a new clone (3 of 3), `DIFF::crlf=5 of 5`: each tracked file has the line ends that job `crlf` made, right after the own checkout of `unit`, and `./run.sh` fails because of `#!/bin/sh\\r`. The checkout step is green, and nothing says that the files differ from the commit. With `LCI_SLOTS=0`: green, `0 of 5`.

**Second form, with `.gitattributes`** (fixture `mu-min-crlfkept`): a step adds `*.csv text eol=crlf` to the committed `.gitattributes` and runs `rm data.csv && git checkout -- data.csv`. GitHub: %s51512547964, all jobs green. lci `--isolate`: job `unit` (`sha256sum -c`) fails in run 1, and in run 2 job `unit` or already job `crlf` fails, and job `alone`, which has no artifact step (6 of 6 clones). `git status` shows ` M data.csv` in most runs; in one run it showed nothing, although the file was wrong.

**When it happens**

- The files must be older than about one second when the next checkout starts: git compares the content of files that are as new as the index. A test step of 2 seconds is enough; without it the result changes from run to run.
- Jobs with artifact steps share one clone (ADR 0195): the next job of the same run is wrong. Other jobs: the next run of the same job.

**Known relatives, other triggers:** #476 (a commit changes `.gitattributes`) and #390 (an uncommitted change in the tree of the user). Here neither the commit nor the tree of the user changes.

**Likely cause** (from reading the source): `internal/shims/fresh.go:scrubClone` runs `git update-index -q --refresh` while the config and the `.gitattributes` of the last job are still there. Under these the CRLF files are equal to their blobs, so the index takes their stat data. The new config comes after that, and `git checkout --force` then writes only the files that the index says are changed.

**Likely fix:** put the new config and `info/` in place and restore the tracked `.gitattributes` files before the refresh; or make a new clone when the old config or a `.gitattributes` file differs from what the last checkout wrote.

**Repro**

```sh
%s
lci run --json --no-cache --isolate               # exit 1, job unit
LCI_SLOTS=0 lci run --json --no-cache --isolate   # exit 0
cd ..
%s
lci run --json --no-cache --isolate               # run 1: job unit fails
lci run --json --no-cache --isolate               # run 2: exit 1, jobs alone and unit (or crlf)
LCI_SLOTS=0 lci run --json --no-cache --isolate   # exit 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has both forms in run 2 (job `crlf` itself fails then; run 1 is green), so only the failure in the first run is new on main.
''' % (wf('mu-min-autocrlf2'), RUN, RUN, clone('mu-min-autocrlf2'), clone('mu-min-crlfkept').replace(' r && cd r', ' r2 && cd r2'))})

C = {
'1028': '''A container that a **step** starts before the checkout has the same problem as a `container:` job: the slot moves the workspace folder away under its bind mount.

Fixture `mu-min-earlymount`: a step runs `docker run -d -v "$PWD:/www" ...` (a web server that is started early), then comes the checkout, then `curl` of a file of the repository. GitHub: %s51510242081, green; the checkout there fills the same folder.

```sh
%s
lci run --json --no-cache --isolate               # run 1: exit 0
lci run --json --no-cache --isolate               # run 2: curl gets a 404
LCI_SLOTS=0 lci run --json --no-cache --isolate   # exit 0
```

A background process that has the workspace as its working directory from before the checkout sees an empty folder in the same way (local check only). With artifact jobs it is in the first run. A checkout that fills the existing folder, and does not rename the old one into its place (`reuseSlot` in `internal/shims/fresh.go`), would cover all three forms.

lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives the same (run 1 green, run 2 fails).
''' % (RUN, clone('mu-min-earlymount')),
'1034': '''This also fails in the first run of a new clone, between two jobs with artifact steps (they share one clone since ADR 0195), so three runs are not needed. It is main only here too: 5b2d0a9 is green.

Fixture `mu-min-deepen`: job `build` runs `git fetch -q --deepen=1 origin` and uploads a file, job `test` checks out again, downloads it and runs `git fetch -q --unshallow origin`. GitHub: %s51508112346, green, `DIFF::shallow=false`.

```sh
%s
lci run --json --no-cache --isolate               # run 1: job test fails, exit code 128
lci run --json --no-cache --isolate               # run 2: job build fails too
LCI_SLOTS=0 lci run --json --no-cache --isolate   # green
```

```
fatal: error in object: unshallow <sha of an earlier commit>
```

The line in `.git/shallow` is the boundary that the fetch of job `build` made. `--unshallow` and `--deepen` in more than one job of a file is usual with tools that read the version from the tags (setuptools-scm, GitVersion, semantic-release).

lci main e0abca6, Linux (Ubuntu 24.04).
''' % (RUN, clone('mu-min-deepen')),
'1265': '''The first run is wrong too when the jobs have artifact steps (main only: they share one clone since ADR 0195). One job changes a source file, and in the next job only that file is new.

Fixture `mu-min-bumpmake`: `version.txt` is generated from `VERSION` by `make` and committed; the committed one is old (the planted bug). Job `build` writes a build number into `VERSION` and uploads it; job `test` checks out, runs `make` and wants the version in `version.txt`. GitHub: %s51507969111, `test` fails, `DIFF::version=version 1.3.0`.

```sh
%s
lci run --json --no-cache --isolate               # new clone, first run: exit 0, DIFF::version=version 1.4.0
LCI_SLOTS=0 lci run --json --no-cache --isolate   # exit 1, as GitHub; 5b2d0a9 too
```

The checkout of job `test` writes only `VERSION` again, so it is newer than `version.txt` and `make` runs the rule. A job that writes a version, a changelog or a config value into a tracked file before the build is common, and the change does not need to be committed.

lci main e0abca6, Linux (Ubuntu 24.04).
''' % (RUN, clone('mu-min-bumpmake')),
'966': '''The kept times can also be ones that a step set. A job that makes a reproducible archive sets the times of the sources (`touch -d @0`, `SOURCE_DATE_EPOCH`), and the next job with artifact steps gets these files with the date 1970 after its own checkout. No cache is needed, and it is in the first run (main only).

Fixture `mu-min-epoch`: job `sdist` runs `git ls-files -z src | xargs -0 touch -d @0` and uploads a tar file; job `zip` checks out and runs `python3 -m zipfile -c src.zip src/a.py`. GitHub: %s51508638989, green.

```sh
%s
lci run --json --no-cache --isolate               # job zip: exit code 1
LCI_SLOTS=0 lci run --json --no-cache --isolate   # green
```

```
ValueError: ZIP does not support timestamps before 1980
```

A time in the future stays as well (`touch -d 2038-01-01`; local check, not run on GitHub). `scrubClone` runs `git update-index --refresh`, which takes the new time into the index, so the checkout does not write the file. A limit to cache restore steps, as proposed above, would not cover this; a new time for all tracked files at the checkout would.

lci main e0abca6, Linux (Ubuntu 24.04).
''' % (RUN, clone('mu-min-epoch')),
'1060': '''One more effect on main, from the run workspace of ADR 0195: a container that a step left running (`docker run -d -v "$PWD:/src" ...`, a dev server or a watcher) goes on writing into the workspace of the **next job** with artifact steps, after its checkout. The reused clone is the same folder, so the bind mount follows it.

Fixture `mu-min-watchctr`: job `build` starts a container that builds `dist/app` again and again; job `test` has no build and reads `dist/app` (the planted bug). GitHub: %s51508423187, `test` fails. `lci run --isolate` in a new clone: exit 0, no warning.

```sh
%s
lci run --json --no-cache --isolate               # exit 0
timeout 40 docker wait mu-watch                   # the container ends by itself after about 30 s
LCI_SLOTS=0 lci run --json --no-cache --isolate   # exit 1, as GitHub; 5b2d0a9 --isolate too
```

A process that leaves its environment (`env -i setsid ...`, so without the tracking id) does the same: it goes on writing its files into the workspace of the next job (3 of 3; local check only, not with `LCI_SLOTS=0` or 5b2d0a9). If the step ends at once after the start, lci often still finds the process and stops it.

lci main e0abca6, Linux (Ubuntu 24.04).
''' % (RUN, clone('mu-min-watchctr')),
}

if __name__ == '__main__':
    for x in ISSUES:
        assert len(x['title']) <= 256, (x['key'], len(x['title']))
    json.dump(ISSUES, open(os.path.join(HERE, 'issues-mu.json'), 'w'), indent=1)
    for n, t in C.items():
        open(os.path.join(HERE, 'mu_c%s.md' % n), 'w').write(t)
    print([(x['key'], len(x['title'])) for x in ISSUES], sorted(C))
