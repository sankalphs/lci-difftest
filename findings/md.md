# MD: regressions by reading the diff 5b2d0a9..e0abca6

Linux only (Ubuntu 24.04 host, docker 29). lci main e0abca6 against 5b2d0a9 and GitHub. Tools: `findings/md_write.py` (writes `issues-md.json`
and this file, with `md_tail.md`), `findings/md_silent.py` (a network that never answers).

## md1: Jobs in stages (each job needs all jobs of the stage before) take exponential time: 55 `echo` jobs in 11 stages of 5 take 152 s and 700 MB in lci, and each more stage about 6 times as long

Minimal workflow (fixture `md-min-needsall`): 55 jobs in 11 stages of 5. Each job runs one `echo` and has `needs:` with all 5 jobs of the stage before it:

```yaml
jobs:
  s0_0: {runs-on: ubuntu-latest, steps: [{run: echo}]}
  # ... s0_1 to s0_4
  s1_0: {needs: [s0_0, s0_1, s0_2, s0_3, s0_4], runs-on: ubuntu-latest, steps: [{run: echo}]}
  # ... to s10_4
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51462492259: all 55 jobs are green.

**Actual (lci):** the run is green, but takes 152 s and 707 MB. The steps need almost no time. Smaller files of the same form:

| stages of 5 jobs | 5 | 6 | 7 | 8 | 9 | 11 |
|---|---|---|---|---|---|---|
| lci main | 1.1 s | 0.9 s | 1.0 s | 1.6 s | 4.2 s | 152 s |
| 5b2d0a9 | 0.1 s | 0.2 s | 0.2 s | 0.8 s | 3.1 s | more than 55 s |

One more stage takes 5 to 6 times as long: 13 stages would take more than an hour (calculated, not run). A chain in which each job needs all earlier jobs doubles with each job: 16, 19 and 22 jobs take 1.0, 1.4 and 5.2 s; a run with 40 jobs was stopped at its time limit of less than 2 minutes, not done.

**Likely cause** (from the source): `getNeedsTransitive` in `internal/act/exprparser/functions.go`. It walks each path from the job up to the first stage and keeps no set of the jobs that it has seen, so it visits 5^n jobs and returns a list with that many names. `success()` and `failure()` call it, also the implied `success()` of a job without `if:`. A set of seen job ids fixes it.

**Repro**

```sh
git clone -q -b fx/md-min-needsall https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/md-min-needsall
time lci run --json --no-cache      # 152 s on 4 cores
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has the same growth, so this is not "(main only)".

## md2: (main only) --isolate: in a `container:` job, git does not get the credentials of actions/checkout@v6: `git push` and `git fetch` of a private repository have no token (false red)

Minimal workflow (fixture `md-min-boxcred`):

```yaml
name: md-min-boxcred
on: push
permissions:
  contents: read
jobs:
  box:
    runs-on: ubuntu-latest
    timeout-minutes: 8
    container: node:20-bookworm
    strategy:
      fail-fast: false
      matrix:
        v: [v5, v6]
    steps:
      - if: matrix.v == 'v5'
        uses: actions/checkout@v5
      - if: matrix.v == 'v6'
        uses: actions/checkout@v6
      - name: git has the token of the checkout
        run: |
          git config --global --add safe.directory '*'
          h=$(git config --get http.https://github.com/.extraheader | cut -c1-20)
          echo "DIFF::${{ matrix.v }} header=$h"
          git config --local --get-regexp '^includeif' | sed -E 's/[0-9a-f]{8}-[0-9a-f-]{27}/UUID/; s/^/DIFF::/'
          test -n "$h"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51463496624: both legs are green. git in the container finds the token of the checkout, `header=AUTHORIZATION: basic`, for v5 and for v6.

**Actual (lci, `--isolate`, with a `GITHUB_TOKEN` secret):** the `v5` leg is green. In the `v6` leg `git config --get http.https://github.com/.extraheader` gives nothing, and the step fails. So git sends no credentials, and a `git push`, `git fetch` or `git ls-remote` that needs them fails in the container. Only the header was tested, not a real push. Host jobs with v6 are right, also from a path with a space, through a link and in a worktree.

**Likely cause:** `persistCredentials` in `internal/shims/fresh.go`. For v6 it writes `includeIf.gitdir:` entries for the host path of the workspace and for `/github/workspace/.git` (the path in a docker action). A job container has the repository at `/__w/<repo>/<repo>` and the temp folder at `/__w/_temp`, so no entry matches there. It needs an entry `includeIf.gitdir:/__w/<repo>/<repo>/.git.path` = `/__w/_temp/git-credentials-<uuid>.config`.

**Repro**

```sh
git clone -q -b fx/md-min-boxcred https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/md-min-boxcred
lci run --json --no-cache --isolate --secret-file ci/dummy.env     # a dummy token; leg box (v6) fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives the header in both legs. Commit 450c6b25 (#801) brought it: a build of its parent is right, a build of the commit is wrong.

## md3: (main only) (low) New branch in a clone without `origin/HEAD`: each `lci plan` and `lci run` asks the remote, also when git has no remote-tracking ref at all, and waits 15 s when the remote does not answer

Minimal workflow (fixture `md-min-newbranch`): any workflow with `on: push`.

**Expected:** ADR 0190 says "A new branch from the default branch (the usual case) makes no network call". Without a remote-tracking ref nothing can be stale, so the question to the server cannot change the plan. (The workflow itself is green on GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51465381971.)

**Actual (lci):** in a repository made with `git init` and `git remote add` (no `refs/remotes/origin/HEAD`), a branch that the remote does not have makes each `lci plan` and `lci run` call `git ls-remote --heads -- origin`. With a remote that accepts the connection and does not answer (VPN down, captive portal, slow server) each command takes 15 s more; with a normal remote it takes one round trip more.

| `lci plan`, remote does not answer | time |
|---|---|
| 5b2d0a9, and bfa6d48d~1 | 0.03 s |
| bfa6d48d, and main e0abca6 | 15.0 s |
| main, `origin/HEAD` set to `origin/main` | 0.08 s |

**Likely cause:** `GoneBranches` in `internal/git/git.go`. The two local counts that save the call run only when `in.DefaultBranch != ""`, and `DefaultBranch` reads only `refs/remotes/<remote>/HEAD`. The list of remote-tracking refs is read before `ls-remote`, but an empty list does not end the function. It can return when `refs` has no branch, and when `HEAD --not --remotes=<remote>` is the same as `HEAD` alone.

**Repro** (`findings/md_silent.py` of lci-difftest gives a git URL that never answers)

```sh
git clone -q https://github.com/sankalphs/lci-difftest.git d
cp -r d/fixtures/md-min-newbranch r && cd r && git init -q -b topic . && git add -A && git commit -qm x
python3 ../d/findings/md_silent.py remote 40 sh -c 'git remote add origin {URL}; exec lci plan --json'     # exit=0 time=15.2s
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Commit bfa6d48d (#784) brought it. Related: #1145 (`default_branch` is empty in such a clone).

## md4: (main only) (low) setup-python with a Python that is already in the tool cache waits for python.org when the network does not answer (stdlib test packages)

Minimal workflow (fixture `md-min-pyoffline`):

```yaml
name: md-min-pyoffline
on: push
permissions: {}
jobs:
  a:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: '3.14'
      - run: echo "DIFF::$(python -c 'import sys; print(sys.version_info[:2])')"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51467149314: green, `DIFF::(3, 14)`. For lci: a Python that is in the tool cache needs no download, so the step should not depend on the network. ADR 0192 calls the test packages optional ("used without them, with a warning").

**Actual (lci):** Python 3.14 is in the tool cache, but has no `test` package yet: an older lci cached it, or python.org could not be reached at that time. When the network accepts connections and never answers, 5b2d0a9 runs the workflow in 0.4 s. In main the setup-python step waits 60 s for `www.python.org` (the limit of Go for an answer of a proxy) and then goes on without the packages. The next run waits again. When python.org refuses at once there is only the warning.

**Likely cause:** `EnsurePythonTests` / `AddPythonTests` in `internal/toolcache/pythontests.go` ask for `Python-<v>.tgz.sigstore` through `Store.get` (`internal/toolcache/release.go`), whose own time limit is 30 minutes (a server that stalls after the connection was not tested). This fits a large download and not an optional check. A short limit for the first answer, and a note in the tool cache after a failure so that not every step tries again, would avoid it.

**Repro**

```sh
git clone -q -b fx/md-min-pyoffline https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/md-min-pyoffline
# 5b2d0a9 (or any lci before cad8db57) puts 3.14 in the tool cache; no python3.14 on PATH, uv installed
<lci-5b2d0a9> run --json --no-cache
# findings/md_silent.py of the main branch: HTTPS_PROXY is a local server that never answers
python3 <lci-difftest>/findings/md_silent.py proxy 40 <lci-5b2d0a9> run --json --no-cache     # exit=0 time=0.4s
python3 <lci-difftest>/findings/md_silent.py proxy 90 lci run --json --no-cache               # exit=0 time=60.9s
```

In a clone made with `git clone`, `origin/HEAD` is set, so md3 (the plan asks the remote) does not add to the time.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 does not have it. Commit cad8db57 (#756) brought it (found by reading; not bisected).

## md5: (low) Leg cache: `github.run_number` or `github.run_attempt` in the `container:` or `services:` of a job is not in the key: the next run reuses the leg of the old number

Minimal workflow (fixture `md-min-boxrunnum`):

```yaml
name: md-min-boxrunnum
on: push
permissions: {}
jobs:
  box:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    container:
      image: alpine:3.20
      env:
        VERSION: 1.0.${{ github.run_number }}
    steps:
      - run: echo "DIFF::box=$VERSION"
  plain:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    env:
      VERSION: 1.0.${{ github.run_number }}
    steps:
      - run: echo "DIFF::plain=$VERSION"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51465388204: both jobs print the number of the run, `box=1.0.709` and `plain=1.0.709`. A next run prints the next number in both.

**Actual (lci, with the leg cache):** the first run prints `1.0.1` twice. In the second run `plain` runs and prints `1.0.2`, but `box` is `success:cached` and keeps the result of `1.0.1`. The same happens with the `env:` of a service.

**Likely cause:** `jobReads` in `internal/runner/cache.go` lists the texts that it scans for the run number and the attempt (steps, `env:`, `if:`, `outputs:`, `defaults.run`, `runs-on`, `environment`). The `container:` and `services:` of the job are not in the list. ADR 0108 and ADR 0169 do not name this as a limit. It is the same kind of gap as #734 (closed).

**Repro**

```sh
git clone -q -b fx/md-min-boxrunnum https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/md-min-boxrunnum
lci run --json          # box 1.0.1, plain 1.0.1
lci run --json          # box: success:cached, plain 1.0.2
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Table: commit, assumption, test, result

"right" means that main gives the result of GitHub. The run URLs of the fixtures are below the table.

| Commit | What it assumes | Test next to it | Result |
|---|---|---|---|
| 450c6b25 (#801), 98f57159: v6 credentials file | the repository is at the host path or at `/github/workspace` | job container, path with a space, link, `.git` moved, worktree, `GIT_DIR`, `TMPDIR` that is a link, docker `-v .../github/workspace` | **md2** in a job container; the rest right (local only, except the container) |
| bfa6d48d (#784): gone branches | `origin/HEAD` is there | clone without it, remote that does not answer, remote that refuses | **md3**; right when the remote refuses at once |
| cad8db57 (#756): stdlib tests of the cached Python | the network answers | tool cache is filled and the network is silent; 3.14t, 3.15 beta, 3.9 | **md4**; the URLs asked for are the right ones |
| e3599fd7, ADR 0108, 0169: run number in the leg key | the listed texts are all texts | `container:` env, `services:` env, call input, matrix, composite, script | **md5** for `container:` and `services:`; composite and script files are documented limits |
| 0b789329 (#703): one workspace path for artifact jobs | the container is started after the checkout moved the slot | two jobs with an artifact and `container:`, also a host job and then a container job; build of the parent commit and of the commit | wrong, but already in #1028 (comment pw1). With 5b2d0a9 and with 0b789329~1 the first run is right |
| 0b789329: the clone of the last job is used again | a slot has no state of another job | `md-slot`: 8 jobs with `fetch-depth`, `sparse-checkout`, `path:`, hooks, tags, stash, notes, worktree, `info/exclude`, `info/attributes`, assume-unchanged, extra remotes, ignored files, a file beside the workspace and in RUNNER_TEMP | right |
| 0b789329: legs wait for the path | the wait is short | two `lci run --isolate` at once | right, but the second waits for each artifact job of the first (14.7 s and 7.6 s) and prints nothing about it |
| 6f80df65, f7756a03, b93a9cbf: refused filter patterns | the new refusals are those of GitHub | `md-pats`: 56 patterns in `branches`, `paths` and `tags`, 89 files | right except `\é` (GitHub refuses, lci takes it): known, comment of pa |
| 8feb3bd3 (#757): permissions of a called workflow | the workflow level is checked too | `md-accept`: 7 callers and 10 called workflows, 67 pairs | right except two pairs with no `permissions:` in the caller (`read-all`, `models: read`): this depends on the default of the repository, which lci does not know |
| 50734ab1, 4d6785a3, 37014250, 1078238b, 1439d03e, 11a57e12, 45e5a186, c3111804, 59a7c6ec, 021e0871, 717c60b2, a4a262f9, aa409d41, 72839e05 | names, ids, strategy, environment, timeout | `md-accept` (`misc.yml`, `names.yml`): `_x` ids, `__in` in a composite, spaced `if:`, blank job name, object in a matrix name, empty environment, `0x5` as max-parallel, null/true/"true" in a matrix, `include` in another case, spaced `uses:` | right. A called workflow whose matrix or name reads a matrix value of the caller is a documented gap |
| 1c2a56c7, a284203c, 81d035fc, 79da4063: hashFiles walk | a directory is skipped only when no pattern can match | `md-globs`: 93 patterns with links, dot names, negation, ranges, braces, trailing slash | right except `a\{1\}/f` (escaped braces: GitHub matches, lci gives ''), low, near pm-min-globrest |
| 69c9b6c5: upload-artifact skips entries | same | 36 patterns | right except `[]z]/f` (see pm-min-globrest) and `?`/`??` with a character outside the BMP (GitHub counts 2) |
| b96bc096, d16f6ccb, fbebb856, 5b9724d4, 5f35c0a1: composite and `continue-on-error` | - | `md-mix2` | right; only the key order of `toJSON(steps)` differs (ADR 0117) |
| add1f7ab, 3655f245, 0951ee5a, b9bd765c, dabc8349, 803549a1, 3417f4c7: start of a step | - | `md-mix2`: PWD through a link, SIGPIPE/SIGINT masks, stdin, umask, oom, process group, left processes; clone that is reached through a link; 500 other processes on the host | right. Each step costs about 10 ms more (a helper process of lci): 400 steps 1.4 s, now 5.2 s |
| 377baf10 (#762, #787, #676): the user's git config is put back | the file is a plain file | `~/.gitconfig` as a link, a relative link, a link to a read-only file, only `~/.config/git/config`, none, a dangling link | right (local only) |
| 490dd358, b63521f0: `--failed` | - | failed matrix leg with artifacts, shared and `--isolate` | right as documented (`--failed` keeps attempt 1, ADR 0108) |
| 88857dfb (#735), ADR 0193: stamps | - | read; 120,000 ignored files | right; the first run takes twice as long (6.8 s, now 13.9 s), the second is faster (5.6 s, now 1.1 s) |
| b25691a5: .NET mask patterns | - | read; 1500 masks and 200,000 lines | output not compared; 5.8 s and 20 MB, now 25 to 29 s and 194 MB |
| 2694dbef, 7cadf28e, 3a1fcf72: matchers | - | `md-min-loglines`: 300,000 lines after setup-node and setup-python | 0.3 s, now 4.9 s, as 5b2d0a9 did not run these matchers. GitHub needs 7 s with and without them, so this is not reported |
| 6dacacbd (#812), ace88a9b (#726), e1e34c1e (#701), c9144d4e (#772) | - | read | already covered by pe, pc, pb/pn/pq and pd. Rust shim with a silent network: goes on after 30 s |
| 64c683b7, 535f944d, 81005ec8, 9d0eba7a, 52b73b8f, 79232a89, 92333ad9, 4c455a8f, c88761c3, 6abcb1a3, 29440acd, cbc6a854, 7010f62f, cd3b2c92, 576926a8, febfdeea, 8b91813e, 7932bada, 5eb96331, 82fd4a25, 764a60fc, 1b275304, 4dfadc90, ed1cdf3b | - | read | no suspicion left; no own fixture for most of them |

Speed of the rest (old build, then main): 200 legs 0.8 s, 5.6 s; 250 workflows 4.0 s, 15.5 s; very long expressions more than 55 s, 1.2 s (better); `hashFiles('**')` failed, 4.4 s.
About 0.7 s of each main time is the `git ls-remote` of md3 (the test clones have no `origin/HEAD`).

## Fixtures

| Fixture | GitHub | Result |
|---|---|---|
| md-min-needsall | 51462492259 | md1 |
| md-min-boxcred | 51463496624 | md2 |
| md-min-newbranch | 51465381971 | md3 (the workflow itself is trivial) |
| md-min-pyoffline | 51467149314 | md4 |
| md-min-boxrunnum | 51465388204 | md5 |
| md-min-boxart | 51464234784 | known, #1028 |
| md-min-loglines | 51464472462 | speed only |
| md-globs | 51463196700 | two low differences, see the table; two legs failed on GitHub as the artifact was not there yet right after the upload |
| md-mix2 | 51463490516 | match, except `Actions/Upload-Artifact@V4` (ref in another case; the shims do not read the ref, ADR 0039) |
| md-box | 51464242833 | container job with composite and JS actions: match (umask of `docker exec` is 0000 with the docker of this host, also without lci). The v6 leg fails in lci only as `ln -s real link` runs twice in the shared workspace |
| md-box2 | 51465163755 | container job with setup actions, cache, step timeout, services: known pt1 (`~` of actions/cache), pu20 (empty env value); the rest matches |
| md-slot | 51464349506 | match |
| md-pats | 51464613723 and the other runs of the branch | match except `\é` |
| md-accept | 51465570133 (`names.yml`) and the other runs of the branch | match except the two pairs in the table |

GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/ and the number.

## Not verified

- md2: only the header in the git config was read; no push or fetch with a real token.
- md4: the commit is from reading, not from a build. A server that accepts TLS and then stalls was not tested (the code allows 30 minutes).
- md5: two runs of one commit on GitHub were not compared; the GitHub run shows only that the container gets the number of its run.
- The lci runs were done as root; nothing about a normal user. Linux only.
- `md-accept`, `names.yml`: job `t` was compared in a local copy without the calls that lci does not support.
- `lci push`, `lci post` and `--hosted` were not run (`run --hosted` only for the time of md3).

## Filing (orchestrator)
- md1-md5 are #1242-#1246. Repeated on e0abca6 and 5b2d0a9; the small stage counts of md1 and the bisect builds of md2 and md3 were not repeated. md4 took 60 to 76 s.
- issues-md.json was changed by hand after md_write.py.
